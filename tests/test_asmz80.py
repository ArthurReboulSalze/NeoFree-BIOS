"""Tests of tools/asmz80.py: encodings, syntax, directives, errors, command line, and an
exhaustive round trip against an independent algorithmic decoder (z80_decode.py).

The cached SingleStepTests/z80 corpus mentioned in the project notes was not found
on this machine, so the oracle is the decoder in z80_decode.py, which decodes by the
x/y/z/p/q field method instead of by tables.  Hand-written encodings (from the Zilog
Z80 CPU User Manual) complement it.
"""

from __future__ import annotations

import random
import unittest

from asmtest_util import AsmTestCase, assemble, diagnostics, run_cli

import asmz80
import z80_decode
from asmcore import AssemblyFailed
from asmz80 import AsmZ80


class EncodingTests(AsmTestCase):
    CPU = AsmZ80

    def test_no_operand_instructions(self):
        self.check_table([
            ("nop", "00"), ("halt", "76"), ("di", "F3"), ("ei", "FB"), ("exx", "D9"), ("daa", "27"),
            ("cpl", "2F"), ("scf", "37"), ("ccf", "3F"), ("rlca", "07"), ("rrca", "0F"), ("rla", "17"),
            ("rra", "1F"), ("neg", "ED44"), ("reti", "ED4D"), ("retn", "ED45"), ("rrd", "ED67"), ("rld", "ED6F"),
            ("ldi", "EDA0"), ("ldir", "EDB0"), ("ldd", "EDA8"), ("lddr", "EDB8"), ("cpi", "EDA1"),
            ("cpir", "EDB1"), ("cpd", "EDA9"), ("cpdr", "EDB9"), ("ini", "EDA2"), ("inir", "EDB2"),
            ("ind", "EDAA"), ("indr", "EDBA"), ("outi", "EDA3"), ("otir", "EDB3"), ("outd", "EDAB"),
            ("otdr", "EDBB"), ("im 0", "ED46"), ("im 1", "ED56"), ("im 2", "ED5E"),
        ])

    def test_loads(self):
        self.check_table([
            ("ld a,b", "78"), ("ld b,c", "41"), ("ld (hl),a", "77"), ("ld a,(hl)", "7E"), ("ld a,5", "3E05"),
            ("ld (hl),0", "3600"), ("ld h,(hl)", "66"), ("ld bc,$1234", "013412"), ("ld de,1234h", "113412"),
            ("ld hl,0x1234", "213412"), ("ld sp,$1234", "313412"), ("ld sp,hl", "F9"), ("ld a,(bc)", "0A"),
            ("ld a,(de)", "1A"), ("ld (bc),a", "02"), ("ld (de),a", "12"), ("ld a,($1234)", "3A3412"),
            ("ld ($1234),a", "323412"), ("ld hl,($1234)", "2A3412"), ("ld ($1234),hl", "223412"),
            ("ld bc,($1234)", "ED4B3412"), ("ld de,($1234)", "ED5B3412"), ("ld sp,($1234)", "ED7B3412"),
            ("ld ($1234),bc", "ED433412"), ("ld ($1234),de", "ED533412"), ("ld ($1234),sp", "ED733412"),
            ("ld ix,$1234", "DD213412"), ("ld iy,$1234", "FD213412"), ("ld ($1234),iy", "FD223412"),
            ("ld ix,($1234)", "DD2A3412"), ("ld sp,ix", "DDF9"), ("ld sp,iy", "FDF9"),
            ("ld a,i", "ED57"), ("ld a,r", "ED5F"), ("ld i,a", "ED47"), ("ld r,a", "ED4F"),
            ("ld a,(ix+5)", "DD7E05"), ("ld (iy-1),b", "FD70FF"), ("ld (ix+2),$7F", "DD36027F"),
            ("ld l,(ix)", "DD6E00"), ("ld (ix+1),h", "DD7401"), ("ld e,(iy+127)", "FD5E7F"),
            ("ld a,(ix-128)", "DD7E80"), ("ld a,(ix + 3)", "DD7E03"), ("ld a, ( ix+3 )", "DD7E03"),
            ("ld a,(ix+1+2)", "DD7E03"),
        ])

    def test_stack_and_exchange(self):
        self.check_table([
            ("push bc", "C5"), ("push de", "D5"), ("push hl", "E5"), ("push af", "F5"), ("pop bc", "C1"),
            ("pop af", "F1"), ("push ix", "DDE5"), ("pop iy", "FDE1"), ("ex de,hl", "EB"), ("ex af,af'", "08"),
            ("ex (sp),hl", "E3"), ("ex (sp),ix", "DDE3"), ("ex (sp),iy", "FDE3"),
        ])

    def test_arithmetic_and_logic(self):
        self.check_table([
            ("add a,b", "80"), ("add a,5", "C605"), ("add a,(hl)", "86"), ("add a,(ix+3)", "DD8603"),
            ("add b", "80"), ("adc a,c", "89"), ("sub b", "90"), ("sub a,b", "90"), ("sub 5", "D605"),
            ("sbc a,d", "9A"), ("sbc a,0", "DE00"), ("and e", "A3"), ("xor a", "AF"), ("or 1", "F601"),
            ("cp (hl)", "BE"), ("cp $ff", "FEFF"), ("and (iy-2)", "FDA6FE"), ("cp -1", "FEFF"),
            ("add hl,bc", "09"), ("add hl,sp", "39"), ("add ix,de", "DD19"), ("add iy,iy", "FD29"),
            ("add ix,ix", "DD29"), ("adc hl,de", "ED5A"), ("sbc hl,sp", "ED72"), ("sbc hl,hl", "ED62"),
            ("inc b", "04"), ("dec c", "0D"), ("inc (hl)", "34"), ("dec (ix+1)", "DD3501"), ("inc a", "3C"),
            ("inc bc", "03"), ("dec sp", "3B"), ("inc hl", "23"), ("dec de", "1B"), ("inc ix", "DD23"),
            ("dec iy", "FD2B"), ("inc (iy-3)", "FD34FD"),
        ])

    def test_rotates_shifts_and_bits(self):
        self.check_table([
            ("rlc b", "CB00"), ("rrc (hl)", "CB0E"), ("rl c", "CB11"), ("rr d", "CB1A"), ("sla e", "CB23"),
            ("sra h", "CB2C"), ("srl a", "CB3F"), ("bit 0,b", "CB40"), ("bit 7,(hl)", "CB7E"),
            ("res 3,c", "CB99"), ("set 5,d", "CBEA"), ("bit 2,(ix+4)", "DDCB0456"), ("set 0,(iy-2)", "FDCBFEC6"),
            ("rlc (ix+1)", "DDCB0106"), ("srl (iy)", "FDCB003E"), ("res 7,(ix+127)", "DDCB7FBE"),
        ])

    def test_jumps_calls_and_returns(self):
        self.check_table([
            ("jp $1234", "C33412"), ("jp nz,$1234", "C23412"), ("jp z,$1234", "CA3412"), ("jp nc,$1234", "D23412"),
            ("jp c,$1234", "DA3412"), ("jp po,$1234", "E23412"), ("jp pe,$1234", "EA3412"),
            ("jp p,$1234", "F23412"), ("jp m,$1234", "FA3412"), ("jp (hl)", "E9"), ("jp (ix)", "DDE9"),
            ("jp (iy)", "FDE9"), ("jr $", "18FE"), ("jr nz,$", "20FE"), ("jr z,$+4", "2802"),
            ("jr nc,$", "30FE"), ("jr c,$+10", "3808"), ("jr $+2", "1800"), ("djnz $", "10FE"),
            ("djnz $-2", "10FC"), ("call $1234", "CD3412"), ("call z,$1234", "CC3412"), ("call nc,$1234", "D43412"),
            ("call m,$1234", "FC3412"), ("ret", "C9"), ("ret nz", "C0"), ("ret m", "F8"), ("ret c", "D8"),
            ("rst 0", "C7"), ("rst 8", "CF"), ("rst $38", "FF"), ("rst 18h", "DF"), ("rst 30h", "F7"),
        ])

    def test_port_io(self):
        self.check_table([
            ("in a,($fe)", "DBFE"), ("out ($fe),a", "D3FE"), ("in b,(c)", "ED40"), ("in a,(c)", "ED78"),
            ("out (c),a", "ED79"), ("out (c),d", "ED51"), ("in l,(c)", "ED68"),
        ])

    def test_number_formats_and_expressions(self):
        self.check_table([
            ("ld a,0FFh", "3EFF"), ("ld a,1010b", "3E0A"), ("ld a,17o", "3E0F"), ("ld a,17q", "3E0F"),
            ("ld a,$ff", "3EFF"), ("ld a,0x7f", "3E7F"), ("ld a,%101", "3E05"), ("ld a,'A'", "3E41"),
            ("ld a,10d", "3E0A"), ("ld a,0bh", "3E0B"), ("ld a,1+2*3", "3E07"), ("ld a,-1", "3EFF"),
            ("ld a,(1+2)*3", "3E09"), ("ld a,1<<3|1", "3E09"), ("ld hl,$+3", "210300"), ("ld a,~0&$ff", "3EFF"), ("ld a,''''", "3E27"),
        ])


