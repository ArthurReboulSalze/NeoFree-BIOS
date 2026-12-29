"""Compare two panel signatures (the reference's and ours) of one game.

    python tools/compare_signatures.py REFERENCE.json OURS.json [--tolerance 6]

Checks, in this order: (1) the sequence of slot entries (which slot, which request), the frames within the tolerance, identical entries in the same
frame counted once; when both signatures list the game's returns (SYSTEM_RETURN, `--returns`), the requests of those returns in order, and an entry
that follows one measured from it (spec/v5/40 §5, Q-044: when a play ends is the game's; what follows is ours); the first entry after a machine reset of the reference within the tolerance plus 30 frames, as
that moment is not the same from one run to the next (spec-v5.9, Q-042); (2) the cells read at each checkpoint
(credits, request and mode, start flag, player modes, system mode, timer, credit-need bytes, and with --wave3 signatures the cells of wave 3), every cell
exactly, except the calendar cells, which follow the host's clock and are compared by format (seven bytes of valid BCD), and the backup-RAM cells
$D00100-$D00108, of which only the bytes games read are compared ($D00100, $D00101, $D00108: spec/v3), and no cell at a checkpoint that falls between
a machine reset of the reference and its next slot entry (no game runs then: our design); (3) the machine resets after power-on, when
the reference lists them, the frames within the tolerance; (4) the number of non-blank fix tiles at the end within 25 %; (5) when the reference has a
"second_boot" (a second run on the same machine), the same checks on it.
Two signatures made with `--from-start` (spec/v5/50 §5) are compared the same way from the first entry of request 2 on, which both have at the same
place, but for the credit-need bytes $10FDB0-$10FDB1 (GAME_CYCLE below); what came before differs on purpose, so ours is held to its own rule instead (« the short start », spec/v5/50 §2): that entry at most
SHORT_START frames after request 0's return, on a boot without request 0 at the frame of a boot's first entry (LATER_BOOT; AFTER_RESTART from the reset when
the game restarted the machine in its request 0, §2b), and request 0 of a fresh machine at FIRST_BOOT; and the machine restarts before that entry on both sides or on none.
`--observed-start` leaves that rule out (a build with the reference's timing).
Prints each difference and exits 1 if there is one.
The pictures are not compared exactly here: the pixel and fix-map hashes of the reference move with the frame the title appears on; the games that have a
masked hash in spec/observations use it in their own tests."""
from __future__ import annotations
import argparse, json, sys

FORMAT_ONLY = {'calendar'}
AFTER_RESET = 30                                 # the first entry after a restart varies by as much (spec-v5.9, Q-042)
SHORT_START = 8                                  # frames from request 0's return to request 2 (spec/v5/50 §2)
# The first entry F of the ROM we ship (src/hw.inc, FRAME_FIRST_ENTRY): the same on every boot (spec/v5/50 §2a, spec-v5.15).
FIRST_BOOT = 300                                 # request 0 on a fresh machine
LATER_BOOT = 300                                 # the first entry of a used machine, and after a restart outside request 0 (counted from it)
AFTER_RESTART = 12                               # the first entry after a restart that the game made in its request 0, counted from it (§2b, spec-v5.39)
# $10FDB0-$10FDB1, the credits a game asks for: some games write them in a cycle of their own that began in request 0, and the short start changes how long
# ago that was (spec/v5/50 §5, Q-056): not compared from the start; the signatures from power-on compare them.
GAME_CYCLE = {'credit_dec'}
GAME_READ_BYTES = {'backup_100': (0, 1, 8)}      # no game of the panel reads the other bytes of $D00100-$D00108


def valid_bcd(data: str) -> bool:
    return len(data) % 2 == 0 and all(c in '0123456789' for c in data)


def merged(slots: list) -> list:
    """Identical slot entries in the same frame count once: the watch logs every read of a slot's first word, and a call may read it twice
    (strhoop: observations/probes-v3.md §25); the game cannot see it."""
    out = []
    for s in slots:
        if not out or list(s) != list(out[-1]):
            out.append(s)
    return out


