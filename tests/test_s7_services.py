"""Spec v3 services checked with our authored test cartridge (no game needed), wave 3 (S7).

* Request 0 once per game (spec v3/20 §2): a cartridge gets it on a fresh machine, not on a later boot of the same machine, nor after a watchdog
  reset in request 0; a cartridge with NGH number 0 gets it at every boot.
* Backup RAM after a fresh boot (§1, §3): zero in `$D00000-$D0041F` but the four letters of `$D00010`, `$D00047 = $02` and `$D00058`.
* The game's own block (§3): copied when request 0 returns, given back at the first entry of a later boot.
* READ_CALENDAR (spec v3/22): the chip's date and time, BCD, against the host's clock.
* CARD with no card, CARD_ERROR, CREDIT_DOWN, MESS_OUT (spec v3/23).
* The sound handshake (spec v3/21): the commands our ROM writes to REG_SOUND and the ROM switches, at the frames of the reference's table, and
  the board's program answering $01 (the test cartridge's M1 is our board program, so it answers as a game's program would).

A later boot runs the harness again in the same folder with the machine kept (`run_harness(..., keep_home=True)`). Skipped when
NEO_OPEN_BIOS_MAME is not set. MIT licence, see ../LICENSE."""
from __future__ import annotations

import datetime
import functools
import shutil
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, ROOT, built, built_mame, run_harness, symbol
from s2_util import built_cart_variant as any_cart_variant

import build as build_tool
from asmz80 import AsmZ80

#: The frames of these pages (280, 241) are the reference's: these tests run on the `observed` build, which keeps them (spec v5/50 §2a and §4).
built_cart_variant = functools.partial(any_cart_variant, start='observed')

CART = 'puzzledp'                               # MAME's set name for our test cartridge (spec v0/05)


@functools.cache
def boots(variant: str, frames: int, peek: str = '') -> tuple[dict, dict, Path]:
    """Two runs of a variant of the test cartridge on one machine: a fresh boot, then a later boot. Cached for the test run."""
    out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-s7-{variant.lower().replace("+", "-") or "plain"}-'))
    unittest.addModuleCleanup(shutil.rmtree, out, True)
    roms = built_cart_variant(variant) if variant else built_mame('observed')
    first = run_harness(out, CART, frames, peek=peek, watch='000122', roms=roms)
    second = run_harness(out, CART, frames, peek=peek, watch='000122', roms=roms, keep_home=True)
    return first, second, out


def users(result: dict) -> list[tuple[int, int]]:
    return [(frame, request) for frame, address, request in result['watch'] if address == 0x122]


@unittest.skipUnless(MAME, NO_MAME)
class RequestZeroOnce(unittest.TestCase):
    def test_a_fresh_boot_then_a_later_one(self):
        first, second, _ = boots('', 300)
        self.assertEqual(users(first), [(280, 0), (282, 2)])
        self.assertEqual(users(second), [(241, 2)], 'no request 0 on a later boot: request 2 at frame 241')

    def test_ngh_0_gets_request_0_at_every_boot(self):
        first, second, _ = boots('NGH_ZERO_TEST', 300)            # (its request 2 returns at once: request 2 again every 4 frames, v5/40 §3)
        self.assertEqual(users(first)[:2], [(280, 0), (282, 2)])
        self.assertEqual(users(second)[:2], [(241, 0), (243, 2)], 'request 0 again, at 241: backup RAM is valid (v3/20 §2, v3.5)')

    def test_a_game_that_writes_its_slot_then_restarts(self):
        """Request 0 writes 4 KiB at $D00320 (as blazstar), then starves the watchdog: still no second request 0 after the reset."""
        first, _, _ = boots('SLOT_WRITE_TEST+WATCHDOG_TEST', 700)
        self.assertEqual([request for _, request in users(first)], [0, 2], users(first))

    def test_a_watchdog_reset_in_request_0_does_not_give_it_again(self):
        first, _, out = boots('WATCHDOG_TEST', 700)
        entries = users(first)
        self.assertEqual(entries[0], (280, 0))
        self.assertEqual(len(entries), 2, entries)
        frame, request = entries[1]
        self.assertEqual(request, 2, 'after the reset: request 2, as on a later boot')
        self.assertTrue(500 <= frame <= 560, f'request 2 at {frame}: about 241 frames after the reset')


