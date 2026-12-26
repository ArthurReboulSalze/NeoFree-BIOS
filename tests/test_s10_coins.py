"""Coins, Start and DEMO_END for both players and in the three regions (spec v5/60): T-60-1 to T-60-4 and T-60-7 on our own test cartridge,
T-60-5 and T-60-6 on games (skipped without NEO_OPEN_BIOS_ROMS). The region is given by the core's menu stub, assembled for it in place of the menu.
Skipped when NEO_OPEN_BIOS_MAME is not set. MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import shutil
import tempfile
import unittest
from pathlib import Path

from f_util import ENTER
from s2_util import MAME, NO_MAME, ROOT, built, built_cart_variant, run_harness
from test_s6_panel import ROMS, why_skip
from test_s7_services import CART, peek_at

import build as build_tool
from asm68k import Asm68k
from swap16 import swap16

JAPAN, US, EUROPE = 0, 1, 2
NAMES = {JAPAN: 'Japan', US: 'US', EUROPE: 'Europe'}
USER, PLAYER_START, DEMO_END, COIN_SOUND = 0x122, 0x128, 0x12E, 0x134
SLOTS = '000122,000128,00012E,000134'
GAME = 'EYECATCH_TEST+OWN_EYECATCH_TEST'        # $114 = 1: the demo at 302; SYSTEM_IO in every frame
TITLE = GAME + '+TITLE_MODE_TEST'               # and BIOS_TITLE_MODE = 1 as it starts, so that no DEMO_END comes
SHORT = 'EYECATCH_TEST'                         # $114 = 0


@functools.cache
def in_region(region: int, variant: str = '', home: bool = False) -> Path:
    """A rompath whose system ROM gives the game `region`: with the test cartridge's `variant`, or our system files only (for a game); `home`: and
    Home mode, on the arcade board (spec v5/70, tests/test_s10_home.py)."""
    roms = built() / f'mame-{"home" if home else "region"}-{region}-{variant.lower().replace("+", "-") or "system"}'
    shutil.copytree(built_cart_variant(variant), roms) if variant else shutil.copytree(built() / 'mame' / 'neogeo', roms / 'neogeo')
    stub = build_tool.assemble(Asm68k, ROOT / 'src' / 'menu_stub.s', base=build_tool.MENU_BASE, size=build_tool.MENU_SIZE,
                               defines={'REGION': str(region)} | ({'HOME': '1'} if home else {}))
    image = build_tool.system_rom()[:build_tool.CORE_SIZE] + stub
    (roms / 'neogeo' / 'sp-s2.sp1').write_bytes(swap16(image))
    (roms / 'system.bin').write_bytes(image)    # what the machine must run (s2_util.system_check)
    return roms


def scratch(case) -> Path:
    out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s10-coins-'))
    case.addCleanup(shutil.rmtree, out, True)
    return out


class Run:
    """One run: the slots with their frame and request; `cells` at the frames asked; `writes` to the cells asked, by our ROM; D0 at PLAYER_START."""

    def __init__(self, case, game: str, frames: int, roms, inputs: str = '', at: str = '', log: str = '', poke: str = '', force: str = '', boots: int = 1):
        out = scratch(case)
        extra = ['--regs-at', '128']
        for flag, value in (('--peek-at', at), ('--write-log', log), ('--poke-at', poke), ('--force-read', force)):
            if value:
                extra += [flag, value]
        for boot in range(1, boots):
            run_harness(out, game, 320, roms=roms, keep_home=boot > 1)
        result = run_harness(out, game, frames, roms=roms, inputs=inputs, watch=SLOTS, extra=tuple(extra), keep_home=boots > 1)
        self.calls = [(frame, slot, request) for frame, slot, request in result['watch'] if request or slot != USER]
        self.cells = peek_at(out) if at else {}
        entries = out / 'entries.txt'
        self.lines = entries.read_text().splitlines() if entries.exists() else []

    def slots(self, slot: int) -> list[int]:
        return [frame for frame, address, _ in self.calls if address == slot]

    def written(self, address: int) -> list[tuple[int, int]]:
        """What our ROM wrote there from request 2 on: [(frame, byte)]."""
        found = []
        for line in self.lines:
            fields = line.split()
            if fields[1:3] == ['W', 'r'] and int(fields[3], 16) == address and int(fields[0]) > 310:
                found.append((int(fields[0]), int(fields[4], 16)))
        return found

    def starts(self) -> list[tuple[int, int]]:
        """Each PLAYER_START: (frame, D0)."""
        return [(int(line.split()[0]), int(line.split('D0=')[1][:8], 16)) for line in self.lines if ' REGS 000128 ' in line]


def last_of_each_frame(writes: list[tuple[int, int]]) -> dict[int, int]:
    return dict(writes)


@unittest.skipUnless(MAME, NO_MAME)
class Switches(unittest.TestCase):
    """T-60-1, §2: Coin 1 read at 321, Coin 2 at 331, the service button at 341, then Coin 1 and Coin 2 in the same frame, 351."""
    maxDiff = None
    INPUTS = '320:coin:2,330:coin2:2,340:service:2,350:coin:2,350:coin2:2'
    CREDITS = {JAPAN: ([1, 2, 3, 5], [0, 0, 0, 0]), EUROPE: ([1, 3, 4, 7], [0, 0, 0, 0]), US: ([1, 1, 2, 3], [0, 1, 2, 3])}
    READ = (321, 331, 341, 351)

    def test_the_credits_the_timer_and_the_sound(self):
        for region, (first, second) in self.CREDITS.items():
            with self.subTest(NAMES[region]):
                run = Run(self, CART, 356, in_region(region, TITLE), self.INPUTS, at=','.join(f'{f + 1}:D00034:2' for f in self.READ), log='10FDDA:2')
                self.assertEqual([run.cells[(f + 1, 0xD00034)] for f in self.READ], [bytes(pair) for pair in zip(first, second)])
                self.assertEqual(run.calls, [(302, USER, 2)] + [(f, COIN_SOUND, 2) for f in self.READ], 'one COIN_SOUND for the two switches of 351')
                seconds = [(f, v) for f, v in run.written(0x10FDDA) if v == 0x30]
                frames = [(f, v) for f, v in run.written(0x10FDDB) if v == 0x3B]
                self.assertEqual(([f for f, _ in seconds], [f for f, _ in frames]), (list(self.READ), list(self.READ)))

    def test_99_at_most(self):
        """98 in both cells: + 2 in Europe, + 1 twice in Japan, both cells in the US."""
        for region, inputs, cells in ((EUROPE, '320:coin2:2', '99 98'), (JAPAN, '320:coin2:2,324:coin:2', '99 98'), (US, '320:service:2,324:service:2', '99 99')):
            with self.subTest(NAMES[region]):
                run = Run(self, CART, 330, in_region(region, TITLE + '+CREDITS_98_TEST'), inputs, at='329:D00034:2')
                self.assertEqual(run.cells[(329, 0xD00034)].hex(' '), cells)


@unittest.skipUnless(MAME, NO_MAME)
class Starts(unittest.TestCase):
    """T-60-1, §3, in one run: the frame of each reading, the press, what BIOS_START_FLAG becomes, and the credits after it."""
    maxDiff = None
    INPUTS = ('320:start2:3,325:coin:2,330:start2:3,340:start:3,340:start2:3,350:coin:2,350:coin2:2,360:start2:4,370:coin:2,370:service:2,'
              '380:start:4,380:start2:4,390:start:3,405:coin:2,410:start2:3,420:start:3,420:start2:3')
    READ = (321, 331, 341, 361, 381, 391, 411, 421)     # from 400 on BIOS_USER_MODE is 2: a game is being played
    #: per region: (BIOS_START_FLAG as pressed, as allowed), the credits after
    EXPECTED = {
        JAPAN: [(2, 0, '00 00'), (2, 0, '01 00'), (3, 0, '01 00'), (2, 3, '01 00'), (3, 3, '01 00'), (1, 1, '00 00'), (2, 2, '00 00'), (3, 0, '00 00')],
        EUROPE: [(2, 0, '00 00'), (2, 0, '01 00'), (3, 0, '01 00'), (2, 3, '02 00'), (3, 3, '02 00'), (1, 1, '01 00'), (2, 2, '01 00'), (3, 0, '01 00')],
        US: [(2, 0, '00 00'), (2, 0, '01 00'), (3, 1, '00 00'), (2, 2, '01 00'), (3, 3, '02 00'), (1, 1, '01 00'), (2, 0, '02 00'), (3, 1, '01 00')],
    }

    def test_who_starts(self):
        for region, expected in self.EXPECTED.items():
            with self.subTest(NAMES[region]):
                run = Run(self, CART, 430, in_region(region, TITLE), self.INPUTS, log='10FDB4:1', poke='400:10FDAF:02',
                          at=','.join(f'{f + 1}:D00034:2' for f in self.READ))
                flags = run.written(0x10FDB4)
                got = [([v for f, v in flags if f == frame], run.cells[(frame + 1, 0xD00034)].hex(' ')) for frame in self.READ]
                self.assertEqual(got, [([pressed, allowed], credits) for pressed, allowed, credits in expected])
                self.assertEqual(run.starts(), [(frame, allowed) for frame, (_, allowed, _) in zip(self.READ, expected) if allowed], 'PLAYER_START, D0')

    def test_the_start_cells(self):
        """§3: Start 2 is bit 2 of $10FDAC and, for one call, of $10FDAD; both buttons: 05."""
        run = Run(self, CART, 350, in_region(EUROPE, TITLE), '320:start2:4,330:start:4,330:start2:4', at=','.join(f'{f}:10FDAC:2' for f in (322, 323, 326, 332, 333)))
        self.assertEqual([run.cells[(f, 0x10FDAC)].hex(' ') for f in (322, 323, 326, 332, 333)], ['04 04', '04 00', '00 00', '05 05', '05 00'])

    def test_what_a_start_leaves(self):
        """$10FD81 = 3 and the timer at 0 when a credit is taken; nothing of it when no one can start."""
        run = Run(self, CART, 350, in_region(EUROPE, TITLE), '320:coin:2,325:start2:2,330:start:2', at='327:10FD81:1,327:10FDDA:1,333:10FD81:1,333:10FDDA:2')
        self.assertEqual({k: v.hex(' ') for k, v in run.cells.items()}, {(327, 0x10FD81): '02', (327, 0x10FDDA): '30', (333, 0x10FD81): '03', (333, 0x10FDDA): '00 00'})

    def test_the_timer_starts_player_1(self):
        """§4: at zero, Start 1 alone; never in the US, where it is not counted."""
        for region, expected, timer in ((JAPAN, [1], '00'), (EUROPE, [1], '00'), (US, [], '01')):
            with self.subTest(NAMES[region]):
                run = Run(self, CART, 420, in_region(region, TITLE), '320:service:2,324:service:2', poke='330:10FDDA:01', at='419:10FDDA:1,419:D00034:2')
                self.assertEqual([d0 for _, d0 in run.starts()], expected)
                self.assertEqual(run.cells[(419, 0x10FDDA)].hex(), timer)
                self.assertEqual(run.cells[(419, 0xD00034)].hex(' '), '02 02' if region == US else '01 00')

    def test_the_credit_services_in_the_us(self):
        """CREDIT_CHECK and CREDIT_DOWN: each player's own cell (the cartridge's calls: tests/test_s2_mame.py, Services)."""
        out = scratch(self)
        record = run_harness(out, CART, 340, peek='100100:22,D00034:2', roms=in_region(US, 'SERVICES_TEST'))['peek']
        got = {at: record[0x100100][at:at + 2].hex(' ') for at in (0, 2, 12, 14, 18, 20, 4)}
        self.assertEqual(got, {0: '01 00', 2: '00 00', 12: '00 00', 14: '00 00', 18: '01 00', 20: '00 00', 4: '09 00'})


@unittest.skipUnless(MAME, NO_MAME)
class TheTwoEntries(unittest.TestCase):
    """T-60-2, §1: SYSTEM_INT1 serves the first 60 vertical blanks (302 to 361), SYSTEM_IO the rest."""

    def test_a_coin_then_the_demo_end_in_the_first_system_io_call(self):
        run = Run(self, CART, 370, in_region(EUROPE, GAME + '+INT1_FIRST_TEST'), '320:coin:3', at='322:D00034:1')
        self.assertEqual(run.cells[(322, 0xD00034)], b'\x01')
        sound, demo_end = run.slots(COIN_SOUND), run.slots(DEMO_END)
        self.assertEqual((sound, len(demo_end)), ([321], 1), run.calls)
        self.assertEqual(run.calls[-1], (demo_end[0] + 2, USER, 3))
        self.assertTrue(361 <= demo_end[0] <= 363, run.calls)

    def test_the_timer_and_a_start(self):
        """The timer waits for SYSTEM_IO; a Start in SYSTEM_INT1's frames shows in the cells and calls nothing, then or later (it is held over the change)."""
        run = Run(self, CART, 382, in_region(EUROPE, TITLE + '+INT1_FIRST_TEST'), '320:coin:3,340:start:3,356:start:20',
                  at='342:10FDAC:2,360:10FDDA:2,372:10FDDA:2,381:D00034:1')
        self.assertEqual(run.cells[(342, 0x10FDAC)].hex(' '), '01 01')
        self.assertEqual(run.cells[(360, 0x10FDDA)].hex(' '), '30 3b')
        seconds, frames = run.cells[(372, 0x10FDDA)]
        self.assertEqual(seconds, 0x30)
        self.assertTrue(8 <= 0x3B - frames <= 11, frames)
        self.assertEqual((run.starts(), run.cells[(381, 0xD00034)]), ([], b'\x01'))