def compare_run(reference: dict, ours: dict, names: dict, tolerance: int, label: str, picture: bool = True, skipped: frozenset = frozenset()) -> list[str]:
    problems = []
    ref_slots, our_slots = merged(reference['slots']), merged(ours.get('slots', []))
    if [s[1:] for s in ref_slots] != [s[1:] for s in our_slots]:
        problems.append(f'{label}slot entries differ: reference {[tuple(s[1:]) for s in ref_slots]} ours {[tuple(s[1:]) for s in our_slots]}')
    else:
        resets = reference.get('resets', [])
        ref_ret, our_ret = reference.get('returns'), ours.get('returns')
        relative = ref_ret is not None and our_ret is not None
        if relative and [r for _, r in ref_ret] != [r for _, r in our_ret]:
            problems.append(f'{label}the game\'s returns differ: reference {[tuple(x) for x in ref_ret]} ours {[tuple(x) for x in our_ret]}')
            relative = False
        for i, ((frame, name, request), (our_frame, _, _)) in enumerate(zip(ref_slots, our_slots)):
            first_after_reset = any(r < frame and not any(r < s[0] < frame for s in ref_slots[:i]) for r in resets)
            allowed = tolerance + (AFTER_RESET if first_after_reset else 0)
            ref_at, our_at = frame, our_frame
            if relative:                     # spec/v5/40 §5: an entry after a return of the game is measured from that return
                k = sum(1 for f, _ in ref_ret if f < frame)
                if k and k == sum(1 for f, _ in our_ret if f < our_frame):
                    ref_at, our_at = frame - ref_ret[k - 1][0], our_frame - our_ret[k - 1][0]
            if abs(ref_at - our_at) > allowed:
                since = ' after the game\'s return' if (ref_at, our_at) != (frame, our_frame) else ''
                problems.append(f'{label}{name} request {request}: frame {our_frame}, reference {frame}{since} (tolerance {allowed})')
    booting = [(r, min([s[0] for s in ref_slots if s[0] > r], default=10 ** 9)) for r in reference.get('resets', [])]
    for checkpoint, cells in reference['cells'].items():
        if any(start <= int(checkpoint) < end for start, end in booting):
            continue
        for address, data in cells.items():
            ours_data = ours.get('cells', {}).get(checkpoint, {}).get(address)
            name = names.get(address, address)
            if name in skipped:
                continue
            if name in FORMAT_ONLY:
                if ours_data is None or not valid_bcd(ours_data) or len(ours_data) != len(data):
                    problems.append(f'{label}frame {checkpoint}: {name} (${address}) is {ours_data}, not BCD like the reference\'s {data}')
            elif name in GAME_READ_BYTES:
                pick = lambda d: [d[2 * i:2 * i + 2] for i in GAME_READ_BYTES[name]] if d else None
                if pick(ours_data) != pick(data):
                    problems.append(f'{label}frame {checkpoint}: {name} (${address}) bytes {GAME_READ_BYTES[name]} are {pick(ours_data)}, reference {pick(data)}')
            elif ours_data != data:
                problems.append(f'{label}frame {checkpoint}: {name} (${address}) is {ours_data}, reference {data}')
    if 'resets' in reference:
        ref_resets, our_resets = reference['resets'], ours.get('resets', [])
        if len(ref_resets) != len(our_resets) or any(abs(a - b) > tolerance for a, b in zip(ref_resets, our_resets)):
            problems.append(f'{label}machine resets at frames {our_resets}, reference {ref_resets} (tolerance {tolerance})')
    if not picture:                       # the class « table » (spec/v5/20 §3): the picture is not compared
        return problems
    low, high = reference['nonblank_fix_tiles'] * 0.75, reference['nonblank_fix_tiles'] * 1.25
    if not low <= ours.get('nonblank_fix_tiles', -1) <= high:
        problems.append(f'{label}non-blank fix tiles at the end: {ours.get("nonblank_fix_tiles")}, reference {reference["nonblank_fix_tiles"]}')
    return problems


