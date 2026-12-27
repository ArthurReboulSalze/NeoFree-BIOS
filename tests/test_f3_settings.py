"""F3 (spec/features/05): the screen « Game settings », and the settings kept for each game in the menu's block of backup RAM. Tests T-05-1 to
T-05-7 of that page. The games of T-05-6 and T-05-7 are the player's own archives, read by MAME only: no text of theirs is written or shown here.
MIT licence, see ../LICENSE."""
from __future__ import annotations

import json
import re
import shutil
import struct
import tempfile
import unittest
from pathlib import Path

from f_util import (ABOUT, CART, ENTER, FIRST_ENTRY, FIX_MAP, LATER_ENTRY, RESTARTED, Screen, menu_symbol, picture_hash, presses, resets, roms_with, run,
                    run_harness)
from s2_util import MAME, NO_MAME, ROOT
from test_s6_panel import ROMS, system_only, why_skip

GAME = ('f_settings',)
OPEN = 'down down a'
PLATE, WHITE, BLUE = 6, 4, 5                     # the chosen line; a value that is not the default; a default
#: The picture of the screen as it opens with the Europe layout of tests/cart/f_settings.s. A wanted change of the look changes it: look at
#: the picture, then write the new value.
PICTURE = '471fcbe39ea9a824'
EUROPE = bytes.fromhex('01 30 FF FF FF 64 01 04 00 02 00 01 00 00 01 00')
CHANGED = bytes.fromhex('02 29 FF FF FF 63 00 03 00 02 00 01 00 00 01 00')
CHANGES = 'a right left left down left down right down left'
OTHER = bytes.fromhex('FF FF FF FF 05 FF 01 00 00 00 00 00 00 00 00 00')
SAVED, ENTRIES, SIZE = 0xF000, 127, 32          # the block in the backup RAM; its entries of 32 bytes start after the first 32


def rows(shown: Screen) -> list[tuple[str, str]]:
    """The lines of the frame: (name, value)."""
    found = [(shown.rows[y][6:18].strip(), shown.rows[y][21:33].strip()) for y in range(12, 26)]
    return [line for line in found if line != ('', '') and not line[0].startswith('...')]            # a row of dots: the frame


def check(data: bytes) -> int:
    """The check value of src/menu/saved.s."""
    value = 0x5A3C
    for word in struct.unpack(f'>{len(data) // 2}H', data):
        value = ((value << 1 | value >> 15) + word) & 0xFFFF
    return value


def swap(data: bytes) -> bytes:
    """MAME's file holds the two bytes of each word the other way round."""
    out = bytearray(data)
    out[::2], out[1::2] = data[1::2], data[::2]
    return bytes(out)


