"""Tests of the S2 build tools: the font and its fix tiles (tools/make_sfix.py), the word swap (tools/swap16.py).

MIT licence, see ../LICENSE."""
from __future__ import annotations

import unittest

from s2_util import ROOT

import make_sfix
from swap16 import swap16


def single_pixel(row: int, column: int) -> list[list[int]]:
    glyph = [[0] * 8 for _ in range(8)]
    glyph[row][column] = 1
    return glyph


class FixTileFormat(unittest.TestCase):
    """The byte layout of spec/v0/04: byte b = row b & 7; b >> 3 picks the column pair (2: 0-1, 3: 2-3, 0: 4-5, 1: 6-7); left pixel in bits 3-0."""

    def test_one_pixel_lands_in_the_specified_byte_and_nibble(self):
        for (row, column), (byte, value) in {
            (0, 0): (16, 0x01), (0, 1): (16, 0x10), (0, 2): (24, 0x01), (0, 3): (24, 0x10),
            (0, 4): (0, 0x01), (0, 5): (0, 0x10), (0, 6): (8, 0x01), (0, 7): (8, 0x10),
            (5, 0): (21, 0x01), (7, 7): (15, 0x10), (3, 4): (3, 0x01),
        }.items():
            with self.subTest(row=row, column=column):
                tile = make_sfix.pack_tile(single_pixel(row, column))
                expected = bytearray(32)
                expected[byte] = value
                self.assertEqual(tile, bytes(expected))

    def test_pack_then_unpack_gives_the_glyph_back(self):
        glyph = [[(row * 8 + column) % 16 for column in range(8)] for row in range(8)]
        self.assertEqual(make_sfix.unpack_tile(make_sfix.pack_tile(glyph)), glyph)

    def test_image_places_tile_n_at_n_times_32_and_is_zero_elsewhere(self):
        image = make_sfix.image({0x41: single_pixel(0, 0)})
        self.assertEqual(len(image), 131072)
        self.assertEqual(image[0x41 * 32 + 16], 1)
        self.assertEqual(sum(image), 1)


class OurFont(unittest.TestCase):
    def setUp(self):
        self.glyphs = make_sfix.parse_font((ROOT / 'font' / 'glyphs.txt').read_text(encoding='ascii'))

    def test_covers_printable_ascii_exactly(self):
        self.assertEqual(sorted(self.glyphs), list(range(0x20, 0x7F)))

    def test_space_is_blank_and_every_other_glyph_has_pixels(self):
        for code, glyph in self.glyphs.items():
            with self.subTest(char=chr(code)):
                pixels = sum(map(sum, glyph))
                self.assertEqual(pixels == 0, code == 0x20)

    def test_glyphs_are_distinct(self):
        shapes = [tuple(map(tuple, g)) for g in self.glyphs.values()]
        self.assertEqual(len(set(shapes)), len(shapes))

    def test_parse_errors_are_reported_with_the_line(self):
        for text, message in (('U+0041\n########\n', 'rows, not 8'), ('########\n', 'before any'),
                              ('U+0041\n#######x\n', '8 characters'), ('U+0141\n', 'outside tiles')):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, message):
                make_sfix.parse_font(text)

    def test_preview_shows_every_glyph(self):
        text = make_sfix.preview(self.glyphs)
        self.assertIn('U+0041', text)
        self.assertIn('U+007E', text)


class Swap16(unittest.TestCase):
    def test_exchanges_the_bytes_of_each_word(self):
        self.assertEqual(swap16(bytes.fromhex('0010F300 00C00402')), bytes.fromhex('1000 00F3 C000 0204'))

    def test_is_its_own_inverse(self):
        data = bytes(range(256)) * 4
        self.assertEqual(swap16(swap16(data)), data)

    def test_rejects_an_odd_length(self):
        with self.assertRaises(ValueError):
            swap16(b'abc')


if __name__ == '__main__':
    unittest.main()