@unittest.skipUnless(MAME, NO_MAME)
class DemoEnd(unittest.TestCase):
    """T-60-3, the table of §5: the cells alone decide (BIOS_TITLE_MODE $10FEC5, BIOS_USER_MODE $10FDAF and the credits, forced on the cartridge)."""

    def demo_ends(self, inputs: str, poke: str, region: int = EUROPE, variant: str = GAME) -> list[int]:
        return Run(self, CART, 390, in_region(region, variant), inputs, poke=poke).slots(DEMO_END)

    def test_again_long_after_the_first(self):
        self.assertEqual(self.demo_ends('320:coin:2', '360:10FEC5:00'), [321, 360])

    def test_not_while_a_game_is_played(self):
        coins = '320:coin:2,326:coin:2,340:start:2'
        self.assertEqual(self.demo_ends(coins, '350:10FDAF:02,351:10FEC5:00'), [321])
        self.assertEqual(self.demo_ends(coins, '350:10FDAF:02,351:10FEC5:00,370:10FDAF:01'), [321, 370])

    def test_not_without_a_credit(self):
        self.assertEqual(self.demo_ends('320:coin:2,340:start:2', '351:10FEC5:00'), [321])
        self.assertEqual(self.demo_ends('', '351:10FEC5:00'), [])

    def test_never_in_the_us(self):
        """§6 too: the coin leaves the demo running, and Start plays in request 2."""
        run = Run(self, CART, 390, in_region(US, GAME), '320:coin:2,340:start:2')
        self.assertEqual(run.calls, [(302, USER, 2), (321, COIN_SOUND, 2), (341, PLAYER_START, 2)])