class RecordsLayout(unittest.TestCase):
    """Our records lie in the core's part of backup RAM, past what games write (spec v3/20 §1; Q-019), below the menu's block."""

    def test_the_layout(self):
        start, end = symbol('BRAM_OURS'), symbol('BRAM_OURS_END')
        self.assertGreaterEqual(start, 0xD02320, 'out of $D00000-$D0231F, which games write (spec v3/20 §1, v3.2)')
        self.assertEqual(symbol('BRAM_GAME_DATA'), 0xD00320, "the block's copy at the slot's data area")
        self.assertLessEqual(end, symbol('BRAM_MENU'))


@unittest.skipUnless(MAME, NO_MAME)
class BackupRamCells(unittest.TestCase):
    def test_after_a_fresh_boot(self):
        first, second, _ = boots('', 300, peek='D00000:1056')
        for run, name in ((first, 'fresh'), (second, 'later')):
            with self.subTest(boot=name):
                cells = bytearray(run['peek'][0xD00000])
                self.assertEqual(cells[0x10:0x14], b'BACK', '$D00010: the letters that two games look for (spec-v5.38)')
                self.assertEqual(cells[0x47], 0x02, '$D00047: two slots')
                self.assertEqual(cells[0x58], 0xFF, '$D00058: $FF for a cartridge with $114 = 1')
                self.assertEqual(cells[0x124:0x148].hex(' '), ('ff fe 00 00 ' + '00 00 ff ff ' * 8).strip(),
                                 'the running game, its place 0, the eight entries (v3/20 §1, v3.5: written when request 0 returns)')
                cells[0x47] = cells[0x58] = 0
                cells[0x10:0x14] = bytes(4)
                cells[0x124:0x148] = bytes(0x24)
                self.assertEqual(bytes(cells), bytes(0x420), 'everything else of $D00000-$D0041F zero')


@unittest.skipUnless(MAME, NO_MAME)
class GamesBlock(unittest.TestCase):
    def test_given_back_at_the_first_entry_of_a_later_boot(self):
        first, second, _ = boots('BLOCK_TEST', 300, peek='100180:16,D00320:16')
        pattern = bytes(range(1, 17))
        self.assertEqual(first['peek'][0x100180], pattern, 'fresh boot: request 2 finds what request 0 wrote')
        self.assertEqual(first['peek'][0xD00320], pattern, "the copy in the slot's data area (spec v3/20 §3, v3.2)")
        self.assertEqual(users(second), [(241, 2)])
        self.assertEqual(second['peek'][0x100180], pattern, 'later boot: the copy of request 0, not the $EE of request 2')


def z80_events(out: Path) -> list[tuple[int, str, str]]:
    """The lines of z80.txt (harness --z80log): (frame, event, value)."""
    events = []
    for line in (out / 'z80.txt').read_text().split('\n'):
        if line.strip():
            frame, event, *value = line.split()
            events.append((int(frame), event, value[0] if value else ''))
    return events


def commands(events: list) -> list[tuple[int, str]]:
    """The core's writes to REG_SOUND (class r), with their frames; not the menu's own commands to the board's program, $20-$3F, which its opening
    sends before F - 4 (spec/features/01 §5)."""
    return [(frame, value) for frame, event, value in events if event == 'snd-r' and not 0x20 <= int(value, 16) <= 0x3F]


@functools.cache
def z80_run(variant: str, frames: int, inputs: str = '', start: str = 'observed') -> list:
    out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-s7-z80-{variant.lower()}-'))
    unittest.addModuleCleanup(shutil.rmtree, out, True)
    run_harness(out, CART, frames, inputs=inputs, roms=any_cart_variant(variant, start), extra=('--z80log',))
    return z80_events(out)


