"""The game's own block, its high scores among it, outlives the power (spec/v3/20 §3, spec-v5.19): saved when request 0 returns and at every return from
request 2 or 3; not when a coin ends the demo, nor while the game runs.

* T-20-4, T-20-5 on our own test cartridge: its variant KEEP_TEST fills the whole block in request 0, and adds 2 or 3 to each byte in each request 2 or 3.
  Every byte is looked at, in the saved file of the board and at the next power-on's first entry.
* T-20-6 on nam1975, the player's own file (NEO_OPEN_BIOS_ROMS, read by MAME only).
Skipped without NEO_OPEN_BIOS_MAME. MIT licence, see ../LICENSE."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, ROOT, built_cart_variant, run_harness
from test_s10_coins import US, in_region
from test_s6_panel import ROMS, system_only, why_skip
from test_s7_services import CART

USER = 0x122
SHOWS_ITS_OWN, LEAVES_IT = 'EYECATCH_TEST+OWN_EYECATCH_TEST', 'EYECATCH_TEST'     # $114 = 1 and 0
AREAS = (0x320, 0x1320)                          # the data areas of the two places, from $D00000 on
SIZES = {'KEEP_85_TEST': (85, 0x101000), 'KEEP_2K_TEST': (2048, 0x101000), 'KEEP_4K_TEST': (4096, 0x101000), 'KEEP_TOP_TEST': (85, 0x10F300 - 85)}


def pattern(size: int, more: int = 0) -> bytes:
    """What request 0 writes, `more` added to each byte."""
    return bytes(((i * 0x0123 >> 8) + more) & 0xFF for i in range(size))


class Machine:
    """A board and its battery: power-ons one after the other, in one folder."""

    def __init__(self, case: unittest.TestCase):
        self.out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s10-blocks-'))
        case.addCleanup(shutil.rmtree, self.out, True)
        self.used = False

    def boot(self, game: str, roms, frames: int, block: tuple[int, int], inputs: str = '', log: str = '') -> dict:
        """`entries`: (frame, request, the block as the game finds it) for each entry; `returns`: (frame, request); `saved`: the first 64 KiB of the board's RAM."""
        size, address = block
        extra = ('--returns', '--entry-log', '122', '--entry-cells', f'{address:X}:{size}') + (('--write-log', log) if log else ())
        result = run_harness(self.out, game, frames, inputs=inputs, watch='000122', roms=roms, keep_home=self.used, extra=extra)
        self.used = True
        lines = [line.split() for line in (self.out / 'entries.txt').read_text().splitlines()]
        blocks = [bytes.fromhex(line[2].split('=')[1]) for line in lines if line[1] == 'E']
        users = [(frame, request) for frame, _, request in result['watch']]
        assert len(blocks) == len(users), (len(blocks), users)
        returns = [(int(f), int(r, 16)) for f, r in (line.split() for line in (self.out / 'returns.txt').read_text().splitlines() if line.strip())]
        file, = [p for p in (self.out / '_home' / 'nv').rglob('*') if p.is_file() and p.stat().st_size == 0x10000]
        swapped = file.read_bytes()
        saved = bytearray(len(swapped))
        saved[0::2], saved[1::2] = swapped[1::2], swapped[0::2]
        return {'entries': [(f, r, b) for (f, r), b in zip(users, blocks)], 'returns': returns, 'saved': bytes(saved), 'writes': [line for line in lines if line[1] == 'W']}


