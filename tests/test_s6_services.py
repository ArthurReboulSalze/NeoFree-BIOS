"""Spec v2 services checked with our authored test cartridge (no game needed): what the panel of S6 brought beyond v1.

* The soft-DIP block (spec v1/10; where a layout may lie: v2/00, Q-008, spec-v5.25): built from the cartridge's layout for the region when its pointer
  lies in one of the two program areas; zero otherwise (T-Q8-1 and T-Q8-2; T-Q8-3, on the games: tests/test_s10_settings.py).
* The system ROM's eye-catcher (spec v2/10, v2/12 §2, v3.1), for a cartridge whose header byte $114 is 0, in the build with the reference's timing
  (`observed`, spec v5/50 §4; the ROM we ship has none: tests/test_s10_short_start.py): request 2 470 frames after request 0,
  a blank screen meanwhile with BIOS_SYSTEM_MODE and BIOS_SYSRET_STATUS at $01 and BIOS_FRAME_SKIP counting down from 10; a coin: a credit,
  request 3 three frames after the coin, and once the frames after the entry have run out the game's COIN_SOUND, then the demo end
  (DEMO_END and request 3 again) unless the game has set BIOS_TITLE_MODE (v2/12 §3).
* The games' RAM (v2/12 §8): nothing of ours is written there after init.
* HOW_TO_PLAY (v2/12 §6): our screen over the whole fix map and BIOS_SYSTEM_MODE with bit 7 clear meanwhile; the end two frames after a press
  of A (or D, our design), or after 980 frames; then the fix map all $0020, BIOS_SYSTEM_MODE given back, every register kept.

Skipped when NEO_OPEN_BIOS_MAME is not set. MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import shutil
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, built_cart_variant, run_harness
from test_s10_coins import in_region

CART = 'puzzledp'                               # MAME's set name for our test cartridge (spec v0/05)


@functools.cache
def run(name: str, frames: int, variant: str, peek: str = '', vram: str = '', watch: str = '', inputs: str = '', snap: str = '',
        extra: tuple[str, ...] = ()) -> dict:
    """One harness run of a variant of the test cartridge, cached for the test run (`extra`: more options of the harness). On the `observed` build: the
    frames of these pages (280, 241) and the eye-catcher phase are the reference's (spec v5/50 §2a and §4)."""
    out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-s6-{name.replace(":", "_").replace(",", "_")}-'))
    unittest.addModuleCleanup(shutil.rmtree, out, True)
    result = run_harness(out, CART, frames, peek=peek, vram=vram, watch=watch, inputs=inputs, snap=snap, roms=built_cart_variant(variant, 'observed'), extra=extra)
    return {**result, 'out': out}


def fix_rom_switches(result: dict) -> list[tuple[int, str]]:
    """The fix and Z80 ROM switches of a run made with --z80log: (frame, 'BRDFIX' or 'CRTFIX')."""
    lines = (result['out'] / 'z80.txt').read_text().split('\n')
    return [(int(f), what) for f, what in (line.split()[:2] for line in lines if line.strip()) if what in ('BRDFIX', 'CRTFIX')]


