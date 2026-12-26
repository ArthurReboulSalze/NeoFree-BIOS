"""Tests of tools/asm68k.py: encodings, syntax, directives, sizing, errors, command line.

The expected bytes are written by hand from the instruction formats of the
Motorola M68000 Family Programmer's Reference Manual.  The oracle-based
round trip against an independent disassembler is in test_asm68k_oracle.py.
"""

from __future__ import annotations

import struct
import unittest

from asmtest_util import AsmTestCase, assemble, diagnostics, run_cli

import asm68k
from asm68k import Asm68k
from asmcore import AssemblyFailed


class EncodingTests(AsmTestCase):
    CPU = Asm68k

    def test_no_operand_instructions(self):
        self.check_table([
            ("nop", "4E71"), ("rts", "4E75"), ("rte", "4E73"), ("rtr", "4E77"), ("reset", "4E70"),
            ("trapv", "4E76"), ("illegal", "4AFC"), ("stop #$2700", "4E72 2700"), ("trap #5", "4E45"),
            ("trap #15", "4E4F"),
        ])

    def test_moveq(self):
        self.check_table([("moveq #-1,d1", "72FF"), ("moveq #0,d0", "7000"), ("moveq #127,d7", "7E7F"),
                          ("moveq #-128,d0", "7080")])

    def test_move_sizes_and_register_modes(self):
        self.check_table([
            ("move.b d0,d1", "1200"), ("move.w d0,d1", "3200"), ("move.l d0,d1", "2200"),
            ("move d0,d1", "3200"),  # no size means .w
            ("movea.l a0,a1", "2248"), ("movea.w d0,a1", "3240"), ("move.l d0,a1", "2240"),
            ("move.l a7,-(a7)", "2F0F"), ("move.l sp,-(sp)", "2F0F"),
        ])

    def test_move_source_addressing_modes(self):
        self.check_table([
            ("move.w d1,d0", "3001"), ("move.w a1,d0", "3009"), ("move.w (a1),d0", "3011"),
            ("move.w (a1)+,d0", "3019"), ("move.w -(a1),d0", "3021"), ("move.w 6(a1),d0", "3029 0006"),
            ("move.w (6,a1),d0", "3029 0006"), ("move.w -2(a1),d0", "3029 FFFE"),
            ("move.w 2(a1,d2.w),d0", "3031 2002"), ("move.w 2(a1,d2.l),d0", "3031 2802"),
            ("move.w (2,a1,a3.w),d0", "3031 B002"), ("move.w (a1,d2.w),d0", "3031 2000"),
            ("move.w 4(a1,d2),d0", "3031 2004"),
            ("move.w $10.w,d0", "3038 0010"), ("move.w $10.l,d0", "3039 0000 0010"),
            ("move.w $FFFF8000.w,d0", "3038 8000"), ("move.w $12345678,d0", "3039 1234 5678"),
            ("move.w 4(pc),d0", "303A 0002"), ("move.w (4,pc),d0", "303A 0002"),
            ("move.w 2(pc,d1.w),d0", "303B 1000"), ("move.w #5,d0", "303C 0005"),
            ("move.l #$12345678,d0", "203C 1234 5678"), ("move.b #$FF,d0", "103C 00FF"),
            ("move.b #-1,d0", "103C 00FF"),
        ])

    def test_move_destination_addressing_modes(self):
        self.check_table([
            ("move.w d0,(a1)", "3280"), ("move.w d0,(a1)+", "32C0"), ("move.w d0,-(a1)", "3300"),
            ("move.w d0,6(a1)", "3340 0006"), ("move.w d0,2(a1,d2.w)", "3380 2002"),
            ("move.w d0,$10.w", "31C0 0010"), ("move.w d0,$10.l", "33C0 0000 0010"),
            ("move.l (a0)+,-(a1)", "2318"), ("move.l #$12345678,(a0)", "20BC 1234 5678"),
            ("move.w 4(a0),6(a1)", "3368 0004 0006"),
        ])

    def test_move_special_registers(self):
        self.check_table([
            ("move sr,d0", "40C0"), ("move d0,sr", "46C0"), ("move d0,ccr", "44C0"),
            ("move.w #$2700,sr", "46FC 2700"), ("move usp,a0", "4E68"), ("move a0,usp", "4E60"),
            ("move sr,(a0)", "40D0"), ("move (a0),sr", "46D0"),
        ])

    def test_address_and_stack_instructions(self):
        self.check_table([
            ("lea 8(a0),a1", "43E8 0008"), ("lea (a0),a1", "43D0"), ("lea 4(pc),a0", "41FA 0002"),
            ("lea $1000.l,a2", "45F9 0000 1000"), ("pea (a0)", "4850"), ("pea $1000.w", "4878 1000"),
            ("jmp (a0)", "4ED0"), ("jsr (a0)", "4E90"), ("jsr $1000.l", "4EB9 0000 1000"),
            ("jsr 6(a0)", "4EA8 0006"), ("link a6,#-4", "4E56 FFFC"), ("unlk a6", "4E5E"),
            ("swap d0", "4840"), ("ext.w d1", "4881"), ("ext.l d1", "48C1"),
            ("exg d0,d1", "C141"), ("exg a0,a1", "C149"), ("exg d0,a1", "C189"), ("exg a0,d1", "C388"),
        ])

    def test_unary_operations(self):
        self.check_table([
            ("clr.w d0", "4240"), ("clr.l (a0)", "4290"), ("clr.b -(a7)", "4227"), ("neg.b d0", "4400"),
            ("not.w d1", "4641"), ("tst.l d2", "4A82"), ("negx.l d0", "4080"), ("tas d0", "4AC0"),
            ("nbcd d0", "4800"), ("scc d0", "54C0"), ("st d1", "50C1"), ("sf (a0)", "51D0"), ("seq d0", "57C0"),
            ("shi d0", "52C0"), ("sge d0", "5CC0"), ("sle d0", "5FC0"),
        ])

    def test_add_sub_cmp_families(self):
        self.check_table([
            ("add.w d0,d1", "D240"), ("add.w d1,d0", "D041"), ("add.l d0,(a0)", "D190"),
            ("add.w (a0),d1", "D250"), ("add.b #1,d0", "D03C 0001"),
            ("adda.w d0,a1", "D2C0"), ("adda.l #1,a0", "D1FC 0000 0001"), ("add.l d0,a1", "D3C0"),
            ("addq.w #3,d0", "5640"), ("addq.l #8,a0", "5088"), ("addq.b #1,(a0)", "5210"),
            ("addi.w #5,d0", "0640 0005"), ("add.w #5,(a0)", "0650 0005"),
            ("addx.w d0,d1", "D340"), ("addx.l -(a0),-(a1)", "D388"),
            ("sub.l d0,d1", "9280"), ("subq.b #1,d0", "5300"), ("subq.w #8,d0", "5140"),
            ("subi.l #1,d0", "0480 0000 0001"), ("suba.l a0,a1", "93C8"), ("subx.b d1,d2", "9501"),
            ("cmp.w d0,d1", "B240"), ("cmpa.w d0,a0", "B0C0"), ("cmpa.l a1,a0", "B1C9"),
            ("cmpi.b #1,d0", "0C00 0001"), ("cmp.b #1,(a0)", "0C10 0001"), ("cmpm.b (a0)+,(a1)+", "B308"),
            ("cmp.w (a0)+,(a1)+", "B348"),
        ])

    def test_logic_family(self):
        self.check_table([
            ("and.w d0,d1", "C240"), ("and.w d1,(a0)", "C350"), ("andi.w #$ff,d0", "0240 00FF"),
            ("and.w #$ff,(a0)", "0250 00FF"), ("and.b #1,d0", "C03C 0001"),
            ("or.b #1,d0", "803C 0001"), ("ori.b #1,d0", "0000 0001"), ("or.l d0,(a1)", "8191"),
            ("eor.w d0,d1", "B141"), ("eor.l d1,(a2)", "B392"), ("eori.l #1,d0", "0A80 0000 0001"),
            ("eor.b #1,d0", "0A00 0001"),
            ("andi #$f8ff,sr", "027C F8FF"), ("ori #$0700,sr", "007C 0700"), ("eori #1,ccr", "0A3C 0001"),
            ("andi #1,ccr", "023C 0001"), ("and #$f8ff,sr", "027C F8FF"), ("or.w #1,sr", "007C 0001"),
            ("not.l d3", "4683"),
        ])

    def test_multiply_divide_bcd_chk(self):
        self.check_table([
            ("mulu d1,d0", "C0C1"), ("muls #3,d0", "C1FC 0003"), ("divu d1,d2", "84C1"),
            ("divs d1,d0", "81C1"), ("divu.w (a0),d3", "86D0"), ("chk d1,d0", "4181"),
            ("abcd d0,d1", "C300"), ("abcd -(a0),-(a1)", "C308"), ("sbcd d0,d1", "8300"),
            ("sbcd -(a0),-(a1)", "8308"),
        ])

    def test_shifts_and_rotates(self):
        self.check_table([
            ("asl.w #1,d0", "E340"), ("lsr.b #2,d1", "E409"), ("rol.l d1,d0", "E3B8"),
            ("roxr.w (a0)", "E4D0"), ("lsl.w (a0)+", "E3D8"), ("asr.l #8,d0", "E080"),
            ("asr.w #1,d0", "E240"), ("lsl.w d0,d1", "E169"), ("ror.b #3,d4", "E61C"),
            ("roxl.l #1,d2", "E392"), ("asl (a1)", "E1D1"),
        ])

    def test_bit_operations(self):
        self.check_table([
            ("btst d1,d0", "0300"), ("btst #7,d0", "0800 0007"), ("bset #0,(a0)", "08D0 0000"),
            ("bclr d0,(a0)", "0190"), ("bchg #1,d2", "0842 0001"), ("btst d0,#5", "013C 0005"),
            ("btst #3,4(pc)", "083A 0003 0000"), ("bset d2,d3", "05C3"), ("btst.b #1,(a0)", "0810 0001"),
        ])

    def test_movem(self):
        self.check_table([
            ("movem.l d0-d1,-(sp)", "48E7 C000"), ("movem.l (sp)+,d0-d1", "4CDF 0003"),
            ("movem.w d0/a0,(a1)", "4891 0101"), ("movem.l d0-d7/a0-a6,-(sp)", "48E7 FFFE"),
            ("movem.l (sp)+,d0-d7/a0-a6", "4CDF 7FFF"), ("movem.l d2,-(sp)", "48E7 2000"),
            ("movem.l 4(a0),d1/d3", "4CE8 000A 0004"), ("movem.w d0-a7,$1000.l", "48B9 FFFF 0000 1000"),
            ("movem.l a0-a1,8(a2)", "48EA 0300 0008"), ("movem.l d0/d1/d2,(a0)", "48D0 0007"),
            ("movem.l 4(pc),d0", "4CFA 0001 0000"),
        ])

    def test_movem_register_list_names(self):
        self.assertEqual(
            self.hex("saved reg d0-d2/a5\n        movem.l saved,-(sp)\n        movem.l (sp)+,saved"),
            "48E7E004" + "4CDF2007")

    def test_movep(self):
        self.check_table([("movep.w d0,2(a1)", "0189 0002"), ("movep.l 4(a0),d1", "0348 0004"),
                          ("movep.w (a2),d3", "070A 0000"), ("movep.l d1,(a0)", "03C8 0000")])

    def test_branches_with_explicit_and_automatic_sizes(self):
        self.check_table([
            ("bra.s *+4", "6002"), ("bra.w *+10", "6000 0008"), ("bne.s *", "66FE"), ("bsr.w *+10", "6100 0008"),
            ("beq *+4", "6702"), ("bra.b *+4", "6002"), ("bhi.s *+4", "6202"), ("bls.s *+4", "6302"),
            ("bcc.s *+4", "6402"), ("bhs.s *+4", "6402"), ("bcs.s *+4", "6502"), ("blo.s *+4", "6502"),
            ("bvc.s *+4", "6802"), ("bvs.s *+4", "6902"), ("bpl.s *+4", "6A02"), ("bmi.s *+4", "6B02"),
            ("bge.s *+4", "6C02"), ("blt.s *+4", "6D02"), ("bgt.s *+4", "6E02"), ("ble.s *+4", "6F02"),
            ("bra *+200", "6000 00C6"), ("bra *-200", "6000 FF36"), ("bra *+2", "6000 0000"),
            ("bra.w *", "6000 FFFE"), ("bra *+129", "607F"), ("bra *+130", "6000 0080"),
            ("dbra d0,*", "51C8 FFFE"), ("dbf d1,*+10", "51C9 0008"), ("dbne d0,*", "56C8 FFFE"),
            ("dbt d2,*", "50CA FFFE"), ("dbeq d0,*-4", "57C8 FFFA"),
        ])

    def test_pc_relative_uses_the_extension_word_address(self):
        # the displacement is counted from the extension word (address 4), not from the opcode
        self.assertEqual(self.hex("        nop\n        lea tbl(pc),a0\n        nop\ntbl:   dc.w 0"),
                         "4E71" "41FA0004" "4E71" "0000")

    def test_pc_relative_index_displacement(self):
        # at address 0: opcode 303B, extension word at 2 with disp = target - 2
        self.assertEqual(self.hex("        move.w (6,pc,d3.l),d0"), "303B3804")