@unittest.skipUnless(MAME, NO_MAME)
class OurCartridge(unittest.TestCase):
    maxDiff = None

    def check(self, machine: Machine, keep: str, variant: str, frames: int, *, inputs: str = '', place: int = 0, last: int, more: int, region: int | None = None):
        """A first power-on to `frames`, whose last return is one of request `last`: the block saved with `more` in each byte; given back at the next one."""
        size, address = block = SIZES[keep]
        variant = f'{variant}+KEEP_TEST+{keep}'
        roms = built_cart_variant(variant) if region is None else in_region(region, variant)
        area = AREAS[place]
        first = machine.boot(CART, roms, frames, block, inputs, f'{0xD00000 + area:X}:1')
        end, request = first['returns'][-1]
        self.assertEqual(request, last, first['returns'])
        self.assertEqual(first['saved'][area:area + size], pattern(size, more), 'the copy, as the game left its block at the last return')
        if last:
            written = [int(line[0]) for line in first['writes'] if line[2] == 'r' and int(line[0]) > first['returns'][0][0] + 1]
            self.assertEqual(written, [f + 1 for f, r in first['returns'] if r], 'in the frame after each return, and at no other time')
            entry = next(f for f, _, _ in first['entries'] if f > end)
            self.assertTrue(end + 2 <= entry <= end + 8, (end, entry))
        again = machine.boot(CART, roms, 303, block)
        self.assertEqual([(f, r) for f, r, _ in again['entries']], [(300, 2)])
        self.assertEqual(again['entries'][0][2], pattern(size, more), 'given back at the next power-on')
        return first

    def test_t20_4_no_return(self):
        """Request 2 changes the block and does not return, or a coin ends it: the copy stays request 0's."""
        for name, inputs in (('no return', ''), ('a coin', '310:coin:6')):
            for keep in ('KEEP_85_TEST', 'KEEP_4K_TEST'):
                with self.subTest(name, keep=keep):
                    first = self.check(Machine(self), keep, SHOWS_ITS_OWN, 340, inputs=inputs, last=0, more=0)
                    self.assertEqual([r for _, r, _ in first['entries']], [0, 2, 3] if inputs else [0, 2])

    def test_t20_5_the_demo_returns(self):
        for keep in SIZES:
            for own in (SHOWS_ITS_OWN, LEAVES_IT):
                with self.subTest(keep=keep, own=own):
                    self.check(Machine(self), keep, own + '+RETURN_TEST', 356, last=2, more=2)

    def test_t20_5_twice(self):
        """Two demos: the second copy over the first."""
        self.check(Machine(self), 'KEEP_85_TEST', SHOWS_ITS_OWN + '+RETURN_TEST', 395, last=2, more=4)

    def test_t20_5_a_play_returns(self):
        """A coin ends the demo (its 2 stays in the block), request 3 adds 3 and returns."""
        for keep in SIZES:
            with self.subTest(keep=keep):
                first = self.check(Machine(self), keep, SHOWS_ITS_OWN + '+RETURN_TEST', 378, inputs='310:coin:6', last=3, more=5)
                self.assertEqual([r for _, r, _ in first['entries']][:3], [0, 2, 3])

    def test_t20_5_a_play_in_request_2_in_the_us(self):
        self.check(Machine(self), 'KEEP_2K_TEST', SHOWS_ITS_OWN + '+RETURN_TEST+USERMODE2_TEST', 354, last=2, more=2, region=US)

    def test_t20_5_two_games(self):
        """Each game's block in the area of its own place; the other's stays as it was."""
        machine = Machine(self)
        size, _ = SIZES['KEEP_4K_TEST']
        one = self.check(machine, 'KEEP_4K_TEST', SHOWS_ITS_OWN + '+RETURN_TEST', 356, last=2, more=2)
        two = self.check(machine, 'KEEP_85_TEST', SHOWS_ITS_OWN + '+RETURN_TEST+OTHER_GAME_TEST', 395, place=1, last=2, more=4)
        self.assertEqual(two['saved'][AREAS[0]:AREAS[0] + size], one['saved'][AREAS[0]:AREAS[0] + size])

    def test_the_block_goes_on_from_one_power_on_to_the_next(self):
        """Three evenings: 2 more at each one's demo end."""
        machine, block = Machine(self), SIZES['KEEP_85_TEST']
        roms = built_cart_variant(f'{SHOWS_ITS_OWN}+RETURN_TEST+KEEP_TEST+KEEP_85_TEST')
        found = [machine.boot(CART, roms, 352, block)['entries'][0] for _ in range(4)]
        self.assertEqual([(f, r) for f, r, _ in found], [(300, 0)] + [(300, 2)] * 3)
        self.assertEqual([b.hex() for _, _, b in found[1:]], [pattern(85, more).hex() for more in (2, 4, 6)])


@unittest.skipIf(why_skip(), why_skip())
class Nam1975(unittest.TestCase):
    def test_t20_6(self):
        """A play with one coin (the script of T-40-2) to 30 frames after its end, then the power off and on: the block as the play left it."""
        if not (Path(ROMS) / 'nam1975.zip').exists():
            self.skipTest(f'{ROMS} holds no nam1975.zip')
        script = json.loads((ROOT / 'spec' / 'observations' / 'returns' / 'nam1975-one-coin.json').read_text(encoding='utf-8'))['script']
        roms, block = f'{system_only()};{Path(ROMS).resolve()}', (4096, 0x100000)
        whole = Machine(self).boot('nam1975', roms, 3400, block, script)
        end = next((f for f, r in whole['returns'] if r == 3), None)
        self.assertIsNotNone(end, whole['returns'])
        machine = Machine(self)
        first = machine.boot('nam1975', roms, end + 30, block, script)
        self.assertEqual(first['returns'][-1], (end, 3))
        saved = first['saved'][AREAS[0]:AREAS[0] + 4096]
        at_the_entry = next(b for f, _, b in first['entries'] if f > end)
        early = Machine(self).boot('nam1975', roms, 330, block)['saved'][AREAS[0]:AREAS[0] + 4096]
        self.assertEqual(saved, at_the_entry, 'the copy = the block at the return (the next entry finds it untouched)')
        self.assertNotEqual(saved, early, 'the play has changed it since request 0')
        again = machine.boot('nam1975', roms, 301, block)
        self.assertEqual([(f, r) for f, r, _ in again['entries']], [(300, 2)])
        self.assertEqual(again['entries'][0][2], saved)


if __name__ == '__main__':
    unittest.main()
