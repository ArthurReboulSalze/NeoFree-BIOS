"""Make the archives of a release from what tools/build.py wrote.

    python tools/build.py
    python tools/package.py 0.3 [--build build] [--out rom]

Writes `neofree-bios-0.3.zip` (the four system files, for an arcade board), `neofree-bios-0.3-extras.zip` (the same system ROM under the names two special
cases ask for: docs/INSTALLING.md) and `SHA256SUMS` (each archive, and each file in them). Both hold the licence. The same files give the same
archives: every date in them is the one a zip can go back to.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST_DATE = (1980, 1, 1, 0, 0, 0)
MAIN = {name: f'mame/neogeo/{name}' for name in ('sp-s2.sp1', 'sfix.sfix', 'sm1.sm1', '000-lo.lo')}
EXTRAS = {name: f'mame/{name}' for name in ('irrmaze/236-bios.sp1', 'aes/neo-epo.bin', 'aes/000-lo.lo')}


def archive(path: Path, files: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, 'w') as package:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, FIRST_DATE)
            entry.compress_type, entry.create_system, entry.external_attr = zipfile.ZIP_STORED, 3, 0o644 << 16
            package.writestr(entry, data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('version')
    parser.add_argument('--build', type=Path, default=ROOT / 'build')
    parser.add_argument('--out', type=Path, default=ROOT / 'rom')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    licence, sums = (ROOT / 'LICENSE').read_bytes().replace(b'\r\n', b'\n'), []
    for suffix, names in (('', MAIN), ('-extras', EXTRAS)):
        files = {name: (args.build / place).read_bytes() for name, place in names.items()}
        path = args.out / f'neofree-bios-{args.version}{suffix}.zip'
        archive(path, files | {'LICENSE.txt': licence})
        sums += [(path.name, path.read_bytes())] + list(files.items())
    text = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name, data in sums)
    (args.out / 'SHA256SUMS').write_bytes(text.encode())
    print(text, end='')
    return 0


if __name__ == '__main__':
    sys.exit(main())
