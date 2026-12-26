"""Home mode on an arcade board (spec v5/70): Start without a coin. T-70-1 to T-70-6 and T-70-9 on our own test cartridge, with the core's menu stub assembled to give Home mode
(the board itself stays an arcade one: every rule asks $10FD82 and nothing else, §7); T-70-7 to T-70-9 on games and with the real menu (skipped without
NEO_OPEN_BIOS_ROMS). Skipped when NEO_OPEN_BIOS_MAME is not set. MIT licence, see ../LICENSE."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from f_util import ENTER
from s2_util import MAME, NO_MAME, built_cart_variant, run_harness
from test_s6_panel import ROMS, system_only, why_skip
from test_s7_services import CART
from test_s10_coins import (COIN_SOUND, DEMO_END, EUROPE, GAME, JAPAN, NAMES, PLAYER_START, SHORT, SLOTS, TITLE, US, USER, Lockouts, Run, in_region,
                            scratch)

ENTRY = (302, USER, 2)                          # the test cartridge's request 2, after its request 0 at 300
START_CELLS = '10FDAC:2,10FEDC:2'               # BIOS_STATCURNT and BIOS_STATCHANGE, and their copies


def home(region: int, variant: str = '') -> Path:
    return in_region(region, variant, True)


def cells_at(frames, cells: str = START_CELLS) -> str:
    return ','.join(f'{frame}:{cell}' for frame in frames for cell in cells.split(','))


@unittest.skipUnless(MAME, NO_MAME)
class Starts(unittest.TestCase):
    """T-70-1, §2: the buttons pressed and nothing else, whatever the credits (none) and BIOS_USER_MODE are; nothing written after the call."""
    maxDiff = None
    #: (the frame of the press, the buttons, BIOS_START_FLAG and D0); from 350 on BIOS_USER_MODE is 2: a game is being played
    PRESSES = [(320, ('start',), 1), (330, ('start2',), 2), (340, ('start', 'start2'), 3), (360, ('start',), 1), (370, ('start2',), 2), (380, ('start', 'start2'), 3)]
    INPUTS = ','.join(f'{frame}:{button}:3' for frame, buttons, _ in PRESSES for button in buttons)
    CALLS = [(frame + 1, flag) for frame, _, flag in PRESSES]

    def check(self, roms, variant: str = '', force: str = ''):
        run = Run(self, CART, 395, roms, self.INPUTS, log='10FDB4:1,10FD81:1,10FDDA:2,D00034:2', poke='350:10FDAF:02', force=force, at='394:10FD81:1')
        self.assertEqual(run.starts(), self.CALLS, 'PLAYER_START, D0')
        self.assertEqual(run.written(0x10FDB4), self.CALLS, 'BIOS_START_FLAG, written once for each')
        self.assertEqual(run.calls, [ENTRY] + [(frame, PLAYER_START, 2) for frame, _ in self.CALLS])
        self.assertEqual([run.written(cell) for cell in (0x10FD81, 0x10FDDA, 0x10FDDB, 0xD00034, 0xD00035)], [[]] * 5)
        self.assertEqual(run.cells[(394, 0x10FD81)], b'\x02')

    def test_in_the_three_regions(self):
        for region in (JAPAN, US, EUROPE):
            with self.subTest(NAMES[region]):
                self.check(home(region, GAME))

    def test_when_the_program_holds_home(self):
        """The real menu, the board's bit at 0 (kind 1 of spec v5/80): the same."""
        self.check(built_cart_variant(GAME), force='380000:80:00')

    def test_credits_already_there(self):
        """98 in both cells, put there by the game: a Start takes none (T-70-2 holds the timer and the demo end)."""
        run = Run(self, CART, 350, home(EUROPE, GAME + '+CREDITS_98_TEST'), '320:start:3,330:start2:3', at='349:D00034:2')
        self.assertEqual((run.starts(), run.cells[(349, 0xD00034)].hex(' ')), ([(321, 1), (331, 2)], '98 98'))