class SyntaxTests(AsmTestCase):
    CPU = Asm68k

    def test_zero_displacement_is_not_optimised(self):
        self.check_table([("move.w 0(a0),d0", "3028 0000"), ("move.w (0,a0),d0", "3028 0000"),
                          ("move.w (a0),d0", "3010")])

    def test_symbols_equ_set_and_expressions(self):
        self.assertEqual(self.hex("COUNT equ 3\nFLAGS = $10\nTMP set 1\nTMP set TMP+1\n        moveq #COUNT,d0\n"
                                  "        moveq #FLAGS,d1\n        moveq #TMP,d2"), "7003" "7210" "7402")

    def test_expression_operators(self):
        cases = [
            ("1+2*3", 7), ("(1+2)*3", 9), ("10/3", 3), ("-7/2", -3), ("-7%3", -1), ("10%3", 1), ("1<<4", 16),
            ("$100>>4", 16), ("$ff&$0f", 15), ("$f0|$0f", 255), ("$ff^$0f", 0xF0), ("~0", -1), ("-$10", -16),
            ("'A'", 65), ("'AB'", 0x4142), ('"Z"', 90), ("%1010", 10), ("0x1f", 31), ("0b101", 5), ("2*3+4*5", 26),
            ("1<2", 1), ("2<1", 0), ("3>=3", 1), ("1==1", 1), ("1!=1", 0), ("1<>2", 1), ("1&&0", 0), ("1||0", 1),
            ("!0", 1), ("!5", 0), ("1<2&&2<3", 1), ("8>>1>>1", 2), ("10-3-2", 5), ("2*(3+4)", 14),
        ]
        for text, expected in cases:
            with self.subTest(expr=text):
                image = self.build(f"        org 0\n        dc.l {text}")
                self.assertEqual(struct.unpack(">i", image)[0], expected)

    def test_location_counter_symbols(self):
        image = self.build("        org $10\n        dc.l *\n        dc.l .\n        dc.l *-$10")
        self.assertEqual(image, struct.pack(">3I", 0x10, 0x14, 8))

    def test_local_labels_are_scoped_to_the_previous_global_label(self):
        source = """
first:  bra.s   .skip
        nop
.skip:  rts
second: bra.s   .skip
        nop
.skip:  rts
"""
        self.assertEqual(self.hex(source), "6002" "4E71" "4E75" "6002" "4E71" "4E75")

    def test_labels_with_and_without_colon_and_case(self):
        self.assertEqual(self.hex("A:\nb:  nop\nC     nop\n        BRA.S b"), "4E71" "4E71" "60FA")
        self.assertEqual(self.hex("        MOVE.W D0,D1"), "3200")

    def test_comments(self):
        self.assertEqual(self.hex("* a comment\n; another\n        nop ; trailing\n        dc.b ';',0 ; semicolon in a string"),
                         "4E71" "3B00")

    def test_data_directives(self):
        self.check_table([
            ("dc.b 1,2,$ff", "0102FF"), ("dc.b 'Hi',0", "486900"), ('dc.b "it\'s",0', "6974277300"),
            ("dc.b 'it''s'", "69742773"), ("dc.w $1234,-1", "1234FFFF"),
            ("dc.l $12345678", "12345678"), ("dc $1234", "1234"), ("dc.b 'A'+1", "42"),
            ("ds.b 3", "000000"), ("ds.w 2,$1234", "12341234"), ("ds.l 1", "00000000"), ("dcb.b 3,$aa", "AAAAAA"),
            ("dcb.w 2,1", "00010001"), ("dc.b 1\n        even\n        dc.b 2", "010002"),
            ("dc.b 1\n        align 4\n        dc.b 2", "01000000" "02"),
            ("dc.b 1\n        align 4,$ff\n        dc.b 2", "01FFFFFF" "02"),
        ])

    def test_org_gaps_base_and_size(self):
        source = "        org $100\n        dc.b 1\n        org $104\n        dc.b 2\n"
        self.assertEqual(self.build(source, fill=0xFF), bytes([1, 255, 255, 255, 2]))
        self.assertEqual(self.build(source, base=0xFE), bytes([0, 0, 1, 0, 0, 0, 2]))
        self.assertEqual(self.build(source, size=8, fill=0xEE), bytes([1, 0xEE, 0xEE, 0xEE, 2, 0xEE, 0xEE, 0xEE]))
        self.assertEqual(self.build("        dc.b 1,2\n", size=4, fill=0xFF), bytes([1, 2, 255, 255]))

    def test_size_overflow_is_an_error(self):
        with self.assertRaises(AssemblyFailed) as ctx:
            assemble(Asm68k, "        org 0\n        ds.b 10\n", size=8)
        self.assertIn("overflows the 8-byte image by 2 bytes", str(ctx.exception))

    def test_code_below_base_is_an_error(self):
        with self.assertRaises(AssemblyFailed) as ctx:
            assemble(Asm68k, "        org $10\n        dc.b 1\n", base=0x20)
        self.assertIn("below the image base", str(ctx.exception))

    def test_overlapping_org_is_an_error(self):
        with self.assertRaises(AssemblyFailed) as ctx:
            assemble(Asm68k, "        org $10\n        dc.b 1,2,3,4\n        org $12\n        dc.b 9\n")
        self.assertIn("overlap", str(ctx.exception))

    def test_command_line_defines(self):
        source = "        org 0\n        if DEBUG\n        moveq #1,d0\n        else\n        moveq #2,d0\n        endif\n        moveq #LEVEL,d1\n"
        self.assertEqual(assemble(Asm68k, source, defines={"DEBUG": "1", "LEVEL": "$05"}).hex(), "70017205")
        self.assertEqual(assemble(Asm68k, source, defines={"DEBUG": "0", "LEVEL": "5"}).hex(), "70027205")


