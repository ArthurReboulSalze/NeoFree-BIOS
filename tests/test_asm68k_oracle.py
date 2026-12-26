"""Round-trip validation of asm68k against an independent oracle: Musashi's disassembler.

Musashi (MIT, by Karl Stenerud) is not part of this repository.  When its
sources and a C compiler are present (see musashi_oracle.py) a tiny host program
is built in a temporary folder and these tests run; otherwise they skip.

Musashi's output syntax is close enough to Motorola syntax to be re-assembled
after a small, mechanical normalisation (upper-case registers are accepted by
asm68k; branch targets are absolute and get a .s or .w from the instruction
length; `(d,PC)` displacements become the target address; 16-bit displacements
printed unsigned become signed).  So the checks are exact, not just on lengths:

1. The decoder sweep walks all 65 536 first words, each followed by small
   extension words.  Every instruction Musashi accepts as a 68000 instruction is
   re-assembled from its own text and must produce the very same bytes.
2. The same sweep with arbitrary extension words (random bits in displacements,
   immediate data and the ignored high byte of byte immediates).  Here several
   encodings are legitimately not canonical, so the check is that the opcode
   word is identical, the length is identical, and Musashi reads the re-assembled
   bytes back as the very same text.
3. About three thousand instructions are generated from the instruction formats
   of the manual (every family x every legal addressing-mode pair x every size,
   random operands from a fixed seed), assembled with asm68k from source text,
   disassembled with Musashi, normalised, assembled again, and compared.
"""

from __future__ import annotations

import random
import re
import struct
import unittest
from collections import Counter

import musashi_oracle
import asmtest_util  # noqa: F401  (puts tools/ on sys.path)

from asm68k import Asm68k
from asmcore import AssemblyFailed

BASE = 0x100000  # load address of the test images (keeps (d,PC) targets positive)
SLOT = 8  # bytes per opcode in the decoder sweep: one word plus three extension words

# Musashi's table also decodes 68851 MMU instructions in the F-line; they are not 68000 instructions.
MMU_NAMES = ("pb", "pmove", "pflush", "ptest", "pload", "pvalid", "ptrap", "pdb", "ps", "psave", "prestore", "MMU")


KNOWN_MNEMONICS = frozenset(Asm68k().MNEMONICS)


def normalise(text: str, address: int, length: int) -> str:
    """Turn a Musashi line into source text that asm68k accepts and that means the same."""
    code, _, _comment = text.partition(";")
    mnemonic, _, operands = code.strip().partition(" ")
    operands = operands.strip()
    # (d,PC) and (d,PC,Xn): Motorola syntax writes the TARGET, Musashi the displacement.
    # The displacement is counted from the extension word, which follows the opcode word,
    # except when another extension word comes first (movem mask, static bit number).
    operands = re.sub(r"\(PC", "($0,PC", operands)
    first_ext = 4 if mnemonic.startswith("movem") or (mnemonic[:1] == "b" and operands.startswith("#")
                                                       and mnemonic in ("btst", "bchg", "bclr", "bset")) else 2

    def pc_target(m: re.Match) -> str:
        return f"(${address + first_ext + _hex(m.group(1)):x},PC{m.group(2) or ''})"

    operands = re.sub(r"\((-?\$[0-9a-f]+),PC(,[^)]+)?\)", pc_target, operands)
    # Musashi prints the 16-bit displacement of movep unsigned
    operands = re.sub(r"\((\$[0-9a-f]{4}),(A[0-7])\)",
                      lambda m: f"(-${0x10000 - int(m.group(1)[1:], 16):x},{m.group(2)})"
                      if int(m.group(1)[1:], 16) >= 0x8000 else m.group(0), operands)
    if re.fullmatch(r"b(ra|sr|hi|ls|cc|cs|ne|eq|vc|vs|pl|mi|ge|lt|gt|le)", mnemonic):
        mnemonic += ".s" if length == 2 else ".w"  # Musashi does not print the branch size
    operands = re.sub(r",\s+", ",", operands)
    return f"{mnemonic} {operands}".strip()


