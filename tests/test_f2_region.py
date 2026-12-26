"""F2 (spec/features/03): the screen « Region and mode », and the choices kept in the menu's block of backup RAM (spec/features/01 §4).
Tests T-03-1 to T-03-5 and T-03-7 to T-03-9 of that page (T-03-6 is in tests/test_f1_main_screen.py). MIT licence, see ../LICENSE."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from f_util import CART, ENTER, FIRST_ENTRY, FIX_MAP, HELD, LATER_ENTRY, Screen, menu_symbol, picture_hash, roms_with, run, run_harness
from s2_util import MAME, NO_MAME, built, built_cart_variant

PLATE, WHITE, OTHER = 6, 4, 5                    # the palettes of a value: chosen here, chosen in the other frame, not chosen
OPEN = f'{ENTER},30:down:3,40:a:3'              # to the screen
#: The picture of the screen as it opens on a fresh machine. A wanted change of the look changes it: look at the picture, then write the
#: new value.
PICTURE = '927628c57745ff5e'
#: The same when the program that runs the ROM holds Home (spec/v5/80 §4).
PICTURE_HELD = 'd31646fab4f0c640'

#: The defaults of the three layouts of tests/cart/f_menu.s.
BLOCK = {'Japan': 'FF FF FF FF 05 FF', 'USA': 'FF FF FF FF 04 FF', 'Europe': 'FF FF FF FF 03 FF 01'}
BLOCK = {region: bytes.fromhex(start).ljust(16, b'\0') for region, start in BLOCK.items()}
SAVED = 0xD0F000                                # the menu's block
REMARK = 'Home: no coin, press Start.'
REMARK_HELD = 'Set by the program you use.'
#: The core's test cartridge as a game: SYSTEM_IO once a frame from its request 2 on, its title on the screen (so no DEMO_END comes).
PLAYED = 'EYECATCH_TEST+OWN_EYECATCH_TEST+TITLE_MODE_TEST'
PLAYER_START = '128'


def told(result: dict) -> tuple[int, int, bytes]:
    """(the region, the mode, the settings) the game was given."""
    cells = result['peek'][0x10FD82]
    return cells[1], cells[0], cells[2:18]


@unittest.skipUnless(MAME, NO_MAME)
class RegionScreen(unittest.TestCase):

    def show(self, frames: int, inputs: str = '', **options) -> tuple[Screen, dict]:
        result, _ = run('region', CART, frames, roms_with('f_menu'), inputs=f'{OPEN},{inputs}'.rstrip(','), vram=FIX_MAP, **options)
        return Screen(result['vram'][0x7000]), result

    def palettes(self, shown: Screen) -> dict[str, int]:
        """The palette of each value, on the two rows of the plates."""
        return {word: shown.words[32 * shown.rows[y].index(word) + y] >> 12
                for y, words in ((14, ('Japan', 'USA', 'Europe')), (21, ('Arcade', 'Home'))) for word in words}

    def test_as_it_opens(self):
        shown, result = self.show(70)
        text = shown.text()
        for words in ('Region and mode', 'default Europe', 'default arcade', REMARK, 'Kept for all games', 'Back'):
            self.assertIn(words, text)
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        self.assertEqual(self.palettes(shown), {'Japan': OTHER, 'USA': OTHER, 'Europe': PLATE, 'Arcade': WHITE, 'Home': OTHER})
        self.assertEqual(picture_hash(result['snap'][70]), PICTURE)

    def test_the_remark_of_the_mode(self):
        """T-03-7: whole, on its row, inside the safe area, as the screen opens and with Home chosen; the old one is nowhere in the ROM."""
        for name, inputs in (('as it opens', ''), ('Home', '60:down:3,70:right:3')):
            with self.subTest(name):
                shown, _ = self.show(90, inputs)
                self.assertEqual(shown.row_of(REMARK), 23)
                self.assertEqual(shown.rows[23].strip(' .'), REMARK.rstrip('.'))
                self.assertEqual(shown.text_outside_the_safe_area(), [])
                self.assertEqual(self.palettes(shown)['Home'], PLATE if inputs else OTHER)
        self.assertNotIn(b'still needed', (built() / 'sp-s2.bin').read_bytes())

    def test_home_held_by_the_program(self):
        """spec/v5/80 §4: Home is shown, the remark says who set it, and the player stays in the region's frame."""
        shown, result = self.show(70, extra=HELD)
        self.assertEqual((shown.row_of(REMARK_HELD), shown.rows[23].strip(' .')), (23, REMARK_HELD.rstrip('.')))
        for words in (REMARK, 'default arcade', 'Line'):
            self.assertNotIn(words, shown.text())
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        self.assertEqual(self.palettes(shown), {'Japan': OTHER, 'USA': OTHER, 'Europe': PLATE, 'Arcade': OTHER, 'Home': WHITE})
        self.assertEqual(picture_hash(result['snap'][70]), PICTURE_HELD)
        for inputs, region in (('60:down:3,70:right:3', 'Japan'), ('60:up:3,70:a:3', 'Japan'), ('60:left:3,70:down:3,80:c:3', 'Europe')):
            with self.subTest(inputs):
                shown, _ = self.show(95, inputs, extra=HELD)
                wanted = {'Japan': OTHER, 'USA': OTHER, 'Europe': OTHER, 'Arcade': OTHER, 'Home': WHITE} | {region: PLATE}
                self.assertEqual(self.palettes(shown), wanted)

    def test_the_buttons(self):
        """Left and right change the value and the ends meet, A too; up and down change frames; C gives the defaults."""
        region, mode, row = (f'{0x100000 + menu_symbol(name):X}' for name in ('V_REGION', 'V_MODE', 'V_ROW'))
        presses = ['right', 'right', 'a', 'left', 'left', 'down', 'right', 'up', 'left', 'c']
        states = [(0, 0x80, 0), (1, 0x80, 0), (2, 0x80, 0), (1, 0x80, 0), (0, 0x80, 0), (0, 0x80, 1), (0, 0, 1), (0, 0, 0), (2, 0, 0), (2, 0x80, 0)]
        inputs = ','.join(f'{60 + 10 * i}:{button}:3' for i, button in enumerate(presses))
        reads = ','.join(f'{65 + 10 * i}:{cell}:1' for i in range(len(presses)) for cell in (region, mode, row))
        result, out = run('region-buttons', CART, 170, roms_with('f_menu'), inputs=f'{OPEN},{inputs}', extra=('--peek-at', reads))
        values = [int(line.split()[2], 16) for line in (out / 'peekat.txt').read_text().splitlines()]
        self.assertEqual(list(zip(values[::3], values[1::3], values[2::3])), states)

    def test_the_main_screen_follows(self):
        """Back on the main screen: the choice, and the name of the game in the layout of that region (bytes our font lacks as « ? »)."""
        shown, _ = self.show(100, '60:right:3,80:b:3')
        self.assertIn('Plays Japan, arcade', shown.text())
        self.assertIn('PIXEL ???', shown.text())

    def test_it_writes_only_where_it_may(self):
        """The whole visit: work RAM, the stack, the menu's block, and the two latches that unlock and lock backup RAM, in that order."""
        _, out = run('region-writes', CART, 120, roms_with('f_menu'), inputs=f'{OPEN},60:left:3,80:b:3',
                     extra=('--write-log', 'D00000:65536,380000:256,3A0000:32', '--log-from', '20'))
        addresses = [int(line.split()[3], 16) for line in (out / 'entries.txt').read_text().splitlines()]
        self.assertEqual((addresses[0], addresses[-1]), (0x3A001D, 0x3A000D))
        self.assertTrue(addresses[1:-1])
        self.assertEqual([hex(a) for a in addresses[1:-1] if not SAVED <= a < SAVED + 16], [])

    def test_nothing_changed_nothing_written(self):
        _, out = run('region-no-write', CART, 120, roms_with('f_menu'), inputs=f'{OPEN},60:left:3,70:right:3,80:b:3',
                     extra=('--write-log', 'D00000:65536,3A0000:32', '--log-from', '20'))
        log = out / 'entries.txt'
        self.assertEqual(log.read_text().splitlines() if log.exists() else [], [])