def check_same_restart(reference: dict, start: dict, label: str) -> list[str]:
    """A game restarts the machine by itself on both sides or on none (spec/v3/20 §4): before the start, ours is held to its own rule, which would let a restart of ours alone pass."""
    if (reference.get('reset') is None) == (start['reset'] is None):
        if (reference.get('return0') is None) == (start.get('return0') is None):
            return []
        return [f'{label}request 0 returns before the first entry of request 2 ' + ('with the reference only' if start.get('return0') is None else f'with ours only, at {start["return0"]}') + ' (spec/v3/20 §4)']
    return [f'{label}the machine restarts before the first entry of request 2 ' + ('with the reference only' if start['reset'] is None else f'with ours only, at {start["reset"]}') + ' (spec/v3/20 §4)']


def check_short_start(start: dict, tolerance: int, label: str) -> list[str]:
    """Our own rule for what comes before the first entry of request 2 (spec/v5/50 §2)."""
    entry, reset, returned, request0 = start['entry'], start['reset'], start['return0'], start.get('request0')
    if request0 is not None and abs(request0 - FIRST_BOOT) > tolerance:
        return [f'{label}request 0 at {request0}, expected {FIRST_BOOT} (tolerance {tolerance}, spec/v5/50 §2a)']
    if returned is not None and (reset is None or returned > reset):
        if entry - returned > SHORT_START:
            return [f'{label}request 2 at {entry}, {entry - returned} frames after request 0\'s return at {returned} (at most {SHORT_START}, spec/v5/50 §2)']
        return []
    restarted = reset is not None and returned is None and request0 is not None        # in a request 0 that never returned
    expected = (reset or 0) + (AFTER_RESTART if restarted else LATER_BOOT)
    if abs(entry - expected) > tolerance:
        when = 'after the game\'s own restart' if restarted else 'on a boot without request 0'
        return [f'{label}request 2 at {entry}, expected {expected} {when} (tolerance {tolerance}, spec/v5/50 §2)']
    return []


def compare(reference: dict, ours: dict, tolerance: int, picture: bool = True, short_start: bool = True) -> list[str]:
    names = reference['cell_names']
    if bool(reference.get('from_start')) != bool(ours.get('from_start')):
        return ['one signature is measured from the start (--from-start) and the other is not: not comparable']
    skipped = frozenset(GAME_CYCLE) if ours.get('from_start') else frozenset()
    problems = compare_run(reference, ours, names, tolerance, '', picture, skipped)
    if ours.get('from_start') and short_start:
        problems += check_same_restart(reference['start'], ours['start'], '') + check_short_start(ours['start'], tolerance, '')
        if 'second_boot' in ours:
            if 'second_boot' in reference:
                problems += check_same_restart(reference['second_boot']['start'], ours['second_boot']['start'], 'second boot: ')
            problems += check_short_start(ours['second_boot']['start'], tolerance, 'second boot: ')
    if 'second_boot' in reference:
        if 'second_boot' not in ours:
            problems.append('second boot: missing from ours (make it with panel_signature.py --wave3)')
        else:
            problems += compare_run(reference['second_boot'], ours['second_boot'], names, tolerance, 'second boot: ', picture, skipped)
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('reference')
    parser.add_argument('ours')
    parser.add_argument('--tolerance', type=int, default=6)
    parser.add_argument('--no-picture', action='store_true', help='do not compare the fix tiles at the end (the class « table », spec/v5/20 §3)')
    parser.add_argument('--observed-start', action='store_true', help='--from-start signatures: ours comes from a build with the reference\'s timing, do not check the short start (spec/v5/50 §4)')
    args = parser.parse_args()
    problems = compare(json.load(open(args.reference)), json.load(open(args.ours)), args.tolerance, not args.no_picture, not args.observed_start)
    for line in problems:
        print(line)
    print('same signature' if not problems else f'{len(problems)} difference(s)')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
