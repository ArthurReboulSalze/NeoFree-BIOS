"""Make the archive of a release from what tools/build.py wrote.

    python tools/build.py
    python tools/package.py 0.3.2 [--build build] [--out rom]

Writes `neofree-bios-0.3.2.zip` and `SHA256SUMS` (the archive, and each file in it). There is one archive for everybody: the board's four system files and the licence, our system ROM being there once
for each name that MAME and Geolith ask for: each choice of -bios that stands for a system ROM of the maker's, the home console's (not its development kit), and The Irritating Maze's own. It is one
ROM for all of them: the region is chosen in its menu. tools/check_archive.py tries each of them in MAME. The player gives the archive the name of the set: `neogeo.zip`;
for a home console a copy named `aes.zip`; for The Irritating Maze in MAME a copy named `irrmaze.zip`, since that game's own archive may hold another system ROM (docs/INSTALLING.md).
The same files give the same archive: every date in it is the one a zip can go back to.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST_DATE = (1980, 1, 1, 0, 0, 0)
SYSTEM = 'mame/neogeo/sp-s2.sp1'
#: The other names of the system ROM, MAME's: its choices of -bios for the board (euro is `sp-s2.sp1` itself), its home console, and the game that brings its own. Geolith's are among them.
BOARDS = {'euro-s1': 'sp-s.sp1', 'asia-mv1b': 'sp-s3.sp1', 'asia-mv1c': 'sp-45.sp1', 'us': 'sp-u2.sp1', 'us-e': 'sp-e.sp1', 'us-v2': 'sp1-u2', 'us-u4': 'sp1-u4.bin', 'us-u3': 'sp1-u3.bin',
          'japan': 'vs-bios.rom', 'japan-s2': 'sp-j2.sp1', 'japan-s1': 'sp1.jipan.1024', 'japan-mv1b': 'japan-j3.bin', 'japan-j3a': 'sp1-j3.bin', 'japan-mv1c': 'sp-j3.sp1', 'japan-hotel': 'sp-1v1_3db8c.bin'}
CONSOLES = {'asia': 'neo-epo.bin', 'japan': 'neo-po.bin'}
NAMES = (*BOARDS.values(), *CONSOLES.values(), '236-bios.sp1')
FOUR_TIMES = ('sp-45.sp1', 'sp-j3.sp1')         # the chip of those boards is four times as large, and MAME reads our ROM there only when it fills it; Geolith takes both sizes
FILES = {name: f'mame/neogeo/{name}' for name in ('sp-s2.sp1', 'sfix.sfix', 'sm1.sm1', '000-lo.lo')} | {name: SYSTEM for name in NAMES}


def archive(path: Path, files: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, 'w') as package:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, FIRST_DATE)
            entry.compress_type, entry.create_system, entry.external_attr = zipfile.ZIP_STORED, 3, 0o644 << 16
            package.writestr(entry, data)


def contents(build: Path) -> dict[str, bytes]:
    """The archive's files but the licence, by name."""
    return {name: (build / place).read_bytes() * (4 if name in FOUR_TIMES else 1) for name, place in FILES.items()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('version')
    parser.add_argument('--build', type=Path, default=ROOT / 'build')
    parser.add_argument('--out', type=Path, default=ROOT / 'rom')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    files = contents(args.build)
    path = args.out / f'neofree-bios-{args.version}.zip'
    archive(path, files | {'LICENSE.txt': (ROOT / 'LICENSE').read_bytes().replace(b'\r\n', b'\n')})
    text = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name, data in [(path.name, path.read_bytes()), *files.items()])
    (args.out / 'SHA256SUMS').write_bytes(text.encode())
    print(text, end='')
    return 0


if __name__ == '__main__':
    sys.exit(main())