@unittest.skipUnless(MAME, NO_MAME)
class Coins(unittest.TestCase):
    """T-70-2, §3: no credit, no COIN_SOUND, no DEMO_END, no timer, no request 3. The emulator keeps a coin from the board while its lockout is engaged, so in Home
    mode a pressed coin would prove nothing: LOCKOUTS_OFF makes the cartridge release them at its first entry, and at F the switches are forced down."""
    SWITCHES = ('coin', 'coin2', 'service')
    LOCKOUTS_OFF = '+LOCKOUTS_OFF_TEST'

    def nothing(self, variant: str, inputs: str, region: int = EUROPE, frames: int = 400, **options) -> Run:
        run = Run(self, CART, frames, home(region, variant), inputs, log='10FDDA:2,D00034:2', at=f'{frames - 1}:D00034:2', **options)
        self.assertEqual([call for call in run.calls if call[1] != USER], [])
        self.assertEqual({request for _, _, request in run.calls}, {2})
        self.assertEqual([run.written(cell) for cell in (0xD00034, 0xD00035, 0x10FDDA, 0x10FDDB)], [[]] * 4)
        self.assertEqual(run.cells[(frames - 1, 0xD00034)], b'\0\0')
        return run

    def test_in_the_demo_and_in_a_play(self):
        """Each switch alone, then the two coins together; from 355 on a game is being played."""
        inputs = ','.join(f'{start + 6 * i}:{switch}:3' for start in (320, 360) for i, switch in enumerate((*self.SWITCHES, 'coin', 'coin2')))
        for region in (JAPAN, US, EUROPE):
            with self.subTest(NAMES[region]):
                self.assertEqual(self.nothing(GAME + self.LOCKOUTS_OFF, f'{inputs},345:coin:3,345:coin2:3', region, poke='355:10FDAF:02').calls, [ENTRY])

    def test_at_f(self):
        """Down at every reading, so a coin at F in Arcade mode (v5/60 §2)."""
        for variant in (GAME, SHORT):
            for bit, switch in enumerate(self.SWITCHES):
                with self.subTest(variant=variant, switch=switch):
                    self.assertEqual(self.nothing(variant, '', frames=330, force=f'320001:{1 << bit:02X}:00').calls, [ENTRY])

    def test_in_request_0(self):
        for variant in (GAME, SHORT):
            with self.subTest(variant):
                run = self.nothing(variant + '+SLOW_INIT_TEST' + self.LOCKOUTS_OFF, '305:coin:2,309:coin2:2,313:service:2', frames=360)
                self.assertEqual(len(run.calls), 1)

    def test_between_two_requests(self):
        """In our own frames after a demo's return (342): the next request is 2."""
        self.assertEqual(self.nothing(GAME + '+RETURN_TEST' + self.LOCKOUTS_OFF, '343:coin:3', frames=370).calls, [ENTRY, (346, USER, 2)])

    def test_credits_the_game_writes_itself(self):
        """98 in both cells in the demo, BIOS_TITLE_MODE 0: no DEMO_END, and the timer, given one second, does not count; the request after its return is 2."""
        run = Run(self, CART, 460, home(EUROPE, GAME + '+CREDITS_98_TEST'), poke='330:10FDDA:01', at='459:10FDDA:2,459:D00034:2')
        self.assertEqual((run.calls, run.cells[(459, 0x10FDDA)].hex(' '), run.cells[(459, 0xD00034)].hex(' ')), ([ENTRY], '01 00', '98 98'))
        run = Run(self, CART, 370, home(EUROPE, GAME + '+CREDITS_98_TEST+RETURN_TEST'), poke='330:10FDAF:02')
        self.assertEqual({request for _, _, request in run.calls}, {2}, run.calls)
        self.assertEqual(len(run.calls), 2)


@unittest.skipUnless(MAME, NO_MAME)
class CoinLockouts(unittest.TestCase):
    """T-70-2, §3: both lockouts engaged at the init and never released: a first boot, a later one, a game that starts the machine again."""

    def writes(self, variant: str, frames: int, **options) -> list[tuple[int, str]]:
        lines = Run(self, CART, frames, home(EUROPE, variant), log=f'{Lockouts.RELEASE},{Lockouts.ENGAGE}', **options).lines
        return [(int(line.split()[0]), line.split()[3]) for line in lines if ' W r ' in line]

    def test_never_released(self):
        for boots in (1, 2):
            with self.subTest(boots=boots):
                writes = self.writes(GAME, 350, boots=boots)
                self.assertEqual([register for _, register in writes], ['3800E5', '3800E7'])
                self.assertLess(writes[-1][0], 20, 'at the init')

    def test_a_jump_to_the_init_entry(self):
        writes = self.writes('EYECATCH_TEST+JUMP_INIT_TEST', 610)
        self.assertEqual([w for w in writes if w[0] > 100], [(304, '3800E5'), (304, '3800E7')])