@unittest.skipUnless(MAME, NO_MAME)
class SettingsScreen(unittest.TestCase):

    def show(self, name: str, keys: str = OPEN, cart: tuple[str, ...] = GAME, **options) -> tuple[Screen, dict]:
        frames = 30 + 8 * len(keys.split()) + 12
        result, _ = run(name, CART, frames, roms_with(*cart), inputs=f'{ENTER},{presses(keys)}', vram=FIX_MAP,
                        peek=f'{0x100000 + menu_symbol("V_ROW"):X}:1', **options)
        return Screen(result['vram'][0x7000]), result

    def test_the_europe_layout(self):
        """T-05-1: the settings in order with their defaults, the page break, the setting with one choice."""
        shown, result = self.show('settings')
        self.assertIn('Game settings', shown.text())
        self.assertIn('PIXEL HARBOUR 2', shown.text())
        self.assertEqual(rows(shown), [('BOAT TIME', '01:30'), ('CONTINUES', 'no limit'), ('MUSIC', 'ON'), ('TIDE', 'LEVEL 5'),
                                       ('HARBOUR', 'NORTH QUAY'), ('GULLS', 'SOME'), ('FOG', 'NO'), ('NETS', 'MEDIUM'), ('NEXT PAGE', ''),
                                       ('LAMPS', 'OFF'), ('CREW', '2'), ('LANGUAGE', 'ENGLISH')])
        self.assertEqual((shown.palette_of('BOAT TIME'), shown.palette_of('01:30'), shown.palette_of('LEVEL 5')), (PLATE, PLATE, BLUE))
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        self.assertEqual(picture_hash(next(iter(result['snap'].values()))), PICTURE)

    def test_the_usa_layout(self):
        """The four special settings; the ends of their ranges meet."""
        to_usa = 'down a left b down a '
        shown, _ = self.show('settings-usa', to_usa)
        self.assertEqual(rows(shown), [('BOAT TIME', '00:00'), ('BONUS TIME', '29:59'), ('LIVES', '99'), ('CONTINUES', 'none'), ('MUSIC', 'OFF')])
        shown, _ = self.show('settings-usa', to_usa + 'left down a right down right down left down left down')
        self.assertEqual(rows(shown), [('BOAT TIME', '00:59'), ('BONUS TIME', '00:00'), ('LIVES', '1'), ('CONTINUES', 'no limit'), ('MUSIC', 'ON')])
        self.assertEqual([shown.palette_of(value) for value in ('00:00', 'no limit')], [WHITE, WHITE])

    def test_the_japan_layout(self):
        """Bytes our font does not have: one mark for each."""
        shown, _ = self.show('settings-japan', 'down a right b down a')
        self.assertIn('PIXEL ???', shown.text())
        self.assertEqual(rows(shown), [('????', '3'), ('??', 'OFF')])

    def test_the_cursor(self):
        """The page break is passed over both ways; a setting with one choice stays as it is; the ends meet."""
        for keys, row in (('up', 11), ('up up up', 9), ('up up up up', 7), ('up up up up down', 9), ('up down', 0), ('down down down down', 4)):
            with self.subTest(keys):
                shown, result = self.show('settings-cursor', f'{OPEN} {keys}')
                self.assertEqual(result['peek'][0x100000 + menu_symbol('V_ROW')][0], row)
        shown, _ = self.show('settings-cursor', f'{OPEN} down down down down right a left')
        self.assertIn(('HARBOUR', 'NORTH QUAY'), rows(shown))

    def test_a_layout_at_an_odd_address(self):
        shown, _ = self.show('settings-odd', cart=('f_settings', 'ODD_LAYOUT'))
        self.assertEqual(rows(shown)[0], ('BOAT TIME', '01:30'))
        self.assertEqual(len(rows(shown)), 12)

    def test_a_layout_right_after_the_header(self):
        """T-05-7, the screen: Japan's at $000186; the USA's at $000140, the lowest there is; Europe's at $00013E is none."""
        cart = ('f_settings', 'LOW_LAYOUT')
        shown, _ = self.show('settings-low', 'down a right b down a', cart=cart)
        self.assertIn('NEAR HARBOUR', shown.text())
        self.assertEqual(rows(shown), [('LIVES', '3'), ('MUSIC', 'ON')])
        shown, _ = self.show('settings-low', 'down a left b down a', cart=cart)
        self.assertIn('JUST ABOVE', shown.text())
        self.assertIn('This game has no settings.', shown.text())
        shown, _ = self.show('settings-low', 'down', cart=cart)
        self.assertIn('Region and mode', shown.text())
        self.assertNotIn('Game settings', shown.text())

    def test_fourteen_settings(self):
        """The most a layout holds: every line shown in a higher frame, the last one within reach."""
        shown, _ = self.show('settings-full', f'{OPEN} up right', cart=('f_settings', 'FULL_LAYOUT'))
        self.assertEqual(rows(shown), [('BOAT TIME', '01:30'), ('BONUS TIME', '02:15'), ('LIVES', '3'), ('CONTINUES', 'no limit')]
                         + [(f'BUOY {letter}', 'ON' if letter == 'J' else 'OFF') for letter in 'ABCDEFGHIJ'])
        self.assertEqual(shown.palette_of('BUOY J'), PLATE)
        self.assertEqual(shown.text_outside_the_safe_area(), [])

    def test_a_layout_with_no_setting(self):
        shown, _ = self.show('settings-none', cart=('f_settings', 'EMPTY_LAYOUT'))
        self.assertIn('This game has no settings.', shown.text())
        shown, _ = self.show('settings-none', f'{OPEN} b', cart=('f_settings', 'EMPTY_LAYOUT'))
        self.assertIn('Start the game', shown.text())


