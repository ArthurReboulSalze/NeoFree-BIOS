"""The three kinds of machine and the mark (spec v5/80): an arcade board, an arcade board whose program holds Home, a home console.

* T-80-1 to T-80-3 and T-80-6 on our own test cartridge, T-80-4 on games (skipped without NEO_OPEN_BIOS_ROMS), T-80-5 on the image and on a running machine.
* T-20-7 (spec v3/20, spec-v5.38): the four letters of $D00010 at the first entry of every boot, on the kinds that have backup RAM.
* A kind is what the reads of the emulated arcade board are forced to (§6): bit 7 of REG_STATUS_B alone, or with it the two words our ROM asks backup RAM for,
  or the two coin inputs it asks first (T-80-6).
Skipped when NEO_OPEN_BIOS_MAME is not set, but for the image. MIT licence, see ../LICENSE."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from f_util import ENTER
from s2_util import MAME, NO_MAME, ROOT, built, built_cart_variant, read_png, run_harness, symbol
from test_contract_core import roms_with_test_menu
from test_s6_panel import ROMS, system_only, why_skip
from test_s7_services import CART, peek_at, users
from test_s10_blocks import SIZES, pattern
from test_s10_coins import EUROPE, GAME, PLAYER_START, SHORT, SLOTS, USER, in_region
from test_s10_home import CHOOSE_HOME, home

from swap16 import swap16

ARCADE, HELD, CONSOLE = 0, 1, 2
#: --force-read for each kind (spec v5/80 §6)
FORCE = {ARCADE: '', HELD: '380000:80:00', CONSOLE: '380000:80:00,D02400:FF:00,D02402:FF:00'}
MARK = bytes.fromhex('4E65 6F46 7265 6500 0003 0001')           # §5: at $600 of the image
MENU_BLOCK = 0xF000                              # the menu's part of backup RAM, from $D00000 on
DRAWS = range(0xF010, 0xF020)                    # what the opening writes there at every boot (spec/features/06 §5)
ASKED = bytes.fromhex('A55A 5AA5')


class Board:
    """A machine and its battery: power-ons one after the other in one folder, each as the kind asked."""

    def __init__(self, case: unittest.TestCase):
        self.out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s10-kinds-'))
        case.addCleanup(shutil.rmtree, self.out, True)
        self.used = False

    def boot(self, kind: int, game: str, roms, frames: int, *, extra: tuple[str, ...] = (), force: str = '', **options) -> dict:
        for name in ('entries.txt', 'writemap.txt', 'readmap.txt', 'peekat.txt', 'returns.txt', 'z80.txt'):
            (self.out / name).unlink(missing_ok=True)
        forced = ('--force-read', force or FORCE[kind]) if force or FORCE[kind] else ()
        result = run_harness(self.out, game, frames, roms=roms, keep_home=self.used, extra=(*forced, *extra), **options)
        self.used = True
        return result

    def lines(self, name: str = 'entries.txt') -> list[list[str]]:
        path = self.out / name
        return [line.split() for line in path.read_text().splitlines() if line.strip()] if path.exists() else []

    def saved(self) -> bytes:
        """The board's battery-backed RAM as the power-off left it, from $D00000 on."""
        file, = [p for p in (self.out / '_home' / 'nv').rglob('*') if p.is_file() and p.stat().st_size == 0x10000]
        return swap16(file.read_bytes())

    def save(self, data: bytes) -> None:
        """The same, changed between two power-ons."""
        file, = [p for p in (self.out / '_home' / 'nv').rglob('*') if p.is_file() and p.stat().st_size == 0x10000]
        file.write_bytes(swap16(bytes(data)))