def _hex(text: str) -> int:
    neg = text.startswith("-")
    value = int(text.lstrip("-").lstrip("$"), 16)
    return -value if neg else value


def mnemonic_of(text: str) -> str:
    return text.split()[0].split(".")[0]


def legal(text: str) -> bool:
    """True for text that is a 68000 instruction the assembler is expected to know."""
    return text.startswith("dc.w") is False and mnemonic_of(text) in KNOWN_MNEMONICS


@unittest.skipIf(musashi_oracle.find_oracle() is None,
                 "Musashi sources or a C compiler not found (see tests/musashi_oracle.py)")
class MusashiRoundTripTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.oracle = musashi_oracle.find_oracle()
        cls.asm = Asm68k()

    # ---- helpers -----------------------------------------------------------

    def sweep_image(self, mask: int, seed: int) -> bytes:
        rng = random.Random(seed)
        image = bytearray(65536 * SLOT)
        for word in range(65536):
            struct.pack_into(">4H", image, word * SLOT, word, *[rng.getrandbits(16) & mask for _ in range(3)])
        return bytes(image)

    def disassemble_sweep(self, image: bytes) -> list[tuple[int, int, str]]:
        addresses = [BASE + i * SLOT for i in range(65536)]
        return self.oracle.disassemble(image, BASE, addresses)

    def reassemble(self, text: str, address: int, length: int) -> bytes:
        return self.asm.assemble_one(normalise(text, address, length), address)

    # ---- 1 and 2: the decoder sweep ----------------------------------------

    def test_skipped_mnemonics_are_only_the_known_non_68000_ones(self):
        image = self.sweep_image(0x00FF, 1)
        names = Counter(mnemonic_of(t) for _a, _n, t in self.disassemble_sweep(image) if not legal(t))
        unexpected = {n for n in names if n != "dc" and not n.startswith(MMU_NAMES)}
        self.assertEqual(unexpected, set(), "Musashi decodes instructions the assembler does not know")

    def test_every_decodable_opcode_reassembles_to_the_same_bytes(self):
        image = self.sweep_image(0x00FF, 1)
        failures, checked = [], 0
        for address, length, text in self.disassemble_sweep(image):
            if not legal(text):
                continue
            start = address - BASE
            want = image[start:start + length]
            if text.startswith("movem") and want[2:4] == b"\0\0":
                continue  # an empty register list has no source form
            checked += 1
            try:
                got = self.reassemble(text, address, length)
            except AssemblyFailed as exc:
                failures.append(f"{text!r}: {exc}")
                continue
            if got != want:
                failures.append(f"{text!r}: wanted {want.hex()} got {got.hex()}")
        self.assertGreater(checked, 45000, "far fewer legal opcodes than the 68000 has: the oracle is not working")
        self.assertEqual(failures[:10], [], f"{len(failures)} of {checked} instructions failed")

    def test_arbitrary_extension_words_keep_opcode_length_and_meaning(self):
        image = self.sweep_image(0xF8FF, 2)  # bits 8-10 of index extension words are 0 on a 68000
        first = [(a, n, t) for a, n, t in self.disassemble_sweep(image) if legal(t)
                 and not (t.startswith("movem") and image[a - BASE + 2:a - BASE + 4] == b"\0\0")]
        rebuilt = bytearray(len(image))
        failures, items = [], []
        for address, length, text in first:
            start = address - BASE
            try:
                got = self.reassemble(text, address, length)
            except AssemblyFailed as exc:
                failures.append(f"{text!r}: {exc}")
                continue
            if len(got) != length or got[:2] != image[start:start + 2]:
                failures.append(f"{text!r}: wanted {image[start:start + length].hex()} got {got.hex()}")
                continue
            rebuilt[start:start + length] = got
            items.append((address, text))
        again = self.oracle.disassemble(bytes(rebuilt), BASE, [a for a, _t in items])
        for (address, text), (_a, _n, text2) in zip(items, again):
            if text != text2:
                failures.append(f"{text!r} came back as {text2!r}")
        self.assertGreater(len(items), 45000)
        self.assertEqual(failures[:10], [], f"{len(failures)} failures")

    # ---- 3: instructions generated from the instruction formats -------------

    def test_generated_instructions_round_trip(self):
        lines = list(generate_instructions(random.Random(20261204)))
        self.assertGreater(len(lines), 2500)
        source = f"        org ${BASE:X}\n" + "\n".join("        " + line for line in lines) + "\n"
        asm = Asm68k(want_listing=True)
        asm.assemble_source(source)
        image = asm.build_image(base=BASE)
        placed = [(pc, data, ln.text.strip()) for pc, data, ln in asm.listing if data]
        self.assertEqual(len(placed), len(lines))
        offsets = [pc for pc, _d, _t in placed]
        failures = []
        for (pc, data, src), (_a, length, text) in zip(placed, self.oracle.disassemble(image, BASE, offsets)):
            if not legal(text) or length != len(data):
                failures.append(f"{src!r} ({data.hex()}): Musashi says {text!r} with length {length}")
                continue
            try:
                got = self.reassemble(text, pc, length)
            except AssemblyFailed as exc:
                failures.append(f"{src!r}: Musashi {text!r} would not re-assemble: {exc}")
                continue
            if got != data:
                failures.append(f"{src!r}: {data.hex()} -> {text!r} -> {got.hex()}")
        self.assertEqual(failures[:10], [], f"{len(failures)} of {len(lines)} failed")