@unittest.skipUnless(MAME, NO_MAME)
class FromWhichFrame(unittest.TestCase):
    """T-60-4, §2: the switches are read from F on (300 in the harness), the state before it counting as up."""

    def test_at_f(self):
        """Down for the reading of F: the credit there, request 3 where request 2 would have come, COIN_SOUND and DEMO_END ten frames later."""
        for variant in (GAME, SHORT):
            with self.subTest(variant):
                run = Run(self, CART, 320, in_region(EUROPE, variant), '299:coin:1', at='301:D00034:1')
                self.assertEqual(run.cells[(301, 0xD00034)], b'\x01')
                self.assertEqual(run.calls, [(302, USER, 3), (312, COIN_SOUND, 3), (312, DEMO_END, 3), (314, USER, 3)])

    def test_before_f(self):
        for variant in (GAME, SHORT):
            with self.subTest(variant):
                run = Run(self, CART, 320, in_region(EUROPE, variant), '298:coin:1', at='319:D00034:1')
                self.assertEqual((run.calls, run.cells[(319, 0xD00034)]), ([(302, USER, 2)], b'\x00'))

    def test_held_from_power_on(self):
        """The switch reads down at every reading: one credit, at F."""
        for variant in (GAME, SHORT):
            with self.subTest(variant):
                run = Run(self, CART, 320, in_region(EUROPE, variant), force='320001:01:00', at='301:D00034:1,319:D00034:1')
                self.assertEqual((run.cells[(301, 0xD00034)], run.cells[(319, 0xD00034)], run.calls[0]), (b'\x01', b'\x01', (302, USER, 3)))

    def test_inside_request_0(self):
        """The credit at once, no slot of request 0; COIN_SOUND and DEMO_END in the entry that follows."""
        for variant in (GAME, SHORT):
            with self.subTest(variant):
                run = Run(self, CART, 350, in_region(EUROPE, variant + '+SLOW_INIT_TEST'), '310:coin:2', at='312:D00034:1')
                self.assertEqual(run.cells[(312, 0xD00034)], b'\x01')
                entry = run.calls[0][0]
                self.assertGreater(entry, 319)
                self.assertEqual(run.calls, [(entry, USER, 3), (entry + 10, COIN_SOUND, 3), (entry + 10, DEMO_END, 3), (entry + 12, USER, 3)])


