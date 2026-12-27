"""F5 (spec/features/02 « What the menu offers », 05 « Keeping the values »): « About this ROM », and forgetting what the ROM keeps.
MIT licence, see ../LICENSE."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from f_util import CART, ENTER, FIX_MAP, Screen, picture_hash, presses, roms_with, run_harness
from s2_util import MAME, NO_MAME

PLATE = 6                                       # the palette of the chosen line (src/menu/colours.s)
OPEN = 'up a'                                   # the last line of the main screen
#: The picture of the screen on a fresh machine. A wanted change of the look changes it: look at the picture, then write the new value.
PICTURE = '21928f61d4297d88'


@unittest.skipUnless(MAME, NO_MAME)
class About(unittest.TestCase):

    def setUp(self):
        self.machine = Path(tempfile.mkdtemp(prefix='neofree-about-'))
        self.addCleanup(shutil.rmtree, self.machine, True)

    def show(self, keys: str, again: bool = False, cart: tuple = ('f_settings',), **options) -> tuple[Screen, dict]:
        frames = 30 + 8 * len(keys.split()) + 12
        result = run_harness(self.machine, CART, frames, roms=roms_with(*cart), inputs=f'{ENTER},{presses(keys)}', vram=FIX_MAP,
                             peek='D0F000:4096,10FD80:20', keep_home=again, **options)
        return Screen(result['vram'][0x7000]), dict(result, picture=picture_hash(result['snap'][frames]))

    def test_what_it_says(self):
        shown, result = self.show(OPEN)
        for words in ('About this ROM', 'MIT licence', 'free for every board', 'Region and mode      default',
                      'Game settings kept   0'):
            self.assertIn(words, shown.text())
        self.assertRegex(shown.text(), r'NeoFree BIOS +v\d')
        self.assertNotIn('menu', shown.text(), "the version is the ROM's (spec-features-v1.19)")
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        self.assertEqual(result['picture'], PICTURE)
        self.assertIn('Start the game', self.show(f'{OPEN} b')[0].text())

    def test_forget(self):
        """The USA chosen, one setting changed there and one in Europe: two are kept, for one game; « No » keeps them, « Yes » forgets them."""
        # the lines of the main screen: the region is the second, the settings the third, this screen the last
        first = 'down a left b down a right b up a right b down a right b up a left b up up a'
        shown, _ = self.show(first)
        self.assertIn('Region and mode      chosen', shown.text())
        self.assertIn('Game settings kept   2', shown.text())
        shown, _ = self.show(f'{OPEN} c', again=True)
        self.assertIn('Forget all of it?', shown.text())
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        shown, result = self.show(f'{OPEN} c b', again=True)
        self.assertNotIn('Forget all of it?', shown.text())
        self.assertIn('Game settings kept   2', shown.text())
        self.assertTrue(any(result['peek'][0xD0F000]))
        shown, result = self.show(f'{OPEN} c a', again=True, extra=('--write-log', 'D00000:65536,3A0000:32', '--log-from', '20'))
        addresses = [int(line.split()[3], 16) for line in (self.machine / 'entries.txt').read_text().splitlines()]
        self.assertEqual((addresses[0], addresses[-1]), (0x3A001D, 0x3A000D), 'unlocked before, locked after')
        self.assertEqual((min(addresses[1:-1]), max(addresses[1:-1])), (0xD0F000, 0xD0FFFF))
        self.assertIn('Region and mode      default', shown.text())
        self.assertIn('Game settings kept   0', shown.text())
        self.assertFalse(any(result['peek'][0xD0F000]))
        self.assertIn('Plays Europe, arcade', self.show(f'{OPEN} c a b', again=True)[0].text())

    def test_forget_changes_the_lines(self):
        """A layout for one of the two regions only: « Forget all » in the USA takes the line of the settings away, or brings it. The cursor stays on this
        screen's line, and that line is there once (docs/reviews/whole-rom-20261224.md, 13)."""
        for name, before, after in (('NO_EUROPE', True, False), ('NO_USA', False, True)):
            with self.subTest(name):
                cart = ('f_settings', name)
                self.assertEqual('Game settings' in self.show('down a left b', cart=cart)[0].text(), before)
                shown, _ = self.show(f'{OPEN} c a b', again=True, cart=cart)
                self.assertEqual('Game settings' in shown.text(), after)
                self.assertEqual(shown.palette_of('About this ROM'), PLATE)     # row_of: it is there once
                self.assertNotEqual(shown.palette_of('Restart'), PLATE)
                self.assertIn('Kept on this board', self.show('up a', again=True, cart=cart)[0].text())


if __name__ == '__main__':
    unittest.main()
