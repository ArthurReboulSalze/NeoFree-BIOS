"""The LO table generator: properties of the rule, and, when the player's own dump is given, equality with it (the dump is never stored here)."""
import os
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import gen_lo


class LoTableTests(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(len(gen_lo.row(0)), 256)
        self.assertEqual(len(gen_lo.table()), 65536)
        self.assertEqual(len(gen_lo.image()), 131072)
        self.assertEqual(gen_lo.image()[:65536], gen_lo.image()[65536:])

    def test_a_row_shows_shrink_plus_one_distinct_ascending_lines_then_padding(self):
        for v in (0, 1, 27, 127, 128, 254, 255):
            lines = gen_lo.row(v)[:v + 1]
            self.assertEqual(list(lines), sorted(set(lines)))
            self.assertEqual(len(set(lines)), v + 1)
            self.assertTrue(all(b == 0xFF for b in gen_lo.row(v)[v + 1:]) or v == 255)

    def test_rows_are_nested_one_new_line_each(self):
        previous = set()
        for v in range(256):
            current = set(gen_lo.row(v)[:v + 1])
            self.assertTrue(previous <= current)
            self.assertEqual(len(current - previous), 1)
            previous = current

    def test_the_tallest_row_is_the_identity_and_small_rows_start_where_the_rule_says(self):
        self.assertEqual(list(gen_lo.row(255)), list(range(256)))
        self.assertEqual(gen_lo.row(0)[0], 0x88)
        self.assertEqual(list(gen_lo.row(3)[:4]), [0x08, 0x48, 0x88, 0xC8])

    @unittest.skipUnless(os.environ.get('NEO_OPEN_BIOS_LO_REFERENCE'), 'set NEO_OPEN_BIOS_LO_REFERENCE to the player\'s own LO dump to compare')
    def test_equals_the_players_dump(self):
        dump = Path(os.environ['NEO_OPEN_BIOS_LO_REFERENCE']).read_bytes()
        self.assertEqual(gen_lo.table(), dump[:65536])


if __name__ == '__main__':
    unittest.main()
