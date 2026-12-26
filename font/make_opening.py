"""Turn the openings (spec/features/06; their art: font/opening_art.py, opening_horizon.py and opening_pulse.py) and the moods of colour (opening_moods.py)
into fix tiles, numbers and packed map changes. Run by hand, not by the build:

    python font/make_opening.py         (the standard library only)

Writes two files that are committed: `font/opening.txt` (the tiles, in the format of glyphs.txt) and `src/menu/opening_data.s` (the steps, the
pictures as changes from one to the next, what is lit, the moods). The result is deterministic. src/menu/opening.s plays it.

An opening is a list of frames, each the 40 x 28 cells of the screen (`Cells` in opening_art.py) and what is lit then (`Light` in opening_moods.py). They share
their tiles and end on the same picture. What does not fit is refused. When more than about 900 cells change at once, the last ones are seen a frame late.

**The colours are worked out by the ROM**, a frame ahead, from the twelve colours of the mood: ready-made, the 1,003 different ones of the three openings would take
20 KB in ten moods. `rom_colours` does the same sums, bit for bit; the tool checks that they stay within one step of 31 of the art's.

MIT licence, see ../LICENSE."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

import opening_art
import opening_horizon
import opening_moods
import opening_pulse
from opening_art import COLUMNS, ROWS, Cells
from opening_moods import STEPS, Colour, Light, Paint, Top

ROOT = Path(__file__).resolve().parents[1]
Frame = tuple[Cells, Light]
FIX_MAP, FIX_ROWS, FIRST_ROW = 0x7000, 32, 2
FIRST_TILE, LAST_TILE, BLANK = 0x3C0, 0xFFF, 0x020      # spec/features/06 §4; up to $7FF it shows on a 64 KiB fix chip too
FIRST_PALETTE, PALETTES = 1, 2                  # palette 0 stays the core's
MOST_FRAMES = 238                               # of the 292 of a start (06 §1): the finished logo stays 45 frames before the 8 of the fade (T-06-11)
MOST_BYTES = 0xA000 - 0x400                     # 40 KiB for the data and the code (06 §4), 1 KiB kept for opening.s
LITERAL, SAME, COUNTING = 0, 1, 2               # the kinds of run of opening.s
UNIT, WHOLE = 1 << 10, 1 << 14                  # in the ROM's sums: a step of 31 of a component; 1 for a share or a level
SEVENTH = 0x10000 // STEPS                      # one over STEPS
HALF = UNIT // 2 + 2                            # to round; 2 for what the cut sums lose on the way
LIGHTS = [min(0xFFFF, (n * 0x10000 + 3) // 7) for n in range(8)]      # the light of a frame, black to full, of 65,536: the fades
ORDER = Paint._fields                           # of a mood's colours in the ROM: three words each
Recipe = tuple[tuple[int, int, int, int], ...]  # for each part: the two colours, the share, the level


class DoesNotFit(ValueError):
    """The art is over a limit of the page: the message says which, and by how much."""


def runs(before: list[int], after: list[int]) -> list[tuple[int, int, list[int]]]:
    """The changes from one map to the next: (address, kind, words), each run inside a column. SAME: one word all along; COUNTING: one more
    each time."""
    found = []
    for column in range(COLUMNS):
        row = 0
        while row < ROWS:
            at = ROWS * column + row
            if before[at] == after[at]:
                row += 1
                continue
            end = row
            while end < ROWS and before[ROWS * column + end] != after[ROWS * column + end]:
                end += 1
            while row < end:                    # cut into the kinds: a kind that repeats is worth it from three words on
                words = after[ROWS * column + row:ROWS * column + end]
                same, counting = (next((n for n in range(1, len(words)) if words[n] != words[0] + step * n), len(words)) for step in (0, 1))
                kind, length = max((same, SAME), (counting, COUNTING))[::-1]
                if length < 3:
                    kind = LITERAL
                    length = next((n for n in range(1, len(words) - 2) if words[n + 1] - words[n] in (0, 1)
                                   and words[n + 2] - words[n + 1] == words[n + 1] - words[n]), len(words))
                found.append((FIX_MAP + FIX_ROWS * column + FIRST_ROW + row, kind, words[:length]))
                row += length
    return found


def pack(changes: list[tuple[int, int, list[int]]]) -> list[int]:
    """The words of a picture for opening.s: for each run its address, kind << 8 | count, then its word or words; a 0 ends it."""
    out = []
    for address, kind, words in changes:
        out += [address, kind << 8 | len(words), *(words if kind == LITERAL else words[:1])]
    return [*out, 0]


def colour_word(colour: Colour) -> int:
    """The colour word of the video chip: the upper four bits of each component, then its lowest bit [spec v0/04]."""
    r, g, b = colour
    return (r & 1) << 14 | (g & 1) << 13 | (b & 1) << 12 | r >> 1 << 8 | g >> 1 << 4 | b >> 1


def rom_paint(paint: Paint) -> list[tuple[int, ...]]:
    """The colours of a mood as the ROM has them."""
    return [tuple(round(part * 31 / 255 * UNIT) for part in colour) for colour in paint]


def rom_recipe(light: Light) -> Recipe:
    def one(top: Top) -> tuple[int, int, int, int]:
        if not (0 <= top.share <= 1 and 0 <= top.level <= 1):
            raise ValueError(f'a share and a level are 0 to 1: {top}')
        return ORDER.index(top.a), ORDER.index(top.b or top.a), round(top.share * WHOLE), round(top.level * WHOLE)
    if len(light) != 2 * PALETTES:
        raise ValueError(f'{len(light)} parts are lit, not {2 * PALETTES}')
    return tuple(map(one, light))


def rom_colours(recipe: Recipe, paint: list[tuple[int, ...]], light: int = 7) -> list[int]:
    """What ready_colours of opening.s works out: the 16 words of each palette, the first one the ground."""
    dim = [tuple(part * LIGHTS[light] >> 16 for part in colour) for colour in paint]
    ground, edge = dim[0], dim[ORDER.index('gleam_edge')]

    def word(colour: Iterable[int]) -> int:
        return colour_word(tuple(part // UNIT for part in colour))
    out: list[int] = []
    for number, (a, b, share, level) in enumerate(recipe):
        step = []
        for low, one, other in zip(ground, dim[a], dim[b]):
            top = one + ((other - one) * share * 4 >> 16)
            step.append(((top - low) * level * 4 >> 16) * SEVENTH >> 16)
        if number % 2 == 0:
            out.append(word(part + HALF for part in ground))
        out += [word(part + HALF + n * more for part, more in zip(ground, step)) for n in range(1, STEPS + 1)]
        if number % 2:
            out.append(word(part + HALF for part in edge))
    return out


class Openings:
    """The openings ready for the ROM. `at[opening][frame]` gives the numbers, from 0, of the map and of the recipe of the colours shown at a frame."""

    def __init__(self, paints: Sequence[Paint], openings: Sequence[Iterable[Frame]]):
        self.paints = [rom_paint(paint) for paint in paints]
        self.tiles: dict[tuple[int, ...], int] = {}
        self.maps: list[list[int]] = []         # the whole map of each picture
        self.recipes: list[Recipe] = []
        self.at: list[list[tuple[int, int]]] = []
        self.steps: list[list[list[int]]] = []  # for each opening: frames, the new recipe or 0, the new picture or 0
        self.pictures: list[list[int]] = []
        blank = [BLANK] * (COLUMNS * ROWS)
        known: dict[tuple, int] = {}            # the recipes that give the same colours in every mood are one
        numbers: dict[Recipe, int] = {}
        for frames in openings:
            steps: list[list[int]] = []
            at: list[tuple[int, int]] = []
            before = blank
            for number, (cells, light) in enumerate(frames):
                words, recipe = self.check(number, cells), rom_recipe(light)
                if recipe not in numbers:
                    given = tuple(tuple(rom_colours(recipe, paint)) for paint in self.paints)
                    numbers[recipe] = known.setdefault(given, len(self.recipes))
                    if numbers[recipe] == len(self.recipes):
                        self.recipes.append(recipe)
                new_map, new_colours = not at or words != before, not at or numbers[recipe] != at[-1][1]
                if new_map:
                    self.maps.append(words)
                    self.pictures.append(pack(runs(before, words)))
                    before = words
                at.append((len(self.maps) - 1, numbers[recipe]))
                if new_map or new_colours or steps[-1][0] == 255:
                    steps.append([0, (at[-1][1] + 1) * new_colours, len(self.maps) * new_map])
                steps[-1][0] += 1
            if not steps:
                raise ValueError('no frame')
            if len(at) > MOST_FRAMES:
                raise DoesNotFit(f'{len(at)} frames, {len(at) - MOST_FRAMES} too many')
            self.steps.append(steps)
            self.at.append(at)
        if any(self.maps[at[-1][0]] != before for at in self.at):
            raise ValueError('the openings do not end on the same picture')
        if len(self.recipes) > 255:
            raise DoesNotFit(f'{len(self.recipes)} sets of colours, {len(self.recipes) - 255} too many')
        self.last = pack(runs(blank, before))
        self.size = (sum(4 + 4 * len(steps) + 2 for steps in self.steps) + 4 * len(self.pictures) + 2 * sum(map(len, [*self.pictures, self.last]))
                     + 12 * PALETTES * len(self.recipes) + 6 * len(ORDER) * len(paints))
        if self.size > MOST_BYTES:
            raise DoesNotFit(f'{self.size} bytes of data, {self.size - MOST_BYTES} too many')

    def check(self, number: int, cells: Cells) -> list[int]:
        """The map words of a frame."""
        if len(cells) != COLUMNS * ROWS:
            raise ValueError(f'frame {number}: {len(cells)} cells, not {COLUMNS} x {ROWS}')
        words = []
        for cell in cells:
            if cell is None:
                words.append(BLANK)
                continue
            palette, tile = cell
            if not (0 <= palette < PALETTES and len(tile) == 64 and min(tile) >= 0 and max(tile) <= 15):
                raise ValueError(f'frame {number}: a cell is a palette and 64 colours of 0 to 15')
            place = self.tiles.setdefault(tile, FIRST_TILE + len(self.tiles))
            if place > LAST_TILE:
                raise DoesNotFit(f'frame {number}: more than {LAST_TILE + 1 - FIRST_TILE} tiles')
            words.append(FIRST_PALETTE + palette << 12 | place)
        return words

    def tiles_text(self) -> str:
        lines = ['; The tiles of the openings, made by font/make_opening.py. Do not edit: run the tool again.',
                 '; The format is that of glyphs.txt. MIT licence, see ../LICENSE.', '']
        for tile, number in self.tiles.items():
            lines += [f'T+{number:03X}', *(''.join('.123456789ABCDEF'[i] for i in tile[8 * y:8 * y + 8]) for y in range(8)), '']
        return '\n'.join(lines)

    def data_text(self) -> str:
        def words(values: Sequence[int]) -> list[str]:
            return ['        dc.w    ' + ','.join(f'${v:04X}' for v in values[i:i + 16]) for i in range(0, len(values), 16)]
        out = ['; opening_data.s - what the openings show, made by font/make_opening.py. Do not edit: run the tool again.',
               '; The formats: opening.s. MIT licence, see ../../LICENSE.', '',
               f'OPENINGS        equ {len(self.steps)}',
               f'MOODS           equ {len(self.paints)}',
               f'SHADES          equ {len(ORDER)}                      ; the colours of a mood: {", ".join(ORDER)}',
               f'SHADE_EDGE      equ {ORDER.index("gleam_edge")}',
               f'LAST_COLOURS    equ {self.at[0][-1][1] + 1}                      ; the colours of the last picture', '', 'opening_starts:']
        out += [f'        dc.l    opening_steps_{n}' for n in range(len(self.steps))]
        for n, steps in enumerate(self.steps):
            out += [f'opening_steps_{n}:                        ; {len(self.at[n])} frames: frames, colours (0: the same), picture (0: the same)']
            out += [f'        dc.b    {frames},{colours}\n        dc.w    {picture}' for frames, colours, picture in steps]
            out += ['        dc.w    0']
        out += ['opening_pictures:', *(f'        dc.l    opening_{n}' for n in range(1, len(self.pictures) + 1))]
        for n, picture in enumerate(self.pictures, 1):
            out += [f'opening_{n}:', *words(picture)]
        out += ['opening_last:                           ; the last picture, from an empty screen', *words(self.last)]
        out += ['opening_colours:                        ; for each part: its two shades, the share of the second, the level']
        for recipe in self.recipes:
            out += words([word for a, b, share, level in recipe for word in (6 * a << 8 | 6 * b, share, level)])
        out += ['opening_moods:                          ; red, green, blue of each shade; 1,024 for a step of 31']
        for paint in self.paints:
            out += words([part for colour in paint for part in colour])
        return '\n'.join(out) + '\n'


ARTS = (opening_art, opening_horizon, opening_pulse)


def frames_of(art) -> list[Frame]:
    return [(cells, art.light(frame)) for frame, cells in enumerate(art.pictures())]


def the_openings() -> Openings:
    return Openings(list(opening_moods.moods().values()), [frames_of(art) for art in ARTS])


def main() -> None:
    op = the_openings()
    (ROOT / 'font' / 'opening.txt').write_text(op.tiles_text(), encoding='ascii', newline='\n')
    (ROOT / 'src' / 'menu' / 'opening_data.s').write_text(op.data_text(), encoding='ascii', newline='\n')
    for art, at in zip(ARTS, op.at):
        maps = [[BLANK] * (COLUMNS * ROWS), *(op.maps[number] for number, _ in at)]
        most = max(sum(a != b for a, b in zip(before, after)) for before, after in zip(maps, maps[1:]))
        print(f'{art.__name__}: {len(at)} frames of {MOST_FRAMES}, {len({number for number, _ in at})} pictures, at most {most} cells changed at once')
    print(f'{len(op.tiles)} tiles of {LAST_TILE + 1 - FIRST_TILE}, up to ${max(op.tiles.values()):03X}; {len(op.recipes)} sets of colours, {len(op.paints)} moods; '
          f'{op.size} bytes of data of {MOST_BYTES}')


if __name__ == '__main__':
    main()
