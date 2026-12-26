"""The first three tunes of the opening, composed for this project (README.md says by whom and how). Standard library only:

    python docs/sound/jingles.py NAME OUT      NAME: aube, borne or horizon; OUT: the score to write (src/menu/make_jingle.py)

A piece is a list of register writes of the YM2610 for each frame of the opening (spec/features/06; the frames of font/opening_art.py), made by
the small functions below: four FM channels, three square waves, noise. No sample. src/menu/jingle.z80 plays it, one frame at a time.
The registers: Yamaha's manual [D-005] and the chip's datasheet [D-004]. MIT licence, see ../../LICENSE."""
from __future__ import annotations

import math
import sys
from collections import defaultdict
from pathlib import Path

FRAMES = 232                                    # the opening's; the music is over by then
CLOCK = 8_000_000
FRAME_RATE = 59.1856

# What the picture does, in frames (font/opening_art.py)
SUN, SUN_UP, SLIDE, ARMS, SECOND_STEM, SLANTED, FIRST_STEM = 6, 70, 86, 98, 121, 131, 145
LETTERS = [156 + 3 * n for n in range(8)]       # F R E E B I O S start to rise
GLEAM, GLEAM_OUT = 199, 221

NOTES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def hertz(note: str | float) -> float:
    """'A4', 'C#5', 'Bb3', or a number of half tones (69 = A4)."""
    if isinstance(note, str):
        number = NOTES[note[0]] + note.count('#') - note.count('b') + 12 * (int(note[-1]) + 1)
    else:
        number = note
    return 440 * 2 ** ((number - 69) / 12)


class Voice:
    """The settings of an FM channel. operators: slots 1 to 4, each (detune, multiple, level down in steps of 0.75 dB, key scale, attack, decay,
    second decay, sustain level, release)."""

    def __init__(self, algorithm: int, feedback: int, *operators: tuple[int, ...]):
        self.algorithm, self.feedback, self.operators = algorithm, feedback, operators
        self.carriers = {0: [3], 1: [3], 2: [3], 3: [3], 4: [1, 3], 5: [1, 2, 3], 6: [1, 2, 3], 7: [0, 1, 2, 3]}[algorithm]


#                  det mul level ks att dec dec2 sus rel
PAD = Voice(4, 3, (3, 1, 40, 0, 12, 6, 0, 2, 6), (0, 2, 0, 0, 9, 4, 0, 1, 6), (7, 1, 44, 0, 10, 5, 0, 2, 6), (0, 3, 6, 0, 8, 4, 0, 1, 6))
SOFT = Voice(4, 2, (3, 1, 42, 0, 13, 6, 0, 2, 7), (1, 1, 0, 0, 11, 5, 0, 1, 7), (7, 2, 50, 0, 12, 6, 0, 2, 7), (5, 1, 4, 0, 10, 5, 0, 1, 7))
BELL = Voice(4, 0, (0, 7, 38, 1, 31, 13, 8, 5, 6), (0, 2, 0, 1, 31, 12, 10, 3, 6), (0, 14, 52, 1, 31, 16, 10, 6, 6), (0, 4, 14, 1, 31, 14, 11, 4, 6))
BASS = Voice(2, 5, (0, 1, 26, 0, 31, 12, 4, 3, 8), (0, 2, 44, 0, 31, 14, 6, 5, 8), (0, 1, 30, 0, 31, 12, 4, 3, 8), (0, 1, 0, 0, 31, 9, 7, 2, 9))
STAB = Voice(4, 5, (3, 1, 26, 1, 31, 12, 6, 4, 8), (0, 1, 0, 0, 31, 11, 9, 2, 8), (7, 2, 34, 1, 31, 13, 6, 4, 8), (0, 1, 2, 0, 31, 11, 9, 2, 8))
LEAD = Voice(4, 6, (0, 1, 30, 0, 31, 8, 2, 2, 8), (0, 1, 0, 0, 31, 7, 3, 1, 8), (3, 2, 38, 0, 31, 9, 2, 2, 8), (5, 1, 5, 0, 31, 7, 3, 1, 8))
BRASS = Voice(4, 5, (3, 1, 30, 0, 17, 7, 1, 1, 7), (0, 1, 0, 0, 20, 7, 1, 1, 7), (7, 1, 32, 0, 15, 7, 1, 1, 7), (0, 1, 1, 0, 19, 7, 1, 1, 7))
DRUM = Voice(4, 4, (0, 1, 24, 0, 31, 18, 14, 4, 9), (0, 1, 0, 0, 31, 13, 13, 3, 9), (0, 3, 30, 0, 31, 20, 14, 6, 9), (0, 1, 6, 0, 31, 14, 14, 4, 9))


