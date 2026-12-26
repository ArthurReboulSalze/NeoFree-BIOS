"""Build the board's fix-layer tile set (`sfix.sfix`) from our own font, `font/glyphs.txt`.

    python tools/make_sfix.py [font/glyphs.txt] -o build/mame/neogeo/sfix.sfix [--preview build/font-preview.txt]

The font file (spec/v0/04): a header line `U+XXXX` (the code point, which is also the tile number), then 8 rows of 8 characters,
`#` for a pixel (colour 1) and `.` for none (colour 0). Blank lines and lines starting with `;` are ignored.
The menu's tiles (spec/features/01 §6) are in the same file, or in files of the `font/` folder it includes:
    T+XXX           a tile by its number, 8 rows of 8 colour indexes in hexadecimal (`.` is 0)
    @paper XXX      tile XXX + code for every text glyph: the glyph in colour 1 on a paper of colour 2, with a shadow of colour 3 one
                    pixel down and right of it (a tile that hides what is behind)
    @include NAME   the tiles of font/NAME

Tile format [W-070, D-002]: tile `n` is 32 bytes at offset `n * 32`. Byte `b` holds two horizontally adjacent pixels of row `b & 7`, the left one in
bits 3-0 and the right one in bits 7-4; the pair of columns is given by `b >> 3`: 2 = columns 0-1, 3 = columns 2-3, 0 = columns 4-5, 1 = columns 6-7.

The image is 131072 bytes: tiles 0-255 hold the glyphs (blank where undefined), the menu's tiles are in $100-$3BF and the openings' in
$3C0-$FFF (spec/features/06 §4), the rest is zero. A 64 KiB chip holds the first half (Q-046).

MIT licence, see ../LICENSE."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE_SIZE = 131072
TILE_SIZE = 32
GLYPH_TILES = 256
LAST_TILE = 0xFFF
KEPT_BLANK = (0x20, 0xFF)       # spec/features/01 §6
INK, PAPER, SHADOW = 1, 2, 3
#: For each group of 8 bytes (b >> 3), the first of the two columns it holds.
GROUP_COLUMN = (4, 6, 0, 2)

Glyph = list[list[int]]          # 8 rows of 8 colour indexes


class Font(dict):
    """The text glyphs by code point, and in `tiles` the menu's own tiles by number."""

    def __init__(self) -> None:
        super().__init__()
        self.tiles: dict[int, Glyph] = {}


def on_paper(glyph: Glyph) -> Glyph:
    """A text glyph as a tile of the menu: ink on paper, with a shadow."""
    def colour(row: int, column: int) -> int:
        if glyph[row][column]:
            return INK
        return SHADOW if row and column and glyph[row - 1][column - 1] else PAPER
    return [[colour(row, column) for column in range(8)] for row in range(8)]


def parse_tiles(text: str, name: str, tiles: dict[int, Glyph]) -> None:
    """Add the T+XXX tiles of a text to `tiles`."""
    number, rows = None, []
    for line_number, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line or line.startswith(';'):
            continue
        if number is None:
            if not line.startswith('T+'):
                raise ValueError(f'{name}:{line_number}: a T+XXX header was expected')
            number, rows = int(line.split()[0][2:], 16), []
            if number in tiles:
                raise ValueError(f'{name}:{line_number}: tile T+{number:03X} defined twice')
            if number > LAST_TILE or 0x20 <= number <= 0x7E or number in KEPT_BLANK:
                raise ValueError(f'{name}:{line_number}: T+{number:03X} is not a tile of the menu')
            continue
        if len(line) != 8 or set(line) - set('.0123456789ABCDEF'):
            raise ValueError(f'{name}:{line_number}: a row is 8 colour indexes')
        rows.append([0 if c == '.' else int(c, 16) for c in line])
        if len(rows) == 8:
            tiles[number] = rows
            number = None
    if number is not None:
        raise ValueError(f'{name}: tile T+{number:03X} has {len(rows)} rows, not 8')


