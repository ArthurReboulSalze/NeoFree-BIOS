"""What the opening shows (spec/features/06, `spec-features-v1.7`): the owner's animation, approved on 2026-12-23 (docs/logo/sun/: README.md, and
the mock-up of anim.py, whose measures and timing these are). The sun rises in the middle; as it slides to its place, E comes out of it, then N in
one stroke; FREEBIOS rises below letter by letter; a gleam leaves the sun and crosses NE.

Drawn here again with the standard library only, so that every machine gives the same pixels. `pictures()` gives the cells of each frame as the fix layer
shows them, `light()` what is lit in a frame, whatever the mood (opening_moods.py). opening_horizon.py and opening_pulse.py end on this one's last picture.
The one picture read is docs/logo/sun/freebios-213x18.png (the small line, drawn by the project's own logo.py). MIT licence, see ../LICENSE."""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path
from typing import Iterator

from opening_moods import Light, Top

LINE = Path(__file__).resolve().parents[1] / 'docs' / 'logo' / 'sun' / 'freebios-213x18.png'
COLUMNS, ROWS = 40, 28
Cell = tuple[int, tuple[int, ...]]              # (its palette, from 0; 64 colours, row by row, 0 the ground)
Cells = list[Cell | None]                       # column by column, None the ground alone
Pixels = dict[tuple[int, int], int]             # (x, y): the colour in its palette, the ground left out

FRAMES = 232

# the logo, one unit = one pixel, from the top left corner of the N (docs/logo/sun/logo.py)
LEFT, TOP = 54, 54
WIDTH, HIGH, STROKE = 213, 80, 10
STEM_2, E_LEFT, E_RIGHT = 52, 74, 114
RADIUS, CENTRE, HORIZON = 45, 168, 42
BARS = ((48, 10, 45), (64, 6, 39), (76, 4, 29))         # the reflection: top, height, half width
TEXT_TOP, TEXT_HIGH, TEXT_WIDTHS = 96, 18, (9, 12, 11, 11, 12, 3, 18, 11)
APART = CENTRE - RADIUS - E_RIGHT               # between the E and the sun: more than a cell, so that no cell holds both

# the timing: first frame, length
RISE, SLIDE, ARMS, SECOND_STEM, SLANTED, FIRST_STEM = (6, 64), (86, 36), (98, 24), (121, 11), (131, 15), (145, 11)
TEXT_FIRST, TEXT_STEP, TEXT_RISE = 156, 3, 18
GLEAM_FIRST, GLEAM_LEAN, GLEAM_WIDTH, GLEAM_STEP = 198, .5, 34, 8       # it leans half a pixel a row; pixels a frame, whole cells
FINE = 6                                        # the points a pixel is measured on, each way