@unittest.skipUnless(MAME, NO_MAME)
class SoundHandshake(unittest.TestCase):
    def test_boot_request_0_eyecatcher_coin_and_demo_end(self):
        """S1 at F - 4 (276), S2 at F - 1 (279), S3 the frame after request 0 returns (281; a block of none), S4 seven frames after S3,
        S5 one frame before request 3 (602 for 603), S6 one frame after DEMO_END (614 between 613 and 615). The `observed` build (v5/50 §4)."""
        events = z80_run('EYECATCH_TEST', 640, '600:coin:6', 'observed')
        self.assertEqual(commands(events), [(276, '01'), (279, '03'), (281, '01'), (281, '03'), (281, '03'), (288, '02'), (602, '03'),
                                            (614, '03')])
        board = [f for f, e, _ in events if e == 'BRDFIX']
        self.assertEqual(board[0], 0, "the board's ROMs at power-on")
        self.assertEqual([f for f in board if f >= 276], [],
                         "none from F - 4 (S1) on, while the game's program runs (spec v3.1); a second write before S1, by the video pass after "
                         "a MENU_BOOT that used the picture, selects what is selected (spec/features/01 §3 step 2, Q-048, C6)")
        self.assertIn((276, 'w0C', '01'), events, "the board's program answers S1's $01")
        self.assertIn((281, 'w0C', '01'), events, "and S3's (here the same program, the test cartridge's M1)")

    def test_how_to_play(self):
        """S7: $01 in the frame of the call, then the board's ROMs and $03; rule 5: $01 the frame before the return, then the cartridge's
        ROMs and $03."""
        pressed = commands(z80_run('HOW_TO_PLAY_TEST', 406, '400:a:6'))
        self.assertEqual(pressed[-2:], [(401, '01'), (402, '03')], 'after a press: $01 the next frame, the switch the frame after (rule 5)')
        events = z80_run('HOW_TO_PLAY_TEST', 1267)
        self.assertEqual(commands(events)[2:], [(280, '01'), (281, '03'), (1261, '01'), (1262, '03')])
        switches = [(f, e) for f, e, _ in events if e in ('BRDFIX', 'CRTFIX') and f >= 280]
        self.assertEqual(switches[-2:], [(281, 'BRDFIX'), (1262, 'CRTFIX')])

    def test_the_eyecatchers_music_on_a_later_boot(self):
        """Rule 4 for $114 = 0: S4 seven frames after S1 (237): 244. The `observed` build (v5/50 §4)."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-z80-later-eye-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        roms = built_cart_variant('EYECATCH_TEST')
        run_harness(out, CART, 300, roms=roms)
        run_harness(out, CART, 300, roms=roms, keep_home=True, extra=('--z80log',))
        self.assertEqual(commands(z80_events(out))[:4], [(237, '01'), (239, '03'), (240, '03'), (244, '02')])

    def test_our_exception_screen_switches_the_z80_back(self):
        """Rule 7 (v3.4): the test cartridge's exception at request 0: $01, the board's ROMs, $03, then our screen."""
        events = z80_run('EXCEPTION_TEST', 300)
        self.assertEqual([c for c in commands(events) if c[0] >= 280], [(280, '01'), (280, '03')])
        self.assertEqual([(f, e) for f, e, _ in events if e == 'BRDFIX'][-1], (280, 'BRDFIX'))

    def test_how_to_play_called_in_the_bottom_border(self):
        """Rule 8: called inside the border, S7's switch still in the next frame and the return 982 frames after the call."""
        events = z80_run('HOW_TO_PLAY_TEST+HTP_BORDER_TEST', 1270)
        calls = [c for c in commands(events) if c[0] >= 280][:4]
        start = calls[0][0]
        self.assertEqual(calls, [(start, '01'), (start + 1, '03'), (start + 981, '01'), (start + 982, '03')])

    def test_a_later_boot(self):
        """Rule 4: S1 at F - 4 (237 for the entry at 241), S2 at F - 2, $03 once more at F - 1; no S3."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-z80-later-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        roms = built_mame('observed')
        run_harness(out, CART, 300, roms=roms)
        result = run_harness(out, CART, 300, watch='000122', roms=roms, keep_home=True, extra=('--z80log',))
        self.assertEqual(users(result), [(241, 2)])
        self.assertEqual(commands(z80_events(out)), [(237, '01'), (239, '03'), (240, '03'), (241, '01'), (241, '03')],
                         "then the test cartridge's request 2 returns: our screen, the Z80 to our program first (rule 7, v3.4)")
        self.assertEqual([(f, e) for f, e, _ in z80_events(out) if e == 'BRDFIX'][-1], (241, 'BRDFIX'))


KNOWN = b''.join(bytes([v] * 4) for v in (0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6))


def board(name: str, runs: tuple[tuple[str, int, str], ...]) -> list[tuple[dict, list[tuple[int, int]], list[int]]]:
    """Runs on one board, the battery-backed RAM kept from run to run, each with its own cartridge (variants of the test cartridge, whose set
    name is always the same): (result, the USER entries, the frames of machine resets) for each (variant, frames, peek)."""
    out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-s7-board-{name}-'))
    unittest.addModuleCleanup(shutil.rmtree, out, True)
    results = []
    for index, (variant, frames, peek) in enumerate(runs):
        roms = built_cart_variant(variant) if variant else built_mame('observed')
        (out / 'resets.txt').unlink(missing_ok=True)
        result = run_harness(out, CART, frames, peek=peek, watch='000122', roms=roms, keep_home=index > 0)
        resets = [int(f) for f in (out / 'resets.txt').read_text().split()] if (out / 'resets.txt').exists() else []
        results.append((result, users(result), resets))
    return results


@unittest.skipUnless(MAME, NO_MAME)
class Places(unittest.TestCase):
    """Spec v3/20 §2-§3 (v3.4): the board's two places; a game seen while it holds one; the block of each in its place's data area."""

    PEEK = '100180:16,D00320:16,D01320:16'

    def test_a_then_b_then_a(self):
        """probes-v3 §14: B gets request 0 and the second place; A comes back with no request 0 and its block."""
        (a1, u1, _), (b, u2, _), (a2, u3, _) = board('aba', (('BLOCK_TEST', 300, self.PEEK), ('BLOCK_TEST+NGH_B_TEST', 300, self.PEEK),
                                                           ('BLOCK_TEST', 300, self.PEEK)))
        a_block, b_block = bytes(range(1, 17)), bytes(range(0x41, 0x51))
        self.assertEqual(u1, [(280, 0), (282, 2)])
        self.assertEqual(u2, [(241, 0), (243, 2)], 'B: request 0, at 241 on a used board (v3.5)')
        self.assertEqual((b['peek'][0xD00320], b['peek'][0xD01320]), (a_block, b_block), "B's block in place 1, A's kept in place 0")
        self.assertEqual(u3, [(241, 2)], 'A: no request 0')
        self.assertEqual(a2['peek'][0x100180], a_block, "A's block given back from place 0")

    def test_a_third_game_takes_the_place_booted_least_recently(self):
        """A, B, A, then C takes B's place (booted less recently than A); B then gets request 0 again and takes A's (A, booted at the
        third run, is now the least recent)."""
        runs = board('abacb', tuple((v, 300, self.PEEK) for v in ('BLOCK_TEST', 'BLOCK_TEST+NGH_B_TEST', 'BLOCK_TEST', 'BLOCK_TEST+NGH_C_TEST',
                                                                    'BLOCK_TEST+NGH_B_TEST')))
        requests = [[request for _, request in entries] for _, entries, _ in runs]
        self.assertEqual(requests, [[0, 2], [0, 2], [2], [0, 2], [0, 2]])
        self.assertEqual(runs[3][0]['peek'][0xD01320], bytes(range(0x61, 0x71)), "C's block where B's was")
        self.assertEqual(runs[4][0]['peek'][0xD00320], bytes(range(0x41, 0x51)), "B's block where A's was")
        self.assertEqual(runs[4][0]['peek'][0xD01320], bytes(range(0x61, 0x71)), "C's kept")

    def test_a_power_off_before_request_0(self):
        """Finding 1 (v3.4): the place is taken in the frame of the request-0 entry; a run stopped at 200 leaves the game unseen."""
        runs = board('poweroff', (('', 200, ''), ('', 300, '')))
        self.assertEqual(runs[0][1], [])
        self.assertEqual(runs[1][1], [(241, 0), (243, 2)], 'request 0, at 241: the board is used')

    def test_a_game_that_writes_its_own_data_booted_second(self):
        """v3/20 §1 (v3.5): the second game learns place 1 from $D00126 and writes $D00230 and $D01320; the cells it read."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-own-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        run_harness(out, CART, 300, roms=built_mame('observed'))
        result = run_harness(out, CART, 300, watch='000122', peek='100350:36', roms=built_cart_variant('NGH_B_TEST+OWN_DATA_TEST'),
                             keep_home=True, extra=('--write-map', 'D00000:D0FFFF'))
        self.assertEqual(users(result)[0], (241, 0))
        cells = result['peek'][0x100350]
        self.assertEqual(cells[:4].hex(' '), 'ff fd 00 01', 'its NGH and its place, 1')
        self.assertEqual(cells[4:36].hex(' '), ('00 00 ff ff ' + '00 01 00 00 ' + '00 00 ff ff ' * 6).strip(), 'the eight entries')
        game = [line.split() for line in (out / 'writemap.txt').read_text().splitlines() if line.startswith('g ')]
        self.assertEqual(sorted(r for _, r in game), ['D00230-D0023F', 'D01320-D0132F'])

    def test_an_ngh_0_cartridge_on_a_full_board_leaves_the_places(self):
        """A and B hold the places; an NGH-0 cartridge gets request 0 and takes none; A and B come back with no request 0."""
        runs = board('ngh0full', tuple((v, 300, '') for v in ('BLOCK_TEST', 'BLOCK_TEST+NGH_B_TEST', 'NGH_ZERO_TEST', 'BLOCK_TEST',
                                                                'BLOCK_TEST+NGH_B_TEST')))
        self.assertEqual([[r for _, r in entries][:2] for _, entries, _ in runs], [[0, 2], [0, 2], [0, 2], [2], [2]])   # (the NGH-0 run: request 2 again, v5/40 §3)

    def test_what_a_restarting_game_wrote_is_given_back_after_the_restart(self):
        """v3/20 §3-§4: request 0 fills the block, writes $AA over the place's data area, and starves the watchdog; after the restart the
        block holds what the data area holds."""
        (result, entries, resets), = board('restartblock', (('BLOCK_TEST+SLOT_WRITE_TEST+WATCHDOG_TEST', 700, '100180:16'),))
        self.assertEqual([r for _, r in entries], [0, 2])
        self.assertEqual(result['peek'][0x100180], bytes([0xAA]) * 16)

    def test_a_block_too_large_is_not_kept(self):
        """The cartridge's block of 4,097 bytes holds 1..16 when request 0 returns: no copy of it in the place's data area."""
        runs = board('big', (('BLOCK_BIG_TEST', 300, 'D00320:16,100200:16'),))
        self.assertEqual(runs[0][0]['peek'][0x100200], bytes(range(1, 17)), 'the control: the block holds data')
        self.assertEqual(runs[0][0]['peek'][0xD00320], bytes(16))

    def test_the_data_area_is_cleared_when_a_new_game_takes_its_place(self):
        """A writes 4 KiB of $AA in place 0; B takes place 1 and is booted again; C, new, takes A's place (booted least recently): cleared."""
        runs = board('clear', (('SLOT_WRITE_TEST', 300, 'D00320:16'), ('NGH_B_TEST', 300, ''), ('NGH_B_TEST', 300, ''),
                               ('NGH_C_TEST', 300, 'D00320:4096')))
        self.assertEqual(runs[0][0]['peek'][0xD00320], bytes([0xAA]) * 16, "the control: A's data")
        self.assertEqual([[r for _, r in entries] for _, entries, _ in runs], [[0, 2], [0, 2], [2], [0, 2]])
        self.assertEqual(runs[3][0]['peek'][0xD00320], bytes(4096), "place 0's data area, cleared for C")

    def test_the_block_back_on_a_later_boot_of_an_eyecatcher_game(self):
        """$114 = 0: the block given back before the request-3 entry after the coin (v3/20 §3; review finding 7)."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-eyeblock-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        roms = built_cart_variant('EYECATCH_TEST+BLOCK_TEST+TITLE_MODE_TEST')     # no pending demo end: one request-3 entry
        first = run_harness(out, CART, 700, peek='100180:16', watch='000122', inputs='600:coin:6', roms=roms)
        second = run_harness(out, CART, 700, peek='100180:16', watch='000122', inputs='600:coin:6', roms=roms, keep_home=True)
        self.assertEqual(first['peek'][0x100180], bytes(range(1, 17)))
        self.assertEqual(users(second), [(603, 3)])
        self.assertEqual(second['peek'][0x100180], bytes(range(1, 17)), 'the copy of request 0, at the first entry of the later boot')

    def test_zeros_before_a_fresh_machines_request_0(self):
        """v3/20 §1 (v3.5, v3.6): the place cells read as zeros in a fresh machine's request 0, as rotd reads them on the reference."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-zeros-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        result = run_harness(out, CART, 300, peek='100350:36', roms=built_cart_variant('OWN_DATA_TEST'))
        self.assertEqual(result['peek'][0x100350], bytes(36))

    def test_the_watchdog_restart_then_request_2_at_reset_plus_241(self):
        (result, entries, resets), = board('reset', (('SLOT_WRITE_TEST+WATCHDOG_TEST', 700, ''),))
        self.assertEqual(len(resets), 1, resets)
        self.assertEqual(entries, [(280, 0), (resets[0] + 241, 2)])


