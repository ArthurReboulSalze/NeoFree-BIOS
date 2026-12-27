"""F-06 and F-09 (spec/features/06): the openings, their moods of colour and their fades. Tests T-06-1 to T-06-8, T-06-11 and T-06-12 of that page, and those of
the tool that makes their data (font/make_opening.py). The draws are in test_f9_draws.py.

The art is font/opening_art.py, opening_horizon.py and opening_pulse.py. These tests compare the ROM with what the tool was given, never with fixed pictures:
they stay as they are when the art changes. MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import hashlib
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from f_draws import BLOCK, PLACE, SIZE, after, counts, machine, memory, packed
from f_util import (ABOUT, CART, CONSOLE, ENTER, FIRST_ENTRY, FIX_MAP, HELD, LATER_ENTRY, RESTARTED, Screen, menu_symbol, picture_hash, resets, roms_with, run,
                    run_harness)
from s2_util import LOW_PRIORITY, MAME, NO_MAME, ROOT, built, built_mame, read_png
from test_s6_panel import ROMS, system_only, why_skip

sys.path.insert(0, str(ROOT / 'font'))
import make_opening                             # noqa: E402
import opening_art                              # noqa: E402
import opening_moods                            # noqa: E402
import make_sfix                                # noqa: E402

FRESH, USED = FIRST_ENTRY, LATER_ENTRY          # the first entry of the two kinds of boot, in the harness's frames
BLANK_MAP = [make_opening.BLANK] * (make_opening.COLUMNS * make_opening.ROWS)
#: At the end of frame f of the harness, the fix map and the colours are those of frame f - LATE of the opening, counted from 0.
LATE = 4
SEEN = 2                                        # the picture taken at the end of the harness's frame n + 2 is that of frame n
TIME = FRESH - 8                                # the frames an opening has; nothing is drawn in the last one
SUN, HORIZON, PULSE = range(3)
BLUE, INK = 0, 4                                # moods: the first, and one with a light ground


@functools.cache
def openings() -> make_opening.Openings:
    return make_opening.the_openings()


def light(frame: int, pressed: bool = False, time: int = TIME) -> int:
    """The light of a frame of the opening, 0 to 7: the fades (§5)."""
    return min(7 if pressed else frame, time - 2 - frame, 7)


def parts(word: int) -> tuple[int, int, int]:
    """Red, green, blue of a colour word, 0 to 31."""
    return word >> 7 & 30 | word >> 14 & 1, word >> 3 & 30 | word >> 13 & 1, word << 1 & 30 | word >> 12 & 1


def shown(words: list[int]) -> list[int]:
    """The cells the picture shows, of a whole fix map."""
    return [words[32 * x + make_opening.FIRST_ROW + y] for x in range(make_opening.COLUMNS) for y in range(make_opening.ROWS)]


def apply(cells: list[int], packed: list[int]) -> list[int]:
    """What src/menu/opening.s does with the words of a picture."""
    cells, at = cells[:], 0
    while packed[at]:
        address, head = packed[at:at + 2]
        kind, count = head >> 8, head & 0xFF
        used = count if kind == make_opening.LITERAL else 1
        words = packed[at + 2:at + 2 + used]
        at += 2 + used
        column, row = divmod(address - make_opening.FIX_MAP, 32)
        start = make_opening.ROWS * column + row - make_opening.FIRST_ROW
        assert 0 <= row - make_opening.FIRST_ROW and row - make_opening.FIRST_ROW + count <= make_opening.ROWS, 'inside the column'
        if kind == make_opening.SAME:
            words = words * count
        elif kind == make_opening.COUNTING:
            words = [words[0] + n for n in range(count)]
        cells[start:start + count] = words
    assert at == len(packed) - 1, 'the 0 ends it'
    return cells


def stress() -> list[make_opening.Frame]:
    """The heaviest opening: in its first five frames and its last one every cell and every colour change. It is as long as one may be, and its last picture comes
    in its last frame, cut in the runs that take longest: three equal cells, then one alone."""
    numbers = random.Random(6)
    pattern = [numbers.randrange(1, 16) for _ in range(64)]

    def cells(shift: int, by_threes: bool = False) -> opening_art.Cells:
        found = []
        for column in range(40):
            for row in range(28):
                kind = row - row % 4 if by_threes and row % 4 < 3 else row
                turn = (column * kind + shift) % 11
                found.append(((7 * column + 4 * kind + shift) % 2, tuple((n + turn) % 15 + 1 for n in pattern)))
        return found

    def lit() -> opening_moods.Light:
        return tuple(opening_moods.Top(*numbers.sample(make_opening.ORDER, 2), numbers.random(), numbers.random()) for _ in range(4))
    first = [(cells(shift), lit()) for shift in range(5)]
    still = make_opening.MOST_FRAMES - len(first) - 1
    return [*first, *[(first[-1][0], first[0][1])] * still, (cells(5, True), lit())]


DARK = (opening_moods.Top('ground'),) * 4
STILL = [([None] * 1120, DARK)]
BLUE_ALONE = [opening_moods.BLUE]


class Tool(unittest.TestCase):
    """The tool: what the ROM holds gives back the pictures it was given, and it refuses what does not fit."""

    def check(self, paints: list[opening_moods.Paint], arts: list[list[make_opening.Frame]]) -> make_opening.Openings:
        op = make_opening.Openings(paints, arts)
        tiles = {number: tile for tile, number in op.tiles.items()}
        for steps, frames in zip(op.steps, arts, strict=True):
            at, cells, recipe = [], BLANK_MAP, 0        # played as the ROM does
            for length, new_recipe, picture in steps:
                recipe = new_recipe or recipe
                cells = apply(cells, op.pictures[picture - 1]) if picture else cells
                at += [(cells, op.recipes[recipe - 1])] * length
            for number, ((words, recipe), (wanted, lit)) in enumerate(zip(at, frames, strict=True)):
                back = [((word >> 12) - 1, tiles[word & 0xFFF]) if word >> 12 else None for word in words]
                self.assertEqual(back, wanted, f'frame {number}')
                for paint, given in zip(paints, op.paints):
                    ground = opening_moods.five_bits(paint.ground)
                    art = [colour for palette in opening_moods.palettes(lit, paint) for colour in (ground, *palette)]
                    self.assertLessEqual(max(abs(a - b) for ours, theirs in zip(map(parts, make_opening.rom_colours(recipe, given)), art, strict=True)
                                             for a, b in zip(ours, theirs)), 1, f'frame {number}: the colours of the art, a step of 31 at most from them')
            self.assertEqual(apply(BLANK_MAP, op.last), at[-1][0], 'the last picture from an empty screen')
        return op

    def test_the_openings_give_their_pictures_back(self):
        self.check(list(opening_moods.moods().values()), [make_opening.frames_of(art) for art in make_opening.ARTS])

    def test_a_heavy_opening_gives_its_pictures_back(self):
        op = self.check(BLUE_ALONE, [stress()])
        self.assertEqual(len(op.at[0]), make_opening.MOST_FRAMES)
        for before, after in zip(op.maps, op.maps[1:]):
            self.assertGreater(sum(a != b for a, b in zip(before, after)), 1100, 'nearly every cell changes')
        self.assertGreater(len(op.pictures[-1]), 1500, 'words: many short runs')

    def test_the_committed_files_are_the_tools(self):
        self.assertEqual((ROOT / 'font' / 'opening.txt').read_bytes().decode('ascii'), openings().tiles_text())
        self.assertEqual((ROOT / 'src' / 'menu' / 'opening_data.s').read_bytes().decode('ascii'), openings().data_text())

    def test_what_does_not_fit_is_refused(self):
        numbers = random.Random(7)
        noise = [([(0, tuple(numbers.randrange(16) for _ in range(64))) for _ in range(1120)], DARK) for _ in range(3)]
        tops = [(opening_moods.Top('ground', 'sun', n % 20 / 20), *DARK[:2], opening_moods.Top('ground', 'letters', n // 20 / 20)) for n in range(300)]
        colours = [([None] * 1120, lit) for lit in tops]
        for what, arts in {'frames': [STILL * 239], 'tiles': [noise], 'bytes': [[stress()[n % 5] for n in range(20)]], 'sets of colours': [colours[:150], colours[150:]]}.items():
            with self.subTest(what), self.assertRaisesRegex(make_opening.DoesNotFit, what):
                make_opening.Openings(BLUE_ALONE, arts)

    def test_what_is_not_an_opening_is_refused(self):
        cells = STILL[0][0]
        for what, arts in {'no frame': [[]], '3 parts': [[(cells, DARK[:3])]], '1119 cells': [[(cells[1:], DARK)]], '0 to 1': [[(cells, (opening_moods.Top('sun', level=1.1),) * 4)]],
                           '64 colours': [[([(0, (16,) * 64), *cells[1:]], DARK)]], 'a palette': [[([(2, (1,) * 64), *cells[1:]], DARK)]],
                           'the same picture': [STILL, [([(0, (1,) * 64), *cells[1:]], DARK)]]}.items():
            with self.subTest(what), self.assertRaisesRegex(ValueError, what):
                make_opening.Openings(BLUE_ALONE, arts)

    def test_the_owners_rules(self):
        """The three openings end on the approved logo, in its colours in the first mood; tiles a 64 KiB chip holds too; the logo stays 45 frames before the fade."""
        op = openings()
        self.assertEqual((len(op.at), len(op.paints)), (3, 10))
        self.assertLess(max(op.tiles.values()), 0x800)
        for at in op.at:
            whole = next(n for n, (picture, _) in enumerate(at) if op.maps[picture] == op.maps[-1])
            self.assertGreaterEqual(292 - 8 - whole, 45)
        cells = list(opening_art.pictures())[-1]
        logo = opening_art.read_png(ROOT / 'docs' / 'logo' / 'sun' / 'neofree-bios-320x224.png')
        for at in op.at:
            words = make_opening.rom_colours(op.recipes[at[-1][1]], op.paints[BLUE])
            far = 0                             # the shades of the edges are ours
            for place, cell in enumerate(cells):
                for n in range(64):
                    x = 3 * (place // 28 * 8 + n % 8)
                    ours = parts(words[16 * cell[0] + cell[1][n] if cell else 0])
                    far += any(abs(31 * theirs / 255 - part) > 2 for theirs, part in zip(logo[place % 28 * 8 + n // 8][x:x + 3], ours))
            self.assertLess(far, 150, f'{far} pixels are not those of the approved logo')

    def test_the_approved_drawings(self):
        """Every frame of the three openings, its cells and its colours in Blue, is the one the owner approved: the sun as at b4263a5, « Horizon » and « Pulse » equal to
        their mock-ups (docs/logo/sun/more/) on 24 December 2026, as the review of F-09 found too. A wanted change of an opening: look at it, then write the new value."""
        wanted = {'opening_art': 'eb3885b956395265', 'opening_horizon': '823f29052a286d6d', 'opening_pulse': 'f880756ac036fd47'}
        found = {}
        for art in make_opening.ARTS:
            digest = hashlib.sha256()
            for cells, lit in make_opening.frames_of(art):
                digest.update(repr((cells, opening_moods.palettes(lit, opening_moods.BLUE))).encode())
            found[art.__name__] = digest.hexdigest()[:16]
        self.assertEqual(found, wanted)

    def test_the_moods(self):
        """The owner's list of 24 December 2026: ground, letters, sun, reflection. The first is the openings' own colours; each part of the finished logo has the colour the
        mood gives it, and the light goes 60 % of the way from the sun to the letters, on a light ground to the ground."""
        moods = opening_moods.moods()
        listed = {'Blue': '070C18 FFFFFF 2F86FF 1450DC', 'Leaf': '0A1008 FFFFFF 7CBF3A 4A8A22', 'Black and white': '000000 FFFFFF FFFFFF 8C8C8C',
                  'Neon': '0C0418 FFFFFF FF3D9A 18C8E8', 'Ink': 'F0E8DC 181820 D82820 B01C1C', 'Gold': '0C0804 F8ECD0 E8AC30 A86C14',
                  'Pocket': 'A4BC3C 183818 2C5C2C 4C7C34', 'Coral': '06242A FFE4CC FF6C50 1C988C', 'Blueprint': '1440A8 FFFFFF FFFFFF 88B4FF',
                  'Poster': 'F4C430 181410 E03424 181410'}
        self.assertEqual(list(moods), list(listed))
        for name, colours in listed.items():
            paint = moods[name]
            wanted = [opening_moods.five_bits(bytes.fromhex(colour)) for colour in colours.split()]
            self.assertEqual([opening_moods.five_bits(colour) for colour in paint[:4]], wanted, name)
            if name != 'Blue':                  # the edge of the gleam is the light at its strongest
                to = paint.ground if name in ('Ink', 'Pocket', 'Poster') else paint.letters
                for part, sun, end in zip(paint.gleam_edge, paint.sun, to):
                    self.assertAlmostEqual(part, sun + .6 * (end - sun), places=6, msg=name)
        self.assertIs(moods['Blue'], opening_moods.BLUE)
        for paint, given in zip(moods.values(), openings().paints):
            words = make_opening.rom_colours(openings().recipes[openings().at[SUN][-1][1]], given)
            for place, colour in ((0, paint.ground), (7, paint.sun), (14, paint.sea), (16 + 7, paint.letters)):
                self.assertLessEqual(max(abs(a - b) for a, b in zip(parts(words[place]), opening_moods.five_bits(colour))), 1)
        self.assertEqual(moods['Neon'].line, (255, 255, 255), "the lines of « Horizon » take the letters' colour")
        light_ground = moods['Ink']
        self.assertGreater(light_ground.pale_sun[1], light_ground.sun[1], 'on a light ground the light goes towards the ground')

    def test_the_fades(self):
        """T-06-11, on the ROM's sums: black at no light, and never brighter than the frame after."""
        op = openings()
        for paint in op.paints:
            for recipe in op.recipes[::20]:
                before = [0] * 32
                for step in range(8):
                    words = make_opening.rom_colours(recipe, paint, step)
                    self.assertTrue(all(a <= b for x, y in zip(before, words) for a, b in zip(parts(x), parts(y))))
                    self.assertEqual(any(words), step > 0)
                    before = words