@unittest.skipUnless(MAME, NO_MAME)
class SoftDipBlock(unittest.TestCase):
    """The block `$10FD84-$10FD93` just before request 0 (frame 279): our ROM fills it at init, before any code of the cartridge runs."""

    def test_a_layout_in_the_fixed_program_rom(self):
        block = run('dip', 279, 'SOFT_DIP_TEST', peek='10FD84:16')['peek'][0x10FD84]
        self.assertEqual(block.hex(' ').upper(), 'FF FF 12 34 05 FF 00 01 02 03 04 05 06 07 08 09',
                         'the six special bytes as they are, then the upper nibble of each simple byte')

    def test_a_pointer_outside_both_program_areas(self):
        block = run('dip-outside', 279, 'SOFT_DIP_OUTSIDE_TEST', peek='10FD84:16')['peek'][0x10FD84]
        self.assertEqual(block, bytes(16), 'a pointer to the vectors: the block stays zero (spec v2/00, Q-008)')

    def in_the_three_regions(self, variant: str, poke: str = '') -> list[str]:
        """The block just before request 0 in Japan, the USA and Europe, on the ROM we ship with the menu's stand-in."""
        blocks = []
        for region in range(3):
            out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s6-regions-'))
            self.addCleanup(shutil.rmtree, out, True)
            peek = run_harness(out, CART, 299, peek='10FD83:17', roms=in_region(region, variant), extra=('--poke-at', poke) if poke else ())['peek'][0x10FD83]
            self.assertEqual(peek[0], region)
            blocks.append(peek[1:].hex(' ').upper())
        return blocks

    def test_t_q8_1_where_a_layout_may_lie(self):
        """Right after the header ($000186), at $000200, in the banked area ($27F000)."""
        self.assertEqual(self.in_the_three_regions('SOFT_DIP_LOW_TEST'), ['01 23 45 67 89 AB 0A 0B 0C 0D 0E 0F 00 01 02 03',
                                                                          'CD EF 02 46 8A CE 09 08 07 06 05 04 03 02 01 00',
                                                                          '13 57 9B DF 24 68 01 02 03 04 05 06 07 08 09 0A'])

    def test_t_q8_2_pointers_that_give_nothing(self):
        """None, $00013E, one to the vectors; $100000 (the work RAM behind it filled by the test), $300000. An odd one gives its block, as any other."""
        zeros = bytes(16).hex(' ')
        self.assertEqual(self.in_the_three_regions('SOFT_DIP_OUTSIDE_TEST'), [zeros] * 3)
        self.assertEqual(self.in_the_three_regions('SOFT_DIP_ODD_TEST', ','.join(f'{frame}:{0x100010 + i:X}:5A' for frame in range(1, 13) for i in range(16))),
                         ['FE DC BA 98 76 54 03 04 05 06 07 08 09 0A 0B 0C', zeros, zeros])


def text_cells(words: list[int]) -> dict[tuple[int, int], str]:
    """The cells of a fix map that hold a printable character in palette 0, as {(x, y): char}."""
    return {(x, y): chr(words[x * 32 + y]) for x in range(40) for y in range(32) if 0x21 <= words[x * 32 + y] <= 0x7E}


