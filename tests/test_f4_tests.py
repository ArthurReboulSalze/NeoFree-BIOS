"""F4 (spec/features/04): « Hardware tests »: the list, the colours, the crosshatch, the inputs and switches. Tests T-04-1 to T-04-3 of that
page. MIT licence, see ../LICENSE."""
from __future__ import annotations

import unittest
from pathlib import Path

from f_util import CART, ENTER, FIX_MAP, HELD, Screen, menu_symbol, picture_hash, presses, run
from s2_util import MAME, NO_MAME, read_png

OPEN = 'up up up a'                             # the main screen of a cartridge with no settings: « Hardware tests » is the third line from the end
PLATE = 6
#: The pictures of the screens. A wanted change of the look changes them: look at the picture, then write the new value.
LIST_PICTURE = '08e3383ca9c08265'
COLOUR_PICTURES = ['ce17c72a49181588', 'a4c215f1a3e56a6a',
                   '8f56679cc8c0b5fc', '8f6b0892792bcba3', '1073adbda44008bd', '56e2e4e9d604e8f1', 'b222d9460e97f93a']
GRID_PICTURES = ['adc5522dbac17ec5', '359a3e2d65b88f03']
INPUTS_PICTURE = '2ce8eeccf4dc8dd3'
HOME_INPUTS_PICTURE = 'fd42088e1e6f921e'


def show(name: str, keys: str, more: int = 12, inputs: str = '', **options) -> tuple[Screen, dict]:
    """The screen after `keys`, `more` frames after the last one."""
    frames = 30 + 8 * len(keys.split()) + more
    result, out = run(name, CART, frames, inputs=','.join(filter(None, (ENTER, presses(keys), inputs))), vram=FIX_MAP, **options)
    return Screen(result['vram'][0x7000]), dict(result, out=out, picture=picture_hash(result['snap'][frames]))


@unittest.skipUnless(MAME, NO_MAME)
class TheList(unittest.TestCase):

    def test_the_four_tests(self):
        shown, result = show('tests', OPEN)
        rows = [shown.row_of(name) for name in ('Hardware tests', 'Colours', 'Crosshatch', 'Inputs and switches', 'Sound')]
        self.assertEqual(rows, sorted(rows))
        self.assertEqual(shown.palette_of('Colours'), PLATE)
        self.assertIn('The colour lines of the board', shown.text())
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        self.assertEqual(result['picture'], LIST_PICTURE)

    def test_the_words_follow_the_cursor(self):
        for keys, name, words in (('down', 'Crosshatch', 'A grid'), ('down down', 'Inputs and switches', 'live'), ('up', 'Sound', 'Tones')):
            with self.subTest(name):
                shown, _ = show('tests-cursor', f'{OPEN} {keys}')
                self.assertEqual(shown.palette_of(name), PLATE)
                self.assertIn(words, shown.text())

    def test_the_way_back(self):
        """To the main screen, on the same line; and from a test, to the list."""
        shown, _ = show('tests-back', f'{OPEN} down b')
        self.assertIn('Start the game', shown.text())
        self.assertEqual(shown.palette_of('Hardware tests'), PLATE)
        for keys in ('a b', 'a right right right b'):
            with self.subTest(keys):
                self.assertEqual(show('tests-back', f'{OPEN} {keys}', more=20)[1]['picture'], LIST_PICTURE, 'the header and the colours are back')


