"""« Pulse », the third opening (spec/features/06 §5): nothing moves. The logo is there in the dark and lights up on a slow beat, one part after the other: the sun,
its reflection, E, N, then FREEBIOS; a last breath of light passes over N and E. Only the colours change.

Chosen by the owner on 24 December 2026 from the mock-up docs/logo/sun/more/anim_b_pulse.py, whose measures and timing these are; drawn here again from our own
last picture, with the standard library only, so that it shares the tiles of the first opening. MIT licence, see ../LICENSE."""
from __future__ import annotations

import math
from typing import Iterator

from opening_art import HIGH, TOP, Cells, cells_of, finished, soft
from opening_moods import Light, Top

FRAMES = 232
E_LEFT = 120                                    # on the screen: between N and E
FIRST, RATE = 6, 2                              # the colours change every other frame from this one
PLACE_SUN, PLACE_LETTERS, TEXT, BACK = 2, 80, 157, 224  # when the parts are put on the screen, still dark; N and E back in the first colours

# the beats: (first frame, level); the light jumps a little over each level, then settles on it. 1 is the full colour
DISC = ((6, .2), (22, .38), (38, .56), (54, .74), (70, .9), (86, 1), (102, 1), (118, 1), (134, 1))
SEA = ((24, .3), (40, .5), (56, .7), (72, .88), (88, 1), (104, 1), (120, 1), (136, 1))
LETTER_E = ((88, .3), (104, .55), (120, .8))
LETTER_N = ((106, .3), (122, .55), (138, .8))
ATTACK, FALL = 2, 6.0


def pulse(frame: int, beats: tuple[tuple[int, float], ...], over: float = .16) -> float:
    level = before = 0.0
    for first, wanted in beats:
        if frame < first:
            break
        since = frame - first
        level = (before + (wanted + over - before) * (since + 1) / ATTACK if since < ATTACK
                 else wanted + over * math.exp(-(since - ATTACK + 1) / FALL * 3))
        before = wanted
    return level


def lock(frame: int, level: float) -> float:
    """The strongest moment: everything swells from 148 to its top at 156, then rests."""
    if frame < 148:
        return level
    if frame <= 156:
        return level + (1.3 - level) * soft((frame - 148) / 8)
    return 1 + .3 * (1 - soft((frame - 156) / 12))


def breath(frame: int, first: int) -> float:
    return math.sin(math.pi * min(1.0, max(0.0, (frame - first) / 20))) ** 2


def letters(level: float) -> Top:
    level = min(1.0, max(0.0, level))
    return Top('dark_letters', 'letters', level ** 1.5, level)


def pictures() -> Iterator[Cells]:
    sun, ink = finished()
    text = {at: colour for at, colour in ink.items() if at[1] >= TOP + HIGH}
    for frame in range(FRAMES):
        shown = dict(text) if frame >= TEXT else {}
        if frame >= PLACE_LETTERS:
            for (x, y), colour in ink.items():
                if y < TOP + HIGH:              # N in the colours 8 to 14; E too once FREEBIOS has the first ones
                    second = frame < BACK if x < E_LEFT else TEXT <= frame < BACK + 2
                    shown[x, y] = colour + 7 * second
        yield cells_of(sun if frame >= PLACE_SUN else {}, shown)


def light(frame: int) -> Light:
    if frame >= FIRST:
        frame = FIRST + (frame - FIRST) // RATE * RATE
    disc, sea = lock(frame, pulse(frame, DISC)), lock(frame - 2, pulse(frame, SEA))
    if 196 <= frame < BACK:                     # the last light: the sun breathes, then N and E
        disc, sea = 1 + .3 * breath(frame, 196), 1 + .3 * breath(frame, 200)
    if frame < TEXT:
        first, second = (letters(lock(frame, pulse(frame, beats, .12))) for beats in (LETTER_E, LETTER_N))
    else:
        first = letters(.5 * soft((frame - 160) / 10) + .5 * soft((frame - 176) / 10))              # two swells, on the beat
        second = Top('letters', 'gleam', .75 * breath(frame, 202))
    if frame >= 222:
        first = second = Top('letters')
    # over 1, a part goes on towards its light
    return (Top('low_sun', 'sun', soft(disc), disc) if disc <= 1 else Top('sun', 'pale_sun', min(1, (disc - 1) / .3) * .75),
            Top('sea', level=sea) if sea <= 1 else Top('sea', 'bright_sea', min(1, (sea - 1) / .3) * .8), first, second)
