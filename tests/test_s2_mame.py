"""The acceptance checks of spec/v0, as amended by spec/v1/00, run in MAME, a reference machine that loads our own four files (spec/v0/05).

A1: no cartridge. A2: the test cartridge. And the observable steps of spec/v0/02. The expected pictures are rendered here from font/glyphs.txt
and the fixed positions: no emulator output is stored. Skipped when NEO_OPEN_BIOS_MAME is not set.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import shutil
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, SCREEN_H, SCREEN_W, built_cart_variant, built_mame, expected_mask, fix_text, read_png, run_harness, symbol

import build as build_tool

FIX_MAP, FIX_WORDS = 0x7000, 40 * 32
BLANK = 0x0020
A1_TEXTS = ((14, 12, 'NeoFree BIOS'), (14, 14, 'NO CARTRIDGE'))
A2_TEXTS = ((12, 16, 'USER RETURNED 2'),)          # v1: request 0, then request 2, then our screen
#: The v0 test words (spec 02 step 4, spec 03), where the symbol map puts them (spec v2/12 §8).
INIT_COUNT, RETURN_REQ, RETURN_COUNT = (symbol(name) for name in ('TEST_INIT_COUNT', 'TEST_RETURN_REQ', 'TEST_RETURN_COUNT'))


def be32(data: bytes) -> int:
    return int.from_bytes(data, 'big')


@functools.cache
def run(name: str, game: str, frames: int, snap: str = '', peek: str = '', vram: str = '', variant: str = '', watch: str = '') -> dict:
    """One harness run, cached for the test run (the folder is removed at the end). `variant`: a define of tests/cart/test_cart.s."""
    out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-{name}-'))
    unittest.addModuleCleanup(shutil.rmtree, out, True)
    return run_harness(out, game, frames, snap=snap, peek=peek, vram=vram, watch=watch,
                       roms=built_cart_variant(variant) if variant else None)


@unittest.skipUnless(MAME, NO_MAME)
class ScreenChecks(unittest.TestCase):
    def assert_fix_map(self, words: list[int], cells: dict[tuple[int, int], int]):
        self.assertEqual(len(words), FIX_WORDS)
        for x in range(40):
            for y in range(32):
                with self.subTest(x=x, y=y):
                    self.assertEqual(words[x * 32 + y], cells.get((x, y), BLANK))       # palette 0: the high nibble is 0

    def assert_picture(self, png: Path, cells: dict[tuple[int, int], int]):
        """The snapshot shows our glyphs, and only them: two colours, the text bright, the rest the dark backdrop."""
        width, height, rgb = read_png(png)
        self.assertEqual((width, height), (SCREEN_W, SCREEN_H))
        mask = expected_mask(cells)
        colours: dict[int, set] = {0: set(), 1: set()}
        for y in range(height):
            for x in range(width):
                pixel = rgb[3 * (y * width + x):3 * (y * width + x) + 3]
                colours[mask[y][x]].add(pixel)
        self.assertEqual(len(colours[0]), 1, f'the backdrop is one colour: {colours[0]}')
        self.assertEqual(len(colours[1]), 1, f'the text is one colour: {colours[1]}')
        (back,), (text,) = colours[0], colours[1]
        self.assertTrue(all(c < 0x20 for c in back), f'the backdrop is black: {back.hex()}')
        self.assertTrue(all(c > 0xE0 for c in text), f'the text is white: {text.hex()}')


class A1NoCartridge(ScreenChecks):
    """spec/v0/00 A1 and the steps of spec/v0/02, from power-on with no cartridge."""

    @classmethod
    def setUpClass(cls):
        cls.result = run('a1', 'neogeo', 660, snap='60,660', peek=f'{INIT_COUNT:X}:4,100000:65536,400000:32,401FFC:4,D00000:256',
                         vram=f'{FIX_MAP:X}:{FIX_WORDS}')

    def test_no_reset_happened(self):
        self.assertEqual(be32(self.result['peek'][INIT_COUNT]), 1)

    def test_fix_map_holds_the_texts_and_blank_tiles_elsewhere(self):
        self.assert_fix_map(self.result['vram'][FIX_MAP], fix_text(*A1_TEXTS))

    def test_picture_at_frame_60_shows_our_glyphs(self):
        self.assert_picture(self.result['snap'][60], fix_text(*A1_TEXTS))

    def test_picture_is_stable_from_frame_60_to_660(self):
        self.assertEqual(read_png(self.result['snap'][60]), read_png(self.result['snap'][660]))

    def test_palette(self):
        palette = self.result['peek'][0x400000]
        self.assertEqual(palette[0:2], b'\x80\x00', 'colour 0: the reference black')
        self.assertEqual(palette[2:4], b'\x7F\xFF', 'colour 1: white')
        self.assertEqual(palette[4:32], bytes(28), 'colours 2-15 of palette 0, and palette 1 starts at zero')
        self.assertEqual(self.result['peek'][0x401FFC], bytes(4), 'the end of the bank, the backdrop included')

    def test_all_the_work_ram_is_clear_but_the_counter_three_variables_and_one_return_address(self):
        ram = bytearray(self.result['peek'][0x100000])
        self.assertEqual(len(ram), 0x10000)
        self.assertEqual(be32(ram[INIT_COUNT - 0x100000:INIT_COUNT - 0x0FFFFC]), 1)
        return_address = be32(ram[0xF2FC:0xF300])           # the last BSR of the idle path, just below the top of the stack
        self.assertEqual(return_address & 0xFFFE0000, 0xC00000, f'a return address in the system ROM: {return_address:08X}')
        self.assertEqual(ram[0xFD82:0xFD84], bytes.fromhex('80 02'), 'arcade, Europe (spec v1/11 step 1)')
        ram[INIT_COUNT - 0x100000:INIT_COUNT - 0x0FFFFC] = ram[0xF2FC:0xF300] = bytes(4)
        ram[0xEEFC:0xF2FC] = bytes(0x400)                  # the menu module may use 1 KiB of stack below ours (spec/features/01 §3)
        ram[0xFD82:0xFD84] = bytes(2)
        self.assertEqual(ram[0xFDBE:0xFDC2], bytes.fromhex('0010FF00'), 'BIOS_MESS_POINT: an empty message buffer (spec v3/23 §4)')
        ram[0xFDBE:0xFDC2] = bytes(4)
        self.assertEqual(ram.count(0), len(ram), f'non-zero bytes at {[hex(0x100000 + i) for i, b in enumerate(ram) if b][:8]}')

    def test_backup_ram_prepared(self):
        bram = bytearray(self.result['peek'][0xD00000])
        self.assertEqual(bram[0x47], 2, 'two slots')
        bram[0x47] = 0
        self.assertEqual(bytes(bram), bytes(256), 'no credits, nothing else')


class A2TestCartridge(ScreenChecks):
    """spec/v0/00 A2: the test cartridge is entered in USER with request 0 and returns through SYSTEM_RETURN."""

    PEEK = f'100000:4,{INIT_COUNT:X}:4,{RETURN_REQ:X}:4,{RETURN_COUNT:X}:4,10FD80:4,10FDAE:2'
    WATCH = '000122'

    @classmethod
    def setUpClass(cls):
        cls.at_300 = run('a2-320', 'puzzledp', 320, peek=cls.PEEK, vram=f'{FIX_MAP:X}:{FIX_WORDS}', watch=cls.WATCH)
        cls.at_660 = run('a2-660', 'puzzledp', 660, snap='320,660', peek=cls.PEEK)

    def test_by_frame_300_requests_0_and_2_were_served_and_returned(self):
        peek = self.at_300['peek']
        self.assertEqual(peek[0x100000], b'OPEN')
        self.assertEqual(be32(peek[INIT_COUNT]), 1, 'one init')
        self.assertEqual(be32(peek[RETURN_REQ]), 2, 'the request served last: 2')
        self.assertEqual(be32(peek[RETURN_COUNT]), 2, 'two returns')

    def test_the_entries_come_at_frames_300_and_302(self):
        """S3 in the frame after request 0's return, request 2 in the frame after S3 (spec v3/21 rule 3, v3.3; it was four frames in v1)."""
        self.assertEqual(self.at_300['watch'], [(300, 0x122, 0), (302, 0x122, 2)])

    def test_variables_the_game_saw_last(self):
        peek = self.at_300['peek']
        self.assertEqual(peek[0x10FD80], bytes.fromhex('82 02 80 02'), 'system mode at request 2, sysret status 2 (Q-010), arcade, Europe')
        self.assertEqual(peek[0x10FDAE], bytes.fromhex('02 01'), 'request 2, mode 1')

    def test_fix_map_shows_user_returned_0(self):
        self.assert_fix_map(self.at_300['vram'][FIX_MAP], fix_text(*A2_TEXTS))

    def test_picture_and_stability(self):
        self.assert_picture(self.at_660['snap'][320], fix_text(*A2_TEXTS))
        self.assertEqual(read_png(self.at_660['snap'][320]), read_png(self.at_660['snap'][660]))
        self.assertEqual(be32(self.at_660['peek'][INIT_COUNT]), 1, 'still no reset at frame 660')
        self.assertEqual(be32(self.at_660['peek'][RETURN_COUNT]), 2, 'and still two returns')