@unittest.skipUnless(MAME, NO_MAME)
class TheGameIsTold(unittest.TestCase):
    """T-03-1 to T-03-5, read a little after request 0."""

    def setUp(self):
        self.machine = Path(tempfile.mkdtemp(prefix='neofree-region-'))
        self.addCleanup(shutil.rmtree, self.machine, True)

    def boot(self, inputs: str = '', again: bool = False, extra: tuple[str, ...] = ()) -> tuple[int, int, bytes]:
        result = run_harness(self.machine, CART, FIRST_ENTRY + 20, roms=roms_with('f_menu'), inputs=inputs, peek='10FD82:18', watch='122', keep_home=again,
                             extra=extra)
        self.assertEqual(result['watch'][0], (LATER_ENTRY, 0x122, 2) if again else (FIRST_ENTRY, 0x122, 0), 'the entry of spec v3/20 §2, at its frame, menu or not')
        return told(result)

    def choose(self, presses: str, again: bool = False, extra: tuple[str, ...] = ()) -> tuple[int, int, bytes]:
        """In the screen: `presses`; then back, up to the first line, start the game."""
        return self.boot(f'{OPEN},{presses},100:b:3,115:b:3,130:a:3', again, extra)

    def test_japan_and_home(self):
        """T-03-1"""
        self.assertEqual(self.choose('60:right:3,70:down:3,80:right:3'), (0, 0x00, BLOCK['Japan']))

    def test_usa_then_the_next_power_on(self):
        """T-03-2, T-03-3; the choice opens the screen at a later visit; the defaults chosen again are the defaults of the next power-on."""
        self.assertEqual(self.choose('60:left:3'), (1, 0x80, BLOCK['USA']))
        self.assertEqual(self.boot(again=True), (1, 0x80, BLOCK['USA']))
        self.assertEqual(self.choose('60:left:3', again=True), (0, 0x80, BLOCK['Japan']), 'one step from the USA')
        self.assertEqual(self.choose('60:c:3', again=True), (2, 0x80, BLOCK['Europe']))
        self.assertEqual(self.boot(again=True), (2, 0x80, BLOCK['Europe']))

    def test_a_fresh_machine(self):
        """T-03-4"""
        self.assertEqual(self.boot(), (2, 0x80, BLOCK['Europe']))

    def test_the_program_holds_home(self):
        """T-03-9: the program's Home wins, the region is chosen as ever, and the mode saved before is there again without it."""
        for name, before, mode in (('nothing saved', '', 0x80), ('arcade', '60:left:3', 0x80), ('home', '60:left:3,70:down:3,80:right:3', 0x00)):
            with self.subTest(name):
                again = bool(before)
                if before:
                    self.assertEqual(self.choose(before), (1, mode, BLOCK['USA']))
                    self.assertEqual(self.boot(again=True, extra=HELD), (1, 0x00, BLOCK['USA']), 'no menu')
                to_japan = '60:left:3' if before else '60:right:3'
                self.assertEqual(self.choose(to_japan, again, HELD), (0, 0x00, BLOCK['Japan']))
                self.assertEqual(self.boot(again=True), (0, mode, BLOCK['Japan']))
                self.assertEqual(self.choose('60:c:3', True, HELD), (2, 0x00, BLOCK['Europe']), 'the defaults: the region alone')
                self.assertEqual(self.boot(again=True), (2, mode, BLOCK['Europe']))

    def test_a_damaged_or_foreign_block(self):
        """T-03-5: what an earlier power-on left in the block is changed in the machine's file: the defaults."""
        self.choose('60:left:3')
        files = [p for p in (self.machine / '_home').rglob('*') if p.is_file() and b'eNFoer1e' in p.read_bytes()]
        self.assertEqual(len(files), 1, 'the file of the backup RAM, its bytes swapped two by two')
        kept = files[0].read_bytes()
        block = kept.index(b'eNFoer1e')
        self.assertEqual(block, 0xF000)
        for name, at, data in (('foreign', 0, bytes(range(1, 256)) * 16), ('ones', 0, b'\xFF' * 4096), ('one byte', 9, b'\x00'),
                               ('the check', 14, b'\x12'), ('the version', 6, b'2')):
            with self.subTest(name):
                files[0].write_bytes(kept[:block + at] + data + kept[block + at + len(data):])
                self.assertEqual(self.boot(again=True), (2, 0x80, BLOCK['Europe']))


