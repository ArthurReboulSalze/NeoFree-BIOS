#!/usr/bin/env python3
"""asm68k - a Motorola 68000 assembler (the original 68000 only, no 68010+).

Usage:  python tools/asm68k.py src.s -o out.bin [--list out.lst] [--map out.map]
                               [--base 0] [--size N] [--fill 0xFF] [-I dir] [-D SYM=VAL]

Written from the Motorola M68000 Family Programmer's Reference Manual.  The
engine (macros, expressions, directives, passes, image, listing) is in
asmcore.py; this file holds the instruction set.  See tools/README.md.

MIT licence, see ../LICENSE.
"""

from __future__ import annotations

import re
import struct
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from asmcore import Assembler, AsmError, run_cli, split_operands  # noqa: E402

# --------------------------------------------------------------------------- #
# Operand model
# --------------------------------------------------------------------------- #

# Addressing-mode kinds (the strings are only labels; the encodings are in MODE_FIELDS).
D, A, AI, PI, PD, DI, IX, AW, AL, PCD, PCX, IM = (
    "D", "A", "AI", "PI", "PD", "DI", "IX", "AW", "AL", "PCD", "PCX", "IM")
SR, CCR, USP, LIST = "SR", "CCR", "USP", "LIST"

#: (mode, register) of the kinds that carry a register number in the EA field.
MODE_NUMBER = {D: 0, A: 1, AI: 2, PI: 3, PD: 4, DI: 5, IX: 6}
#: (mode 7, register field) of the kinds without one.
MODE7_REG = {AW: 0, AL: 1, PCD: 2, PCX: 3, IM: 4}

ALL = frozenset({D, A, AI, PI, PD, DI, IX, AW, AL, PCD, PCX, IM})
DATA = ALL - {A}
ALT_DATA = frozenset({D, AI, PI, PD, DI, IX, AW, AL})
MEM_ALT = ALT_DATA - {D}
ALTERABLE = ALT_DATA | {A}
CONTROL = frozenset({AI, DI, IX, AW, AL, PCD, PCX})
CONTROL_ALT = frozenset({AI, DI, IX, AW, AL})

_REG = r"(?:[dD][0-7]|[aA][0-7]|[sS][pP])"
_LIST_RE = re.compile(rf"^{_REG}(?:\s*-\s*{_REG})?(?:\s*/\s*{_REG}(?:\s*-\s*{_REG})?)*$")
_AN_RE = re.compile(r"^(?:[aA]([0-7])|[sS][pP])$")
_DN_RE = re.compile(r"^[dD]([0-7])$")
_INDEX_RE = re.compile(r"^([dDaA][0-7]|[sS][pP])(?:\.([wWlL]))?(?:\*1)?$")
_ABS_SIZE_RE = re.compile(r"^(.+)\.([wWlL])$", re.S)


@dataclass(frozen=True)
class Op:
    """A parsed operand.  Expressions stay as text: they are evaluated at encoding time."""

    kind: str
    text: str
    reg: int = 0  # register number for D/A/AI/PI/PD/DI/IX
    expr: str = ""  # displacement, address or immediate expression
    xreg: int = 0  # index register 0-7 = D0-D7, 8-15 = A0-A7
    xlong: bool = False  # index register used as .L


def _reg_number(text: str) -> int:
    """0-7 for Dn, 8-15 for An/SP."""
    t = text.lower()
    return 15 if t == "sp" else int(t[1]) + (8 if t[0] == "a" else 0)


def _last_group(text: str) -> Optional[tuple[int, int]]:
    """Positions of the parenthesis group that ends `text`, or None."""
    if not text.endswith(")"):
        return None
    depth = 0
    for i in range(len(text) - 1, -1, -1):
        if text[i] == ")":
            depth += 1
        elif text[i] == "(":
            depth -= 1
            if depth == 0:
                return i, len(text) - 1
    return None


