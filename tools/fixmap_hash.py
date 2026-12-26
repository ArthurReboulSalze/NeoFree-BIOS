"""The masked hash of a fix-layer map, the picture check of spec v1 (spec/observations/nam1975-trace.md, « Reference pictures »).

    python tools/fixmap_hash.py VRAM_TXT [--unmasked]

VRAM_TXT is the `vram.txt` of tools/mame_harness.py with a line `7000 w0 w1 ... w1279` (`--vram 7000:1280`).

The recipe: the 1,280 words of the map ($7000-$74FF, column by column: the cell (x, y) is word x*32 + y), each written as four upper-case
hex digits, separated by single spaces; the hash is the first 16 hex digits of the SHA-256 of that text. Before hashing, two masks
replace words by 0020: the prompt row of the title, which blinks (row 18, columns 12 to 27), and the two cells $7000 and $7001.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

FIX_MAP = 0x7000
COLUMNS, ROWS = 40, 32
WORDS = COLUMNS * ROWS
BLANK = 0x0020
PROMPT_ROW, PROMPT_COLUMNS = 18, range(12, 28)
MASKED_CELLS = frozenset([x * ROWS + PROMPT_ROW for x in PROMPT_COLUMNS] + [0, 1])


def fixmap_hash(words: list[int], masked: bool = True) -> str:
    """The 16-hex-digit hash of a 1,280-word fix map."""
    if len(words) != WORDS:
        raise ValueError(f'a fix map has {WORDS} words, not {len(words)}')
    shown = [BLANK if masked and i in MASKED_CELLS else w for i, w in enumerate(words)]
    return hashlib.sha256(' '.join(f'{w:04X}' for w in shown).encode('ascii')).hexdigest()[:16]


def read_vram(path: Path, address: int = FIX_MAP) -> list[int]:
    """The words of the line of `vram.txt` that starts at `address`."""
    for line in path.read_text().splitlines():
        start, *words = line.split()
        if int(start, 16) == address:
            return [int(w, 16) for w in words]
    raise ValueError(f'{path}: no line for ${address:04X}')


def cells(words: list[int], row: int, columns: range) -> list[int]:
    """The words of one row of the map, for the given columns."""
    return [words[x * ROWS + row] for x in columns]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('vram')
    parser.add_argument('--unmasked', action='store_true', help='hash the map as it is')
    args = parser.parse_args(argv)
    print(fixmap_hash(read_vram(Path(args.vram)), masked=not args.unmasked))
    return 0


if __name__ == '__main__':
    sys.exit(main())
