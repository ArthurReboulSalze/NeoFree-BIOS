"""A reference Z80 decoder for the tests: an independent oracle for asmz80.

It decodes by the algorithmic method (opcode split into x, y, z, p, q fields, as
described in "Decoding Z80 Opcodes" by Cristian Dinu) instead of the opcode
tables the assembler uses, so the two share no structure.  It knows only the
documented instruction set, and for instructions with several encodings (the
mirrors of NEG, RETN, IM and the ED forms of LD (nn),HL) only the canonical one,
the one an assembler emits.  Everything else decodes to None.
"""

from __future__ import annotations

from typing import Optional

R = ["b", "c", "d", "e", "h", "l", "(hl)", "a"]
RP = ["bc", "de", "hl", "sp"]
RP2 = ["bc", "de", "hl", "af"]
CC = ["nz", "z", "nc", "c", "po", "pe", "p", "m"]
ALU = ["add a,", "adc a,", "sub ", "sbc a,", "and ", "xor ", "or ", "cp "]
ROT = ["rlc", "rrc", "rl", "rr", "sla", "sra", "sll", "srl"]
BLOCK = [["ldi", "cpi", "ini", "outi"], ["ldd", "cpd", "ind", "outd"],
         ["ldir", "cpir", "inir", "otir"], ["lddr", "cpdr", "indr", "otdr"]]


def _signed(b: int) -> int:
    return b - 256 if b > 127 else b


def decode(mem: bytes, address: int) -> Optional[tuple[str, int]]:
    """Decode the instruction at mem[0]; returns (source text, length) or None."""
    op = mem[0]
    if op in (0xDD, 0xFD):
        return _decode_indexed(mem, address, "ix" if op == 0xDD else "iy")
    if op == 0xCB:
        return _decode_cb(mem[1]), 2
    if op == 0xED:
        return _decode_ed(mem)
    return _decode_base(mem, address)


def _word(mem: bytes, at: int) -> str:
    return f"{mem[at] | mem[at + 1] << 8:#06x}"


def _decode_base(mem: bytes, address: int) -> Optional[tuple[str, int]]:
    op = mem[0]
    x, y, z, p, q = op >> 6, op >> 3 & 7, op & 7, op >> 4 & 3, op >> 3 & 1
    if x == 0:
        if z == 0:
            if y == 0:
                return "nop", 1
            if y == 1:
                return "ex af,af'", 1
            target = f"{address + 2 + _signed(mem[1]):#06x}"
            return ("djnz " + target if y == 2 else "jr " + target if y == 3 else f"jr {CC[y - 4]},{target}"), 2
        if z == 1:
            return (f"ld {RP[p]},{_word(mem, 1)}", 3) if q == 0 else (f"add hl,{RP[p]}", 1)
        if z == 2:
            if q == 0:
                return ([f"ld (bc),a", "ld (de),a", f"ld ({_word(mem, 1)}),hl", f"ld ({_word(mem, 1)}),a"][p],
                        3 if p >= 2 else 1)
            return ([f"ld a,(bc)", "ld a,(de)", f"ld hl,({_word(mem, 1)})", f"ld a,({_word(mem, 1)})"][p],
                    3 if p >= 2 else 1)
        if z == 3:
            return (f"inc {RP[p]}" if q == 0 else f"dec {RP[p]}"), 1
        if z == 4:
            return f"inc {R[y]}", 1
        if z == 5:
            return f"dec {R[y]}", 1
        if z == 6:
            return f"ld {R[y]},{mem[1]:#04x}", 2
        return ["rlca", "rrca", "rla", "rra", "daa", "cpl", "scf", "ccf"][y], 1
    if x == 1:
        return ("halt", 1) if y == z == 6 else (f"ld {R[y]},{R[z]}", 1)
    if x == 2:
        return f"{ALU[y]}{R[z]}", 1
    if z == 0:
        return f"ret {CC[y]}", 1
    if z == 1:
        if q == 0:
            return f"pop {RP2[p]}", 1
        return ["ret", "exx", "jp (hl)", "ld sp,hl"][p], 1
    if z == 2:
        return f"jp {CC[y]},{_word(mem, 1)}", 3
    if z == 3:
        if y == 0:
            return f"jp {_word(mem, 1)}", 3
        return {2: (f"out ({mem[1]:#04x}),a", 2), 3: (f"in a,({mem[1]:#04x})", 2), 4: ("ex (sp),hl", 1),
                5: ("ex de,hl", 1), 6: ("di", 1), 7: ("ei", 1)}.get(y)  # y=1 is the CB prefix
    if z == 4:
        return f"call {CC[y]},{_word(mem, 1)}", 3
    if z == 5:
        if q == 0:
            return f"push {RP2[p]}", 1
        return (f"call {_word(mem, 1)}", 3) if p == 0 else None  # DD, ED, FD are prefixes
    if z == 6:
        return f"{ALU[y]}{mem[1]:#04x}", 2
    return f"rst {y * 8:#04x}", 1