@unittest.skipUnless(MAME, NO_MAME)
class NextRequest(unittest.TestCase):
    """§6, the returns: whose return it is, and the request that follows."""

    def entries_after_the_return(self, region: int, variant: str, inputs: str = '', poke: str = '') -> tuple[int, int]:
        """(frames from the first return of request 2 or 3 to the next entry, its request)."""
        out = scratch(self)
        extra = ('--returns',) + (('--poke-at', poke) if poke else ())
        result = run_harness(out, CART, 420, roms=in_region(region, variant), inputs=inputs, watch='000122', extra=extra)
        returns = [int(line.split()[0]) for line in (out / 'returns.txt').read_text().splitlines() if line.strip()]
        end = next(frame for frame in returns if frame > 302)
        frame, _, request = next(e for e in result['watch'] if e[0] > end)
        return frame - end, request

    def test_a_play_in_request_2(self):
        """The US: with BIOS_USER_MODE 2 a return is a play's end, two frames to the entry; a credit left changes nothing."""
        self.assertEqual(self.entries_after_the_return(US, GAME + '+RETURN_TEST'), (4, 2))
        self.assertEqual(self.entries_after_the_return(US, GAME + '+RETURN_TEST', '320:coin:2', '330:10FDAF:02'), (2, 2))

    def test_the_cell_a_game_writes(self):
        """BIOS_USER_REQUEST written 3 by the game in its demo: its return is still a demo's."""
        self.assertEqual(self.entries_after_the_return(EUROPE, GAME + '+RETURN_TEST', poke='320:10FDAE:03'), (4, 2))

    def test_a_coin_between_a_demo_and_the_next(self):
        """In the frames between the return (342) and the entry (346), $114 = 1: request 3 in Europe, request 2 in the US."""
        for region, request in ((EUROPE, 3), (US, 2)):
            with self.subTest(NAMES[region]):
                self.assertEqual(self.entries_after_the_return(region, GAME + '+RETURN_TEST', '343:coin:3'), (4, request))


