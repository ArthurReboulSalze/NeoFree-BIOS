"""F-06's music (spec/features/06 §3): the player (src/menu/jingle.z80), its tool (src/menu/make_jingle.py), and what the 68000 sends it
(src/menu/opening.s). The tunes of the class Played are this file's own: a few steady notes; TheTunes hears those of the ROM. MIT licence, see ../LICENSE."""
from __future__ import annotations

import array
import math
import shutil
import sys
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from f_draws import TUNE as THE_TUNE, before, counts, memory, packed
from f_util import CART, CONSOLE, ENTER, FIRST_ENTRY, LATER_ENTRY, resets, roms_with, run_harness
from s2_util import MAME, NO_MAME, ROOT
from test_s6_panel import ROMS, why_skip

sys.path[:0] = [str(ROOT / 'src' / 'menu')]
import build as build_tool                      # noqa: E402
import make_jingle                              # noqa: E402
from asm68k import Asm68k                       # noqa: E402
from asmz80 import AsmZ80                       # noqa: E402
from swap16 import swap16                       # noqa: E402
from make_jingle import BadScore, pack, parse   # noqa: E402

MENU = ROOT / 'src' / 'menu'
TUNES = len(list((MENU / 'tunes').glob('*.txt')))
FRESH, USED = FIRST_ENTRY, LATER_ENTRY
NEXT, FADE, STOP, SILENCE = '29', '2A', '2B', '20'                      # the commands (jingle.z80, sound.z80)
END = [STOP, '2C', '2D', '2E', '2F', SILENCE]                           # the end: silence, then each voice emptied
START = 'start'                                 # $30 and up: the first frame of a tune; `Take.tunes` has which ones
FIRST = 3                                       # opening frame f is played after the harness's frame f + 3


