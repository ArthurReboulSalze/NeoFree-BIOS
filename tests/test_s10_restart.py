"""Spec v5/50 §2b (spec-v5.39, v5.40), T-50-9: a game that restarts the machine in its first request 0 comes back at once: no second opening, no second menu.

On our own test cartridge, whose request 0 stops serving the watchdog (WATCHDOG_TEST) or jumps to an init entry (JUMP_IN_INIT_TEST), then on two games
(skipped without NEO_OPEN_BIOS_ROMS). MENU_BOOT is watched by its registers (`D3.b`, `D1`), the opening by its bytes to the board's Z80 program, $20-$3F.
Skipped when NEO_OPEN_BIOS_MAME is not set, but for the comparison tool's own rule. MIT licence, see ../LICENSE."""
from __future__ import annotations

import unittest
from pathlib import Path

from f_util import ENTER
from s2_util import MAME, NO_MAME, built_cart_variant, read_png, symbol
from test_s6_panel import ROMS, system_only, why_skip
from test_s7_services import CART, commands, users, z80_events
from test_s10_coins import GAME, SHORT
from test_s10_kinds import ARCADE, CONSOLE, HELD, Board

from compare_signatures import AFTER_RESTART, FIRST_BOOT, LATER_BOOT, check_same_restart, check_short_start, compare

RESTARTS = '+WATCHDOG_TEST'
OPENING = (0, 292)                               # MENU_BOOT's D3.b and D1 at an ordinary boot: the frames up to F - 6, less those counted since init
AT_ONCE = (1, 0)                                 # and after a game's own restart
DRAWS = 0xD0F010                                 # 16 bytes: which opening, tune and colours come next (spec/features/06 §5)
STEPS = '380065:1,D00034:1,D00108:1'             # what our ROM writes at F - 2 (not in Home mode: spec v5/70 §3), F - 4 and F - 1
#: our menu, already open: its screen « Region and mode », the USA, the line of the mode, Home; back, the next line, the game's settings: the first, a time, one second
#: more; back, the first line, the game started (tests/test_s10_home.py, test_f3_settings.py)
CHOICES = '30:down:3,40:a:3,60:left:3,75:down:3,90:right:3,110:b:3,120:down:3,130:a:3,150:right:3,165:b:3,180:b:3,195:a:3'
SHOWN = 2                                        # the harness's picture of frame n shows frame n - SHOWN


class Boot:
    """One power-on: `entries` of USER (frame, request), our `mark` at each, the machine's `resets`, what MENU_BOOT was `told` (D3.b, D1) at each boot, the core's
    bytes `sent` to the Z80, the frames of the `opening`'s own, our `steps` (frame, address), and the `choices` at each entry: the mode and the region, the settings."""

    def __init__(self, board: Board, roms, frames: int, kind: int = ARCADE, game: str = CART, extra: tuple[str, ...] = (), **options):
        for name in ('resets.txt', 'z80.txt'):
            (board.out / name).unlink(missing_ok=True)
        for old in board.out.glob('frame-*.png'):
            old.unlink()
        mark = symbol('OUR_INIT_MARK')
        self.result = board.boot(kind, game, roms, frames, watch='000122', **options,
                                 extra=('--z80log', '--entry-log', '122', '--entry-cells', f'{mark:X}:10,10FD82:2,10FD84:16', '--regs-at', 'C10000', '--write-log', STEPS, '--log-from', '0', *extra))
        self.entries, lines = users(self.result), board.lines()
        found = [dict(field.split('=') for field in line[2:]) for line in lines if line[1] == 'E']
        self.mark = [bytes.fromhex(cells[f'{mark:06X}']) for cells in found]
        self.choices = [(cells['10FD82'], cells['10FD84']) for cells in found]
        told = [{field[:2]: int(field[3:], 16) for field in line if field[:3] in ('D1=', 'D3=')} for line in lines if line[1:3] == ['REGS', 'C10000']]
        self.told = [(registers['D3'] & 0xFF, registers['D1']) for registers in told]
        self.steps = sorted({(int(line[0]), line[3]) for line in lines if line[1:3] == ['W', 'r'] and int(line[0]) > 100})
        self.resets = [int(line[0]) for line in board.lines('resets.txt')]
        events = z80_events(board.out)
        self.sent = commands(events)
        self.opening = [frame for frame, event, value in events if event == 'snd-r' and 0x20 <= int(value, 16) <= 0x3F]

    def colours(self) -> dict[int, set[bytes]]:
        """The colours of each picture taken."""
        return {frame: set(map(bytes, zip(*[iter(read_png(path)[2])] * 3))) for frame, path in self.result['snap'].items()}


