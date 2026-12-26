"""Tests of tools/fixmap_hash.py on made-up data (spec v1/00): the recipe of spec/observations/nam1975-trace.md.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

import s2_util  # noqa: F401  (puts tools/ on the path)

from fixmap_hash import cells, fixmap_hash, read_vram


def reference(words: list[int]) -> str:
    """The recipe, written again in the plainest way."""
    return hashlib.sha256(' '.join('%04X' % w for w in words).encode()).hexdigest()[:16]


class FixmapHash(unittest.TestCase):
    def test_a_blank_map_hashes_as_the_recipe_says(self):
        words = [0x0020] * 1280
        self.assertEqual(fixmap_hash(words), reference(words))
        self.assertEqual(len(fixmap_hash(words)), 16)

    def test_the_masks_hide_the_prompt_row_and_the_first_two_cells(self):
        words = [0x0320] * 1280
        blank = list(words)
        for x in range(12, 28):
            words[x * 32 + 18] = 0x0350 + x               # a prompt at row 18, columns 12-27
            blank[x * 32 + 18] = 0x0020
        words[0] = words[1] = 0x40FF
        blank[0] = blank[1] = 0x0020
        self.assertEqual(fixmap_hash(words), reference(blank))
        self.assertEqual(fixmap_hash(words, masked=False), reference(words))

    def test_cells_outside_the_masks_count(self):
        words = [0x0020] * 1280
        changed = list(words)
        changed[11 * 32 + 18] = 0x0041                    # row 18, column 11: outside the mask
        self.assertNotEqual(fixmap_hash(changed), fixmap_hash(words))
        changed = list(words)
        changed[2] = 0x0041                               # $7002: outside the mask
        self.assertNotEqual(fixmap_hash(changed), fixmap_hash(words))

    def test_upper_case_four_digit_words(self):
        words = [0xABCD] + [0x000F] * 1279
        self.assertEqual(fixmap_hash(words, masked=False), reference(words))
        self.assertNotEqual(fixmap_hash(words, masked=False),
                            hashlib.sha256(' '.join('%04x' % w for w in words).encode()).hexdigest()[:16])

    def test_rejects_a_short_map(self):
        with self.assertRaises(ValueError):
            fixmap_hash([0] * 1279)

    def test_reads_the_harness_file_and_cuts_rows(self):
        words = [(x << 8) | y for x in range(40) for y in range(32)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'vram.txt')
            path.write_text('8000 0001 0002\n7000 ' + ' '.join('%04X' % w for w in words) + '\n')
            self.assertEqual(read_vram(path), words)
        self.assertEqual(cells(words, 18, range(13, 16)), [0x0D12, 0x0E12, 0x0F12])


if __name__ == '__main__':
    unittest.main()