@unittest.skipUnless(MAME, NO_MAME)
class Kept(unittest.TestCase):
    """T-05-2 to T-05-5, and what « Keeping the values » asks for: the 16 bytes the game reads at request 0."""

    def setUp(self):
        self.machine = Path(tempfile.mkdtemp(prefix='neofree-settings-'))
        self.addCleanup(shutil.rmtree, self.machine, True)

    def boot(self, keys: str = '', cart: tuple[str, ...] = GAME, again: bool = True) -> bytes:
        result = run_harness(self.machine, CART, FIRST_ENTRY + 20, roms=roms_with(*cart), inputs=f'{ENTER},{presses(keys)}' if keys else '',
                             peek='10FD84:16', watch='122', keep_home=again)
        self.assertEqual(result['watch'][0], (LATER_ENTRY, 0x122, 2) if again else (FIRST_ENTRY, 0x122, 0), 'the entry of spec v3/20 §2, at its frame, menu or not')
        return result['peek'][0x10FD84]

    def change(self, keys: str = CHANGES, **options) -> bytes:
        """In the editor: `keys`; back, the first line, start the game."""
        return self.boot(f'{OPEN} {keys} b b a', **options)

    def memory(self, block: bytes | None = None) -> bytes:
        """The menu's 4 KiB in the machine's file; with `block`, written there first."""
        files = [p for p in (self.machine / '_home').rglob('*') if p.is_file() and p.stat().st_size == 0x10000]
        self.assertEqual(len(files), 1, 'the file of the backup RAM')
        data = files[0].read_bytes()
        if block is not None:
            data = data[:SAVED] + swap(block)
            files[0].write_bytes(data)
        return swap(data[SAVED:])

    def test_change_keep_restore(self):
        self.assertEqual(self.change(again=False), CHANGED, 'T-05-2')
        self.assertEqual(self.boot(), CHANGED, 'T-05-3: the next power-on, no input')
        self.assertEqual(self.boot(cart=('f_settings', 'OTHER_LAYOUT')), OTHER, 'T-05-4: another game with the same number')
        self.assertEqual(self.boot(), CHANGED, 'and the first one keeps its own')
        self.assertEqual(self.boot(f'down a left b b a')[:6], bytes.fromhex('00 00 29 59 63 00'), 'the USA has its own')
        self.assertEqual(self.boot('down a right b b a'), CHANGED, 'Europe again')
        kept = self.memory()
        self.assertEqual(self.change('c'), EUROPE, 'T-05-5')
        self.assertEqual(self.boot(), EUROPE)
        self.assertTrue(any(kept[32:64]))
        self.assertFalse(any(self.memory()[32:]), 'the defaults take no room')

    def test_a_layout_right_after_the_header(self):
        """T-05-7, the block: Japan chosen, one life more and no music, at once and at the next power-on."""
        cart = ('f_settings', 'LOW_LAYOUT')
        block = bytes.fromhex('FF FF FF FF 04 FF 00') + bytes(9)
        self.assertEqual(self.boot('down a right b down a right down right b up up a', cart=cart, again=False), block)
        self.assertEqual(self.boot(cart=cart), block)

    def test_it_writes_only_where_it_may(self):
        """Settings kept, then set back to their defaults: the menu's block alone, unlocked before and locked after, each time."""
        for keys, again in ((CHANGES, False), ('c', True)):
            with self.subTest(keys):
                walk = f'{OPEN} {keys} b'
                run_harness(self.machine, CART, 30 + 8 * len(walk.split()) + 12, roms=roms_with(*GAME), inputs=f'{ENTER},{presses(walk)}',
                            keep_home=again, extra=('--write-log', 'D00000:65536,3A0000:32', '--log-from', '20'))
                addresses = [int(line.split()[3], 16) for line in (self.machine / 'entries.txt').read_text().splitlines()]
                self.assertEqual((addresses[0], addresses[-1]), (0x3A001D, 0x3A000D))
                self.assertTrue(addresses[1:-1])
                self.assertEqual([hex(a) for a in addresses[1:-1] if not 0xD0F000 <= a < 0xD10000 and a not in (0x3A001D, 0x3A000D)], [])

    def test_a_value_that_does_not_fit(self):
        """A damaged entry, then entries with a right check and one value out of the layout's range: the defaults."""
        self.change(again=False)
        block = self.memory()
        entry = block[32:64]
        self.assertEqual(entry[8:24], CHANGED)
        self.assertEqual(int.from_bytes(entry[30:], 'big'), check(entry[:30]))

        def boot_with(changed: bytes) -> bytes:
            self.memory(block[:32] + changed + block[64:])
            return self.boot()
        self.assertEqual(boot_with(entry[:8] + b'\x03' + entry[9:]), EUROPE, 'the check is wrong')
        for place, value in ((0, 0x30), (0, 0x0A), (1, 0x60), (2, 0x01), (4, 0x03), (5, 101), (6, 2), (7, 15), (8, 1), (12, 1)):
            with self.subTest(place=place, value=value):
                changed = entry[:8 + place] + bytes([value]) + entry[9 + place:30]
                self.assertEqual(boot_with(changed + check(changed).to_bytes(2, 'big')), EUROPE)
        self.assertEqual(boot_with(entry), CHANGED)

    def test_the_oldest_gives_way(self):
        """127 other games kept: the new one takes the place of the one saved longest ago, and becomes the newest."""
        self.boot(again=False)
        entries = []
        for i in range(ENTRIES):
            entry = struct.pack('>HHBBH', 0x100 + i, 0x1234, 2, 0, 1000 + (i - 40) % ENTRIES) + bytes(22)
            entries.append(entry + check(entry).to_bytes(2, 'big'))
        self.memory(bytes(32) + b''.join(entries))
        self.assertEqual(self.change(), CHANGED)
        now = self.memory()
        differ = [i for i in range(ENTRIES) if now[32 + SIZE * i:][:SIZE] != entries[i]]
        self.assertEqual(differ, [40])
        self.assertEqual(int.from_bytes(now[32 + SIZE * 40 + 6:][:2], 'big'), 1000 + ENTRIES)
        self.assertEqual(self.boot(), CHANGED)


