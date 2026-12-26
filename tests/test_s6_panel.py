"""What the tests on games share: the folder of the player's own games, when to skip, a folder that holds our system files only.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from s2_util import LOW_PRIORITY, MAME, NO_MAME, ROOT, TOOLS, built, built_mame, run_harness, system_check

import build as build_tool
from compare_signatures import compare
from swap16 import swap16

ROMS = os.environ.get('NEO_OPEN_BIOS_ROMS', '')
REFERENCE = ROOT / 'spec' / 'observations' / 'panel2'
OURS = ROOT / 'build' / 'sig'
#: The order of work of spec v2/00: NAM-1975 stays green, then the game's own eye-catcher, then the system ROM's.
PANEL = ('nam1975', 'mslugx', 'bstars', 'puzzledp', 'pbobblen', 'popbounc', 'viewpoin', 'wakuwak7', 'neodrift', 'mslug')
TOLERANCE = 6


def why_skip() -> str:
    if not REFERENCE.is_dir():
        return 'the tests on games need recordings that are not published (docs/BUILDING.md)'
    if not MAME:
        return NO_MAME
    if not ROMS:
        return 'NEO_OPEN_BIOS_ROMS is not set: the panel of spec v2 is skipped'
    folder = Path(ROMS)
    if (folder / 'neogeo.zip').exists() or (folder / 'neogeo').exists():
        return f'NEO_OPEN_BIOS_ROMS ({ROMS}) also holds system files (neogeo): they must never be on the rompath (spec v1/00)'
    return ''


@functools.cache
def system_only(start: str = 'short', games: str = 'ours') -> Path:
    """A rompath folder with our system files and nothing else (`start`: the ROM we ship, or `observed`, spec v5/50 §4; `games`: with the per-game list,
    or none, v5/30 §3), and `system.bin`, what the machine must run (s2_util.system_check)."""
    folder = built() / ('system' if (start, games) == ('short', 'ours') else f'system-{start}-{games}')
    if not (folder / 'neogeo').is_dir():
        for name in ('neogeo', build_tool.OWN_SYSTEM[0]):
            shutil.copytree(built_mame(start, games) / name, folder / name)
        (folder / 'system.bin').write_bytes(swap16((folder / 'neogeo' / 'sp-s2.sp1').read_bytes()))
    return folder
