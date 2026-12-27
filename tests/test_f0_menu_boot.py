"""F0 (spec/features/01 §8): the menu module's table and a MENU_BOOT that, with no entry condition and no frame for the opening (D1 = 0),
returns the defaults at once (§3).

MIT licence, see ../LICENSE."""
from __future__ import annotations

import re
import struct
import unittest

from f_util import CART, FIRST_ENTRY, HELD, menu_symbol, roms_with, run
from s2_util import MAME, NO_MAME, ROOT, built

import build as build_tool

JMP_ABS_L, RTS = 0x4EF9, 0x4E75
BUFFER, AFTER, SR_AFTER, SP_BEFORE, MARK = 0x108010, 0x108020, 0x108060, 0x108066, 0x10806A
LINE = 768 / 12                                 # a picture line, in microseconds: 768 cycles of a 12 MHz processor
STACK_ALLOWED = 1024                            # what MENU_BOOT may use below the stack pointer it is given


class Table(unittest.TestCase):
    """§3: entries of JMP absolute.l at $C10000, an RTS behind every reserved one."""

    @classmethod
    def setUpClass(cls):
        cls.module = (built() / 'sp-s2.bin').read_bytes()[0x10000:]

    def word(self, offset: int) -> int:
        return struct.unpack_from('>H', self.module, offset)[0]

    def test_the_module_is_built_in_place_of_the_stub(self):
        self.assertEqual(build_tool.menu_source(), ROOT / 'src' / 'menu' / 'menu.s')

    def test_the_entries(self):
        targets = []
        for offset in range(0, 0x3C, 6):
            self.assertEqual(self.word(offset), JMP_ABS_L, f'entry ${offset:02X}')
            targets.append(struct.unpack_from('>I', self.module, offset + 2)[0])
        self.assertEqual(targets[0], menu_symbol('menu_boot'))
        self.assertEqual(targets[2], menu_symbol('card_screen'))
        self.assertGreaterEqual(targets[0], 0xC10040, 'the code starts after the table')
        for target in (targets[1], *targets[3:]):
            self.assertEqual(self.word(target - 0xC10000), RTS, 'a reserved entry returns')
        self.assertEqual(self.word(0x3C), RTS)


@unittest.skipUnless(MAME, NO_MAME)
class Defaults(unittest.TestCase):
    """§3 « Defaults » and the first of « MENU_BOOT's duties »: a cartridge calls MENU_BOOT with nothing pressed and records the result."""

    @classmethod
    def setUpClass(cls):
        cls.result, out = run('f0', CART, FIRST_ENTRY + 20, roms_with('f_probe'), watch='122',
                              peek='108010:16,108020:64,108060:16,10FD82:18',
                              extra=('--write-log', '100000:65536,D00000:65536', '--call-time', f'{menu_symbol("menu_boot"):X}', '--log-from', str(FIRST_ENTRY - 1)))
        lines = [line.split() for line in (out / 'entries.txt').read_text().splitlines()]
        cls.log = [line for line in lines if line[1] == 'W']
        cls.times = [int(line[3]) for line in lines if line[1] == 'T']

    def test_the_registers(self):
        d0, d1, d2, d3, d4 = struct.unpack_from('>5I', self.result['peek'][AFTER])
        self.assertEqual(d0 & 0xFF, 0, 'D0: the menu was not shown')
        self.assertEqual(d1, 0, 'D1: no vertical blank waited for')
        self.assertEqual(d2 & 0xFF, 2, 'D2: Europe')
        self.assertEqual(d3 & 0xFF, 0x80, 'D3: arcade, the board of the harness')
        self.assertEqual(d4 & 0xFF, 0, 'D4: nothing in the buffer')

    def test_the_stack_pointer_and_the_status_register(self):
        after = self.result['peek'][AFTER]
        block = self.result['peek'][SR_AFTER]
        self.assertEqual(after[60:64], block[SP_BEFORE - SR_AFTER:][:4])
        self.assertEqual(block[0], 0x27, 'supervisor, interrupts masked')

    def test_the_buffer_is_untouched(self):
        self.assertEqual(self.result['peek'][BUFFER], b'\x5A' * 16)

    def test_it_returns_at_once(self):
        """Less than two picture lines, from the first instruction behind the table to the return. The time itself: the line counter goes by one
        or by two for the same length, according to where in a line the call falls."""
        self.assertEqual(len(self.times), 1, "the cartridge's call")
        self.assertGreater(self.times[0], 0)
        self.assertLess(self.times[0], 2 * LINE)

    def test_it_writes_nothing_but_its_stack(self):
        """Between the cartridge's two marks, the system ROM writes no work RAM outside the KiB below its stack, and no backup RAM."""
        marks = [i for i, (_, _, _, address, _) in enumerate(self.log) if int(address, 16) == MARK]
        self.assertEqual(len(marks), 2)
        stack = int.from_bytes(self.result['peek'][SR_AFTER][SP_BEFORE - SR_AFTER:][:4], 'big')
        during = [int(line[3], 16) for line in self.log[marks[0] + 1:marks[1]]]
        self.assertTrue(during, 'the log sees the call: its return addresses')
        self.assertEqual([hex(a) for a in during if not stack - STACK_ALLOWED <= a < stack], [])

    def test_the_boot_is_unchanged(self):
        """The core's own call at boot: request 0 at its frame, the arcade flag and Europe, as with the stub."""
        self.assertEqual(self.result['watch'][0], (FIRST_ENTRY, 0x122, 0))
        self.assertEqual(self.result['peek'][0x10FD82][:2], b'\x80\x02')