class ExceptionScreen(ScreenChecks):
    """spec/v0/01: a vector other than 0 and 1 shows « EXCEPTION nn » and idles. A test-only variant of the cartridge selects the system ROM's
    vectors again and executes ILLEGAL (vector 4)."""

    @classmethod
    def setUpClass(cls):
        cls.result = run('exception', 'puzzledp', 400, snap='320,400', peek=f'100000:4,{INIT_COUNT:X}:4,{RETURN_COUNT:X}:4',
                         vram=f'{FIX_MAP:X}:{FIX_WORDS}', variant='EXCEPTION_TEST')

    def test_screen_reads_exception_4(self):
        self.assert_fix_map(self.result['vram'][FIX_MAP], fix_text((12, 12, 'EXCEPTION 4')))
        self.assert_picture(self.result['snap'][320], fix_text((12, 12, 'EXCEPTION 4')))
        self.assertEqual(read_png(self.result['snap'][320]), read_png(self.result['snap'][400]))

    def test_the_user_routine_ran_and_did_not_return(self):
        peek = self.result['peek']
        self.assertEqual(peek[0x100000], b'OPEN')
        self.assertEqual(be32(peek[INIT_COUNT]), 1, 'no reset')
        self.assertEqual(be32(peek[RETURN_COUNT]), 0, 'no return through SYSTEM_RETURN')