# --------------------------------------------------------------------------- #
# Instruction generator: the families and legal operand classes of the manual
# --------------------------------------------------------------------------- #

ALL = ["D", "A", "AI", "PI", "PD", "DI", "IX", "AW", "AL", "PCD", "PCX", "IM"]
DATA = [c for c in ALL if c != "A"]
ALT_DATA = ["D", "AI", "PI", "PD", "DI", "IX", "AW", "AL"]
MEM_ALT = ALT_DATA[1:]
ALTERABLE = ["A"] + ALT_DATA
CONTROL = ["AI", "DI", "IX", "AW", "AL", "PCD", "PCX"]
CONTROL_ALT = ["AI", "DI", "IX", "AW", "AL"]
CONDITIONS = "t f hi ls cc cs ne eq vc vs pl mi ge lt gt le".split()
BRANCH_CONDITIONS = "ra sr hi ls cc cs ne eq vc vs pl mi ge lt gt le".split()
SIZE_BYTES = {"b": 1, "w": 2, "l": 4}


def operand(kind: str, rng: random.Random, size: int = 2) -> str:
    """A random operand of the given addressing-mode class."""
    n = rng.randrange(8)
    if kind == "D":
        return f"d{n}"
    if kind == "A":
        return f"a{n}" if n != 7 else rng.choice(["a7", "sp"])
    if kind == "AI":
        return f"(a{n})"
    if kind == "PI":
        return f"(a{n})+"
    if kind == "PD":
        return f"-(a{n})"
    if kind == "DI":
        d = rng.choice([0, 1, -1, 2, 126, 127, 128, -128, -129, 32767, -32768, rng.randrange(-32768, 32768)])
        return f"{d}(a{n})" if rng.random() < 0.5 else f"{d:#x}(a{n})" if d >= 0 else f"{d}(a{n})"
    if kind == "IX":
        x = rng.choice("da") + str(rng.randrange(8))
        d = rng.randrange(-128, 128)
        return f"{d}(a{n},{x}.{rng.choice('wl')})" if rng.random() < 0.5 else f"({d},a{n},{x}.{rng.choice('wl')})"
    if kind == "AW":
        v = rng.choice([0, 0x7FFF, rng.randrange(0, 0x8000)])
        return f"${v:x}.w" if rng.random() < 0.7 else f"${0xFFFF8000 + rng.randrange(0x8000):x}.w"
    if kind == "AL":
        return f"${rng.getrandbits(24):x}.l" if rng.random() < 0.8 else f"${rng.getrandbits(32):x}"
    if kind == "PCD":
        return f"*+{rng.randrange(-30000, 30000)}(pc)"
    if kind == "PCX":
        return f"*+{rng.randrange(-100, 100)}(pc,{rng.choice('da')}{rng.randrange(8)}.{rng.choice('wl')})"
    if kind == "IM":
        bits = 8 * size
        return f"#{rng.choice([0, 1, -1, (1 << bits) - 1, rng.randrange(-(1 << (bits - 1)), 1 << (bits - 1))])}"
    raise ValueError(kind)