@unittest.skipUnless(MAME, NO_MAME)
class AfterTheGamesRestart(unittest.TestCase):
    maxDiff = None

    def assert_at_once(self, boot: Boot, since: int, margin: int = 3, home: bool = False, jump: bool = False):
        """The second boot of a run: request 2 AFTER_RESTART frames after `since`, the steps of a boot without request 0 at their distances (v3/21 rule 4, v3/20 §3), no
        opening. Nothing else goes to the Z80 from the restart on, but after a `jump`: our program put back at once, with $01 and $03 (v3/21 rule 7)."""
        self.assertEqual([request for _, request in boot.entries], [0, 2], boot.entries)
        entry = boot.entries[1][0]
        self.assertAlmostEqual(entry, since + AFTER_RESTART, delta=margin)
        self.assertEqual(boot.told, [OPENING, AT_ONCE])
        sent = [(frame, value) for frame, value in boot.sent if frame >= since]
        if jump:
            self.assertEqual([value for _, value in sent[:2]], ['01', '03'])
            self.assertLess(sent[1][0], since + 3)
            sent = sent[2:]
        self.assertEqual([(frame - entry, value) for frame, value in sent], [(-4, '01'), (-2, '03'), (-1, '03')])
        self.assertEqual([(frame - entry, address) for frame, address in boot.steps if since <= frame < entry],
                         [(-4, 'D00034'), *([] if home else [(-2, '380065')]), (-1, 'D00108')])
        self.assertTrue(boot.opening, 'the control: the first boot has its opening')
        self.assertLess(max(boot.opening), FIRST_BOOT)

    def assert_ordinary(self, boot: Boot, request: int, frame: int = LATER_BOOT):
        self.assertEqual((boot.entries, boot.told), ([(frame, request)], [OPENING]))
        self.assertTrue(boot.opening)

    def test_the_entry(self):
        """$114 = 0 and 1, an arcade board and one whose program holds Home."""
        for variant in (SHORT, GAME):
            for kind in (ARCADE, HELD):
                with self.subTest(variant=variant, kind=kind):
                    boot = Boot(Board(self), built_cart_variant(variant + RESTARTS), 340, kind)
                    self.assertEqual((len(boot.resets), boot.entries[0]), (1, (FIRST_BOOT, 0)))
                    self.assert_at_once(boot, boot.resets[0], home=kind == HELD)

    def test_a_black_picture_before_it(self):
        """Request 0 makes every colour white: black from the frame after the restart to the entry, in both builds (in `observed`, its first 12 frames and its last)."""
        black, white = {bytes(3)}, {b'\xFF' * 3}
        for variant, start, first in ((SHORT, 'short', FIRST_BOOT), (GAME, 'short', FIRST_BOOT), (GAME, 'observed', 280)):
            with self.subTest(variant=variant, start=start):
                frames = [*range(first - 1, first + 22), first + 8 + 240, first + 8 + 241]
                boot = Boot(Board(self), built_cart_variant(variant + '+WHITE_TEST' + RESTARTS, start), 560, snap=','.join(str(frame + SHOWN) for frame in frames))
                (reset,), entry, colours = boot.resets, boot.entries[1][0], boot.colours()
                seen = {frame: colours[frame + SHOWN] for frame in frames}
                self.assertEqual((seen[first - 1], seen[first], seen[first + 1], seen[reset - 1]), (black, black | white, white, white), 'the control: white in request 0')
                looks = [frame for frame in frames if reset < frame <= entry]
                self.assertGreater(len(looks), 11)
                self.assertEqual({frame: seen[frame] for frame in looks}, {frame: black for frame in looks})

    def test_the_next_power_on_and_a_power_cut_in_request_0(self):
        """The machine knows the game: no request 0; and its opening, the mark being lost with the power."""
        for name, frames, resets in (('after a restart', 340, 1), ('cut in request 0', 305, 0)):
            with self.subTest(name):
                board, roms = Board(self), built_cart_variant(SHORT + RESTARTS)
                self.assertEqual(len(Boot(board, roms, frames).resets), resets)
                self.assert_ordinary(Boot(board, roms, 310), 2)

    def test_a_restart_once_request_0_has_returned(self):
        """The watchdog in request 2: an ordinary boot, 300 frames from it."""
        boot = Boot(Board(self), built_cart_variant(SHORT + '+WATCHDOG_2_TEST'), 640)
        reset, = boot.resets
        self.assertEqual(boot.entries, [(300, 0), (302, 2), (reset + LATER_BOOT, 2)])
        self.assertEqual(boot.told, [OPENING, OPENING])
        self.assertTrue([frame for frame in boot.opening if frame > reset])

    def test_a_jump_to_an_init_entry(self):
        """In request 0: as a restart, counted from the jump, though the machine is not reset."""
        for variant in (SHORT, GAME):
            with self.subTest(variant=variant):
                boot = Boot(Board(self), built_cart_variant(variant + '+JUMP_IN_INIT_TEST'), 340)
                self.assertEqual(boot.resets, [])
                self.assert_at_once(boot, FIRST_BOOT, jump=True)

    def test_restart_in_our_menu(self):
        """As a power-on: an opening, the entry at its frame from the jump (somewhere in the frames 60 to 63)."""
        boot = Boot(Board(self), built_cart_variant(SHORT), 380, inputs=f'{ENTER},40:up:3,50:up:3,60:a:3')
        self.assertEqual(boot.told, [OPENING, OPENING])
        self.assertTrue([frame for frame in boot.opening if frame > 64])
        self.assertEqual(boot.entries[0][1], 0)
        self.assertAlmostEqual(boot.entries[0][0], 62 + FIRST_BOOT, delta=3)

    def test_the_menu_opens_once(self):
        """The menu open at the power-on, by board switch 1 or by the test switch, both still on through the restart; the USA, Home and a setting
        of the game (11:22 made 11:23) chosen there: it does not open again, and the game comes back with them."""
        roms = built_cart_variant('SOFT_DIP_TEST+' + SHORT + RESTARTS)
        for name, inputs, extra in (('board switch 1', '', ('--dips', '1')), ('the test switch', ',0:test:400', ())):
            with self.subTest(name):
                boot = Boot(Board(self), roms, 340, inputs=CHOICES + inputs, extra=extra)
                self.assertEqual((len(boot.resets), boot.told), (1, [OPENING, AT_ONCE]))
                self.assertEqual([request for _, request in boot.entries], [0, 2])
                self.assertAlmostEqual(boot.entries[1][0], boot.resets[0] + AFTER_RESTART, delta=3)
                self.assertEqual(boot.choices, [('0001', '112333445566' + '09080706050403020100')] * 2)
                self.assertEqual(boot.opening, [])

    def test_nothing_is_drawn_from_the_order_of_the_openings(self):
        board = Board(self)
        boot = Boot(board, built_cart_variant(SHORT + RESTARTS), 340, extra=('--peek-at', f'304:{DRAWS:X}:16'), peek=f'{DRAWS:X}:16')
        self.assert_at_once(boot, boot.resets[0])
        before = bytes.fromhex(board.lines('peekat.txt')[0][2])
        self.assertNotEqual(before, bytes(16), 'the control: the first opening wrote them')
        self.assertEqual(boot.result['peek'][DRAWS], before)

    def test_the_mark(self):
        """Whole at every entry with request 0, at none with another; with one byte of the eight changed, or one of the game's number after them, an ordinary boot."""
        whole, number = b'InR0NeoF', b'\xFF\xFE'                  # and the number of our test cartridge, but for one variant
        for variant in (SHORT + RESTARTS, SHORT, SHORT + '+RETURN_TEST', GAME + '+JUMP_IN_INIT_TEST'):
            with self.subTest(variant=variant):
                boot = Boot(Board(self), built_cart_variant(variant), 390)
                self.assertGreater(len(boot.entries), 1)
                self.assertEqual(len(boot.mark), len(boot.entries))
                for (_, request), mark in zip(boot.entries, boot.mark):
                    self.assertEqual(mark[:8] == whole, request == 0, (request, mark))
                self.assertEqual(boot.mark[0][8:], b'\x7F\xFE' if 'RETURN_TEST' in variant else number)
        whole += number
        for i in range(10):
            with self.subTest(wrong=i):
                last = i == 9                                    # the number of another game, followed to its entry
                boot = Boot(Board(self), built_cart_variant(SHORT + RESTARTS), 620 if last else 330, extra=('--poke-at', f'304:{symbol("OUR_INIT_MARK") + i:X}:{whole[i] ^ 1:02X}'))
                reset, = boot.resets
                self.assertEqual((boot.told, boot.entries), ([OPENING, OPENING], [(FIRST_BOOT, 0)] + ([(reset + LATER_BOOT, 2)] if last else [])))
                if last:
                    self.assertTrue([frame for frame in boot.opening if frame > reset])

    def test_a_fault_in_request_0(self):
        """Our exception screen has erased the mark: a reset pressed there is an ordinary one."""
        mark = symbol('OUR_INIT_MARK')
        boot = Boot(Board(self), built_cart_variant('EXCEPTION_TEST'), 340, peek=f'{mark:X}:8')
        self.assertEqual((boot.resets, boot.entries, boot.mark[0][:8]), ([], [(FIRST_BOOT, 0)], b'InR0NeoF'), 'the control: whole at the entry')
        self.assertNotEqual(boot.result['peek'][mark], b'InR0NeoF')

    def test_a_cartridge_that_never_holds_a_place(self):
        """NGH 0: request 0 again, and the mark with it, as often as it restarts."""
        boot = Boot(Board(self), built_cart_variant(SHORT + '+NGH_ZERO_TEST' + RESTARTS), 350)
        self.assertGreaterEqual(len(boot.resets), 2)
        self.assertEqual(boot.entries[:3], [(300, 0), *((reset + AFTER_RESTART, 0) for reset in boot.resets[:2])])
        self.assertEqual(boot.told[:3], [OPENING, AT_ONCE, AT_ONCE])

    def test_the_observed_build(self):
        """The reference's frame, no opening: a black wait."""
        boot = Boot(Board(self), built_cart_variant(GAME + RESTARTS, 'observed'), 560)
        self.assertEqual(boot.entries, [(280, 0), (boot.resets[0] + 241, 2)])
        self.assertEqual(boot.told, [(0, 272), AT_ONCE])
        self.assertLess(max(boot.opening), 280)

    def test_a_home_console(self):
        """No mark there: every boot the same, its F too (spec v5/90 §1)."""
        boot = Boot(Board(self), built_cart_variant(SHORT + RESTARTS), 60, CONSOLE)
        self.assertGreaterEqual(len(boot.resets), 2)
        self.assertEqual({request for _, request in boot.entries}, {0})
        self.assertEqual({mark for mark in boot.mark}, {bytes(10)})
        self.assertEqual(set(boot.told), {(0, 0)})
        self.assertEqual(boot.entries[0][0], 5)
        for reset, (entry, _) in zip(boot.resets, boot.entries[1:]):
            self.assertAlmostEqual(entry - reset, 5, delta=1)


