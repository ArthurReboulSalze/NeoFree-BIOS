"""Build the four system files and the test cartridge (spec/v0/05, spec/features/01 §2 and §5).

    python tools/build.py [--out build] [--start short|observed] [--game-list ours|none]

Writes, under OUT (default `build/`, never committed):

    mame/neogeo/    sp-s2.sp1 (the system ROM, byte-swapped)  sfix.sfix (our font)  sm1.sm1 (the board's Z80 program)  000-lo.lo (gen_lo.py)
    mame/irrmaze/   236-bios.sp1: the system ROM again, under the name one game's archive brings its own by, so that MAME finds ours first (v5/50 §5)
    mame/aes/       neo-epo.bin (the system ROM again) and 000-lo.lo, for MAME's home console (tools/mame_harness.py --console; v5/90 §4)
    mame/puzzledp/  the test cartridge under the names and sizes MAME expects for that driver (its original files are never used)
    sp-s2.bin       the system ROM as the 68000 sees it (big-endian); sp-s2.lst and sp-s2.map for the core's unit, menu.lst and menu.map for the menu's
    test_cart.bin   the cartridge program, big-endian, with its listing
    font-preview.txt, SHA256SUMS

The system ROM is two assembly units that share no symbol (spec/features/01 §2): the core's `src/bios.s` in $C00000-$C0FFFF (an error if
it does not fit or puts anything in the reserved area $C02000-$C043FF, which holds only the lookup tables of tools/gen_tables.py,
spec/v5/20), and the menu's `src/menu/menu.s` in $C10000-$C1FFFF, or the core's
stub `src/menu_stub.s` while that file does not exist. The Z80 program is the core's `src/sm1.z80` in $0000-$1FFF, then the menu's
`src/menu/sound.z80` in $2000-$7FFF (assembled there; without the file, $2000 holds RET), zero to 128 KiB (§5).

`--start` (spec/v5/50 §4): `short`, the default, is the ROM we ship: a game that leaves its eye-catcher to the system ROM ($114 = 0) is entered at
once. `observed` keeps the reference's timing there, for the comparisons with the signatures of waves 1 to 5. The two images differ by one byte
(`start_observed` in src/bios.s).

`--game-list` (spec/v5/30 §3): `ours`, the default, is the ROM we ship: a few named games have a line of their own (`game_list` in src/per_game.s). `none`
leaves that table empty, for the comparisons of the compatibility board: every game then runs on the general rules. The two images differ by the
bytes of the table.

The build is deterministic: the same sources give the same bytes.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import gen_lo                                   # noqa: E402
import gen_tables                               # noqa: E402
import make_sfix                                # noqa: E402
from asm68k import Asm68k                       # noqa: E402
from asmcore import AssemblyFailed              # noqa: E402
from asmz80 import AsmZ80                       # noqa: E402
from swap16 import swap16                       # noqa: E402

KIB = 1024
SYSTEM_ROM_BASE = 0xC00000
SYSTEM_SIZE = 128 * KIB
CORE_SIZE = 64 * KIB                            # $C00000-$C0FFFF, the core's unit
RESERVED = (0xC02000, 0xC04400)                 # the lookup tables (spec/v5/20): only gen_tables.py's bytes, never the core's code
MENU_BASE, MENU_SIZE = 0xC10000, 64 * KIB       # $C10000-$C1FFFF, the menu's unit
Z80_CORE_SIZE = 0x2000                          # $0000-$1FFF, the core's board program
Z80_MENU_BASE, Z80_MENU_SIZE = 0x2000, 0x6000   # $2000-$7FFF, the menu's routine
Z80_RET = 0xC9
SRC = ROOT / 'src'
CART_P_SIZE = 512 * KIB
#: The test cartridge's files (spec/v0/05): name -> size; P1 and M1 are ours, the others are zero.
CART_FILES = {'202-p1.p1': 512 * KIB, '202-s1.s1': 128 * KIB, '202-m1.m1': 128 * KIB,
              '202-v1.v1': 512 * KIB, '202-c1.c1': 1024 * KIB, '202-c2.c2': 1024 * KIB}
CART_SET = 'puzzledp'
OWN_SYSTEM = ('irrmaze', '236-bios.sp1')        # the one game of the library whose archive holds a system ROM
CONSOLE_SET, CONSOLE_ROM = 'aes', 'neo-epo.bin'  # MAME's home console, and the file it takes with -bios asia (spec/v5/90 §4)
STARTS = {'short': {}, 'observed': {'START_OBSERVED': '1'}}        # --start: the defines of the core's unit (spec/v5/50 §4)
GAME_LISTS = {'ours': {}, 'none': {'NO_GAME_LIST': '1'}}           # --game-list: the same (spec/v5/30 §3)


def assemble(cpu, source: Path, *, base: int, size: int, listing: Path | None = None, symbol_map: Path | None = None,
             defines: dict[str, str] | None = None, reserved: tuple[int, int] | None = None) -> bytes:
    """Assemble one source tree into a flat image of `size` bytes; `reserved` (start, end): addresses it may not fill."""
    asm = cpu(want_listing=listing is not None, defines=defines)
    asm.assemble_file(str(source))
    image = asm.build_image(base, size, 0)
    if reserved:
        start, end = reserved
        for seg in asm.segments:
            if seg.data and seg.start < end and seg.start + len(seg.data) > start:
                raise AssemblyFailed([f'error: {source.name} puts bytes at ${max(seg.start, start):X}, '
                                      f'in the reserved area ${start:X}-${end - 1:X}'])
    if listing:
        listing.write_text(asm.format_listing(), encoding='latin-1')
    if symbol_map:
        symbol_map.write_text(asm.format_map(), encoding='latin-1')
    return image


def menu_source() -> Path:
    """The menu's unit: the features' module, or the core's stub while there is none."""
    module = SRC / 'menu' / 'menu.s'
    return module if module.exists() else SRC / 'menu_stub.s'