@lru_cache(maxsize=None)
def parse_operand(text: str) -> Op:
    """Classify one operand text.  Raises AsmError for an empty or malformed operand."""
    t = text.strip()
    if not t:
        raise AsmError("empty operand")
    low = t.lower()
    if low == "sr":
        return Op(SR, t)
    if low == "ccr":
        return Op(CCR, t)
    if low == "usp":
        return Op(USP, t)
    if t[0] == "#":
        return Op(IM, t, expr=t[1:].strip())
    m = _DN_RE.match(t)
    if m:
        return Op(D, t, reg=int(m.group(1)))
    m = _AN_RE.match(t)
    if m:
        return Op(A, t, reg=7 if m.group(1) is None else int(m.group(1)))
    if _LIST_RE.match(t) and ("/" in t or "-" in t):
        return Op(LIST, t)
    m = re.match(r"^\(\s*([aAsS][0-7pP])\s*\)(\+?)$", t)
    if m and _AN_RE.match(m.group(1)):
        reg = _AN_RE.match(m.group(1))
        n = 7 if reg.group(1) is None else int(reg.group(1))  # type: ignore[union-attr]
        return Op(PI if m.group(2) else AI, t, reg=n)
    m = re.match(r"^-\(\s*([aAsS][0-7pP])\s*\)$", t)
    if m and _AN_RE.match(m.group(1)):
        reg = _AN_RE.match(m.group(1))
        return Op(PD, t, reg=7 if reg.group(1) is None else int(reg.group(1)))  # type: ignore[union-attr]
    group = _last_group(t)
    if group:
        op = _parse_indexed(t, group)
        if op:
            return op
    # An absolute address: expr, expr.w, expr.l (forms with parentheses are plain expressions)
    m = _ABS_SIZE_RE.match(t)
    if m:
        return Op(AW if m.group(2).lower() == "w" else AL, t, expr=m.group(1).strip())
    return Op(AL, t, expr=t)


def _parse_indexed(t: str, group: tuple[int, int]) -> Optional[Op]:
    """Parse d(An), d(An,Xn), d(PC), d(PC,Xn) and their (d,An,...) forms; None if not one."""
    open_, close = group
    prefix = t[:open_].strip()
    parts = split_operands(t[open_ + 1:close])
    base_at = None
    for pos, part in enumerate(parts[:2]):
        if _AN_RE.match(part) or part.lower() == "pc":
            base_at = pos
            break
    if base_at is None:
        return None
    if base_at == 0:
        disp, rest = prefix, parts[1:]
    elif base_at == 1 and not prefix:
        disp, rest = parts[0], parts[2:]
    else:
        raise AsmError(f"malformed addressing mode {t!r}")
    if len(rest) > 1:
        raise AsmError(f"malformed addressing mode {t!r}")
    base = parts[base_at]
    xreg, xlong, indexed = 0, False, False
    if rest:
        m = _INDEX_RE.match(rest[0])
        if not m:
            raise AsmError(f"bad index register {rest[0]!r} in {t!r} (scale factors are 68020 features)")
        xreg, xlong, indexed = _reg_number(m.group(1)), (m.group(2) or "w").lower() == "l", True
    if base.lower() == "pc":
        return Op(PCX if indexed else PCD, t, expr=disp or "0", xreg=xreg, xlong=xlong)
    reg = 7 if _AN_RE.match(base).group(1) is None else int(_AN_RE.match(base).group(1))  # type: ignore[union-attr]
    if indexed:
        return Op(IX, t, reg=reg, expr=disp or "0", xreg=xreg, xlong=xlong)
    if disp:
        return Op(DI, t, reg=reg, expr=disp)
    return Op(AI, t, reg=reg)


# --------------------------------------------------------------------------- #
# Instruction tables
# --------------------------------------------------------------------------- #

SIZE_BYTES = {"b": 1, "w": 2, "l": 4}
SIZE_FIELD = {1: 0, 2: 1, 4: 2}  # the usual bits 7-6 of the opcode word

# Condition codes of Bcc/DBcc/Scc (0 and 1 are BRA/BSR as branches).
CONDITIONS = {
    "t": 0, "f": 1, "hi": 2, "ls": 3, "cc": 4, "hs": 4, "cs": 5, "lo": 5, "ne": 6, "eq": 7,
    "vc": 8, "vs": 9, "pl": 10, "mi": 11, "ge": 12, "lt": 13, "gt": 14, "le": 15,
}

NO_OPERAND = {  # instruction -> opcode word
    "nop": 0x4E71, "rts": 0x4E75, "rte": 0x4E73, "rtr": 0x4E77, "reset": 0x4E70,
    "trapv": 0x4E76, "illegal": 0x4AFC,
}

UNARY = {"negx": 0x4000, "clr": 0x4200, "neg": 0x4400, "not": 0x4600, "tst": 0x4A00}