def sine(voice: int, frame: int, block_number: int, side: int, release: int = 0x0F) -> str:
    """A steady note on one of the FM voices 0 to 3: its fourth operator alone. block_number: the two registers of its pitch, in one."""
    half, at = 'AB'[voice // 2], 1 + voice % 2
    rows = [(0xB0, 7), (0xB4, side), (0x3C, 1), (0x4C, 12), (0x5C, 0x1F), (0x6C, 0), (0x7C, 0), (0x8C, release), (0x9C, 0),
            (0xA4, block_number >> 8), (0xA0, block_number & 0xFF)]
    return ''.join(f'{frame} {half} {register + at:02X} {value:02X}\n' for register, value in rows) + f'{frame} A 28 {0x80 | (1, 2, 5, 6)[voice]:02X}\n'


def off(voice: int, frame: int) -> str:
    return f'{frame} A 28 {(1, 2, 5, 6)[voice]:02X}\n'


def square(channel: int, frame: int, period: int, level: int) -> str:
    return f'{frame} A 07 {0x3F & ~(1 << channel):02X}\n{frame} A {2 * channel:02X} {period & 255:02X}\n{frame} A {2 * channel + 1:02X} {period >> 8:02X}\n' \
           f'{frame} A {8 + channel:02X} {level:02X}\n'


A440, A880 = 0x240E, 0x2C0E                     # number $40E = 144 x 440 x 2^20 / 8 MHz / 2^3 [D-005], in the blocks 4 and 5
LEFT, RIGHT, BOTH = 0x80, 0x40, 0xC0
#: One note after the other: a voice of each half, a square wave, the last frame.
TUNE = (sine(0, 0, A440, LEFT) + off(0, 40) + sine(3, 60, A880, RIGHT) + off(3, 100) + square(1, 120, 284, 12) + '160 A 09 00\n'
        + sine(2, 200, A440, BOTH) + off(2, 230) + '231 A 07 3F\n')
#: Notes that nothing in the score ends, on every voice and every square wave; released as they are set, the FM ones would last for seconds.
ENDLESS = (''.join(sine(voice, voice, A440, BOTH, 2) for voice in range(4))
           + '4 A 07 38\n' + ''.join(f'4 A {register:02X} {value:02X}\n' for register, value in ((0, 142), (2, 142), (4, 142), (8, 10), (9, 10), (10, 10))))


class Tool(unittest.TestCase):

    def unpack(self, data: bytes) -> list[tuple[int, int, int, int]]:
        """Played as jingle.z80 does."""
        writes, at, frame = [], 0, -1
        while data[at]:
            frame += data[at]
            at += 1
            while data[at]:
                half, count = data[at] >> 7, data[at] & 0x7F
                writes += [(frame, half, *data[at + 1 + 2 * n:at + 3 + 2 * n]) for n in range(count)]
                at += 1 + 2 * count
            at += 1
        self.assertEqual(at + 1, len(data))
        return writes

    def test_nothing_is_lost(self):
        for score in ('', TUNE, ENDLESS, '231 A 08 00\n', '5 B 31 01 ; a comment\n\n; another\n5 A 31 02\n5 B 32 03\n'):
            writes = parse(score)
            self.assertEqual(self.unpack(pack(writes)), writes)
        self.assertEqual(len(parse(TUNE)), 45)

    def test_the_length(self):
        """One frame less than the opening has; a longer one would only be another number: a wait of more than 255 frames is packed too."""
        self.assertEqual(make_jingle.FRAMES, 291, 'the frames 0 to 290 [spec/features/06 §3]')
        for frame in (254, 255, 256, 509, 510, 700):
            writes = [(frame, 0, 8, 1), (frame + 256, 1, 0x31, 2)]
            self.assertEqual(self.unpack(pack(writes)), writes)

    def test_what_is_refused(self):
        for what, score in {'not «': '3 A 28', 'line 2: not «': '3 A 28 01\n3 C 28 01', 'frames 0 to 290': '291 A 08 00', 'after frame 9': '9 A 08 00\n8 A 08 00',
                            r'register \$24': '0 A 24 01', r'register \$10': '0 B 10 01', r'register \$30': '0 A 30 01', r'register \$07 of half B': '0 B 07 01',
                            r'register \$A9': '0 A A9 01', r'key \$F0': '0 A 28 F0', 'bits 6 and 7': '0 A 07 C0', 'voice 1 twice': '4 A 28 01\n4 A 28 F1',
                            'frame 4: a pitch': '4 A A5 24\n5 A A1 0E', 'frame 6: a pitch': '6 A A1 0E\n6 A A5 24', 'frame 7: a pitch': '7 A A1 0E',
                            'frame 8: a pitch': '8 A A5 24\n8 A A6 22\n8 A A1 0E\n8 A A2 0A', 'frame 9: a pitch': '9 A A5 24\n9 B A1 0E', 'voice 2 twice': '4 A 28 72\n4 A 28 12',
                            'cycles': '7 A 08 01\n' * 46}.items():
            with self.subTest(score[:20]), self.assertRaisesRegex(BadScore, what):
                pack(parse(score))
        pack(parse('7 A 08 01\n' * 45))
        pack(parse('4 A 28 01\n4 A A5 24\n4 A A1 0E\n4 A 28 F1'))
        long = pack(parse(''.join(f'{frame} A 08 01\n' * 44 for frame in range(232))))
        with self.assertRaisesRegex(BadScore, 'bytes'):
            make_jingle.data_text([long, long])
        for wrong in ([], [b'\0'] * 16):
            with self.assertRaisesRegex(BadScore, 'tunes: 1 to 15'):
                make_jingle.data_text(wrong)
        self.assertEqual(make_jingle.size([b'\0'] * 15), 45)

    def test_what_is_left_on(self):
        self.assertEqual(make_jingle.left_on(parse(TUNE)), [])
        self.assertEqual(make_jingle.left_on(parse(ENDLESS)), ['FM voice 1', 'FM voice 2', 'FM voice 5', 'FM voice 6',
                                                               'square wave 1', 'square wave 2', 'square wave 3'])

    def test_the_committed_data(self):
        """src/menu/jingle_data.z80 and tune_count.inc are what the tool makes of src/menu/tunes/. One tune leaves a note on:
        its drum, whose sound dies away by itself; the end stops it as it does any other."""
        writes = {path.name: parse(path.read_text(encoding='utf-8')) for path in sorted((MENU / 'tunes').glob('*.txt'))}
        left = {name: make_jingle.left_on(tune) for name, tune in writes.items()}
        self.assertEqual({name: notes for name, notes in left.items() if notes}, {'07-grid.txt': ['FM voice 5']})
        tunes = [pack(tune) for tune in writes.values()]
        self.assertEqual((MENU / 'jingle_data.z80').read_bytes(), make_jingle.data_text(tunes).encode('ascii'))
        self.assertEqual((MENU / 'tune_count.inc').read_bytes(), make_jingle.count_text(tunes).encode('ascii'))


class TheEnd(unittest.TestCase):

    def test_nothing_is_left_of_a_tune(self):
        """The commands $2B to $2F write each register a score can write, always the same value: what a game's sound program finds is the same whatever
        the tune. Read in the assembled program; each within the millisecond of spec/features/01 §5."""
        asm = AsmZ80()
        asm.assemble_file(str(MENU / 'sound.z80'))
        program = asm.build_image(build_tool.Z80_MENU_BASE, build_tool.Z80_MENU_SIZE, 0)
        symbols = {name.lower(): int(value, 16) for value, _, name in map(str.split, asm.format_map().splitlines())}
        table = symbols['stops'] - build_tool.Z80_MENU_BASE
        last, keys = {}, set()
        for command in range(5):
            at, = struct.unpack_from('<H', program, table + 2 * command)
            at -= build_tool.Z80_MENU_BASE
            cycles = make_jingle.REST
            while program[at]:
                half, count = program[at] >> 7, program[at] & 0x7F
                pairs = program[at + 1:at + 1 + 2 * count]
                for register, value in zip(pairs[::2], pairs[1::2]):
                    if register == make_jingle.KEYS:
                        keys.add(value)
                    else:
                        last[half, register] = value
                cycles += make_jingle.RUN + make_jingle.PAIR * count
                at += 1 + 2 * count
            self.assertLessEqual(cycles, make_jingle.MOST_CYCLES, command)
        self.assertEqual(keys, make_jingle.KEY_CHANNELS)
        self.assertEqual(set(last), {(half, register) for half in (0, 1) for register in make_jingle.FM}
                         | {(0, register) for register in make_jingle.SQUARE | {make_jingle.SLOW}})


class Take:
    """A recording: what is heard on each side at the frames of the opening, and the commands of the 68000 with their frames."""

    def __init__(self, result: dict, out: Path):
        self.entry = result['watch'][0][0] if result['watch'] else None
        self.times = dict(map(int, line.split()) for line in (out / 'frametimes.txt').read_text().splitlines())
        with wave.open(str(out / 'sound.wav')) as sound:
            self.rate = sound.getframerate()
            self.samples = array.array('h', sound.readframes(sound.getnframes()))
        log = [line.split() for line in (out / 'z80.txt').read_text().splitlines()]
        #: from the core's first command on: the commands, the replies and the ROM switches, with their frames
        self.core = log[next((at for at, line in enumerate(log) if line[1:] == ['snd-r', '01']), len(log)):]
        first = range(0x30, 0x30 + TUNES)
        self.sent = [(int(line[0]), START if int(line[-1], 16) in first else line[-1]) for line in log if line[1] == 'snd-r']
        self.replies = [START if int(line[-1], 16) - 0x80 in first else line[-1] for line in log if line[1] == 'w0C']
        self.first = next((int(line[-1], 16) for line in log if line[1] == 'snd-r'), None)
        self.tunes = [int(line[-1], 16) - 0x30 for line in log if line[1] == 'snd-r' and int(line[-1], 16) in first]

    def heard(self, frame: int, side: int, frames: int = 8) -> tuple[float, float]:
        """(level, note in Hz) over a few frames from the opening's `frame`."""
        start, end = (self.times[f + FIRST] * self.rate // 1_000_000 for f in (frame, frame + frames))
        part = self.samples[start * 2 + side:end * 2 + side:2]
        middle = sum(part) / len(part)
        return (math.sqrt(sum((x - middle) ** 2 for x in part) / len(part)),
                sum(a < middle <= b for a, b in zip(part, part[1:])) * self.rate / len(part))

    def level(self, frame: int, frames: int = 2) -> float:
        return max(self.heard(frame, side, frames)[0] for side in (0, 1))


def roms_playing(score: str, count: int = TUNES) -> Path:
    """The ROM with this music, whatever the tune, and `count` of them."""
    source = Path(tempfile.mkdtemp(prefix='neofree-jingle-'))
    unittest.addModuleCleanup(shutil.rmtree, source, True)
    shutil.copytree(MENU, source / 'menu')
    tunes = [pack(parse(score))] * count
    (source / 'menu' / 'jingle_data.z80').write_text(make_jingle.data_text(tunes), encoding='ascii', newline='\n')
    (source / 'menu' / 'tune_count.inc').write_text(make_jingle.count_text(tunes), encoding='ascii', newline='\n')
    roms = source / 'roms'
    shutil.copytree(roms_with('f_menu'), roms)
    (roms / 'neogeo' / 'sm1.sm1').write_bytes(build_tool.z80_rom(source / 'menu' / 'sound.z80'))
    put_system_rom(roms, source / 'menu' / 'menu.s')
    return roms


def put_system_rom(roms: Path, menu: Path) -> None:
    """The system ROM with this menu module, in place of the one of the rompath."""
    program, = (path for path in (roms / 'neogeo').iterdir() if path.name.startswith('sp-s2'))
    program.write_bytes(swap16(build_tool.system_rom(menu=menu)))


@unittest.skipUnless(MAME, NO_MAME)
class Played(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tune, cls.endless = roms_playing(TUNE), roms_playing(ENDLESS)

    def take(self, roms: Path, frames: int = FRESH + 20, *, game: str = CART, out: Path | None = None, extra: tuple = (), **options) -> Take:
        if out is None:
            out = Path(tempfile.mkdtemp(prefix='neofree-take-'))
            self.addCleanup(shutil.rmtree, out, True)
        self.out = out
        return Take(run_harness(out, game, frames, roms=roms, watch='122', extra=('--wav', '--z80log', *extra), **options), out)

    def test_the_notes(self):
        """Each note at its frame, at its pitch, on its side; silence between; the first entry at its frame."""
        take = self.take(self.tune)
        for frame, sides, note in ((4, (True, False), 440), (64, (False, True), 880), (124, (True, True), 440), (204, (True, True), 440)):
            for side, wanted in enumerate(sides):
                with self.subTest(frame=frame, side=side):
                    level, found = take.heard(frame, side)
                    if wanted:
                        self.assertGreater(level, 500)
                        self.assertAlmostEqual(found, note, delta=12)
                    else:
                        self.assertLess(level, 5)
        for frame in (45, 105, 165, 190, 233):
            self.assertLess(take.level(frame, 8), 5, frame)
        for frame in (0, 60, 200):              # it starts in its frame, not one before nor one after
            self.assertGreater(take.level(frame, 1), 300, frame)
        self.assertLess(take.level(59, 1), 5)
        self.assertLess(take.level(199, 1), 5)
        self.assertEqual(take.entry, FRESH)

    def test_the_commands(self):
        """One in each frame of the opening, then the stop and the silence, answered, before the core's own first command."""
        for name, frames, used in (('fresh', FRESH - 8, False), ('used', USED - 8, True)):
            with self.subTest(name):
                take = self.take(self.tune, **({'out': self.out, 'keep_home': True} if used else {}))
                self.assertEqual([command for _, command in take.sent[:frames + 6]], [START, *[NEXT] * (frames - 2), *END, '01'])
                self.assertEqual([frame for frame, _ in take.sent[:frames]], list(range(take.sent[0][0], take.sent[0][0] + frames)))
                self.assertEqual(take.replies[:frames + 5], [START, *['A9'] * (frames - 2), *(f'{int(command, 16) | 0x80:02X}' for command in END)])
                self.assertEqual(take.entry, USED if used else FRESH)

    def test_the_core_goes_on_as_without_it(self):
        """The seam (docs/reviews/whole-rom-20261224.md, « Not judged »): from the core's first command to the sound CPU, the same commands and replies, in
        the same frames, as with the core's stand-in for the menu (src/menu_stub.s), which has no opening; on both kinds of boot, and with a press just before the end."""
        folder = Path(tempfile.mkdtemp(prefix='neofree-no-opening-'))
        self.addCleanup(shutil.rmtree, folder, True)
        shutil.copytree(self.endless, folder / 'roms')
        put_system_rom(folder / 'roms', ROOT / 'src' / 'menu_stub.s')
        ours = None
        for used in (False, True):
            without = self.take(folder / 'roms', out=folder / 'machine', keep_home=used)
            self.assertNotIn(START, [command for _, command in without.sent])
            self.assertIn(['w0C', '01'], [line[1:] for line in without.core])
            for inputs in ('', f'{(USED if used else FRESH) - 11}:a:3')[:1 + used]:
                with self.subTest(used=used, inputs=inputs):
                    take = self.take(self.endless, out=ours, keep_home=used, inputs=inputs)
                    ours = ours or self.out
                    self.assertEqual(take.core, without.core)
                    self.assertEqual(take.entry, without.entry)

    def test_the_end_stops_everything(self):
        """Notes the score never ends: heard to the opening's end, silent when it has returned."""
        take = self.take(self.endless)
        stop = next(frame for frame, command in take.sent if command == STOP) - FIRST
        self.assertGreater(take.level(stop - 3), 500)
        self.assertLess(take.level(stop + 1), 5)
        self.assertLess(take.level(FRESH - 4 - FIRST, 20), 5, 'T-06-9: from F - 4 on')
        self.assertEqual(take.entry, FRESH)

    def test_a_press_ends_the_score(self):
        """The notes that come later in the score are not played."""
        take = self.take(self.tune, inputs='50:a:3')
        self.assertEqual([command for _, command in take.sent].count(FADE), 1)
        self.assertLess(take.level(55, FRESH - 70), 5)

    def test_a_press_fades_it(self):
        take = self.take(self.endless, inputs='100:a:3')
        press = next(frame for frame, command in take.sent if command == FADE) - FIRST
        self.assertAlmostEqual(press, 100 - FIRST, delta=3)
        self.assertGreater(take.level(press - 3), 500)
        self.assertGreater(take.level(press + 1, 1), 50, 'a fade, not a cut')
        self.assertLess(take.level(press + 20, 60), 5)
        self.assertEqual(take.entry, FRESH)

    def test_a_press_at_the_very_end(self):
        """The fade cut by the stop, while the last picture stays (a fresh machine) and at the animation's end (a used one): nothing runs into the
        core's first command."""
        used = None
        for entry, presses in ((FRESH, range(FRESH - 14, FRESH - 5)), (USED, range(USED - 14, USED - 5))):
            for at in presses:
                with self.subTest(entry=entry, at=at):
                    take = self.take(self.endless, inputs=f'{at}:a:3', **({'out': used, 'keep_home': True} if entry == USED else {}))
                    used = used or self.out
                    # a press seen in the last frames comes after the stop
                    self.assertEqual(FADE in [command for _, command in take.sent], at < entry - 8)
                    self.assertLess(take.level(next(frame for frame, command in take.sent if command == '01') - FIRST), 5)
                    self.assertEqual(take.entry, entry)

    def test_the_menu_during_it(self):
        take = self.take(self.endless, inputs='100:test:40')
        stop = next(frame for frame, command in take.sent if command == STOP)
        self.assertEqual(take.sent[-6:], [(stop, command) for command in END], 'nothing sent after them')
        self.assertLess(take.level(stop - FIRST + 1, 60), 5)

    def test_the_sound_test_after_it(self):
        """The tones of the menu are as they were: the voice they use is set again (spec/features/04)."""
        take = self.take(self.endless, 330, inputs='100:test:20,' + ','.join(
            f'{130 + 10 * n}:{key}:3' for n, key in enumerate('up up up a up a down down down a'.split())))
        self.assertEqual(take.sent[-1][1], '24')
        level, note = take.heard(290, 0)
        self.assertGreater(level, 500)
        self.assertAlmostEqual(note, 440, delta=12)
        self.assertLess(take.heard(290, 1)[0], 5)

    def test_no_opening_no_music(self):
        """The menu asked for from power-on, and a home console: not one command of the player."""
        for name, options in (('menu', {'inputs': ENTER}), ('console', {'extra': CONSOLE})):
            with self.subTest(name):
                self.assertFalse({START, NEXT, FADE, STOP} & {command for _, command in self.take(self.endless, 100, **options).sent})

    def test_a_sound_cpu_that_does_not_answer(self):
        """REG_SOUND read as 0: the boot does not wait for it, and the score does not go on without its start."""
        take = self.take(self.tune, extra=('--force-read', '320000:FF:00'))
        self.assertEqual(take.entry, FRESH)
        self.assertEqual({command for _, command in take.sent if command not in ('01', '03')}, {START, STOP}, 'given up at once')

    @unittest.skipIf(why_skip(), why_skip())
    def test_a_game_that_restarts(self):
        """mslug3 restarts the machine in request 0, its own sound program in the sound CPU meanwhile: the music has played
        once, and the boot after the restart gives the sound CPU the core's own commands only (spec/features/01 §3, `spec-features-v1.20`)."""
        if not (Path(ROMS) / 'mslug3.zip').exists():
            self.skipTest(f'{ROMS} holds no mslug3.zip')
        system = Path(tempfile.mkdtemp(prefix='neofree-restart-'))
        self.addCleanup(shutil.rmtree, system, True)
        shutil.copytree(self.endless / 'neogeo', system / 'neogeo')
        take = self.take(f'{system};{Path(ROMS).resolve()}', 800, game='mslug3')
        for command, reply in ((START, START), (STOP, 'AB')):
            self.assertEqual([sum(sent == command for _, sent in take.sent), take.replies.count(reply)], [1, 1])
        reset, = resets(self.out)
        self.assertLess(max(frame for frame, sent in take.sent if sent in (START, NEXT, FADE, STOP)), reset)
        self.assertTrue([sent for frame, sent in take.sent if frame > reset], 'the core\'s commands of the second boot')


@unittest.skipUnless(MAME, NO_MAME)
class TheTunes(unittest.TestCase):
    """The ROM as it is, on one machine from boot to boot."""

    def setUp(self):
        self.machine = Path(tempfile.mkdtemp(prefix='neofree-tunes-'))
        self.addCleanup(shutil.rmtree, self.machine, True)

    def boot(self, again: bool = True, frames: int = USED + 20, extra: tuple = (), **options) -> Take:
        result = run_harness(self.machine, CART, frames, roms=options.pop('roms', None) or roms_with('f_menu'), watch='122', keep_home=again,
                             extra=('--wav', '--z80log', *extra), **options)
        take = Take(result, self.machine)
        self.assertEqual(take.entry, USED if again else FRESH)
        return take

    def test_each_tune(self):
        """Heard to its end, silent before the game; a press ends it."""
        self.boot(False)
        for tune in range(TUNES):
            data = packed(before({THE_TUNE: tune}, counts()))
            for press in (None, 100):
                with self.subTest(tune=tune, press=press):
                    memory(self.machine, data)
                    take = self.boot(inputs=f'{press}:a:3' if press else '')
                    self.assertEqual(take.tunes, [tune])
                    end = press + 20 if press else USED - 8
                    self.assertGreater(max(take.level(frame, 8) for frame in range(8, end - 30, 8)), 300)
                    self.assertLess(take.level(end, USED - 11 - end if press else 5), 60, 'silent')
                    self.assertLess(take.level(USED - 4 - FIRST, 20), 5)


if __name__ == '__main__':
    unittest.main()
