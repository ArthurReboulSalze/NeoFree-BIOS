"""Helpers of the features' tests (not a test module): the menu's image, test cartridges of our own, runs of the ROM in MAME.

A test cartridge of the features is a source under tests/cart/f_*.s. It is assembled into a temporary folder beside a copy of our four
system files (spec/features/01 §7): the core's own test cartridge is never touched. MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

import s2_util
from s2_util import ROOT, built, read_png

import build as build_tool
from asm68k import Asm68k
from compare_signatures import FIRST_BOOT as FIRST_ENTRY, LATER_BOOT as LATER_ENTRY    # noqa: F401: a boot's first entry [spec/v5/50 §2a]
from swap16 import swap16

CART = build_tool.CART_SET                      # the set name MAME knows; every file in the folder is ours


def menu_symbol(name: str) -> int:
    """The value of a symbol of the menu's unit, from its map."""
    for line in (built() / 'menu.map').read_text(encoding='latin-1').splitlines():
        value, _, found = line.split()
        if found == name:
            return int(value, 16)
    raise KeyError(name)


@functools.cache
def roms_with(cart: str, *defines: str) -> Path:
    """A rompath with our system files and the test cartridge tests/cart/<cart>.s, assembled with `defines`."""
    roms = built() / '-'.join(('mame', cart, *defines)).lower()
    shutil.copytree(built() / 'mame', roms)
    program = build_tool.assemble(Asm68k, ROOT / 'tests' / 'cart' / f'{cart}.s', base=0, size=build_tool.CART_P_SIZE,
                                  defines={name: '1' for name in defines})
    (roms / CART / '202-p1.p1').write_bytes(swap16(program))
    return roms


def run_harness(out: Path, game: str, frames: int, *, clock: str = 'none', extra: tuple[str, ...] = (), **options) -> dict:
    """s2_util's, with the board's clock named (--clock of tools/mame_harness.py): the opening's draw takes it in (spec/features/06 §5). By default a dead
    chip: the draw then follows from the machine's memory alone, the sun, `aube` and Blue on a fresh machine."""
    return s2_util.run_harness(out, game, frames, extra=('--clock', clock, *extra), **options)


def run(name: str, game: str, frames: int, roms: Path | None = None, **options) -> tuple[dict, Path]:
    """One run of the ROM in the harness, in a temporary folder removed at the end of the test module: (its result, the folder)."""
    out = Path(tempfile.mkdtemp(prefix=f'neofree-{name}-'))
    unittest.addModuleCleanup(shutil.rmtree, out, True)
    return run_harness(out, game, frames, roms=roms, **options), out


FIRST_ROW, LAST_ROW, FIRST_COLUMN, LAST_COLUMN = 2, 29, 1, 38          # where a monitor surely shows text (spec/features/02)
PAPER = 0x100                                   # tile = PAPER + character: the glyph on its paper (font/glyphs.txt)
UNKNOWN = 0x1A8                                 # the tile that stands for a character our font does not have
FIX_MAP = '7000:1280'                           # the --vram value of the harness for the whole fix map
ENTER = '0:start:20,0:up:20'                    # Start and Up held at power-on: the menu opens (condition E3)
#: The kinds of machine of spec/v5/80 §1 on MAME's arcade board, as options of the harness: the program that runs the ROM holds Home (kind 1), and a
#: home console (kind 2: the arcade board's memory does not answer either). The rest of the machine stays the arcade board's.
HELD = ('--force-read', '380000:80:00')
CONSOLE = ('--force-read', '380000:80:00,D02400:FF:00,D02402:FF:00')
#: The frames from the reset to the first entry when a game has restarted the machine in its request 0 (spec/v5/50 §2b), and their tolerance.
RESTARTED, ABOUT = 12, 6


def presses(buttons: str, start: int = 30, step: int = 8) -> str:
    """The --input of the harness for buttons pressed one after the other, three frames each."""
    return ','.join(f'{start + step * i}:{button}:3' for i, button in enumerate(buttons.split()))


def resets(out: Path) -> list[int]:
    """The frames at which the machine of a run was reset, after its power-on."""
    log = out / 'resets.txt'
    return [int(frame) for frame in log.read_text().split()] if log.exists() else []


class Screen:
    """A fix map as text: a character of our font, plain or on paper, `?` for the unknown one, `.` for a drawing, a space for nothing."""

    def __init__(self, words: list[int]):
        assert len(words) == 1280, len(words)
        self.words = words
        self.rows = {y: ''.join(self.character(words[x * 32 + y]) for x in range(40)) for y in range(32)}

    @staticmethod
    def character(word: int) -> str:
        tile = word & 0xFFF
        if tile == UNKNOWN:
            return '?'
        if PAPER + 0x20 <= tile <= PAPER + 0x7E:
            tile -= PAPER
        return chr(tile) if 0x20 <= tile <= 0x7E else '.'

    def text(self) -> str:
        return '\n'.join(self.rows[y].rstrip() for y in range(FIRST_ROW, LAST_ROW + 1))

    def row_of(self, text: str) -> int:
        """The one row that holds `text`."""
        found = [y for y, row in self.rows.items() if text in row]
        if len(found) != 1:
            raise AssertionError(f'{text!r} is on rows {found} of\n{self.text()}')
        return found[0]

    def palette_of(self, text: str) -> int:
        """The palette of the first character of `text`."""
        y = self.row_of(text)
        return self.words[self.rows[y].index(text) * 32 + y] >> 12

    def text_outside_the_safe_area(self) -> list[tuple[int, int]]:
        """The cells with a letter, a digit or a sign outside the columns and rows a monitor surely shows."""
        return [(x, y) for y, row in self.rows.items() for x, c in enumerate(row) if c not in ' .'
                and not (FIRST_ROW <= y <= LAST_ROW and FIRST_COLUMN <= x <= LAST_COLUMN)]


def picture_hash(path: Path) -> str:
    """16 hexadecimal digits for the pixels of a snapshot."""
    width, height, pixels = read_png(path)
    return hashlib.sha256(b'%d %d ' % (width, height) + pixels).hexdigest()[:16]