class TheKindOfMachine(unittest.TestCase):
    """spec/v5/80 §4: the core says which kind it is in D2; the module does not look at the board's bit."""

    def test_the_bit_is_asked_nowhere(self):
        """T-F-kind: every line of the sources that reads REG_STATUS_B, or the copy the input test keeps of it, is one of these: a Start, a Select, or the card."""
        known = {
            'btst    #START_P1,REG_STATUS_B',           # entry.s
            'btst    d1,REG_STATUS_B',                  # input.s, d1 = START_P1 or START_P2
            'move.b  REG_STATUS_B,d0',                  # inputs.s: the copy, for the input test
            'and.b   V_INPUTS+R_STATUS_B(a5),d3',       # its card, by CARD_BITS
            'btst    #CARD_LOCKED,V_INPUTS+R_STATUS_B(a5)',
            'dc.b    R_STATUS_B,\\4,\\2+10,INPUTS_Y+2,\\3,\'Start\',0',
            "dc.b    R_STATUS_B,SELECT_P1,PLAYER_1_X+10,INPUTS_Y+3,1,'Select',0",
            "dc.b    R_STATUS_B,SELECT_P2,PLAYER_2_X+10,INPUTS_Y+3,2,'Select',0",
        }
        found, bits = set(), {}
        for path in sorted((ROOT / 'src' / 'menu').glob('*.[si]*')):
            for line in path.read_text(encoding='utf-8').splitlines():
                code = line.partition(';')[0].strip()
                self.assertNotRegex(code.lower(), r'\$380000(?!$)|\$380001', path.name)
                name = re.match(r'(START_P1|START_P2|SELECT_P1|SELECT_P2|CARD_BITS|CARD_LOCKED)\s+equ\s+(\S+)', code)
                if name:
                    bits[name[1]] = name[2]
                elif 'STATUS_B' in code and not re.match(r'R(EG)?_STATUS_B\s+equ', code):
                    found.add(re.sub(r'^[\w.]+:\s*', '', code))
        self.assertEqual(found, known)
        self.assertEqual(bits, {'START_P1': '0', 'START_P2': '2', 'SELECT_P1': '1', 'SELECT_P2': '3', 'CARD_BITS': '$30', 'CARD_LOCKED': '6'}, 'none is bit 7')

    @unittest.skipUnless(MAME, NO_MAME)
    def test_what_it_returns(self):
        """For each kind, whatever the board's bit says: D0 the picture was used, D1 the frames, D2 the region, D3 the mode, D4 the settings."""
        keys = f'{FIRST_ENTRY - 2}:start:60,{FIRST_ENTRY - 2}:up:60'
        for name, defines, options, wanted in (
                ('arcade', (), {'extra': HELD}, (0, 0, 2, 0x80, 0)),
                ('held', ('KIND_HELD',), {}, (0, 0, 2, 0, 0)),
                ('held, with an opening', ('KIND_HELD', 'BUDGET_SHORT'), {}, (1, 40, 2, 0, 0)),
                ('console, everything held', ('KIND_CONSOLE', 'BUDGET_LONG'), {'inputs': keys}, (0, 0, 2, 0, 0))):
            with self.subTest(name):
                result, _ = run('kind', CART, FIRST_ENTRY + 60, roms_with('f_probe', *defines), peek='108020:64,108060:16,100000:32768', **options)
                d0, d1, d2, d3, d4 = struct.unpack_from('>5I', result['peek'][AFTER])
                self.assertEqual((d0 & 0xFF, d1, d2 & 0xFF, d3 & 0xFF, d4 & 0xFF), wanted)
                block = result['peek'][SR_AFTER]
                self.assertEqual(result['peek'][AFTER][60:64], block[SP_BEFORE - SR_AFTER:][:4], 'the stack pointer')
                self.assertFalse(any(result['peek'][0x100000]), 'the work RAM')

    @unittest.skipUnless(MAME, NO_MAME)
    def test_after_a_games_restart(self):
        """§3, `spec-features-v1.20`: D3 = 1: no frame, no menu and no opening, whatever is held and whatever D1 says; not a byte of backup RAM."""
        # DIP switch 1 opens the menu at power-on; A starts the game; then the test switch, Start and Up are held during the cartridge's own call
        held = '60:a:3,' + ','.join(f'{FIRST_ENTRY - 2}:{name}:60' for name in ('test', 'start', 'up'))
        for name, defines, options, wanted in (
                ('restarted', ('AFTER_RESTART', 'BUDGET_LONG'), {'inputs': held, 'dips': ('--dips', '1')}, (0, 0, 2, 0x80, 0)),
                ('restarted, Home held', ('AFTER_RESTART', 'BUDGET_LONG', 'KIND_HELD'), {'inputs': held, 'dips': ('--dips', '1')}, (0, 0, 2, 0, 0)),
                ('not restarted', ('NO_RESTART', 'BUDGET_SHORT'), {}, (1, 40, 2, 0x80, 0))):
            with self.subTest(name):
                log = (*options.pop('dips', ()), '--write-log', f'{MARK:X}:1,D00000:65536', '--log-from', str(FIRST_ENTRY - 1))
                result, out = run('restarted', CART, FIRST_ENTRY + 80, roms_with('f_probe', *defines), peek='108020:64', extra=log, **options)
                d0, d1, d2, d3, d4 = struct.unpack_from('>5I', result['peek'][AFTER])
                self.assertEqual((d0 & 0xFF, d1, d2 & 0xFF, d3 & 0xFF, d4 & 0xFF), wanted)
                written = [int(line.split()[3], 16) for line in (out / 'entries.txt').read_text().splitlines()]
                first, last = (at for at, address in enumerate(written) if address == MARK)
                self.assertEqual(last - first > 1, wanted[0] == 1, 'backup RAM: the draw of an opening, and nothing without one')


if __name__ == '__main__':
    unittest.main()
