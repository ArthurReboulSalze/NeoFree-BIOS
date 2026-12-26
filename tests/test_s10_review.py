"""The low findings of the review of the whole ROM (docs/reviews/whole-rom-20261224.md) that are the core's: one test each, on our own test cartridge.
Findings 1 and 4 (a long menu): tests/test_contract_core.py; finding 3 (a pending demo end): tests/test_s9_returns_cart.py.
Skipped when NEO_OPEN_BIOS_MAME is not set. MIT licence, see ../LICENSE."""
from __future__ import annotations

import re
import shutil
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, ROOT, built, built_cart_variant, run_harness, symbol
from test_s7_services import CART

SRC = ROOT / 'src'


class Source(unittest.TestCase):
    def test_16_cycles_between_a_video_address_and_its_data(self):
        """Finding 12 (v0/02 step 8): no write of REG_VRAMRW right behind the write of REG_VRAMADDR through the same register (12 cycles)."""
        close = re.compile(r'move\.w\s+\S+,\((a\d)\)[^\n]*\n\s+move\.w\s+[^,\n]+,2\(\1\)')
        for path in sorted(SRC.glob('*.s')):
            with self.subTest(path.name):
                self.assertEqual([m[0] for m in close.finditer(path.read_text(encoding='utf-8'))], [])


