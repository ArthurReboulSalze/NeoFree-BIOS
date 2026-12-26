"""Shared machinery of the generic assemblers (asm68k.py and asmz80.py).

Everything that does not depend on a CPU lives here: source reading, include
files, macros, REPT blocks, conditional assembly, the expression evaluator, the
symbol table, the multi-pass driver, data directives, the flat binary image,
the listing and the symbol map, and the command line.

A CPU module subclasses `Assembler` and provides:

* the class constants (`ENDIAN`, `SUFFIX_NUMBERS`, ...),
* `encode(mnemonic, suffix, operand_texts) -> bytes` for one instruction,
* optional extra directives through `self.directives`.

Multi-pass design
-----------------
Each pass assembles the whole source again.  Forward references take the value
the symbol had at the end of the previous pass.  A pass is *consistent* when the
symbol table and the sticky size decisions (see `Assembler.sticky`) at its end
equal those at its start; that pass is then the final one and its diagnostics
are reported.  Diagnostics of earlier passes are discarded, because they may be
caused by placeholder values of forward references.  Sticky size decisions only
ever grow (short branch -> word branch), so the iteration converges.

This file is part of a clean-room project: it is a generic tool written from the
public CPU manuals only.  MIT licence, see ../LICENSE.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, NamedTuple, Optional

MAX_PASSES = 40
MAX_INCLUDE_DEPTH = 32
MAX_MACRO_DEPTH = 64
MAX_ERRORS_SHOWN = 50


class AsmError(Exception):
    """A diagnostic about the statement being assembled (the driver adds file:line)."""


class AssemblyFailed(Exception):
    """Raised by `Assembler.assemble_file` with the formatted diagnostics."""

    def __init__(self, diagnostics: list[str]):
        super().__init__("\n".join(diagnostics))
        self.diagnostics = diagnostics


class _EndOfSource(Exception):
    """The `end` directive."""


@dataclass(frozen=True)
class SrcLine:
    """One source line with its origin.

    `serial` identifies the macro or REPT expansion the line belongs to (0 for
    the files themselves); `via` lists the call sites, innermost last.
    """

    file: str
    line: int
    text: str
    serial: int = 0
    via: tuple[str, ...] = ()


class Stmt(NamedTuple):
    """A parsed statement: optional label, mnemonic or directive, operands."""

    label: Optional[str]
    mnemonic: Optional[str]  # lower case, without size suffix or leading dot
    suffix: Optional[str]  # lower case size suffix without the dot
    operands: str


@dataclass
class Segment:
    """A run of bytes at a fixed address (one per `org`)."""

    start: int
    data: bytearray = field(default_factory=bytearray)


# --------------------------------------------------------------------------- #
# Text helpers
# --------------------------------------------------------------------------- #

_SPECIAL = re.compile(r"""[;'"]""")
_IDENT_CHARS = re.compile(r"[A-Za-z0-9_]")
_LABEL_RE = re.compile(r"(\.?[A-Za-z_][A-Za-z0-9_]*)(::?)?")
_INDENT_LABEL_RE = re.compile(r"\s*(\.?[A-Za-z_][A-Za-z0-9_]*)::?(?=\s|$)")
_INDENT_ASSIGN_RE = re.compile(
    r"\s*(\.?[A-Za-z_][A-Za-z0-9_]*)\s+(equ|set|defl|macro|reg)(?![A-Za-z0-9_])\s*(.*)$", re.I
)
_EQ_RE = re.compile(r"\s*(\.?[A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)\s*(.*)$")
_SUBST_RE = re.compile(r"\\([@0-9\\])")


def _quote_opens(text: str, i: int) -> bool:
    """True when the quote at `text[i]` starts a string (not the `'` of `af'`)."""
    return not (text[i] == "'" and i > 0 and _IDENT_CHARS.match(text[i - 1]))


def strip_comment(text: str) -> str:
    """Remove a `;` comment, honouring quoted strings."""
    pos = 0
    while True:
        m = _SPECIAL.search(text, pos)
        if m is None:
            return text
        i = m.start()
        if text[i] == ";":
            return text[:i]
        if not _quote_opens(text, i):
            pos = i + 1
            continue
        quote = text[i]
        j = i + 1
        while j < len(text) and text[j] != quote:
            j += 1
        pos = j + 1
        if pos > len(text):
            return text


def split_operands(text: str) -> list[str]:
    """Split on top-level commas (outside parentheses and quotes)."""
    text = text.strip()
    if not text:
        return []
    if "(" not in text and "'" not in text and '"' not in text:
        return [p.strip() for p in text.split(",")]
    parts: list[str] = []
    depth = 0
    quote = ""
    start = 0
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            if _quote_opens(text, i):
                quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(text[start:i].strip())
            start = i + 1
    parts.append(text[start:].strip())
    return parts


def parse_string_literal(item: str) -> Optional[str]:
    """Return the text of a whole-operand quoted string, or None if it is not one."""
    if len(item) < 2 or item[0] not in "'\"" or item[-1] != item[0]:
        return None
    quote = item[0]
    last = len(item) - 2  # index of the last interior character
    out: list[str] = []
    i = 1
    while i <= last:
        if item[i] == quote:
            if i + 1 <= last and item[i + 1] == quote:
                out.append(quote)  # doubled quote: one literal quote
                i += 2
                continue
            return None  # an unescaped quote inside: an expression, not one string
        out.append(item[i])
        i += 1
    return "".join(out)


# --------------------------------------------------------------------------- #
# Expressions
# --------------------------------------------------------------------------- #

_PRECEDENCE = {
    "||": 1, "&&": 2, "|": 3, "^": 4, "&": 5,
    "==": 6, "=": 6, "!=": 6, "<>": 6,
    "<": 7, "<=": 7, ">": 7, ">=": 7,
    "<<": 8, ">>": 8, "+": 9, "-": 9, "*": 10, "/": 10, "%": 10,
}
_OP_RE = re.compile(r"\|\||&&|==|!=|<>|<=|>=|<<|>>|[-+*/%|^&<>=]")
_HEX_RE = re.compile(r"[0-9A-Fa-f]+")
_HEX_SUFFIX_RE = re.compile(r"[0-9][0-9A-Fa-f]*[hH](?![A-Za-z0-9_])")
_BIN_SUFFIX_RE = re.compile(r"[01]+[bB](?![A-Za-z0-9_])")
_OCT_SUFFIX_RE = re.compile(r"[0-7]+[oOqQ](?![A-Za-z0-9_])")
_DEC_RE = re.compile(r"[0-9]+")
_BIN_RE = re.compile(r"[01]+")
_DEC_SUFFIX_RE = re.compile(r"[0-9]+[dD](?![A-Za-z0-9_])")
_IDENT_RE = re.compile(r"\.?[A-Za-z_][A-Za-z0-9_]*")


def _trunc_div(a: int, b: int) -> int:
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


class _Expr:
    """Recursive-descent evaluator for one expression string."""

    def __init__(self, asm: "Assembler", text: str):
        self.asm = asm
        self.s = text
        self.i = 0

    def parse(self) -> int:
        value = self._binary(1)
        self._ws()
        if self.i < len(self.s):
            raise AsmError(f"unexpected {self.s[self.i:]!r} in expression {self.s!r}")
        return value

    def _ws(self) -> None:
        s, n = self.s, len(self.s)
        while self.i < n and s[self.i] in " \t":
            self.i += 1

    def _binary(self, min_prec: int) -> int:
        left = self._unary()
        while True:
            self._ws()
            m = _OP_RE.match(self.s, self.i)
            if not m:
                return left
            op = m.group()
            prec = _PRECEDENCE[op]
            if prec < min_prec:
                return left
            self.i = m.end()
            right = self._binary(prec + 1)
            left = self._apply(op, left, right)

    def _apply(self, op: str, a: int, b: int) -> int:
        asm = self.asm
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op in ("/", "%"):
            if b == 0:
                asm.soft_error("division by zero")
                return 0
            return _trunc_div(a, b) if op == "/" else a - b * _trunc_div(a, b)
        if op in ("<<", ">>"):
            if b < 0 or b > 256:
                asm.soft_error(f"shift count {b} out of range")
                return 0
            return a << b if op == "<<" else a >> b
        if op == "&":
            return a & b
        if op == "|":
            return a | b
        if op == "^":
            return a ^ b
        if op in ("==", "="):
            return int(a == b)
        if op in ("!=", "<>"):
            return int(a != b)
        if op == "<":
            return int(a < b)
        if op == "<=":
            return int(a <= b)
        if op == ">":
            return int(a > b)
        if op == ">=":
            return int(a >= b)
        if op == "&&":
            return int(bool(a) and bool(b))
        return int(bool(a) or bool(b))  # "||"

    def _unary(self) -> int:
        self._ws()
        s, i = self.s, self.i
        if i >= len(s):
            raise AsmError(f"missing operand in expression {s!r}")
        ch = s[i]
        if ch == "-":
            self.i += 1
            return -self._unary()
        if ch == "+":
            self.i += 1
            return self._unary()
        if ch == "~":
            self.i += 1
            return ~self._unary()
        if ch == "!" and s[i + 1:i + 2] != "=":
            self.i += 1
            return int(not self._unary())
        if ch == "(":
            self.i += 1
            value = self._binary(1)
            self._ws()
            if s[self.i:self.i + 1] != ")":
                raise AsmError(f"missing ')' in expression {s!r}")
            self.i += 1
            return value
        if ch in "'\"":
            return self._char_constant()
        if ch == "$":
            m = _HEX_RE.match(s, i + 1)
            if m:
                self.i = m.end()
                return int(m.group(), 16)
            self.i += 1
            return self.asm.pc  # a lone `$` is the location counter
        if ch == "%":
            m = _BIN_RE.match(s, i + 1)
            if not m:
                raise AsmError(f"bad binary number in expression {s!r}")
            self.i = m.end()
            return int(m.group(), 2)
        if ch == "*":
            self.i += 1
            return self.asm.pc
        if ch.isdigit():
            return self._number()
        m = _IDENT_RE.match(s, i)
        if m:
            name = m.group()
            self.i = m.end()
            if name.lower() == "defined" and s[self.i:self.i + 1] == "(":
                return self._defined()
            return self.asm.lookup(name)
        if ch == ".":
            self.i += 1
            return self.asm.pc  # a lone `.` is the location counter
        raise AsmError(f"unexpected {s[i:]!r} in expression {s!r}")

    def _defined(self) -> int:
        close = self.s.find(")", self.i)
        if close < 0:
            raise AsmError("missing ')' after defined(")
        name = self.s[self.i + 1:close].strip()
        self.i = close + 1
        return int(self.asm.is_defined(name))

    def _number(self) -> int:
        s, i = self.s, self.i
        if s[i:i + 2].lower() == "0x":
            m = _HEX_RE.match(s, i + 2)
            if m:
                self.i = m.end()
                return int(m.group(), 16)
        if self.asm.SUFFIX_NUMBERS:
            for rx, base in ((_HEX_SUFFIX_RE, 16), (_BIN_SUFFIX_RE, 2), (_OCT_SUFFIX_RE, 8), (_DEC_SUFFIX_RE, 10)):
                m = rx.match(s, i)
                if m:
                    self.i = m.end()
                    return int(m.group()[:-1], base)
        elif s[i:i + 2].lower() == "0b":
            m = _BIN_RE.match(s, i + 2)
            if m:
                self.i = m.end()
                return int(m.group(), 2)
        m = _DEC_RE.match(s, i)
        assert m
        self.i = m.end()
        return int(m.group())

    def _char_constant(self) -> int:
        text, end = read_quoted(self.s, self.i)
        self.i = end
        if not text:
            raise AsmError("empty character constant")
        if len(text) > 4:
            raise AsmError(f"character constant {text!r} is longer than 4 characters")
        value = 0
        for ch in text:
            if ord(ch) > 255:
                raise AsmError(f"character {ch!r} does not fit in a byte")
            value = (value << 8) | ord(ch)
        return value


def read_quoted(text: str, pos: int) -> tuple[str, int]:
    """Read a quoted string at `text[pos]` (doubled quote = one quote)."""
    quote = text[pos]
    out: list[str] = []
    i = pos + 1
    while i < len(text):
        if text[i] == quote:
            if text[i + 1:i + 2] == quote:
                out.append(quote)
                i += 2
                continue
            return "".join(out), i + 1
        out.append(text[i])
        i += 1
    raise AsmError("unterminated string")


# --------------------------------------------------------------------------- #
# The assembler
# --------------------------------------------------------------------------- #


class Assembler:
    """CPU-independent assembler engine.  Subclass it for a CPU."""

    NAME = "asm"
    ENDIAN = "big"  # byte order of dc.w / dc.l / dw
    SUFFIX_NUMBERS = False  # accept 0FFh, 1010b, 17o number forms
    SIZE_SUFFIX = False  # mnemonic.size syntax
    STAR_COMMENTS = False  # a `*` in column 0 starts a comment
    #: data directives: name -> (kind, unit); unit None means "from the size suffix"
    DATA_DIRECTIVES: dict[str, tuple[str, Optional[int]]] = {}
    DEFAULT_UNIT = 2  # unit of dc/ds/dcb without suffix
    ASSIGN_WORDS = ("equ",)  # directives that bind a label to a value
    SET_WORDS: tuple[str, ...] = ()  # re-assignable bindings (set, defl)
    MNEMONICS: frozenset[str] = frozenset()

    #: words that may start a line in column 0 without being taken as labels
    LINE_START_KEYWORDS = frozenset({"if", "ifdef", "ifndef", "else", "elseif", "endif", "endc", "endm", "endr", "end", "rept", "macro"})

    def __init__(self, include_dirs: Optional[list[str]] = None, defines: Optional[dict[str, str]] = None,
                 want_listing: bool = False):
        self.include_dirs = [Path(p) for p in (include_dirs or [])]
        self.defines = dict(defines or {})
        self.want_listing = want_listing
        self.directives: dict[str, Callable[[Stmt], None]] = {
            "org": self._d_org, "end": self._d_end, "align": self._d_align,
            "include": self._d_include, "incbin": self._d_incbin,
        }
        for word in self.ASSIGN_WORDS:
            self.directives[word] = self._d_assign
        for word in self.SET_WORDS:
            self.directives[word] = self._d_assign
        self.directives["="] = self._d_assign
        for name, (kind, _unit) in self.DATA_DIRECTIVES.items():
            self.directives[name] = {"dc": self._d_dc, "ds": self._d_ds, "dcb": self._d_dcb}[kind]
        self._assign_set = frozenset(self.ASSIGN_WORDS + self.SET_WORDS + ("=", "reg"))
        self._stmt_cache: dict[str, Optional[Stmt]] = {}
        # state that survives passes
        self.sticky: dict[tuple, str] = {}
        self.prev_symbols: dict[str, int] = {}
        self._reset_pass()
        self.pass_count = 0

    # ---------------------------------------------------------------- state --

    def _reset_pass(self) -> None:
        self.symbols: dict[str, int] = {}
        self.sym_kind: dict[str, str] = {}  # name -> 'label' | 'equ' | 'set'
        self.sym_loc: dict[str, str] = {}
        self.macros: dict[str, tuple[list[SrcLine], SrcLine]] = {}
        self.segments: list[Segment] = [Segment(0)]
        self.pc = 0
        self.scope = ""
        self.serial = 0
        self.diagnostics: list[str] = []
        self.listing: list[tuple[int, bytes, SrcLine]] = []
        self.cur: SrcLine = SrcLine("<none>", 0, "")
        self._unresolved = 0
        self._stmt_bytes = bytearray()
        self._depth = 0
        self._macro_depth = 0
        for name, text in self.defines.items():
            self._define(name, self._eval_define(text), "equ")

    def _eval_define(self, text: str) -> int:
        try:
            return _Expr(self, text).parse()
        except AsmError as exc:
            raise AssemblyFailed([f"-D {text}: {exc}"]) from None

    # ---------------------------------------------------------- diagnostics --

    def _fmt(self, ln: SrcLine, msg: str) -> str:
        out = f"{ln.file}:{ln.line}: error: {msg}"
        for site in reversed(ln.via):
            out += f"\n    {site}"
        return out

    def soft_error(self, msg: str) -> None:
        """Record a diagnostic and let the caller carry on with a placeholder."""
        self.diagnostics.append(self._fmt(self.cur, msg))

    def check_range(self, value: int, lo: int, hi: int, what: str) -> None:
        if not lo <= value <= hi:
            self.soft_error(f"{what} out of range: {value} (allowed {lo}..{hi})")

    # -------------------------------------------------------------- symbols --

    def qualify(self, name: str) -> str:
        return self.scope + name if name.startswith(".") else name

    def lookup(self, name: str) -> int:
        full = self.qualify(name)
        if full in self.symbols:
            return self.symbols[full]
        if full in self.prev_symbols:
            return self.prev_symbols[full]
        self._unresolved += 1
        self.soft_error(f"undefined symbol {name!r}")
        return 0

    def is_defined(self, name: str) -> bool:
        return self.qualify(name.strip()) in self.symbols

    def _define(self, name: str, value: int, kind: str) -> None:
        full = self.qualify(name)
        if kind == "set":
            if self.sym_kind.get(full, "set") != "set":
                raise AsmError(f"{name!r} was defined as a label or constant and cannot be re-assigned")
        elif full in self.symbols:
            if self.sym_kind.get(full) == "set":
                raise AsmError(f"{name!r} was re-assignable before and cannot become a constant")
            raise AsmError(f"symbol {name!r} already defined at {self.sym_loc.get(full, 'the command line')}")
        self.symbols[full] = value
        self.sym_kind[full] = kind
        if kind != "set":
            self.sym_loc[full] = f"{self.cur.file}:{self.cur.line}"

    def eval(self, text: str) -> int:
        text = text.strip()
        if not text:
            raise AsmError("missing expression")
        return _Expr(self, text).parse()

    # ----------------------------------------------------------- the output --

    def emit(self, data: bytes) -> None:
        self.segments[-1].data += data
        self.pc += len(data)
        if self.want_listing:
            self._stmt_bytes += data

    def _start_segment(self, address: int) -> None:
        seg = self.segments[-1]
        if address == seg.start + len(seg.data):
            return  # contiguous: keep one run
        if not seg.data:
            seg.start = address
        else:
            self.segments.append(Segment(address))

    def pack(self, value: int, size: int) -> bytes:
        """Pack an integer into `size` bytes, checking its range (soft)."""
        lo, hi = -(1 << (8 * size - 1)), (1 << (8 * size)) - 1
        if not lo <= value <= hi:
            self.soft_error(f"value {value} does not fit in {size} byte(s)")
        return (value & ((1 << (8 * size)) - 1)).to_bytes(size, self.ENDIAN)

    # -------------------------------------------------------- line parsing --

    def is_reserved(self, word: str) -> bool:
        return word in self.MNEMONICS or word in self.directives or word in self.LINE_START_KEYWORDS

    def parse_statement(self, raw: str) -> Optional[Stmt]:
        cached = self._stmt_cache.get(raw, False)
        if cached is not False:
            return cached  # type: ignore[return-value]
        stmt = self._parse_statement(raw)
        self._stmt_cache[raw] = stmt
        return stmt

    def _parse_statement(self, raw: str) -> Optional[Stmt]:
        if self.STAR_COMMENTS and raw[:1] == "*":
            return None
        text = strip_comment(raw).rstrip()
        if not text.strip():
            return None
        m = _EQ_RE.match(text)
        if m:
            return Stmt(m.group(1), "=", None, m.group(2).strip())
        label: Optional[str] = None
        if not text[0].isspace():
            m = _LABEL_RE.match(text)
            if not m:
                raise AsmError(f"cannot parse the start of the line: {text[:12]!r}")
            rest = text[m.end():]
            if rest and not rest[0].isspace():
                raise AsmError(f"unexpected {rest[:12]!r} after {m.group(1)!r}")
            name, colon = m.group(1), m.group(2)
            if not colon and name.lower() in self.LINE_START_KEYWORDS:
                rest = text  # a keyword such as ENDM in column 0
            else:
                if not colon and self.is_reserved(name.lower()) and not _INDENT_ASSIGN_RE.match(text):
                    raise AsmError(
                        f"{name!r} in column 0 is taken as a label but is also an instruction or directive; "
                        f"indent it, or end the label with ':'")
                label = name
        else:
            m = _INDENT_LABEL_RE.match(text)
            m2 = None if m else _INDENT_ASSIGN_RE.match(text)
            if m:
                label, rest = m.group(1), text[m.end():]
            elif m2:
                label, rest = m2.group(1), text[m2.end(1):]
            else:
                rest = text
        rest = rest.strip()
        if not rest:
            return Stmt(label, None, None, "")
        parts = rest.split(None, 1)
        word = parts[0]
        operands = parts[1].strip() if len(parts) > 1 else ""
        if word.startswith(".") and len(word) > 1:
            word = word[1:]
        suffix: Optional[str] = None
        if self.SIZE_SUFFIX and "." in word:
            word, suffix = word.split(".", 1)
            suffix = suffix.lower()
        return Stmt(label, word.lower(), suffix, operands)

    # ------------------------------------------------------------ the pass --

    def read_source(self, path: Path) -> list[SrcLine]:
        try:
            raw = path.read_bytes().decode("latin-1")
        except OSError as exc:
            raise AsmError(f"cannot read {path}: {exc.strerror}") from None
        name = str(path)
        return [SrcLine(name, n, text) for n, text in enumerate(raw.splitlines(), 1)]

    def find_include(self, name: str, including_file: str) -> Path:
        candidates = [Path(including_file).parent / name]
        candidates += [d / name for d in self.include_dirs]
        candidates.append(Path(name))
        for cand in candidates:
            if cand.is_file():
                return cand
        raise AsmError(f"cannot find {name!r} (looked in {', '.join(str(c.parent) for c in candidates)})")

    def assemble_file(self, path: str) -> None:
        """Assemble `path`; on success the segments, symbols and listing are set."""
        try:
            lines = self.read_source(Path(path))
        except AsmError as exc:
            raise AssemblyFailed([str(exc)]) from None
        self.assemble_lines(lines, path)

    def assemble_source(self, text: str, name: str = "<source>") -> None:
        """Assemble source text held in memory (includes still resolve against `name`'s folder)."""
        self.assemble_lines([SrcLine(name, n, t) for n, t in enumerate(text.splitlines(), 1)], name)

    def assemble_one(self, text: str, address: int = 0) -> bytes:
        """Assemble one instruction line at `address` and return its bytes.

        Expressions must be self-contained (no labels).  Meant for tools and tests that
        encode many independent instructions; raises AssemblyFailed on any diagnostic.
        """
        self.diagnostics = []
        self.pc = address
        self.cur = SrcLine("<instruction>", 1, text)
        try:
            stmt = self.parse_statement("        " + text)  # indented: the first word is a mnemonic
            if stmt is None or stmt.mnemonic is None or stmt.mnemonic in self.directives:
                raise AsmError(f"{text!r} is not an instruction")
            code = self.encode(stmt.mnemonic, stmt.suffix, split_operands(stmt.operands))
        except AsmError as exc:
            self.diagnostics.append(self._fmt(self.cur, str(exc)))
            code = b""
        if self.diagnostics:
            raise AssemblyFailed(self._unique(self.diagnostics))
        return code

    def assemble_lines(self, lines: list[SrcLine], path: str) -> None:
        prev_state: Optional[tuple] = ({}, {})
        for number in range(1, MAX_PASSES + 1):
            self.pass_count = number
            self._reset_pass()
            try:
                self._process(lines)
            except _EndOfSource:
                pass
            state = (self._snapshot(), dict(self.sticky))
            if state == prev_state:
                if self.diagnostics:
                    raise AssemblyFailed(self._unique(self.diagnostics))
                return
            prev_state = state
            self.prev_symbols = state[0]
        diags = self._unique(self.diagnostics)
        diags.append(f"{path}: error: the symbol values did not settle after {MAX_PASSES} passes "
                     "(a conditional or a size depends on itself)")
        raise AssemblyFailed(diags)

    def _snapshot(self) -> dict[str, int]:
        return {n: v for n, v in self.symbols.items() if self.sym_kind[n] != "set"}

    @staticmethod
    def _unique(items: list[str]) -> list[str]:
        seen: set[str] = set()
        out = []
        for item in items:
            if item not in seen:
                seen.add(item)
                out.append(item)
        return out

    # The statement loop.  `lines` is a list of SrcLine; includes, macros and REPT recurse.
    def _process(self, lines: list[SrcLine]) -> None:
        # Conditional stack entries: [parent_active, branch_taken, active]
        cond: list[list[bool]] = []
        active = True
        i = 0
        n = len(lines)
        while i < n:
            ln = lines[i]
            i += 1
            self.cur = ln
            try:
                stmt = self.parse_statement(ln.text)
                if stmt is None:
                    if self.want_listing and active:
                        self.listing.append((self.pc, b"", ln))
                    continue
                word = stmt.mnemonic
                # ---- conditional assembly --------------------------------
                if word in ("if", "ifdef", "ifndef"):
                    taken = False
                    if active:
                        try:
                            if word == "if":
                                taken = self.eval(stmt.operands) != 0
                            elif word == "ifdef":
                                taken = self.is_defined(stmt.operands)
                            else:
                                taken = not self.is_defined(stmt.operands)
                        except AsmError as exc:  # keep the block structure so one error is not many
                            self.diagnostics.append(self._fmt(ln, str(exc)))
                    cond.append([active, taken, active and taken])
                    active = active and taken
                    continue
                if word in ("else", "elseif"):
                    if not cond:
                        raise AsmError(f"{word} without if")
                    top = cond[-1]
                    if word == "else":
                        top[2] = top[0] and not top[1]
                        top[1] = top[1] or top[2]
                    else:
                        want = top[0] and not top[1] and self.eval(stmt.operands) != 0
                        top[2] = want
                        top[1] = top[1] or want
                    active = top[2]
                    continue
                if word in ("endif", "endc"):
                    if not cond:
                        raise AsmError(f"{word} without if")
                    cond.pop()
                    active = cond[-1][2] if cond else True
                    continue
                if not active:
                    continue
                # ---- definitions that span several lines -------------------
                if word == "macro":
                    name = stmt.label or (stmt.operands.split()[0] if stmt.operands.strip() else "")
                    if not name:
                        raise AsmError("macro without a name")
                    body, i = self._capture(lines, i, "macro", "endm")
                    self.macros[name.lower()] = (body, ln)
                    continue
                if word == "rept":
                    count = self.eval(stmt.operands)
                    body, i = self._capture(lines, i, "rept", "endr")
                    if count < 0:
                        self.soft_error("negative REPT count")
                        count = 0
                    for _ in range(count):
                        self.serial += 1
                        expanded = [self._substitute(b, [], None, self.serial) for b in body]
                        self._process(expanded)
                    continue
                if word in ("endm", "endr"):
                    raise AsmError(f"{word} without a matching {'macro' if word == 'endm' else 'rept'}")
                # ---- ordinary statements ---------------------------------
                start_pc = self.pc
                self._stmt_bytes = bytearray()
                self._statement(stmt, ln)
                if self.want_listing:
                    self.listing.append((start_pc, bytes(self._stmt_bytes), ln))
            except _EndOfSource:
                raise
            except AsmError as exc:
                self.diagnostics.append(self._fmt(self.cur, str(exc)))
        if cond:
            self.diagnostics.append(self._fmt(lines[-1], "missing endif at the end of the file or macro"))

    def _capture(self, lines: list[SrcLine], i: int, opener: str, closer: str) -> tuple[list[SrcLine], int]:
        """Collect the body lines up to the matching closer; return (body, next index)."""
        depth = 1
        body: list[SrcLine] = []
        start = lines[i - 1]
        while i < len(lines):
            ln = lines[i]
            i += 1
            try:
                stmt = self.parse_statement(ln.text)
            except AsmError:
                stmt = None
            if stmt is not None and stmt.mnemonic is not None:
                if stmt.mnemonic == opener:
                    depth += 1
                elif stmt.mnemonic == closer:
                    depth -= 1
                    if depth == 0:
                        return body, i
            body.append(ln)
        raise AsmError(f"{opener} at {start.file}:{start.line} has no matching {closer}")

    def _substitute(self, ln: SrcLine, args: list[str], suffix: Optional[str], serial: int,
                    via: tuple[str, ...] = ()) -> SrcLine:
        text = ln.text
        if "\\" in text:
            def repl(m: re.Match) -> str:
                c = m.group(1)
                if c == "@":
                    return f"_{serial:03d}"
                if c == "\\":
                    return "\\"
                k = int(c)
                if k == 0:
                    return suffix or ""
                return args[k - 1] if k <= len(args) else ""
            text = _SUBST_RE.sub(repl, text)
        return SrcLine(ln.file, ln.line, text, serial, via or ln.via)

    def _expand_macro(self, name: str, stmt: Stmt, call: SrcLine) -> None:
        body, defined_at = self.macros[name]
        if self._macro_depth >= MAX_MACRO_DEPTH:
            raise AsmError(f"macros nested more than {MAX_MACRO_DEPTH} deep (recursion?)")
        args = split_operands(stmt.operands)
        self.serial += 1
        serial = self.serial
        via = call.via + (f"in macro {name!r} called from {call.file}:{call.line}",)
        expanded = [self._substitute(b, args, stmt.suffix, serial, via) for b in body]
        saved = self.symbols.get("narg"), self.sym_kind.get("narg")
        self.symbols["narg"], self.sym_kind["narg"] = len(args), "set"
        self._macro_depth += 1
        try:
            self._process(expanded)
        finally:
            self._macro_depth -= 1
            if saved[0] is None:
                self.symbols.pop("narg", None)
                self.sym_kind.pop("narg", None)
            else:
                self.symbols["narg"], self.sym_kind["narg"] = saved  # type: ignore[assignment]
        self.cur = call

    def _statement(self, stmt: Stmt, ln: SrcLine) -> None:
        word = stmt.mnemonic
        # `label equ ...`: a binding, not a code label
        if word in self._assign_set and word in self.directives:
            self.directives[word](stmt)
            return
        if stmt.label:
            self._define(stmt.label, self.pc, "label")
            if not stmt.label.startswith("."):
                self.scope = stmt.label
        if word is None:
            return
        if word in self.macros:
            self._expand_macro(word, stmt, ln)
            return
        handler = self.directives.get(word)
        if handler is not None:
            handler(stmt)
            return
        code = self.encode(word, stmt.suffix, split_operands(stmt.operands))
        self.emit(code)

    # ------------------------------------------------------ subclass hooks --

    def encode(self, mnemonic: str, suffix: Optional[str], operands: list[str]) -> bytes:  # pragma: no cover
        raise NotImplementedError

    # ----------------------------------------------------------- directives --

    def _d_assign(self, stmt: Stmt) -> None:
        if not stmt.label:
            raise AsmError(f"{stmt.mnemonic} needs a name before it")
        kind = "set" if stmt.mnemonic in self.SET_WORDS else "equ"
        self._define(stmt.label, self.eval(stmt.operands), kind)

    def _d_org(self, stmt: Stmt) -> None:
        address = self.eval(stmt.operands)
        if address < 0:
            raise AsmError(f"org address {address} is negative")
        self.pc = address
        self._start_segment(address)

    def _d_end(self, stmt: Stmt) -> None:
        raise _EndOfSource()

    def _d_align(self, stmt: Stmt) -> None:
        args = split_operands(stmt.operands)
        if not args or len(args) > 2:
            raise AsmError("align needs a boundary and an optional fill byte")
        boundary = self.eval(args[0])
        fill = self.eval(args[1]) if len(args) > 1 else 0
        if boundary <= 0:
            self.soft_error(f"align boundary {boundary} must be positive")
            return
        self.emit(bytes([fill & 0xFF]) * (-self.pc % boundary))

    def _d_include(self, stmt: Stmt) -> None:
        name = parse_string_literal(stmt.operands.strip())
        if name is None:
            name = stmt.operands.strip()
        if not name:
            raise AsmError("include needs a file name")
        if self._depth >= MAX_INCLUDE_DEPTH:
            raise AsmError(f"includes nested more than {MAX_INCLUDE_DEPTH} deep (recursive include?)")
        path = self.find_include(name, self.cur.file)
        lines = self.read_source(path)
        site = self.cur
        self._depth += 1
        try:
            self._process([SrcLine(l.file, l.line, l.text, l.serial, site.via) for l in lines])
        finally:
            self._depth -= 1
        self.cur = site

    def _d_incbin(self, stmt: Stmt) -> None:
        args = split_operands(stmt.operands)
        if not args or len(args) > 3:
            raise AsmError("incbin needs a file name, an optional offset and an optional length")
        name = parse_string_literal(args[0]) or args[0]
        path = self.find_include(name, self.cur.file)
        data = path.read_bytes()
        skip = self.eval(args[1]) if len(args) > 1 else 0
        length = self.eval(args[2]) if len(args) > 2 else len(data) - skip
        if skip < 0 or length < 0 or skip + length > len(data):
            raise AsmError(f"incbin range {skip}+{length} is outside {path} ({len(data)} bytes)")
        self.emit(data[skip:skip + length])

    def _unit(self, stmt: Stmt) -> int:
        unit = self.DATA_DIRECTIVES[stmt.mnemonic][1]  # type: ignore[index]
        if unit is not None:
            if stmt.suffix:
                raise AsmError(f"{stmt.mnemonic} takes no size suffix")
            return unit
        sizes = {None: self.DEFAULT_UNIT, "b": 1, "w": 2, "l": 4}
        if stmt.suffix not in sizes:
            raise AsmError(f"unknown size .{stmt.suffix} for {stmt.mnemonic}")
        return sizes[stmt.suffix]

    def check_alignment(self, unit: int, what: str) -> None:
        if self.ENDIAN == "big" and unit > 1 and self.pc & 1:
            raise AsmError(f"{what}.{'w' if unit == 2 else 'l'} at the odd address ${self.pc:X}; use `even`")

    def _d_dc(self, stmt: Stmt) -> None:
        unit = self._unit(stmt)
        items = split_operands(stmt.operands)
        if not items or "" in items:
            raise AsmError(f"{stmt.mnemonic} needs a comma-separated list of values")
        self.check_alignment(unit, stmt.mnemonic)
        out = bytearray()
        for item in items:
            text = parse_string_literal(item) if unit == 1 else None
            if text is not None:
                for ch in text:
                    if ord(ch) > 255:
                        raise AsmError(f"character {ch!r} does not fit in a byte")
                out += text.encode("latin-1")
            else:
                out += self.pack(self.eval(item), unit)
        self.emit(bytes(out))

    def _d_ds(self, stmt: Stmt) -> None:
        unit = self._unit(stmt)
        args = split_operands(stmt.operands)
        if not args or len(args) > 2:
            raise AsmError(f"{stmt.mnemonic} needs a count and an optional fill value")
        count = self.eval(args[0])
        if count < 0:
            self.soft_error(f"negative reservation size {count}")
            count = 0
        self.check_alignment(unit, stmt.mnemonic)
        fill = self.pack(self.eval(args[1]), unit) if len(args) > 1 else bytes(unit)
        self.emit(fill * count)

    def _d_dcb(self, stmt: Stmt) -> None:
        unit = self._unit(stmt)
        args = split_operands(stmt.operands)
        if len(args) != 2:
            raise AsmError(f"{stmt.mnemonic} needs a count and a value")
        count = self.eval(args[0])
        if count < 0:
            self.soft_error(f"negative block size {count}")
            count = 0
        self.check_alignment(unit, stmt.mnemonic)
        self.emit(self.pack(self.eval(args[1]), unit) * count)

    # -------------------------------------------------------------- results --

    def build_image(self, base: Optional[int] = None, size: Optional[int] = None, fill: int = 0) -> bytes:
        """Compose the flat image from the segments of the final pass."""
        segs = sorted((s for s in self.segments if s.data), key=lambda s: s.start)
        if not segs:
            if size is None:
                return b""
            return bytes([fill]) * size
        if base is None:
            base = next(seg.start for seg in self.segments if seg.data)  # the first org, in program order
        end = base
        previous_end = None
        image = bytearray()
        for seg in segs:
            if seg.start < base:
                raise AssemblyFailed([f"error: code at ${seg.start:X} is below the image base ${base:X}"])
            if previous_end is not None and seg.start < previous_end:
                raise AssemblyFailed([f"error: segments overlap at ${seg.start:X}"])
            image += bytes([fill]) * (seg.start - base - len(image))
            image += seg.data
            previous_end = seg.start + len(seg.data)
            end = previous_end
        if size is not None:
            if len(image) > size:
                raise AssemblyFailed([f"error: the code ends at ${end:X}, {len(image)} bytes from ${base:X}, "
                                      f"which overflows the {size}-byte image by {len(image) - size} bytes"])
            image += bytes([fill]) * (size - len(image))
        return bytes(image)

    def format_listing(self) -> str:
        out = []
        for pc, data, ln in self.listing:
            shown = data[:8]
            hexa = shown.hex().upper()
            if len(data) > 8:
                hexa += f"..(+{len(data) - 8})"
            where = f"{pc:08X}" if data else " " * 8
            out.append(f"{where}  {hexa:<18}  {ln.line:5d}  {ln.text}")
        return "\n".join(out) + "\n"

    def format_map(self) -> str:
        rows = sorted(self._snapshot().items(), key=lambda kv: (kv[1] & 0xFFFFFFFF, kv[0]))
        return "".join(f"{value & 0xFFFFFFFF:08X} {'L' if self.sym_kind[name] == 'label' else 'E'} {name}\n"
                       for name, value in rows if name != "narg")


# --------------------------------------------------------------------------- #
# Command line
# --------------------------------------------------------------------------- #


def _int_arg(text: str) -> int:
    return int(text.replace("$", "0x", 1) if text.startswith("$") else text, 0)


def run_cli(asm_class: type[Assembler], argv: Optional[list[str]], description: str) -> int:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("source", help="assembly source file")
    ap.add_argument("-o", "--output", help="binary image to write (default: source with .bin)")
    ap.add_argument("--list", dest="listing", help="write a listing file")
    ap.add_argument("--map", dest="symbol_map", help="write a symbol map")
    ap.add_argument("--base", type=_int_arg, help="address of the first image byte (default: the first org)")
    ap.add_argument("--size", type=_int_arg, help="pad the image to this many bytes; error if the code is larger")
    ap.add_argument("--fill", type=_int_arg, default=0, help="byte used for padding and gaps (default 0)")
    ap.add_argument("-I", dest="include_dirs", action="append", default=[], help="include search directory")
    ap.add_argument("-D", dest="defines", action="append", default=[], metavar="SYM[=VAL]",
                    help="define a symbol (value defaults to 1)")
    args = ap.parse_args(argv)
    defines: dict[str, str] = {}
    for item in args.defines:
        name, _, value = item.partition("=")
        defines[name] = value or "1"
    if not 0 <= args.fill <= 255:
        ap.error("--fill must be a byte value")
    asm = asm_class(include_dirs=args.include_dirs, defines=defines, want_listing=bool(args.listing))
    try:
        asm.assemble_file(args.source)
        image = asm.build_image(args.base, args.size, args.fill)
    except AssemblyFailed as failure:
        shown = failure.diagnostics[:MAX_ERRORS_SHOWN]
        print("\n".join(shown), file=sys.stderr)
        if len(failure.diagnostics) > len(shown):
            print(f"... and {len(failure.diagnostics) - len(shown)} more", file=sys.stderr)
        return 1
    out = Path(args.output) if args.output else Path(args.source).with_suffix(".bin")
    out.write_bytes(image)
    if args.listing:
        Path(args.listing).write_text(asm.format_listing(), encoding="latin-1")
    if args.symbol_map:
        Path(args.symbol_map).write_text(asm.format_map(), encoding="latin-1")
    return 0