@unittest.skipUnless(MAME, NO_MAME)
class NotYet(unittest.TestCase):
    """T-70-3, §2: a Start that no call takes, then or later."""

    def test_while_the_first_calls_are_counted(self):
        """The first nine calls (303 to 311) count $10FEE1 down: a Start read in one of them is lost, one read in the tenth (312) or later is taken."""
        for first in (302, 303):
            with self.subTest(first=first):
                presses = range(first, 322, 2)
                run = Run(self, CART, 340, home(EUROPE, GAME), ','.join(f'{frame}:start:1' for frame in presses))
                self.assertEqual(run.starts(), [(frame + 1, 1) for frame in presses if frame + 1 >= 312])

    def test_in_a_system_int1_call(self):
        """SYSTEM_INT1 serves the frames 303 to 362: the cells show the press, no call comes, not even for a button held until SYSTEM_IO serves."""
        run = Run(self, CART, 390, home(EUROPE, GAME + '+INT1_FIRST_TEST'), '320:start:3,330:start2:3,350:start:30', at='322:10FDAC:2,332:10FDAC:2')
        self.assertEqual([run.cells[(frame, 0x10FDAC)].hex(' ') for frame in (322, 332)], ['01 01', '04 04'])
        self.assertEqual(run.calls, [ENTRY])

    def test_in_request_0(self):
        for hold in (3, 60):
            with self.subTest(hold=hold):
                run = Run(self, CART, 390, home(EUROPE, GAME + '+SLOW_INIT_TEST'), f'310:start:{hold}')
                self.assertEqual(([slot for _, slot, _ in run.calls], run.starts()), ([USER], []))

    def test_held_from_power_on(self):
        """No edge, until it is let go and pressed again."""
        run = Run(self, CART, 390, home(EUROPE, GAME), '0:start:350,360:start:3')
        self.assertEqual(run.starts(), [(361, 1)])


@unittest.skipUnless(MAME, NO_MAME)
class CreditServices(unittest.TestCase):
    """T-70-4, §4: CREDIT_CHECK and CREDIT_DOWN write nothing and keep every register."""

    def test_both(self):
        known = b''.join(bytes([value] * 4) for value in (*range(0xD0, 0xD8), *range(0xA0, 0xA7)))
        for region in (EUROPE, US):
            with self.subTest(NAMES[region]):
                out = scratch(self)
                record = run_harness(out, CART, 320, peek='100700:17,100720:60,100760:60', roms=home(region, 'HOME_SERVICES_TEST'),
                                     extra=('--write-log', '10FDB0:2,D00034:2,10FD81:1', '--log-from', '300'))['peek']
                self.assertEqual(record[0x100700][:12].hex(' ', 2), '0101 0001 0100 0101 0001 0100', 'BIOS_USER_MODE 1, then 2; no credit')
                self.assertEqual(record[0x100700][12:].hex(' '), '02 02 01 01 00', 'CREDIT_DOWN: the credits, the requests, BIOS_SYSRET_STATUS')
                self.assertEqual((record[0x100720], record[0x100760]), (known, known))
                ours = [line for line in (out / 'entries.txt').read_text().splitlines() if ' W r ' in line and line.split()[3] != '10FD81']
                self.assertEqual(ours, [], 'nothing written there by our ROM from the entry on')