def peek_at(out: Path) -> dict[tuple[int, int], bytes]:
    """The lines of peekat.txt (harness --peek-at): {(frame, address): bytes}."""
    found = {}
    for line in (out / 'peekat.txt').read_text().splitlines():
        frame, address, data = line.split()
        found[(int(frame), int(address, 16))] = bytes.fromhex(data)
    return found


@unittest.skipUnless(MAME, NO_MAME)
class RuleThree(unittest.TestCase):
    """v3/21 rule 3 (v3.3): S3 by the game's block, its cells, and the frame of request 2; v1/11: $10FEE1 = 0 at request 0."""

    def frames(self, variant: str) -> tuple[list, list]:
        out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-s7-rule3-{variant.lower()}-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        result = run_harness(out, CART, 300, watch='000122', roms=built_cart_variant(variant), extra=('--z80log',))
        return [c for c in commands(z80_events(out)) if c[0] >= 280], users(result)

    def test_a_block_of_1_kib(self):
        self.assertEqual(self.frames('BLOCK_1K_TEST'), ([(281, '01'), (281, '03'), (282, '03'), (283, '01'), (283, '03')],
                                                        [(280, 0), (283, 2)]))

    def test_a_block_of_4_kib(self):
        self.assertEqual(self.frames('BLOCK_4K_TEST'), ([(282, '01'), (282, '03'), (283, '03'), (284, '01'), (284, '03')],
                                                        [(280, 0), (284, 2)]))

    def test_the_cells_of_s3s_frame(self):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-s3cells-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        run_harness(out, CART, 300, roms=built_mame('observed'), extra=('--peek-at', '282:10FD80:2,282:10FDAE:2'))
        cells = peek_at(out)                    # a peek at 282 reads the state before that frame's writes: S3's frame, 281
        self.assertEqual((cells[(282, 0x10FD80)].hex(' '), cells[(282, 0x10FDAE)].hex(' ')), ('00 02', '00 01'))

    def test_no_count_of_the_timer_while_a_game_is_played(self):
        """v2/12 §4 (v3.2): BIOS_USER_MODE 2 at the request-3 entry after the eye-catcher's coin: the timer stays $30 $3B."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-mode2-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        result = run_harness(out, CART, 700, peek='10FDDA:2', inputs='600:coin:6', roms=built_cart_variant('EYECATCH_TEST+USERMODE2_TEST'))
        self.assertEqual(result['peek'][0x10FDDA].hex(' '), '30 3b')


@functools.cache
def roms_with_late_m1(variant: str, start: str = 'observed') -> Path:
    """The test cartridge's variant with tests/cart/z80_late.z80 as its M1: a sound program that answers $01 about 1.5 frames late."""
    roms = built() / f'mame-late-{start}-{variant.lower().replace("+", "-")}'
    if not roms.exists():
        shutil.copytree(any_cart_variant(variant, start), roms)
        m1 = build_tool.assemble(AsmZ80, ROOT / 'tests' / 'cart' / 'z80_late.z80', base=0, size=128 * 1024)
        (roms / build_tool.CART_SET / '202-m1.m1').write_bytes(m1)
    return roms