@unittest.skipUnless(MAME, NO_MAME)
class EyeCatcher(unittest.TestCase):
    """A variant of the test cartridge with $114 = 0: request 0 returns at once; requests 2 and 3 run like a game (SYSTEM_IO each frame).
    On the `observed` build (spec v5/50 §4)."""

    WATCH = '000122,000128,00012E,000134'
    PEEK = '10FD80:2,10FDAE:2,D00034:1,10FDDA:2,10FEE1:1,100140:3'

    def no_input(self, frame: int) -> dict:
        return run(f'eye-{frame}', frame, 'EYECATCH_TEST', peek=self.PEEK, vram='7000:1280', watch=self.WATCH)

    def coin(self, frame: int, variant: str = 'EYECATCH_TEST') -> dict:
        return run(f'eye-coin-{frame}-{variant}', frame, variant, peek=self.PEEK, vram='7000:1280', watch=self.WATCH, inputs='600:coin:6')

    def test_request_2_comes_470_frames_after_request_0(self):
        entries = [(f, a, r) for f, a, r in self.no_input(800)['watch']]
        self.assertEqual([(a, r) for _, a, r in entries], [(0x122, 0), (0x122, 2)], entries)
        self.assertEqual(entries[0][0], 280)
        self.assertTrue(740 <= entries[1][0] <= 760, f'request 2 at frame {entries[1][0]}: 280 + 470, tolerance 10')

    def test_meanwhile_a_blank_screen_and_the_variables(self):
        """Our screen is blank: the cartridge's fix stays selected while the game's sound program runs (spec v3.1, v3/21)."""
        result = self.no_input(400)
        self.assertEqual(result['peek'][0x10FD80].hex(' '), '01 01', 'BIOS_SYSTEM_MODE, BIOS_SYSRET_STATUS (the signatures; Q-015)')
        self.assertEqual(result['peek'][0x10FDAE].hex(' '), '00 00', 'as request 0 left them: S3\'s cells are for request 2 (v3/21 rule 3)')
        self.assertEqual(text_cells(result['vram'][0x7000]), {})

    def test_the_frame_skip_counts_down_from_10_during_the_phase(self):
        self.assertTrue(1 <= self.no_input(285)['peek'][0x10FEE1][0] <= 9)
        self.assertEqual(self.no_input(300)['peek'][0x10FEE1], b'\x00')

    def test_the_game_finds_no_text_of_ours(self):
        self.assertEqual(text_cells(self.no_input(800)['vram'][0x7000]), {}, 'the fix map is blank when request 2 runs')

    def test_a_coin_gives_a_credit_and_request_3_three_frames_later(self):
        result = self.coin(610)
        users = [(f, r) for f, a, r in result['watch'] if a == 0x122]
        self.assertEqual(users, [(280, 0), (603, 3)], 'request 3 three frames after the coin (spec v2/10 step 3), no request 2')
        self.assertEqual(result['peek'][0xD00034], b'\x01', 'one credit')
        self.assertEqual(result['peek'][0x10FDDA].hex(' '), '30 3b', 'the auto-start timer loaded, not yet counting (as the signatures at 610)')
        self.assertEqual(text_cells(result['vram'][0x7000]), {}, 'no text of ours left')

    def test_then_coin_sound_and_the_demo_end(self):
        """BIOS_TITLE_MODE left at 0 (as bstars and viewpoin): at 613 COIN_SOUND, DEMO_END, request 3 again two frames later."""
        result = self.coin(640)
        entries = result['watch'][1:]
        self.assertEqual([(a, r) for _, a, r in entries], [(0x122, 3), (0x134, 3), (0x12E, 3), (0x122, 3)], entries)
        sound, demo_end, again = entries[1][0], entries[2][0], entries[3][0]
        self.assertEqual(sound, 613, 'COIN_SOUND at the tenth call after the entry of 603, as the reference (spec v2.4)')
        self.assertEqual(demo_end, sound, 'in the same call')
        self.assertEqual(again - demo_end, 2, 'request 3 again two whole vertical blanks later (the reference: 613, 615)')
        self.assertEqual(result['peek'][0x100140].hex(' '), '02 06 ff', 'what DEMO_END sees: $10FD80, $10FD81, $10FEE1 (v2/12 §3 step 5)')

    def test_a_coin_in_the_frames_after_an_entry(self):
        """A second coin at 620, in the frames after the entry of 615: once they have run out, COIN_SOUND and DEMO_END (§3 step 1).
        Our ROM wrote BIOS_TITLE_MODE = 1 at the first demo end (§3 step 5): the harness forces it back to 0 at frame 617."""
        entries = run('eye-two-coins', 660, 'EYECATCH_TEST', watch=self.WATCH, inputs='600:coin:6,620:coin:4',
                      extra=('--poke-at', '617:10FEC5:00'))['watch']
        self.assertEqual([(a, r) for _, a, r in entries][4:], [(0x122, 3), (0x134, 3), (0x12E, 3), (0x122, 3)], entries)
        entry, sound, demo_end, again = (f for f, _, _ in entries[4:])
        self.assertEqual((sound - entry, demo_end, again - demo_end), (10, sound, 2), entries)

    def test_late_in_the_blank_request_3_still_two_frames_after_demo_end(self):
        """The handler works 1.5 ms before SYSTEM_IO, past the bottom border: the entry still DEMO_END's frame + 2 (spec v2.4)."""
        entries = run('eye-late', 640, 'EYECATCH_TEST+LATE_IO_TEST', watch=self.WATCH, inputs='600:coin:6')['watch'][1:]
        self.assertEqual([(a, r) for _, a, r in entries], [(0x122, 3), (0x134, 3), (0x12E, 3), (0x122, 3)], entries)
        self.assertEqual(entries[3][0] - entries[2][0], 2, entries)

    def test_the_title_mode_put_back_to_0_ends_the_demo_again(self):
        """v5/60 §5: BIOS_TITLE_MODE forced back to 0 at 630, a credit there: DEMO_END in that call, no coin needed."""
        entries = run('eye-title-again', 640, 'EYECATCH_TEST', watch=self.WATCH, inputs='600:coin:6', extra=('--poke-at', '630:10FEC5:00'))['watch']
        self.assertEqual(entries[5:], [(630, 0x12E, 3), (632, 0x122, 3)], entries)

    def test_no_demo_end_once_the_credit_is_taken(self):
        """v5/60 §5: a Start at 700 takes the credit (the cartridge set BIOS_TITLE_MODE at 603); BIOS_TITLE_MODE forced to 0 at 720: no DEMO_END.
        Without the Start, a DEMO_END follows the poke."""
        variant = 'EYECATCH_TEST+TITLE_MODE_TEST'
        started = run('eye-start-clears', 760, variant, watch=self.WATCH, inputs='600:coin:6,700:start:6',
                      extra=('--poke-at', '720:10FEC5:00'))['watch']
        self.assertNotIn(0x12E, [a for _, a, _ in started], started)
        control = run('eye-start-control', 760, variant, watch=self.WATCH, inputs='600:coin:6',
                      extra=('--poke-at', '720:10FEC5:00'))['watch']
        self.assertIn((720, 0x12E, 3), control, control)

    def test_a_demo_end_sets_the_title_mode(self):
        """§3 step 5 (spec v2.4): BIOS_TITLE_MODE = 1 from our DEMO_END on, so a second coin gives COIN_SOUND only."""
        result = run('eye-title-written', 660, 'EYECATCH_TEST', peek='10FEC5:1', watch=self.WATCH, inputs='600:coin:6,620:coin:4')
        self.assertEqual(result['peek'][0x10FEC5], b'\x01')
        self.assertEqual([(a, r) for _, a, r in result['watch']][4:], [(0x122, 3), (0x134, 3)], result['watch'])

    def test_the_title_mode_keeps_the_game_in_request_2_until_it_reads_0(self):
        """BIOS_TITLE_MODE = 1 from the request-2 entry: a coin at 780 gives COIN_SOUND only; the cell forced to 0 at the end of frame 800
        (a poke of the harness), DEMO_END in the next call (v5/60 §5)."""
        entries = run('eye-title-2', 840, 'EYECATCH_TEST+TITLE_MODE_TEST', watch=self.WATCH, inputs='780:coin:6',
                      extra=('--poke-at', '800:10FEC5:00'))['watch']
        self.assertEqual([(a, r) for _, a, r in entries], [(0x122, 0), (0x122, 2), (0x134, 2), (0x12E, 2), (0x122, 3)], entries)
        sound, demo_end, again = (f for f, _, _ in entries[2:])
        self.assertTrue(780 <= sound <= 782, entries)
        self.assertEqual(demo_end, 800, 'the first call after the poke (the harness logs it at 800: the call of that frame\'s blank)')
        self.assertEqual(again - demo_end, 2, entries)

    def test_with_the_title_mode_set_coin_sound_only(self):
        """The cartridge writes BIOS_TITLE_MODE = 1 as it enters request 3, as the newer games: no demo end (v2/12 §3 step 6)."""
        entries = self.coin(700, 'EYECATCH_TEST+TITLE_MODE_TEST')['watch'][1:]
        self.assertEqual([(a, r) for _, a, r in entries], [(0x122, 3), (0x134, 3)], entries)
        self.assertEqual(entries[1][0], 613, 'COIN_SOUND at the tenth call after the entry of 603')