def _decode_cb(op: int) -> Optional[str]:
    x, y, z = op >> 6, op >> 3 & 7, op & 7
    if x == 0:
        return None if y == 6 else f"{ROT[y]} {R[z]}"  # SLL is not documented
    return f"{['bit', 'res', 'set'][x - 1]} {y},{R[z]}"


def _decode_ed(mem: bytes) -> Optional[tuple[str, int]]:
    op = mem[1]
    x, y, z, p, q = op >> 6, op >> 3 & 7, op & 7, op >> 4 & 3, op >> 3 & 1
    if x == 1:
        if z == 0:
            return (None if y == 6 else f"in {R[y]},(c)"), 2
        if z == 1:
            return (None if y == 6 else f"out (c),{R[y]}"), 2
        if z == 2:
            return (f"sbc hl,{RP[p]}" if q == 0 else f"adc hl,{RP[p]}"), 2
        if z == 3:
            if p == 2:
                return None  # ED 63 and ED 6B: mirrors of the one-byte-shorter forms
            word = _word(mem, 2)
            return (f"ld ({word}),{RP[p]}" if q == 0 else f"ld {RP[p]},({word})"), 4
        if z == 4:
            return ("neg", 2) if y == 0 else None
        if z == 5:
            return {0: ("retn", 2), 1: ("reti", 2)}.get(y)
        if z == 6:
            return {0: ("im 0", 2), 2: ("im 1", 2), 3: ("im 2", 2)}.get(y)
        return {0: ("ld i,a", 2), 1: ("ld r,a", 2), 2: ("ld a,i", 2), 3: ("ld a,r", 2),
                4: ("rrd", 2), 5: ("rld", 2)}.get(y)
    if x == 2 and z <= 3 and y >= 4:
        return BLOCK[y - 4][z], 2
    return None


def _disp(mem: bytes, at: int, index: str) -> str:
    d = _signed(mem[at])
    return f"({index}{d:+d})"


def _decode_indexed(mem: bytes, address: int, index: str) -> Optional[tuple[str, int]]:
    op = mem[1]
    x, y, z, p, q = op >> 6, op >> 3 & 7, op & 7, op >> 4 & 3, op >> 3 & 1
    if op == 0xCB:
        sub = mem[3]
        sx, sy, sz = sub >> 6, sub >> 3 & 7, sub & 7
        if sz != 6 or (sx == 0 and sy == 6):
            return None  # undocumented register-copy forms and SLL
        target = _disp(mem, 2, index)
        return (f"{ROT[sy]} {target}" if sx == 0 else f"{['bit', 'res', 'set'][sx - 1]} {sy},{target}"), 4
    if x == 0:
        if z == 1 and p == 2:
            return (f"ld {index},{_word(mem, 2)}", 4) if q == 0 else (f"add {index},{index}", 2)
        if z == 1 and q == 1:
            return f"add {index},{RP[p]}", 2
        if z == 2 and p == 2:
            word = _word(mem, 2)
            return (f"ld ({word}),{index}" if q == 0 else f"ld {index},({word})"), 4
        if z == 3 and p == 2:
            return (f"inc {index}" if q == 0 else f"dec {index}"), 2
        if y == 6 and z in (4, 5):
            return f"{'inc' if z == 4 else 'dec'} {_disp(mem, 2, index)}", 3
        if y == 6 and z == 6:
            return f"ld {_disp(mem, 2, index)},{mem[3]:#04x}", 4
        return None
    if x == 1:
        if y == 6 and z != 6:
            return f"ld {_disp(mem, 2, index)},{R[z]}", 3
        if z == 6 and y != 6:
            return f"ld {R[y]},{_disp(mem, 2, index)}", 3
        return None
    if x == 2:
        return (f"{ALU[y]}{_disp(mem, 2, index)}", 3) if z == 6 else None
    if op == 0xE1:
        return f"pop {index}", 2
    if op == 0xE5:
        return f"push {index}", 2
    if op == 0xE9:
        return f"jp ({index})", 2
    if op == 0xE3:
        return f"ex (sp),{index}", 2
    if op == 0xF9:
        return f"ld sp,{index}", 2
    return None