class Room(unittest.TestCase):
    """T-06-7: the tiles and the bytes of the openings (§4)."""

    def test_the_tiles(self):
        image = (built() / 'mame' / 'neogeo' / 'sfix.sfix').read_bytes()
        used = {n for n in range(4096) if any(image[32 * n:32 * n + 32])}
        self.assertEqual({n for n in used if n >= 0x3C0}, set(openings().tiles.values()))
        font = make_sfix.parse_font((ROOT / 'font' / 'glyphs.txt').read_text(encoding='ascii'))
        self.assertEqual({n for n in font.tiles if n >= 0x3C0}, set(openings().tiles.values()), 'nothing else is over $3BF')

    def test_the_bytes(self):
        self.assertLessEqual(menu_symbol('opening_end') - menu_symbol('opening'), 0xA000)


class Boots(unittest.TestCase):

    def boot(self, name: str, frames: int, *, game: str = CART, roms: Path | None = None, draws: dict[str, int] | None = None, **options) -> dict:
        """A run of the test cartridge up to a frame, with what the fix map and the opening's palettes hold then; `draws`: on a used machine whose bytes give them."""
        options = {'vram': FIX_MAP, 'watch': '122', 'peek': '400020:64,401FFE:2', **options}
        roms = roms or roms_with('f_menu')
        if draws:
            out = machine(**draws)
            result = run_harness(out, game, frames, roms=roms, keep_home=True, **options)
        else:
            result, out = run(f'opening-{name}', game, frames, roms, **options)
        result['map'] = shown(result['vram'][0x7000])
        result['colours'] = list(struct.unpack('>32H', result['peek'][0x400020]))
        result['backdrop'] = int.from_bytes(result['peek'][0x401FFE], 'big')
        result['out'] = out
        return result

    def assert_shows(self, result: dict, frame: int, op: make_opening.Openings | None = None, *, opening: int = SUN, mood: int = BLUE, pressed: bool = False) -> None:
        """The map, the colours and the ground are those of a frame of the opening's time."""
        op = op or openings()
        picture, recipe = op.at[SUN if pressed else opening][-1 if pressed else min(frame, len(op.at[opening]) - 1)]
        self.assertEqual(result['map'], op.maps[picture])
        colours = make_opening.rom_colours(op.recipes[recipe], op.paints[mood], light(frame, pressed))
        self.assertEqual(result['colours'], colours)
        self.assertEqual(result['backdrop'], colours[0])