@unittest.skipUnless(MAME, NO_MAME)
class Colours(unittest.TestCase):
    """T-04-1."""

    def test_the_ramps(self):
        """Each cell of the picture, through its palette in palette RAM: the 32 levels in order, and under them the same with the dark bit."""
        def level(value: int, red: int, green: int, blue: int) -> int:
            return (value & 1) * (red << 14 | green << 13 | blue << 12) | (value >> 1) * (red << 8 | green << 4 | blue)
        for page, components in enumerate(((('Red', (1, 0, 0)), ('Green', (0, 1, 0))), (('Blue', (0, 0, 1)), ('White', (1, 1, 1))))):
            shown, result = show('ramps', f'{OPEN} a' + ' right' * page, peek='400000:512')
            colours = result['peek'][0x400000]
            for name, component in components:
                with self.subTest(name):
                    top = shown.row_of(name) + 1
                    for row in range(top, top + 6):
                        words = [shown.words[32 * x + row] for x in range(4, 36)]
                        seen = [int.from_bytes(colours[at:at + 2], 'big') for at in (32 * (w >> 12) + 2 * (w & 15) for w in words)]
                        dark = 0x8000 if row >= top + 3 else 0
                        self.assertEqual(seen, [dark | level(value, *component) for value in range(32)])
            self.assertEqual(shown.text_outside_the_safe_area(), [])
            self.assertEqual(result['picture'], COLOUR_PICTURES[page])

    def test_the_whole_pictures(self):
        """Black, white, red, green, blue: the background, and nothing drawn over it; then the first picture again."""
        # the word « Back » stays a second
        shown, _ = show('whole', f'{OPEN} a right right', more=40)
        self.assertEqual([row for row, text in shown.rows.items() if 'Back' in text], [26])
        for page, colour in enumerate((0x0000, 0x7FFF, 0x4F00, 0x20F0, 0x100F), 2):
            with self.subTest(page):
                shown, result = show('whole', f'{OPEN} a' + ' right' * page, more=80, peek='401FFE:2')
                self.assertEqual(int.from_bytes(result['peek'][0x401FFE], 'big'), colour)
                self.assertEqual({shown.words[32 * x + y] for x in range(40) for y in range(2, 30)}, {0x0020})
                _, _, pixels = read_png(result['out'] / f"frame-{max(result['snap']):06d}.png")
                self.assertEqual(len(set(zip(pixels[::3], pixels[1::3], pixels[2::3]))), 1, 'one colour up to the edges')
                self.assertEqual(result['picture'], COLOUR_PICTURES[page])
        self.assertEqual(show('whole', f'{OPEN} a' + ' right' * 7, more=20)[1]['picture'], COLOUR_PICTURES[0])
        self.assertEqual(show('whole', f'{OPEN} a left', more=80)[1]['picture'], COLOUR_PICTURES[6])



@unittest.skipUnless(MAME, NO_MAME)
class Crosshatch(unittest.TestCase):
    """T-04-2."""

    def pixels(self, keys: str) -> tuple[dict, dict[tuple[int, int], str]]:
        """(the run, each pixel that is not black: W white, G another colour), without the row of the buttons."""
        _, result = show('grid', f'{OPEN} down a {keys}')
        width, height, data = read_png(result['out'] / f"frame-{max(result['snap']):06d}.png")
        self.assertEqual((width, height), (320, 224))
        lit = {}
        for y in range(height):
            if not 8 * 24 <= y < 8 * 25:
                for x in range(width):
                    colour = data[3 * (320 * y + x):3 * (320 * y + x) + 3]
                    if colour != bytes(3):
                        lit[x, y] = 'W' if min(colour) > 240 else 'G'
        return result, lit

    def test_the_grid(self):
        result, lit = self.pixels('')
        white = {(x, y) for (x, y), colour in lit.items() if colour == 'W'}
        for x, y in ((0, 0), (319, 0), (0, 223), (319, 223), (160, 112)):
            self.assertIn((x, y), white)
        ring = {(x, y) for x in range(153, 168) for y in range(105, 120)}
        edges = {(x, y) for x in (8, 311) for y in range(224)}
        band = {(x, y) for x in range(320) for y in range(192, 200)}
        expected = {(x, y) for x in range(320) for y in range(224) if x % 16 == 0 or y % 16 == 0 or x == 319 or y == 223}
        self.assertEqual(white - ring - edges, expected - ring - edges - band)
        self.assertEqual({p for p, colour in lit.items() if colour == 'G'} - ring, edges - band)
        self.assertEqual(result['picture'], GRID_PICTURES[0])

    def test_the_dots(self):
        result, lit = self.pixels('a')
        self.assertEqual(set(lit), {(x + i, y + j) for x in range(0, 320, 16) for y in range(0, 224, 16) for i in (0, 1) for j in (0, 1)
                                    if not 192 <= y < 200})
        self.assertEqual(result['picture'], GRID_PICTURES[1])
        self.assertEqual(self.pixels('a a')[0]['picture'], GRID_PICTURES[0])

    def test_the_way_back(self):
        shown, _ = show('grid', f'{OPEN} down a b', more=20)
        self.assertEqual(shown.palette_of('Crosshatch'), PLATE)
        self.assertEqual(show('grid', f'{OPEN} down a a b up', more=20)[1]['picture'], LIST_PICTURE)


