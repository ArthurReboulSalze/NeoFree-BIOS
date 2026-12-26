"""The opening's draws (spec/features/06 §5), written again for the tests (not a test module): the order of src/menu/saved.s, its 16 bytes in the menu's
block of backup RAM, and a machine whose bytes a test chooses. MIT licence, see ../LICENSE."""
from __future__ import annotations

import datetime
import functools
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import NamedTuple

from f_util import CART, menu_symbol, roms_with, run

BLOCK, PLACE, SIZE = 0xF000, 16, 16             # the menu's block in the 64 KiB of backup RAM; the draws' bytes in it
OPENING, TUNE, MOOD = range(3)


def counts() -> tuple[int, int, int]:
    """How many members each draw of the ROM has."""
    return tuple(menu_symbol(name) for name in ('OPENINGS', 'TUNES', 'MOODS'))


class State(NamedTuple):
    seed: int
    seen: tuple[int, ...]                       # for each draw, a bit for each member that came in this round
    last: tuple[int, ...]                       # the member that came last: what the opening shows and plays
    counts: tuple[int, ...]


def cells(date: datetime.datetime) -> bytes:
    """What READ_CALENDAR gives for a date (spec/v3/22 §1): year, month, day, weekday (Sunday 0), hour, minute, second, BCD."""
    return bytes.fromhex(date.strftime('%y%m%d0%w%H%M%S'))


NO_CLOCK = bytes.fromhex('96010101000000')      # and for a chip that is absent, was never set or answers nonsense


def clock_number(seven: bytes) -> int:
    """The number the clock adds before the draws (spec/features/06 §5, « The clock in the draw », 3)."""
    x = 0
    for byte in (*seven, 0, 0):
        product = (x + byte) % 0x10000 * 25173
        x = ((product ^ product >> 16) + 13849) % 0x10000
    return x & 0xFFFE


def after(state: State | None, now: tuple[int, ...], clock: datetime.datetime | None = None) -> State:
    """One more start of a ROM with `now` members in its draws, at the date `clock` (None: no clock); state None: nothing kept, or damaged."""
    seven = cells(clock) if clock else NO_CLOCK
    seed, seen, last = (state.seed, [], []) if state else (0, [], [])
    if seven != NO_CLOCK:
        seed = (seed + clock_number(seven)) % 0x10000
    for draw, count in enumerate(now):
        seed = (seed * 25173 + 13849) % 0x10000
        if not state:                           # with a clock, any member can come first
            last.append(0 if seven == NO_CLOCK else seed * count >> 16)
            seen.append(1 << last[-1])
            continue
        came = state.seen[draw] if state.counts[draw] == count else -1
        left = [n for n in range(count) if not came >> n & 1]
        if not left:
            came, left = 0, [n for n in range(count) if n != state.last[draw] % 32] or [0]   # the bit instruction reads five bits
        last.append(left[seed * len(left) >> 16])
        seen.append(came | 1 << last[-1])
    return State(seed, tuple(seen), tuple(last), tuple(now))


def packed(state: State) -> bytes:
    """The 16 bytes."""
    data = b''.join(word.to_bytes(2, 'big') for word in (state.seed, *state.seen)) + bytes((*state.last, *state.counts))
    check = 0x5A3C
    for at in range(0, 14, 2):
        check = ((check << 1 | check >> 15) + int.from_bytes(data[at:at + 2], 'big')) & 0xFFFF
    return data + check.to_bytes(2, 'big')


def before(wanted: dict[int, int], now: tuple[int, ...]) -> State:
    """A state after which the next start draws the members `wanted`, by draw."""
    for seed in range(0x10000):
        state = State(seed, (0, 0, 0), (0, 0, 0), now)
        if all(after(state, now).last[draw] == member for draw, member in wanted.items()):
            return state
    raise ValueError(f'no number gives {wanted}')


def swapped(data: bytes) -> bytes:
    return bytes(data[at ^ 1] for at in range(len(data)))


def saved_file(machine: Path) -> Path:
    """The file MAME keeps a machine's backup RAM in."""
    path, = (p for p in (machine / '_home').rglob('*') if p.is_file() and p.stat().st_size == 0x10000)
    return path


def memory(machine: Path, data: bytes | None = None) -> bytes:
    """The 16 bytes kept by a machine; with `data`, written there first."""
    path = saved_file(machine)
    whole = path.read_bytes()
    at = BLOCK + PLACE
    if data is not None:
        whole = whole[:at] + swapped(data) + whole[at + SIZE:]
        path.write_bytes(whole)
    return swapped(whole[at:at + SIZE])


@functools.cache
def _used() -> Path:
    return run('used', CART, 300, roms_with('f_menu'))[1]


def machine(**wanted: int) -> Path:
    """A machine that has started once (a folder for run_harness, with keep_home): its next start draws what is `wanted`: opening=2, tune=..., mood=..."""
    folder = Path(tempfile.mkdtemp(prefix='neofree-machine-'))
    unittest.addModuleCleanup(shutil.rmtree, folder, True)
    shutil.copytree(_used(), folder, dirs_exist_ok=True)
    memory(folder, packed(before({('opening', 'tune', 'mood').index(draw): member for draw, member in wanted.items()}, counts())))
    return folder