class Score:
    def __init__(self) -> None:
        self.writes: dict[int, tuple[list, list]] = defaultdict(lambda: ([], []))
        self.voices: list[Voice | None] = [None] * 4
        self.softer = [0] * 4
        self.mixer: dict[int, int] = {}         # frame -> what the mixer register becomes
        self.write(0, 0, 0x07, 0x3F)
        for channel in range(3):
            self.write(0, 0, 0x08 + channel, 0)

    def write(self, frame: float, half: int, register: int, value: int) -> None:
        self.writes[round(frame)][half].append((register, value))

    # --- the FM channels, 0 to 3 -----------------------------------------------------------------------------------------------------------
    def fm(self, channel: int, frame: float, register: int, value: int) -> None:
        self.write(frame, channel // 2, register + 1 + channel % 2, value)

    def voice(self, channel: int, frame: float, voice: Voice, side: str = 'both', softer: int = 0, wobble: int = 0) -> None:
        """The channel's settings, 30 writes: in a frame of their own, before its first note. wobble: the slow oscillator's vibrato, 0 to 7."""
        self.voices[channel], self.softer[channel] = voice, softer
        for slot, (detune, multiple, level, scale, attack, decay, second, sustain, release) in enumerate(voice.operators):
            at = (0, 8, 4, 12)[slot]            # the four addresses of a register are those of the slots 1, 3, 2, 4 [D-005, p. 20]
            if slot in voice.carriers:
                level += softer
            for register, value in ((0x30, detune << 4 | multiple), (0x40, min(level, 127)), (0x50, scale << 6 | attack), (0x60, decay),
                                    (0x70, second), (0x80, sustain << 4 | release), (0x90, 0)):
                self.fm(channel, frame, register + at, value)
        self.fm(channel, frame, 0xB0, voice.feedback << 3 | voice.algorithm)
        self.fm(channel, frame, 0xB4, {'left': 0x80, 'right': 0x40, 'both': 0xC0}[side] | wobble)

    def level(self, channel: int, frame: float, softer: int) -> None:
        voice = self.voices[channel]
        for slot in voice.carriers:
            self.fm(channel, frame, 0x40 + (0, 8, 4, 12)[slot], min(voice.operators[slot][2] + self.softer[channel] + softer, 127))

    def pitch(self, channel: int, frame: float, note) -> None:
        number, block = 144 * hertz(note) * 2 ** 20 / CLOCK * 2, 0
        while number >= 1235:
            number, block = number / 2, block + 1
        self.fm(channel, frame, 0xA4, block << 3 | round(number) >> 8)
        self.fm(channel, frame, 0xA0, round(number) & 0xFF)

    def off(self, channel: int, frame: float) -> None:
        self.write(frame, 0, 0x28, (1, 2, 5, 6)[channel])

    def note(self, channel: int, frame: float, note, length: float = 0) -> None:
        self.off(channel, round(frame) - 1)     # a frame before: the chip looks at the keys only once every 18 microseconds
        self.pitch(channel, frame, note)
        self.write(frame, 0, 0x28, 0xF0 | (1, 2, 5, 6)[channel])
        if length:
            self.off(channel, frame + length)

    def glide(self, channel: int, start: int, end: int, first: float, last: float, shape=lambda t: t) -> None:
        for frame in range(start, end + 1):
            self.pitch(channel, frame, first + (last - first) * shape((frame - start) / (end - start)))

    def drum(self, channel: int, frame: float, note, length: float) -> None:
        """A note that starts seven half tones higher and falls to its own in four frames."""
        frame, low = round(frame), 69 + 12 * math.log2(hertz(note) / 440)
        self.note(channel, frame, low + 7, length)
        self.glide(channel, frame + 1, frame + 4, low + 5, low)

    # --- the square waves, 0 to 2 ----------------------------------------------------------------------------------------------------------
    def mix(self, frame: int, channel: int, tone: bool, noise: bool = False) -> None:
        self.write(frame, 0, 'mixer', (channel, tone, noise))

    def beep(self, channel: int, frame: float, note, levels: list[int], noise: int = 0, tone: bool = True) -> None:
        """A note whose level changes on every frame (levels 0 to 15), a last 0 added; noise: its period, 1 to 31, 0 for none."""
        frame = round(frame)
        if tone:
            period = round(CLOCK / 64 / hertz(note))
            self.write(frame, 0, 2 * channel, period & 0xFF)
            self.write(frame, 0, 2 * channel + 1, period >> 8)
        if noise:
            self.write(frame, 0, 0x06, noise)
        self.mix(frame, channel, tone, bool(noise))
        for n, level in enumerate([*levels, 0]):
            self.write(frame + n, 0, 0x08 + channel, level)

    # --- the file --------------------------------------------------------------------------------------------------------------------------
    def frames(self) -> list[tuple[list, list]]:
        """The writes of each frame: keys off, the first half, the second, keys on; of several to one register in a frame, the last (but keys, in their order)."""
        mixer, found = 0x3F, []
        for frame in range(FRAMES):
            halves = []
            for half in self.writes.get(frame, ([], [])):
                kept: dict = {}
                keys = []
                for register, value in half:
                    if register == 'mixer':
                        channel, tone, noise = value
                        mixer = mixer & ~(9 << channel) | (not tone) << channel | (not noise) << channel + 3
                        register, value = 0x07, mixer
                    if register == 0x28:
                        keys.append((register, value))
                    else:
                        kept[register] = value
                halves.append((list(kept.items()), keys))
            first, keys = halves[0]
            offs = [k for k in dict.fromkeys(keys) if not k[1] & 0xF0]
            ons = [k for k in dict.fromkeys(keys) if k[1] & 0xF0]
            found.append((offs, first, halves[1][0], ons))
        return found

    def text(self) -> str:
        """The score, in the format of src/menu/make_jingle.py."""
        return ''.join(f'{frame} {half} {register:02X} {value:02X}\n' for frame, (offs, first, second, ons) in enumerate(self.frames())
                       for half, writes in (('A', offs), ('A', first), ('B', second), ('A', ons)) for register, value in writes)


def fall(start: float, frames: int, end: float = 0) -> list[int]:
    return [round(start + (end - start) * n / frames) for n in range(frames)]


def soft_step(t: float) -> float:
    return t * t * (3 - 2 * t)


PULSE = 11.6                                    # the picture's own beat: 98, 110, 121, 133, 145, 156 ... all its strokes start on it


def beat(number: float) -> float:
    return 98 + PULSE * number


def aube() -> Score:
    """« Aube » (dawn): calm. One warm chord opens with the sun, slow bells climb with it; the letters are a soft run; the gleam a last bell."""
    s = Score()
    s.write(1, 0, 0x22, 0x08 | 3)
    s.voice(0, 0, PAD, softer=16, wobble=1)
    s.voice(1, 1, SOFT, softer=15, wobble=2)
    s.voice(2, 2, BELL, 'left', softer=0)
    s.voice(3, 3, BELL, 'right', softer=0)
    # the sun rises: D and its fifth, then the ninth above
    s.note(0, SUN, 'D2', 78)
    s.note(1, 30, 'E4', 54)
    for n, (at, note) in enumerate(((beat(-7), 'A3'), (beat(-5), 'D4'), (beat(-3), 'F#4'), (beat(-2), 'A4'))):
        s.note(2 + n % 2, at, note, 40)
    # it slides, E and N come out: G, then A
    s.note(0, SLIDE, 'G1', 33)
    s.note(1, SLIDE, 'B3', 33)
    s.note(2, ARMS, 'D5', 22)
    s.note(3, beat(1), 'B4', 22)
    s.note(0, SECOND_STEM, 'A1', 33)
    s.note(1, SECOND_STEM, 'D4', 22)
    s.note(1, FIRST_STEM, 'C#4', 9)
    s.note(2, SECOND_STEM, 'E5', 22)
    s.note(3, SLANTED + 2, 'B4', 22)
    s.note(2, FIRST_STEM, 'A4', 10)
    # FREEBIOS: home, and a run of eight
    s.note(0, LETTERS[0], 'D2', 44)
    s.note(1, LETTERS[0], 'F#4', 44)
    for n, (at, note) in enumerate(zip(LETTERS, ('D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5'))):
        s.note(2 + n % 2, at, note, 24)
        s.beep(n % 3, at, 12 + 69 + (5, 7, 9, 12, 14, 17, 19, 21)[n] - 12, fall(8, 9))
    # the gleam
    s.note(2, GLEAM, 'A5', 12)
    s.note(3, GLEAM + 3, 'D5', 10)
    for channel in (0, 1):
        for n in range(1, 11):
            s.level(channel, 198 + 2 * n, 3 * n)
    return s


def borne() -> Score:
    """« Borne » (the arcade cabinet): lively. Square waves climb with the sun over a bass, a stab for each stroke of E and N, a fast run for the
    letters, a chord that rings; the gleam sweeps up."""
    s = Score()
    s.voice(0, 0, BASS, softer=4)
    s.voice(1, 1, STAB, 'left', softer=10)
    s.voice(2, 2, STAB, 'right', softer=10)
    s.voice(3, 3, LEAD, softer=8)
    half = PULSE / 2
    # the sun: E flat, F, G, up and up; bass on the beat, noise off it
    steps = [('C2', (60, 67, 72, 75)), ('Eb2', (63, 70, 75, 79)), ('F2', (65, 72, 77, 81)), ('G2', (67, 74, 79, 83))]
    for bar, (bass, chord) in enumerate(steps):
        for n in range(4):
            at = beat(-8 + 2 * bar) + n * half
            s.beep(0, at, chord[n], fall(9, 5, 3))
            s.beep(1, at + half / 2, chord[n], fall(5, 5, 1))
            if n % 2:
                s.beep(2, at, 0, fall(7, 3), noise=4, tone=False)
            else:
                s.note(0, at, bass if not n else 12 + 36 + {'C2': 0, 'Eb2': 3, 'F2': 5, 'G2': 7}[bass], 5)
    # E: three arms; N: up, the slanted stroke falls, up again
    for n, (a, b) in enumerate((('G4', 'C5'), ('G4', 'C5'), ('A4', 'D5'))):
        at = ARMS + n * PULSE * .75
        s.note(1, at, a, 5)
        s.note(2, at, b, 5)
        s.beep(2, at, 0, fall(9, 4), noise=9, tone=False)
        s.note(0, at, ('C2', 'C2', 'D2')[n], 5)
    s.note(3, SECOND_STEM, 'G5')
    s.note(0, SECOND_STEM, 'Eb2', 8)
    s.note(1, SECOND_STEM, 'Bb4', 7)
    s.note(2, SECOND_STEM, 'Eb5', 7)
    s.glide(3, SLANTED, FIRST_STEM - 1, 79, 65, soft_step)
    s.note(0, SLANTED + 2, 'F2', 8)
    s.note(3, FIRST_STEM, 'G5', 8)
    s.note(0, FIRST_STEM, 'G2', 8)
    s.note(1, FIRST_STEM, 'B4', 7)
    s.note(2, FIRST_STEM, 'D5', 7)
    s.beep(2, FIRST_STEM, 0, fall(9, 8), noise=6, tone=False)
    # FREEBIOS: eight notes, then the chord they lead to
    for n, (at, note) in enumerate(zip(LETTERS, (72, 74, 76, 79, 81, 84, 86, 88))):
        s.beep(n % 2, at, note, fall(10, 6, 2))
        if not n % 4:
            s.note(0, at, ('C2', 'G2')[n // 4], 9)
    end = LETTERS[-1] + 6
    s.note(0, end, 'C2', 26)
    s.note(1, end, 'G4', 26)
    s.note(2, end, 'E5', 26)
    s.note(3, end, 'C5', 22)
    s.beep(2, end, 0, fall(11, 16), noise=3, tone=False)
    for n in range(6):                          # the gleam
        s.beep(n % 2, GLEAM + 3 * n, (84, 86, 88, 91, 93, 96)[n], fall(10 - n, 6))
    return s


def horizon() -> Score:
    """« Horizon »: wide and grave. A deep tone climbs an octave with the sun, brass answers each stroke, and a minor piece ends in major."""
    s = Score()
    s.write(1, 0, 0x22, 0x08 | 4)
    s.voice(0, 0, PAD, softer=6)
    s.voice(1, 1, BRASS, 'left', softer=14, wobble=1)
    s.voice(2, 2, BRASS, 'right', softer=14, wobble=1)
    s.voice(3, 3, DRUM, softer=4)
    # the sun: from A up to A
    s.note(0, SUN, 'A0')
    s.glide(0, SUN, SUN_UP, 21, 33, soft_step)
    for n in range(0, 9):                       # a far rumble, louder as it comes
        s.beep(2, SUN + 7 * n, 0, [1 + n // 2] * 7, noise=31, tone=False)
    s.drum(3, SUN_UP, 'A2', 10)
    s.note(1, SUN_UP, 'E4', 14)
    s.note(2, SUN_UP, 'A4', 14)
    s.off(0, SLIDE - 2)
    # the strokes
    for at, bass, low, high, length in ((ARMS, 'D1', 'A4', 'F5', 21), (SECOND_STEM, 'F1', 'C5', 'A5', 22), (FIRST_STEM, 'E1', 'B4', 'G#5', 10)):
        s.note(0, at, bass, length - 1)
        s.note(1, at, low, length - 1)
        s.note(2, at, high, length - 1)
        s.drum(3, at, {'D1': 'D3', 'F1': 'F2', 'E1': 'E2'}[bass], 9)
        s.beep(2, at, 0, fall(9, 9), noise=20, tone=False)
    s.drum(3, beat(1), 'D3', 8)
    s.drum(3, SLANTED + 2, 'F2', 8)
    # FREEBIOS: home, in major; the letters run above
    s.note(0, LETTERS[0], 'A1', 44)
    s.note(1, LETTERS[0], 'C#5', 44)
    s.note(2, LETTERS[0], 'A5', 44)
    s.drum(3, LETTERS[0], 'A2', 11)
    s.beep(2, LETTERS[0], 0, fall(12, 26), noise=8, tone=False)
    for n, (at, note) in enumerate(zip(LETTERS, (69, 73, 76, 81, 73, 76, 81, 85))):
        s.beep(n % 2, at, note, fall(8, 8, 1))
    s.drum(3, LETTERS[4], 'A2', 8)
    s.drum(3, LETTERS[-1] + 3, 'A2', 10)
    for n in range(7):                          # the gleam
        s.beep(n % 2, GLEAM + 3 * n, (81, 85, 88, 93, 97, 100, 105)[n], fall(7 - n * .7, 7))
    for channel in (0, 1, 2):
        for n in range(1, 11):
            s.level(channel, 198 + 2 * n, 3 * n)
    return s


PIECES = {'aube': aube, 'borne': borne, 'horizon': horizon}


def main() -> None:
    name, out = sys.argv[1:]
    text = PIECES[name]().text()
    Path(out).write_text(f'; « {name} », made by docs/sound/jingles.py. MIT licence, see ../../LICENSE.\n{text}', encoding='utf-8', newline='\n')
    print(f'{name}: {text.count(chr(10))} writes')


if __name__ == '__main__':
    main()