@unittest.skipUnless(MAME, NO_MAME)
class Lockouts(unittest.TestCase):
    """T-60-7, §2: the coin lockouts, by the writes to their four registers: engaged at the init, released at F - 2 (298 in the harness), never on a boot that stops
    on our own screen; engaged again by the exception screen (test_s10_review.py) and by a new boot."""
    RELEASE = '380065:1,380067:1'
    ENGAGE = '3800E5:1,3800E7:1'

    def releases(self, game: str, roms, **options) -> list[tuple[int, str]]:
        """The releases; before them, both lockouts engaged once, in the first frames."""
        lines = Run(self, game, 350, roms, log=f'{self.RELEASE},{self.ENGAGE}', **options).lines
        writes = [(int(line.split()[0]), line.split()[3]) for line in lines if ' W r ' in line]
        self.assertEqual([register for _, register in writes[:2]], ['3800E5', '3800E7'])
        self.assertLess(writes[1][0], 20, 'at the init')
        self.assertFalse([w for w in writes[2:] if w[1] in ('3800E5', '3800E7')])
        return writes[2:]

    def test_when(self):
        self.assertEqual(self.releases(CART, built_cart_variant(GAME)), [(298, '380065'), (298, '380067')])

    def test_a_later_boot(self):
        self.assertEqual(self.releases(CART, built_cart_variant(GAME), boots=2), [(298, '380065'), (298, '380067')])

    def test_no_cartridge(self):
        self.assertEqual(self.releases('neogeo', built() / 'mame'), [])

    def test_a_jump_to_the_init_entry(self):
        """A game that starts the machine again (at 302) leaves them released: engaged at once, released at the new boot's F - 2 (600)."""
        run = Run(self, CART, 610, built_cart_variant('EYECATCH_TEST+JUMP_INIT_TEST'), log=f'{self.RELEASE},{self.ENGAGE}')
        writes = [(int(line.split()[0]), line.split()[3]) for line in run.lines if ' W r ' in line]
        self.assertEqual([w for w in writes if w[0] > 100], [(298, '380065'), (298, '380067'), (304, '3800E5'), (304, '3800E7'), (600, '380065'), (600, '380067')])

    def test_the_coins(self):
        """A coin during the opening, one while the menu is open: no credit. One at F: taken, and a switch still down there too (§2). Our ROM
        reads no coin before F, and the emulator keeps a coin from the board while its lockout is engaged: the credits do not tell the two apart, so the
        lockouts are held by the four tests above."""
        for inputs, credits in (('100:coin:6', 0), (f'{ENTER},100:coin:6,150:a:3', 0), ('299:coin:2', 1), ('100:coin:250', 1)):
            with self.subTest(inputs):
                run = Run(self, CART, 350, built_cart_variant(GAME), inputs, at='349:D00034:1')
                self.assertEqual((run.calls[0][0], run.cells[(349, 0xD00034)][0]), (302, credits))