@unittest.skipUnless(MAME, NO_MAME)
class TheKind(unittest.TestCase):
    """T-80-1, §1 to §3: our cell, what MENU_BOOT is told, the mode the game sees."""
    maxDiff = None

    def look(self, board: Board, kind: int, roms, frames: int = 310) -> tuple[list[int], int, int]:
        """(D2.b at each call of MENU_BOOT, our cell, $10FD82)"""
        cell = symbol('OUR_KIND')
        peek = board.boot(kind, CART, roms, frames, peek=f'{cell:X}:1,10FD82:1', extra=('--regs-at', 'C10000', '--log-from', '0'))['peek']
        told = [int(next(field for field in line if field.startswith('D2='))[3:], 16) & 0xFF for line in board.lines() if line[1:3] == ['REGS', 'C10000']]
        return told, peek[cell][0], peek[0x10FD82][0]

    def test_on_a_fresh_machine_and_on_a_used_one(self):
        """The menu says Arcade, or Home, whatever it is told: on kinds 1 and 2 the mode is Home all the same."""
        for menu, said in (('ARCADE_MENU', 0x80), ('', 0x00)):
            for kind, mode in ((ARCADE, said), (HELD, 0), (CONSOLE, 0)):
                board = Board(self)
                for machine in ('fresh', 'used'):
                    with self.subTest(menu=menu or 'home', kind=kind, machine=machine):
                        self.assertEqual(self.look(board, kind, roms_with_test_menu(menu, GAME)), ([kind], kind, mode))

    def test_one_machine_whose_program_changes_its_mind(self):
        """The machine starts again at each change (§3): it is asked again."""
        board = Board(self)
        for kind in (HELD, ARCADE, HELD, ARCADE):
            with self.subTest(kind=kind):
                self.assertEqual(self.look(board, kind, in_region(EUROPE, GAME)), ([kind], kind, 0 if kind else 0x80))

    def test_a_game_that_starts_the_machine_again(self):
        """A jump to an init entry, from request 2: asked again, the same answer."""
        for kind in (ARCADE, HELD):
            with self.subTest(kind=kind):
                self.assertEqual(self.look(Board(self), kind, in_region(EUROPE, SHORT + '+JUMP_INIT_TEST'), 620), ([kind, kind], kind, 0 if kind else 0x80))

    def asked(self, board: Board, kind: int) -> list[tuple[str, str]]:
        """What our ROM writes to its mark's place and to the lock of backup RAM up to frame 20: (address, byte), the byte left out for the lock."""
        board.boot(kind, CART, in_region(EUROPE, GAME), 20, extra=('--write-log', 'D02400:8,3A000D:1,3A001D:1', '--log-from', '0'))
        return [(line[3], '' if line[3].startswith('3A') else line[4]) for line in board.lines() if line[1:3] == ['W', 'r']]

    def test_the_four_writes(self):
        """§2: unlock, two words, lock, on a memory without our mark; nothing at all where the mark is read, nor on kind 0."""
        four = [('3A001D', ''), *((f'{0xD02400 + i:X}', f'{byte:02X}') for i, byte in enumerate(ASKED)), ('3A000D', '')]
        for kind in (HELD, CONSOLE):
            with self.subTest(kind=kind):
                board = Board(self)
                self.assertEqual(self.asked(board, kind)[:6], four)
                if kind == HELD:
                    self.assertEqual([write for write in self.asked(board, kind) if write[1]], [], 'the second power-on: our mark is there')
        self.assertNotEqual(self.asked(Board(self), ARCADE)[:6], four)

    def test_both_words_must_come_back(self):
        for silent in ('D02400:FF:00', 'D02401:FF:00', 'D02402:FF:00', 'D02403:FF:00'):
            with self.subTest(silent):
                peek = run_harness(Board(self).out, CART, 310, roms=in_region(EUROPE, GAME), peek=f'{symbol("OUR_KIND"):X}:1', extra=('--force-read', f'{FORCE[HELD]},{silent}'))['peek']
                self.assertEqual(peek[symbol('OUR_KIND')][0], CONSOLE)