class DirectiveTests(AsmTestCase):
    CPU = Asm68k

    def test_conditionals(self):
        source = """
A equ 1
        if A
        dc.b 1
        else
        dc.b 2
        endif
        if A-1
        dc.b 3
        elseif A
        dc.b 4
        else
        dc.b 5
        endif
        ifdef A
        dc.b 6
        endif
        ifndef A
        dc.b 7
        endif
        ifndef B
        dc.b 8
        endif
        if defined(A) && !defined(B)
        dc.b 9
        endif
        if 0
          if 1
          dc.b $77
          endif
        else
          if 1
          dc.b 10
          endif
        endif
"""
        self.assertEqual(self.hex(source), "01" "04" "06" "08" "09" "0A")

    def test_inactive_blocks_are_not_assembled(self):
        self.assertEqual(self.hex("        if 0\n        this is not even valid\n        endif\n        nop"), "4E71")

    def test_macros_with_arguments_size_and_unique_labels(self):
        source = """
load    macro
        move.\\0 #\\1,\\2
        endm
wait    macro
.l\\@:   dbra \\1,.l\\@
        endm
        load.w 5,d0
        load.l 7,d1
        wait d0
        wait d1
"""
        self.assertEqual(self.hex(source), "303C0005" "223C00000007" "51C8FFFE" "51C9FFFE")

    def test_macro_forms_and_nesting_and_narg(self):
        source = """
        macro twice
        \\1
        \\1
        endm
inner   macro
        if narg>1
        dc.b \\1,\\2
        else
        dc.b \\1
        endif
        endm
outer   macro
        inner \\1,\\2
        endm
        twice nop
        inner 1
        outer 2,3
"""
        self.assertEqual(self.hex(source), "4E71" "4E71" "01" "0203")

    def test_macro_missing_arguments_are_empty(self):
        self.assertEqual(self.hex("m macro\n        dc.b 1\\1\n        endm\n        m"), "01")

    def test_rept(self):
        self.assertEqual(self.hex("        rept 3\n        nop\n        endr\n        rept 0\n        trap #1\n        endr"),
                         "4E714E714E71")
        source = "        rept 2\nl\\@:    bra.s l\\@\n        endr\n"
        self.assertEqual(self.hex(source), "60FE60FE")

    def test_include_and_incbin(self):
        tmp = self.tmpdir()
        (tmp / "defs.i").write_text("VALUE equ 7\n        macro bump\n        addq.w #1,\\1\n        endm\n")
        (tmp / "blob.bin").write_bytes(bytes(range(10)))
        sub = tmp / "sub"
        sub.mkdir()
        (tmp / "more.i").write_text("MORE equ 2\n")
        (sub / "inner.i").write_text('        include "../more.i"\nINNER equ 1\n')
        source = ('        org 0\n        include "defs.i"\n        moveq #VALUE,d0\n        bump d1\n'
                  '        include "sub/inner.i"\n        moveq #INNER+MORE,d3\n'
                  '        incbin "blob.bin",2,3\n        incbin "blob.bin"\n')
        image = assemble(Asm68k, source, name=str(tmp / "main.s"))
        self.assertEqual(image, bytes.fromhex("7007" "5241" "7603") + bytes([2, 3, 4]) + bytes(range(10)))
        image = assemble(Asm68k, source.replace('"defs.i"', '"defs.i"'), name="<x>", include_dirs=[str(tmp)])
        self.assertEqual(image[:6], bytes.fromhex("700752417603"))

    def test_end_stops_assembly(self):
        self.assertEqual(self.hex("        nop\n        end\n        this would be an error"), "4E71")

    def test_reassignable_symbols_do_not_leak_between_passes(self):
        source = "n set 0\n        rept 3\nn set n+1\n        dc.b n\n        endr\n        dc.b n\n"
        self.assertEqual(self.hex(source), "01020303")