@unittest.skipUnless(MAME, NO_MAME)
class LateReply(unittest.TestCase):
    """v3/21 rule 8 (v3.6): a game's program that answers $01 late; every frame still counted from the step's start."""

    def run_late(self, variant: str, frames: int, inputs: str = '', start: str = 'observed') -> tuple[list, list]:
        out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-s7-late-{variant.lower().replace("+", "-")}-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        result = run_harness(out, CART, frames, watch='000122', inputs=inputs, roms=roms_with_late_m1(variant, start), extra=('--z80log',))
        return commands(z80_events(out)), users(result)

    def test_how_to_play(self):
        """S7's switch at the call + 1 and the return at the call + 982, though the game's program answers $01 late."""
        sent, _ = self.run_late('HOW_TO_PLAY_TEST', 1270)
        self.assertEqual([c for c in sent if c[0] >= 280][:4], [(280, '01'), (281, '03'), (1261, '01'), (1262, '03')])

    def test_s4(self):
        """The eye-catcher's $02 seven frames after S3's $01 (281), though the reply comes later: 288. The `observed` build (v5/50 §4)."""
        sent, _ = self.run_late('EYECATCH_TEST', 300, start='observed')
        self.assertEqual([c for c in sent if c[0] >= 280][0], (281, '01'))
        self.assertIn((288, '02'), sent)