@unittest.skipIf(why_skip(), why_skip())
class Games(unittest.TestCase):
    def test_two_games(self):
        """blazstar and mslug3 on a fresh machine: one opening, the first entry of request 2 at once after the restart; an opening again at the next power-on."""
        for game in ('blazstar', 'mslug3'):
            with self.subTest(game):
                if not (Path(ROMS) / f'{game}.zip').exists():
                    self.skipTest(f'{ROMS} holds no {game}.zip')
                board, roms = Board(self), f'{system_only()};{Path(ROMS).resolve()}'
                boot = Boot(board, roms, 340, game=game)
                self.assertEqual((len(boot.resets), boot.told), (1, [OPENING, AT_ONCE]))
                self.assertEqual([request for _, request in boot.entries][:2], [0, 2])
                self.assertAlmostEqual(boot.entries[1][0], boot.resets[0] + AFTER_RESTART, delta=6)
                self.assertLess(max(boot.opening), FIRST_BOOT)
                later = Boot(board, roms, 310, game=game)
                self.assertEqual((later.resets, later.told, later.entries), ([], [OPENING], [(LATER_BOOT, 2)]))
                self.assertTrue(later.opening)


class TheComparison(unittest.TestCase):
    """The rule `tools/compare_signatures.py` holds our own start to."""

    def test_after_a_restart(self):
        for entry, reset, returned, right in ((320, 308, None, True), (326, 308, None, True), (327, 308, None, False), (608, 308, None, False),
                                              (300, None, None, True), (312, None, None, False), (640, 340, 302, True), (352, 340, 302, False)):
            with self.subTest(entry=entry, reset=reset, returned=returned):
                self.assertEqual(not check_short_start({'entry': entry, 'reset': reset, 'request0': 300 if reset else None, 'return0': returned}, 6, ''), right)
        for entry, right in ((408, True), (120, False)):
            with self.subTest('a reset and no request 0', entry=entry):
                self.assertEqual(not check_short_start({'entry': entry, 'reset': 108, 'request0': None, 'return0': None}, 6, ''), right)

    def test_on_both_sides_or_on_none(self):
        for theirs, ours in ((None, None), (340, 308), (None, 308), (340, None)):
            with self.subTest(theirs=theirs, ours=ours):
                self.assertEqual(not check_same_restart({'reset': theirs}, {'reset': ours}, ''), (theirs is None) == (ours is None))

    def test_the_whole_comparison_asks_it(self):
        """Two signatures equal but for a restart, or for a request 0 that returns, on one side: `compare` says it, on the boot concerned."""
        plain, restarted = {'entry': 302, 'request0': 300, 'reset': None, 'return0': 300}, {'entry': 320, 'request0': 300, 'reset': 308, 'return0': None}
        again = {'entry': 322, 'request0': 300, 'reset': 308, 'return0': 320}        # a second request 0, which returns
        later = {'entry': 300, 'request0': None, 'reset': None, 'return0': None}

        def signature(first: dict, second: dict) -> dict:
            boot = {'slots': [], 'cells': {}, 'nonblank_fix_tiles': 0}
            return {**boot, 'from_start': True, 'cell_names': {}, 'start': first, 'second_boot': {**boot, 'start': second}}

        for theirs, ours, says in (((plain, later), (plain, later), None), ((restarted, later), (restarted, later), None),
                                   ((plain, later), (restarted, later), 'the machine restarts'), ((restarted, later), (plain, later), 'the machine restarts'),
                                   ((plain, later), (plain, restarted), 'second boot: the machine restarts'), ((restarted, later), (again, later), 'request 0 returns')):
            with self.subTest(theirs=theirs, ours=ours):
                problems = compare(signature(*theirs), signature(*ours), 6)
                self.assertEqual([line[:len(says or '')] for line in problems], [says] if says else [], problems)


if __name__ == '__main__':
    unittest.main()
