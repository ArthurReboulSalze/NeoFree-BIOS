"""The opening's draws (spec/features/06 §5, T-06-10, T-06-13 to T-06-15): which opening, which tune and which colours come at a start, from the 16 bytes that
remember it and from the board's clock.
The order is written again in tests/f_draws.py; here the ROM is compared with it. MIT licence, see ../LICENSE."""
from __future__ import annotations

import collections
import datetime
import shutil
import tempfile
import unittest
from pathlib import Path

from f_draws import BLOCK, NO_CLOCK, PLACE, SIZE, State, after, before, cells, clock_number, counts, memory, packed, saved_file
from f_util import CART, CONSOLE, ENTER, FIRST_ENTRY, HELD, LATER_ENTRY, roms_with, run_harness
from s2_util import MAME, NO_MAME
from test_f8_jingle import TUNE, roms_playing


class Order(unittest.TestCase):
    """The rule itself, on the copy the ROM is compared with below."""

    def test_the_rule(self):
        for now in {counts(), (3, 7, 10), (1, 2, 15)}:
            state, came = None, []
            for _ in range(60 * max(now)):
                state = after(state, now)
                came.append(state.last)
            self.assertEqual(came[0], (0, 0, 0), 'the fixed draw of the signatures')
            for draw, count in enumerate(now):
                members = [last[draw] for last in came]
                rounds = [members[at:at + count] for at in range(0, len(members) - count + 1, count)]
                self.assertTrue(all(sorted(part) == list(range(count)) for part in rounds), 'each one once before any comes back')
                if count > 1:
                    self.assertFalse([n for n in range(1, len(members)) if members[n] == members[n - 1]], 'never twice in a row')
                if count > 2:
                    self.assertGreater(len(set(map(tuple, rounds))), 2, 'the order changes')

    def test_the_draws_do_not_depend_on_each_other(self):
        """Every opening meets every tune and every mood, about as often as any other. With one same number for the three draws, some pairs would come a quarter of
        their share and others four times it (the review of F-09, 5)."""
        state, now, starts = None, (3, 7, 10), 6300
        pairs: dict[tuple, int] = {}
        for _ in range(starts):
            state = after(state, now)
            for one, other in ((0, 1), (1, 2), (0, 2)):
                pair = one, other, state.last[one], state.last[other]
                pairs[pair] = pairs.get(pair, 0) + 1
        self.assertEqual(len(pairs), 21 + 70 + 30)
        shares = [count * now[one] * now[other] / starts for (one, other, _, _), count in pairs.items()]
        self.assertTrue(.6 < min(shares) and max(shares) < 1.5, f'{min(shares):.2f} to {max(shares):.2f} of its share')

    def test_the_clock_on_a_fresh_machine(self):
        """T-06-14: a machine that keeps nothing, started 3,000 times at a steady rhythm: each member comes back about as often as by chance, and all 210
        combinations come."""
        now, chance = (3, 7, 10), ((.31, .36), (.13, .16), (.08, .11))
        for seconds in (1, 2, 5, 7, 10, 30, 60, 61, 90, 300, 3600, 3601, 86400):
            date, came = datetime.datetime(2026, 12, 24, 19, 0, 0), []
            for _ in range(3000):
                came.append(after(None, now, date).last)
                date += datetime.timedelta(seconds=seconds)
            with self.subTest(seconds=seconds):
                self.assertEqual(len(set(came)), 210)
                for draw, (least, most) in enumerate(chance):
                    again = sum(a[draw] == b[draw] for a, b in zip(came, came[1:])) / (len(came) - 1)
                    self.assertTrue(least - .005 <= again < most + .005, f'draw {draw}: {again:.3f}')

    def test_the_clock_on_a_used_machine(self):
        """The order holds whatever the clock says: each one once before any comes back, never twice in a row."""
        now = (3, 7, 10)
        for seconds in (0, 1, 7, 86400):
            state, came, date = None, [], datetime.datetime(2026, 12, 24, 19, 0, 0)
            for _ in range(2100):
                state = after(state, now, date)
                came.append(state.last)
                date += datetime.timedelta(seconds=seconds)
            for draw, count in enumerate(now):
                members = [last[draw] for last in came]
                with self.subTest(seconds=seconds, draw=draw):
                    self.assertTrue(all(len(set(members[at:at + count])) == count for at in range(0, len(members), count)))
                    self.assertFalse([n for n in range(1, len(members)) if members[n] == members[n - 1]])

    def test_a_clock_that_stands_still(self):
        """T-06-14: the 65,536 numbers all come before one comes back."""
        for date in (datetime.datetime(2026, 12, 24, 19, 0, 0), datetime.datetime(2000, 2, 29, 23, 59, 59)):
            number, seed, seeds = clock_number(cells(date)), 0, set()
            for _ in range(0x10000):
                seed = (seed + number) % 0x10000
                for _ in range(3):
                    seed = (seed * 25173 + 13849) % 0x10000
                seeds.add(seed)
            self.assertEqual(len(seeds), 0x10000)