class EntryState(unittest.TestCase):
    """spec v1/11 « enter_user(r) »: a test-only variant of the cartridge records SR and D0-D7/A0-A7 at its first instruction, for the
    entry with request 0 (at $100010) and the one with request 2 (at $100090)."""

    NAMES = [f'D{i}' for i in range(8)] + [f'A{i}' for i in range(7)] + ['SP']

    @classmethod
    def setUpClass(cls):
        if not MAME:
            raise unittest.SkipTest(NO_MAME)
        cls.peek = run('entry', 'puzzledp', 320, peek='100000:4,100010:66,100090:66,1000EE:1,10FD80:4,10FDAE:2,10FDB0:5,10FEE1:1',
                       variant='ENTRY_STATE_TEST')['peek']

    def registers(self, address: int) -> tuple[dict, bytes]:
        saved = self.peek[address]
        return dict(zip(self.NAMES, (be32(saved[4 * i:4 * i + 4]) for i in range(16)))), saved[64:66]

    def expected(self, request: int, d1: int) -> dict:
        return {name: 0 for name in self.NAMES} | {'D0': request, 'D1': d1, 'D7': 0xFFFF, 'A3': 0x10FD00, 'A4': 0xD08000,
                                                    'A5': 0x10F300, 'SP': 0x10F300}

    def test_registers_at_request_0(self):
        registers, sr = self.registers(0x100010)
        self.assertEqual(registers, self.expected(0, 0x80))
        self.assertEqual(sr, bytes.fromhex('2700'), 'SR = $2700')

    def test_registers_at_request_2(self):
        registers, sr = self.registers(0x100090)
        self.assertEqual(registers, self.expected(2, 0xFF82))
        self.assertEqual(sr, bytes.fromhex('2700'), 'SR = $2700')

    def test_variables_after_the_second_entry(self):
        self.assertEqual(self.peek[0x10FD80], bytes.fromhex('82 02 80 02'), 'system mode $82, sysret status 2 (Q-010), arcade, Europe')
        self.assertEqual(self.peek[0x10FDAE], bytes.fromhex('02 01'), 'request 2, mode 1')
        self.assertEqual(self.peek[0x10FDB0], bytes(5), 'credit requests and start flag cleared')
        self.assertEqual(self.peek[0x10FEE1], bytes([9]), 'BIOS_FRAME_SKIP: 9 at request 2 (spec v2.4; no SYSTEM_IO with this cartridge)')
        self.assertEqual(self.peek[0x1000EE], bytes([0]), 'BIOS_FRAME_SKIP: 0 at request 0 (spec v1/11, v3.3)')
        self.assertEqual(self.peek[0x100000], b'OPEN', 'and the routine went on')