@unittest.skipUnless(MAME, NO_MAME)
class TheCoinInputs(unittest.TestCase):
    """T-80-6, §2 step 0: with bit 7 at 0, coin 3 and coin 4 of $320001 are asked before the memory; here a memory that answers."""
    maxDiff = None
    COUNT = ('--regs-at', '320000', '--log-from', '0')      # a line for each read of $320000 or $320001 (this cartridge reads neither)
    ASKED = ('--read-map', '300000:3FFFFF,D00000:D0FFFF', '--write-map', '300000:3FFFFF,D00000:D0FFFF', *COUNT)

    @staticmethod
    def reads(board: Board) -> list[int]:
        """The frame of each read of $320000 or $320001 in a run made with COUNT; init is in frame 0."""
        return [int(line[0]) for line in board.lines() if line[1:3] == ['REGS', '320000']]

    def look(self, board: Board, inputs: int, variant: str = SHORT, frames: int = 60) -> tuple[int, int, list, set, set]:
        """(our cell, $10FD82, the entries, what our ROM read and wrote of the registers and of backup RAM); `inputs`: the bits of $320001 held at 0."""
        cell = symbol('OUR_KIND')
        result = board.boot(HELD, CART, in_region(EUROPE, variant), frames, force=FORCE[HELD] + (f',320001:{inputs:02X}:00' if inputs else ''),
                            peek=f'{cell:X}:1,10FD82:1', watch='000122', extra=self.ASKED)
        maps = []
        for name in ('readmap.txt', 'writemap.txt'):
            spans = [line[1].split('-') for line in board.lines(name) if line[0] == 'r']
            maps.append({address for first, last in spans for address in range(int(first, 16), int(last, 16) + 1)})
        return result['peek'][cell][0], result['peek'][0x10FD82][0], users(result), *maps

    def test_a_console_at_once(self):
        console = users(Board(self).boot(CONSOLE, CART, in_region(EUROPE, SHORT), 60, watch='000122'))
        self.assertEqual([request for _, request in console], [0, 2])
        for inputs in (0x08, 0x10, 0x18):
            for machine in ('fresh', 'used'):
                with self.subTest(inputs=hex(inputs), machine=machine):
                    board = Board(self)
                    if machine == 'used':
                        board.boot(ARCADE, CART, in_region(EUROPE, SHORT), 310)
                        saved = board.saved()
                        self.assertEqual(saved[0x2400:0x2407], b'NeoFree', 'the control: our mark is there')
                    kind, mode, entries, read, written = self.look(board, inputs)
                    self.assertEqual((kind, mode, entries), (CONSOLE, 0, console))
                    self.assertIn(0x320001, read)
                    self.assertNotIn(0x320000, read, 'as a byte')
                    self.assertEqual(self.reads(board), [0], 'once, in init')
                    self.assertEqual([f'{a:X}' for a in sorted(read | written) if a >= 0xD00000], [])
                    self.assertEqual(written & {0x3A001D, 0x3A000B}, set())
                    if machine == 'used':
                        self.assertEqual(board.saved(), saved)

    def test_the_other_bits_say_nothing(self):
        for inputs in (0x01, 0x02, 0x04, 0x20, 0x40, 0x80, 0xE7):
            with self.subTest(inputs=hex(inputs)):
                board = Board(self)
                kind, mode, entries, read, written = self.look(board, inputs, frames=306)
                self.assertEqual((kind, mode, entries), (HELD, 0, [(300, 0), (302, 2)]))
                self.assertLessEqual({0x3A001D, 0x3A000B}, written)
                self.assertEqual(self.reads(board).count(0), 1, 'once in init')

    def test_asked_again_when_the_game_starts_the_machine_again(self):
        board = Board(self)
        kind, _, entries, read, written = self.look(board, 0x18, SHORT + '+JUMP_INIT_TEST', 120)
        self.assertEqual((kind, [request for _, request in entries]), (CONSOLE, [0, 2, 0, 2]))
        self.assertEqual({a for a in read | written if a >= 0xD00000}, set())
        self.assertEqual(len(self.reads(board)), 2, 'once in each init')

    def test_not_asked_on_an_arcade_board(self):
        """Kind 0: neither bit says anything, a coin 3 and a coin 4 held at the power-on; and init does not look."""
        cell, board = symbol('OUR_KIND'), Board(self)
        result = board.boot(ARCADE, CART, in_region(EUROPE, SHORT), 306, force='320001:18:00', peek=f'{cell:X}:1', watch='000122', extra=self.COUNT)
        self.assertEqual((result['peek'][cell][0], users(result)), (ARCADE, [(300, 0), (302, 2)]))
        self.assertTrue(self.reads(board), 'the control: the coins are read later')
        self.assertNotIn(0, self.reads(board))