# add / sub / cmp families: register-form base, immediate-form, quick-form, extended-form
ARITH = {
    "add": dict(base=0xD000, imm=0x0600, quick=0x5000, ext=0xD100),
    "sub": dict(base=0x9000, imm=0x0400, quick=0x5100, ext=0x9100),
    "cmp": dict(base=0xB000, imm=0x0C00, quick=None, ext=None),
}
# and / or / eor: <ea>,Dn base, Dn,<ea> base, immediate base
LOGIC = {
    "and": (0xC000, 0xC100, 0x0200),
    "or": (0x8000, 0x8100, 0x0000),
    "eor": (None, 0xB100, 0x0A00),
}
IMMEDIATE = {  # explicit "...I" mnemonics -> family
    "addi": "add", "subi": "sub", "cmpi": "cmp", "andi": "and", "ori": "or", "eori": "eor",
}
# shifts and rotates: type field of the opcode
SHIFTS = {"as": 0, "ls": 1, "rox": 2, "ro": 3}
BITOPS = {"btst": 0, "bchg": 1, "bclr": 2, "bset": 3}
MULDIV = {"mulu": 0xC0C0, "muls": 0xC1C0, "divu": 0x80C0, "divs": 0x81C0}

# Instructions of the 68010 and later: refused with a precise message.
LATER_CPU = frozenset(
    "movec moves rtd bkpt extb trapt trapf traphi trapls trapcc trapcs trapne trapeq trapvc trapvs trappl trapmi "
    "trapge traplt trapgt traple cas cas2 cmp2 chk2 pack unpk bfchg bfclr bfexts bfextu bfffo bfins bfset bftst "
    "callm rtm divsl divul fmove fadd fsub fmul fdiv fabs fneg fsqrt fcmp ftst fbcc fnop pflush ptest "
    "cpusha cpushl cinva cinvl move16 lpstop".split())


