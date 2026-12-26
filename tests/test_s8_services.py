"""Spec v5/10 (spec-v5.1, v5.2) with our authored test cartridge: the controller cells, their counter and when they move, the registers at the slot
calls, and SYSTEM_INT1's COIN_SOUND call (v2/12 §3 step 6) (wave 5, S8). One test runs nam1975 from NEO_OPEN_BIOS_ROMS (read by MAME only).
The cartridges and games with $114 = 0 run on the `observed` build, whose eye-catcher phase these frames count from (spec v5/50 §4); the ROM we ship
differs from it by one byte (tests/test_s10_short_start.py).

Skipped when NEO_OPEN_BIOS_MAME is not set. MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import shutil
import struct
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, run_harness
from s2_util import built_cart_variant as any_cart_variant
from test_s6_panel import ROMS, system_only, why_skip

#: The frames of these pages (280, 241) are the reference's: these tests run on the `observed` build, which keeps them (spec v5/50 §2a and §4).
built_cart_variant = functools.partial(any_cart_variant, start='observed')

CART = 'puzzledp'


def peek_at(out: Path) -> dict[tuple[int, int], bytes]:
    found = {}
    for line in (out / 'peekat.txt').read_text().splitlines():
        frame, address, data = line.split()
        found[(int(frame), int(address, 16))] = bytes.fromhex(data)
    return found


@unittest.skipUnless(MAME, NO_MAME)
class ControllerCells(unittest.TestCase):
    """T-10-1: the cells of §1, frame by frame, with the inputs of the observation (A from 650 for 40 frames, Right from 655 for 3) and a Start
    at 700; the cartridge runs request 3 with SYSTEM_IO every frame (the eye-catcher variant, a coin at 600)."""

    FRAMES = (652, 653, 656, 657, 660, 677, 686, 692)

    @classmethod
    def setUpClass(cls):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-ctrl-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        peeks = ','.join(f'{f}:10FD94:12' for f in cls.FRAMES) + ',' + ','.join(f'{f}:10FDAC:2,{f}:10FEDC:2' for f in range(700, 710))
        run_harness(out, CART, 712, inputs='600:coin:6,650:a:40,655:right:3,700:start:6', roms=built_cart_variant('EYECATCH_TEST+TITLE_MODE_TEST'),
                    extra=('--peek-at', peeks))
        cls.cells = peek_at(out)

    def test_player_1(self):
        seen = {f: self.cells[(f, 0x10FD94)][:6].hex(' ') for f in self.FRAMES}
        self.assertEqual(seen, {652: '00 00 10 10 10 10', 653: '00 10 10 00 00 0f', 656: '00 10 10 00 00 0c', 657: '00 10 18 08 18 10',
                                660: '00 18 10 00 10 10', 677: '00 10 10 00 10 08', 686: '00 10 10 00 10 08', 692: '00 10 00 00 00 10'})

    def test_player_2_with_nothing_held(self):
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                cells = self.cells[(frame, 0x10FD94)][6:12]
                self.assertEqual(cells[:5], bytes(5))
                self.assertLessEqual(cells[5], 8, 'the timer runs 8 to 0 on its own')

    def test_the_raw_status_cells_mirror_10fdac(self):
        for frame in range(700, 710):
            with self.subTest(frame=frame):
                self.assertEqual(self.cells[(frame, 0x10FEDC)], self.cells[(frame, 0x10FDAC)])


@unittest.skipUnless(MAME, NO_MAME)
class SlotRegisters(unittest.TestCase):
    """T-10-2: the cartridge's PLAYER_START, DEMO_END and COIN_SOUND record their registers (the eye-catcher variant: a coin at 600, the demo end
    at 613, a Start at 700)."""

    @classmethod
    def setUpClass(cls):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-slots-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        result = run_harness(out, CART, 720, peek='100400:192', inputs='600:coin:6,700:start:6', roms=built_cart_variant('EYECATCH_TEST+SLOTREG_TEST'))
        cls.record = result['peek'][0x100400]

    def registers(self, offset: int) -> dict[str, int]:
        values = struct.unpack('>15I', self.record[offset:offset + 60])
        return dict(zip([f'd{i}' for i in range(8)] + [f'a{i}' for i in range(7)], values))

    def test_player_start(self):
        r = self.registers(0)
        self.assertEqual({k: r[k] for k in ('d0', 'd1', 'd3', 'd7', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6')},
                         {'d0': 1, 'd1': 1, 'd3': 1, 'd7': 0xFFFF, 'a0': 0x10FD9A, 'a1': 0x10FEEE, 'a2': 0x380001, 'a3': 0xD0003C, 'a4': 0xD08000,
                          'a5': 0x10F300, 'a6': 0xD0002C})

    def test_demo_end(self):
        r = self.registers(0x40)
        self.assertEqual({k: r[k] for k in ('d0', 'd1', 'd3', 'd4', 'd5', 'd7', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5')},
                         {'d0': 1, 'd1': 6, 'd3': 0, 'd4': 0x00FF00FF, 'd5': 0x00FF00FF, 'd7': 0xFFFF, 'a0': 0x10FD9A, 'a1': 0x10FEEE, 'a2': 0x380001,
                          'a3': 0xD0003C, 'a4': 0xD08000, 'a5': 0x10F300})

    def test_coin_sound(self):
        r = self.registers(0x80)
        self.assertEqual({k: r[k] for k in ('d3', 'd4', 'd5', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6')},
                         {'d3': 0, 'd4': 1, 'd5': 8, 'a1': 0xD0A0D0, 'a2': 0xD09BA0, 'a3': 0xD0003C, 'a4': 0xD08000, 'a5': 0x10F300, 'a6': 0xD00024})


def counter(cells: bytes) -> int:
    return int.from_bytes(cells[2:4], 'big')


@unittest.skipUnless(MAME, NO_MAME)
class UpdateCounter(unittest.TestCase):
    """T-10-4 (v5/10 §1b, spec-v5.2): the counter $10FE8A-8B and the TIMERs, with the test cartridge (its eye-catcher variant, no input): zero
    from F - 3 (277-280), $0001 after frame F (280), then one update in each frame of our eye-catcher; $10FE88-89 and $10FE8C-8F zero."""

    FRAMES = (277, 278, 279, 280, 281, 300, 301, 400, 500)

    @classmethod
    def setUpClass(cls):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-count-'))
        unittest.addModuleCleanup(shutil.rmtree, out, True)
        peeks = ','.join(f'{f}:10FE88:8,{f}:10FD94:12' for f in cls.FRAMES)
        run_harness(out, CART, 502, roms=built_cart_variant('EYECATCH_TEST'), extra=('--peek-at', peeks))
        cls.cells = peek_at(out)

    def test_zero_from_f_minus_3(self):
        for frame in (277, 278, 279, 280):
            with self.subTest(frame=frame):
                self.assertEqual(counter(self.cells[(frame, 0x10FE88)]), 0)
                timers = self.cells[(frame, 0x10FD94)]
                self.assertEqual((timers[5], timers[11]), (0, 0), 'the TIMERs cleared with it')

    def test_one_update_in_frame_f(self):
        self.assertEqual(counter(self.cells[(281, 0x10FE88)]), 1)
        self.assertEqual(self.cells[(281, 0x10FD94)][5], 8, 'TIMER 8 after the first update (0 before)')

    def test_one_update_in_each_frame_of_our_eyecatcher(self):
        self.assertEqual(counter(self.cells[(301, 0x10FE88)]) - counter(self.cells[(300, 0x10FE88)]), 1)
        self.assertEqual(counter(self.cells[(500, 0x10FE88)]) - counter(self.cells[(400, 0x10FE88)]), 100)

    def test_player_2_in_step_with_player_1(self):
        """§1: with nothing held both players' cells are the same, their TIMERs in step (the review of batch 1, finding 2)."""
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                cells = self.cells[(frame, 0x10FD94)]
                self.assertEqual(cells[6:12], cells[0:6])

    def test_the_bytes_around_it_are_zero(self):
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                cells = self.cells[(frame, 0x10FE88)]
                self.assertEqual(cells[:2] + cells[4:], bytes(6))


