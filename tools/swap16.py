"""Exchange the two bytes of every 16-bit word of a file (spec/v0/05).

    python tools/swap16.py IN OUT

The system ROM and the cartridge program are stored byte-swapped in the files emulators load: bytes `2k` and `2k+1` of the big-endian 68000 image
are exchanged [W-076, D-002]. The operation is its own inverse.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import sys
from pathlib import Path


def swap16(data: bytes) -> bytes:
    """`data` with the bytes of each word exchanged; the length must be even."""
    if len(data) % 2:
        raise ValueError(f'an odd length ({len(data)} bytes) cannot be word-swapped')
    out = bytearray(len(data))
    out[0::2], out[1::2] = data[1::2], data[0::2]
    return bytes(out)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print(__doc__.split('\n\n')[1].strip(), file=sys.stderr)
        return 2
    Path(args[1]).write_bytes(swap16(Path(args[0]).read_bytes()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