@unittest.skipUnless(MAME, NO_MAME)
class Select(unittest.TestCase):
    """T-70-5, §5: Select 1 is bit 1 and Select 2 bit 3 of the four cells, beside Start; the edge lasts one call. (The harness makes a press of Select on what the
    68000 reads: read in its own frame, where MAME's buttons are read in the next one. So it is given one frame later here, for the same reading.)"""
    maxDiff = None
    INPUTS = '321:select:5,331:select2:5,341:select:5,341:select2:5,351:select:5,350:start:5,361:select:16,366:start:5'
    HELD = {320: 0b0010, 330: 0b1000, 340: 0b1010, 350: 0b0011}
    FRAMES = [frame + after for frame in HELD for after in (2, 3, 7)]

    def cells(self, run: Run) -> list[bytes]:
        for frame in self.FRAMES:
            self.assertEqual(run.cells[(frame, 0x10FDAC)], run.cells[(frame, 0x10FEDC)], f'{frame}: the copies')
        return [run.cells[(frame, 0x10FDAC)] for frame in self.FRAMES]

    def expected(self, mask: int) -> list[bytes]:
        return [cells for held in self.HELD.values() for cells in (bytes((held & mask,) * 2), bytes((held & mask, 0)), b'\0\0')]

    def test_the_cells_and_no_call(self):
        """A Start pressed with Select, or while it is held, gives 01 and one call; Select gives none."""
        run = Run(self, CART, 390, home(EUROPE, GAME), self.INPUTS, at=cells_at([*self.FRAMES, 368]), log='10FDB4:1')
        self.assertEqual(self.cells(run), self.expected(0b1111))
        self.assertEqual(run.cells[(368, 0x10FDAC)].hex(' '), '03 01')
        self.assertEqual((run.starts(), run.written(0x10FDB4)), ([(351, 1), (367, 1)],) * 2)
        self.assertEqual(run.calls, [ENTRY, (351, PLAYER_START, 2), (367, PLAYER_START, 2)])

    def test_in_system_int1(self):
        run = Run(self, CART, 390, home(EUROPE, GAME + '+INT1_TEST'), self.INPUTS, at=cells_at(self.FRAMES))
        self.assertEqual((self.cells(run), run.calls), (self.expected(0b1111), [ENTRY]))

    def test_held_from_power_on(self):
        """As Start: held, no edge."""
        run = Run(self, CART, 330, home(EUROPE, GAME), '0:select:350,0:select2:350', at=cells_at((301, 304, 320)))
        self.assertEqual([run.cells[(frame, 0x10FDAC)].hex(' ') for frame in (301, 304, 320)], ['0a 00'] * 3)

    def test_arcade_mode(self):
        """The same presses: the bits stay 0."""
        run = Run(self, CART, 390, in_region(EUROPE, GAME), self.INPUTS, at=cells_at(self.FRAMES))
        self.assertEqual((self.cells(run), run.calls), (self.expected(0b0101), [ENTRY]))


@unittest.skipUnless(MAME, NO_MAME)
class Returns(unittest.TestCase):
    """T-70-6, §3: after a demo and after a play, request 2 at the frame of v5/40 (the same as in Arcade mode without a credit); a Start then calls PLAYER_START."""

    def entries(self, roms, poke: str) -> tuple[list[int], list[tuple[int, int, int]]]:
        out = scratch(self)
        run_harness(out, CART, 385, roms=roms, inputs='370:start:3', watch=SLOTS, extra=('--returns',) + (('--poke-at', poke) if poke else ()))
        calls = [tuple(int(word, base) for word, base in zip(line.split(), (10, 16, 16))) for line in (out / 'watch.txt').read_text().splitlines()]
        returns = [int(line.split()[0]) for line in (out / 'returns.txt').read_text().splitlines() if line.strip() and int(line.split()[1], 16)]
        return returns, [call for call in calls if call[0] > returns[0]]

    def test_the_request_and_the_start(self):
        for variant in (GAME, SHORT, GAME + '+KEEP_TEST+KEEP_4K_TEST'):
            for poke in ('', '330:10FDAF:02'):
                with self.subTest(variant=variant, play=bool(poke)):
                    returns, calls = self.entries(home(EUROPE, variant + '+RETURN_TEST'), poke)
                    self.assertEqual([(slot, request) for _, slot, request in calls], [(USER, 2), (PLAYER_START, 2)], calls)
                    self.assertEqual(calls[1][0], 371)
                    arcade = self.entries(in_region(EUROPE, variant + '+RETURN_TEST'), poke)
                    self.assertEqual((returns, calls[:1]), arcade, 'as in Arcade mode, where this Start is refused')


