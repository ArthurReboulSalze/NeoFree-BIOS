"""Helpers shared by the S2 tests (not a test module): one build per test run, PNG reading, the expected picture, the MAME harness.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import atexit
import functools
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import build as build_tool                      # noqa: E402
import make_sfix                                # noqa: E402
from swap16 import swap16                       # noqa: E402

MAME = os.environ.get('NEO_OPEN_BIOS_MAME', '')
NO_MAME = 'NEO_OPEN_BIOS_MAME is not set: the tests that run the system ROM in MAME are skipped (spec/v0/05)'

#: The emulator runs below normal priority (a child process inherits it on Windows).
LOW_PRIORITY = 0x00004000 if os.name == 'nt' else 0          # BELOW_NORMAL_PRIORITY_CLASS

SCREEN_W, SCREEN_H = 320, 224
FIRST_ROW = 2                                   # the fix row drawn at pixel line 0 (spec/v0/04)


@functools.cache
def built() -> Path:
    """Build every file once per test run, into a temporary folder; return it."""
    out = Path(tempfile.mkdtemp(prefix='neo-open-bios-'))
    atexit.register(shutil.rmtree, out, True)
    build_tool.build(out)
    return out


@functools.cache
def built_mame(start: str = 'short', games: str = 'ours') -> Path:
    """The ROM folder of the build: built()/'mame', the ROM we ship, or the same with the `observed` system ROM (spec/v5/50 §4), or without the
    per-game list (`games`: none, spec/v5/30 §3)."""
    if (start, games) == ('short', 'ours'):
        return built() / 'mame'
    roms = built() / f'mame-start-{start}-{games}'
    if roms.exists():                           # (the cache takes `f(s)` and `f(s, 'ours')` for two calls)
        return roms
    shutil.copytree(built() / 'mame', roms)
    image = swap16(build_tool.system_rom(start=start, games=games))
    for name in ('neogeo/sp-s2.sp1', '/'.join(build_tool.OWN_SYSTEM)):
        (roms / name).write_bytes(image)
    return roms


def listed_games() -> set[str]:
    """The games of the per-game list (the table of spec/v5/30 §4): they are compared on the build without it first (§3)."""
    page = (ROOT / 'spec' / 'v5' / '30-per-game-list.md').read_text(encoding='utf-8')
    return set(re.findall(r'^\| \d+ \| (\w+) \|', page, re.M))


def system_check(roms: str | Path) -> list[str]:
    """The `--system` option of the tools for this rompath: its first folder says which system ROM it holds (`system.bin`, see system_only in
    tests/test_s6_panel.py), and a run on another one is refused (spec/v5/50 §5)."""
    said = Path(str(roms).split(';')[0]) / 'system.bin'
    return ['--system', str(said)] if said.exists() else []


@functools.cache
def built_cart_variant(define: str, start: str = 'short') -> Path:
    """A ROM folder like built_mame(start) whose test cartridge is assembled with `define` (e.g. EXCEPTION_TEST, or several joined by '+');
    return the folder."""
    roms = built() / f'mame-{start}-{define.lower().replace("+", "-")}'
    if roms.exists():                           # (the cache takes `f(d)` and `f(d, 'short')` for two calls)
        return roms
    shutil.copytree(built_mame(start), roms)
    defines = {name: '1' for name in define.split('+')}
    (roms / build_tool.CART_SET / '202-p1.p1').write_bytes(swap16(build_tool.test_cart(defines=defines)))
    return roms


@functools.cache
def symbol(name: str) -> int:
    """The value of a symbol of the core's unit, from its map (sp-s2.map): the tests take the addresses of the v0 test words from it
    (spec v2/12 §8), not as constants."""
    for line in (built() / 'sp-s2.map').read_text(encoding='latin-1').splitlines():
        value, _, found = line.split()
        if found == name:
            return int(value, 16)
    raise KeyError(name)


def read_png(path: Path) -> tuple[int, int, bytes]:
    """(width, height, RGB bytes) of a PNG written by tools/mame_harness.py (8-bit RGB, filter 0 on every row)."""
    data = path.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    pos, idat, width = 8, b'', 0
    while pos < len(data):
        length, kind = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b'IHDR':
            width, height, depth, colour = struct.unpack('>IIBB', body[:10])
            assert (depth, colour) == (8, 2), 'only 8-bit RGB is read'
        elif kind == b'IDAT':
            idat += body
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = width * 3 + 1
    assert all(raw[y * stride] == 0 for y in range(height)), 'only filter 0 is read'
    return width, height, b''.join(raw[y * stride + 1:(y + 1) * stride] for y in range(height))


def fix_text(*items: tuple[int, int, str]) -> dict[tuple[int, int], int]:
    """The non-blank cells of the fix map for texts placed at (x, y): {(x, y): tile}."""
    cells = {}
    for x, y, text in items:
        for i, char in enumerate(text):
            cells[(x + i, y)] = ord(char)
    return cells


def expected_mask(cells: dict[tuple[int, int], int]) -> list[list[int]]:
    """The picture the fix map should give, as 0 (backdrop) / 1 (colour 1 of palette 0) per pixel, rendered from font/glyphs.txt."""
    glyphs = make_sfix.parse_font((ROOT / 'font' / 'glyphs.txt').read_text(encoding='ascii'))
    mask = [[0] * SCREEN_W for _ in range(SCREEN_H)]
    for (x, y), tile in cells.items():
        glyph = glyphs[tile]
        for row in range(8):
            line = 8 * (y - FIRST_ROW) + row
            if 0 <= line < SCREEN_H:
                for column in range(8):
                    mask[line][8 * x + column] = glyph[row][column]
    return mask


def run_harness(out: Path, game: str, frames: int, *, snap: str = '', peek: str = '', vram: str = '', watch: str = '', inputs: str = '',
                roms: str | Path | None = None, extra: tuple[str, ...] = (), keep_home: bool = False) -> dict:
    """Run tools/mame_harness.py on the built files; return {'peek': {addr: bytes}, 'vram': {addr: [words]}, 'snap': {frame: Path},
    'watch': [(frame, address, request)]}. `roms` is MAME's rompath (a `;`-separated list for a real game), by default our build;
    `extra`: more options of the harness, whose files the caller reads in `out` (e.g. ('--write-map', 'D00000:D0FFFF')); `keep_home`: the
    machine of an earlier run in the same `out` is kept (its battery-backed RAM and settings: a later boot, spec v3/20)."""
    command = [sys.executable, '-B', str(TOOLS / 'mame_harness.py'), '--roms', str(roms or built() / 'mame'), '--game', game,
               '--frames', str(frames), '--out', str(out), '--mame', MAME]
    for flag, value in (('--snap', snap), ('--peek', peek), ('--vram', vram), ('--watch', watch), ('--input', inputs)):
        if value:
            command += [flag, value]
    command += system_check(roms or '') + list(extra)
    env = dict(os.environ)
    env.pop('HARNESS_KEEP_HOME', None)
    if keep_home:
        env['HARNESS_KEEP_HOME'] = '1'
    result = subprocess.run(command, capture_output=True, text=True, timeout=900, creationflags=LOW_PRIORITY, env=env)
    if result.returncode:
        raise AssertionError(f'the harness failed:\n{result.stdout}\n{result.stderr}')
    peeks = {}
    for line in (out / 'peek.txt').read_text().splitlines():
        address, _, data = line.partition(' ')
        peeks[int(address, 16)] = bytes.fromhex(data)
    words = {}
    vram_file = out / 'vram.txt'
    for line in (vram_file.read_text().splitlines() if vram_file.exists() else []):
        address, *data = line.split()
        words[int(address, 16)] = [int(w, 16) for w in data]
    watch_file = out / 'watch.txt'
    watched = [(int(f), int(a, 16), int(r, 16)) for f, a, r in
               (line.split() for line in (watch_file.read_text().splitlines() if watch_file.exists() else []))]
    snaps = {int(p.stem.split('-')[1]): p for p in out.glob('frame-*.png')}
    return {'peek': peeks, 'vram': words, 'snap': snaps, 'watch': watched}