class Services(unittest.TestCase):
    """spec v1/13, the services this game does not call: a test-only variant of the cartridge calls them at request 0 and records the results; FIX_CLEAR and
    LSP_1st at request 2, over a picture filled with $1234, where it then stays so that the video RAM keeps what they wrote."""

    @classmethod
    def setUpClass(cls):
        if not MAME:
            raise unittest.SkipTest(NO_MAME)
        cls.result = run('services', 'puzzledp', 340, peek=f'100100:22,D00034:2,{RETURN_COUNT:X}:4', variant='SERVICES_TEST',
                         vram=f'{FIX_MAP:X}:{FIX_WORDS},0:64,8000:512,8200:512,8400:512')

    def test_credit_check(self):
        record = self.result['peek'][0x100100]
        self.assertEqual(record[0:2], bytes.fromhex('01 01'), 'two credits: one each is kept')
        self.assertEqual(record[2:4], bytes.fromhex('00 00'), 'two credits: three for player 1 and two for player 2 (2 + 1 needed) are zeroed')
        self.assertEqual(record[8:12], bytes.fromhex('12345678'), 'D0 kept')
        self.assertEqual(record[12:14], bytes.fromhex('00 00'), 'one credit, no game played: player 2 asking for one is zeroed')
        self.assertEqual(record[14:16], bytes.fromhex('00 01'), 'one credit, BIOS_USER_MODE 2: player 2 asking for one is kept (v2/12 §5)')
        self.assertEqual(record[18:20], bytes.fromhex('01 00'), 'one credit, BIOS_USER_MODE 2, both asking for one: player 1 first')
        self.assertEqual(record[20:22], bytes.fromhex('00 00'), 'BIOS_PLAYER_MODE 1 but BIOS_USER_MODE 0: zeroed (the mode decides)')

    def test_credit_down(self):
        """v5/60 §3, Europe: 12 - 3 - 7 = 2 (BCD), both from $D00034; $D00035 untouched (the US: tests/test_s10_coins.py)."""
        self.assertEqual(self.result['peek'][0x100100][4:6], bytes.fromhex('02 05'))
        self.assertEqual(self.result['peek'][0xD00034], bytes.fromhex('02 05'))

    def test_card(self):
        self.assertEqual(self.result['peek'][0x100100][6], 0x80, 'no card')

    def test_fix_clear(self):
        words = self.result['vram'][FIX_MAP]
        for x in range(40):
            with self.subTest(column=x):
                self.assertEqual(set(words[x * 32:(x + 1) * 32]), {0x0020 if x in (0, 39) else 0x00FF})

    def test_lsp_1st(self):
        vram = self.result['vram']
        self.assertEqual(vram[0x0000], [0x00FF, 0x1234] * 32, "the first sprite's map: its tile words alone (spec-v5.33)")
        self.assertEqual(set(vram[0x8000]), {0x0FFF}, 'SCB2: full size')
        self.assertEqual(set(vram[0x8200]), {0x0000}, 'SCB3: no height')
        self.assertEqual(set(vram[0x8400]), {0xBE00}, 'SCB4: off screen')

    def test_the_cartridge_stayed_in_request_2(self):
        self.assertEqual(be32(self.result['peek'][RETURN_COUNT]), 1, 'one return (request 0), none from request 2')


@unittest.skipUnless(MAME, NO_MAME)
class TheRomThatRuns(unittest.TestCase):
    def test_another_system_rom_is_refused(self):
        """spec v5/50 §5: a rompath that says which system ROM it holds (`system.bin`): the run stands when the machine has it, else there is none."""
        folder = Path(tempfile.mkdtemp(prefix='neo-open-bios-rom-that-runs-'))
        self.addCleanup(shutil.rmtree, folder, True)
        roms = shutil.copytree(built_mame(), folder / 'mame')
        (roms / 'system.bin').write_bytes(build_tool.system_rom())
        run_harness(folder / 'right', 'puzzledp', 5, roms=roms)
        (roms / 'system.bin').write_bytes(build_tool.system_rom(start='observed'))
        with self.assertRaisesRegex(AssertionError, 'the system ROM of the machine is not'):
            run_harness(folder / 'wrong', 'puzzledp', 5, roms=roms)


if __name__ == '__main__':
    unittest.main()