class SizingTests(AsmTestCase):
    CPU = Asm68k

    def test_forward_branch_sizes_follow_the_distance(self):
        short = "        bra     t\n        ds.b 126\nt:      nop\n"
        self.assertEqual(self.build("        org 0\n" + short)[:2].hex().upper(), "607E")  # displacement 126
        far = "        bra     t\n        ds.b 128\nt:      nop\n"
        self.assertEqual(self.build("        org 0\n" + far)[:4].hex().upper(), "60000082")  # grew to word

    def test_growth_cascades_through_dependent_branches(self):
        source = """
        bra     target
        bra     far
        ds.b    124
target: nop
        ds.b    200
far:    rts
"""
        asm = Asm68k()
        asm.assemble_source("        org 0\n" + source)
        image = asm.build_image()
        labels = asm._snapshot()
        # the second branch is a word branch, which pushed `target` out of reach of the first one
        self.assertEqual(image[0:2].hex(), "6000")
        self.assertEqual(2 + struct.unpack(">h", image[2:4])[0], labels["target"])
        self.assertEqual(image[4:6].hex(), "6000")
        self.assertEqual(4 + 2 + struct.unpack(">h", image[6:8])[0], labels["far"])

    def test_every_branch_hits_its_target_after_sizing(self):
        lines = ["        org 0"]
        for n in range(40):
            lines.append(f"        bra     t{(n * 7) % 40}")
            lines.append(f"        ds.b    {(n * 13) % 70 * 2}")
            lines.append(f"t{n}:     nop")
        asm = Asm68k()
        asm.want_listing = True
        asm.assemble_source("\n".join(lines))
        labels = asm._snapshot()
        image = asm.build_image()
        for pc, data, _line in asm.listing:
            if data[:1] == b"\x60" and len(data) in (2, 4):
                disp = data[1] if len(data) == 2 else struct.unpack(">h", data[2:4])[0]
                if len(data) == 2:
                    disp = disp - 256 if disp > 127 else disp
                    self.assertTrue(disp != 0)
                target = pc + 2 + disp
                self.assertIn(target, labels.values())
                self.assertEqual(image[pc:pc + len(data)], data)

    def test_short_branch_that_does_not_fit_is_an_error(self):
        errors = diagnostics(Asm68k, "        org 0\n        bra.s t\n        ds.b 200\nt:      nop\n")
        self.assertIn("short branch displacement out of range", "\n".join(errors))

    def test_short_branch_to_next_instruction_is_refused_and_automatic_picks_word(self):
        self.assertIn("next instruction", "\n".join(diagnostics(Asm68k, "        org 0\n        bra.s *+2\n")))
        self.assertEqual(self.hex("        bra *+2"), "60000000")

    def test_sizing_is_deterministic(self):
        source = "        org 0\n        bra f\n        ds.b 300\nf:      bsr f\n        beq f\n"
        self.assertEqual(assemble(Asm68k, source), assemble(Asm68k, source))