class Starts(unittest.TestCase):
    """A machine in a temporary folder, started several times."""

    def setUp(self):
        self.machine = Path(tempfile.mkdtemp(prefix='neofree-draws-'))
        self.addCleanup(shutil.rmtree, self.machine, True)

    def boot(self, again: bool = True, frames: int = 0, **options) -> bytes:
        """A start of the machine up to its first entry; what it keeps then."""
        entry = LATER_ENTRY if again else FIRST_ENTRY
        result = run_harness(self.machine, CART, frames or entry + 5, roms=options.pop('roms', None) or roms_with('f_menu'), watch='122', keep_home=again,
                             **options)
        if not frames:
            self.assertEqual(result['watch'][0][0], entry)
        return memory(self.machine)


@unittest.skipUnless(MAME, NO_MAME)
class Kept(Starts):

    def thirty_starts(self, clock) -> None:
        """From the first power-on, the ROM's order is the rule's; what else the player keeps is untouched. `clock`: the --clock of a start and its date."""
        state, now = None, counts()
        others = bytes(range(1, 65))            # after the draws' bytes, in the menu's block
        for start in range(30):
            setting, date = clock(start)
            state = after(state, now, date)
            with self.subTest(start=start):
                self.assertEqual(self.boot(start > 0, clock=setting), packed(state))
            whole = bytearray(saved_file(self.machine).read_bytes())
            place = BLOCK + PLACE + SIZE
            if start:
                self.assertEqual(whole[place:place + len(others)], others)
            whole[place:place + len(others)] = others
            saved_file(self.machine).write_bytes(whole)

    def test_thirty_starts(self):
        self.thirty_starts(lambda start: ('none', None))

    def test_thirty_starts_with_a_clock(self):
        date = datetime.datetime(2026, 12, 31, 23, 58, 0)
        self.thirty_starts(lambda start: ((date + start * STEP).isoformat(), date + start * STEP))

    def test_thirty_starts_with_a_clock_that_stands_still(self):
        self.thirty_starts(lambda start: (f'still:{EVENING.isoformat()}', EVENING))

    def test_nothing_kept_or_damaged(self):
        """The first member of each, at the same frame."""
        self.boot(False)
        good = packed(before({}, counts()))
        for name, data in (('zeros', bytes(SIZE)), ('ones', b'\xFF' * SIZE), ('a bit', bytes([good[0] ^ 1]) + good[1:]),
                           ('the check', good[:-1] + bytes([good[-1] ^ 1]))):
            with self.subTest(name):
                memory(self.machine, data)
                self.assertEqual(self.boot(), packed(after(None, counts())))

    def test_other_numbers(self):
        """A ROM with more or fewer members than the one that wrote the bytes: a new round of the draw that changed, not with the member that came last."""
        self.boot(False)
        now = counts()
        for draw, count in enumerate(now):
            for other in (count - 1, count + 1):
                for last in range(count):
                    was = tuple(other if n == draw else size for n, size in enumerate(now))
                    state = State(977 * last + 31, tuple((1 << size) - 1 >> 1 for size in was), tuple(last if n == draw else 0 for n in range(3)), was)
                    with self.subTest(draw=draw, other=other, last=last):
                        memory(self.machine, packed(state))
                        self.assertEqual(self.boot(), packed(after(state, now)))
                        if count > 1:
                            self.assertNotEqual(after(state, now).last[draw], last)

    def test_other_banks(self):
        """The same rule in the ROM with 1, 2 and 15 tunes: in a round, at its end, and from bytes that make no sense under a right check."""
        for count in (1, 2, 15):
            roms, every = roms_playing(TUNE, count), (1 << count) - 1
            now = tuple(count if n == 1 else size for n, size in enumerate(counts()))
            self.boot(False, roms=roms)
            for seed, seen, last in ((0x1234, 1, 0), (0x8001, every, count - 1), (0xFFFF, every, 0), (0x4321, every >> 1, 0), (0x0F0F, 0xFFFF, 0xFF), (0x8765, every, 42),
                                     (0x7777, 0xFFF0, 0x1F)):
                with self.subTest(count=count, seed=seed):
                    state = State(seed, (seen,) * 3, (last,) * 3, now)
                    memory(self.machine, packed(state))
                    self.assertEqual(self.boot(roms=roms), packed(after(state, now)))

    def test_it_writes_only_its_bytes(self):
        """The boot writes no other backup RAM of the menu's block, unlocks it before and locks it after; the menu from power-on writes nothing."""
        self.boot(False)
        self.boot(extra=('--write-log', 'D0F000:4096,3A0000:32', '--log-from', '1'))
        latch = {0x3A001D: 'open', 0x3A000D: 'shut'}
        writes = [int(line.split()[3], 16) for line in (self.machine / 'entries.txt').read_text().splitlines()]
        writes = [address for address in writes if address in latch or 0xD0F000 <= address < 0xD10000]
        first = min(at for at, address in enumerate(writes) if address >= 0xD0F000)
        last = max(at for at, address in enumerate(writes) if address >= 0xD0F000)
        self.assertEqual((latch.get(writes[first - 1]), latch.get(writes[last + 1])), ('open', 'shut'))
        self.assertTrue(all(0xD0F010 <= address < 0xD0F020 for address in writes[first:last + 1]))
        kept = memory(self.machine)
        self.assertEqual(self.boot(frames=100, inputs=ENTER), kept)