class SyntaxAndDirectiveTests(AsmTestCase):
    CPU = AsmZ80

    def test_data_directives_are_little_endian(self):
        self.check_table([
            ("db 1,2,$ff", "0102FF"), ("defb 'Hi',0", "486900"), ("dw $1234,-1", "3412FFFF"),
            ("defw 1", "0100"), ("ds 3", "000000"), ("defs 2,$ff", "FFFF"), ("db \"a;b\"", "613B62"),
            ("db 'it''s'", "69742773"), ("dm 'ok'", "6F6B"), ("db 'A'+1", "42"),
            (".db 7", "07"),
        ])

    def test_labels_equ_defl_and_forward_references(self):
        source = """
SIZE    equ 4
cnt     defl 1
cnt     defl cnt+1
start:  jr  .skip
        nop
.skip:  ld  a,SIZE
        ld  b,cnt
        jp  later
        djnz start
later:  ret
"""
        self.assertEqual(self.hex(source), "1801" "00" "3E04" "0602" "C30C00" "10F4" "C9")

    def test_set_is_the_bit_instruction_not_a_directive(self):
        self.assertEqual(self.hex("        set 3,a\nx:      set 7,(hl)"), "CBDF" "CBFE")

    def test_local_labels(self):
        source = "a:      jr .x\n.x:     nop\nb:      jr .x\n.x:     nop\n"
        self.assertEqual(self.hex(source), "1800" "00" "1800" "00")

    def test_comments_and_quotes_with_apostrophes(self):
        self.assertEqual(self.hex("        ex af,af'   ; it's fine\n        ld a,';'  ; semicolon char\n"),
                         "08" "3E3B")

    def test_org_size_fill_and_include(self):
        tmp = self.tmpdir()
        (tmp / "a.i").write_text("        db 1,2\n")
        image = assemble(AsmZ80, '        org $10\n        include "a.i"\n        org $14\n        db 9\n',
                         name=str(tmp / "m.s"), fill=0xFF, size=8, base=0x10)
        self.assertEqual(image, bytes([1, 2, 255, 255, 9, 255, 255, 255]))

    def test_conditionals_macros_and_rept(self):
        source = """
LEVEL   equ 2
        if LEVEL > 1
        db 1
        else
        db 2
        endif
inc2    macro
        inc \\1
        inc \\1
        endm
        inc2 b
        rept 2
        nop
        endr
        ifdef LEVEL
        db 7
        endif
"""
        self.assertEqual(self.hex(source), "01" "0404" "0000" "07")

    def test_incbin(self):
        tmp = self.tmpdir()
        (tmp / "d.bin").write_bytes(bytes(range(8)))
        image = assemble(AsmZ80, '        incbin "d.bin",2,4\n', name=str(tmp / "m.s"))
        self.assertEqual(image, bytes([2, 3, 4, 5]))

    def test_end_directive(self):
        self.assertEqual(self.hex("        nop\n        end\n        garbage"), "00")

    def test_column_zero_mnemonic_is_diagnosed(self):
        self.check_errors([("halt\n", "taken as a label")])