@unittest.skipUnless(MAME, NO_MAME)
class UpdatesAroundADemoEnd(unittest.TestCase):
    """§1b, the review of batch 1 (finding 2): one update in every frame around a demo end with the test cartridge (its eye-catcher variant, a
    coin at 600): its SYSTEM_IO calls until DEMO_END at 613, our own two frames until request 3 again at 615, its calls after."""

    def test_one_update_a_frame(self):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-demo-'))
        self.addCleanup(shutil.rmtree, out, True)
        frames = range(606, 624)
        run_harness(out, CART, 626, inputs='600:coin:6', watch='00012E,000122', roms=built_cart_variant('EYECATCH_TEST'),
                    extra=('--peek-at', ','.join(f'{f}:10FE88:8' for f in frames)))
        cells = peek_at(out)
        steps = {f: counter(cells[(f + 1, 0x10FE88)]) - counter(cells[(f, 0x10FE88)]) for f in frames[:-1]}
        self.assertEqual(steps, {f: 1 for f in frames[:-1]})


@unittest.skipUnless(MAME, NO_MAME)
class NoOwnUpdateInAGameFrame(unittest.TestCase):
    """§1b, the review of batch 1 (finding 2): the flag of our own phases is cleared at each entry, so HOW_TO_PLAY's frames, called by the game
    at request 2 after request 0's return, update once (its SYSTEM_INT1 calls), not twice."""

    def test_how_to_play_at_request_2(self):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-htp-'))
        self.addCleanup(shutil.rmtree, out, True)
        run_harness(out, CART, 502, roms=built_cart_variant('HOW_TO_PLAY_TEST+HTP_REQ2_TEST'),
                    extra=('--peek-at', '400:10FE88:8,500:10FE88:8,500:100110:1'))
        cells = peek_at(out)
        self.assertEqual(cells[(500, 0x100110)], b'\x01', 'inside HOW_TO_PLAY at 500')
        self.assertEqual(counter(cells[(500, 0x10FE88)]) - counter(cells[(400, 0x10FE88)]), 100)


