"""Builds and drives a Musashi (MIT) disassembler host, used as an independent oracle.

The Musashi sources are NOT part of this repository and are never copied here:
the host program is compiled on demand, in a temporary folder, from a checkout
found through NEO_OPEN_BIOS_MUSASHI_DIR (a folder holding m68k.h and m68kdasm.c)
and a C compiler found through NEO_OPEN_BIOS_CLANG or PATH.  `find_oracle()`
returns None when either is missing, and the tests that need it skip.  There is
no default folder, and a folder is refused unless it lies inside this repository
and spec/SOURCES.md lists it in a row that names Musashi (spec-v2.4 and v2.5,
reviews of wave 1): until such a row exists the oracle stays skipped.
"""

from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


REPOSITORY = Path(__file__).resolve().parents[1]


def listed_in_sources(folder: Path) -> bool:
    """Is this checkout a source of spec/SOURCES.md (its folder, relative to the repository, in a row that names Musashi)?"""
    relative = folder.relative_to(REPOSITORY).as_posix()
    rows = (REPOSITORY / "spec" / "SOURCES.md").read_text(encoding="utf-8").splitlines()
    return any("Musashi" in row and f"`{relative}`" in row for row in rows)

HOST_C = r"""
/* Disassembles instructions of a binary image: stdin lists addresses, stdout prints
 * "address length text".  argv: image-file load-address. */
#include <stdio.h>
#include <stdlib.h>
#include "m68k.h"

static unsigned char *mem;
static unsigned mem_len;

unsigned m68k_read_disassembler_8(unsigned a)  { return a < mem_len ? mem[a] : 0; }
unsigned m68k_read_disassembler_16(unsigned a) { return (m68k_read_disassembler_8(a) << 8) | m68k_read_disassembler_8(a + 1); }
unsigned m68k_read_disassembler_32(unsigned a) { return (m68k_read_disassembler_16(a) << 16) | m68k_read_disassembler_16(a + 2); }

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 2;
    unsigned base = (unsigned)strtoul(argv[2], 0, 0);
    mem = calloc(1, 1u << 24);
    mem_len = base + (unsigned)fread(mem + base, 1, (1u << 24) - base, f);
    fclose(f);
    unsigned address;
    char text[256];
    while (scanf("%u", &address) == 1) {
        unsigned length = m68k_disassemble(text, address, M68K_CPU_TYPE_68000);
        printf("%u %u %s\n", address, length & 0xff, text);
    }
    return 0;
}
"""


class Musashi:
    """A compiled disassembler host."""

    def __init__(self, exe: Path, workdir: Path):
        self.exe = exe
        self.workdir = workdir

    def disassemble(self, image: bytes, base: int, addresses: list[int]) -> list[tuple[int, int, str]]:
        """Disassemble at each address of `addresses` an image loaded at `base`: (address, length, text)."""
        path = self.workdir / "image.bin"
        path.write_bytes(image)
        proc = subprocess.run([str(self.exe), str(path), hex(base)], input="\n".join(map(str, addresses)),
                              capture_output=True, text=True, check=True, timeout=300)
        out = []
        for line in proc.stdout.splitlines():
            address, length, text = line.split(" ", 2)
            out.append((int(address), int(length), text))
        return out


_cached: Optional[Musashi] = None
_tried = False


def find_oracle() -> Optional[Musashi]:
    """Build (once) and return the oracle, or None if its sources or a compiler are missing."""
    global _cached, _tried
    if _tried:
        return _cached
    _tried = True
    folder = os.environ.get("NEO_OPEN_BIOS_MUSASHI_DIR", "")
    src = Path(folder).resolve()
    if not folder or REPOSITORY not in src.parents or not listed_in_sources(src):
        return None
    if not (src / "m68kdasm.c").is_file() or not (src / "m68k.h").is_file():
        return None
    compiler = os.environ.get("NEO_OPEN_BIOS_CLANG") or shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")
    if not compiler:
        return None
    workdir = Path(tempfile.mkdtemp(prefix="musashi-oracle-"))
    atexit.register(shutil.rmtree, workdir, True)
    (workdir / "host.c").write_text(HOST_C)
    exe = workdir / ("host.exe" if os.name == "nt" else "host")
    cmd = [compiler, "-O1", "-w", f"-I{src}", str(workdir / "host.c"), str(src / "m68kdasm.c"), "-o", str(exe)]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    except (subprocess.SubprocessError, OSError):
        return None
    _cached = Musashi(exe, workdir)
    return _cached