@unittest.skipUnless(MAME, NO_MAME)
class HowToPlay(unittest.TestCase):
    """T-70-9, §5a: the call returns in its own frame, the registers as at the call; between the two our ROM writes nothing to $10FD80, REG_SOUND, the ROM switches
    and the video chip. The cartridge marks the two moments at $100110: 1 inside the call, 2 after it."""
    LOG = '100110:1,10FD80:1,320000:1,3A0000:32,3C0000:16'

    def call(self, roms) -> tuple[list[tuple[int, str]], list[str], bytes]:
        """The marks with their frames, our ROM's writes between them, the registers after the call."""
        out = scratch(self)
        record = run_harness(out, CART, 330, roms=roms, peek='100120:60', extra=('--write-log', self.LOG, '--log-from', '299'))['peek'][0x100120]
        lines = [line.split() for line in (out / 'entries.txt').read_text().splitlines()]
        at = [i for i, line in enumerate(lines) if line[3] == '100110']
        between = lines[at[0] + 1:at[1] if len(at) > 1 else None]
        return [(int(lines[i][0]), lines[i][4]) for i in at], [' '.join(line) for line in between if line[2] == 'r'], record

    def test_it_returns_at_once(self):
        known = b''.join(bytes([value] * 4) for value in (*range(0xD0, 0xD8), *range(0xA0, 0xA7)))
        for variant, frame in (('HOW_TO_PLAY_TEST', 300), ('HOW_TO_PLAY_TEST+HTP_REQ2_TEST', 302)):
            for region in (JAPAN, US, EUROPE):
                with self.subTest(variant=variant, region=NAMES[region]):
                    self.assertEqual(self.call(home(region, variant)), ([(frame, '01'), (frame, '02')], [], known))

    def test_arcade_mode(self):
        """The control: the same call, our screen; it has not returned 30 frames later."""
        marks, ours, _ = self.call(in_region(EUROPE, 'HOW_TO_PLAY_TEST'))
        self.assertEqual(marks, [(300, '01')])
        self.assertEqual({line.split()[3] for line in ours} & {'10FD80', '320000', '3A000B', '3C0002'}, {'10FD80', '320000', '3A000B', '3C0002'})


# --------------------------------------------------------------------------------------------------- the games, the real menu
SCREEN = f'{ENTER},30:down:3,40:a:3,60:down:3'  # the menu, its screen « Region and mode », the line of the mode
LEAVE = '100:b:3,115:b:3,130:a:3'               # back, the first line, the game started
CHOOSE_HOME = f'{SCREEN},70:right:3,{LEAVE}'
CHOOSE_ARCADE = CHOOSE_HOME                     # two values, whose ends meet
OUR_WORDS = ('HOW TO PLAY', 'PRESS A TO GO ON', 'NeoFree BIOS')         # of HOW_TO_PLAY's screen (src/htp_picture.s)