@unittest.skipUnless(MAME, NO_MAME)
class HomeModePlays(unittest.TestCase):
    """T-03-8: the mode chosen in the menu decides how a game is started (spec/v5/70), at once and at the next power-on."""

    def starts(self, machine: Path, inputs: str, again: bool) -> list[tuple[int, int]]:
        """One power-on: each PLAYER_START, (the frame, D0)."""
        run_harness(machine, CART, 420, roms=built_cart_variant(PLAYED), inputs=inputs, extra=('--regs-at', PLAYER_START), keep_home=again)
        log = machine / 'entries.txt'
        lines = log.read_text().splitlines() if log.exists() else []
        return [(int(line.split()[0]), int(line.split('D0=')[1][:8], 16)) for line in lines if f' REGS 000{PLAYER_START} ' in line]

    def test_start_without_a_coin(self):
        machine = Path(tempfile.mkdtemp(prefix='neofree-home-mode-'))
        self.addCleanup(shutil.rmtree, machine, True)
        change = f'{OPEN},60:down:3,70:right:3,100:b:3,115:b:3,130:a:3'       # the other mode; back, the first line, start the game
        self.assertEqual(self.starts(machine, f'{change},340:start:3', False), [(341, 1)], 'Home chosen: Start 1, no coin')
        self.assertEqual(self.starts(machine, '340:start2:3', True), [(341, 2)], 'the next power-on, no menu: Start 2, no coin')
        self.assertEqual(self.starts(machine, f'{change},340:start:3,360:coin:3,380:start:3', True), [(381, 1)],
                         'back to Arcade: nothing without a coin, then a coin and Start 1')


if __name__ == '__main__':
    unittest.main()
