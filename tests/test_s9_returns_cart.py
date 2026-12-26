"""Spec v5/40 §2-§3 on our own test cartridge: the sound commands, the cells and the entries after a return from requests 2 and 3, with no player's
game (the review of wave 5, docs/reviews/wave5.md, low). The games' own courses: tests/test_s9_returns.py.

The cartridge (`RETURN_TEST`, tests/cart/test_cart.s) returns from requests 2 and 3 after 40 vertical blanks; its NGH number is below our test numbers,
so our ROM follows its returns as a game's. With `OWN_EYECATCH_TEST` its header says $114 = 1; $114 = 0 is in tests/test_s10_short_start.py.
« R » is the frame of the return. Skipped when NEO_OPEN_BIOS_MAME is not set. MIT licence, see ../LICENSE."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from s2_util import MAME, NO_MAME, built_cart_variant, run_harness
from test_s7_services import CART, commands, peek_at, z80_events

USER, PLAYER_START, DEMO_END, COIN_SOUND = 0x122, 0x128, 0x12E, 0x134
CELLS = ('10FD80:2', '10FDAF:1', '10FEE1:1', '10FEC5:1', '10FDDA:2')


@unittest.skipUnless(MAME, NO_MAME)
class ReturnsOfOurCartridge(unittest.TestCase):
    maxDiff = None

    def play(self, frames: int, inputs: str = '', cells_at: int = 0,
             variant: str = 'EYECATCH_TEST+RETURN_TEST+OWN_EYECATCH_TEST') -> tuple[list, list, list, dict]:
        """(the slot calls, the returns, the core's commands to the Z80, the cells as they stand at the start of frame `cells_at`)."""
        out = Path(tempfile.mkdtemp(prefix='neo-open-bios-s9-cart-'))
        self.addCleanup(shutil.rmtree, out, True)
        extra = ('--z80log', '--returns') + (('--peek-at', ','.join(f'{cells_at}:{cell}' for cell in CELLS)) if cells_at else ())
        result = run_harness(out, CART, frames, inputs=inputs, watch='000122,000128,00012E,000134', extra=extra,
                             roms=built_cart_variant(variant))
        returns = [tuple(int(v, base) for v, base in zip(line.split(), (10, 16))) for line in (out / 'returns.txt').read_text().splitlines() if line]
        cells = {f'{address:06X}': data.hex(' ') for (_, address), data in peek_at(out).items()} if cells_at else {}
        return result['watch'], returns, commands(z80_events(out)), cells

    def test_a_demo_ends(self):
        """§3, $114 = 1: S3 in R + 2 ($01, $03), $03 again in R + 3, request 2 in R + 4."""
        calls, returns, sent, _ = self.play(395)
        self.assertEqual(returns, [(300, 0), (342, 2), (386, 2)])
        self.assertEqual(calls, [(300, USER, 0), (302, USER, 2), (346, USER, 2), (390, USER, 2)])
        self.assertEqual([c for c in sent if c[0] > 302], [(344, '01'), (344, '03'), (345, '03'), (388, '01'), (388, '03'), (389, '03')])

    def test_a_play_ends_with_a_credit_left(self):
        """§2: $03 in R + 1 with the cells of the entry, BIOS_TITLE_MODE cleared and the auto-start timer set again; request 3 in R + 2, then the
        DEMO_END of v5/60 §5 and request 3 again."""
        coin = '310:coin:6'
        calls, returns, sent, _ = self.play(380, coin)
        end = next(frame for frame, request in returns if request == 3)
        self.assertEqual([c for c in calls if c[0] > end], [(end + 2, USER, 3), (end + 12, DEMO_END, 3), (end + 14, USER, 3)], calls)
        self.assertEqual([c for c in sent if c[0] > end], [(end + 1, '03'), (end + 13, '03')])
        _, _, _, cells = self.play(end + 4, coin, cells_at=end + 2)
        self.assertEqual(cells, {'10FD80': '02 02', '10FDAF': '01', '10FEE1': '0a', '10FEC5': '00', '10FDDA': '30 3b'})

    def test_a_play_ends_with_no_credit(self):
        """§2: the Start at 330 takes the credit; $03 in R + 1, request 2 in R + 2, the timer not set."""
        inputs = '310:coin:6,330:start:6'
        calls, returns, sent, _ = self.play(380, inputs)
        self.assertIn(PLAYER_START, [slot for _, slot, _ in calls], calls)
        end = next(frame for frame, request in returns if request == 3)
        self.assertEqual([c for c in calls if c[0] > end], [(end + 2, USER, 2)], calls)
        self.assertEqual([c for c in sent if c[0] > end], [(end + 1, '03')])
        _, _, _, cells = self.play(end + 4, inputs, cells_at=end + 2)
        self.assertEqual(cells, {'10FD80': '02 02', '10FDAF': '01', '10FEE1': '0a', '10FEC5': '00', '10FDDA': '00 00'})


@unittest.skipUnless(MAME, NO_MAME)
class NoDemoEndLeftBehind(ReturnsOfOurCartridge):
    """No DEMO_END is left behind by a credit that is gone (v5/60 §5; the review of the whole ROM, finding 3): a coin in our frames before the entry
    ($114 = 0), the title holding BIOS_TITLE_MODE at 1, so that no DEMO_END comes before the play begins."""

    TITLE = 'EYECATCH_TEST+RETURN_TEST+OWN_CREDIT_TEST'
    test_a_demo_ends = test_a_play_ends_with_a_credit_left = test_a_play_ends_with_no_credit = None

    def test_a_credit_the_game_takes_itself(self):
        """The game refuses the Start and calls CREDIT_DOWN; its play ends with no credit: the demo runs to its own end, no DEMO_END in it."""
        calls, returns, _, _ = self.play(400, '297:coin:12,320:start:6', variant=self.TITLE)
        self.assertIn(PLAYER_START, [slot for _, slot, _ in calls], calls)
        end = next(frame for frame, request in returns if request == 3)
        self.assertEqual([c for c in calls if end < c[0] <= end + 50], [(end + 2, USER, 2), (end + 44, USER, 2)], calls)

    def test_the_play_is_not_cut(self):
        """The same, the game clearing BIOS_TITLE_MODE as its play begins: no DEMO_END while it is played."""
        calls, returns, _, _ = self.play(350, '297:coin:12,320:start:6', variant=self.TITLE + '+TITLE_OFF_TEST')
        self.assertIn(PLAYER_START, [slot for _, slot, _ in calls], calls)
        self.assertNotIn(DEMO_END, [slot for _, slot, _ in calls], calls)
        self.assertEqual(returns, [(300, 0), (342, 3)])

    def test_a_credit_gone_by_another_way(self):
        """The game writes the credits itself, without CREDIT_DOWN: the demo that follows is not cut."""
        calls, returns, _, _ = self.play(400, '297:coin:12,320:start:6', variant=self.TITLE + '+DIRECT_CREDIT_TEST')
        self.assertIn(PLAYER_START, [slot for _, slot, _ in calls], calls)
        end = next(frame for frame, request in returns if request == 3)
        self.assertEqual([c for c in calls if end < c[0] <= end + 50], [(end + 2, USER, 2), (end + 44, USER, 2)], calls)


if __name__ == '__main__':
    unittest.main()
