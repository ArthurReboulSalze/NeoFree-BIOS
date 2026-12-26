"""F6 (spec/features/04, « Sound »): the sound test: tones made by the menu's Z80 routine (src/menu/sound.z80), the sound CPU's answer. Test
T-04-4: the replies, and a recording of the machine's sound. MIT licence, see ../LICENSE."""
from __future__ import annotations

import array
import math
import shutil
import tempfile
import unittest
import wave
from pathlib import Path

from f_util import CART, ENTER, FIX_MAP, Screen, picture_hash, presses, run, run_harness
from s2_util import MAME, NO_MAME

OPEN = 'up up up a up a'                        # « Hardware tests », then its last line
PLATE = 6
#: The picture of the screen as it opens. A wanted change of the look changes it: look at the picture, then write the new value.
PICTURE = '68d0d9f44b63e128'
TONES = ['Square wave 1', 'Square wave 2', 'Square wave 3', 'FM tone, left', 'FM tone, right', 'FM tone, both']
#: For each tone: is it heard on the left, on the right; its note in Hz.
HEARD = [(True, True, 440), (True, True, 553), (True, True, 658), (True, False, 440), (False, True, 440), (True, True, 440)]


@unittest.skipUnless(MAME, NO_MAME)
class Sound(unittest.TestCase):

    def show(self, keys: str, more: int = 16, **options) -> tuple[Screen, str]:
        frames = 30 + 8 * len(keys.split()) + more
        result, _ = run('sound', CART, frames, inputs=f'{ENTER},{presses(keys)}', vram=FIX_MAP, **options)
        return Screen(result['vram'][0x7000]), picture_hash(result['snap'][frames])

    def test_as_it_opens(self):
        shown, picture = self.show(OPEN)
        self.assertEqual(shown.row_of('Sound   '), 9, 'the title')
        rows = [shown.row_of(name) for name in TONES]
        self.assertEqual(rows, sorted(rows))
        self.assertEqual(shown.palette_of(TONES[0]), PLATE)
        self.assertIn('Sound CPU  answers', shown.text())
        self.assertIn('Playing    nothing', shown.text())
        self.assertEqual(shown.text_outside_the_safe_area(), [])
        self.assertEqual(picture, PICTURE)

    def test_the_way_back(self):
        """To the list of the tests, on the same line, whatever was played."""
        shown, _ = self.show(f'{OPEN} down down a b', more=24)
        self.assertEqual(shown.palette_of('Sound'), PLATE)
        self.assertIn('Crosshatch', shown.text())

    def test_the_longest_name(self):
        """The frame around the words stays whole (the review of wave 2, finding 3), and a shorter name leaves nothing of the longer one."""
        shown, _ = self.show(f'{OPEN} down down down down a')
        self.assertEqual(shown.rows[25][5:36].rstrip(), 'Playing    FM tone, right')
        self.assertEqual(shown.words[36 * 32 + 25], shown.words[36 * 32 + 24], 'the right edge')
        shown, _ = self.show(f'{OPEN} down down down down a up up a')
        self.assertEqual(shown.rows[25][5:36].rstrip(), 'Playing    Square wave 3')

    def test_a_sound_cpu_that_does_not_answer(self):
        """REG_SOUND read as 0: the screen says so, plays nothing, and can be left."""
        dead = {'extra': ('--force-read', '320000:FF:00')}
        for keys in (OPEN, f'{OPEN} service service a'):
            shown, _ = self.show(keys, more=40, **dead)
            self.assertIn('Sound CPU  does not answer', shown.text())
            self.assertIn('Playing    nothing', shown.text())
        self.assertIn('Crosshatch', self.show(f'{OPEN} service service b', more=30, **dead)[0].text())

    def test_an_old_reply_is_not_an_answer(self):
        """A sound CPU that stopped after its last « silence »: the reply to $20 stays in the register (docs/reviews/whole-rom-20261224.md, 14)."""
        for keys in (OPEN, f'{OPEN} a', f'{OPEN} c'):
            shown, _ = self.show(keys, extra=('--force-read', '320000:FF:A0'))
            self.assertIn('Sound CPU  does not answer', shown.text())
            self.assertIn('Playing    nothing', shown.text())

    def test_a_press_is_not_lost(self):
        """B for two frames right after « Play », whether the sound CPU answers or not: the same review, 20; spec/features/02, a press acts within 2 frames."""
        for name, options in (('answers', {}), ('dead', {'extra': ('--force-read', '320000:FF:00')})):
            for after in range(1, 5):
                with self.subTest(name, after=after):
                    at = 30 + 8 * len(OPEN.split()) + 8
                    result, _ = run('sound-press', CART, at + 16, inputs=f'{ENTER},{presses(OPEN)},{at}:a:3,{at + after}:b:2', vram=FIX_MAP, **options)
                    self.assertIn('Crosshatch', Screen(result['vram'][0x7000]).text())

    def test_the_tones(self):
        """T-04-4: each tone played, then stopped: its command is answered; it is heard at its note, on its side; then nothing."""
        out = Path(tempfile.mkdtemp(prefix='neofree-tones-'))
        self.addCleanup(shutil.rmtree, out, True)
        first, step = 100, 80
        inputs = [ENTER, presses(OPEN)]
        for i in range(6):
            at = first + step * i
            inputs += [f'{at}:a:3', f'{at + 40}:c:3', f'{at + 60}:down:3']
        run_harness(out, CART, first + 6 * step, inputs=','.join(inputs), extra=('--wav', '--z80log'))
        times = dict(map(int, line.split()) for line in (out / 'frametimes.txt').read_text().splitlines())
        with wave.open(str(out / 'sound.wav')) as sound:
            rate, channels = sound.getframerate(), sound.getnchannels()
            samples = array.array('h', sound.readframes(sound.getnframes()))
        self.assertEqual(channels, 2)

        def heard(frame: int, side: int) -> tuple[float, float]:
            """(level, note in Hz) over ten frames from `frame`."""
            start, end = (times[f] * rate // 1_000_000 for f in (frame, frame + 10))
            part = samples[start * 2 + side:end * 2 + side:2]
            middle = sum(part) / len(part)
            level = math.sqrt(sum((x - middle) ** 2 for x in part) / len(part))
            return level, sum(a < middle <= b for a, b in zip(part, part[1:])) * rate / len(part)
        for i, (left, right, note) in enumerate(HEARD):
            with self.subTest(TONES[i]):
                for side, wanted in enumerate((left, right)):
                    level, found = heard(first + step * i + 15, side)
                    if wanted:
                        self.assertGreater(level, 500)
                        self.assertAlmostEqual(found, note, delta=12)
                    else:
                        self.assertLess(level, 5)
                    self.assertLess(heard(first + step * i + 55, side)[0], 5, 'after « stop »')
        log = [line.split()[1:] for line in (out / 'z80.txt').read_text().splitlines()]
        sent = [line[-1] for line in log if line[0] == 'snd-r']
        replies = [line[-1] for line in log if line[0] == 'w0C']
        self.assertEqual(sent, ['3F', '20'] + [command for i in range(6) for command in ('3F', '20', f'{0x21 + i:02X}', '3F', '20')])
        self.assertEqual(replies, [f'{int(command, 16) | 0x80:02X}' for command in sent])


if __name__ == '__main__':
    unittest.main()