@unittest.skipUnless(MAME, NO_MAME)
class MessOutDetails(unittest.TestCase):
    """v3/23 §4 (v3.4): $07 keeps $06's point; no data point at the start of a call; an unknown command ends the whole buffer; every
    register kept."""

    @classmethod
    def setUpClass(cls):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-mess2-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        cls.result = run_harness(out, CART, 300, peek='100300:68', vram='7000:1280', roms=built_cart_variant('MESS2_TEST'))

    def test_the_words(self):
        words = dict(enumerate(self.result['vram'][0x7000], 0x7000))
        expected = {0x7090: 0x1041, 0x70B0: 0x1042, 0x70D0: 0x1043, 0x70F0: 0x1058, 0x7110: 0x1059, 0x7130: 0x105A, 0x7150: 0x1044,
                    0x7170: 0x1045, 0x7190: 0x1046}
        self.assertEqual({a: w for a, w in words.items() if w != 0x0020}, expected,
                         '$06 writes DEF after the $07; the $06 of the first call writes nothing; the list after the unknown command is not drawn')

    def test_the_registers_and_the_pointer(self):
        record = self.result['peek'][0x100300]
        self.assertEqual(record[:60], KNOWN)
        self.assertEqual(record[64:68].hex(), '0010ff00')

    def test_nothing_to_the_video_chip_on_an_empty_buffer(self):
        """v3/23 §4 (v3.6): the cartridge sets the auto-increment $20, calls MESS_OUT with an empty buffer, then writes two words."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-mess3-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        vram = run_harness(out, CART, 300, vram='7200:33', roms=built_cart_variant('MESS3_TEST'))['vram'][0x7200]
        self.assertEqual((vram[0], vram[1], vram[32]), (0x1111, 0x0020, 0x2222), 'the second word $20 after the first')

    def test_the_auto_increment_is_1_at_the_start_of_a_call(self):
        """The cartridge sets $20 again, then calls MESS_OUT with a list that has no $02: its two words at $7300 and $7301 (v3.4)."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-mess3b-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        vram = run_harness(out, CART, 300, vram='7300:2', roms=built_cart_variant('MESS3_TEST'))['vram'][0x7300]
        self.assertEqual(vram, [0xAAAA, 0xBBBB])