@unittest.skipUnless(MAME, NO_MAME)
class TheLetters(unittest.TestCase):
    """T-20-7 (spec v3/20 §1, §3; docs/CLEAN_ROOM.md, « Short markers »): $D00010-$D00013, which crsword and 2020bb read in a play; $D00014-$D0001F stay zero."""
    WANTED = '4241434b' + '00' * 12

    def first_entry(self, board: Board, kind: int, roms) -> tuple[int, str]:
        """(the request of the boot's first entry, what it finds at $D00010-$D0001F)"""
        users = board.boot(kind, CART, roms, 306, watch='000122', extra=('--entry-log', '122', '--entry-cells', 'D00010:16'))['watch']
        return users[0][2], board.lines()[0][-1].partition('=')[2].lower()

    def test_at_the_first_entry_of_every_boot(self):
        for name, kind, roms in (('an arcade board', ARCADE, in_region(EUROPE, GAME)), ('its menu says Home', ARCADE, home(EUROPE, GAME)), ('its program holds Home', HELD, in_region(EUROPE, GAME))):
            board = Board(self)
            with self.subTest(name, machine='fresh'):
                self.assertEqual(self.first_entry(board, kind, roms), (0, self.WANTED))
            with self.subTest(name, machine='the next power-on'):
                self.assertEqual(self.first_entry(board, kind, roms), (2, self.WANTED))
            with self.subTest(name, machine='it has run an earlier ROM of ours'):
                saved = bytearray(board.saved())
                saved[0x10:0x20] = bytes(16)
                board.save(saved)
                self.assertEqual(self.first_entry(board, kind, roms), (2, self.WANTED), 'our mark was kept: a used machine')

    def test_when_they_are_written(self):
        """Four frames before the first entry (300), once, on a fresh machine and at the next power-on; the clear of a fresh machine apart. On a console, never."""
        for kind, wanted in ((ARCADE, [296]), (HELD, [296]), (CONSOLE, [])):
            board = Board(self)
            for machine in ('fresh', 'used'):
                with self.subTest(kind=kind, machine=machine):
                    board.boot(kind, CART, in_region(EUROPE, GAME), 330, extra=('--write-log', 'D00010:16', '--log-from', '0'))
                    writes = [(int(line[0]), int(line[3], 16), line[4]) for line in board.lines() if line[1:3] == ['W', 'r']]
                    if kind == CONSOLE:
                        self.assertEqual(writes, [])
                    self.assertEqual(sorted({frame for frame, _, _ in writes if frame > 100}), wanted)
                    self.assertEqual([(address, value) for frame, address, value in writes if frame > 100], [(0xD00010 + i, f'{b:02X}') for i, b in enumerate(b'BACK')] if wanted else [])
                    self.assertEqual({value for frame, _, value in writes if frame <= 100} - {'00'}, set())


