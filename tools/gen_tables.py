"""The system ROM's lookup tables at $C02000-$C043FF: our own, from the formulas of spec/v5/20 §2 (spec-v5.7, spec-v5.31).

    python tools/gen_tables.py [--out FILE]

Writes the 9,216 bytes that tools/build.py places at $C02000 (the one exception to its check that keeps that area free of the core's code).
Every value comes from a formula and a fixed seed written in spec/v5/20 §2; nothing here comes from, or is compared with, another system ROM
(docs/CLEAN_ROOM.md, « The lookup tables »). The same bytes at every run.

    $C02000-$C02FFF  the angle of (x, y), x and y 0-63, at 64·y + x: round(64·atan2(y, x) / (pi/2)), atan2(0, 0) = 0
    $C03000-$C03FFF  the distance of (x, y) from (0, 0), the same layout: round(sqrt(x² + y²))
    $C04000-$C040FF  a half sine, 128 unsigned words, high byte first: round(65535·sin(pi·k / 128))
    $C04100-$C041FF  the same half sine again
    $C04200-$C042FF  256 bytes: a permutation of 0-255 (Fisher-Yates with a 32-bit LCG, seed $4E464231 « NFB1 »)
    $C04300-$C043FF  $00

round(v) is the nearest integer, halves away from zero. Every computation is in double precision.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import argparse
import math
import struct
from pathlib import Path

BASE = 0xC02000
SIZE = 0x2400                                   # $C02000-$C043FF
SIDE = 64
SINE_WORDS = 128
SINE_PEAK = 65535
LCG_A, LCG_C, LCG_MOD = 1664525, 1013904223, 1 << 32
SEED = 0x4E464231                               # « NFB1 »


def round_half_away(v: float) -> int:
    """spec/v5/20 §2: the nearest integer, halves away from zero."""
    return math.floor(v + 0.5) if v >= 0 else -math.floor(-v + 0.5)


def angle_table() -> bytes:
    return bytes(round_half_away(64 * math.atan2(y, x) / (math.pi / 2)) for y in range(SIDE) for x in range(SIDE))


def distance_table() -> bytes:
    return bytes(round_half_away(math.sqrt(x * x + y * y)) for y in range(SIDE) for x in range(SIDE))


def half_sine() -> bytes:
    return b''.join(struct.pack('>H', round_half_away(SINE_PEAK * math.sin(math.pi * k / SINE_WORDS))) for k in range(SINE_WORDS))


def permutation() -> bytes:
    table = list(range(256))
    r = SEED
    for i in range(255, 0, -1):
        r = (LCG_A * r + LCG_C) % LCG_MOD
        j = r % (i + 1)
        table[i], table[j] = table[j], table[i]
    return bytes(table)


def image() -> bytes:
    """The 9,216 bytes of $C02000-$C043FF."""
    sine = half_sine()
    data = angle_table() + distance_table() + sine + sine + permutation() + bytes(256)
    assert len(data) == SIZE
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', default='tables.bin')
    args = parser.parse_args(argv)
    Path(args.out).write_bytes(image())
    print(f'{SIZE} bytes of $C02000-$C043FF to {args.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
