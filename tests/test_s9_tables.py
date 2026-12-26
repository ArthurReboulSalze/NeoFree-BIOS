"""Spec v5/20 (spec-v5.7, spec-v5.31): our own lookup tables at $C02000-$C043FF, T-20-1 to T-20-3, which need no emulator, and T-20-5, a game that reads the
half sine (the player's own file, NEO_OPEN_BIOS_ROMS, read by MAME only; skipped without it or without NEO_OPEN_BIOS_MAME).

The expected bytes are computed here again from the formulas of spec/v5/20 §2, apart from tools/gen_tables.py; nothing is compared with another
system ROM (docs/CLEAN_ROOM.md, « The lookup tables »). MIT licence, see ../LICENSE."""
from __future__ import annotations

import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from s2_util import TOOLS, build_tool, built, run_harness
from test_s6_panel import ROMS, system_only, why_skip

START, END = 0x2000, 0x4400                     # offsets of $C02000-$C043FF in the system ROM


def nearest(v: float) -> int:
    """§2's round: the nearest integer, halves away from zero."""
    return int(math.copysign(math.floor(abs(v) + 0.5), v))


def expected() -> bytes:
    """The 9,216 bytes of §1, from §2's formulas."""
    out = bytearray()
    for y in range(64):
        for x in range(64):
            out.append(0 if x == y == 0 else nearest(64 * math.atan2(y, x) / (math.pi / 2)))
    for y in range(64):
        for x in range(64):
            out.append(nearest(math.hypot(x, y)))
    sine = b''.join(struct.pack('>H', nearest(65535 * math.sin(math.pi * k / 128))) for k in range(128))
    out += sine + sine
    table, r = list(range(256)), 0x4E464231
    for i in range(255, 0, -1):
        r = (1664525 * r + 1013904223) & 0xFFFFFFFF
        j = r % (i + 1)
        table[i], table[j] = table[j], table[i]
    out += bytes(table) + bytes(256)
    return bytes(out)


class Tables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = (built() / 'sp-s2.bin').read_bytes()[START:END]

    def test_t20_1_the_formulas(self):
        """T-20-1: all 9,216 bytes equal §2's formulas."""
        want = expected()
        self.assertEqual(len(self.tables), len(want))
        first = next((i for i, (a, b) in enumerate(zip(self.tables, want)) if a != b), None)
        self.assertIsNone(first, f'first difference at ${0xC00000 + START + (first or 0):X}')

    def test_t20_1_the_shapes(self):
        """The few values §2 names: the angle 0 along y = 0, 64 along x = 0, 32 on the diagonal; the distance 0 to 89; the half sine 0 at k = 0
        and 65535 at k = 64, its second copy the same; $C04300-$C043FF zero."""
        angle, distance = self.tables[:0x1000], self.tables[0x1000:0x2000]
        self.assertEqual({angle[x] for x in range(64)}, {0})
        self.assertEqual({angle[64 * y] for y in range(1, 64)}, {64})
        self.assertEqual({angle[65 * k] for k in range(1, 64)}, {32})
        self.assertEqual((min(distance), max(distance)), (0, 89))
        sine = self.tables[0x2000:0x2100]
        self.assertEqual((sine[0:2], sine[128:130]), (b'\x00\x00', b'\xff\xff'))
        self.assertEqual(self.tables[0x2100:0x2200], sine)
        self.assertEqual(self.tables[0x2300:0x2400], bytes(256))

    def test_t20_2_in_the_rom_and_the_same_at_every_build(self):
        """T-20-2: the ROM image holds them at $C02000-$C043FF (the swapped file too); two builds give the same bytes."""
        swapped = (built() / 'mame' / 'neogeo' / 'sp-s2.sp1').read_bytes()[START:END]
        self.assertEqual(bytes(b for pair in zip(swapped[1::2], swapped[0::2]) for b in pair), self.tables)
        self.assertEqual(build_tool.system_rom()[START:END], self.tables)

    def test_t20_3_a_permutation(self):
        """T-20-3: the random table holds every value 0-255 once."""
        self.assertEqual(sorted(self.tables[0x2200:0x2300]), list(range(256)))

    def test_the_generators_help_on_a_windows_console(self):
        """The help prints where the output is cp1252 (the review of wave 5, docs/reviews/wave5.md)."""
        shown = subprocess.run([sys.executable, '-B', str(TOOLS / 'gen_tables.py'), '--help'], capture_output=True,
                               env={**os.environ, 'PYTHONIOENCODING': 'cp1252'})
        self.assertEqual(shown.returncode, 0, shown.stderr.decode('cp1252', 'replace'))


@unittest.skipIf(why_skip(), why_skip())
class APlayThatGoesOn(unittest.TestCase):
    def test_t20_5_a_throw_arrives(self):
        """T-20-5 (spec-v5.31, Q-074): 2020bb on the arcade machine, Start at 400 then A all along. The game reads the half sine at each throw: with a table half as
        high it stood still at a pitch and read it no more."""
        if not (Path(ROMS) / '2020bb.zip').exists():
            self.skipTest(f'{ROMS} holds no 2020bb.zip')
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s9-tables-'))
        self.addCleanup(shutil.rmtree, out, True)
        run_harness(out, '2020bb', 5401, roms=f'{system_only()};{Path(ROMS).resolve()}', extra=('--clock', 'none', '--read-log', 'C04000:512', '--log-from', '1000'),
                    inputs=','.join(['300:coin:6', '400:start:6', *(f'{at}:a:6' for at in range(400, 5381, 60))]))
        frames = {int(line.split()[0]) for line in (out / 'entries.txt').read_text().splitlines()}
        self.assertGreater(len(frames), 200)
        self.assertGreater(max(frames), 5000)


if __name__ == '__main__':
    unittest.main()