class ErrorTests(AsmTestCase):
    CPU = AsmZ80

    def test_error_table(self):
        self.check_errors([
            ("        ld (hl),(hl)\n", "HALT"),
            ("        ld a,(ix+200)\n", "index displacement out of range"),
            ("        ld a,(ix-129)\n", "index displacement out of range"),
            ("        jr far\n        ds 200\nfar:    nop\n", "relative jump distance out of range"),
            ("        jr po,$\n", "not a valid condition"),
            ("        jp xx,$\n", "not a valid condition"),
            ("        rst 5\n", "rst vector"),
            ("        im 3\n", "interrupt mode"),
            ("        bit 8,a\n", "bit number out of range"),
            ("        ld a,b,c\n", "takes 2 operands"),
            ("        nop 1\n", "takes 0 operands"),
            ("        frob\n", "unknown instruction"),
            ("        push a\n", "takes BC, DE, HL, AF, IX or IY"),
            ("        ld bc,de\n", "no such form"),
            ("        out (c),5\n", "out takes"),
            ("        in a,(b)\n", "indirect addressing"),
            ("        ex hl,de\n", "ex takes"),
            ("        jp (bc)\n", "not an address"),
            ("        ld (bc),b\n", "cannot load into"),
            ("        inc af\n", "cannot take"),
            ("        add a,hl\n", "not an 8-bit register"),
            ("        sub hl\n", "not an 8-bit register"),
            ("        adc ix,bc\n", "only ADD"),
            ("        add ix,hl\n", "must be BC, DE, IX or SP"),
            ("        ld a,256\n", "out of range"),
            ("        ld a,-129\n", "out of range"),
            ("        ld hl,70000\n", "out of range"),
            ("        ld (ix+1),(iy+2)\n", "one side must be a plain register"),
            ("        ld a,undefined_thing\n", "undefined symbol"),
            ("        db 1,,2\n", "comma-separated"),
            ("        db 256\n", "does not fit"),
            ("        db\n", "comma-separated"),
            ("x:\nx:\n", "already defined"),
            ("        ld a,\n", "empty operand"),
            ("        rlc 5\n", "not an 8-bit register"),
            ("        ld a,i,\n", "empty operand"),
            ("        ld i,b\n", "cannot load into"),
            ("        ld sp,bc\n", "no such form"),
            ("        ld af,1\n", "cannot load"),
            ("        jp 1,2,3\n", "takes 1 or 2 operands"),
        ])

    def test_diagnostics_have_file_and_line(self):
        errors = diagnostics(AsmZ80, "        nop\n        wrong\n", name="boot.z80")
        self.assertTrue(errors[0].startswith("boot.z80:2: error:"), errors)