@unittest.skipUnless(MAME, NO_MAME)
@unittest.skipIf(why_skip(), why_skip())
class RealGames(unittest.TestCase):
    """T-05-6: the ten games of wave 1, against spec/observations/soft-dip-layouts.md."""

    def expected(self) -> dict[str, tuple[int | None, bytes]]:
        """For each game: its number of settings in Europe (None when the page does not say), and the reference's block."""
        text = (ROOT / 'spec/observations/soft-dip-layouts.md').read_text(encoding='utf-8')
        blocks = {game: bytes.fromhex(block) for game, block in re.findall(r'^\| `(\w+)` \| `((?:[0-9A-F]{2} ){15}[0-9A-F]{2})` \|$', text, re.M)}
        counts = {game: sum(value != 0xFF for value in block[4:6]) + sum(block[i:i + 2] != b'\xFF\xFF' for i in (0, 2)) for game, block in blocks.items()}
        simple = {'nam1975': 6, 'bstars': 5, 'viewpoin': 8, 'pbobblen': 6, 'mslug': 9, 'neodrift': 6, 'wakuwak7': 7, 'popbounc': 9, 'mslugx': 10}
        return {game: (counts[game] + simple[game] if game in simple else None, block) for game, block in blocks.items()}

    def test_the_ten_games(self):
        expected = self.expected()
        self.assertEqual(len(expected), 10)
        lines = 0x100000 + menu_symbol('V_LINES')
        for game, (count, block) in expected.items():
            with self.subTest(game):
                out = Path(tempfile.mkdtemp(prefix='neofree-game-'))
                self.addCleanup(shutil.rmtree, out, True)
                # MAME gives popbounc a dial, which our menu does not read (Q-040 and its answer): only its block is checked
                stick = game != 'popbounc'
                result = run_harness(out, game, FIRST_ENTRY + 20, roms=f'{system_only()};{Path(ROMS).resolve()}', watch='122',
                                     inputs=f'{ENTER},{presses(OPEN)},100:b:3,110:b:3,120:a:3' if stick else '',
                                     extra=('--peek-at', f'80:{lines:X}:1,{FIRST_ENTRY - 1}:10FD84:16'))
                peeks = [bytes.fromhex(''.join(line.split()[2:])) for line in (out / 'peekat.txt').read_text().splitlines()]
                self.assertEqual(result['watch'][0], (FIRST_ENTRY, 0x122, 0))
                self.assertEqual(peeks[1], block, 'the block just before request 0')
                if not stick:
                    continue
                shown = peeks[0][0]
                self.assertGreater(shown, 0)
                if count is not None:
                    self.assertEqual(shown, count)

    def test_lresort(self):
        """T-05-7, the game: its Europe layout lies right after the header. The first simple setting one choice down, the rest its defaults."""
        blocks = json.loads((ROOT / 'spec/observations/settings-blocks.json').read_text(encoding='utf-8'))
        wanted = bytearray.fromhex(blocks['lresort']['euro'])
        self.assertEqual((wanted[4], wanted[6]), (3, 2), 'a count, then a setting with a choice below its default')
        wanted[6] -= 1
        out = Path(tempfile.mkdtemp(prefix='neofree-game-'))
        self.addCleanup(shutil.rmtree, out, True)
        lines = 0x100000 + menu_symbol('V_LINES')
        result = run_harness(out, 'lresort', FIRST_ENTRY + 20, roms=f'{system_only()};{Path(ROMS).resolve()}', watch='122',
                             inputs=f'{ENTER},{presses(OPEN + " down left b b a")}', extra=('--peek-at', f'76:{lines:X}:1,{FIRST_ENTRY - 1}:10FD84:16'))
        peeks = [bytes.fromhex(''.join(line.split()[2:])) for line in (out / 'peekat.txt').read_text().splitlines()]
        self.assertEqual(result['watch'][0], (FIRST_ENTRY, 0x122, 0))
        self.assertGreaterEqual(peeks[0][0], 4, 'the settings listed')
        self.assertEqual(peeks[1], bytes(wanted))

    def test_a_game_that_restarts(self):
        """T-02-9 (`spec-features-v1.20`): mslug3 restarts the machine in its first request 0. The menu, opened by DIP switch 1 or by the test switch, both still
        on during the restart, does not open again: the game comes back with the region and the setting just chosen. At the next power-on it opens."""
        blocks = json.loads((ROOT / 'spec/observations/settings-blocks.json').read_text(encoding='utf-8'))
        wanted = bytearray.fromhex(blocks['mslug3']['us'])
        self.assertGreater(wanted[6], 0)
        wanted[6] -= 1
        # the region's screen, one to the left: the USA; the next line, the settings: the second one, a choice down; back, the first line, the game
        keys = presses('down a left b down a down left b b a')
        roms = f'{system_only()};{Path(ROMS).resolve()}'
        for name, inputs, extra in (('DIP switch 1', keys, ('--dips', '1')), ('the test switch', f'0:test:{FIRST_ENTRY + 60},{keys}', ())):
            with self.subTest(name):
                out = Path(tempfile.mkdtemp(prefix='neofree-game-'))
                self.addCleanup(shutil.rmtree, out, True)
                result = run_harness(out, 'mslug3', FIRST_ENTRY + 40, roms=roms, watch='C10000', inputs=inputs,
                                     extra=(*extra, '--entry-log', '122', '--entry-cells', '10FDAE:1,10FD82:2,10FD84:16', '--log-from', str(FIRST_ENTRY - 1)))
                reset, = resets(out)
                self.assertEqual(len(result['watch']), 2, 'the menu module, once in each boot')
                entries = [(int(line.split()[0]), [part.partition('=')[2] for part in line.split()[2:]]) for line in (out / 'entries.txt').read_text().splitlines()]
                before, = (cells for frame, cells in entries if frame < reset)
                frame, cells = next((frame, cells) for frame, cells in entries if frame > reset)
                self.assertEqual((before[0], cells[0]), ('00', '02'), 'the requests')
                self.assertAlmostEqual(frame - reset, RESTARTED, delta=ABOUT)
                self.assertEqual((before[1:], cells[1:]), (['8001', wanted.hex().upper()],) * 2)
                if extra:
                    again = run_harness(out, 'mslug3', 60, roms=roms, vram=FIX_MAP, extra=extra, keep_home=True)
                    shown = Screen(again['vram'][0x7000])
                    self.assertIn('Start the game', shown.text())
                    self.assertIn('Plays USA, arcade', shown.text())


if __name__ == '__main__':
    unittest.main()