def parse_font(text: str, name: str = 'font') -> Font:
    """The glyphs of a font file, by code point, and the menu's tiles it brings in."""
    glyphs = Font()
    papers: list[int] = []
    code = None
    rows: list[list[int]] = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or line.startswith(';'):
            continue
        if line.startswith('@'):
            word, _, argument = line[1:].partition(' ')
            if code is not None:
                raise ValueError(f'{name}:{number}: glyph U+{code:04X} has {len(rows)} rows, not 8')
            if word == 'include':
                parse_tiles((ROOT / 'font' / argument).read_text(encoding='ascii'), argument, glyphs.tiles)
            elif word == 'paper':
                papers.append(int(argument, 16))
            else:
                raise ValueError(f'{name}:{number}: @{word} is not known')
            continue
        if line.startswith('U+'):
            if code is not None:
                raise ValueError(f'{name}:{number}: glyph U+{code:04X} has {len(rows)} rows, not 8')
            code = int(line.split()[0][2:], 16)
            if code in glyphs:
                raise ValueError(f'{name}:{number}: glyph U+{code:04X} defined twice')
            if not 0 <= code < GLYPH_TILES:
                raise ValueError(f'{name}:{number}: U+{code:04X} is outside tiles 0-255')
            rows = []
            continue
        if code is None:
            raise ValueError(f'{name}:{number}: a pixel row before any U+XXXX header')
        if len(line) != 8 or set(line) - set('#.'):
            raise ValueError(f'{name}:{number}: a row is 8 characters of # and .')
        rows.append([1 if c == '#' else 0 for c in line])
        if len(rows) == 8:
            glyphs[code] = rows
            code = None
    if code is not None:
        raise ValueError(f'{name}: the last glyph U+{code:04X} has {len(rows)} rows, not 8')
    for base in papers:
        for glyph_code, glyph in glyphs.items():
            tile = base + glyph_code
            if tile > LAST_TILE or 0x20 <= tile <= 0x7E or tile in KEPT_BLANK:
                raise ValueError(f'{name}: @paper {base:X}: T+{tile:03X} is not a tile of the menu')
            if tile in glyphs.tiles:
                raise ValueError(f'{name}: tile T+{tile:03X} is a glyph on paper and a tile of its own')
            glyphs.tiles[tile] = on_paper(glyph)
    both = sorted(set(glyphs) & set(glyphs.tiles))
    if both:
        raise ValueError(f'{name}: tile T+{both[0]:03X} is a glyph and a tile of its own')
    return glyphs


def pack_tile(glyph: Glyph) -> bytes:
    """One 8x8 glyph (colour indexes 0-15) as a 32-byte fix tile."""
    tile = bytearray(TILE_SIZE)
    for b in range(TILE_SIZE):
        row, column = b & 7, GROUP_COLUMN[b >> 3]
        tile[b] = glyph[row][column] | glyph[row][column + 1] << 4
    return bytes(tile)


def unpack_tile(tile: bytes) -> Glyph:
    """The inverse of pack_tile: 8 rows of 8 colour indexes."""
    glyph = [[0] * 8 for _ in range(8)]
    for b in range(TILE_SIZE):
        row, column = b & 7, GROUP_COLUMN[b >> 3]
        glyph[row][column], glyph[row][column + 1] = tile[b] & 15, tile[b] >> 4
    return glyph


def image(glyphs: dict[int, Glyph]) -> bytes:
    """The 131072-byte fix ROM image."""
    out = bytearray(IMAGE_SIZE)
    for code, glyph in [*glyphs.items(), *getattr(glyphs, 'tiles', {}).items()]:
        out[code * TILE_SIZE:(code + 1) * TILE_SIZE] = pack_tile(glyph)
    return bytes(out)


def preview(glyphs: dict[int, Glyph]) -> str:
    """The glyphs as text, 16 to a band, to look at the font without an emulator."""
    out = []
    codes = sorted(glyphs)
    for start in range(0, len(codes), 16):
        band = codes[start:start + 16]
        out.append('  '.join(f'U+{c:04X}  ' for c in band).rstrip())
        for row in range(8):
            out.append('  '.join(''.join('#' if p else '.' for p in glyphs[c][row]) for c in band))
        out.append('')
    return '\n'.join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('font', nargs='?', default=str(ROOT / 'font' / 'glyphs.txt'))
    parser.add_argument('-o', '--output', required=True)
    parser.add_argument('--preview', help='also write the glyphs as text')
    args = parser.parse_args(argv)
    try:
        glyphs = parse_font(Path(args.font).read_text(encoding='ascii'), args.font)
    except ValueError as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    Path(args.output).write_bytes(image(glyphs))
    if args.preview:
        Path(args.preview).write_text(preview(glyphs), encoding='ascii')
    return 0


if __name__ == '__main__':
    sys.exit(main())