def soft(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def slowing(t: float) -> float:
    return 1 - (1 - min(1.0, max(0.0, t))) ** 3


def part(frame: int, timing: tuple[int, int]) -> float:
    return (frame - timing[0]) / timing[1]


def read_png(path: Path) -> list[bytes]:
    """The rows of an eight-bit PNG without interlace, grey (one byte a pixel) or RGB (three)."""
    data, at, packed = path.read_bytes(), 8, b''
    while at < len(data):
        length, kind = struct.unpack_from('>I4s', data, at)
        body = data[at + 8:at + 8 + length]
        if kind == b'IHDR':
            width, height, *form = struct.unpack('>IIBBBBB', body)
            if form not in ([8, 0, 0, 0, 0], [8, 2, 0, 0, 0]):
                raise ValueError(f'{path.name} is neither an eight-bit grey nor an eight-bit RGB picture')
        elif kind == b'IDAT':
            packed += body
        at += 12 + length
    pixel = 3 if form[1] else 1
    size = width * pixel
    raw, rows, above = zlib.decompress(packed), [], bytes(size)
    for y in range(height):
        kind, row = raw[y * (size + 1)], bytearray()
        for x, byte in enumerate(raw[y * (size + 1) + 1:(y + 1) * (size + 1)]):
            a, b, c = row[x - pixel] if x >= pixel else 0, above[x], above[x - pixel] if x >= pixel else 0
            nearest = min((abs(b - c), 0, a), (abs(a - c), 1, b), (abs(a + b - 2 * c), 2, c))[2]
            row.append(byte + (0, a, b, (a + b) // 2, nearest)[kind] & 255)
        rows.append(bytes(row))
        above = row
    return rows


def read_line() -> list[bytes]:
    """The rows of the small line, 0 to 255."""
    rows = read_png(LINE)
    if (len(rows), len(rows[0])) != (TEXT_HIGH, WIDTH):
        raise ValueError(f'{LINE.name} is not the {WIDTH} x {TEXT_HIGH} grey picture this file expects')
    return rows


def cover(row: list[float], spans: list[tuple[float, float]], share: float) -> None:
    """Add to a row of pixels what the spans cover of each, times `share`; where spans overlap they count once."""
    end = 0.0
    for start, stop in sorted(spans):
        start, stop = max(start, end), min(stop, len(row))
        if start >= stop:
            continue
        end = stop
        for x in range(int(start), math.ceil(stop)):
            row[x] += (min(stop, x + 1) - max(start, x)) * share


def sun_centre(frame: int) -> int:
    return round(160 + (LEFT + CENTRE - 160) * soft(part(frame, SLIDE)))


def draw_sun(frame: int, picture: Pixels) -> None:
    """The sun in the colours 1 to 7 (its edge), its reflection in the colour 14."""
    centre = sun_centre(frame)
    up = round(RADIUS * slowing(part(frame, RISE)) * 2) / 2     # how far it is over the horizon
    if up:
        for y in range(RADIUS):
            row = [0.0] * (2 * RADIUS)
            for n in range(FINE):
                height = y + (n + .5) / FINE - (2 * RADIUS - up)
                if abs(height) < RADIUS:
                    half = math.sqrt(RADIUS ** 2 - height ** 2)
                    cover(row, [(RADIUS - half, RADIUS + half)], 1 / FINE)
            for x, share in enumerate(row):
                if colour := round(share * 7):
                    picture[centre - RADIUS + x, TOP + HORIZON - RADIUS + y] = colour
    for n, (top, height, widest) in enumerate(BARS):
        half = widest * slowing((frame - RISE[0] - 20 - 9 * n) / 36)
        if RISE[1] < frame < 132:               # they stir a little until the sun is in its place
            half -= (1, 1.7, 2.4)[n] * (1 + math.sin((frame - RISE[1]) / 7 + n * 2)) * min(1, (132 - frame) / 24, (frame - RISE[1]) / 14)
        half = max(0, min(round(half), widest))
        for y in range(TOP + top, TOP + top + height):
            for x in range(centre - half, centre + half):
                picture[x, y] = 14


def letter_spans(frame: int, y: float) -> list[tuple[float, float]]:
    """The parts of a line through N and E that are drawn at a frame."""
    spans = []
    right = min(E_RIGHT, sun_centre(frame) - RADIUS - APART - LEFT)     # E's arms leave the sun and run left
    for n, top in enumerate((0, 35, HIGH - STROKE)):
        if top <= y < top + STROKE and (k := slowing((frame - ARMS[0] - 3 * n) / ARMS[1])) > 0:
            spans.append((round(right - (right - E_LEFT) * k), right))
    if y < round(HIGH * soft((frame - ARMS[0] - ARMS[1] + 9) / 14)):    # its stem closes it
        spans.append((E_LEFT, E_LEFT + STROKE))
    if y < round(HIGH * soft(part(frame, SECOND_STEM))):
        spans.append((STEM_2, STEM_2 + STROKE))
    if frame >= SLANTED[0]:                     # from the stem's foot to the top left
        end = STEM_2 + STROKE
        cut = float(STROKE)
        for _ in range(20):
            cut = STROKE * math.hypot(1, (end - cut) / HIGH)
        start = (end - cut) * y / HIGH
        spans.append((max(start, end * (1 - soft(part(frame, SLANTED)))), start + cut))
    if y < round(HIGH * soft(part(frame, FIRST_STEM))):
        spans.append((0, STROKE))
    return [span for span in spans if span[0] < span[1]]


def gleam(frame: int, x: int, y: int) -> int:
    """0 white, 1 the edge of the band, 2 the band."""
    if frame < GLEAM_FIRST or y >= TOP + HIGH:
        return 0
    inside = x + .5 + (y + .5 - TOP - HIGH) * GLEAM_LEAN - (LEFT + E_RIGHT - (frame - GLEAM_FIRST) * GLEAM_STEP)
    share = min(inside, GLEAM_WIDTH - inside) + .5
    return 2 if share > .75 else 1 if share > .25 else 0


def draw_letters(frame: int, line: list[bytes], picture: Pixels) -> None:
    """The letters in the colours 1 to 7 (white), 8 to 14 (the gleam) and 15 (its edge)."""
    def put(x: int, y: int, share: float) -> None:
        colour = round(round(share * 15) / 15 * 7)
        if colour:
            band = gleam(frame, x, y)
            picture[x, y] = 15 if band == 1 and colour == 7 else colour + 7 if band == 2 else colour
    if frame >= ARMS[0]:
        for y in range(HIGH):
            row = [0.0] * E_RIGHT
            for n in range(FINE):
                cover(row, letter_spans(frame, y + (n + .5) / FINE), 1 / FINE)
            for x, share in enumerate(row):
                put(LEFT + x, TOP + y, share)
    gap, start = (WIDTH - sum(TEXT_WIDTHS)) / 7, 0.0
    for n, width in enumerate(TEXT_WIDTHS):     # each comes up over a line, as the sun did
        up = round(TEXT_HIGH * slowing((frame - TEXT_FIRST - TEXT_STEP * n) / TEXT_RISE))
        for y in range(up):
            for x in range(round(start), round(start) + width):
                put(LEFT + x, TOP + TEXT_TOP + TEXT_HIGH - up + y, line[y][x] / 255)
        start += width + gap


def light(frame: int) -> Light:
    """The sun lights up as it rises, the reflection with it."""
    up = soft((frame - RISE[0]) / 60)
    return Top('low_sun', 'sun', up), Top('sea', level=.55 + .45 * up), Top('letters'), Top('gleam')


def cells_of(*layers: Pixels) -> Cells:
    """The cells of a frame from the pixels of each palette."""
    cells: Cells = [None] * (COLUMNS * ROWS)
    for palette, picture in enumerate(layers):
        for at in {ROWS * (x // 8) + y // 8 for x, y in picture}:
            if cells[at] is not None:
                raise ValueError('a cell holds both the sun and a letter')
            left, top = at // ROWS * 8, at % ROWS * 8
            cells[at] = (palette, tuple(picture.get((left + x, top + y), 0) for y in range(8) for x in range(8)))
    return cells


def pictures() -> Iterator[Cells]:
    line = read_line()
    for frame in range(FRAMES):
        sun: Pixels = {}
        ink: Pixels = {}
        draw_sun(frame, sun)
        draw_letters(frame, line, ink)
        yield cells_of(sun, ink)


def finished() -> tuple[Pixels, Pixels]:
    """The finished logo, the last picture of every opening: the pixels of the sun and its reflection, those of the letters."""
    sun: Pixels = {}
    ink: Pixels = {}
    draw_sun(FRAMES - 1, sun)
    draw_letters(FRAMES - 1, read_line(), ink)
    return sun, ink
