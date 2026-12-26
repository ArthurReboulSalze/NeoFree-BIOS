"""« Horizon », the second opening (spec/features/06 §5): a line of light is drawn along the horizon; the reflection unfolds under it, then the sun is built on it
stratum by stratum and the letters open out of it, up and down. FREEBIOS takes the place of a second line; a dash of light runs under the logo at the end.

Chosen by the owner on 24 December 2026 from the mock-up docs/logo/sun/more/anim_a_horizon.py, whose measures and timing these are; drawn here again from our own
last picture, with the standard library only, so that it shares the tiles of the first opening. MIT licence, see ../LICENSE."""
from __future__ import annotations

import math
from typing import Iterator

from opening_art import BARS, CENTRE, HIGH, HORIZON, LEFT, TOP, WIDTH, Cells, Pixels, cells_of, finished, part, slowing, soft
from opening_moods import Light, Top

FRAMES = 232
RIGHT = LEFT + WIDTH
MIDDLE, HALF = LEFT + WIDTH / 2, WIDTH / 2      # of the logo's width
LINE_Y, THICK = 94, 2                           # the last two rows of the sun
FOOT = LEFT + CENTRE - 45                       # the sun's left edge
LIT = 14                                        # the colour of the lines, in the letters' palette; in the sun's, the reflection

# the timing: first frame, length
LINE, RETREAT = (6, 50), (86, 30)               # the line spreads; it draws back to the foot of the sun
BAR_FIRST, BAR_LENGTH = (44, 52, 60), 24        # the reflection, bar after bar
STRATA, STRATUM = 86, 8                         # the sun: a row of cells every 8 frames, two cells wider each way at each frame
E_FIRST, N_FIRST, ROW_STEP = 96, 124, 2         # the letters open from the horizon, a row of cells each way every 2 frames
ARMS = (108, 18)                                # E's arms run out of its stem
LOCK = (146, 10)                                # everything takes its full colour
TEXT_LINE, TEXT_OPEN = (156, 11), 167           # the second line, then the letters in its place, a column of cells a frame
TEXT_LINE_Y = 158
DASH, DASH_Y = (198, 24), 174
E_LEFT, E_STEM = 120, 144                       # on the screen: between N and E; the cell where E's arms start
E_ARMS = ((54, 64, 3), (124, 134, 3), (89, 99, 0))      # rows, frames of delay


def spread(half: float) -> tuple[int, int]:
    return round(MIDDLE - max(1, half)), round(MIDDLE + max(1, half))


def lines(frame: int) -> Pixels:
    """The three lines of light."""
    found: Pixels = {}

    def draw(top: int, left: int, right: int) -> None:
        found.update({(x, y): LIT for x in range(left, right) for y in range(top, top + THICK)})
    if LINE[0] <= frame < sum(RETREAT) + 8:
        left, right = spread(HALF * soft(part(frame, LINE)))
        draw(LINE_Y, max(left, round(LEFT + (FOOT - LEFT) * soft(part(frame, RETREAT)))), right)
    if TEXT_LINE[0] <= frame:
        left, right = spread(HALF * (1 - (1 - min(1.0, part(frame, TEXT_LINE))) ** 2))
        if frame >= TEXT_OPEN:                  # the letters have come up to there
            left = max(left, 8 * (7 + frame - TEXT_OPEN))
        draw(TEXT_LINE_Y, left, right)
    if 0 <= part(frame, DASH) < 1:
        head, tail = (round(LEFT + WIDTH * soft((part(frame, DASH) - late) / .8)) for late in (0, .2))
        if head - tail >= 8 or tail % 8 == 0 or head % 8 == 0:      # never a piece alone inside a cell: there is no such tile
            draw(DASH_Y, tail, head)
    return found


def sun_shown(frame: int, x: int, y: int) -> bool:
    if y >= TOP + HORIZON:                      # the reflection
        top, height, half = next(bar for bar in BARS if TOP + bar[0] <= y < TOP + bar[0] + bar[1])
        first = BAR_FIRST[BARS.index((top, height, half))]
        reach = round(half * slowing((frame - first) / BAR_LENGTH))
        return LEFT + CENTRE - reach <= x < LEFT + CENTRE + reach
    wide = frame - STRATA - STRATUM * (11 - y // 8)
    return wide >= 0 and 27 - 2 * wide <= x // 8 <= 28 + 2 * wide


def ink_shown(frame: int, x: int, y: int) -> bool:
    if y >= TOP + HIGH:                         # FREEBIOS
        return x // 8 <= 6 + frame - TEXT_OPEN and frame >= TEXT_OPEN
    rows = (frame - (E_FIRST if x >= E_LEFT else N_FIRST)) // ROW_STEP
    if rows < 0 or not 11 - rows <= y // 8 <= 12 + rows:
        return False
    if x >= E_LEFT:
        for top, bottom, late in E_ARMS:
            if top <= y < bottom:
                return x < round(E_STEM + 24 * slowing((frame - ARMS[0] - late) / ARMS[1]))
    return True


def pictures() -> Iterator[Cells]:
    whole_sun, whole_ink = finished()
    for frame in range(FRAMES):
        sun = {at: colour for at, colour in whole_sun.items() if sun_shown(frame, *at)}
        ink = {at: colour for at, colour in whole_ink.items() if ink_shown(frame, *at)}
        taken = {(x // 8, y // 8) for x, y in (*sun, *ink)}         # a cell of the logo takes the place of the line
        yield cells_of(sun, {at: colour for at, colour in lines(frame).items() if (at[0] // 8, at[1] // 8) not in taken} | ink)


def light(frame: int) -> Light:
    """The letters stay a little under their full colour until everything locks; the sun breathes then, and once more at the end."""
    lock = round(soft(part(frame, LOCK)) * 4) / 4
    swell = math.sin(math.pi * min(1.0, max(0.0, (frame - LOCK[0]) / 22 if frame < 190 else (frame - 196) / 24))) ** 2
    swell = round(swell * 6) / 6 * .7
    return Top('sun', 'pale_sun', swell), Top('sea', 'bright_sea', swell), Top('dim_letters', 'letters', lock), Top('line')