EVENING = datetime.datetime(2026, 12, 24, 19, 30, 0)
STEP = datetime.timedelta(seconds=7)
FIRST_FRAME = 3                                 # the opening's first, in the harness's frames: its first colours
LOG = ('--write-log', '400020:64,380050:2', '--log-from', '1')


@unittest.skipUnless(MAME, NO_MAME)
class Clock(Starts):
    """T-06-13 and T-06-15: the board's clock in the draw (06 §5)."""

    def test_a_fresh_machine(self):
        """T-06-13: the first start of all is drawn too, as the rule says; the same date gives the same bytes."""
        now, came = counts(), []
        dates = [EVENING + n * datetime.timedelta(seconds=1) for n in range(5)] + [datetime.datetime(2000, 2, 29, 23, 59, 59), datetime.datetime(1999, 12, 31, 0, 0, 0),
                                                                                  datetime.datetime(2031, 10, 5, 8, 9, 10), datetime.datetime(2026, 1, 1, 0, 0, 0)]
        for date in dates:
            state = after(None, now, date)
            came.append(state.last)
            with self.subTest(date=date):
                self.assertEqual(self.boot(False, clock=date.isoformat()), packed(state))
        self.assertEqual(self.boot(False, clock=dates[0].isoformat()), packed(after(None, now, dates[0])))
        for draw, least in enumerate((2, 3, 3)):
            self.assertGreaterEqual(len({last[draw] for last in came}), least)

    def test_no_clock(self):
        """T-06-13: a chip that is dead, one whose date no clock can show, and the date that stands for both: the draw of a machine without a clock."""
        fixed = after(None, counts())
        self.assertEqual(fixed.last, (0, 0, 0))
        ones = ('--force-read', '320001:80:80')
        for name, options in (('dead', {}), ('ones', {'clock': 'host', 'extra': ones}), ('1996', {'clock': 'still:1996-01-01T00:00:00'})):
            with self.subTest(name):
                self.assertEqual(self.boot(False, **options), packed(fixed))
                self.assertEqual(self.boot(**options), packed(after(fixed, counts())))

    def test_dates_beside_no_clock(self):
        """A second, a minute, an hour or a day after the date that stands for no clock, there is one."""
        for date in ('1996-01-01T00:00:01', '1996-01-01T00:01:00', '1996-01-01T01:00:00', '1996-01-02T00:00:00'):
            with self.subTest(date=date):
                self.assertEqual(self.boot(False, clock=f'still:{date}'), packed(after(None, counts(), datetime.datetime.fromisoformat(date))))

    def test_damaged_bytes(self):
        """With a clock, damaged bytes are a fresh machine's: any member can come."""
        self.boot(False)
        memory(self.machine, b'\xFF' * SIZE)
        self.assertEqual(self.boot(clock=EVENING.isoformat()), packed(after(None, counts(), EVENING)))

    def test_a_restart(self):
        """T-06-13: « Restart » of our menu: the start after it draws the next ones, as the order says, though the clock stands still."""
        now = counts()
        first = after(None, now, EVENING)
        still = f'still:{EVENING.isoformat()}'
        self.assertEqual(self.boot(False, clock=still), packed(first))
        second = after(first, now, EVENING)
        self.boot(frames=400, clock=still, inputs=f'{ENTER},40:up:3,50:up:3,60:a:3')    # the menu from power-on, which draws nothing, then its « Restart »
        self.assertEqual(memory(self.machine), packed(second))
        self.assertTrue(all(a != b for a, b in zip(first.last, second.last)))

    def test_the_time(self):
        """T-06-15: with a clock and without, on a fresh machine and a used one: the first entry (`boot`) and the opening's first frame are where they were, the
        seven cells are zero at the first entry. The chip is read once, before that first frame."""
        for again in (False, True):
            entry = LATER_ENTRY if again else FIRST_ENTRY
            for clock in ('none', EVENING.isoformat(), f'still:{EVENING.isoformat()}'):
                with self.subTest(again=again, clock=clock):
                    self.boot(again, clock=clock, extra=(*LOG, '--peek-at', f'{entry}:10FDD2:7'))
                    asked, colours = self.logged()
                    self.assertEqual((set(asked), min(colours)), ({FIRST_FRAME - 1}, FIRST_FRAME))
                    self.assertEqual((self.machine / 'peekat.txt').read_text().split(), [str(entry), '10FDD2', '00' * 7])

    def test_the_other_kinds_of_machine(self):
        """A home console shows no opening: the clock is not read (06 §5, 6). When the program holds Home the opening is drawn, and kept, as ever."""
        self.boot(False, frames=FIRST_ENTRY + 5, clock=EVENING.isoformat(), extra=(*LOG, *CONSOLE))
        self.assertEqual(self.logged()[0], [])
        plain = self.boot(False, clock=EVENING.isoformat())
        self.assertEqual(self.boot(False, clock=EVENING.isoformat(), extra=(*LOG, *HELD)), plain)
        self.assertEqual(set(self.logged()[0]), {FIRST_FRAME - 1})

    def logged(self) -> tuple[list[int], list[int]]:
        """The frames of the writes to the clock chip, and of those to the opening's colours."""
        writes = [line.split() for line in (self.machine / 'entries.txt').read_text().splitlines()]
        return tuple([int(frame) for frame, _, _, address, *_ in writes if (int(address, 16) < 0x400000) == chip] for chip in (True, False))


if __name__ == '__main__':
    unittest.main()
