"""The core's side of the contract with the features (spec/features/01): C1 the two units and the Z80 split (§2, §5), C2 the call of
MENU_BOOT (§3), C3 the menu's backup-RAM block (§4), C4 the board's Z80 program (§5). The MAME runs are in `Boot`, `BoardZ80` and `BackupRam`.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import functools
import shutil
import struct
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, ROOT, built, built_cart_variant, built_mame, run_harness

import build as build_tool
import gen_tables
from asm68k import Asm68k
from asmcore import AssemblyFailed
from asmz80 import AsmZ80
from swap16 import swap16

JMP_ABS_L, RTS = 0x4EF9, 0x4E75
MENU = build_tool.MENU_BASE
STUB = build_tool.SRC / 'menu_stub.s'
MENU_TEST = ROOT / 'tests' / 'cart' / 'menu_test.s'
Z80_MENU_TEST = ROOT / 'tests' / 'cart' / 'z80_menu_test.z80'


def word(image: bytes, offset: int) -> int:
    return struct.unpack_from('>H', image, offset)[0]


def long(image: bytes, offset: int) -> int:
    return struct.unpack_from('>I', image, offset)[0]


class Source:
    """A throw-away source file: `with Source(' org $C02000\\n dc.w 1\\n', '.s') as path: ...`."""

    def __init__(self, text: str, suffix: str):
        self.text, self.suffix = text, suffix

    def __enter__(self) -> Path:
        self.folder = tempfile.TemporaryDirectory()
        path = Path(self.folder.name) / f'unit{self.suffix}'
        path.write_text(self.text, encoding='ascii')
        return path

    def __exit__(self, *exc):
        self.folder.cleanup()


class TwoUnits(unittest.TestCase):
    """C1, §2: $C00000-$C0FFFF the core, $C10000-$C1FFFF the menu, nothing in $C02000-$C043FF."""

    @classmethod
    def setUpClass(cls):
        cls.image = build_tool.system_rom(menu=STUB)

    def test_the_image_is_the_core_then_the_menu(self):
        self.assertEqual(len(self.image), 128 * 1024)
        self.assertEqual(self.image, (built() / 'sp-s2.bin').read_bytes()[:0x10000] + self.image[0x10000:])
        if not (build_tool.SRC / 'menu' / 'menu.s').exists():
            self.assertEqual((built() / 'sp-s2.bin').read_bytes(), self.image, 'no menu module yet: the stub is built')

    def test_the_reserved_area_holds_only_the_tables(self):
        """spec/v5/20 §2 (spec-v5.7): $C02000-$C043FF holds the generator's bytes and nothing of the core's code (the values themselves:
        test_s9_tables)."""
        self.assertEqual((built() / 'sp-s2.bin').read_bytes()[0x2000:0x4400], gen_tables.image())

    def test_the_stub_table(self):
        """§3: ten entries of JMP absolute.l; MENU_BOOT to its routine after the table, every other entry to an RTS."""
        module = self.image[0x10000:]
        targets = []
        for index in range(10):
            self.assertEqual(word(module, 6 * index), JMP_ABS_L, f'entry {index}')
            targets.append(long(module, 6 * index + 2))
        self.assertGreaterEqual(targets[0], MENU + 0x40, 'MENU_BOOT starts after the reserved table')
        for target in targets[1:]:
            self.assertEqual(word(module, target - MENU), RTS)
        self.assertEqual(module[0x3C:0x40], bytes.fromhex('4E75 0000'), 'an RTS fills the end of the reserved table')

    def test_the_stub_returns_the_defaults_and_writes_nothing(self):
        """§3 « The stub »: D0 = 0, D1 = 0, D2 = 2, D3 from the kind it is given in D2 (spec v5/80 §4), D4 = 0; no store, no wait (read from its code)."""
        module = self.image[0x10000:]
        boot = long(module, 2) - MENU
        end = module.index(struct.pack('>H', RTS), boot)
        code = module[boot:end + 2]
        for moveq in ('7000', '7200', '7402', '7600', '7800'):
            self.assertIn(bytes.fromhex(moveq), code)
        self.assertTrue(code.startswith(bytes.fromhex('7600 4A02 6604 163C 0080')), 'Home; tst.b d2, and move.b #$80,d3 on an arcade board only')
        self.assertEqual(len(code), 0x14, 'nothing else: no store, no loop')

    def test_a_core_unit_in_the_reserved_area_fails(self):
        for text in (' org $C02000\n dc.w 1\n', ' org $C043FE\n dc.w 1\n', ' org $C01FFE\n dc.l 1\n'):
            with self.subTest(text=text), Source(text, '.s') as path, self.assertRaises(AssemblyFailed):
                build_tool.assemble(Asm68k, path, base=0xC00000, size=build_tool.CORE_SIZE, reserved=build_tool.RESERVED)
        with Source(' org $C04400\n dc.w 1\n', '.s') as path:
            build_tool.assemble(Asm68k, path, base=0xC00000, size=build_tool.CORE_SIZE, reserved=build_tool.RESERVED)

    def test_a_core_unit_past_c0ffff_fails(self):
        with Source(' org $C0FFFE\n dc.l 1\n', '.s') as path, self.assertRaises(AssemblyFailed):
            build_tool.assemble(Asm68k, path, base=0xC00000, size=build_tool.CORE_SIZE, reserved=build_tool.RESERVED)

    def test_the_menu_module_takes_the_stubs_place(self):
        with Source(' org $C10000\n jmp $C10040\n org $C10040\n rts\n', '.s') as path:
            image = build_tool.system_rom(menu=path)
        self.assertEqual(image[0x10000:0x10006], bytes.fromhex('4EF9 00C10040'))
        self.assertEqual(word(image, 0x10040), RTS)
        self.assertEqual(image[:0x10000], self.image[:0x10000], 'the core is unchanged')

    def test_a_listing_and_a_map_for_each_unit(self):
        for name in ('sp-s2.lst', 'sp-s2.map', 'menu.lst', 'menu.map'):
            self.assertTrue((built() / name).stat().st_size > 0, name)


class Z80Split(unittest.TestCase):
    """C1, §5: the core's program in $0000-$1FFF, the menu's routine at $2000-$7FFF, RET at $2000 without it."""

    def test_without_the_menu_routine_2000_holds_ret(self):
        sm1 = build_tool.z80_rom(sound=Path('no-such-file.z80'))
        self.assertEqual(len(sm1), 128 * 1024)
        self.assertEqual(sm1[0x2000], 0xC9)
        self.assertFalse(any(sm1[0x2001:]))
        self.assertEqual(sm1[:0x2000], build_tool.assemble(AsmZ80, build_tool.SRC / 'sm1.z80', base=0, size=0x2000))

    def test_the_menu_routine_is_placed_at_2000(self):
        with Source(' org $2000\n ld a,1\n ret\n', '.z80') as path:
            sm1 = build_tool.z80_rom(sound=path)
        self.assertEqual(sm1[0x2000:0x2004], bytes.fromhex('3E01 C9 00'))
        self.assertFalse(any(sm1[0x8000:]))

    def test_a_menu_routine_past_7fff_fails(self):
        with Source(' org $7FFF\n nop\n nop\n', '.z80') as path, self.assertRaises(AssemblyFailed):
            build_tool.z80_rom(sound=path)

    def test_a_core_program_past_1fff_fails(self):
        with Source(' org $1FFF\n nop\n nop\n', '.z80') as path, self.assertRaises(AssemblyFailed):
            build_tool.assemble(AsmZ80, path, base=0, size=build_tool.Z80_CORE_SIZE)

    def test_the_built_file_is_the_split(self):
        sm1 = (built() / 'mame/neogeo/sm1.sm1').read_bytes()
        if not (build_tool.SRC / 'menu' / 'sound.z80').exists():
            self.assertEqual(sm1, build_tool.z80_rom(sound=Path('no-such-file.z80')))


@functools.cache
def roms_with_test_menu(define: str, cart: str = '', start: str = 'short') -> Path:
    """A ROM folder like built()/'mame' (or the folder of the test cartridge's variant `cart`) whose system ROM holds
    tests/cart/menu_test.s in place of the menu unit (`start`: the build's, spec/v5/50 §4)."""
    roms = built() / f'mame-menu-{start}-{define.lower().replace("+", "-") or "short"}-{cart.lower()}'
    if roms.exists():
        return roms
    shutil.copytree(built_cart_variant(cart) if cart else built() / 'mame', roms)
    module = build_tool.assemble(Asm68k, MENU_TEST, base=MENU, size=build_tool.MENU_SIZE, defines={name: '1' for name in define.split('+')} if define else None)
    (roms / 'neogeo' / 'sp-s2.sp1').write_bytes(swap16(build_tool.system_rom(start=start)[:0x10000] + module))
    return roms


@functools.cache
def roms_with_stub() -> Path:
    """built()/'mame' with the core's stub in place of the menu."""
    roms = built() / 'mame-menu-stub'
    shutil.copytree(built() / 'mame', roms)
    (roms / 'neogeo' / 'sp-s2.sp1').write_bytes(swap16(build_tool.system_rom(menu=STUB)))
    return roms


def harness(name: str, frames: int, roms: Path | None = None, **options) -> tuple[dict, Path]:
    out = Path(tempfile.mkdtemp(prefix=f'neo-open-bios-{name}-'))
    unittest.addModuleCleanup(shutil.rmtree, out, True)
    return run_harness(out, 'puzzledp', frames, roms=roms, **options), out


@unittest.skipUnless(MAME, NO_MAME)
class Boot(unittest.TestCase):
    """C2, §3: the core calls MENU_BOOT once and acts on its outputs (with tests/cart/menu_test.s, which waits 100 or 400 frames)."""

    PEEK = '10FD82:18,10FB10:16,400002:2'

    @classmethod
    def setUpClass(cls):
        cls.short, _ = harness('menu-short', 320, roms_with_test_menu(''), peek=cls.PEEK, watch='122')
        cls.before, _ = harness('menu-299', 299, roms_with_test_menu(''), peek=cls.PEEK, vram='7065:1')
        cls.long, _ = harness('menu-long', 420, roms_with_test_menu('LONG_MENU'), peek=cls.PEEK, watch='122')
        cls.defaults, _ = harness('menu-defaults', 299, roms_with_test_menu('DEFAULT_DIPS', 'SOFT_DIP_TEST'), peek=cls.PEEK)
        cls.bad_region, _ = harness('menu-bad-region', 299, roms_with_test_menu('BAD_REGION', 'SOFT_DIP_TEST'), peek=cls.PEEK)
        cls.menu_dips, _ = harness('menu-dips', 299, roms_with_test_menu('', 'SOFT_DIP_TEST'), peek=cls.PEEK)

    def test_request_0_still_at_its_frame_after_a_short_menu(self):
        self.assertEqual(self.short['watch'][:2], [(300, 0x122, 0), (302, 0x122, 2)])

    def test_request_0_at_once_after_a_long_menu(self):
        frame, address, request = self.long['watch'][0]
        self.assertEqual((address, request), (0x122, 0))
        self.assertTrue(400 <= frame <= 408, f'request 0 at frame {frame}: the boot\'s last four frames after the menu (v3/21)')

    def test_the_region_the_mode_and_the_soft_dips_come_from_the_menu(self):
        peek = self.short['peek'][0x10FD82]
        self.assertEqual(peek[0], 0x00, '$10FD82 = D3')
        self.assertEqual(peek[1], 0x01, '$10FD83 = D2')
        self.assertEqual(peek[2:], bytes([1, 0x27]) + bytes(range(0xA2, 0xB0)),
                         'the 16 bytes of the buffer: the cartridge flag 1 and SR $27xx were given to MENU_BOOT')

    def test_with_d4_1_the_menus_bytes_even_over_a_cartridges_layout(self):
        """The cartridge has a soft-DIP layout: the menu's 16 bytes are given, not the layout's defaults."""
        self.assertEqual(self.menu_dips['peek'][0x10FD82][2:], bytes([1, 0x27]) + bytes(range(0xA2, 0xB0)))

    def test_the_buffer_is_zero_again(self):
        self.assertEqual(self.short['peek'][0x10FB10], bytes(16))

    def test_the_video_is_initialised_again_after_a_menu_that_was_shown(self):
        """At frame 299, after the menu and before request 0: the menu's cell and colour are gone."""
        self.assertEqual(self.before['vram'][0x7065], [0x0020])
        self.assertEqual(self.before['peek'][0x400002], bytes.fromhex('7FFF'))

    def test_with_d4_0_the_cartridges_defaults_for_the_menus_region(self):
        peek = self.defaults['peek'][0x10FD82]
        self.assertEqual(peek[1], 0x01, 'region 1 (USA)')
        self.assertEqual(peek[2:].hex(' ').upper(), '11 22 33 44 55 66 09 08 07 06 05 04 03 02 01 00', "the USA layout's defaults")
        self.assertEqual(self.defaults['peek'][0x10FB10], bytes(16), 'the buffer zero again, though the menu wrote it')

    def test_a_region_above_2_is_taken_as_europe(self):
        peek = self.bad_region['peek'][0x10FD82]
        self.assertEqual(peek[1], 0x02)
        self.assertEqual(peek[2:].hex(' ').upper(), 'FF FF 12 34 05 FF 00 01 02 03 04 05 06 07 08 09', "Europe's layout")


@unittest.skipUnless(MAME, NO_MAME)
class LongMenu(unittest.TestCase):
    """A menu left after the first entry's frame has passed (the review of the whole ROM, docs/reviews/whole-rom-20261224.md): the steps before
    the entry keep their distances, on a fresh machine and on a used one."""

    def boot(self, menu: str, cart: str, frames: int, *, used: bool, start: str = 'short', inputs: str = '') -> tuple[list, list, bytes]:
        """(the USER entries, the core's commands to the Z80, the 16 bytes request 2 of BLOCK_TEST found in the game's block); `used`: after a
        boot of the same cartridge with no menu."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-long-menu-'))
        self.addCleanup(shutil.rmtree, out, True)
        if used:
            run_harness(out, 'puzzledp', 320, roms=built_cart_variant(cart) if cart else built() / 'mame')
        result = run_harness(out, 'puzzledp', frames, roms=roms_with_test_menu(menu, cart, start), watch='122', peek='100180:16', inputs=inputs,
                             keep_home=used, extra=('--z80log',))
        log = [line.split() for line in (out / 'z80.txt').read_text().splitlines() if line.strip()]
        sent = [(int(f), value[0]) for f, event, *value in log if event == 'snd-r']
        return [(f, r) for f, _, r in result['watch']], sent, result['peek'][0x100180]

    def test_the_steps_keep_their_distances(self):
        """Finding 4: S1 at F - 4, S2 at F - 1 (a used machine: F - 2, and $03 again at F - 1), the entry at F (v3/21 rules 3 and 4; v5/50 §2
        rule 1: the entry in a later frame than the last $03)."""
        for cart in ('', 'EYECATCH_TEST'):
            for used, request, steps in ((False, 0, [(-4, '01'), (-1, '03')]), (True, 2, [(-4, '01'), (-2, '03'), (-1, '03')])):
                with self.subTest(cart=cart or '$114 = 1', used=used):
                    users, sent, _ = self.boot('LONG_MENU', cart, 420, used=used)
                    first, served = users[0]
                    self.assertEqual(served, request, users)
                    self.assertTrue(400 <= first <= 408, users)
                    self.assertEqual([(f - first, value) for f, value in sent if f < first], steps)

    def test_the_games_block_is_given_back(self):
        """Finding 1: the menu left 800 frames after power-on, on a machine that knows the game ($114 = 0): its block back at the entry, in the ROM we
        ship and in the `observed` build, without a coin and with one before the entry (request 2 all the same: a boot without request 0, and the
        test menu's region is the US, v5/60 §6); and in Home mode, where the coin does nothing (v5/70 §3)."""
        block = bytes(range(1, 17))
        for start, inputs, home in (('short', '', False), ('short', '790:coin:20', False), ('observed', '', False), ('observed', '900:coin:6', False), ('observed', '900:coin:6', True)):
            with self.subTest(start=start, inputs=inputs, home=home):
                users, sent, found = self.boot('LONGER_MENU' if home else 'LONGER_MENU+ARCADE_MENU', 'EYECATCH_TEST+BLOCK_TEST+TITLE_MODE_TEST', 1300, used=True, start=start, inputs=inputs)
                self.assertEqual([r for _, r in users], [2], users)
                self.assertEqual(found, block)
                if start == 'observed' and inputs and not home:
                    self.assertEqual(users[0][0], 903, 'the coin still ends the eye-catcher, the entry three frames later (v5/60 §6)')
                if start == 'observed' and (home or not inputs):
                    first = next(f for f, value in sent if value == '01') + 4
                    self.assertEqual(users[0][0] - first, 467, 'the eye-catcher of a boot without request 0 (v5/50 §4), from its frame F')
                    self.assertIn('02', [value for _, value in sent], 'its music')

    def test_the_eyecatcher_of_the_observed_build_on_a_fresh_machine(self):
        """Finding 1, the same root: after such a menu the phase lasts as long as without one, with its music."""
        users, sent, _ = self.boot('LONGER_MENU', 'EYECATCH_TEST', 1300, used=False, start='observed')
        self.assertEqual([r for _, r in users], [0, 2])
        self.assertEqual(users[1][0] - users[0][0], 470)
        self.assertIn('02', [value for _, value in sent])


@unittest.skipUnless(MAME, NO_MAME)
class OpeningBudget(unittest.TestCase):
    """C5 (spec/features/01 §3, 06 §3; spec-features-v1.2): D1.l at the call of MENU_BOOT is the frames up to F - 6, less those counted since
    init: 292 on a fresh machine and on a used one (F = 300 of the harness, v5/50 §2a), 272 and 233 in the `observed` build (F = 280, 241); the same when the program holds
    Home; 0 on a home console (spec v5/80 §4, and its §6 for the reads that are forced)."""

    @classmethod
    def setUpClass(cls):
        cls.d1 = {}
        for start in ('short', 'observed'):
            out = Path(tempfile.mkdtemp(prefix='neo-open-bios-budget-'))
            unittest.addModuleCleanup(shutil.rmtree, out, True)
            for name, keep, extra in (('fresh', False, ()), ('used', True, ()), ('held', False, ('--force-read', '380000:80:00')),
                                      ('console', False, ('--force-read', '380000:80:00,D02400:FF:00,D02402:FF:00'))):
                run_harness(out, 'puzzledp', 20, roms=built_mame(start), keep_home=keep, extra=('--regs-at', 'C10000', '--log-from', '0') + extra)
                regs = next(line for line in (out / 'entries.txt').read_text().splitlines() if ' REGS C10000 ' in line)
                cls.d1[start, name] = int(next(field for field in regs.split() if field.startswith('D1='))[3:], 16)

    def test_the_rom_we_ship(self):
        self.assertEqual([self.d1['short', name] for name in ('fresh', 'used', 'held', 'console')], [292, 292, 292, 0])

    def test_the_observed_build(self):
        self.assertEqual([self.d1['observed', name] for name in ('fresh', 'used', 'held', 'console')], [272, 233, 272, 0])


@unittest.skipUnless(MAME, NO_MAME)
class BoardZ80(unittest.TestCase):
    """C4, §5: the board's Z80 program answers the 68000 (the test cartridge's variant Z80_TEST sends commands at request 0 and reads
    REG_SOUND after each)."""

    @classmethod
    def setUpClass(cls):
        roms = built() / 'mame-z80-menu-test'
        if not roms.exists():
            shutil.copytree(built_cart_variant('Z80_TEST'), roms)
            (roms / 'neogeo' / 'sm1.sm1').write_bytes(build_tool.z80_rom(sound=Z80_MENU_TEST))
        cls.result, out = harness('z80', 320, roms, peek='100160:7', extra=('--z80log',))
        lines = (out / 'z80.txt').read_text().split('\n')
        cls.events = [(fields[1], fields[2] if len(fields) > 2 else '') for fields in (line.split() for line in lines if line.strip())
                      if int(fields[0]) >= 300 and fields[1] in ('r00', 'w0C', 'w08')]

    def test_the_replies(self):
        self.assertEqual(self.result['peek'][0x100160].hex(' '), 'a0 a0 a0 a0 01 01 a1',
                         '$20: $A0; $05, $40, $FF: ignored; $01: $01 (prepare); $03: no reply (restart); $21 after the restart: $A1')

    def test_what_the_z80_did(self):
        """The log of the Z80's port writes (our test routine at $2000 writes A XOR $FF): each command after the request-0 entry."""
        after = self.events[self.events.index(('r00', '20')):]
        self.assertEqual(after[:15], [('r00', '20'), ('w0C', 'DF'), ('w0C', 'A0'),                # the routine called with A = $20
                                      ('r00', '05'), ('r00', '40'), ('r00', 'FF'),                # ignored: no call, no reply
                                      ('r00', '01'), ('w0C', '00'), ('w0C', 'DF'), ('w0C', '01'), # prepare: the old reply cleared, the silence $20, $01
                                      ('r00', '03'), ('w08', ''),                                 # restart: NMIs on again from address 0
                                      ('r00', '21'), ('w0C', 'DE'), ('w0C', 'A1')], after)


@unittest.skipUnless(MAME, NO_MAME)
class BackupRam(unittest.TestCase):
    """C3, §4: at boot the core clears $D00000-$D0EFFF and never writes the menu's block $D0F000-$D0FFFF; the opening writes its 16 bytes there
    (Q-049, Q-054)."""

    def written(self, roms: Path | None = None) -> list[str]:
        _, out = harness('bram', 320, roms, extra=('--write-map', 'D00000:D0FFFF'))
        return (out / 'writemap.txt').read_text().split()

    def test_a_boot_with_the_opening(self):
        self.assertEqual(self.written(), ['r', 'D00000-D0EFFF', 'r', 'D0F010-D0F01F'])

    def test_the_core_writes_only_below_the_menus_block(self):
        """With the stub in the menu's place there is no opening: what is left is the core's."""
        self.assertEqual(self.written(roms_with_stub()), ['r', 'D00000-D0EFFF'])


if __name__ == '__main__':
    unittest.main()
