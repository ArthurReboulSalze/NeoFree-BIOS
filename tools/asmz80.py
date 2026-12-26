#!/usr/bin/env python3
"""asmz80 - a Zilog Z80 assembler (the full documented instruction set).

Usage:  python tools/asmz80.py src.s -o out.bin [--list out.lst] [--map out.map]
                               [--base 0] [--size N] [--fill 0xFF] [-I dir] [-D SYM=VAL]

Written from the Zilog Z80 CPU User Manual (UM0080).  The engine (macros,
expressions, directives, passes, image, listing) is in asmcore.py; this file
holds the instruction set.  See tools/README.md.

MIT licence, see ../LICENSE.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from asmcore import Assembler, AsmError, run_cli  # noqa: E402

# --------------------------------------------------------------------------- #
# Register and condition tables (the numbering of the CPU manual)
# --------------------------------------------------------------------------- #

R8 = {"b": 0, "c": 1, "d": 2, "e": 3, "h": 4, "l": 5, "a": 7}  # code 6 is (HL)
RP = {"bc": 0, "de": 1, "hl": 2, "sp": 3}  # the "dd" pairs
RP_STACK = {"bc": 0, "de": 1, "hl": 2, "af": 3}  # the "qq" pairs (PUSH/POP)
CC = {"nz": 0, "z": 1, "nc": 2, "c": 3, "po": 4, "pe": 5, "p": 6, "m": 7}
PREFIX = {"ix": 0xDD, "iy": 0xFD}

NO_OPERAND = {  # instruction -> opcode bytes
    "nop": "00", "halt": "76", "di": "F3", "ei": "FB", "exx": "D9", "daa": "27", "cpl": "2F",
    "ccf": "3F", "scf": "37", "rlca": "07", "rrca": "0F", "rla": "17", "rra": "1F",
    "neg": "ED44", "retn": "ED45", "reti": "ED4D", "rrd": "ED67", "rld": "ED6F",
    "ldi": "EDA0", "ldir": "EDB0", "ldd": "EDA8", "lddr": "EDB8",
    "cpi": "EDA1", "cpir": "EDB1", "cpd": "EDA9", "cpdr": "EDB9",
    "ini": "EDA2", "inir": "EDB2", "ind": "EDAA", "indr": "EDBA",
    "outi": "EDA3", "otir": "EDB3", "outd": "EDAB", "otdr": "EDBB",
}
ALU = {"add": 0x80, "adc": 0x88, "sub": 0x90, "sbc": 0x98, "and": 0xA0, "xor": 0xA8, "or": 0xB0, "cp": 0xB8}
ROTATES = {"rlc": 0x00, "rrc": 0x08, "rl": 0x10, "rr": 0x18, "sla": 0x20, "sra": 0x28, "srl": 0x38}
BIT_OPS = {"bit": 0x40, "res": 0x80, "set": 0xC0}


@dataclass(frozen=True)
class Op:
    """A classified operand."""

    kind: str  # r, ir, rr, af2, ind, idx, mem, imm
    text: str
    reg: str = ""  # lower-case register name for r/ir/rr/ind/idx
    expr: Optional[str] = None  # value expression for mem/imm; displacement for idx (None: absent)


def _wrapped(t: str) -> bool:
    """True when the whole text is one parenthesised group."""
    if not (t.startswith("(") and t.endswith(")")):
        return False
    depth = 0
    for i, ch in enumerate(t):
        depth += ch == "("
        depth -= ch == ")"
        if depth == 0 and i < len(t) - 1:
            return False
    return depth == 0


_IDX_RE = re.compile(r"^\(\s*(ix|iy)\s*(?:([+-])\s*(.+?))?\s*\)$", re.I)


@lru_cache(maxsize=None)
def parse_operand(text: str) -> Op:
    t = text.strip()
    if not t:
        raise AsmError("empty operand")
    low = t.lower()
    if low in R8:
        return Op("r", t, low)
    if low in ("i", "r"):
        return Op("ir", t, low)
    if low in ("af", "bc", "de", "hl", "sp", "ix", "iy"):
        return Op("rr", t, low)
    if low == "af'":
        return Op("af2", t, "af")
    if _wrapped(t):
        inner = t[1:-1].strip().lower()
        if inner in ("hl", "bc", "de", "sp", "c"):
            return Op("ind", t, inner)
        m = _IDX_RE.match(t)
        if m:
            disp = None
            if m.group(2):
                disp = m.group(3) if m.group(2) == "+" else f"-({m.group(3)})"
            return Op("idx", t, m.group(1).lower(), disp)
        if inner in ("a", "b", "d", "e", "h", "l", "i", "r", "af", "af'"):
            raise AsmError(f"{t}: indirect addressing is only possible through HL, BC, DE, SP, C, IX and IY")
        return Op("mem", t, expr=t[1:-1])
    return Op("imm", t, expr=t)


class AsmZ80(Assembler):
    """The Z80 assembler."""

    NAME = "asmz80"
    ENDIAN = "little"
    SUFFIX_NUMBERS = True
    DATA_DIRECTIVES = {
        "db": ("dc", 1), "defb": ("dc", 1), "defm": ("dc", 1), "dm": ("dc", 1),
        "dw": ("dc", 2), "defw": ("dc", 2),
        "ds": ("ds", 1), "defs": ("ds", 1),
    }
    ASSIGN_WORDS = ("equ",)
    SET_WORDS = ("defl",)  # `set` is the SET b,r instruction on the Z80

    def __init__(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        self._table: dict[str, Callable[[str, list[Op]], bytes]] = {}
        self._build_table()
        self.MNEMONICS = frozenset(self._table)  # type: ignore[misc]
        super().__init__(*args, **kwargs)

    def _build_table(self) -> None:
        t = self._table
        for name in NO_OPERAND:
            t[name] = self._h_noop
        for name in ALU:
            t[name] = self._h_alu
        for name in ROTATES:
            t[name] = self._h_rotate
        for name in BIT_OPS:
            t[name] = self._h_bit
        for name in ("ld", "inc", "dec", "push", "pop", "ex", "jp", "jr", "djnz", "call", "ret", "rst", "im",
                     "in", "out"):
            t[name] = getattr(self, "_h_" + name)

    def encode(self, mnemonic: str, suffix: Optional[str], operands: list[str]) -> bytes:
        handler = self._table.get(mnemonic)
        if handler is None:
            raise AsmError(f"unknown instruction or directive {mnemonic!r}")
        return handler(mnemonic, [parse_operand(t) for t in operands])

    # ------------------------------------------------------------- helpers --

    @staticmethod
    def _count(mn: str, ops: list[Op], *allowed: int) -> None:
        if len(ops) not in allowed:
            want = " or ".join(str(n) for n in allowed)
            raise AsmError(f"{mn} takes {want} operand{'s' if allowed[-1] != 1 else ''}, found {len(ops)}")

    def _imm8(self, expr: str) -> bytes:
        v = self.eval(expr)
        self.check_range(v, -128, 255, "8-bit value")
        return bytes([v & 0xFF])

    def _imm16(self, expr: str) -> bytes:
        v = self.eval(expr)
        self.check_range(v, -32768, 65535, "16-bit value")
        return (v & 0xFFFF).to_bytes(2, "little")

    def _disp(self, op: Op) -> bytes:
        v = self.eval(op.expr) if op.expr else 0
        self.check_range(v, -128, 127, "index displacement")
        return bytes([v & 0xFF])

    def _rel(self, expr: str, length: int) -> bytes:
        """Relative jump operand: target - address of the next instruction."""
        off = self.eval(expr) - (self.pc + length)
        self.check_range(off, -128, 127, "relative jump distance")
        return bytes([off & 0xFF])

    def _rm(self, mn: str, op: Op) -> tuple[bytes, int, bytes]:
        """An 8-bit register, (HL) or (IX+d)/(IY+d): (prefix, 3-bit code, displacement byte)."""
        if op.kind == "r":
            return b"", R8[op.reg], b""
        if op.kind == "ind" and op.reg == "hl":
            return b"", 6, b""
        if op.kind == "idx":
            return bytes([PREFIX[op.reg]]), 6, self._disp(op)
        raise AsmError(f"{mn}: {op.text!r} is not an 8-bit register, (HL), (IX+d) or (IY+d)")

    @staticmethod
    def _is_rm(op: Op) -> bool:
        return op.kind in ("r", "idx") or (op.kind == "ind" and op.reg == "hl")

    @staticmethod
    def _cc(mn: str, op: Op, allowed: tuple[str, ...] = tuple(CC)) -> int:
        name = op.text.lower()
        if name not in allowed:
            raise AsmError(f"{mn}: {op.text!r} is not a valid condition here (allowed: {', '.join(allowed)})")
        return CC[name]

    @staticmethod
    def _is_cc(op: Op) -> bool:
        return op.text.lower() in CC

    # ------------------------------------------------------------ handlers --

    def _h_noop(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 0)
        return bytes.fromhex(NO_OPERAND[mn])

    def _h_alu(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1, 2)
        base = ALU[mn]
        if len(ops) == 2:
            dst, src = ops
            if dst.kind == "rr" and dst.reg in ("hl", "ix", "iy") and mn in ("add", "adc", "sbc"):
                return self._alu16(mn, dst, src)
            if not (dst.kind == "r" and dst.reg == "a"):
                raise AsmError(f"{mn}: the destination must be A (or HL/IX/IY for add/adc/sbc), found {dst.text!r}")
        else:
            src = ops[0]
        if src.kind == "imm":
            return bytes([0xC6 | base & 0x38]) + self._imm8(src.expr or "")
        prefix, code, disp = self._rm(mn, src)
        return prefix + bytes([base | code]) + disp

    def _alu16(self, mn: str, dst: Op, src: Op) -> bytes:
        if src.kind != "rr":
            raise AsmError(f"{mn} {dst.text},{src.text}: the source must be a register pair")
        if dst.reg == "hl":
            if src.reg not in RP:
                raise AsmError(f"{mn} hl: the source must be BC, DE, HL or SP")
            p = RP[src.reg]
            return bytes([0x09 | p << 4]) if mn == "add" else bytes([0xED, (0x4A if mn == "adc" else 0x42) | p << 4])
        if mn != "add":
            raise AsmError(f"{mn} {dst.text}: only ADD exists for the index registers")
        allowed = {"bc": 0, "de": 1, dst.reg: 2, "sp": 3}
        if src.reg not in allowed:
            raise AsmError(f"add {dst.text}: the source must be BC, DE, {dst.reg.upper()} or SP")
        return bytes([PREFIX[dst.reg], 0x09 | allowed[src.reg] << 4])

    def _h_inc(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1)
        (op,) = ops
        step = 0 if mn == "inc" else 1
        if op.kind == "rr":
            if op.reg in PREFIX:
                return bytes([PREFIX[op.reg], 0x23 | step << 3])
            if op.reg not in RP:
                raise AsmError(f"{mn} cannot take {op.text}")
            return bytes([(0x03 | step << 3) | RP[op.reg] << 4])
        prefix, code, disp = self._rm(mn, op)
        return prefix + bytes([0x04 | step | code << 3]) + disp

    _h_dec = _h_inc

    def _h_push(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1)
        (op,) = ops
        base = 0xC5 if mn == "push" else 0xC1
        if op.kind == "rr" and op.reg in PREFIX:
            return bytes([PREFIX[op.reg], base | 0x20])
        if op.kind != "rr" or op.reg not in RP_STACK:
            raise AsmError(f"{mn} takes BC, DE, HL, AF, IX or IY")
        return bytes([base | RP_STACK[op.reg] << 4])

    _h_pop = _h_push

    def _h_ex(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 2)
        a, b = ops
        pair = (a.text.lower().replace(" ", ""), b.text.lower().replace(" ", ""))
        if pair == ("de", "hl"):
            return b"\xEB"
        if pair == ("af", "af'"):
            return b"\x08"
        if pair == ("(sp)", "hl"):
            return b"\xE3"
        if pair[0] == "(sp)" and pair[1] in PREFIX:
            return bytes([PREFIX[pair[1]], 0xE3])
        raise AsmError("ex takes DE,HL or AF,AF' or (SP),HL/IX/IY")

    def _h_jp(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1, 2)
        if len(ops) == 2:
            return bytes([0xC2 | self._cc(mn, ops[0]) << 3]) + self._target16(ops[1])
        (op,) = ops
        if op.kind == "ind" and op.reg == "hl":
            return b"\xE9"
        if op.kind == "idx" and op.expr is None:
            return bytes([PREFIX[op.reg], 0xE9])
        return b"\xC3" + self._target16(op)

    def _target16(self, op: Op) -> bytes:
        if op.kind != "imm":
            raise AsmError(f"{op.text!r} is not an address (an address is written without parentheses)")
        return self._imm16(op.expr or "")

    def _h_call(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1, 2)
        if len(ops) == 2:
            return bytes([0xC4 | self._cc(mn, ops[0]) << 3]) + self._target16(ops[1])
        return b"\xCD" + self._target16(ops[0])

    def _h_jr(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1, 2)
        if len(ops) == 2:
            return bytes([0x20 | self._cc(mn, ops[0], ("nz", "z", "nc", "c")) << 3]) + self._rel(ops[1].text, 2)
        return b"\x18" + self._rel(ops[0].text, 2)

    def _h_djnz(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1)
        return b"\x10" + self._rel(ops[0].text, 2)

    def _h_ret(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 0, 1)
        return b"\xC9" if not ops else bytes([0xC0 | self._cc(mn, ops[0]) << 3])

    def _h_rst(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1)
        v = self.eval(ops[0].text)
        if v not in range(0, 0x39, 8):
            self.soft_error(f"rst vector {v:#x} must be 0, 8, 10h, 18h, 20h, 28h, 30h or 38h")
        return bytes([0xC7 | v & 0x38])

    def _h_im(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1)
        v = self.eval(ops[0].text)
        if v not in (0, 1, 2):
            self.soft_error(f"interrupt mode {v} must be 0, 1 or 2")
        return bytes([0xED, (0x46, 0x56, 0x5E)[v % 3]])

    def _h_in(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 2)
        dst, src = ops
        if src.kind == "ind" and src.reg == "c" and dst.kind == "r":
            return bytes([0xED, 0x40 | R8[dst.reg] << 3])
        if dst.kind == "r" and dst.reg == "a" and src.kind == "mem":
            return b"\xDB" + self._imm8(src.expr or "")
        raise AsmError("in takes A,(n) or r,(C)")

    def _h_out(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 2)
        dst, src = ops
        if dst.kind == "ind" and dst.reg == "c" and src.kind == "r":
            return bytes([0xED, 0x41 | R8[src.reg] << 3])
        if src.kind == "r" and src.reg == "a" and dst.kind == "mem":
            return b"\xD3" + self._imm8(dst.expr or "")
        raise AsmError("out takes (n),A or (C),r")

    def _h_rotate(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 1)
        return self._cb(mn, ops[0], ROTATES[mn])

    def _h_bit(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 2)
        n = self.eval(ops[0].text)
        self.check_range(n, 0, 7, "bit number")
        return self._cb(mn, ops[1], BIT_OPS[mn] | (n & 7) << 3)

    def _cb(self, mn: str, op: Op, base: int) -> bytes:
        """CB-prefixed operation `base` on a register, (HL) or (IX+d)."""
        prefix, code, disp = self._rm(mn, op)
        if prefix:
            return prefix + b"\xCB" + disp + bytes([base | code])
        return bytes([0xCB, base | code])

    # ---- LD ------------------------------------------------------------------

    def _h_ld(self, mn: str, ops: list[Op]) -> bytes:
        self._count(mn, ops, 2)
        dst, src = ops
        if self._is_rm(dst):
            return self._ld_to_rm(dst, src)
        if dst.kind == "ind" and dst.reg in ("bc", "de") and src.kind == "r" and src.reg == "a":
            return bytes([0x02 | RP[dst.reg] << 4])
        if dst.kind == "mem":
            return self._ld_to_mem(dst, src)
        if dst.kind == "ir" and src.kind == "r" and src.reg == "a":
            return bytes([0xED, 0x47 if dst.reg == "i" else 0x4F])
        if dst.kind == "rr":
            return self._ld_to_pair(dst, src)
        raise AsmError(f"ld: cannot load into {dst.text!r}")

    def _ld_to_rm(self, dst: Op, src: Op) -> bytes:
        if src.kind == "imm":
            prefix, code, disp = self._rm("ld", dst)
            return prefix + bytes([0x06 | code << 3]) + disp + self._imm8(src.expr or "")
        if self._is_rm(src):
            if dst.kind == src.kind == "ind":
                raise AsmError("ld (hl),(hl) does not exist (that opcode is HALT)")
            if dst.kind != "r" and src.kind != "r":
                raise AsmError(f"ld {dst.text},{src.text}: one side must be a plain register")
            dp, dc, dd = self._rm("ld", dst)
            sp, sc, sd = self._rm("ld", src)
            return (dp or sp) + bytes([0x40 | dc << 3 | sc]) + (dd or sd)
        if dst.kind == "r" and dst.reg == "a":
            if src.kind == "ind" and src.reg in ("bc", "de"):
                return bytes([0x0A | RP[src.reg] << 4])
            if src.kind == "mem":
                return b"\x3A" + self._imm16(src.expr or "")
            if src.kind == "ir":
                return bytes([0xED, 0x57 if src.reg == "i" else 0x5F])
        raise AsmError(f"ld {dst.text},{src.text}: no such form")

    def _ld_to_mem(self, dst: Op, src: Op) -> bytes:
        addr = self._imm16(dst.expr or "")
        if src.kind == "r" and src.reg == "a":
            return b"\x32" + addr
        if src.kind == "rr":
            if src.reg == "hl":
                return b"\x22" + addr
            if src.reg in PREFIX:
                return bytes([PREFIX[src.reg], 0x22]) + addr
            if src.reg in RP:
                return bytes([0xED, 0x43 | RP[src.reg] << 4]) + addr
        raise AsmError(f"ld {dst.text},{src.text}: no such form")

    def _ld_to_pair(self, dst: Op, src: Op) -> bytes:
        if dst.reg not in RP and dst.reg not in PREFIX:
            raise AsmError(f"ld cannot load {dst.text}")
        if src.kind == "imm":
            if dst.reg in PREFIX:
                return bytes([PREFIX[dst.reg], 0x21]) + self._imm16(src.expr or "")
            return bytes([0x01 | RP[dst.reg] << 4]) + self._imm16(src.expr or "")
        if src.kind == "mem":
            addr = self._imm16(src.expr or "")
            if dst.reg == "hl":
                return b"\x2A" + addr
            if dst.reg in PREFIX:
                return bytes([PREFIX[dst.reg], 0x2A]) + addr
            return bytes([0xED, 0x4B | RP[dst.reg] << 4]) + addr
        if dst.reg == "sp" and src.kind == "rr":
            if src.reg == "hl":
                return b"\xF9"
            if src.reg in PREFIX:
                return bytes([PREFIX[src.reg], 0xF9])
        raise AsmError(f"ld {dst.text},{src.text}: no such form")


def main(argv: Optional[list[str]] = None) -> int:
    return run_cli(AsmZ80, argv, "Zilog Z80 assembler (documented instruction set)")


if __name__ == "__main__":
    sys.exit(main())
