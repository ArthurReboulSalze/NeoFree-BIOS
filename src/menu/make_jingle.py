"""Pack the opening's music (spec/features/06 §3) for jingle.z80. Run by hand, not by the build:

    python src/menu/make_jingle.py        (the standard library only)
    python src/menu/make_jingle.py SCORE  (checks a score, writes nothing)

The tunes are the files of tunes/, in the order of their names; the ROM plays them in a shuffled order (saved.s). To add one: put its file there, run
this, build. It writes jingle_data.z80 and tune_count.inc.

A score is a text file: one write of a register of the sound chip on each line, in the order they are to be made,

    FRAME HALF REGISTER VALUE       ; a comment

FRAME, decimal: 0 is the opening's first picture, 290 the last one with sound; one frame is 1/59.1856 s, and all its writes are made at once, at its start.
HALF: A or B, the chip's two halves. REGISTER and VALUE: two hexadecimal digits. Frames never go back; several lines may have the same one.
The pitch of a voice is two registers, $A5 or $A6 first, then at once $A1 or $A2, always both [D-005 p. 24]. An empty score is silence. What the
player cannot do, or must not, is refused, with the line; a note left on at the end is only told: it sounds until the player stops it.

MIT licence, see ../../LICENSE."""
from __future__ import annotations

import sys
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMES = 291                                    # spec/features/06 §3: 0 to 290; the sound is stopped in the frame after them (opening.s)
MOST_BYTES = 0x4000                             # all the tunes, of the 24 KiB of the menu's sound program
MOST_TUNES = 15                                 # the commands $30 to $3E
MOST_CYCLES, PAIR, RUN, REST = 4000, 79, 65, 330        # of the sound CPU in a frame: one millisecond (jingle.z80)
SQUARE = {*range(0x0E)}                         # the square waves, their noise and envelope: the first half only
SLOW, KEYS = 0x22, 0x28                         # the slow oscillator; the keys: the first half only
FM = {base + channel for channel in (1, 2) for base in (*range(0x30, 0xA0, 4), 0xA0, 0xA4, 0xB0, 0xB4)}        # each half: its two channels
KEY_CHANNELS = {1, 2, 5, 6}
Write = tuple[int, int, int, int]               # frame, half (0 or 1), register, value


class BadScore(ValueError):
    """The score is refused: the message says where and why."""


def parse(text: str) -> list[Write]:
    writes: list[Write] = []
    for number, line in enumerate(text.splitlines(), 1):
        words = line.split(';')[0].split()
        if not words:
            continue
        try:
            frame, half, register, value = int(words[0]), 'AB'.index(words[1]), int(words[2], 16), int(words[3], 16)
            if len(words) != 4 or len(words[1]) != 1 or not (0 <= register <= 255 and 0 <= value <= 255):
                raise ValueError
        except (ValueError, IndexError):
            raise BadScore(f'line {number}: not « FRAME HALF REGISTER VALUE »: {line.strip()}') from None
        if not 0 <= frame < FRAMES:
            raise BadScore(f'line {number}: frame {frame}: the opening has the frames 0 to {FRAMES - 1}')
        if writes and frame < writes[-1][0]:
            raise BadScore(f'line {number}: frame {frame} after frame {writes[-1][0]}')
        if register not in FM and (half or register not in SQUARE | {SLOW, KEYS}):
            raise BadScore(f'line {number}: register ${register:02X} of half {words[1]}: not one of the FM voices or the square waves')
        if register == KEYS and value & 0x0F not in KEY_CHANNELS:
            raise BadScore(f'line {number}: key ${value:02X}: the FM voices are 1, 2, 5 and 6')
        if register == 0x07 and value > 0x3F:
            raise BadScore(f'line {number}: register $07: bits 6 and 7 are to be 0')
        writes.append((frame, half, register, value))
    return writes