@unittest.skipIf(why_skip(), why_skip())
class Games(unittest.TestCase):
    """T-70-7 to T-70-9: a machine that remembers its mode, no coin."""
    maxDiff = None

    def setUp(self):
        self.machine = Path(tempfile.mkdtemp(prefix='neo-open-bios-s10-home-'))
        self.addCleanup(shutil.rmtree, self.machine, True)
        self.on = False

    def boot(self, game: str, frames: int, inputs: str = '') -> list[tuple[int, int, int]]:
        """One power-on of the machine: the slots called, from the first entry of request 2 on; each PLAYER_START's request replaced by its D0. Then in `asked`, the
        frames of the game's calls of HOW_TO_PLAY, `switches`, the ROM switches from 310 on, and `text`, the fix map's last picture as characters."""
        if not (Path(ROMS) / f'{game}.zip').exists():
            self.skipTest(f'{ROMS} holds no {game}.zip')
        entries = self.machine / 'entries.txt'
        entries.unlink(missing_ok=True)
        result = run_harness(self.machine, game, frames, roms=f'{system_only()};{Path(ROMS).resolve()}', inputs=inputs, watch=SLOTS, peek='10FD82:1', vram='7000:1280',
                             extra=('--regs-at', '128', '--entry-log', 'C00474', '--z80log', '--clock', 'none'), keep_home=self.on)
        self.on = True
        self.mode = result['peek'][0x10FD82][0]
        lines = entries.read_text().splitlines() if entries.exists() else []
        self.asked = [int(line.split()[0]) for line in lines if line.split()[1] == 'E']
        events = [line.split() for line in (self.machine / 'z80.txt').read_text().splitlines() if line.strip()]
        self.switches = [(int(frame), what) for frame, what, *_ in events if what in ('BRDFIX', 'CRTFIX') and int(frame) > 310]
        words = result['vram'][0x7000]
        self.text = '\n'.join(''.join(chr(words[x * 32 + y] & 0xFF) for x in range(40)) for y in range(32))
        d0 = [int(line.split('D0=')[1][:8], 16) for line in lines if ' REGS 000128 ' in line]
        return [(frame, slot, d0.pop(0) if slot == PLAYER_START else request) for frame, slot, request in result['watch'] if request or slot != USER]

    def remembers_home(self, game: str) -> int:
        """The mode chosen in the menu, then the machine switched off; the first entry of request 2 of the next power-on."""
        self.boot(game, 340, CHOOSE_HOME)
        self.assertEqual(self.mode, 0)
        calls = self.boot(game, 340)
        self.assertEqual(self.mode, 0)
        return calls[0][0]

    def check(self, game: str):
        """Start 1 then Start 2; the machine switched off and on: Start 2 then Start 1. Player 2 alone starts alone."""
        entry = self.remembers_home(game)
        start = entry + 420
        for first, second, players in (('start', 'start2', (1, 2)), ('start2', 'start', (2, 1))):
            with self.subTest(first=first):
                calls = self.boot(game, start + 230, f'{start}:{first}:6,{start + 200}:{second}:6')
                self.assertEqual(calls, [(entry, USER, 2), (start + 1, PLAYER_START, players[0]), (start + 201, PLAYER_START, players[1])])

    def test_t70_7_mslug(self):
        self.check('mslug')

    def test_t70_7_kof98(self):
        self.check('kof98')

    def test_t70_7_nam1975_again_after_the_game_over(self):
        """The play ends by itself, request 2 again, and a Start plays again."""
        entry = self.remembers_home('nam1975')
        start = entry + 420
        calls = self.boot('nam1975', 5320, f'{start}:start:6,{start + 200}:start2:6,5300:start:6')
        self.assertEqual(calls[:3], [(entry, USER, 2), (start + 1, PLAYER_START, 1), (start + 201, PLAYER_START, 2)])
        self.assertEqual([(slot, value) for _, slot, value in calls[3:]], [(USER, 2), (PLAYER_START, 1)], calls)
        self.assertEqual(calls[4][0], 5301)

    def no_screen(self):
        self.assertTrue(self.asked, 'the game has called HOW_TO_PLAY')
        self.assertEqual(self.switches, [], 'the cartridge keeps its fix and Z80 ROMs')
        for words in OUR_WORDS:
            self.assertNotIn(words, self.text)

    def test_t70_9_nam1975(self):
        """No screen of ours: the second player's Start, ten frames after the first one, joins the game."""
        entry = self.remembers_home('nam1975')
        start = entry + 420
        for first, second, players in (('start', 'start2', (1, 2)), ('start2', 'start', (2, 1))):
            for look in (480, 700):
                with self.subTest(first=first, look=look):
                    calls = self.boot('nam1975', entry + look, f'{start}:{first}:6,{start + 10}:{second}:6')
                    self.assertEqual(calls, [(entry, USER, 2), (start + 1, PLAYER_START, players[0]), (start + 11, PLAYER_START, players[1])])
                    self.no_screen()

    def test_t70_9_bstars(self):
        entry = self.remembers_home('bstars')
        for look in (480, 700):
            with self.subTest(look=look):
                self.assertEqual(self.boot('bstars', entry + look, f'{entry + 420}:start:6'), [(entry, USER, 2), (entry + 421, PLAYER_START, 1)])
                self.no_screen()

    def test_t70_9_nam1975_in_arcade_mode(self):
        """A fresh machine, coins: our screen as ever, 982 frames from the call to the cartridge's ROMs again (v2/12 §6, v3/21) without a press."""
        self.boot('nam1975', 1100, '600:coin:6,640:coin:6,700:start:6')
        self.assertEqual(self.mode, 0x80)
        for words in OUR_WORDS:
            self.assertIn(words, self.text)
        self.on = False
        self.boot('nam1975', 1750, '600:coin:6,640:coin:6,700:start:6')
        called = self.asked[0]
        self.assertEqual([s for s in self.switches if s[0] >= called], [(called + 1, 'BRDFIX'), (called + 982, 'CRTFIX')])

    def test_t70_8_back_to_arcade(self):
        """Arcade chosen again in the menu, then the next power-on: Start alone does nothing; a coin and Start begin the game, as ever."""
        entry = self.remembers_home('mslug')
        self.boot('mslug', 340, CHOOSE_ARCADE)
        self.assertEqual(self.mode, 0x80)
        start = entry + 420
        calls = self.boot('mslug', start + 230, f'{start}:start:6,{start + 60}:coin:6,{start + 200}:start:6')
        self.assertEqual(self.mode, 0x80)
        coin = start + 61
        self.assertEqual(calls, [(entry, USER, 2), (coin, COIN_SOUND, 2), (coin, DEMO_END, 2), (coin + 7, USER, 3), (start + 201, PLAYER_START, 1)],
                         'request 3 seven frames after the coin, as in spec/observations/start/mslug.json')


if __name__ == '__main__':
    unittest.main()