@unittest.skipUnless(MAME, NO_MAME)
class TheGamesRam(unittest.TestCase):
    """v2/12 §8: after init, our ROM writes nothing in the RAM games use, `$10F300-$10F627` and `$10FC00-$10FCFF` (a write log of the
    harness from frame 5: init's clear of the whole work RAM comes before it). The eye-catcher variant, two coins and a Start."""

    def test_no_write_of_ours_after_init(self):
        result = run('games-ram', 760, 'EYECATCH_TEST', inputs='600:coin:6,640:coin:6,700:start:6',
                     extra=('--write-log', '10F300:808,10FC00:256,10FD80:1', '--log-from', '5'))
        ours = [line.split() for line in (result['out'] / 'entries.txt').read_text().splitlines() if line.split()[1:3] == ['W', 'r']]
        self.assertTrue([w for w in ours if w[3] == '10FD80'], 'the control: our writes of $10FD80 are in the log')
        self.assertEqual([w for w in ours if w[3] != '10FD80'], [])


@unittest.skipUnless(MAME, NO_MAME)
class HowToPlay(unittest.TestCase):
    """A variant of the test cartridge calls HOW_TO_PLAY at request 0 (entered at frame 280) with known registers, then returns."""

    PEEK = '100110:1,100120:60,10FD80:1'

    def at(self, frame: int, inputs: str = '') -> dict:
        return run(f'htp-{frame}-{inputs}', frame, 'HOW_TO_PLAY_TEST', peek=self.PEEK, vram='7000:1280', inputs=inputs, extra=('--z80log',))

    def assert_returned(self, result: dict):
        self.assertEqual(result['peek'][0x100110], b'\x02', 'returned')
        self.assertEqual(set(result['vram'][0x7000]), {0x0020}, 'the fix map all $0020')
        self.assertEqual(result['peek'][0x10FD80], b'\x82', 'BIOS_SYSTEM_MODE = $82 at the return (v2/12 §6 step 4; called here with $80)')

    def test_our_screen_over_the_whole_fix_map_meanwhile(self):
        result = self.at(360)
        self.assertEqual(result['peek'][0x100110], b'\x01', 'inside the call')
        self.assertEqual(result['peek'][0x10FD80], b'\x00', '$80 at request 0, bit 7 cleared by the call')
        words = result['vram'][0x7000]
        self.assertEqual(len(words), 1280)
        self.assertFalse({0x0020, 0x00FF, 0x0320} & set(words), 'no word of an empty map')
        self.assertTrue(all(0x20 <= w & 0xFFF <= 0x7E for w in words), 'tiles $20-$7E only')
        self.assertEqual(''.join(chr(words[x * 32 + 4] & 0xFF) for x in range(14, 25)), 'HOW TO PLAY')

    def test_the_boards_fix_rom_meanwhile(self):
        self.assertEqual(fix_rom_switches(self.at(360))[-1], (281, 'BRDFIX'), 'the frame after the call (request 0 at 280; v3/21 S7)')

    def test_a_press_of_a_ends_it_two_frames_later(self):
        """As the reference: A pressed at 900, the cartridge's ROM again at 902 (probes-v2.2 §3)."""
        result = self.at(406, '400:a:6')
        self.assertEqual(fix_rom_switches(result)[-1], (402, 'CRTFIX'))
        self.assert_returned(result)

    def test_a_coin_during_the_screen_is_counted_and_calls_nothing(self):
        """The variant's handler jumps to SYSTEM_INT1 while bit 7 is clear: the coin gives a credit, no COIN_SOUND (§6 step 4)."""
        result = run('htp-coin', 360, 'HOW_TO_PLAY_TEST', peek='100110:1,D00034:1', watch='000134,00012E,000128', inputs='320:coin:6')
        self.assertEqual(result['peek'][0x100110], b'\x01', 'still inside')
        self.assertEqual(result['peek'][0xD00034], b'\x01', 'one credit')
        self.assertEqual(result['watch'], [], 'no slot entered')

    def test_system_int1_leaves_the_message_buffer_alone_meanwhile(self):
        """An entry waits in the message buffer during the call: SYSTEM_INT1 does not draw it over our screen (v3/23 §4, v3.4)."""
        words = run('htp-mess', 360, 'HOW_TO_PLAY_TEST+HTP_MESS_TEST', vram='7000:1280')['vram'][0x7000]
        self.assertNotEqual(words[0xA4], 0x1234, 'the cell $70A4 keeps our screen')
        self.assertNotIn(0x1234, words)

    def test_either_player_ends_it(self):
        """§6 step 3 (spec-v5.19): A, B, C, D and Start of both players, as A of player 1; not the stick, nor a button held since before the call."""
        for button in ('b', 'c', 'start', 'p2a', 'p2b', 'p2c', 'p2d', 'start2'):
            with self.subTest(button):
                self.assertEqual(fix_rom_switches(self.at(406, f'400:{button}:6'))[-1], (402, 'CRTFIX'))
        for inputs in ('400:p2up:6,400:up:6', '250:p2a:170'):
            with self.subTest(inputs):
                self.assertEqual(fix_rom_switches(self.at(410, inputs))[-1], (281, 'BRDFIX'), 'still the screen')

    def test_d_ends_it_too(self):
        result = self.at(406, '400:d:6')
        self.assertEqual(fix_rom_switches(result)[-1], (402, 'CRTFIX'))
        self.assert_returned(result)

    def test_with_no_press_it_lasts_982_frames(self):
        result = self.at(1267)
        self.assertEqual(fix_rom_switches(result)[-2:], [(281, 'BRDFIX'), (1262, 'CRTFIX')], 'called at 280, back 982 frames later (v3.2)')
        self.assert_returned(result)

    def test_every_register_is_kept(self):
        saved = self.at(406, '400:a:6')['peek'][0x100120]
        expected = b''.join(bytes([v] * 4) for v in (0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6))
        self.assertEqual(saved.hex(' '), expected.hex(' '))


if __name__ == '__main__':
    unittest.main()
