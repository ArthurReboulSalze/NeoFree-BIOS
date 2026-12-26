"""Three rules on the cells a game finds (spec-v5.17; Q-055, Q-056; spec-v5.19), on our own test cartridge, whose variant CELLS_TEST records them at every entry.

* T-10-4, T-10-5 (spec/v5/10 §1c): $10FE8C, which SYSTEM_INT1 clears and SYSTEM_IO leaves: a game may wait on it (rbff2, whose demo stood still without it).
* T-50-7 (spec/v1/11 step 2): $10FDB0-$10FDB1, the credits a game asks for: cleared once in a boot, never at an entry of request 2 or 3.
* spec/v3/23 §4: the message buffer empty and free at every entry of request 2 or 3, whatever the game had left there.
rbff2 is the player's own file (NEO_OPEN_BIOS_ROMS, read by MAME only). Skipped without NEO_OPEN_BIOS_MAME. MIT licence, see ../LICENSE."""
from __future__ import annotations

import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, built_cart_variant, read_png, run_harness
from test_s6_panel import ROMS, system_only, why_skip
from test_s7_services import CART

GAME = 'EYECATCH_TEST+OWN_EYECATCH_TEST+CELLS_TEST'
INT1_FRAMES = 60                                 # INT1_FIRST_TEST: SYSTEM_INT1 serves that many vertical blanks of the game, SYSTEM_IO the rest


def scratch(case: unittest.TestCase) -> Path:
    out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s10-cells-'))
    case.addCleanup(shutil.rmtree, out, True)
    return out


@unittest.skipUnless(MAME, NO_MAME)
class TheCells(unittest.TestCase):
    maxDiff = None

    def play(self, variant: str, frames: int, inputs: str = '', poke: str = '', at: str = '') -> dict:
        out = scratch(self)
        extra = (('--poke-at', poke) if poke else ()) + (('--peek-at', at) if at else ())
        result = run_harness(out, CART, frames, watch='000122', inputs=inputs, peek='1005F0:4,100600:32', roms=built_cart_variant(GAME + variant), extra=extra)
        count = int.from_bytes(result['peek'][0x1005F0][:2], 'big')
        records = [result['peek'][0x100600][i:i + 4] for i in range(0, count, 4)]
        lines = [line.split() for line in (out / 'peekat.txt').read_text().splitlines()] if at else []
        return {'entries': [(f, r) for f, _, r in result['watch']], 'records': [(r[0], r[1], r[2:].hex()) for r in records],
                'at': {(int(f), int(a, 16)): int(d, 16) for f, a, d in lines}}

    def test_t10_4_a_wait_served_by_system_int1(self):
        """The main program writes $01 and goes on at $00: one turn a frame while SYSTEM_INT1 serves; then the $01 stays through the SYSTEM_IO calls."""
        turns, cell = 0x1005F2, 0x10FE8C
        run = self.play('+INT1_FIRST_TEST', 400, at=f'320:{turns:X}:2,340:{turns:X}:2,372:{turns:X}:2,372:{cell:X}:1,399:{turns:X}:2,399:{cell:X}:1')
        self.assertEqual(run['at'][340, turns] - run['at'][320, turns], 20, 'a turn a frame')
        self.assertLessEqual(abs(run['at'][372, turns] - INT1_FRAMES), 1, 'as many turns as frames served')
        self.assertEqual((run['at'][372, cell], run['at'][399, cell]), (1, 1), 'SYSTEM_IO leaves it')
        self.assertEqual(run['at'][399, turns], run['at'][372, turns])

    def entries(self) -> list[tuple]:
        """What each entry finds of the two cells, the game having left $01 and $12 $34 there (before the first one, the harness at 290): a boot with the
        demo's end by a coin, then a boot with a demo that returns."""
        before = '290:10FE8C:01,290:10FDB0:12,290:10FDB1:34'
        coin, back = self.play('', 340, '320:coin:3', before), self.play('+RETURN_TEST', 400, '', before)
        self.assertEqual([[r for _, r in run['entries']] for run in (coin, back)], [[0, 2, 3], [0, 2, 2, 2]])
        return coin['records'] + back['records']

    def test_t10_4_at_the_entries(self):
        self.assertEqual([(r, served) for r, served, _ in self.entries()], [(0, 0), (2, 0), (3, 0), (0, 0), (2, 0), (2, 0), (2, 0)], '$10FE8C is $00')

    def test_t50_7_at_the_entries(self):
        left = '1234'
        self.assertEqual([(r, asked) for r, _, asked in self.entries()], [(0, '0000'), (2, left), (3, left), (0, '0000'), (2, left), (2, left), (2, left)])


    def test_no_message_waits_at_an_entry(self):
        """v3/23 §4 (spec-v5.19): a game ended while it fills its messages (the pointer moved, the busy cell set, the harness at 320) finds them put back."""
        left = '320:10FDC1:08,320:10FDC2:01'
        for name, variant, frames, inputs, last in (('a coin', '', 345, '330:coin:3', 3), ('a demo ends', '+RETURN_TEST', 352, '', 2),
                                                    ('a play ends', '+RETURN_TEST+USERMODE2_TEST', 352, '', 2), ('the short start', None, 356, '', 2)):
            with self.subTest(name):
                out = scratch(self)
                roms = built_cart_variant('EYECATCH_TEST+RETURN_TEST' if variant is None else GAME + variant)
                result = run_harness(out, CART, frames, watch='000122', inputs=inputs, roms=roms,
                                     extra=('--poke-at', left, '--peek-at', '329:10FDBE:5', '--entry-log', '122', '--entry-cells', '10FDBE:5'))
                self.assertEqual((out / 'peekat.txt').read_text().split()[2].lower(), '0010ff0801', 'as the game left them')
                entries = [line.split()[2].split('=')[1] for line in (out / 'entries.txt').read_text().splitlines() if line.split()[1] == 'E']
                self.assertEqual([r for _, _, r in result['watch']], [0, 2, last])
                self.assertEqual(entries[1:], ['0010FF0000'] * 2)


@unittest.skipIf(why_skip(), why_skip())
class Rbff2(unittest.TestCase):
    def test_t10_5_the_demo_goes_on_without_any_input(self):
        """Its picture went still about 25 frames after the entry of request 2, for good, while nobody cleared $10FE8C."""
        if not (Path(ROMS) / 'rbff2.zip').exists():
            self.skipTest(f'{ROMS} holds no rbff2.zip')
        out = scratch(self)
        roms = f'{system_only()};{Path(ROMS).resolve()}'
        entry = next(f for f, _, r in run_harness(out, 'rbff2', 660, watch='000122', roms=roms)['watch'] if r == 2)
        frames = [entry + after for after in (130, 216, 300, 520, 900)]
        result = run_harness(scratch(self), 'rbff2', frames[-1], watch='000122', roms=roms, snap=','.join(map(str, frames)))
        pictures = {hashlib.sha256(read_png(result['snap'][f])[2]).hexdigest() for f in frames}
        self.assertGreaterEqual(len(pictures), 4, f'a demo that moves: the pictures at {frames}')


if __name__ == '__main__':
    unittest.main()
