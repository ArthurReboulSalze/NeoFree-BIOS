"""The moods of colour of the opening (spec/features/06 §5): the owner's list is docs/logo/sun/moods.txt, whose head says the rule.

The openings (opening_art.py, opening_horizon.py, opening_pulse.py) were drawn with the colours below, those of the first mood, Blue. Here each of them
gets its counterpart in a mood: at the same place between the same two parts of the logo. MIT licence, see ../LICENSE."""
from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

LIST = Path(__file__).resolve().parents[1] / 'docs' / 'logo' / 'sun' / 'moods.txt'
Colour = tuple[int, int, int]                   # five bits per component
Shade = tuple[float, ...]                       # eight bits per component, not rounded

LIGHT = .6                                      # how far the light goes from the sun, or from the reflection, to the letters or to the ground


def mixed(a: Shade, b: Shade, k: float) -> Shade:
    return tuple(x * (1 - k) + y * k for x, y in zip(a, b))


def five_bits(colour: Shade) -> Colour:
    return tuple(round(min(255.0, max(0.0, c)) / 255 * 31) for c in colour)


class Paint(NamedTuple):
    """The colours the openings mix; make_opening.py puts them in the ROM in this order."""
    ground: Shade
    letters: Shade
    sun: Shade
    sea: Shade                                  # the reflection
    low_sun: Shade                              # the sun before it lights up
    pale_sun: Shade                             # the sun's light at its strongest
    bright_sea: Shade                           # the same for the reflection
    gleam: Shade                                # the light that crosses the letters
    gleam_edge: Shade
    line: Shade                                 # the lines of light of « Horizon »
    dim_letters: Shade                          # the letters before they lock
    dark_letters: Shade                         # and as they come out of the dark


class Top(NamedTuple):
    """The full colour of a part in a frame: from the colour `a` of the paint `share` of the way to `b`, then at `level` between the ground (0) and that (1)."""
    a: str
    b: str = ''                                 # empty: `a` alone
    share: float = 0.0
    level: float = 1.0


#: What is lit in a frame: the sun, its reflection, the letters, and the letters' second colours (the gleam, the lines, a letter that waits its turn). Each has
#: seven colours, even steps from the ground to its top: those of a smoothed edge. The sun's palette has the first two parts (colours 1 to 7, 8 to 14), the letters'
#: the others; the colour 15 of both is the edge of the gleam.
Light = tuple[Top, Top, Top, Top]
STEPS = 7


BLUE = Paint(ground=tuple(c * 255 / 31 for c in (1, 1, 3)), letters=(255, 255, 255), sun=(47, 134, 255), sea=(20, 80, 220), low_sun=(20, 80, 220),
             pale_sun=(150, 200, 255), bright_sea=(47, 134, 255), gleam=(96, 172, 255), gleam_edge=(176, 214, 255), line=(176, 214, 255),
             dim_letters=(190, 205, 235), dark_letters=(70, 130, 255))


def palettes(light: Light, paint: Paint) -> list[list[Colour]]:
    """The fifteen colours of the sun's palette and of the letters'."""
    ramps = []
    for top in light:
        full = getattr(paint, top.a)
        full = mixed(paint.ground, mixed(full, getattr(paint, top.b or top.a), top.share), top.level)
        ramps.append([five_bits(mixed(paint.ground, full, n / STEPS)) for n in range(1, STEPS + 1)])
    edge = [five_bits(paint.gleam_edge)]
    return [ramps[0] + ramps[1] + edge, ramps[2] + ramps[3] + edge]


def place(colour: Shade, a: Shade, b: Shade) -> float:
    """Where a colour lies between a (0) and b (1): the nearest point of the line."""
    way = [y - x for x, y in zip(a, b)]
    return min(1.0, max(0.0, sum((c - x) * w for c, x, w in zip(colour, a, way)) / sum(w * w for w in way)))


def paint(ground: Shade, letters: Shade, sun: Shade, sea: Shade, light_ground: bool) -> Paint:
    """The colours of a mood from the four it names."""
    ground = tuple(c * 255 / 31 for c in five_bits(ground))
    to, blue_to = ground if light_ground else letters, BLUE.letters
    sun_light, sea_light = mixed(sun, to, LIGHT), mixed(sea, to, LIGHT)
    blue_sun_light, blue_sea_light = mixed(BLUE.sun, blue_to, LIGHT), mixed(BLUE.sea, blue_to, LIGHT)

    def between(name: str, a: Shade, b: Shade, blue_a: Shade, blue_b: Shade) -> Shade:
        return mixed(a, b, place(getattr(BLUE, name), blue_a, blue_b))
    return Paint(ground, letters, sun, sea,
                 low_sun=between('low_sun', ground, sun, BLUE.ground, BLUE.sun),
                 pale_sun=between('pale_sun', sun, sun_light, BLUE.sun, blue_sun_light),
                 bright_sea=between('bright_sea', sea, sea_light, BLUE.sea, blue_sea_light),
                 gleam=between('gleam', sun, sun_light, BLUE.sun, blue_sun_light),
                 gleam_edge=between('gleam_edge', sun, sun_light, BLUE.sun, blue_sun_light),
                 line=letters,
                 dim_letters=between('dim_letters', ground, letters, BLUE.ground, BLUE.letters),
                 dark_letters=between('dark_letters', ground, letters, BLUE.ground, BLUE.letters))


def moods() -> dict[str, Paint]:
    """Every mood of the list, in its order; the first is Blue, with the colours the openings were drawn in."""
    found: dict[str, Paint] = {}
    for line in LIST.read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith(';'):
            continue
        row = re.fullmatch(r'(\S.*?)\s+' + r'([0-9A-F]{6})\s+' * 3 + r'([0-9A-F]{6})(\s+light ground)?\s*', line)
        if not row:
            raise ValueError(f'{LIST.name}: not « name, four colours »: {line}')
        name, *four, light = row.groups()
        four = [tuple(bytes.fromhex(colour)) for colour in four]
        if name in found:
            raise ValueError(f'{LIST.name}: {name} twice')
        if not found and [five_bits(c) for c in four] != [five_bits(c) for c in (BLUE.ground, BLUE.letters, BLUE.sun, BLUE.sea)]:
            raise ValueError(f'{LIST.name}: the first mood is not the one the openings were drawn in')
        found[name] = paint(*four, bool(light)) if found else BLUE
    return found