def generate_instructions(rng: random.Random):
    """Yield source lines (without indentation) covering every family and legal mode pair."""

    def pairs(mn, sizes, src_kinds, dst_kinds, repeat=2):
        for sz in sizes:
            size = SIZE_BYTES[sz]
            for s in (src_kinds(sz) if callable(src_kinds) else src_kinds):
                for d in dst_kinds:
                    for _ in range(repeat):
                        yield f"{mn}.{sz} {operand(s, rng, size)},{operand(d, rng, size)}"

    def unary(mn, sizes, kinds, repeat=2):
        for sz in sizes:
            for k in kinds:
                for _ in range(repeat):
                    yield f"{mn}.{sz} {operand(k, rng, SIZE_BYTES[sz])}"

    def imm_dst(mn, sizes, dst_kinds):
        yield from pairs(mn, sizes, ["IM"], dst_kinds)

    all_sz = lambda sz: DATA if sz == "b" else ALL  # noqa: E731  (an address register has no byte form)

    yield from pairs("move", "bwl", all_sz, ALT_DATA)
    yield from pairs("movea", "wl", ["D", "A", "AI", "DI", "IM"], ["A"])
    for mn in ("add", "sub"):
        yield from pairs(mn, "bwl", all_sz, ["D"])
        yield from pairs(mn, "bwl", ["D"], MEM_ALT)
        yield from pairs(mn + "a", "wl", ALL, ["A"])
        yield from imm_dst(mn + "i", "bwl", ALT_DATA)
        yield from pairs(mn + "x", "bwl", ["D"], ["D"])
        yield from pairs(mn + "x", "bwl", ["PD"], ["PD"])
    yield from pairs("cmp", "bwl", all_sz, ["D"])
    yield from pairs("cmpa", "wl", ALL, ["A"])
    yield from imm_dst("cmpi", "bwl", ALT_DATA)
    yield from pairs("cmpm", "bwl", ["PI"], ["PI"])
    for mn in ("and", "or"):
        yield from pairs(mn, "bwl", DATA, ["D"])
        yield from pairs(mn, "bwl", ["D"], MEM_ALT)
        yield from imm_dst(mn + "i", "bwl", ALT_DATA)
    yield from pairs("eor", "bwl", ["D"], ALT_DATA)
    yield from imm_dst("eori", "bwl", ALT_DATA)
    for mn in ("neg", "negx", "not", "clr", "tst"):
        yield from unary(mn, "bwl", ALT_DATA)
    yield from unary("tas", "b", ALT_DATA)
    yield from unary("nbcd", "b", ALT_DATA)
    for mn in ("mulu", "muls", "divu", "divs"):
        yield from pairs(mn, "w", DATA, ["D"])
    yield from pairs("chk", "w", DATA, ["D"])
    yield from pairs("lea", "l", CONTROL, ["A"])
    for mn in ("pea", "jmp", "jsr"):
        for k in CONTROL:
            for _ in range(2):
                yield f"{mn} {operand(k, rng)}"
    for cc in CONDITIONS:
        for k in ALT_DATA:
            yield f"s{cc} {operand(k, rng)}"
    for cc in CONDITIONS:
        yield f"db{cc} d{rng.randrange(8)},*+{rng.randrange(-300, 300) * 2 + 2}"
    for cc in BRANCH_CONDITIONS:
        yield f"b{cc}.s *+{rng.randrange(2, 64) * 2}"
        yield f"b{cc}.s *-{rng.randrange(1, 60) * 2}"
        yield f"b{cc}.w *+{rng.randrange(-3000, 3000) * 2}"
    for left in ("asl", "asr", "lsl", "lsr", "rol", "ror", "roxl", "roxr"):
        for sz in "bwl":
            for _ in range(3):
                yield f"{left}.{sz} #{rng.randrange(1, 9)},d{rng.randrange(8)}"
                yield f"{left}.{sz} d{rng.randrange(8)},d{rng.randrange(8)}"
        for k in MEM_ALT:
            yield f"{left}.w {operand(k, rng)}"
    for mn in ("btst", "bchg", "bclr", "bset"):
        for k in (DATA if mn == "btst" else ALT_DATA):
            size = "l" if k == "D" else "b"
            yield f"{mn}.{size} d{rng.randrange(8)},{operand(k, rng)}"
            if k != "IM":  # a static bit number cannot target an immediate
                yield f"{mn}.{size} #{rng.randrange(0, 256)},{operand(k, rng)}"
    for _ in range(40):
        regs = sorted(rng.sample(range(16), rng.randrange(1, 9)))
        names = "/".join(("d" if r < 8 else "a") + str(r % 8) for r in regs)
        for sz in "wl":
            yield f"movem.{sz} {names},{operand(rng.choice(CONTROL_ALT + ['PD']), rng)}"
            yield f"movem.{sz} {operand(rng.choice(CONTROL + ['PI']), rng)},{names}"
    for sz in "wl":
        for _ in range(8):
            yield f"movep.{sz} d{rng.randrange(8)},{rng.randrange(-300, 300)}(a{rng.randrange(8)})"
            yield f"movep.{sz} {rng.randrange(-300, 300)}(a{rng.randrange(8)}),d{rng.randrange(8)}"
    for _ in range(4):
        yield f"exg d{rng.randrange(8)},d{rng.randrange(8)}"
        yield f"exg a{rng.randrange(8)},a{rng.randrange(8)}"
        yield f"exg d{rng.randrange(8)},a{rng.randrange(8)}"
        yield f"swap d{rng.randrange(8)}"
        yield f"ext.w d{rng.randrange(8)}"
        yield f"ext.l d{rng.randrange(8)}"
        yield f"link a{rng.randrange(8)},#{rng.randrange(-32768, 1)}"
        yield f"unlk a{rng.randrange(8)}"
        yield f"abcd d{rng.randrange(8)},d{rng.randrange(8)}"
        yield f"abcd -(a{rng.randrange(8)}),-(a{rng.randrange(8)})"
        yield f"sbcd d{rng.randrange(8)},d{rng.randrange(8)}"
        yield f"sbcd -(a{rng.randrange(8)}),-(a{rng.randrange(8)})"
    for n in range(16):
        yield f"trap #{n}"
    for _ in range(8):
        yield f"moveq #{rng.randrange(-128, 128)},d{rng.randrange(8)}"
        yield f"stop #{rng.randrange(65536)}"
    for text in ("nop", "rts", "rte", "rtr", "reset", "trapv", "move sr,d0", "move d1,sr", "move d2,ccr",
                 "move usp,a3", "move a4,usp", "andi #$f8ff,sr", "ori #$700,sr", "eori #$2000,sr", "andi #$1f,ccr",
                 "ori #1,ccr", "eori #$ff,ccr", "move (a0)+,sr", "move sr,-(a1)"):
        yield text
    for sz in "bwl":
        for k in ALT_DATA:
            for _ in range(2):
                yield f"addq.{sz} #{rng.randrange(1, 9)},{operand(k, rng)}"
                yield f"subq.{sz} #{rng.randrange(1, 9)},{operand(k, rng)}"
    for sz in "wl":
        for _ in range(4):
            yield f"addq.{sz} #{rng.randrange(1, 9)},a{rng.randrange(8)}"
            yield f"subq.{sz} #{rng.randrange(1, 9)},a{rng.randrange(8)}"


if __name__ == "__main__":
    unittest.main()