def bcd(value: int) -> int:
    return (value >> 4) * 10 + (value & 15)


@unittest.skipUnless(MAME, NO_MAME)
class ReadCalendar(unittest.TestCase):
    """T-22-1 (spec v3/22): the test cartridge calls READ_CALENDAR at request 0; the seven cells against the host's clock (MAME's chip
    starts from it), every register kept."""

    def test_the_date_and_the_time(self):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-calendar-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        before = datetime.datetime.now()
        result = run_harness(out, CART, 300, peek='100190:8,1001A0:60', roms=built_cart_variant('CALENDAR_TEST'))
        after = datetime.datetime.now()
        year, month, day, weekday, hour, minute, second = result['peek'][0x100190][:7]
        for value in (year, month, day, hour, minute, second):
            self.assertTrue(value >> 4 <= 9 and value & 15 <= 9, f'BCD: {value:02X}')
        read = datetime.datetime(2000 + bcd(year), bcd(month), bcd(day), bcd(hour), bcd(minute), bcd(second))
        # MAME's chip starts from the host's clock and then follows the emulated time, which runs faster than the host's: the call comes 280
        # frames (about 4.7 seconds) after the emulator's start.
        emulated = datetime.timedelta(seconds=280 / 59.185)
        self.assertTrue(before + emulated - datetime.timedelta(seconds=2) <= read <= after + emulated + datetime.timedelta(seconds=2),
                        (before, read, after))
        self.assertEqual(weekday, (read.weekday() + 1) % 7, 'Sunday 0 ... Saturday 6')
        expected = b''.join(bytes([v] * 4) for v in (0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6))
        self.assertEqual(result['peek'][0x1001A0], expected, 'every register kept')

    def test_a_clock_that_answers_nonsense(self):
        """T-22-4 (the review of the whole ROM, finding 11): the chip's data line stuck at 1, then at 0: 1 January 1996, a Monday, 00:00:00."""
        for value in ('80', '00'):
            with self.subTest(line=value):
                out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-calendar2-'))
                self.addCleanup(shutil.rmtree, out, True)
                result = run_harness(out, CART, 300, peek='100190:7,1001A0:60', roms=built_cart_variant('CALENDAR_TEST'), extra=('--force-read', f'320001:80:{value}'))
                self.assertEqual(result['peek'][0x100190].hex(' '), '96 01 01 01 00 00 00')
                self.assertEqual(result['peek'][0x1001A0], KNOWN, 'every register kept')

    def test_the_limits_of_each_field(self):
        """The table of §1, field by field: year 0-99, month 1-12, day 1-31, weekday 0-6, hour 0-23, minute and second 0-59, in BCD."""
        at = symbol('calendar_limits') - build_tool.SYSTEM_ROM_BASE
        self.assertEqual((built() / 'sp-s2.bin').read_bytes()[at:at + 14].hex(' '), '00 99 01 12 01 31 00 06 00 23 00 59 00 59')