@unittest.skipUnless(MAME, NO_MAME)
class HomeHeld(unittest.TestCase):
    """T-80-2, §3: kind 1 is an arcade board in everything but its mode."""
    maxDiff = None

    def two_boots(self, kind: int, variant: str, keep: str) -> tuple:
        size, address = SIZES[keep]
        roms, board, found = in_region(EUROPE, f'{variant}+KEEP_TEST+{keep}'), Board(self), []
        for _ in range(2):
            users = board.boot(kind, CART, roms, 318, watch='000122', extra=('--write-map', 'D00000:D0FFFF', '--entry-log', '122', '--entry-cells', f'{address:X}:{size}'))['watch']
            blocks = [bytes.fromhex(line[2].split('=')[1]) for line in board.lines() if line[1] == 'E']
            written = (board.out / 'writemap.txt').read_text().split()
            found.append(([(frame, request) for frame, _, request in users], blocks[-1], written))
        return tuple(found)

    def test_two_boots(self):
        for variant in (GAME, SHORT):
            for keep in ('KEEP_85_TEST', 'KEEP_4K_TEST'):
                with self.subTest(variant=variant, keep=keep):
                    first, later = self.two_boots(HELD, variant, keep)
                    self.assertEqual((first[0][0], later[0]), ((300, 0), [(300, 2)]))
                    self.assertEqual(later[1], pattern(SIZES[keep][0]), 'the block given back')
                    self.assertEqual((first, later), self.two_boots(ARCADE, variant, keep), 'the same entries, blocks and writes as on kind 0')


@unittest.skipUnless(MAME, NO_MAME)
class HomeForAWhile(unittest.TestCase):
    """T-80-3, §1: Arcade, the bit held, Arcade again: what the menu keeps, the game's place and its settings are the same bytes throughout."""
    maxDiff = None
    #: the menu, its screen « Region and mode », the USA (whose settings are the cartridge's other set); back, the first line, the game started
    USA = f'{ENTER},30:down:3,40:a:3,60:left:3,100:b:3,115:b:3,130:a:3'

    def test_one_machine(self):
        board, places = Board(self), symbol('BRAM_PLACES') - 0xD00000
        roms = built_cart_variant('SOFT_DIP_TEST+' + GAME)
        seen = []
        for kind, inputs in ((ARCADE, self.USA), (ARCADE, ''), (HELD, ''), (ARCADE, '')):
            cells = board.boot(kind, CART, roms, 330, inputs=inputs, peek='10FD82:18')['peek'][0x10FD82]
            memory = bytearray(board.saved())
            memory[DRAWS.start:DRAWS.stop] = bytes(len(DRAWS))
            place = memory[places:places + 2], memory[0x320:0x1320]
            seen.append((cells, bytes(memory[MENU_BLOCK:]), tuple(bytes(part) for part in place)))
        self.assertEqual([cells[0] for cells, _, _ in seen], [0x80, 0x80, 0x00, 0x80])
        self.assertEqual([cells[1] for cells, _, _ in seen], [1, 1, 1, 1], 'the USA, chosen and kept, with the bit held too')
        self.assertEqual(len({cells[2:] for cells, _, _ in seen}), 1, 'the settings')
        self.assertNotEqual(seen[0][0][2:], bytes(16))
        self.assertEqual(seen[3], seen[1], 'the two power-ons in Arcade mode, before and after')
        for _, menu, place in seen[2:]:
            self.assertEqual((menu, place), seen[1][1:])