@unittest.skipUnless(MAME, NO_MAME)
class OnTheTestCartridge(unittest.TestCase):
    maxDiff = None

    def folder(self) -> Path:
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s10-review-'))
        self.addCleanup(shutil.rmtree, out, True)
        return out

    def test_a_new_games_number_is_written_last(self):
        """Finding 5 (v3/20 §2): both places held, a third game takes one: its number to 0, the data area cleared, the number written last, so that a
        power cut inside the clear leaves a free place."""
        out = self.folder()
        for index, variant in enumerate(('', 'NGH_B_TEST')):
            run_harness(out, CART, 310, roms=built_cart_variant(variant) if variant else built() / 'mame', keep_home=index > 0)
        number = symbol('BRAM_PLACES')
        area = symbol('BRAM_GAME_DATA')
        run_harness(out, CART, 305, roms=built_cart_variant('NGH_C_TEST'), keep_home=True,
                    extra=('--write-log', f'{number:X}:2,{area:X}:2,{area + 0xFFE:X}:2'))
        writes = [line.split() for line in (out / 'entries.txt').read_text().splitlines() if ' W ' in line]
        order = [(int(address, 16), int(value, 16)) for _, _, writer, address, value in writes if writer == 'r' and not int(address, 16) & 1]
        self.assertEqual([address for address, _ in order], [number, area, area + 0xFFE, number], order)
        self.assertEqual(order[0][1], 0)
        self.assertNotEqual(order[-1][1], 0)

    def test_a_start_whose_credit_the_game_took(self):
        """Finding 6: PLAYER_START calls CREDIT_DOWN and leaves its start flag: 0 credits, not 99."""
        result = run_harness(self.folder(), CART, 340, inputs='310:coin:6,330:start:6', watch='000128', peek='D00034:1',
                             roms=built_cart_variant('EYECATCH_TEST+OWN_CREDIT_TEST+KEEP_START_TEST'))
        self.assertEqual(len(result['watch']), 1, 'one PLAYER_START')
        self.assertEqual(result['peek'][0xD00034], b'\x00')

    def test_a_game_abandoned_in_mess_out(self):
        """Finding 9 (v3/23 §4): our « MESS_OUT runs » flag, left set by a game that never came back from it, is clear after the next entry."""
        flag = symbol('OUR_IN_MESS')
        result = run_harness(self.folder(), CART, 360, peek=f'{flag:X}:1', watch='000122', extra=('--poke-at', f'320:{flag:X}:FF'),
                             roms=built_cart_variant('EYECATCH_TEST+RETURN_TEST'))
        self.assertEqual([(f, r) for f, _, r in result['watch']], [(300, 0), (302, 2), (344, 2)])
        self.assertEqual(result['peek'][flag], b'\x00')

    def saved(self, out: Path) -> Path:
        """The file of the board's battery-backed RAM on the machine kept in `out` (its bytes in pairs, the other way round)."""
        files = [p for p in (out / '_home' / 'nv').rglob('*') if p.is_file() and p.stat().st_size == 0x10000]
        self.assertEqual(len(files), 1, 'the battery-backed RAM of the board')
        return files[0]

    def spoil(self, out: Path, address: int):
        """One bit of the saved byte at `address` turned over."""
        data = bytearray(self.saved(out).read_bytes())
        data[(address - 0xD00000) ^ 1] ^= 0x10
        self.saved(out).write_bytes(data)

    def boot(self, out: Path, variant: str = 'EYECATCH_TEST', keep: bool = True, **options) -> dict:
        result = run_harness(out, CART, 310, roms=built_cart_variant(variant), watch='000122', keep_home=keep, **options)
        return {**result, 'users': [(f, r) for f, _, r in result['watch']]}

    def test_a_spoilt_record_frees_both_places(self):
        """Finding 16 (v3/20 §2, spec-v5.16): one bit of any byte of the records changed in the saved file: request 0 at the next boot, on a used machine
        still, none at the one after; the other game has lost its place too, and the menu's block and the rest of backup RAM stay as they were."""
        first, last = symbol('BRAM_AGE'), symbol('BRAM_OURS_END') - 1
        start = self.folder()
        self.assertEqual(self.boot(start, keep=False)['users'], [(300, 0), (302, 2)])
        self.assertEqual(self.boot(start, 'EYECATCH_TEST+NGH_B_TEST')['users'], [(300, 0), (302, 2)])
        self.assertEqual(self.boot(start)['users'], [(300, 2)], 'both games hold a place')
        data = bytearray(self.saved(start).read_bytes())
        data[0xE000:0xE010] = data[0xFF00:0xFF10] = bytes(range(0x41, 0x51))       # a mark in our unused cells, one in the menu's block
        self.saved(start).write_bytes(data)
        sound = self.saved(start).read_bytes()
        for address in range(first, last + 1):
            with self.subTest(address=f'{address:X}'):
                self.saved(start).write_bytes(sound)
                self.spoil(start, address)
                spoilt = self.boot(start, peek='D0E000:16,D0FF00:16')
                self.assertEqual(spoilt['users'], [(300, 0), (302, 2)], 'request 0 again')
                self.assertEqual({a: b.hex() for a, b in spoilt['peek'].items()},
                                 {0xD0E000: '42414443464548474a494c4b4e4d504f', 0xD0FF00: '42414443464548474a494c4b4e4d504f'})
                if address in (first, last):
                    self.assertEqual(self.boot(start)['users'], [(300, 2)], 'and no more')
                    self.assertEqual(self.boot(start, 'EYECATCH_TEST+NGH_B_TEST')['users'], [(300, 0), (302, 2)], 'the other game too')
                    self.assertEqual(self.boot(start)['users'], [(300, 2)])

    def test_a_used_machine_is_read_with_backup_ram_locked(self):
        """docs/reviews/c7-c10.md, nits (v3/20 §3b: unlocked only around our own writes): the init opens a fresh machine's backup RAM, not a used one's."""
        out = self.folder()
        for first in ('3A001D', '3A000D'):                                          # open; or nothing but the lock at the end of the init's step 12
            run_harness(out, CART, 310, roms=built_cart_variant('EYECATCH_TEST'), keep_home=first == '3A000D', extra=('--write-log', '3A001D:1,3A000D:1'))
            writes = [line.split()[2:4] for line in (out / 'entries.txt').read_text().splitlines()]
            self.assertEqual(writes[0], ['r', first])

    def test_an_exception_gives_the_coins_back(self):
        """docs/reviews/c7-c10.md, nits: our exception screen stays for good: backup RAM locked (the game had opened it), the coin lockouts engaged."""
        out = self.folder()
        run_harness(out, CART, 320, roms=built_cart_variant('EXCEPTION_TEST'), extra=('--write-log', '3A000D:1,3A001D:1,380065:1,380067:1,3800E5:1,3800E7:1'))
        writes = [line.split()[2:4] for line in (out / 'entries.txt').read_text().splitlines() if ' W ' in line]
        opened = writes.index(['g', '3A001D'])
        self.assertEqual(writes[opened + 1:], [['r', '3A000D'], ['r', '3800E5'], ['r', '3800E7']])
        self.assertIn(['r', '380065'], writes[:opened], 'released before the game')

    def test_exchanged_records_do_not_hold(self):
        """The same for the two places' numbers exchanged in the saved file: a plain sum of the words would hold."""
        out = self.folder()
        self.boot(out, keep=False)
        self.boot(out, 'EYECATCH_TEST+NGH_B_TEST')
        data = bytearray(self.saved(out).read_bytes())
        first = symbol('BRAM_PLACES') - 0xD00000
        second = first + symbol('PLACE_SIZE')
        self.assertNotEqual(data[first:first + 2], data[second:second + 2])
        data[first:first + 2], data[second:second + 2] = data[second:second + 2], data[first:first + 2]
        self.saved(out).write_bytes(data)
        self.assertEqual(self.boot(out)['users'], [(300, 0), (302, 2)])

    def test_a_power_cut_while_a_place_is_taken(self):
        """v3/20 §2: the records hold at each of our writes of the place's data area, so that a cut there leaves the other game its place."""
        out = self.folder()
        self.boot(out, keep=False)
        kept = self.boot(out, 'EYECATCH_TEST+NGH_B_TEST', extra=('--write-log', f"{symbol('BRAM_CHECK'):X}:2,{symbol('BRAM_GAME_DATA') + 0x1000:X}:2,"
                                                                                f"{symbol('BRAM_GAME_DATA') + 0x1FFE:X}:2"))
        self.assertEqual(kept['users'], [(300, 0), (302, 2)])
        order = [int(line.split()[3], 16) for line in (out / 'entries.txt').read_text().splitlines() if ' W r ' in line]
        check, area = symbol('BRAM_CHECK'), symbol('BRAM_GAME_DATA') + 0x1000
        self.assertEqual([a for a in order if not a & 1], [check, area, area + 0xFFE, check], [f'{a:X}' for a in order])

    def test_the_fixed_cells_at_every_boot(self):
        """Finding 16 (v3/20 §1): $D00046 = $00 and $D00047 = $02 on a used machine whose cells were spoilt."""
        out = self.folder()
        run_harness(out, CART, 310)
        data = bytearray(self.saved(out).read_bytes())
        self.assertEqual(sorted(data[0x46:0x48]), [0, 2])
        data[0x46:0x48] = b'\x55\x55'
        self.saved(out).write_bytes(data)
        result = run_harness(out, CART, 310, keep_home=True, peek='D00046:2', watch='000122')
        self.assertEqual(result['watch'][0], (300, 0x122, 2), 'a used machine')
        self.assertEqual(result['peek'][0xD00046], b'\x00\x02')

    def test_the_credits_are_written_with_the_interrupts_masked(self):
        """Finding 17 (v3/20 §3b): SYSTEM_IO called from main code, interrupts on: at our writes of the credits (a coin, a Start) SR is at level 7."""
        out = self.folder()
        result = run_harness(out, CART, 350, inputs='310:coin:6,330:start:6', watch='000128', peek='D00034:1',
                             roms=built_cart_variant('EYECATCH_TEST+MAIN_IO_TEST'), extra=('--regs-at', f"{symbol('store_credits'):X}"))
        self.assertEqual((len(result['watch']), result['peek'][0xD00034]), (1, b'\x00'))
        writes = [line.split() for line in (out / 'entries.txt').read_text().splitlines() if ' REGS ' in line]
        levels = [int(next(f for f in fields if f.startswith('SR='))[3:], 16) >> 8 & 7 for fields in writes]
        self.assertEqual(set(levels), {7}, 'the coin and the Start')
        self.assertGreaterEqual(len(levels), 2, levels)

    def test_credit_down_with_the_interrupts_masked(self):
        """The same for CREDIT_DOWN (v3/20 §3b), called by the game's PLAYER_START from main code: SR at level 7 at each
        subtraction, for player 1 and for player 2."""
        out = self.folder()
        result = run_harness(out, CART, 350, inputs='310:coin:6,330:start:6', watch='000128', peek='D00034:1',
                             roms=built_cart_variant('EYECATCH_TEST+MAIN_IO_TEST+OWN_CREDIT_TEST'), extra=('--regs-at', f"{symbol('credits_less'):X}"))
        self.assertEqual((len(result['watch']), result['peek'][0xD00034]), (1, b'\x00'))
        calls = [line.split() for line in (out / 'entries.txt').read_text().splitlines() if ' REGS ' in line]
        levels = [int(next(f for f in fields if f.startswith('SR='))[3:], 16) >> 8 & 7 for fields in calls]
        self.assertGreaterEqual(len(levels), 2, calls)
        self.assertEqual(set(levels), {7}, calls)

    def test_a_game_that_jumps_to_init(self):
        """Finding 18 (v3/21 rule 7): the game starts the machine again by a jump: its sound program gets $01 before the board's ROMs are selected,
        and the board's program starts from its reset ($03), before the steps of the boot."""
        out = self.folder()
        result = run_harness(out, CART, 620, watch='000122', roms=built_cart_variant('EYECATCH_TEST+JUMP_INIT_TEST'), extra=('--z80log',))
        self.assertEqual([(f, r) for f, _, r in result['watch']], [(300, 0), (302, 2), (602, 2)], 'the jump at request 2, then a later boot')
        log = [line.split() for line in (out / 'z80.txt').read_text().splitlines() if line.strip()]
        after = [tuple(event) for frame, *event in log if 302 <= int(frame) <= 304 and event[0] in ('snd-r', 'w0C', 'BRDFIX')]
        self.assertEqual(after[:5], [('snd-r', '01'), ('w0C', '00'), ('w0C', '01'), ('BRDFIX',), ('snd-r', '03')], log)


if __name__ == '__main__':
    unittest.main()