@unittest.skipUnless(MAME, NO_MAME)
class Opening(Boots):

    def test_its_frames(self):
        """T-06-1: the map and the colours at frames of every kind of step, and of the fades, in each opening."""
        for opening, frames in ((SUN, (0, 3, 6, 7, 14, 40, 90, 106, 128, 144, 176, 204, 209, 231, 260, 283, 284, 287, 290)),
                                (HORIZON, (5, 30, 60, 100, 115, 150, 162, 171, 210, 231, 286)), (PULSE, (2, 7, 23, 60, 107, 156, 180, 212, 225, 231, 288))):
            for frame in frames:
                with self.subTest(opening=opening, frame=frame):
                    self.assert_shows(self.boot(f'frame-{frame}', frame + LATE, draws={'opening': opening, 'mood': BLUE} if opening else None), frame, opening=opening)

    def test_the_colours_come_first(self):
        """In the vertical blank, the palettes are written before the fix map: after a press the whole map is drawn, and colours written after it would come late, part of
        the way down a picture."""
        out = self.boot('order', 40, inputs='20:a:3', extra=('--write-log', '400020:64,3C0000:4', '--log-from', '18'))['out']
        frames: dict[int, list[bool]] = {}
        for line in (out / 'entries.txt').read_text().splitlines():
            frame, _, _, address, *_ = line.split()
            frames.setdefault(int(frame), []).append(int(address, 16) < 0x400000)
        both = [writes for writes in frames.values() if len(set(writes)) == 2]
        self.assertTrue(any(len(writes) > 1100 for writes in both), 'the press: the whole map')
        self.assertTrue(all(writes == sorted(writes) for writes in both), 'the colours, then the map')

    def test_the_moods(self):
        """Each mood, any opening: the colours of the ROM are the tool's."""
        for mood in range(len(openings().paints)):
            for frame in (100 + mood, 250):
                with self.subTest(mood=mood, frame=frame):
                    opening = mood % 3
                    self.assert_shows(self.boot(f'mood-{mood}', frame + LATE, draws={'opening': opening, 'mood': mood}), frame, opening=opening, mood=mood)

    def test_the_picture(self):
        """T-06-1: the snapshot of the last picture has the drawing's shapes: one colour of the screen for each colour of the drawing."""
        cells = list(opening_art.pictures())[-1]
        for mood in (BLUE, INK):
            words = make_opening.rom_colours(openings().recipes[openings().at[SUN][-1][1]], openings().paints[mood])
            drawn = []
            for y in range(224):
                for x in range(320):
                    cell = cells[28 * (x // 8) + y // 8]
                    drawn.append(words[16 * cell[0] + cell[1][8 * (y % 8) + x % 8] if cell else 0])
            result = self.boot('picture', 250, snap='240', draws={'opening': SUN, 'mood': mood})
            width, height, pixels = read_png(result['snap'][240])
            self.assertEqual((width, height), (320, 224))
            seen = [pixels[3 * i:3 * i + 3] for i in range(width * height)]
            self.assertEqual(len(set(zip(drawn, seen))), len(set(drawn)))
            self.assertEqual(len(set(seen)), len(set(drawn)))

    def test_the_ground(self):
        """T-06-11: on the screen, with a light ground: black in the frame before the opening's first and in its last, whole from its 9th to the 9th from the end,
        and black from there to the game's first entry."""
        first, last = LATE + 1, LATE + TIME - 1     # the snapshots of the opening's first frame, and of the last one it draws in
        frames = range(first - 1, FRESH)
        result = self.boot('ground-ink', FRESH, draws={'opening': SUN, 'mood': INK}, snap=','.join(map(str, frames)))
        grounds = {frame: read_png(result['snap'][frame])[2][:3] for frame in frames}
        whole = grounds[150]
        self.assertGreater(min(whole), 200)
        self.assertEqual(set(grounds[frame] for frame in range(first + 7, last - 6)), {whole})
        self.assertEqual(set(grounds[frame] for frame in (first - 1, *range(last, FRESH))), {bytes(3)})
        for frames in (range(first, first + 8), range(last, last - 8, -1)):
            levels = [grounds[frame][0] for frame in frames]
            self.assertEqual(levels, sorted(levels), 'it only grows')
            self.assertGreater(len(set(levels)), 5, 'step by step')

    def test_nothing_of_the_draw_reaches_the_game(self):
        """T-06-12: at F, whatever was drawn: the same palettes, video RAM and work RAM; and at the end of the opening the fix map is blank (T-06-1)."""
        self.assertEqual(self.boot('blank', FRESH - 5)['map'], BLANK_MAP)
        found = []
        for draws in ({'opening': SUN, 'tune': 0, 'mood': BLUE}, {'opening': HORIZON, 'tune': 4, 'mood': INK}, {'opening': PULSE, 'tune': 6, 'mood': 9}):
            found.append(self.at_first_entry(draws))
        self.assertEqual(found[0], found[1])
        self.assertEqual(found[0], found[2])

    def at_first_entry(self, draws: dict[str, int]) -> dict:
        result = run_harness(machine(**draws), CART, USED + 1, roms=roms_with('f_menu'), vram='0:34304', peek='400000:8192,100000:65536', watch='122', keep_home=True)
        self.assertEqual(result['watch'][0][0], USED)
        return {kind: result[kind] for kind in ('vram', 'peek')}

    def test_the_first_entry(self):
        """T-06-2: request 0 of a fresh machine and the first entry of a used one at their frames, the opening before."""
        result = self.boot('fresh', FRESH + 5)
        self.assertEqual((result['watch'][0][0], result['watch'][0][2]), (FRESH, 0))
        used, out = run('opening-used', CART, FRESH + 5, roms_with('f_menu'), watch='122')
        self.assertEqual(used['watch'][0][0], FRESH)
        again = run_harness(out, CART, FRESH + 5, roms=roms_with('f_menu'), watch='122', keep_home=True)
        self.assertEqual(again['watch'][0][0], USED)
        again = run_harness(out, CART, 250, roms=roms_with('f_menu'), vram=FIX_MAP, keep_home=True)
        self.assertEqual(shown(again['vram'][0x7000]), openings().maps[-1])

    def test_the_observed_build(self):
        """T-06-2: with the reference's timing, 280 and 241, the opening takes the time it is given: black in the last frame it draws in all the same."""
        roms = built_mame('observed')
        used = None                             # the machine after its first start
        state = after(None, counts())
        for entry in (280, 241):
            for frame in (100, entry - 12, entry - 10, entry + 5 - LATE):
                with self.subTest(entry=entry, frame=frame):
                    out = Path(tempfile.mkdtemp(prefix='neofree-observed-'))
                    self.addCleanup(shutil.rmtree, out, True)
                    if entry == 241:
                        shutil.copytree(used, out, dirs_exist_ok=True)
                    result = run_harness(out, CART, frame + LATE, roms=roms, vram=FIX_MAP, peek='400020:64', watch='122', keep_home=entry == 241)
                    if frame + LATE > entry:
                        self.assertEqual(result['watch'][0][0], entry)
                        used = out
                        continue
                    opening, _, mood = state.last
                    picture, recipe = openings().at[opening][min(frame, 231)]
                    self.assertEqual(shown(result['vram'][0x7000]), openings().maps[picture])
                    self.assertEqual(list(struct.unpack('>32H', result['peek'][0x400020])),
                                     make_opening.rom_colours(openings().recipes[recipe], openings().paints[mood], light(frame, time=entry - 8)))
            state = after(state, counts())

    def test_a_press_ends_it(self):
        """T-06-3: each of the buttons, of either player: the last picture in the next frames, the first entry at its frame."""
        for button in ('a', 'b', 'c', 'd', 'start', 'p2a', 'p2b', 'p2c', 'p2d', 'start2'):
            with self.subTest(button):
                self.assert_shows(self.boot(f'press-{button}', 24, inputs=f'20:{button}:3'), 24 - LATE, pressed=True)
        for name, opening, mood in (('horizon', HORIZON, INK), ('pulse', PULSE, 7)):
            with self.subTest(name):
                draws = {'opening': opening, 'mood': mood}
                self.assert_shows(self.boot(name, 64, inputs='60:a:3', draws=draws), 60, opening=opening, mood=mood, pressed=True)
                self.assert_shows(self.boot(name, 288 + LATE, inputs='60:a:3', draws=draws), 288, opening=opening, mood=mood, pressed=True)
        with self.subTest('in the first frames, still dark'):
            self.assert_shows(self.boot('press-early', 9, inputs='5:a:3'), 5, pressed=True)
        with self.subTest('at 60, to the end'):
            result = self.boot('press-end', FRESH + 5, inputs='60:a:3,90:a:3', snap='64')
            self.assertEqual((result['watch'][0][0], result['watch'][0][2]), (FRESH, 0))
            self.assertEqual(picture_hash(result['snap'][64]), picture_hash(self.boot('unpressed', 250, snap='240')['snap'][240]))

    def test_what_is_not_a_press(self):
        """A button held from power-on, a coin and a direction do not end it."""
        for name, inputs in (('held', '0:a:60'), ('coin', '10:coin:5'), ('left', '10:left:5')):
            with self.subTest(name):
                self.assert_shows(self.boot(f'no-press-{name}', 24, inputs=inputs), 24 - LATE)

    def test_the_other_kinds_of_machine(self):
        """T-06-5: on a home console nothing of it is drawn; when the program holds Home it plays as on any arcade board, and request 0 comes at its frame."""
        for frame in (9, 30, 100):
            self.assertFalse([w for w in self.boot('console', frame, extra=CONSOLE)['map'] if w & 0xFFF >= make_opening.FIRST_TILE], frame)
        for frame in (24, 200):
            self.assert_shows(self.boot('held', frame, extra=HELD), frame - LATE)
        self.assertEqual(self.boot('held-entry', FRESH + 5, extra=HELD)['watch'][0], (FRESH, 0x122, 0))

    def test_the_menu_instead(self):
        """T-06-6: a condition held from power-on opens the menu with no opening; one that comes during the opening opens it too, the same."""
        first = self.boot('menu', 60, inputs=ENTER, snap='59')
        self.assertFalse([w for w in self.boot('menu-early', 9, inputs=ENTER)['map'] if w & 0xFFF >= make_opening.FIRST_TILE])
        wanted = picture_hash(first['snap'][59])
        for name, options in (('test', {'inputs': '0:test:100'}), ('later', {'inputs': '40:up:30,42:start:28'}),
                              ('later-test', {'inputs': '40:test:60'})):
            with self.subTest(name):
                self.assertEqual(picture_hash(self.boot(f'menu-{name}', 100, snap='99', **options)['snap'][99]), wanted)

    def test_one_ground_when_the_menu_comes(self):
        """The menu opened during the opening: the colour behind everything is the same on every frame, from the one to the other."""
        frames = range(30, 60)
        result = self.boot('ground', 60, inputs='30:test:40', snap=','.join(map(str, frames)))
        grounds = {}
        for frame in frames:
            _, _, pixels = read_png(result['snap'][frame])
            grounds.setdefault(pixels[3 * 320 * 20:3 * 320 * 20 + 3], []).append(frame)
        self.assertEqual(len(grounds), 1, grounds)

    def test_the_game_after_the_menu_instead(self):
        """The menu opened during the opening, then « Start the game »: request 0 at its frame, the menu's work RAM zero."""
        result, _ = run('opening-menu-game', CART, FRESH + 5, roms_with('f_menu'), inputs='40:up:30,42:start:28,100:a:3', watch='122', peek='100000:900')
        self.assertEqual((result['watch'][0][0], result['watch'][0][2]), (FRESH, 0))
        self.assertEqual(result['peek'][0x100000][:12], b'GAME' + bytes(8))

    def test_without_a_cartridge(self):
        """T-06-8 (Q-047): no opening, the core's no-cartridge screen at frame 60; the core's own A1 test compares the whole picture."""
        self.assertFalse([w for w in self.boot('empty-early', 12, game='neogeo', roms=built() / 'mame')['map'] if w & 0xFFF >= make_opening.FIRST_TILE])
        result, _ = run('opening-empty', 'neogeo', 60, built() / 'mame', vram=FIX_MAP)
        self.assertIn('NO CARTRIDGE', Screen(result['vram'][0x7000]).text())


@unittest.skipUnless(MAME, NO_MAME)
class Contract(unittest.TestCase):
    """§3: what MENU_BOOT returns for a number of vertical blanks. tests/cart/f_probe.s calls it."""

    def call(self, variant: str) -> tuple[tuple[int, ...], bytes]:
        result, _ = run(f'budget-{variant}', CART, 440, roms_with('f_probe', variant), peek='108020:64,100000:32768')
        return struct.unpack('>16I', result['peek'][0x108020]), result['peek'][0x100000]

    def test_it_waits_what_it_is_given(self):
        for variant, frames in (('BUDGET_ONE', 1), ('BUDGET_SHORT', 40), ('BUDGET_LONG', 120)):
            with self.subTest(variant):
                registers, ram = self.call(variant)
                self.assertEqual((registers[0] & 0xFF, registers[1]), (1, frames), 'D0: the picture was used; D1: the frames')
                self.assertEqual((registers[2] & 0xFF, registers[3] & 0xFF, registers[4] & 0xFF), (2, 0x80, 0), 'the defaults')
                self.assertFalse(any(ram), 'the work RAM is zero again')

    def test_less_than_nothing(self):
        registers, _ = self.call('BUDGET_MINUS')
        self.assertEqual((registers[0] & 0xFF, registers[1]), (0, 0))


@unittest.skipUnless(MAME, NO_MAME)
class Heavy(Boots):
    """The heaviest opening the tool accepts, in a ROM built for it: not a frame is late, so the art can use every cell and colour."""

    @classmethod
    def setUpClass(cls):
        tree = Path(tempfile.mkdtemp(prefix='neofree-heavy-'))
        cls.addClassCleanup(shutil.rmtree, tree, True)
        for name in ('src', 'font', 'tools', 'tests/cart'):
            shutil.copytree(ROOT / name, tree / name, ignore=shutil.ignore_patterns('__pycache__'))
        cls.op = make_opening.Openings(BLUE_ALONE, [stress()])
        (tree / 'font' / 'opening.txt').write_text(cls.op.tiles_text(), encoding='ascii', newline='\n')
        (tree / 'src' / 'menu' / 'opening_data.s').write_text(cls.op.data_text(), encoding='ascii', newline='\n')
        done = subprocess.run([sys.executable, '-B', str(tree / 'tools' / 'build.py'), '--out', str(tree / 'build')], capture_output=True, text=True,
                              creationflags=LOW_PRIORITY)
        if done.returncode:
            raise AssertionError(done.stdout + done.stderr)
        cls.roms = tree / 'build' / 'mame'

    def test_every_frame_is_drawn_in_its_frame(self):
        for frame in (*range(8), len(self.op.at[0]) - 2, len(self.op.at[0]) - 1):
            with self.subTest(frame=frame):
                self.assert_shows(self.boot(f'heavy-{frame}', frame + LATE, roms=self.roms), frame, op=self.op)

    def test_the_first_entry(self):
        self.assertEqual(self.boot('heavy-entry', FRESH + 5, roms=self.roms)['watch'][0][0], FRESH)
        self.assertEqual(self.boot('heavy-press', FRESH + 5, roms=self.roms, inputs='7:a:3')['watch'][0][0], FRESH)

    def test_the_first_entry_of_a_used_machine(self):
        """A press at any of the last frames costs nothing either."""
        out = self.boot('heavy-used', FRESH + 5, roms=self.roms)['out']
        for press in (None, *range(USED - 14, USED - 4)):
            with self.subTest(press=press):
                inputs = '' if press is None else f'{press}:a:3'
                again = run_harness(out, CART, FRESH + 5, roms=self.roms, watch='122', inputs=inputs, keep_home=True)
                self.assertEqual(again['watch'][0][0], USED)


@unittest.skipIf(why_skip(), why_skip())
class Restart(unittest.TestCase):

    def test_a_game_that_restarts(self):
        """T-06-4 (`spec-features-v1.20`): mslug3 and blazstar restart the machine in request 0: one opening in the whole run, a black picture from the reset to
        the entry, 12 frames after it, the draw's bytes left alone; at the next power-on the next opening."""
        roms = f'{system_only()};{Path(ROMS).resolve()}'
        first = after(None, counts())
        for game in ('mslug3', 'blazstar'):
            with self.subTest(game):
                if not (Path(ROMS) / f'{game}.zip').exists():
                    self.skipTest(f'{ROMS} holds no {game}.zip')
                out = Path(tempfile.mkdtemp(prefix='neofree-restart-'))
                self.addCleanup(shutil.rmtree, out, True)
                result = run_harness(out, game, FRESH + 60, roms=roms, watch='122,C10000', snap=','.join(map(str, range(FRESH, FRESH + 40))),
                                     extra=('--write-log', f'D0{BLOCK + PLACE:04X}:{SIZE}'))
                reset, = resets(out)
                self.assertGreater(reset, FRESH)
                self.assertEqual(len([frame for frame, address, _ in result['watch'] if address == 0xC10000]), 2, 'the menu module, once in each boot')
                entry, request = next((frame, request) for frame, address, request in result['watch'] if address == 0x122 and frame > reset)
                self.assertEqual(request, 2)
                self.assertAlmostEqual(entry - reset, RESTARTED, delta=ABOUT)
                lit = [frame for frame in range(reset + 1, entry) if any(read_png(result['snap'][frame + SEEN])[2])]
                self.assertEqual(lit, [], 'black from the reset to the entry')
                drawn = [int(line.split()[0]) for line in (out / 'entries.txt').read_text().splitlines()]
                self.assertTrue(drawn and max(drawn) < FRESH, 'the draw of the first boot, no other')
                self.assertEqual(memory(out), packed(first))
                (out / 'resets.txt').unlink()
                again = run_harness(out, game, FRESH + 20, roms=roms, watch='122', snap='150', keep_home=True)
                self.assertEqual(memory(out), packed(after(first, counts())))
                self.assertTrue(any(read_png(again['snap'][150])[2]), 'an opening again')
                self.assertEqual((again['watch'][0][0], resets(out)), (USED, []))

if __name__ == '__main__':
    unittest.main()