class CommandLineTests(AsmTestCase):
    CPU = AsmZ80

    def test_cli_image_list_and_map(self):
        tmp = self.tmpdir()
        src = tmp / "z.s"
        src.write_text("        org $38\nirq:    ei\n        reti\n")
        code, err = run_cli(asmz80.main, [str(src), "-o", str(tmp / "z.bin"), "--size", "16", "--fill", "0xFF",
                                          "--base", "0x30", "--list", str(tmp / "z.lst"), "--map", str(tmp / "z.map")])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual((tmp / "z.bin").read_bytes(), bytes([255] * 8) + bytes([0xFB, 0xED, 0x4D]) + bytes([255] * 5))
        self.assertEqual((tmp / "z.map").read_text(), "00000038 L irq\n")
        self.assertIn("FB", (tmp / "z.lst").read_text())

    def test_cli_error_exit_code(self):
        tmp = self.tmpdir()
        src = tmp / "bad.s"
        src.write_text("        nopx\n")
        code, err = run_cli(asmz80.main, [str(src)])
        self.assertEqual(code, 1)
        self.assertIn("bad.s:1: error", err)

    def test_cli_define(self):
        tmp = self.tmpdir()
        src = tmp / "d.s"
        src.write_text("        ld a,VAL\n")
        self.assertEqual(run_cli(asmz80.main, [str(src), "-D", "VAL=9"])[0], 0)
        self.assertEqual((tmp / "d.bin").read_bytes(), bytes([0x3E, 9]))

    def test_large_source_assembles_quickly(self):
        import time
        lines = ["        org 0"]
        for n in range(2500):
            lines += [f"l{n}:    ld a,(ix+3)", "        add a,b", f"        jr nz,l{n}", "        ld hl,($1234)",
                      f"        call l{(n * 7) % 2500}", "        push bc", "        pop de", "        bit 3,(hl)"]
        start = time.perf_counter()
        assemble(AsmZ80, "\n".join(lines))
        self.assertLess(time.perf_counter() - start, 5.0)