@unittest.skipUnless(MAME, NO_MAME)
class TwoCallsAtOnce(unittest.TestCase):
    """§2, §3: one press, one credit and one Start, when the game's main code is inside SYSTEM_IO as its handler calls SYSTEM_IO or SYSTEM_INT1 (finding 2 of
    docs/reviews/c7-c10.md). The US: no timer and no DEMO_END, which so many calls would bring at once."""
    PRESSES = [320 + 10 * i for i in range(30)]

    def play(self, variant: str, button: str) -> Run:
        return Run(self, CART, 640, in_region(US, TITLE + '+NESTED_IO_TEST' + variant), ','.join(f'{f}:{button}:4' for f in self.PRESSES), at='639:D00034:1')

    def test_coins(self):
        for variant in ('', '+INT1_TEST'):
            with self.subTest(variant):
                run = self.play(variant, 'coin')
                self.assertEqual(run.cells[(639, 0xD00034)].hex(), '30', 'credits, in BCD')
                self.assertEqual(len(run.slots(COIN_SOUND)), 30)

    def test_starts(self):
        run = self.play('+CREDITS_98_TEST', 'start')
        self.assertEqual(len(run.slots(PLAYER_START)), 30)
        self.assertEqual(run.cells[(639, 0xD00034)].hex(), '68', '98 less 30, in BCD')