class ErrorTests(AsmTestCase):
    CPU = Asm68k

    def test_diagnostics_have_file_line_and_a_clear_message(self):
        errors = diagnostics(Asm68k, "        org 0\n        nop\n        frobnicate d0\n", name="prog.s")
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("prog.s:3: error: unknown instruction"), errors[0])

    def test_all_errors_are_reported(self):
        errors = diagnostics(Asm68k, "        org 0\n        foo\n        bar\n")
        self.assertEqual(len(errors), 2)

    def test_error_table(self):
        self.check_errors([
            ("        moveq #256,d0\n", "out of range"),
            ("        moveq #-129,d0\n", "out of range"),
            ("        moveq #128,d0\n", "out of range"),            # the CPU would load -128 (review of the whole ROM, finding 19)
            ("        bset #8,(a0)\n", "out of range"),             # a byte has bits 0 to 7: the CPU would take 0
            ("        btst #32,d0\n", "out of range"),
            ("        move.w d0,#5\n", "not an allowed addressing mode"),
            ("        move.b a0,d0\n", "not an allowed addressing mode"),
            ("        movea.b d0,a0\n", "cannot have size .b"),
            ("        addq.b #1,a0\n", "cannot target an address register"),
            ("        addq #9,d0\n", "quick data out of range"),
            ("        addq #0,d0\n", "quick data out of range"),
            ("        lsl.w #9,d0\n", "shift count out of range"),
            ("        lsl.w #0,d0\n", "shift count out of range"),
            ("        trap #16\n", "trap vector out of range"),
            ("        bra.l *\n", "cannot have size .l"),
            ("        move.q d0,d1\n", "unknown size"),
            ("        nop.w\n", "takes no size"),
            ("        jmp d0\n", "not an allowed addressing mode"),
            ("        lea d0,a0\n", "not an allowed addressing mode"),
            ("        lea (a0),d0\n", "must be an address register"),
            ("        clr.w a0\n", "not an allowed addressing mode"),
            ("        tst.w #1\n", "not an allowed addressing mode"),
            ("        bset #1,#2\n", "not an allowed addressing mode"),
            ("        move.w d0\n", "takes 2 operands"),
            ("        nop d0\n", "takes 0 operands"),
            ("        move.w ,d0\n", "empty operand"),
            ("        move.w 1(a0,d1.w*2),d0\n", "scale factors"),
            ("        movem.l d0,d1\n", "register list"),
            ("        movem.l d3-d1,-(sp)\n", "backwards"),
            ("        add.w d0,d1,d2\n", "takes 2 operands"),
            ("        add.w (a0),(a1)\n", "one operand must be a data register"),
            ("        cmp.w d0,(a0)\n", "must be a data register"),
            ("        and.w (a0),(a1)\n", "one operand must be a data register"),
            ("        abcd d0,-(a1)\n", "needs Dy,Dx"),
            ("        mulu.l d0,d1\n", "68020 form"),
            ("        move.w d0,$12345.w\n", "absolute short address"),
            ("        andi.w #1,ccr\n", "cannot have size .w"),
            ("        addi #1,sr\n", "cannot target"),
            ("        link a6,d0\n", "must be an immediate"),
            ("        exg d0,#1\n", "needs two registers"),
            ("        move ccr,d0\n", "68010"),
            ("        movec d0,vbr\n", "not a 68000 instruction"),
            ("        extb.l d0\n", "not a 68000 instruction"),
            ("        rtd #4\n", "not a 68000 instruction"),
            ("        dc.w\n", "comma-separated list"),
            ("        dc.b 1,,2\n", "comma-separated list"),
            ("        dc.b 300\n", "does not fit"),
            ("        dc.w 70000\n", "does not fit"),
            ("        ds.b -1\n", "negative reservation"),
            ("        dc.w 1\n        dc.b 1\n        dc.w 2\n", "odd address"),
            ("        dc.b 1\n        nop\n", "odd address"),
            ("        dc.z 1\n", "unknown size .z"),
            ("x equ 1\nx equ 2\n", "already defined"),
            ("x:\nx:\n", "already defined"),
            ("        moveq #undefined_symbol,d0\n", "undefined symbol 'undefined_symbol'"),
            ("        bra nowhere\n", "undefined symbol 'nowhere'"),
            ("        dc.l 1/0\n", "division by zero"),
            ("        dc.l (1+2\n", "missing ')'"),
            ("        dc.l 1+\n", "missing operand"),
            ("        dc.l 1 2\n", "unexpected"),
            ("        dc.l ''\n", "empty character constant"),
            ("        dc.l 'abcde'\n", "longer than 4"),
            ("        if 1\n        nop\n", "missing endif"),
            ("        endif\n", "endif without if"),
            ("        else\n", "else without if"),
            ("        endm\n", "endm without a matching macro"),
            ("m macro\n        nop\n", "no matching endm"),
            ("        rept 2\n        nop\n", "no matching endr"),
            ("        include \"no_such_file.i\"\n", "cannot find"),
            ("        incbin \"no_such_file.bin\"\n", "cannot find"),
            ("rts\n", "taken as a label"),
            ("        equ 3\n", "needs a name"),
            ("x set 1\nx equ 2\n", "re-assignable"),
            ("x equ 1\nx set 2\n", "cannot be re-assigned"),
            ("        align 0\n", "must be positive"),
            ("        $nop\n", "unknown instruction"),
            ("m macro\n        m\n        endm\n        m\n", "nested more than"),
        ])

    def test_recursive_include_is_caught(self):
        tmp = self.tmpdir()
        (tmp / "loop.i").write_text('        include "loop.i"\n')
        errors = diagnostics(Asm68k, '        include "loop.i"\n', name=str(tmp / "main.s"))
        self.assertIn("nested more than", "\n".join(errors))

    def test_error_inside_a_macro_names_the_call_site(self):
        errors = diagnostics(Asm68k, "m macro\n        moveq #999,d0\n        endm\n        org 0\n        m\n", name="x.s")
        self.assertIn("x.s:2: error", errors[0])
        self.assertIn("called from x.s:5", errors[0])

    def test_unsettled_symbols_are_reported(self):
        # `x` depends on whether `x` is defined: it never settles
        errors = diagnostics(Asm68k, "        org 0\n        if x\nx       equ 0\n        else\nx       equ 1\n        endif\n")
        self.assertTrue(errors)