@unittest.skipUnless(MAME, NO_MAME)
class CardCreditDownMessages(unittest.TestCase):
    """T-23-1 to T-23-3 (spec v3/23) with the test cartridge."""

    @classmethod
    def setUpClass(cls):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-services3-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        cls.services = run_harness(out, CART, 300, peek='100200:256', roms=built_cart_variant('SERVICES3_TEST'))['peek'][0x100200]
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-mess-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        cls.mess = run_harness(out, CART, 300, peek='1002A0:8', vram='7000:1280,7500:1', roms=built_cart_variant('MESS_TEST'))

    def test_card_answers_80_to_every_command_and_changes_nothing_else(self):
        for command in range(8):
            with self.subTest(command=command):
                cells = self.services[16 * command:16 * command + 14]
                expected = bytes([command, 0x51, 0x80]) + bytes(range(0x53, 0x5E))
                self.assertEqual(cells.hex(' '), expected.hex(' '))

    def test_card_error_writes_80_to_10fdc7(self):
        self.assertEqual(self.services[0x80:0x82].hex(' '), '80 80', '$10FDC6 as CARD left it, $10FDC7 = $80')

    def test_credit_down(self):
        self.assertEqual(self.services[0x90:0x92].hex(' '), '00 02', '2 - 1 - 3: 0, both from $D00034 (v5/60 §3, Europe); $D00035 untouched')
        self.assertEqual(self.services[0x92:0x94].hex(' '), '01 03', 'the needs left as they are')
        self.assertEqual(self.services[0x94], 0x03, 'a credit taken: BIOS_SYSRET_STATUS = 3 (spec v3/23 §3, v3.2)')

    def test_credit_down_that_takes_nothing_and_the_registers(self):
        self.assertEqual(self.services[0x95], 0x00, 'needs 0 and 0: BIOS_SYSRET_STATUS left as it was')
        self.assertEqual(self.services[0xC0:0xFC], KNOWN, 'CREDIT_DOWN keeps every register')

    def test_card_error_changes_nothing_else(self):
        """$10FDC6 to $10FDC7, whatever it is (spec v5/100 §7): here 11, which is no answer of CARD's."""
        self.assertEqual(self.services[0xB0:0xBE].hex(' '), bytes([13, 12, 11, 11, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0]).hex(' '))

    def test_system_int1_leaves_backup_ram_locked(self):
        """The same as below, the cartridge's handler handing the vertical blank over to SYSTEM_INT1."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-lock1-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        cells = run_harness(out, CART, 800, peek='D00101:2', roms=built_cart_variant('EYECATCH_TEST+INT1_TEST+LOCK_TEST'))['peek'][0xD00101]
        self.assertEqual(cells.hex(' '), '00 a5')

    def test_system_io_leaves_backup_ram_locked(self):
        """Spec v3/20 §3b: at its request-2 entry (750) the cartridge unlocks backup RAM and writes $A5 (it takes), then after SYSTEM_IO has run writes $5A: lost."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s7-lock-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        cells = run_harness(out, CART, 800, peek='D00101:2', roms=built_cart_variant('EYECATCH_TEST+LOCK_TEST'))['peek'][0xD00101]
        self.assertEqual(cells.hex(' '), '00 a5')

    def test_mess_out(self):
        words = dict(enumerate(self.mess['vram'][0x7000], 0x7000))
        # $05 adds to the address the last $03 or $05 set ($7042 + 1), not to where the writes have moved it (Q-026)
        expected = {0x7042: 0x1041, 0x7062: 0x1042, 0x7082: 0x1043, 0x70A2: 0x1044, 0x70C2: 0x1045, 0x70E2: 0x1046, 0x7043: 0x2058,
                    0x7063: 0x2059, 0x7305: 0x1234, 0x7325: 0x5678, 0x7345: 0x3041, 0x7365: 0x3041, 0x7385: 0x3041, 0x73A5: 0x4030,
                    0x73C5: 0x4031, 0x73E5: 0x4032, 0x7405: 0x4033, 0x7010: 0x5001, 0x7011: 0x5002}
        self.assertEqual({a: w for a, w in words.items() if w != 0x0020}, expected)
        self.assertEqual(self.mess['peek'][0x1002A0][:4].hex(), '0010ff00', 'the pointer back to the start of the buffer')

    def test_mess_out_does_nothing_while_the_game_is_busy(self):
        self.assertNotEqual(self.mess['vram'][0x7500], [0x7777])
        self.assertEqual(self.mess['peek'][0x1002A0][4:].hex(), '0010ff04', 'the pointer left as the game set it')


if __name__ == '__main__':
    unittest.main()
