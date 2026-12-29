"""The archive of a release in MAME, installed as a player installs it: under each choice of system ROM that the archive serves, on the home console, and for The Irritating Maze, our ROM is the one that runs.

    python tools/check_archive.py --games DIR [--build build] [--work DIR]

DIR holds the player's own mslug.zip and irrmaze.zip, and a folder `neogeo` with mslug.zip for the home console: the emulator reads them, this program does not. Needs NEO_OPEN_BIOS_MAME. For each run the system ROM in the machine is compared with
`sp-s2.bin` (tools/mame_harness.py --system). The exit code is 0 when all are ours. MIT licence, see ../LICENSE."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import package                                  # noqa: E402

RUNS = [('mslug', b, []) for b in ('euro', *package.BOARDS)] + [('mslug', b, ['--console']) for b in package.CONSOLES] + [('irrmaze', 'euro', [])]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--games', required=True)
    parser.add_argument('--build', type=Path, default=HERE.parent / 'build')
    parser.add_argument('--work', default='')
    a = parser.parse_args()
    work, bad = Path(a.work or tempfile.mkdtemp(prefix='archive-')).resolve(), 0
    (work / 'neofree').mkdir(parents=True, exist_ok=True)
    for name in ('neogeo', 'aes', 'irrmaze'):
        package.archive(work / 'neofree' / f'{name}.zip', package.contents(a.build))
    for game, bios, more in RUNS:
        result = subprocess.run([sys.executable, '-B', str(HERE / 'mame_harness.py'), '--roms', f'{work / "neofree"};{a.games}', '--game', game, '--bios', bios, '--frames', '340', '--out',
                                 str(work / f'{game}-{bios}{"-console" if more else ""}'), '--system', str(a.build / 'sp-s2.bin'), *more], capture_output=True, text=True, timeout=300)
        bad += bool(result.returncode)
        print('FAIL' if result.returncode else 'ok  ', game, bios, *more, result.stdout.strip()[-150:] if result.returncode else '')
    if not a.work:
        shutil.rmtree(work, ignore_errors=True)
    print(f'{len(RUNS) - bad} of {len(RUNS)} runs are ours')
    return int(bad > 0)


if __name__ == '__main__':
    raise SystemExit(main())