class Asm68k(Assembler):
    """The 68000 assembler."""

    NAME = "asm68k"
    ENDIAN = "big"
    SIZE_SUFFIX = True
    STAR_COMMENTS = True
    DATA_DIRECTIVES = {"dc": ("dc", None), "ds": ("ds", None), "dcb": ("dcb", None)}
    DEFAULT_UNIT = 2
    ASSIGN_WORDS = ("equ",)
    SET_WORDS = ("set",)

    def __init__(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        self._table: dict[str, Callable[[str, Optional[str], list[Op]], int]] = {}
        self._build_table()
        self.MNEMONICS = frozenset(self._table)  # type: ignore[misc]
        super().__init__(*args, **kwargs)
        self.reglists: dict[str, int] = {}
        self.directives["reg"] = self._d_reg
        self.directives["even"] = self._d_even
        self._ext = bytearray()

    # ------------------------------------------------------------- the table --

    def _build_table(self) -> None:
        t = self._table
        for name in NO_OPERAND:
            t[name] = self._h_noop
        for name in UNARY:
            t[name] = self._h_unary
        for name in ("add", "sub", "cmp"):
            t[name] = self._h_arith
        for name in ("adda", "suba", "cmpa"):
            t[name] = self._h_arith_a
        for name in IMMEDIATE:
            t[name] = self._h_immediate
        for name in ("addq", "subq"):
            t[name] = self._h_quick
        for name in ("addx", "subx", "abcd", "sbcd"):
            t[name] = self._h_extended
        for name in LOGIC:
            t[name] = self._h_logic
        for kind in SHIFTS:
            t[kind + "l"] = t[kind + "r"] = self._h_shift
        for name in BITOPS:
            t[name] = self._h_bitop
        for name in MULDIV:
            t[name] = self._h_muldiv
        for name in ("move", "movea", "moveq", "movem", "movep", "lea", "pea", "link", "unlk", "exg", "swap",
                     "ext", "tas", "nbcd", "chk", "jmp", "jsr", "trap", "stop", "cmpm"):
            t[name] = getattr(self, "_h_" + name)
        for cc, code in CONDITIONS.items():
            if code >= 2:
                t["b" + cc] = self._h_branch
            t["db" + cc] = self._h_dbcc
            t["s" + cc] = self._h_scc
        t["bra"] = t["bsr"] = self._h_branch
        t["dbra"] = self._h_dbcc

    # ----------------------------------------------------------- the encoder --

    def encode(self, mnemonic: str, suffix: Optional[str], operands: list[str]) -> bytes:
        handler = self._table.get(mnemonic)
        if handler is None:
            if mnemonic in LATER_CPU:
                raise AsmError(f"{mnemonic!r} is not a 68000 instruction (68010 or later)")
            raise AsmError(f"unknown instruction or directive {mnemonic!r}")
        if self.pc & 1:
            raise AsmError(f"instruction at the odd address ${self.pc:X}; use `even`")
        ops = [parse_operand(t) for t in operands]
        self._ext = bytearray()
        word = handler(mnemonic, suffix, ops)
        return struct.pack(">H", word) + bytes(self._ext)

    # ---------------------------------------------------- operand utilities --

    def _count(self, mn: str, ops: list[Op], n: int) -> list[Op]:
        if len(ops) != n:
            raise AsmError(f"{mn} takes {n} operand{'s' if n != 1 else ''}, found {len(ops)}")
        return ops

    def _size(self, mn: str, suffix: Optional[str], allowed: tuple[int, ...], default: int) -> int:
        if suffix is None:
            return default
        if suffix not in SIZE_BYTES:
            raise AsmError(f"unknown size .{suffix} on {mn}")
        size = SIZE_BYTES[suffix]
        if size not in allowed:
            names = "/".join(f".{k}" for k, v in SIZE_BYTES.items() if v in allowed)
            raise AsmError(f"{mn} cannot have size .{suffix} (allowed: {names})")
        return size

    def _ea(self, op: Op, size: int, allowed: frozenset[str], mn: str) -> tuple[int, int]:
        """Check `op` against `allowed`, append its extension words, return (mode, register)."""
        kind = op.kind
        if kind not in allowed:
            raise AsmError(f"{mn}: operand {op.text!r} is not an allowed addressing mode here")
        if kind in MODE_NUMBER:
            mode, reg = MODE_NUMBER[kind], op.reg
        else:
            mode, reg = 7, MODE7_REG[kind]
        ext = self._ext
        if kind == DI:
            ext += self.pack16(self.eval(op.expr))
        elif kind == IX:
            ext += self._brief_extension(op, self.eval(op.expr))
        elif kind == AW:
            v = self.eval(op.expr)
            # A short address is a sign-extended 16-bit field: $0000-$7FFF reach the low
            # 32 KB, $8000-$FFFF (or $FFFF8000-$FFFFFFFF) the top 32 KB of the address space.
            if not (-0x8000 <= v <= 0xFFFF or 0xFFFF8000 <= v <= 0xFFFFFFFF):
                self.soft_error(f"{v:#x} is not reachable with an absolute short address (use the .l form)")
            ext += struct.pack(">H", v & 0xFFFF)
        elif kind == AL:
            ext += self.pack(self.eval(op.expr), 4)
        elif kind == PCD:
            disp = self.eval(op.expr) - (self.pc + 2 + len(ext))
            ext += self.pack16(disp, "PC-relative displacement")
        elif kind == PCX:
            disp = self.eval(op.expr) - (self.pc + 2 + len(ext))
            ext += self._brief_extension(op, disp)
        elif kind == IM:
            self._immediate(op, size)
        return mode, reg

    def _field(self, op: Op, size: int, allowed: frozenset[str], mn: str) -> int:
        mode, reg = self._ea(op, size, allowed, mn)
        return mode << 3 | reg

    def pack16(self, value: int, what: str = "displacement") -> bytes:
        self.check_range(value, -0x8000, 0x7FFF, what)
        return struct.pack(">H", value & 0xFFFF)

    def _brief_extension(self, op: Op, disp: int) -> bytes:
        self.check_range(disp, -128, 127, "index displacement")
        return struct.pack(">H", op.xreg << 12 | int(op.xlong) << 11 | disp & 0xFF)

    def _immediate(self, op: Op, size: int) -> None:
        """Append the immediate data of an operation of `size` bytes."""
        value = self.eval(op.expr)
        if size == 4:
            self._ext += self.pack(value, 4)
        elif size == 2:
            self.check_range(value, -0x8000, 0xFFFF, "16-bit immediate")
            self._ext += struct.pack(">H", value & 0xFFFF)
        else:
            self.check_range(value, -0x80, 0xFF, "8-bit immediate")
            self._ext += struct.pack(">H", value & 0xFF)

    def _need_kind(self, mn: str, op: Op, kind: str, what: str) -> Op:
        if op.kind != kind:
            raise AsmError(f"{mn}: {what} must be {self._kind_name(kind)}, found {op.text!r}")
        return op

    @staticmethod
    def _kind_name(kind: str) -> str:
        return {D: "a data register", A: "an address register", IM: "an immediate (#value)"}.get(kind, kind)

    # --------------------------------------------------------------- handlers --
    # Each handler returns the opcode word; extension words were appended to self._ext.

    def _h_noop(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        self._count(mn, ops, 0)
        if suf:
            raise AsmError(f"{mn} takes no size")
        return NO_OPERAND[mn]

    def _h_unary(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (op,) = self._count(mn, ops, 1)
        size = self._size(mn, suf, (1, 2, 4), 2)
        return UNARY[mn] | SIZE_FIELD[size] << 6 | self._field(op, size, ALT_DATA, mn)

    def _h_move(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        if dst.kind == SR:
            self._size(mn, suf, (2,), 2)
            return 0x46C0 | self._field(src, 2, DATA, mn)
        if dst.kind == CCR:
            self._size(mn, suf, (2,), 2)
            return 0x44C0 | self._field(src, 2, DATA, mn)
        if src.kind == SR:
            self._size(mn, suf, (2,), 2)
            return 0x40C0 | self._field(dst, 2, ALT_DATA, mn)
        if src.kind == CCR:
            raise AsmError("move from CCR is a 68010 instruction")
        if dst.kind == USP:
            self._size(mn, suf, (4,), 4)
            return 0x4E60 | self._need_kind(mn, src, A, "the source").reg
        if src.kind == USP:
            self._size(mn, suf, (4,), 4)
            return 0x4E68 | self._need_kind(mn, dst, A, "the destination").reg
        size = self._size(mn, suf, (1, 2, 4), 2)
        if dst.kind == A:
            return self._movea(mn, size, src, dst)
        code = {1: 1, 2: 3, 4: 2}[size]
        sfield = self._field(src, size, DATA if size == 1 else ALL, mn)
        dmode, dreg = self._ea(dst, size, ALT_DATA, mn)
        return code << 12 | dreg << 9 | dmode << 6 | sfield

    def _movea(self, mn: str, size: int, src: Op, dst: Op) -> int:
        if size == 1:
            raise AsmError(f"{mn} has no byte size")
        self._need_kind(mn, dst, A, "the destination")
        return {2: 3, 4: 2}[size] << 12 | dst.reg << 9 | 1 << 6 | self._field(src, size, ALL, mn)

    def _h_movea(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        return self._movea(mn, self._size(mn, suf, (2, 4), 2), src, dst)

    def _h_moveq(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        self._size(mn, suf, (4,), 4)
        self._need_kind(mn, src, IM, "the source")
        self._need_kind(mn, dst, D, "the destination")
        value = self.eval(src.expr)
        self.check_range(value, -128, 127, "moveq data (the CPU extends its sign: 128 to 255 would load a negative number)")
        return 0x7000 | dst.reg << 9 | value & 0xFF

    def _regmask(self, op: Op) -> int:
        """Bit i = register i (D0..D7 = 0..7, A0..A7 = 8..15) of a register or list operand."""
        if op.kind == D:
            return 1 << op.reg
        if op.kind == A:
            return 1 << (8 + op.reg)
        if op.kind == AL and op.expr in self.reglists:
            return self.reglists[op.expr]
        if op.kind != LIST:
            raise AsmError(f"{op.text!r} is not a register list")
        return self._parse_reglist(op.text)

    @staticmethod
    def _parse_reglist(text: str) -> int:
        mask = 0
        for item in text.split("/"):
            lo, _, hi = item.partition("-")
            first = _reg_number(lo.strip())
            last = _reg_number(hi.strip()) if hi else first
            if first > last:
                raise AsmError(f"register range {item.strip()!r} is backwards")
            for n in range(first, last + 1):
                mask |= 1 << n
        return mask

    def _is_reglist(self, op: Op) -> bool:
        return op.kind in (D, A, LIST) or (op.kind == AL and op.expr in self.reglists)

    def _h_movem(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        a, b = self._count(mn, ops, 2)
        size = self._size(mn, suf, (2, 4), 2)
        sbit = 0x40 if size == 4 else 0
        a_list, b_list = self._is_reglist(a), self._is_reglist(b)
        if a_list and not b_list:  # registers to memory
            mask = self._regmask(a)
            if b.kind == PD:  # predecrement stores the mask reversed
                mask = int(f"{mask:016b}"[::-1], 2)
            self._ext += struct.pack(">H", mask)
            return 0x4880 | sbit | self._field(b, size, CONTROL_ALT | {PD}, mn)
        if b_list and not a_list:  # memory to registers
            self._ext += struct.pack(">H", self._regmask(b))
            return 0x4C80 | sbit | self._field(a, size, CONTROL | {PI}, mn)
        raise AsmError("movem needs a register list on one side and a memory operand on the other")

    def _h_movep(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        a, b = self._count(mn, ops, 2)
        size = self._size(mn, suf, (2, 4), 2)
        lbit = 0x40 if size == 4 else 0
        if a.kind == D and b.kind in (AI, DI):
            word, dn, mem = 0x0188 | lbit, a, b  # register to memory
        elif b.kind == D and a.kind in (AI, DI):
            word, dn, mem = 0x0108 | lbit, b, a  # memory to register
        else:
            raise AsmError("movep needs a data register and a d(An) operand")
        self._ext += self.pack16(self.eval(mem.expr) if mem.kind == DI else 0)
        return word | dn.reg << 9 | mem.reg

    def _h_lea(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        self._size(mn, suf, (4,), 4)
        self._need_kind(mn, dst, A, "the destination")
        return 0x41C0 | dst.reg << 9 | self._field(src, 4, CONTROL, mn)

    def _h_pea(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (src,) = self._count(mn, ops, 1)
        self._size(mn, suf, (4,), 4)
        return 0x4840 | self._field(src, 4, CONTROL, mn)

    def _h_link(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        reg, disp = self._count(mn, ops, 2)
        self._size(mn, suf, (2,), 2)
        self._need_kind(mn, reg, A, "the first operand")
        self._need_kind(mn, disp, IM, "the displacement")
        self._ext += self.pack16(self.eval(disp.expr), "link displacement")
        return 0x4E50 | reg.reg

    def _h_unlk(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (reg,) = self._count(mn, ops, 1)
        return 0x4E58 | self._need_kind(mn, reg, A, "the operand").reg

    def _h_exg(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        a, b = self._count(mn, ops, 2)
        self._size(mn, suf, (4,), 4)
        if a.kind == b.kind == D:
            return 0xC140 | a.reg << 9 | b.reg
        if a.kind == b.kind == A:
            return 0xC148 | a.reg << 9 | b.reg
        if a.kind == D and b.kind == A:
            return 0xC188 | a.reg << 9 | b.reg
        if a.kind == A and b.kind == D:
            return 0xC188 | b.reg << 9 | a.reg
        raise AsmError("exg needs two registers")

    def _h_swap(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (reg,) = self._count(mn, ops, 1)
        self._size(mn, suf, (2,), 2)
        return 0x4840 | self._need_kind(mn, reg, D, "the operand").reg

    def _h_ext(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (reg,) = self._count(mn, ops, 1)
        size = self._size(mn, suf, (2, 4), 2)
        return (0x4880 if size == 2 else 0x48C0) | self._need_kind(mn, reg, D, "the operand").reg

    def _h_tas(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (op,) = self._count(mn, ops, 1)
        self._size(mn, suf, (1,), 1)
        return 0x4AC0 | self._field(op, 1, ALT_DATA, mn)

    def _h_nbcd(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (op,) = self._count(mn, ops, 1)
        self._size(mn, suf, (1,), 1)
        return 0x4800 | self._field(op, 1, ALT_DATA, mn)

    def _h_chk(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        self._size(mn, suf, (2,), 2)
        self._need_kind(mn, dst, D, "the destination")
        return 0x4180 | dst.reg << 9 | self._field(src, 2, DATA, mn)

    def _h_jmp(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (op,) = self._count(mn, ops, 1)
        if suf:
            raise AsmError(f"{mn} takes no size")
        return (0x4EC0 if mn == "jmp" else 0x4E80) | self._field(op, 4, CONTROL, mn)

    _h_jsr = _h_jmp

    def _h_trap(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (op,) = self._count(mn, ops, 1)
        self._need_kind(mn, op, IM, "the vector")
        vector = self.eval(op.expr)
        self.check_range(vector, 0, 15, "trap vector")
        return 0x4E40 | vector & 15

    def _h_stop(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (op,) = self._count(mn, ops, 1)
        self._need_kind(mn, op, IM, "the operand")
        self._immediate(op, 2)
        return 0x4E72

    def _h_muldiv(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        if suf and suf != "w":
            raise AsmError(f"{mn}.{suf} is a 68020 form; the 68000 has only {mn}.w <ea>,Dn")
        self._need_kind(mn, dst, D, "the destination")
        return MULDIV[mn] | dst.reg << 9 | self._field(src, 2, DATA, mn)

    # ---- arithmetic and logic ------------------------------------------------

    def _h_arith(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        """add, sub, cmp: also dispatches to the A, I and M forms the way assemblers do."""
        src, dst = self._count(mn, ops, 2)
        fam = ARITH[mn]
        if dst.kind == A:
            return self._arith_a(mn, suf, src, dst)
        if src.kind == IM and dst.kind != D:
            return self._immediate_op(mn, suf, src, dst)
        if mn == "cmp" and src.kind == PI and dst.kind == PI:
            return self._cmpm(mn, suf, src, dst)
        size = self._size(mn, suf, (1, 2, 4), 2)
        if dst.kind == D:
            return fam["base"] | dst.reg << 9 | SIZE_FIELD[size] << 6 | self._field(
                src, size, DATA if size == 1 else ALL, mn)
        if src.kind == D and mn != "cmp":
            return fam["base"] | 0x100 | src.reg << 9 | SIZE_FIELD[size] << 6 | self._field(dst, size, MEM_ALT, mn)
        raise AsmError(f"{mn}: one operand must be a data register"
                       + (" (the destination)" if mn == "cmp" else ""))

    def _arith_a(self, mn: str, suf: Optional[str], src: Op, dst: Op) -> int:
        base = ARITH[mn[:3]]["base"]  # add/adda -> add, sub/suba -> sub, cmp/cmpa -> cmp
        size = self._size(mn, suf, (2, 4), 2)
        return base | dst.reg << 9 | (3 if size == 2 else 7) << 6 | self._field(src, size, ALL, mn)

    def _h_arith_a(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        self._need_kind(mn, dst, A, "the destination")
        return self._arith_a(mn, suf, src, dst)

    def _immediate_op(self, mn: str, suf: Optional[str], src: Op, dst: Op) -> int:
        """ADDI/SUBI/CMPI/ANDI/ORI/EORI, including the to-CCR and to-SR forms."""
        family = IMMEDIATE.get(mn, mn)
        base = ARITH[family]["imm"] if family in ARITH else LOGIC[family][2]
        self._need_kind(mn, src, IM, "the source")
        if dst.kind in (SR, CCR):
            if family not in ("and", "or", "eor"):
                raise AsmError(f"{mn} cannot target {dst.text}")
            if dst.kind == SR:
                self._size(mn, suf, (2,), 2)
                self._immediate(src, 2)
                return base | 0x7C
            self._size(mn, suf, (1,), 1)
            self._immediate(src, 1)
            return base | 0x3C
        size = self._size(mn, suf, (1, 2, 4), 2)
        self._immediate(src, size)
        return base | SIZE_FIELD[size] << 6 | self._field(dst, size, ALT_DATA, mn)

    def _h_immediate(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        return self._immediate_op(mn, suf, src, dst)

    def _h_quick(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        self._need_kind(mn, src, IM, "the source")
        size = self._size(mn, suf, (1, 2, 4), 2)
        if dst.kind == A and size == 1:
            raise AsmError(f"{mn}.b cannot target an address register")
        value = self.eval(src.expr)
        self.check_range(value, 1, 8, "quick data")
        return (ARITH[mn[:-1]]["quick"] | (value & 7) << 9 | SIZE_FIELD[size] << 6
                | self._field(dst, size, ALTERABLE, mn))

    def _cmpm(self, mn: str, suf: Optional[str], src: Op, dst: Op) -> int:
        size = self._size(mn, suf, (1, 2, 4), 2)
        return 0xB108 | dst.reg << 9 | SIZE_FIELD[size] << 6 | src.reg

    def _h_cmpm(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        if src.kind != PI or dst.kind != PI:
            raise AsmError("cmpm needs (Ay)+,(Ax)+")
        return self._cmpm(mn, suf, src, dst)

    def _h_extended(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        """addx, subx (sized) and abcd, sbcd (byte): Dy,Dx or -(Ay),-(Ax)."""
        src, dst = self._count(mn, ops, 2)
        base = {"addx": 0xD100, "subx": 0x9100, "abcd": 0xC100, "sbcd": 0x8100}[mn]
        size = self._size(mn, suf, (1, 2, 4) if mn in ("addx", "subx") else (1,), 2 if mn in ("addx", "subx") else 1)
        if src.kind == dst.kind == D:
            rm = 0
        elif src.kind == dst.kind == PD:
            rm = 8
        else:
            raise AsmError(f"{mn} needs Dy,Dx or -(Ay),-(Ax)")
        field = SIZE_FIELD[size] << 6 if mn in ("addx", "subx") else 0
        return base | dst.reg << 9 | field | rm | src.reg

    def _h_logic(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        src, dst = self._count(mn, ops, 2)
        to_dn, to_ea, _imm = LOGIC[mn]
        if src.kind == IM and (dst.kind != D or mn == "eor"):
            return self._immediate_op(mn, suf, src, dst)
        size = self._size(mn, suf, (1, 2, 4), 2)
        if dst.kind == D and to_dn is not None:
            return to_dn | dst.reg << 9 | SIZE_FIELD[size] << 6 | self._field(src, size, DATA, mn)
        if src.kind == D:
            return to_ea | src.reg << 9 | SIZE_FIELD[size] << 6 | self._field(
                dst, size, ALT_DATA if mn == "eor" else MEM_ALT, mn)
        raise AsmError(f"{mn}: one operand must be a data register")

    def _h_shift(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        kind = SHIFTS[mn[:-1]]
        left = mn.endswith("l")
        if len(ops) == 1:  # memory operand, shifted by one, word size
            self._size(mn, suf, (2,), 2)
            return 0xE0C0 | kind << 9 | int(left) << 8 | self._field(ops[0], 2, MEM_ALT, mn)
        count, reg = self._count(mn, ops, 2)
        size = self._size(mn, suf, (1, 2, 4), 2)
        self._need_kind(mn, reg, D, "the destination")
        if count.kind == D:
            ir, cnt = 1, count.reg
        elif count.kind == IM:
            ir, cnt = 0, self.eval(count.expr)
            self.check_range(cnt, 1, 8, "shift count")
            cnt &= 7
        else:
            raise AsmError(f"{mn}: the count must be #1..8 or a data register")
        return 0xE000 | cnt << 9 | int(left) << 8 | SIZE_FIELD[size] << 6 | ir << 5 | kind << 3 | reg.reg

    def _h_bitop(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        bit, dst = self._count(mn, ops, 2)
        kind = BITOPS[mn]
        if dst.kind == D:
            self._size(mn, suf, (4,), 4)
        else:
            self._size(mn, suf, (1,), 1)
        if bit.kind == D:
            allowed = DATA if kind == 0 else ALT_DATA
            return 0x0100 | bit.reg << 9 | kind << 6 | self._field(dst, 1, allowed, mn)
        self._need_kind(mn, bit, IM, "the bit number")
        number = self.eval(bit.expr)
        self.check_range(number, 0, 31 if dst.kind == D else 7, "bit number (a register has 32 bits, a byte of memory 8)")
        self._ext += struct.pack(">H", number & 0xFF)
        allowed = (DATA - {IM}) if kind == 0 else ALT_DATA
        return 0x0800 | kind << 6 | self._field(dst, 1, allowed, mn)

    # ---- branches -------------------------------------------------------------

    def _h_branch(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (target,) = self._count(mn, ops, 1)
        code = 0 if mn == "bra" else 1 if mn == "bsr" else CONDITIONS[mn[1:]]
        if suf not in (None, "s", "b", "w"):
            raise AsmError(f"{mn} cannot have size .{suf} (.s, .b or .w; .l is a 68020 form)")
        before = self._unresolved
        disp = self.eval(target.text) - (self.pc + 2)
        known = self._unresolved == before  # False while a forward reference has no value yet
        if suf in ("s", "b"):
            short = True
            self.check_range(disp, -128, 127, "short branch displacement")
            if disp == 0:
                self.soft_error("a short branch cannot jump to the next instruction (displacement 0); use .w")
        elif suf == "w":
            short = False
        else:
            # Automatic sizing: start short, grow to word when the target is known to be out of
            # reach, never shrink back (this makes the multi-pass iteration converge).
            key = (self.cur.file, self.cur.line, self.cur.serial)
            current = self.sticky.get(key, "s")
            if known and (disp == 0 or not -128 <= disp <= 127):
                current = "w"
            self.sticky[key] = current
            short = current == "s"
        if short:
            return 0x6000 | code << 8 | disp & 0xFF
        self._ext += self.pack16(disp, "branch displacement")
        return 0x6000 | code << 8

    def _h_dbcc(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        reg, target = self._count(mn, ops, 2)
        self._size(mn, suf, (2,), 2)
        self._need_kind(mn, reg, D, "the counter")
        code = 1 if mn == "dbra" else CONDITIONS[mn[2:]]
        self._ext += self.pack16(self.eval(target.text) - (self.pc + 2), "branch displacement")
        return 0x50C8 | code << 8 | reg.reg

    def _h_scc(self, mn: str, suf: Optional[str], ops: list[Op]) -> int:
        (op,) = self._count(mn, ops, 1)
        self._size(mn, suf, (1,), 1)
        return 0x50C0 | CONDITIONS[mn[1:]] << 8 | self._field(op, 1, ALT_DATA, mn)

    # ----------------------------------------------------------- directives --

    def _d_even(self, stmt):  # type: ignore[no-untyped-def]
        if stmt.operands.strip():
            raise AsmError("even takes no operand")
        self.emit(bytes(self.pc & 1))

    def _d_reg(self, stmt):  # type: ignore[no-untyped-def]
        """`name reg d0-d3/a0`: a named register list for MOVEM."""
        if not stmt.label:
            raise AsmError("reg needs a name before it")
        text = stmt.operands.strip()
        op = parse_operand(text)
        self.reglists[stmt.label] = self._regmask(op)


def main(argv: Optional[list[str]] = None) -> int:
    return run_cli(Asm68k, argv, "Motorola 68000 assembler (68000 only)")


if __name__ == "__main__":
    sys.exit(main())