# --------------------------------------------------------------------------------------------------- the games
@unittest.skipIf(why_skip(), why_skip())
class Games(unittest.TestCase):
    def play(self, game: str, frames: int, region: int, inputs: str, at: str = '') -> Run:
        if not (Path(ROMS) / f'{game}.zip').exists():
            self.skipTest(f'{ROMS} holds no {game}.zip')
        return Run(self, game, frames, f'{in_region(region)};{Path(ROMS).resolve()}', inputs, at)

    def test_t60_5_nam1975_in_the_us(self):
        run = self.play('nam1975', 720, US, '600:coin:6,640:coin:6,700:start:6')
        self.assertEqual([c for c in run.calls if c[0] >= 600], [(601, COIN_SOUND, 2), (641, COIN_SOUND, 2), (701, PLAYER_START, 2)])

    def test_nam1975_player_2_leaves_how_to_play(self):
        """v2/12 §6 step 3 (spec-v5.19): the US, player 2 alone (chute 2, Start 2): A at 820 ends the screen, the cartridge's ROMs again at 822."""
        if not (Path(ROMS) / 'nam1975.zip').exists():
            self.skipTest(f'{ROMS} holds no nam1975.zip')
        out = scratch(self)
        run_harness(out, 'nam1975', 830, roms=f'{in_region(US)};{Path(ROMS).resolve()}', inputs='600:coin2:6,640:coin2:6,700:start2:6,820:p2a:6', extra=('--z80log',))
        switches = [line.split()[:2] for line in (out / 'z80.txt').read_text().splitlines() if ' BRDFIX' in line or ' CRTFIX' in line]
        self.assertEqual(switches[-2][1], 'BRDFIX', 'the screen was there')
        self.assertEqual(switches[-1], ['822', 'CRTFIX'])

    def test_t60_5_mslugx_start_2_joins(self):
        run = self.play('mslugx', 1110, EUROPE, '600:coin:6,640:coin:6,700:start:6,1100:start2:6', at='1109:D00034:1')
        self.assertEqual([frame for frame, _ in run.starts()], [701, 1101])
        self.assertEqual(run.cells[(1109, 0xD00034)], b'\x00')

    def test_t60_5_mslugx_player_2_alone_in_the_us(self):
        run = self.play('mslugx', 710, US, '600:coin2:6,700:start2:6')
        self.assertEqual(run.starts(), [(701, 2)])

    def test_t60_6_mslugx(self):
        run = self.play('mslugx', 330, EUROPE, '304:coin:2')
        self.assertEqual([(f, s) for f, s, _ in run.calls][1:], [(314, COIN_SOUND), (319, DEMO_END), (321, USER)], run.calls)

    def test_t60_6_rotd(self):
        run = self.play('rotd', 345, EUROPE, '325:coin:2')
        self.assertEqual([(f, s) for f, s, _ in run.calls][1:], [(330, COIN_SOUND), (337, DEMO_END), (339, USER)], run.calls)


if __name__ == '__main__':
    unittest.main()