def system_rom(out: Path | None = None, menu: Path | None = None, start: str = 'short', games: str = 'ours') -> bytes:
    """The system ROM, big-endian, as mapped at $C00000: the core's unit, then the menu's (`menu`: in place of menu_source(); `start`: the
    ROM we ship, or `observed`, spec/v5/50 §4; `games`: the per-game list, or `none`, spec/v5/30 §3)."""
    core = assemble(Asm68k, SRC / 'bios.s', base=SYSTEM_ROM_BASE, size=CORE_SIZE, reserved=RESERVED, defines=STARTS[start] | GAME_LISTS[games],
                    listing=out / 'sp-s2.lst' if out else None, symbol_map=out / 'sp-s2.map' if out else None)
    tables = gen_tables.image()                 # the build's one exception to the reserved area (spec/v5/20 §2)
    at = RESERVED[0] - SYSTEM_ROM_BASE
    assert gen_tables.BASE == RESERVED[0] and len(tables) == RESERVED[1] - RESERVED[0]
    core = core[:at] + tables + core[at + len(tables):]
    module = assemble(Asm68k, menu or menu_source(), base=MENU_BASE, size=MENU_SIZE,
                      listing=out / 'menu.lst' if out else None, symbol_map=out / 'menu.map' if out else None)
    return core + module


def z80_rom(sound: Path | None = None) -> bytes:
    """The board's Z80 program: the core's, then the menu's routine at $2000 (`sound`: in place of src/menu/sound.z80)."""
    core = assemble(AsmZ80, SRC / 'sm1.z80', base=0, size=Z80_CORE_SIZE)
    sound = sound or SRC / 'menu' / 'sound.z80'
    if sound.exists():
        menu = assemble(AsmZ80, sound, base=Z80_MENU_BASE, size=Z80_MENU_SIZE)
    else:
        menu = bytes([Z80_RET]) + bytes(Z80_MENU_SIZE - 1)
    return core + menu + bytes(SYSTEM_SIZE - Z80_CORE_SIZE - Z80_MENU_SIZE)


def test_cart(out: Path | None = None, defines: dict[str, str] | None = None) -> bytes:
    """The test cartridge program, big-endian (`defines`: the variants of the tests, e.g. EXCEPTION_TEST)."""
    return assemble(Asm68k, ROOT / 'tests' / 'cart' / 'test_cart.s', base=0, size=CART_P_SIZE,
                    listing=out / 'test_cart.lst' if out else None, defines=defines)


def build(out: Path, start: str = 'short', games: str = 'ours') -> dict[Path, bytes]:
    """Write every file; return them by path (`start`, `games`: see system_rom)."""
    system_dir, cart_dir = out / 'mame' / 'neogeo', out / 'mame' / CART_SET
    own_dir, console_dir = out / 'mame' / OWN_SYSTEM[0], out / 'mame' / CONSOLE_SET
    for folder in (system_dir, cart_dir, own_dir, console_dir):
        folder.mkdir(parents=True, exist_ok=True)
    bios = system_rom(out, start=start, games=games)
    sm1 = z80_rom()
    cart = test_cart(out)
    glyphs = make_sfix.parse_font((ROOT / 'font' / 'glyphs.txt').read_text(encoding='ascii'), 'font/glyphs.txt')
    files = {
        out / 'sp-s2.bin': bios,
        out / 'test_cart.bin': cart,
        system_dir / 'sp-s2.sp1': swap16(bios),
        own_dir / OWN_SYSTEM[1]: swap16(bios),
        system_dir / 'sfix.sfix': make_sfix.image(glyphs),
        system_dir / 'sm1.sm1': sm1,
        system_dir / '000-lo.lo': gen_lo.image(),
        console_dir / CONSOLE_ROM: swap16(bios),
        console_dir / '000-lo.lo': gen_lo.image(),
    }
    for name, size in CART_FILES.items():
        files[cart_dir / name] = bytes(size)
    files[cart_dir / '202-p1.p1'] = swap16(cart)
    files[cart_dir / '202-m1.m1'] = sm1
    for path, data in files.items():
        path.write_bytes(data)
    (out / 'font-preview.txt').write_text(make_sfix.preview(glyphs), encoding='ascii')
    (out / 'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(data).hexdigest()}  {path.relative_to(out).as_posix()}\n'
                                            for path, data in sorted(files.items())), encoding='ascii')
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', default=str(ROOT / 'build'))
    parser.add_argument('--start', choices=sorted(STARTS), default='short',
                        help='short: the ROM we ship; observed: the reference\'s timing before the demo of a $114 = 0 game (spec/v5/50 §4)')
    parser.add_argument('--game-list', choices=sorted(GAME_LISTS), default='ours',
                        help='ours: the ROM we ship; none: the per-game list left empty, for the comparisons of the compatibility board (spec/v5/30 §3)')
    args = parser.parse_args(argv)
    try:
        files = build(Path(args.out), args.start, args.game_list)
    except AssemblyFailed as failure:
        print('\n'.join(failure.diagnostics), file=sys.stderr)
        return 1
    except ValueError as error:                 # the font
        print(f'error: {error}', file=sys.stderr)
        return 1
    print(f'{len(files)} files under {args.out}' + (' (the observed start: not the ROM we ship)' if args.start == 'observed' else '')
          + (' (without the per-game list: not the ROM we ship)' if args.game_list == 'none' else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
