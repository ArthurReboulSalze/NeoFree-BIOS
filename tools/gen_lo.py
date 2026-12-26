"""Generate the sprite-scaling lookup table (the « LO » ROM image) from its rule.

    python tools/gen_lo.py OUT.bin

The table is a function, not data to be copied: for each vertical shrink value `v` (0-255) the sprite shows `v + 1` lines of the 256 lines of its graphics;
the lines chosen are the first `v + 1` of a fixed order `rev8(k) xor 0x88` (k = 0, 1, 2, ...), shown in ascending order, and the rest of the 256-byte row is
padded with 0xFF. Each byte is « tile index in the upper nibble, row in the tile in the lower nibble », which is the line number 0-255 itself.
The image is the 64 KiB of the 256 rows, written twice (the chip's dump is 128 KiB and only the first half is read).

How the rule was found (docs/CLEAN_ROOM.md, spec/observations/lo-table.md): by testing hypotheses against the data of the chip dump. That dump is the data of a
board ROM, not program code of a system ROM; no program was read. The rule reproduces all 65,536 bytes of the first half, with no exception."""
from __future__ import annotations
import sys


def rev8(value: int) -> int:
    return int(f'{value:08b}'[::-1], 2)


def row(shrink: int) -> bytes:
    """The 256-byte row of one shrink value."""
    lines = sorted({rev8(k) ^ 0x88 for k in range(shrink + 1)})
    return bytes(lines) + b'\xff' * (256 - len(lines))


def table() -> bytes:
    """The 64 KiB table: 256 rows of 256 bytes."""
    return b''.join(row(v) for v in range(256))


def image() -> bytes:
    """The 128 KiB image: the table twice."""
    return table() * 2


if __name__ == '__main__':
    open(sys.argv[1], 'wb').write(image())