@unittest.skipIf(why_skip(), why_skip())
class UpdateCounterNam1975(unittest.TestCase):
    """T-10-4 on a game (v5/10 §1b, probes-v3 §20): nam1975 calls SYSTEM_IO in every frame from 281, so its counter is the frame - 280:
    $0136 at 590, as the reference."""

    def test_nam1975_at_590(self):
        if not (Path(ROMS) / 'nam1975.zip').exists():
            self.skipTest(f'{ROMS} holds no nam1975.zip')
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-nam-'))
        self.addCleanup(shutil.rmtree, out, True)
        run_harness(out, 'nam1975', 592, roms=f'{system_only("observed")};{Path(ROMS).resolve()}', extra=('--peek-at', '281:10FE8A:2,590:10FE8A:2'))
        cells = peek_at(out)
        self.assertEqual((cells[(281, 0x10FE8A)].hex(), cells[(590, 0x10FE8A)].hex()), ('0001', '0136'))


@unittest.skipUnless(MAME, NO_MAME)
class CoinSoundInSystemInt1(unittest.TestCase):
    """v5/60 §1: SYSTEM_INT1 calls COIN_SOUND, never DEMO_END, and does not count the auto-start timer. The test cartridge's handler hands every
    vertical blank over to it; a coin at 600 in the eye-catcher (the change to SYSTEM_IO: tests/test_s10_coins.py, T-60-2)."""

    def test_a_coin(self):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-int1-'))
        self.addCleanup(shutil.rmtree, out, True)
        result = run_harness(out, CART, 640, watch='000122,000134,00012E', inputs='600:coin:6', roms=built_cart_variant('EYECATCH_TEST+INT1_TEST'),
                             extra=('--peek-at', '614:10FDDA:2,639:10FDDA:2'))
        self.assertEqual(result['watch'][1:], [(603, 0x122, 3), (613, 0x134, 3)])
        self.assertEqual({k: v.hex(' ') for k, v in peek_at(out).items()}, {(614, 0x10FDDA): '30 3b', (639, 0x10FDDA): '30 3b'})


@unittest.skipIf(why_skip(), why_skip())
class EntryEarlyInItsFrame(unittest.TestCase):
    """Our eye-catcher enters request 3 without clearing the picture again (it is the blank one of the phase's start), so the entry comes early
    in its frame. Seen on two games of batch 1 with the standard script: turfmast hands its blanks to SYSTEM_INT1 until it writes $82 at 607 and
    writes BIOS_TITLE_MODE itself at 612, so no DEMO_END at 613 (probes-v3 §18-§19); crsword takes its credit at its Start, as the reference's
    signature has it at 710 (credits 1, $10FDB4 = 01, $10FD81 = 03; with the entry late in its frame it did not)."""

    def run_game(self, game: str, frames: int, extra: tuple[str, ...]) -> Path:
        if not (Path(ROMS) / f'{game}.zip').exists():
            self.skipTest(f'{ROMS} holds no {game}.zip')
        out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-s8-{game}-'))
        self.addCleanup(shutil.rmtree, out, True)
        run_harness(out, game, frames, inputs='600:coin:6,640:coin:6,700:start:6', roms=f'{system_only("observed")};{Path(ROMS).resolve()}', extra=extra)
        return out

    def logs(self, game: str, frames: int, extra: tuple[str, ...]) -> list[str]:
        return [line for line in (self.run_game(game, frames, extra) / 'entries.txt').read_text().splitlines() if line]

    def test_turfmast(self):
        entries = self.logs('turfmast', 616, ('--write-log', '10FD80:1,10FEC5:1', '--log-from', '600'))
        self.assertEqual([e for e in entries if ' g ' in e and int(e.split()[0]) <= 615], ['603 W g 10FD80 02', '607 W g 10FD80 82', '612 W g 10FEC5 01'])

    def test_crsword(self):
        cells = peek_at(self.run_game('crsword', 712, ('--peek-at', '710:D00034:1,710:10FDB4:1,710:10FD81:1')))
        self.assertEqual((cells[(710, 0xD00034)], cells[(710, 0x10FDB4)], cells[(710, 0x10FD81)]), (b'\x01', b'\x01', b'\x03'))


