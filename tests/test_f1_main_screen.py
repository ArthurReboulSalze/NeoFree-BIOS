"""F1 (spec/features/02): the main screen of the menu: how it opens, what it shows, how it is left. Tests T-02-1 to T-02-7 of that page.

T-02-1 (no input, the menu stays shut) is the core's whole suite run with the menu module in the ROM, and tests/test_f0_menu_boot.py.
The game of T-02-3 is the player's own archive, read by MAME only. MIT licence, see ../LICENSE."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from f_util import CART, CONSOLE, ENTER, FIRST_ENTRY, FIX_MAP, HELD, Screen, menu_symbol, picture_hash, presses, roms_with, run
from s2_util import MAME, NO_MAME, ROOT, built, symbol
from test_s6_panel import ROMS, system_only, why_skip

import make_sfix
import panel_signature
from asm68k import Asm68k
from asmcore import AssemblyFailed
from compare_signatures import compare

VARS = 0x100000
PLATE = 6                                       # the palette of the chosen line (src/menu/colours.s)
NOTHING_ELSE = ['Start the game', 'Region and mode', 'Hardware tests', 'Restart the machine', 'About this ROM']
WITH_SETTINGS = NOTHING_ELSE[:2] + ['Game settings'] + NOTHING_ELSE[2:]
#: The picture of the main screen with the game of tests/cart/f_menu.s at frame 120. A wanted change of the look changes it: look at the
#: picture, then write the new value.
MAIN_PICTURE = '535c6d96c42e130a'


def screen(name: str, frames: int, cart: tuple[str, ...] | None = None, inputs: str = ENTER, game: str = CART, **options):
    """(the screen at the last frame, the harness's result, its folder)."""
    result, out = run(name, game, frames, roms_with(*cart) if cart else None, inputs=inputs, vram=FIX_MAP, **options)
    return Screen(result['vram'][0x7000]), result, out


def variable(name: str) -> str:
    return f'{VARS + menu_symbol(name):X}'


class Room(unittest.TestCase):

    def test_what_does_not_fit_is_not_built(self):
        """A seventh line of the main screen would lie on the logo and on the frame below; one more variable of the menu moves the opening's own along."""
        with tempfile.TemporaryDirectory(prefix='neofree-room-') as folder:
            source = Path(folder) / 'menu'
            shutil.copytree(ROOT / 'src' / 'menu', source)

            def symbols(name: str = 'main.s', old: str = '', new: str = '') -> dict[str, int]:
                text = (ROOT / 'src' / 'menu' / name).read_text(encoding='utf-8')
                self.assertIn(old, text)
                (source / name).write_text(text.replace(old, new, 1), encoding='utf-8', newline='\n')
                asm = Asm68k()
                asm.assemble_file(str(source / 'menu.s'))
                return {line.split()[2]: int(line.split()[0], 16) for line in asm.format_map().splitlines()}
            symbols()
            with self.assertRaisesRegex(AssemblyFailed, 'negative block size'):
                symbols(old='ITEM_ABOUT      equ 6', new='ITEM_ABOUT      equ 7')
            plain = symbols()
            moved = symbols('hw.inc', 'VARS_SIZE       equ 188', 'VARS_SIZE       equ 192')
            self.assertEqual((moved['O_BUDGET'], moved['O_SIZE'] - plain['O_SIZE']), (192, 4))


@unittest.skipUnless(MAME, NO_MAME)
class Entering(unittest.TestCase):
    """T-02-2, T-02-5, T-02-6."""

    def lines(self, shown: Screen) -> list[str]:
        return [label for label in WITH_SETTINGS if label in shown.text()]

    def test_the_test_switch(self):
        shown, _, _ = screen('e1', 120, inputs='0:test:60')
        self.assertEqual(self.lines(shown), NOTHING_ELSE)

    def test_dip_switch_1_every_time_and_without_a_reset(self):
        """T-02-5 with E2: 1,800 frames with no input; the watchdog never fires."""
        shown, result, out = screen('e2', 1800, inputs='', snap='900', peek=f'{symbol("TEST_INIT_COUNT"):X}:4', extra=('--dips', '1'))
        self.assertEqual(self.lines(shown), NOTHING_ELSE)
        self.assertEqual(picture_hash(result['snap'][900]), picture_hash(result['snap'][1800]))
        self.assertEqual(int.from_bytes(result['peek'][symbol('TEST_INIT_COUNT')], 'big'), 1)
        self.assertFalse((out / 'resets.txt').exists())

    def test_start_and_up(self):
        shown, _, _ = screen('e3', 120, inputs='0:start:60,0:up:60')
        self.assertEqual(self.lines(shown), NOTHING_ELSE)
        self.assertEqual(shown.palette_of('Start the game'), PLATE, 'the held Up moved nothing')

    def test_one_of_the_two_is_not_enough(self):
        for held in ('0:start:60', '0:up:60', '0:start:60,0:down:60', '0:start2:60,0:up:60'):
            with self.subTest(held=held):
                result, _ = run('e3-half', CART, FIRST_ENTRY + 5, inputs=held, watch='122')
                self.assertEqual(result['watch'][0], (FIRST_ENTRY, 0x122, 0))

    def test_the_test_switch_during_the_boot(self):
        """T-02-8: E1 pressed at frame 150 only: the main screen at 200, the same picture as when it was held from power-on; then the game."""
        result, _ = run('entry-late', CART, FIRST_ENTRY + 20, roms_with('f_menu'), inputs='150:test:20,220:a:3', snap='200', watch='122', peek='100000:900')
        self.assertEqual(picture_hash(result['snap'][200]), MAIN_PICTURE)
        self.assertEqual(result['watch'][0], (FIRST_ENTRY, 0x122, 0))
        self.assertEqual(result['peek'][0x100000][:12], b'GAME' + bytes(8), 'the menu left its work RAM zero')

    def test_a_short_contact_does_not_open_it(self):
        """T-02-6: held from power-on, released before the eight frames of the confirmation: request 0 at its frame all the same."""
        result, _ = run('e3-short', CART, FIRST_ENTRY + 5, inputs='0:start:8,0:up:8', watch='122')
        self.assertEqual(result['watch'][0], (FIRST_ENTRY, 0x122, 0))


@unittest.skipUnless(MAME, NO_MAME)
class TheOtherKinds(unittest.TestCase):
    """T-02-7 and T-03-6 (spec-features-v1.13): the kinds 1 and 2 of spec/v5/80 §1. Only what the core tells the module is proved: the rest of the machine
    stays MAME's arcade board. The frames of a console's boot are the core's to test (spec/v5/90): here its first entry is no later than an arcade board's."""

    EVERYTHING = {'inputs': '0:start:60,0:up:60,0:test:60', 'extra': (*CONSOLE, '--dips', '1')}

    def test_a_console(self):
        for name, options in (('nothing held', {'extra': CONSOLE}), ('everything held', self.EVERYTHING)):
            with self.subTest(name):
                result, _ = run('console', CART, FIRST_ENTRY + 5, watch='122', peek='10FD82:2', **options)
                frame, *entry = result['watch'][0]
                self.assertEqual(entry, [0x122, 0])
                self.assertLessEqual(frame, FIRST_ENTRY)
                self.assertEqual(result['peek'][0x10FD82], b'\x00\x02', 'home, Europe')

    def test_a_console_shows_no_menu(self):
        for frame in (30, 60):
            with self.subTest(frame=frame):
                shown, _, _ = screen('console-drawn', frame, **self.EVERYTHING)
                self.assertEqual([label for label in (*NOTHING_ELSE, 'Board', 'Choose') if label in shown.text()], [])

    def test_home_held_by_the_program(self):
        result, _ = run('held', CART, FIRST_ENTRY + 5, watch='122', peek='10FD82:2', extra=HELD)
        self.assertEqual((result['watch'][0], result['peek'][0x10FD82]), ((FIRST_ENTRY, 0x122, 0), b'\x00\x02'))
        shown, _, _ = screen('held-menu', 120, ('f_menu',), extra=HELD)
        for words in (*WITH_SETTINGS, 'Board arcade', 'Plays Europe, home'):
            self.assertIn(words, shown.text())
        result, _ = run('held-start', CART, FIRST_ENTRY + 5, roms_with('f_menu'), inputs=f'{ENTER},{presses("a")}', watch='122', peek='10FD82:2', extra=HELD)
        self.assertEqual((result['watch'][0], result['peek'][0x10FD82]), ((FIRST_ENTRY, 0x122, 0), b'\x00\x02'), 'started from the menu')


@unittest.skipUnless(MAME, NO_MAME)
class MainScreen(unittest.TestCase):
    """What it shows."""

    @classmethod
    def setUpClass(cls):
        cls.shown, cls.result, _ = screen('main', 120, ('f_menu',))

    def test_the_lines_in_order(self):
        rows = [self.shown.row_of(label) for label in WITH_SETTINGS]
        self.assertEqual(rows, sorted(rows))
        self.assertEqual([self.shown.palette_of(label) == PLATE for label in WITH_SETTINGS], [True] + [False] * 5)

    def test_what_the_rom_knows(self):
        text = self.shown.text()
        for words in ('PIXEL HARBOUR EU', 'No FA01', 'Board arcade', 'Intro by game', 'Plays Europe, arcade'):
            self.assertIn(words, text)

    def test_the_text_is_where_every_monitor_shows_it(self):
        self.assertEqual(self.shown.text_outside_the_safe_area(), [])

    def test_the_picture(self):
        self.assertEqual(picture_hash(self.result['snap'][120]), MAIN_PICTURE)

    def test_the_other_cartridges(self):
        for variant, words, settings in ((('f_menu', 'EYECATCH_BY_ROM'), 'Intro by ROM', True), (('f_menu', 'EYECATCH_NONE'), 'Intro none', True),
                                         (('f_menu', 'NO_LAYOUT'), 'gives no name', False), (('f_menu', 'BAD_LAYOUT'), 'gives no name', False)):
            with self.subTest(variant=variant):
                shown, _, _ = screen('main-other', 60, variant)
                self.assertIn(words, shown.text())
                self.assertEqual('Game settings' in shown.text(), settings)

    def test_no_cartridge(self):
        shown, _, _ = screen('main-none', 60, game='neogeo')
        self.assertIn('Game  no cartridge', shown.text())
        for word in ('Leave the menu', 'Region and mode', 'Hardware tests'):
            self.assertIn(word, shown.text())
        for word in ('Start the game', 'Game settings', 'Intro', 'No '):
            self.assertNotIn(word, shown.text())


@unittest.skipUnless(MAME, NO_MAME)
class Buttons(unittest.TestCase):
    """The rules of 02 « Rules every screen keeps », read in the menu's cursor."""

    def cursor(self, frames: int, inputs: str, at: str = '') -> tuple[list[int], Screen]:
        frames_read = at.split() + [str(frames)]
        shown, _, out = screen('cursor', frames, ('f_menu',), f'{ENTER},{inputs}',
                               extra=('--peek-at', ','.join(f'{f}:{variable("V_CURSOR")}:1' for f in frames_read)))
        return [int(line.split()[2], 16) for line in (out / 'peekat.txt').read_text().splitlines()], shown

    def test_a_press_acts_within_two_frames(self):
        values, shown = self.cursor(60, '40:down:3', at='40 42')
        self.assertEqual(values, [0, 1, 1])
        self.assertEqual(shown.palette_of('Region and mode'), PLATE)
        self.assertNotEqual(shown.palette_of('Start the game'), PLATE)

    def test_a_held_direction_repeats(self):
        """One step at once, then after 20 frames, then every 6: four steps in 34 frames."""
        self.assertEqual(self.cursor(90, '40:down:34')[0], [4])

    def test_the_ends_meet(self):
        self.assertEqual(self.cursor(60, '40:up:3')[0], [5])
        self.assertEqual(self.cursor(70, '40:up:3,50:down:3')[0], [0])

    def test_b_goes_back_to_the_first_line_and_player_2_works_too(self):
        self.assertEqual(self.cursor(70, '30:p2down:3,40:p2down:3,50:b:3', at='45')[0], [2, 0])

    def test_a_screen_and_the_way_back(self):
        _, inside = self.cursor(60, '30:up:3,40:a:3')
        self.assertIn('About this ROM', inside.text())
        self.assertIn('Back', inside.text())
        values, outside = self.cursor(80, '30:up:3,40:a:3,60:b:3')
        self.assertEqual(values, [5], 'back on the same line')
        self.assertIn('Start the game', outside.text())


@unittest.skipUnless(MAME, NO_MAME)
class AStuckContact(unittest.TestCase):
    """The review of wave 2, finding 1: a contact of player 2 that is always on takes nothing from player 1."""

    def test_b(self):
        shown, _, _ = screen('stuck-b', 100, inputs=f'{ENTER},30:down:3,40:a:3,60:b:3', extra=('--force-read', '340000:20:00'))
        self.assertIn('Start the game', shown.text())
        shown, _, _ = screen('stuck-b', 60, inputs=f'{ENTER},30:down:3,40:a:3', extra=('--force-read', '340000:20:00'))
        self.assertIn('Japan', shown.text())

    def test_up(self):
        """Down pressed once: one line down, and the cursor stays there."""
        result, _ = run('stuck-up', CART, 75, roms_with('f_menu'), inputs=f'{ENTER},40:down:3', peek='100000:32',
                        extra=('--force-read', '340000:01:00'))
        self.assertEqual(result['peek'][0x100000][17], 1)

    def test_a_held_direction_still_repeats(self):
        result, _ = run('held', CART, 40 + 20 + 6 + 3, roms_with('f_menu'), inputs=f'{ENTER},40:down:40', peek='100000:32')
        self.assertEqual(result['peek'][0x100000][17], 3, 'at once, after 20 frames, then after 6')


@unittest.skipUnless(MAME, NO_MAME)
class Leaving(unittest.TestCase):
    """T-02-3, T-02-4, and the duties of spec/features/01 §3."""

    def start(self, name: str, frames: int, inputs: str) -> dict:
        result, _ = run(name, CART, frames, roms_with('f_menu'), inputs=f'{ENTER},{inputs}', watch='122', peek='100000:16,10FD82:18')
        return result

    def test_start_the_game_before_its_frame(self):
        """After a walk through the menu: request 0 at its frame as with no menu (D1 is right), the work RAM zero, the defaults given."""
        result = self.start('start', FIRST_ENTRY + 20, '30:down:3,40:down:3,50:a:3,70:b:3,90:up:30,130:b:3,150:a:3')
        self.assertEqual(result['watch'][0], (FIRST_ENTRY, 0x122, 0))
        self.assertEqual(result['peek'][0x100000][:12], b'GAME' + bytes(4) + bytes(4), 'the menu left its work RAM zero')
        self.assertEqual(result['peek'][0x10FD82][:2], b'\x80\x02')
        self.assertEqual(result['peek'][0x10FD82][2:].hex(' ').upper(), 'FF FF FF FF 03 FF 01 00 00 00 00 00 00 00 00 00', "the layout's defaults")

    def test_the_crosshatch_counts_its_frames(self):
        """A visit to the grid, the dots and the grid again before the game: request 0 still at its frame (the review of wave 2, finding 5)."""
        keys = presses('up up up a down a a a b b down down down a')
        self.assertEqual(self.start('start-grid', FIRST_ENTRY + 20, keys)['watch'][0], (FIRST_ENTRY, 0x122, 0))

    def test_start_the_game_later(self):
        frame, _, request = self.start('start-late', 430, '400:start:3')['watch'][0]
        self.assertEqual(request, 0)
        self.assertTrue(400 < frame <= 412, f'request 0 at frame {frame}')

    def test_leave_without_a_cartridge(self):
        shown, _, _ = screen('leave', 80, game='neogeo', inputs=f'{ENTER},40:a:3')
        self.assertEqual(shown.rows[12].strip(), 'NeoFree BIOS')
        self.assertEqual(shown.rows[14].strip(), 'NO CARTRIDGE')

    def test_restart(self):
        count = symbol('TEST_INIT_COUNT')
        result, out = run('restart', CART, 400, roms_with('f_menu'), inputs=f'{ENTER},40:up:3,50:up:3,60:a:3', watch='122', peek=f'{count:X}:4')
        self.assertEqual(int.from_bytes(result['peek'][count], 'big'), 2, 'the init ran twice')
        self.assertFalse((out / 'resets.txt').exists(), 'by a jump, not by the watchdog')
        self.assertEqual(result['watch'][0][2], 0, 'then the game starts as at power-on')

    def test_it_writes_only_where_it_may(self):
        """Frames 20 to 60, the menu open and used: the first 32 KiB of work RAM, its stack, no backup RAM, no latch of the board."""
        _, out = run('writes', CART, 60, roms_with('f_menu'), inputs=f'{ENTER},40:down:3',
                     extra=('--write-log', '100000:65536,D00000:65536,380000:256,3A0000:32', '--log-from', '20'))
        log = (out / 'entries.txt').read_text().splitlines()
        self.assertTrue(100 < len(log) < 8000, f'{len(log)} lines: the log is not cut')
        addresses = {int(line.split()[3], 16) for line in log}
        stack = 0x10F300
        self.assertEqual([hex(a) for a in sorted(addresses) if not (0x100000 <= a < 0x108000 or stack - 1024 <= a < stack)], [])

    @unittest.skipIf(why_skip(), why_skip())
    def test_a_real_game_does_not_see_the_menu(self):
        """T-02-3 (acceptance 2 of 00): nam1975 with the menu entered and left before frame 200: the reference's signature (the build with its timing, spec/v5/50 §5)."""
        folder = Path(tempfile.mkdtemp(prefix='neofree-sig-'))
        self.addCleanup(shutil.rmtree, folder, True)
        script = f'{ENTER},100:a:6,{panel_signature.SCRIPT}'
        arguments = ['panel_signature.py', '--roms', f'{system_only("observed")};{Path(ROMS).resolve()}', '--game', 'nam1975',
                     '--out', str(folder / 'nam1975.json'), '--mame', MAME]
        with mock.patch.object(panel_signature, 'SCRIPT', script), mock.patch.object(sys, 'argv', arguments), mock.patch('builtins.print'):
            self.assertEqual(panel_signature.main(), 0)
        reference = json.loads((ROOT / 'spec/observations/panel2/nam1975.json').read_text(encoding='utf-8'))
        self.assertEqual(compare(reference, json.loads((folder / 'nam1975.json').read_text(encoding='utf-8')), 6), [])


class OurTiles(unittest.TestCase):
    """spec/features/01 §6: the font keeps its promises with the menu's tiles in it."""

    @classmethod
    def setUpClass(cls):
        cls.image = (built() / 'mame/neogeo/sfix.sfix').read_bytes()

    def tile(self, number: int) -> bytes:
        return self.image[32 * number:32 * number + 32]

    def test_the_blank_tiles_stay_blank(self):
        self.assertFalse(any(self.tile(0x20)))
        self.assertFalse(any(self.tile(0xFF)))

    def test_nothing_past_64_kib(self):
        self.assertFalse(any(self.image[0x10000:]))

    def test_a_glyph_on_paper_is_the_glyph(self):
        for code in range(0x21, 0x7F):
            plain, paper = self.tile(code), self.tile(0x100 + code)
            for a, b in zip(plain, paper):
                self.assertEqual((a & 15 == 1, a >> 4 == 1), (b & 15 == 1, b >> 4 == 1), chr(code))
                self.assertTrue(b & 15 and b >> 4, 'nothing shows through')

    def test_two_drawings_for_one_tile_are_refused(self):
        glyph, tile = '........\n' * 8, '00000000\n' * 8
        with tempfile.TemporaryDirectory(prefix='neofree-font-') as folder:
            tiles = Path(folder) / 'tiles.txt'
            tiles.write_text(f'T+090\n{tile}T+190\n{tile}', encoding='ascii')
            for font, wrong in ((f'U+0041\n{glyph}@paper FC0\n', r'T\+1001 is not a tile'), (f'U+0041\n{glyph}@paper 0\n', r'T\+041 is not a tile'),
                                (f'U+0090\n{glyph}@paper 100\n@include {tiles}\n', r'T\+190 is a glyph on paper and'),
                                (f'U+0090\n{glyph}@include {tiles}\n', r'T\+090 is a glyph and')):
                with self.subTest(wrong), self.assertRaisesRegex(ValueError, wrong):
                    make_sfix.parse_font(font)
            self.assertEqual(set(make_sfix.parse_font(f'U+0091\n{glyph}@paper 100\n@include {tiles}\n').tiles), {0x90, 0x190, 0x191})


if __name__ == '__main__':
    unittest.main()