@unittest.skipUnless(MAME, NO_MAME)
class Inputs(unittest.TestCase):
    """T-04-3."""

    HERE = f'{OPEN} down down a'
    LAST_ROW = 26                               # the row of the last press: every press changes it
    ARROWS = {'up': 0, 'down': 1, 'left': 2, 'right': 3}

    def changed(self, a: Path, b: Path) -> set[tuple[int, int]]:
        """The cells of the fix map that differ between two pictures, without the row of the last press."""
        (width, height, one), (_, _, two) = read_png(a), read_png(b)
        return {(x // 8, y // 8 + 2) for y in range(height) for x in range(width)
                if one[3 * (width * y + x):][:3] != two[3 * (width * y + x):][:3]} - {(x, self.LAST_ROW) for x in range(40)}

    def test_each_input_alone(self):
        """Pressed one after the other: the words of that input change, no other word does."""
        names = {'coin': 'Coin 1', 'coin2': 'Coin 2', 'service': 'Service', 'test': 'Test', 'start': 'Start', 'start2': 'Start'}
        for player in ('', 'p2'):
            names |= {player + letter: letter.upper() for letter in 'abcd'} | {player + arrow: '.' for arrow in self.ARROWS}
        first = 100
        inputs = ','.join(f'{first + 20 * i}:{name}:8' for i, name in enumerate(names))
        idle = [first - 5 + 20 * i for i in range(len(names) + 1)]
        held = [first + 5 + 20 * i for i in range(len(names))]
        end = idle[-1]
        shown, result = show('inputs', self.HERE, more=end - 30 - 8 * len(self.HERE.split()), inputs=inputs, snap=','.join(map(str, idle + held)))
        cells = {}
        for name, frame in zip(names, held):
            with self.subTest(name):
                self.assertEqual(self.changed(result['snap'][idle[0]], result['snap'][frame + 10]), set(), 'released: as before')
                cells[name] = self.changed(result['snap'][idle[0]], result['snap'][frame])
                rows = {y for _, y in cells[name]}
                self.assertEqual(len(rows), 1)
                x = sorted(x for x, _ in cells[name])
                self.assertEqual(shown.rows[rows.pop()][x[0]:x[-1] + 1].strip(), names[name])
        for a in names:
            for b in names:
                self.assertTrue(a == b or not cells[a] & cells[b], (a, b))
        for player, side in (('', range(4, 20)), ('p2', range(20, 37))):
            places = [min(cells[player + arrow]) for arrow in self.ARROWS]
            self.assertEqual(places, sorted(places), 'up, down, left, right')
            for name in (*self.ARROWS, 'a', 'b', 'c', 'd'):
                self.assertIn(min(cells[player + name])[0], side)
        self.assertIn(min(cells['start'])[0], range(4, 20))
        self.assertIn(min(cells['start2'])[0], range(20, 37))

    def test_nothing_held(self):
        shown, result = show('inputs', self.HERE)
        for words in ('Inputs and switches', 'Player 1', 'Player 2', 'No Select', 'Board arcade', 'Slots 1 or 2', 'Card  none', 'Hold B'):
            self.assertIn(words, shown.text())
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        self.assertEqual(result['picture'], INPUTS_PICTURE)

    def test_select_in_home_mode(self):
        """spec-features-v1.17: the two Selects, live, when the game will be given Home: chosen in the menu, or held by the program that runs the ROM."""
        def selects(shown: Screen) -> list[tuple[int, int]]:
            """(the column, the palette) of each « Select », on the row of A, B, C and D."""
            row = next(y for y, text in shown.rows.items() if 'A B C D' in text)
            return [(x, shown.words[32 * x + row] >> 12) for x in range(40) if shown.rows[row].startswith('Select', x)]
        chosen = 'down a down right b'                  # « Region and mode », the frame of the mode, Home; back to the main screen, on the same line
        for name, keys, force in (('chosen', f'{chosen} up up up up a down down a', ''), ('held', self.HERE, HELD[1])):
            idle = None
            for bits, on in (('', []), ('380000:02:00', [0]), ('380000:08:00', [1]), ('380000:0A:00', [0, 1])):
                with self.subTest(name, bits=bits):
                    forced = ','.join(filter(None, (force, bits)))
                    shown, result = show('select', keys, more=30, extra=('--force-read', forced) if forced else ())
                    self.assertNotIn('No Select', shown.text())
                    plates = selects(shown)
                    self.assertEqual([n for n, (_, palette) in enumerate(plates) if palette == PLATE], on)
                    self.assertEqual(len(plates), 2)
                    self.assertTrue(4 <= plates[0][0] < 20 <= plates[1][0] < 37)
                    self.assertEqual(shown.text_outside_the_safe_area(), [])
                    self.assertNotIn('in a row', shown.text(), 'on since before the screen: not a press')
                    if not bits:
                        self.assertEqual(result['picture'], HOME_INPUTS_PICTURE)
        with self.subTest('Arcade'):
            shown, _ = show('select', self.HERE, extra=('--force-read', '380000:0A:00'))
            self.assertEqual(selects(shown), [])
            self.assertIn('No Select', shown.text())

    def test_the_switches(self):
        """The board's DIP switches, each on alone among its neighbours; switch 1 also opens the menu."""
        names = ['1 Open', '2 Coin slots', '3 Mahjong', '4 Cabinet', '5 Cabinet', '6 Linked', '7 Free play', '8 Freeze']
        for on in ((1, 3, 5, 7), (2, 4, 6, 8)):
            with self.subTest(on=on):
                shown, _ = show('switches', self.HERE, extra=('--dips', ','.join(map(str, on))))
                self.assertEqual([n for n, name in enumerate(names, 1) if shown.palette_of(name) == PLATE], list(on))

    def test_what_this_board_does_not_have(self):
        """The third and fourth coins, a board with more slots, a memory card: their bits forced."""
        for force, words, on in (('320001:18:00', 'Slots 1 or 2', ['Coin 3', 'Coin 4']), ('300081:40:40', 'Slots 4 or 6', []),
                                   ('380000:70:00', 'Card  in  ', []), ('380000:70:40', 'Card  in, protected', [])):
            with self.subTest(force):
                shown, _ = show('forced', self.HERE, extra=('--force-read', force))
                self.assertIn(words, shown.text())
                self.assertEqual([name for name in ('Coin 1', 'Coin 2', 'Coin 3', 'Coin 4') if shown.palette_of(name) == PLATE], on)

    def test_the_presses_are_counted(self):
        for keys, words, count in (('c c c', 'P1 C', 3), ('c c p2left p2left', 'P2 .', 2), ('coin a', 'P1 A', 1), ('service', 'Service', 1)):
            with self.subTest(keys):
                row = show('presses', f'{self.HERE} {keys}')[0].rows[self.LAST_ROW]
                self.assertIn(f'Last  {words} ', row)
                self.assertIn(f' {count} in a row', row)

    def test_a_stuck_contact_does_not_go_back(self):
        """B of player 2 always on: it is shown, the screen stays; player 1's B, held, still goes back."""
        stuck = ('--force-read', '340000:20:00')
        shown, _ = show('inputs-stuck', self.HERE, more=200, extra=stuck)
        self.assertIn('Player 1', shown.text())
        shown, _ = show('inputs-stuck', self.HERE, more=160, inputs='100:b:125', extra=stuck)
        self.assertEqual(shown.palette_of('Inputs and switches'), PLATE)

    def test_only_a_hold_goes_back(self):
        shown, _ = show('inputs-hold', f'{self.HERE} b start', more=100, inputs='110:b:100')
        self.assertIn('Player 1', shown.text())
        shown, result = show('inputs-hold', self.HERE, more=160, inputs='100:b:125')
        self.assertEqual(shown.palette_of('Inputs and switches'), PLATE)
        self.assertIn('live, with a count', shown.text())

    def test_the_coin_lockouts(self):
        """spec/v5/60 §2: released while the switches are shown, engaged when the screen closes; no coin counter is moved. The second visit starts from
        engaged ones, and a coin is seen there."""
        shown, result = show('lockouts', self.HERE, more=290, inputs='100:b:125,250:a:3,365:coin:20', extra=('--write-log', '380061:135', '--log-from', '20'))
        self.assertEqual(shown.palette_of('Coin 1 Coin 2'), PLATE)
        writes = [line.split() for line in (result['out'] / 'entries.txt').read_text().splitlines()]
        self.assertEqual([int(line[3], 16) for line in writes], [0x380065, 0x380067, 0x3800E5, 0x3800E7, 0x380065, 0x380067])


if __name__ == '__main__':
    unittest.main()