class DecoderRoundTripTests(unittest.TestCase):
    """Every documented opcode, decoded by z80_decode.py, must re-assemble to the same bytes."""

    ADDRESS = 0x4000

    def check(self, sequences: list[bytes]) -> int:
        asm = AsmZ80()
        failures, count = [], 0
        for mem in sequences:
            decoded = z80_decode.decode(mem + bytes(4), self.ADDRESS)
            if decoded is None or decoded[0] is None:
                continue
            text, length = decoded
            count += 1
            want = mem[:length]
            try:
                got = asm.assemble_one(text, self.ADDRESS)
            except AssemblyFailed as exc:
                failures.append(f"{text!r} ({want.hex()}): {exc}")
                continue
            if got != want:
                failures.append(f"{text!r}: wanted {want.hex()} got {got.hex()}")
        self.assertEqual(failures[:10], [], f"{len(failures)} failures")
        return count

    def sequences(self, prefix: bytes, rng: random.Random, variants: int = 6) -> list[bytes]:
        """Every second opcode byte (but the nested prefixes) with random operand bytes."""
        out = []
        for op in range(256):
            if op in (0xCB, 0xDD, 0xED, 0xFD) and prefix in (b"", bytes([0xDD]), bytes([0xFD])):
                continue
            for _ in range(variants):
                out.append(prefix + bytes([op]) + bytes(rng.randrange(256) for _ in range(3)))
        return out

    def test_unprefixed_opcodes(self):
        self.assertEqual(self.check(self.sequences(b"", random.Random(1))), 252 * 6)  # all but the 4 prefixes

    def test_cb_opcodes(self):
        self.assertEqual(self.check(self.sequences(b"\xCB", random.Random(2))), 248 * 6)  # all but undocumented SLL

    def test_ed_opcodes(self):
        self.assertEqual(self.check(self.sequences(b"\xED", random.Random(3))), 56 * 6)  # the 56 documented ED forms

    def test_index_register_opcodes(self):
        for prefix in (b"\xDD", b"\xFD"):
            with self.subTest(prefix=prefix.hex()):
                self.assertEqual(self.check(self.sequences(prefix, random.Random(4))), 39 * 6)

    def test_index_register_bit_opcodes(self):
        rng = random.Random(5)
        for prefix in (b"\xDD\xCB", b"\xFD\xCB"):
            sequences = [prefix + bytes([rng.randrange(256), op, 0, 0]) for op in range(256) for _ in range(3)]
            with self.subTest(prefix=prefix.hex()):
                self.assertEqual(self.check(sequences), 31 * 3)

    def test_relative_jump_range_edges(self):
        asm = AsmZ80()
        self.assertEqual(asm.assemble_one("jr 0x4081", 0x4000), b"\x18\x7f")
        self.assertEqual(asm.assemble_one("jr 0x3f82", 0x4000), b"\x18\x80")
        for text in ("jr 0x4082", "jr 0x3f81", "djnz 0x4082"):
            with self.assertRaises(AssemblyFailed):
                asm.assemble_one(text, 0x4000)


if __name__ == "__main__":
    unittest.main()