@unittest.skipIf(why_skip(), why_skip())
class Games(unittest.TestCase):
    """T-80-4: the eight games that compare the board's bit with $10FD82 (spec v5/70 §6); and two others, as with Home chosen in the menu."""
    maxDiff = None
    EIGHT = ('kof2000', 'matrim', 'mslug4', 'mslug5', 'nitd', 'rotd', 'sengoku3', 'zupapa')

    def boot(self, board: Board, kind: int, game: str, frames: int, inputs: str = '', **options) -> list[tuple[int, int, int]]:
        """The slots called from request 2 on, PLAYER_START's request replaced by its D0."""
        if not (Path(ROMS) / f'{game}.zip').exists():
            self.skipTest(f'{ROMS} holds no {game}.zip')
        self.result = board.boot(kind, game, f'{system_only()};{Path(ROMS).resolve()}', frames, inputs=inputs, watch=SLOTS, extra=('--regs-at', '128', '--clock', 'none'), **options)
        d0 = [int(next(field for field in line if field.startswith('D0='))[3:], 16) for line in board.lines() if line[1:3] == ['REGS', '000128']]
        return [(frame, slot, d0.pop(0) if slot == PLAYER_START else request) for frame, slot, request in self.result['watch'] if request or slot != USER]

    def test_the_eight(self):
        for game in self.EIGHT:
            with self.subTest(game):
                entry = next(frame for frame, slot, request in self.boot(Board(self), HELD, game, 1500) if (slot, request) == (USER, 2))
                start, looks = entry + 420, [entry + after for after in (200, 260, 320, 380)]
                calls = self.boot(Board(self), HELD, game, start + 60, f'{start}:start:6', snap=','.join(map(str, looks)))
                self.assertEqual(calls, [(entry, USER, 2), (start + 1, PLAYER_START, 1)])
                self.assertGreater(len({read_png(self.result['snap'][frame])[2] for frame in looks}), 1, 'a warning stands still')

    def test_as_with_home_chosen_in_the_menu(self):
        """The same calls at the same frames, and the same cells after them. Not the pictures: kof98 reads the board's bit itself (seen with --read-map), and
        its demo is a few frames apart with a ROM of ours that never asks for the kind, too."""
        for game in ('mslug', 'kof98'):
            with self.subTest(game):
                found = []
                for kind, inputs in ((ARCADE, CHOOSE_HOME), (HELD, '')):
                    board = Board(self)
                    self.boot(board, kind, game, 340, inputs)
                    entry = self.boot(board, kind, game, 340)[0][0]
                    calls = self.boot(board, kind, game, entry + 640, f'{entry + 420}:start:6,{entry + 600}:start2:6', peek='10FD80:64')
                    found.append((calls, self.result['peek'][0x10FD80].hex(' ')))
                self.assertEqual([slot for _, slot, _ in found[0][0]], [USER, PLAYER_START, PLAYER_START])
                self.assertEqual(found[1], found[0])


class TheMark(unittest.TestCase):
    """T-80-5, §5: what a program reads at $C00600 to know that this ROM can be told to hold Home."""

    def test_in_the_files(self):
        image = (built() / 'sp-s2.bin').read_bytes()
        self.assertEqual(image[0x600:0x60C], MARK)
        self.assertEqual(swap16((built() / 'mame/neogeo/sp-s2.sp1').read_bytes())[0x600:0x60C], MARK)
        self.assertEqual((built() / 'mame/neogeo/sp-s2.sp1').read_bytes()[0x600:0x60C], bytes.fromhex('654E 466F 6572 0065 0300 0100'))
        self.assertEqual(int.from_bytes(image[0x60A:0x60C], 'big') & 0xFFFE, 0, 'the bits without a meaning')
        text = image[0x60C:image.index(0, 0x60C)].decode('ascii')
        self.assertRegex(text, r'^NeoFree BIOS \S.* MIT$')
        self.assertTrue(text.isprintable())

    def test_the_boards_bit_is_asked_once(self):
        """§3: outside init every rule of the core asks the kind."""
        source = '\n'.join(path.read_text(encoding='utf-8') for path in sorted((ROOT / 'src').glob('*.s')))
        code = [line.split(';')[0] for line in source.splitlines()]
        self.assertEqual(sum('STATUS_B_ARCADE' in line for line in code), 1)

    def test_the_old_name_is_gone(self):
        self.assertNotIn(b'OPEN SYSTEM ROM', (built() / 'sp-s2.bin').read_bytes().upper())

    @unittest.skipUnless(MAME, NO_MAME)
    def test_on_a_running_machine(self):
        self.assertEqual(Board(self).boot(ARCADE, CART, built() / 'mame', 20, peek='C00600:12')['peek'][0xC00600], MARK)


if __name__ == '__main__':
    unittest.main()