@unittest.skipIf(why_skip(), why_skip())
class ThePlayOfCrsword(unittest.TestCase):
    """T-20-8 (spec v3/20, spec-v5.38), the ROM we ship: 22 frames after its Start the game reads the four letters of $D00010, and gives the machine back when they are not there."""

    def test_it_goes_on(self):
        if not (Path(ROMS) / 'crsword.zip').exists():
            self.skipTest(f'{ROMS} holds no crsword.zip')
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-crsword-'))
        self.addCleanup(shutil.rmtree, out, True)
        presses = ','.join(f'{frame}:{button}:4' for frame, button in zip(range(720, 1990, 10), 'a b right c a left d down b up'.split() * 13))
        run_harness(out, 'crsword', 2000, inputs=f'600:coin:6,640:coin:6,700:start:6,{presses}', roms=f'{system_only()};{Path(ROMS).resolve()}',
                    extra=('--returns', '--peek-at', '690:D00034:1,720:D00034:1,1999:D00034:1,1999:10FDAF:1,1999:10FD81:1'))
        returns = [int(line.split()[0]) for line in (out / 'returns.txt').read_text().splitlines() if line.strip()]
        self.assertEqual([frame for frame in returns if frame > 600], [], 'no call to SYSTEM_RETURN')
        cells = peek_at(out)
        self.assertEqual([cells[(frame, 0xD00034)].hex() for frame in (690, 720, 1999)], ['02', '01', '01'], 'one credit taken')


@unittest.skipUnless(MAME, NO_MAME)
class EyecatcherStart(unittest.TestCase):
    """v2/12 §2 and v3/21 rule 8, the review of batch 1 (finding 1): our eye-catcher starts in the frame of S3 when the picture's clearing fits
    in it, so its cells are there from 282 on a fresh machine: $10FD80-81 = 01 01, BIOS_FRAME_SKIP 10 (the test cartridge, $114 = 0)."""

    def test_cells_at_282(self):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-eye-'))
        self.addCleanup(shutil.rmtree, out, True)
        run_harness(out, CART, 284, roms=built_cart_variant('EYECATCH_TEST'), extra=('--peek-at', '282:10FD80:2,282:10FEE1:1'))
        cells = peek_at(out)
        self.assertEqual((cells[(282, 0x10FD80)].hex(' '), cells[(282, 0x10FEE1)].hex()), ('01 01', '0a'))


@unittest.skipUnless(MAME, NO_MAME)
class BlockUnderTheStackTop(unittest.TestCase):
    """v3/20 §3 (« the block as request 0 left it »), the review of batch 1 (finding 4): a block that ends at $10F2FF is kept whole; our ROM's
    stack, after request 0's return, is its own (the test cartridge's BLOCK_TEST with its block at $10F2F0-$10F2FF)."""

    def test_the_block_is_kept_whole(self):
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-top-'))
        self.addCleanup(shutil.rmtree, out, True)
        result = run_harness(out, CART, 300, peek='D00320:16', roms=built_cart_variant('BLOCK_TEST+BLOCK_TOP_TEST'))
        self.assertEqual(result['peek'][0xD00320], bytes(range(1, 17)))


@unittest.skipIf(why_skip(), why_skip())
class BoardProgramAfterAGameDriver(unittest.TestCase):
    """v3/21 rules 1 and 5: our board program answers $01 even when a game's sound driver has left a timer of the sound chip running (its
    interrupt is let go once, then interrupts stay off). nam1975 calls HOW_TO_PLAY at 708; A pressed at 820: the cartridge's ROMs again at 822,
    as the reference (press + 2, probes-v2.2 §3). Before, the reply never came and the wait ran to its limit: 823."""

    def test_nam1975_how_to_play_ends_two_frames_after_the_press(self):
        if not (Path(ROMS) / 'nam1975.zip').exists():
            self.skipTest(f'{ROMS} holds no nam1975.zip')
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s8-board-'))
        self.addCleanup(shutil.rmtree, out, True)
        run_harness(out, 'nam1975', 830, inputs='600:coin:6,700:start:6,820:a:6', roms=f'{system_only("observed")};{Path(ROMS).resolve()}',
                    extra=('--z80log', '--log-from', '815'))
        events = [line.split() for line in (out / 'z80.txt').read_text().splitlines() if line]
        self.assertIn(['821', 'w0C', '01'], events, 'the reply to $01')
        self.assertEqual(next(int(f) for f, kind, *_ in events if kind == 'CRTFIX'), 822)


if __name__ == '__main__':
    unittest.main()
