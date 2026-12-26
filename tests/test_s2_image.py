"""Tests of the built files (spec/v0/01 and 05): the system ROM image, the Z80 program, the test cartridge, the folder layout, a reproducible build.

The spec places no checksum in the image (spec/v0/01: « no checksum, no signature »); what is checked instead is that the build is
deterministic and that build/SHA256SUMS describes the files written.

MIT licence, see ../LICENSE."""
from __future__ import annotations

import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from s2_util import built

import build as build_tool
import gen_lo
from swap16 import swap16

BASE = 0xC00000
JMP_ABS_L = 0x4EF9
RTS, RTE = 0x4E75, 0x4E73


def word(image: bytes, offset: int) -> int:
    return struct.unpack_from('>H', image, offset)[0]


def long(image: bytes, offset: int) -> int:
    return struct.unpack_from('>I', image, offset)[0]


class SystemRomImage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = (built() / 'sp-s2.bin').read_bytes()

    def at(self, address: int) -> int:
        """The word at a 68000 address of the system ROM."""
        return word(self.image, address - BASE)

    def entry_target(self, index: int) -> int:
        offset = 0x402 + 6 * index
        self.assertEqual(word(self.image, offset), JMP_ABS_L, f'jump-table entry {index} is not a JMP absolute.l')
        return long(self.image, offset + 2)

    def test_size(self):
        self.assertEqual(len(self.image), 131072)

    def test_reset_vectors(self):
        self.assertEqual(long(self.image, 0), 0x0010F300)
        self.assertEqual(long(self.image, 4), 0x00C00402)

    def test_every_other_vector_enters_its_own_exception_stub(self):
        for vector in range(2, 32):
            with self.subTest(vector=vector):
                stub = long(self.image, 4 * vector)
                self.assertGreaterEqual(stub, BASE + 0x600)
                self.assertEqual(self.at(stub), 0x7000 | vector, 'moveq #vector,d0')

    def test_zero_between_the_vectors_and_the_jump_table(self):
        self.assertEqual(self.image[0x80:0x402], bytes(0x382))

    def test_jump_table(self):
        """spec v1/13: 85 entries, all JMP absolute.l; the services at their addresses, every other entry to one RTS."""
        targets = [self.entry_target(i) for i in range(85)]          # $C00402 to $C005FA
        index = {address: (address - 0xC00402) // 6 for address in range(0xC00402, 0xC00600, 6)}
        self.assertEqual(len(set(targets[:9])), 1, 'the nine init entries share one target')
        services = {0xC00438: 'SYSTEM_INT1', 0xC0043E: 'SYSTEM_INT2', 0xC00444: 'SYSTEM_RETURN', 0xC0044A: 'SYSTEM_IO',
                    0xC00450: 'CREDIT_CHECK', 0xC00456: 'CREDIT_DOWN', 0xC0045C: 'READ_CALENDAR', 0xC0046E: 'CARD_ERROR', 0xC004CE: 'MESS_OUT', 0xC00468: 'CARD', 0xC00474: 'HOW_TO_PLAY', 0xC004C2: 'FIX_CLEAR', 0xC004C8: 'LSP_1st'}
        own = [targets[index[a]] for a in services] + [targets[0]]
        self.assertEqual(len(set(own)), len(own), 'each service has its own routine')
        for address, target in zip(index, targets):
            if address not in services and index[address] >= 9:
                self.assertEqual(self.at(target), RTS, f'entry ${address:06X}')
        int1 = targets[index[0xC00438]]
        self.assertEqual([self.at(int1), self.at(int1 + 2)], [0x48E7, 0xFFFE], 'SYSTEM_INT1 first saves D0-D7/A0-A6')
        self.assertEqual([self.at(int1 + 4), self.at(int1 + 6), self.at(int1 + 8)], [0x33FC, 0x0004, 0x003C], 'then acknowledges the vertical blank')
        int2 = targets[index[0xC0043E]]
        self.assertEqual([self.at(int2 + 2 * i) for i in range(5)], [0x33FC, 0x0002, 0x003C, 0x000C, RTE], 'SYSTEM_INT2')
        io = targets[index[0xC0044A]]
        self.assertEqual([self.at(io), self.at(io + 2)], [0x48E7, 0xFFFE], 'SYSTEM_IO saves D0-D7/A0-A6')

    def test_every_entry_reads_as_a_jump_into_the_core(self):
        """T-23-4 (spec v3/23 §5): games read the table as data: the first longword of every entry is $4EF900C0."""
        for address in range(0xC00402, 0xC00600, 6):
            with self.subTest(entry=f'${address:06X}'):
                self.assertEqual(long(self.image, address - BASE), 0x4EF900C0)

    def test_the_texts_of_the_screens_are_in_the_image(self):
        for text in (b'NeoFree BIOS\0', b'NO CARTRIDGE\0', b'USER RETURNED \0', b'EXCEPTION \0'):
            self.assertIn(text, self.image)


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = built()

    def test_layout_and_sizes(self):
        expected = {'neogeo/sp-s2.sp1': 131072, 'neogeo/sfix.sfix': 131072, 'neogeo/sm1.sm1': 131072, 'neogeo/000-lo.lo': 131072, 'irrmaze/236-bios.sp1': 131072,
                    'aes/neo-epo.bin': 131072, 'aes/000-lo.lo': 131072,
                    **{f'puzzledp/{name}': size for name, size in build_tool.CART_FILES.items()}}
        found = {p.relative_to(self.out / 'mame').as_posix(): p.stat().st_size for p in (self.out / 'mame').rglob('*') if p.is_file()}
        self.assertEqual(found, expected)

    def test_system_file_is_the_image_byte_swapped(self):
        for name in ('neogeo/sp-s2.sp1', 'irrmaze/236-bios.sp1', 'aes/neo-epo.bin'):   # one game's archive brings its own by the second name (v5/50 §5); the home console's (v5/90 §4)
            with self.subTest(name):
                self.assertEqual((self.out / 'mame' / name).read_bytes(), swap16((self.out / 'sp-s2.bin').read_bytes()))

    def test_lo_is_generated(self):
        self.assertEqual((self.out / 'mame/neogeo/000-lo.lo').read_bytes(), gen_lo.image())

    def test_z80_program(self):
        """spec/features/01 §5: the board's program at reset and at the NMI vector; at $2000-$7FFF the menu's routine, src/menu/sound.z80
        assembled at $2000, or a RET while that file does not exist; zeros after $7FFF. Its behaviour is tested in MAME (test_contract_core)."""
        sm1 = (self.out / 'mame/neogeo/sm1.sm1').read_bytes()
        self.assertEqual(sm1[0], 0xF3, 'reset: di first')
        self.assertEqual(sm1[0x66:0x67], bytes.fromhex('F5'), 'the NMI vector: push af first')
        sound = build_tool.SRC / 'menu' / 'sound.z80'
        start, end = build_tool.Z80_MENU_BASE, build_tool.Z80_MENU_BASE + build_tool.Z80_MENU_SIZE
        if sound.exists():
            menu = build_tool.assemble(build_tool.AsmZ80, sound, base=start, size=build_tool.Z80_MENU_SIZE)
            self.assertEqual(sm1[start:end], menu, 'the menu routine: src/menu/sound.z80 assembled at $2000 (spec/features/01 §5)')
        else:
            self.assertEqual(sm1[start], 0xC9, 'the menu routine: RET while src/menu/sound.z80 does not exist (spec/features/01 §5)')
            self.assertFalse(any(sm1[start + 1:end]))
        self.assertFalse(any(sm1[end:]), 'zeros after $7FFF')
        self.assertEqual((self.out / 'mame/puzzledp/202-m1.m1').read_bytes(), sm1)

    def test_test_cartridge(self):
        cart = (self.out / 'test_cart.bin').read_bytes()
        self.assertEqual((self.out / 'mame/puzzledp/202-p1.p1').read_bytes(), swap16(cart))
        self.assertEqual(long(cart, 0), 0x0010F300)
        self.assertEqual(long(cart, 4), 0x00C00402)
        handlers = {long(cart, 4 * v) for v in range(2, 32)}
        self.assertEqual(len(handlers), 1)
        self.assertEqual(word(cart, handlers.pop()), RTE)
        self.assertEqual(cart[0x100:0x108], b'NEO-GEO\0')
        self.assertEqual(word(cart, 0x108), 0xFFFE)
        self.assertEqual(word(cart, 0x122), JMP_ABS_L)
        user = long(cart, 0x124)
        self.assertEqual(cart[user:user + 16], bytes.fromhex('23FC 4F50454E 00100000 4EF9 00C00444'))
        for slot in (0x128, 0x12E, 0x134):
            self.assertEqual(cart[slot:slot + 6], bytes.fromhex('4E75 00000000'))
        for name in ('202-s1.s1', '202-v1.v1', '202-c1.c1', '202-c2.c2'):
            self.assertFalse(any((self.out / 'mame/puzzledp' / name).read_bytes()), name)


class ReproducibleBuild(unittest.TestCase):
    def test_two_builds_give_the_same_bytes_and_the_sums_match(self):
        with tempfile.TemporaryDirectory() as second:
            build_tool.build(Path(second))
            first_sums = (built() / 'SHA256SUMS').read_text()
            self.assertEqual(Path(second, 'SHA256SUMS').read_text(), first_sums)
        for line in first_sums.splitlines():
            digest, name = line.split('  ')
            self.assertEqual(hashlib.sha256((built() / name).read_bytes()).hexdigest(), digest, name)


if __name__ == '__main__':
    unittest.main()