def pack(writes: list[Write]) -> bytes:
    """The bytes of a tune."""
    out, last = bytearray(), -1
    for frame, group in groupby(writes, key=lambda w: w[0]):
        rows = list(group)
        for before, after in zip(rows, rows[1:]):       # the chip looks at the keys once every 18 microseconds: one write between is enough
            if before[2] == after[2] == KEYS and before[3] & 15 == after[3] & 15:
                raise BadScore(f'frame {frame}: the keys of voice {after[3] & 15} twice with nothing between: the chip may miss the first')
        for before, after in zip([None, *rows], [*rows, None]):
            upper = before[1:3] if before and before[2] in (0xA5, 0xA6) else None
            lower = (after[1], after[2] + 4) if after and after[2] in (0xA1, 0xA2) else None
            if upper != lower:
                raise BadScore(f'frame {frame}: a pitch is $A5 then at once $A1, or $A6 then at once $A2, of the same half')
        cycles = REST + PAIR * len(rows) + RUN * len(list(groupby(rows, key=lambda w: w[1])))
        if cycles > MOST_CYCLES:
            raise BadScore(f'frame {frame}: {len(rows)} writes take {cycles} cycles of the sound CPU, {MOST_CYCLES} at most (about 45 writes)')
        for _ in range((frame - last - 1) // 255):      # a longer wait: a frame with no write on the way
            out += b'\xFF\0'
            last += 255
        out.append(frame - last)
        last = frame
        for half, same in groupby(rows, key=lambda w: w[1]):
            pairs = [byte for _, _, register, value in same for byte in (register, value)]
            out += bytes([half << 7 | len(pairs) // 2, *pairs])
        out.append(0)
    out.append(0)
    return bytes(out)


def size(tunes: list[bytes]) -> int:
    return sum(2 + len(tune) for tune in tunes)


def left_on(writes: list[Write]) -> list[str]:
    """What still sounds after the last write: the FM voices with a key on, the square waves with a level and their tone or noise on."""
    keys, square = {}, {7: 0x3F}
    for _, half, register, value in writes:
        if register == KEYS:
            keys[value & 15] = value >> 4
        elif not half and register in SQUARE:
            square[register] = value
    return [f'FM voice {voice}' for voice, on in sorted(keys.items()) if on] + [
        f'square wave {n + 1}' for n in range(3) if square.get(8 + n, 0) & 0x1F and (~square[7] >> n) & 0b1001]


def data_text(tunes: list[bytes]) -> str:
    """jingle_data.z80 for these tunes."""
    if not 1 <= len(tunes) <= MOST_TUNES:
        raise BadScore(f'{len(tunes)} tunes: 1 to {MOST_TUNES}')
    if size(tunes) > MOST_BYTES:
        raise BadScore(f'{size(tunes)} bytes in all, {MOST_BYTES} at most')
    rows = ['; jingle_data.z80 - the music of the opening, made by make_jingle.py from tunes/. Do not edit: run the tool again.',
            '; The format: jingle.z80. MIT licence, see ../../LICENSE.', '', f'TUNES           equ {len(tunes)}', 'tunes:']
    rows += [f'        dw      tune_{number}' for number in range(len(tunes))]
    for number, data in enumerate(tunes):
        rows += [f'tune_{number}:', *('        db      ' + ','.join(f'${byte:02X}' for byte in data[at:at + 24]) for at in range(0, len(data), 24))]
    return '\n'.join([*rows, ''])


def count_text(tunes: list[bytes]) -> str:
    """tune_count.inc: their number, for the 68000."""
    return f'; tune_count.inc - made by make_jingle.py. Do not edit: run the tool again. MIT licence, see ../../LICENSE.\nTUNES           equ {len(tunes)}\n'


def main() -> int:
    scores = [Path(name) for name in sys.argv[1:]] or sorted((HERE / 'tunes').glob('*.txt'))
    tunes = []
    try:
        for score in scores:
            writes = parse(score.read_text(encoding='utf-8'))
            tunes.append(pack(writes))
            print(f'{score.name}: {len(writes)} writes, {len(tunes[-1])} bytes' + (f', the last in frame {writes[-1][0]}' if writes else ''))
            if left_on(writes):
                print(f'{score.name}: still on at the end: {", ".join(left_on(writes))}', file=sys.stderr)
        score = 'the tunes'
        data, count = data_text(tunes), count_text(tunes)
    except BadScore as wrong:
        print(f'{score}: {wrong}', file=sys.stderr)
        return 1
    if len(sys.argv) == 1:
        (HERE / 'jingle_data.z80').write_text(data, encoding='ascii', newline='\n')
        (HERE / 'tune_count.inc').write_text(count, encoding='ascii', newline='\n')
        print(f'{len(tunes)} tunes, {size(tunes)} bytes; {MOST_BYTES - size(tunes)} free of {MOST_BYTES}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