class CommandLineTests(AsmTestCase):
    CPU = Asm68k

    def test_outputs_list_and_map_files(self):
        tmp = self.tmpdir()
        src = tmp / "t.s"
        src.write_text("        org $100\nstart:  moveq #1,d0\nVAL     equ 5\n        rts\n")
        code, err = run_cli(asm68k.main, [str(src), "-o", str(tmp / "t.bin"), "--list", str(tmp / "t.lst"),
                                          "--map", str(tmp / "t.map"), "--size", "8", "--fill", "0xFF", "-D", "X=2"])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual((tmp / "t.bin").read_bytes(), bytes.fromhex("70014E75FFFFFFFF"))
        self.assertIn("00000100  7001", (tmp / "t.lst").read_text())
        self.assertEqual((tmp / "t.map").read_text().splitlines(),
                         ["00000002 E X", "00000005 E VAL", "00000100 L start"])

    def test_default_output_name_and_exit_codes(self):
        tmp = self.tmpdir()
        src = tmp / "prog.s"
        src.write_text("        nop\n")
        self.assertEqual(run_cli(asm68k.main, [str(src)])[0], 0)
        self.assertEqual((tmp / "prog.bin").read_bytes(), b"\x4e\x71")
        src.write_text("        bogus\n")
        code, err = run_cli(asm68k.main, [str(src)])
        self.assertEqual(code, 1)
        self.assertIn("prog.s:1: error", err)
        self.assertEqual(run_cli(asm68k.main, [str(tmp / "missing.s")])[0], 1)
        self.assertNotEqual(run_cli(asm68k.main, [str(src), "--fill", "999"])[0], 0)

    def test_include_dir_option(self):
        tmp = self.tmpdir()
        (tmp / "inc").mkdir()
        (tmp / "inc" / "a.i").write_text("        nop\n")
        src = tmp / "m.s"
        src.write_text('        include "a.i"\n')
        self.assertEqual(run_cli(asm68k.main, [str(src), "-I", str(tmp / "inc")])[0], 0)
        self.assertEqual(run_cli(asm68k.main, [str(src)])[0], 1)

    def test_large_source_assembles_quickly(self):
        import time
        lines = ["        org $c00000"]
        for n in range(2000):
            lines += [f"l{n}:    move.w  d0,d1", "        add.l   #$1234,d2", f"        jmp     l{(n * 7) % 2000}",
                      "        movem.l d0-d3/a0-a2,-(sp)", f"        jsr     l{(n * 3) % 2000}", "        dbra    d0,*",
                      f"        bra     l{n}", f"        bne     l{n}"]
            lines += ["        lea     (a0,d1.w),a1"] * 4
        start = time.perf_counter()
        assemble(Asm68k, "\n".join(lines))
        self.assertLess(time.perf_counter() - start, 5.0)


if __name__ == "__main__":
    unittest.main()
