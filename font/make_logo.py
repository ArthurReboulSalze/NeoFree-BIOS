"""Draw the project's logo as the menu's header, in fix tiles. Run by hand, not by the build:

    python font/make_logo.py            (the standard library only)

Writes two files that are committed: `font/logo.txt` (the tiles, in the format of glyphs.txt) and `src/menu/logo.s` (the map of the header, 40
columns of 5 rows, and its palette). The logo is the owner's (docs/logo/sun/, approved on 2026-12-23): NEO with a rising sun as its O, FREEBIOS
below at the same width, FREE light and BIOS bold. In the menu he wants it at three quarters (2026-12-24; docs/logo/sun/menu/): it is drawn here
again for 40 rows, not reduced. Every straight edge and every pixel of FREEBIOS is whole; only the slanted and round edges of NEO have steps between
two colours. The result is deterministic.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 320, 40
FIRST_TILE, LAST_TILE, PALETTE = 0x200, 0x272, 13
FINE = 8                                        # each pixel of a slanted or round edge is measured on 8 x 8 points
Colour = tuple[int, int, int]                   # five bits per component

# the colours of docs/logo/sun/README.md
GROUND, WHITE, SUN, REFLECTION = ('070C18', 'FFFFFF', '2F86FF', '1450DC')
STEPS = {WHITE: 6, SUN: 4, REFLECTION: 1}       # from the ground to the colour

# NE and the sun, in pixels from the top left corner of the N: the proportions of docs/logo/sun/logo.py, at three tenths
WIDTH_ALL, HIGH, STROKE = 65, 25, 3             # 25 rows: the E's middle arm is exactly in the middle
STEM_2, E_LEFT, E_RIGHT = 16, 22, 34            # the N's second stem; the E
SUN_LEFT, RADIUS, HORIZON = 37, 14, 13
BARS = ((15, 3, 14), (20, 2, 12), (24, 1, 9))   # the reflection: top, height, half width
TOP, TEXT_TOP = 1, 31
TEXT = 'FREEBIOS'
LETTERS = {                                     # 7 rows, whole pixels only, 37 columns in all: seven gaps of 4 make the 65
    'F': ('####', '#...', '#...', '###.', '#...', '#...', '#...'),
    'R': ('###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'),
    'E': ('####', '#...', '#...', '###.', '#...', '#...', '####'),
    'B': ('#####.', '##..##', '##..##', '#####.', '##..##', '##..##', '#####.'),
    'I': ('##',) * 7,
    'O': ('.#####.', '##...##', '##...##', '##...##', '##...##', '##...##', '.#####.'),
    'S': ('.#####', '##....', '##....', '.####.', '....##', '....##', '#####.')}


def five_bits(code: str) -> Colour:
    return tuple((int(code[i:i + 2], 16) * 31 + 127) // 255 for i in (0, 2, 4))


def in_letters(x: float, y: float) -> bool:
    """Is the point in the N or the E?"""
    if x < STROKE or STEM_2 <= x < STEM_2 + STROKE or E_LEFT <= x < E_LEFT + STROKE:
        return True
    if x >= E_LEFT:
        middle = (HIGH - STROKE) // 2
        return x < E_RIGHT and (y < STROKE or middle <= y < middle + STROKE or y >= HIGH - STROKE)
    end = STEM_2 + STROKE                       # the slanted stroke, as thick as the others: its two ends are cut level
    cut = STROKE
    for _ in range(20):
        cut = STROKE * math.hypot(1, (end - cut) / HIGH)
    left = (end - cut) * y / HIGH
    return left <= x < left + cut


def in_sun(x: float, y: float) -> bool:
    return (x - SUN_LEFT - RADIUS) ** 2 + (y - HORIZON) ** 2 < RADIUS ** 2


def header() -> list[list[tuple[str, int]]]:
    """The header: for each pixel its colour and the step towards it, 0 for the ground."""
    picture = [[(WHITE, 0)] * WIDTH for _ in range(HEIGHT)]
    left = (WIDTH - WIDTH_ALL) // 2

    def draw(colour: str, columns: range, rows: range, inside) -> None:
        for y in rows:
            for x in columns:
                points = sum(inside(x + (2 * i + 1) / (2 * FINE), y + (2 * j + 1) / (2 * FINE)) for i in range(FINE) for j in range(FINE))
                step = (points * STEPS[colour] * 2 + FINE * FINE) // (2 * FINE * FINE)
                if step:
                    picture[TOP + y][left + x] = (colour, step)
    draw(WHITE, range(E_RIGHT), range(HIGH), in_letters)
    draw(SUN, range(SUN_LEFT, SUN_LEFT + 2 * RADIUS), range(HORIZON - RADIUS, HORIZON), in_sun)
    for top, height, half in BARS:
        draw(REFLECTION, range(SUN_LEFT + RADIUS - half, SUN_LEFT + RADIUS + half), range(top, top + height), lambda x, y: True)

    gap, rest = divmod(WIDTH_ALL - sum(len(LETTERS[c][0]) for c in TEXT), len(TEXT) - 1)
    assert not rest, 'the letters are at equal distances'
    start = left
    for letter in TEXT:
        for y, row in enumerate(LETTERS[letter]):
            for x, ink in enumerate(row):
                if ink == '#':
                    picture[TEXT_TOP + y][start + x] = (WHITE, STEPS[WHITE])
        start += len(LETTERS[letter][0]) + gap
    return picture


def colour_word(colour: Colour) -> int:
    """The colour word of the video chip: the upper four bits of each component, then its lowest bit [spec v0/04]."""
    r, g, b = colour
    return (r & 1) << 14 | (g & 1) << 13 | (b & 1) << 12 | r >> 1 << 8 | g >> 1 << 4 | b >> 1


def main() -> None:
    ground = five_bits(GROUND)
    palette, index = [ground], {}
    for code, steps in STEPS.items():
        index[code, 0] = 1
        for step in range(1, steps + 1):
            palette.append(tuple(a + ((b - a) * step * 2 + steps) // (2 * steps) for a, b in zip(ground, five_bits(code))))
            index[code, step] = len(palette)
    assert len(palette) <= 15
    picture = header()
    tiles: dict[tuple[int, ...], int] = {}
    words = []
    for column in range(WIDTH // 8):
        for row in range(HEIGHT // 8):
            cell = tuple(index[picture[8 * row + y][8 * column + x]] for y in range(8) for x in range(8))
            words.append(PALETTE << 12 | tiles.setdefault(cell, FIRST_TILE + len(tiles)))
    assert FIRST_TILE + len(tiles) - 1 <= LAST_TILE, f'{len(tiles)} tiles'

    lines = ['; The menu\'s header, made by font/make_logo.py: the logo of docs/logo/sun/, drawn for the board. Do not edit: run the tool again.',
             '; The format is that of glyphs.txt. MIT licence, see ../LICENSE.', '']
    for cell, number in tiles.items():
        lines += [f'T+{number:03X}', *(''.join('.123456789ABCDEF'[i] for i in cell[8 * y:8 * y + 8]) for y in range(8)), '']
    (ROOT / 'font' / 'logo.txt').write_text('\n'.join(lines), encoding='ascii', newline='\n')

    rows = HEIGHT // 8
    out = ['; logo.s - the menu\'s header, made by font/make_logo.py: the logo of docs/logo/sun/, drawn for the board. Do not edit: run the tool again.',
           '; MIT licence, see ../../LICENSE.', '',
           f'LOGO_ROWS       equ {rows}',
           f'LOGO_PALETTE    equ {PALETTE}                      ; its palette',
           'LOGO_PALETTES   equ 1', '',
           'logo_map:                               ; 40 columns of LOGO_ROWS fix words, column by column']
    out += ['        dc.w    ' + ','.join(f'${w:04X}' for w in words[i:i + rows]) for i in range(0, len(words), rows)]
    out += ['logo_colours:                           ; LOGO_PALETTES palettes of 16 words: the ground, the steps to white, to the sun, the reflection',
            '        dc.w    ' + ','.join(f'${w:04X}' for w in [0, *map(colour_word, palette), *[0] * (15 - len(palette))])]
    (ROOT / 'src' / 'menu' / 'logo.s').write_text('\n'.join(out) + '\n', encoding='ascii', newline='\n')
    print(f'{len(tiles)} tiles of {LAST_TILE + 1 - FIRST_TILE}, {len(palette)} colours')


if __name__ == '__main__':
    main()
