"""The signature of one game's first 800 frames under the standard script, for the panel stages (spec/v2, spec/v3).

    python tools/panel_signature.py --roms ROMPATH --game NAME --out FILE.json [--mame PATH] [--bios euro] [--work DIR] [--wave3]

Runs `tools/mame_harness.py` once with the standard input script (coin at 600, coin at 640, Start at 700, six frames each), the watch of the four
cartridge slots, and reads the credit cell, the request and mode variables, the start flag and the player modes at fixed frames; it also reads the fix
map at the last frame. The signature is made only of game-side facts: slot entries with their request, the frames of machine resets after power-on
(a watchdog reset, a game that restarts the machine), variables at fixed frames, and the number of non-blank fix tiles (a picture hash of the fix map
is added for information: timing moves it). Frames count from power-on, across resets.

`--wave3` adds the cells of wave 3 (BIOS_SYSRET_STATUS, the backup-RAM cells games use, the calendar cells, compared by format only since they follow
the host's clock) and a **second boot** on the same machine (the battery-backed RAM and the settings of the first run kept), with the same script: its
slot entries and cells go under "second_boot".

`--from-start` (spec/v5/50 §5) measures from the **start** of the game's own demo: E, the first entry of USER with request 2. A run with no input finds E
(and, with `--wave3`, a second one on the same machine), then the script runs with every frame moved by E - 284 (284: that entry in nam1975, for which
the script was written), so the coin comes 316 frames after E whatever the system ROM did before. The slot entries from E on and the cells are written
with the same shift taken off, so two signatures compare frame by frame though the two system ROMs wait differently before E; "start" holds what came
before, unshifted: E, the last machine reset, the entry and the return of request 0.

The reference signature is made with the reference system ROM (`--roms` = the folder of the set and the folder of the player's BIOS archive);
ours with `build/mame;<NEO_OPEN_BIOS_ROMS>`. `tools/compare_signatures.py` compares two files."""
from __future__ import annotations
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = '600:coin:6,640:coin:6,700:start:6'
CHECKPOINTS = (300, 400, 500, 610, 650, 710, 800)
CELLS = (('credits', 0xD00034, 2), ('request_mode', 0x10FDAE, 2), ('start_flag', 0x10FDB4, 1), ('player_modes', 0x10FDB6, 4), ('system_mode', 0x10FD80, 2),
         ('timer', 0x10FDDA, 2), ('credit_dec', 0x10FDB0, 2))
CELLS_WAVE3 = (('sysret_status', 0x10FD81, 1), ('backup_58', 0xD00058, 1), ('backup_100', 0xD00100, 9), ('calendar', 0x10FDD2, 7))
SLOT_NAMES = {0x122: 'USER', 0x128: 'PLAYER_START', 0x12E: 'DEMO_END', 0x134: 'COIN_SOUND'}


START_ENTRY = 284                               # --from-start: the frame every start is brought to (nam1975's first request 2)
FIND_START = 1300                               # a run with no input, long enough for the reference's longest start (a restart, then its eye-catcher)


def shifted(script: str, origin: int) -> str:
    """The script with every frame moved by `origin`."""
    out = []
    for item in script.split(','):
        if item:
            frame, rest = item.split(':', 1)
            out.append(f'{int(frame) + origin}:{rest}')
    return ','.join(out)


def run(args, work: Path, cells, keep_home: bool, origin: int = 0, frames: int | None = None, script: str | None = None) -> tuple[list, dict, list, list]:
    script = args.script if script is None else script
    peeks = ','.join(f'{f + origin}:{a:X}:{n}' for f in CHECKPOINTS for _, a, n in cells)
    command = [sys.executable, '-B', str(HERE / 'mame_harness.py'), '--roms', args.roms, '--game', args.game, '--frames', str(frames or args.frames + origin),
               '--out', str(work), '--watch', '000122,000128,00012E,000134', '--peek-at', peeks, '--vram', '7000:1280', '--bios', args.bios]
    if script:
        command += ['--input', shifted(script, origin)]
    if args.returns or args.from_start:
        command += ['--returns']
    if args.mame:
        command += ['--mame', args.mame]
    if args.system:
        command += ['--system', args.system]
    env = dict(os.environ)
    if keep_home:
        env['HARNESS_KEEP_HOME'] = '1'
    else:
        env.pop('HARNESS_KEEP_HOME', None)
    (work / 'resets.txt').unlink(missing_ok=True)
    (work / 'returns.txt').unlink(missing_ok=True)
    if subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600, env=env).returncode == 3:
        raise SystemExit(f'{args.game}: the machine does not run {args.system}: MAME took another system ROM (the game\'s own archive?); no signature')
    slots = []
    for line in (work / 'watch.txt').read_text().split('\n'):
        if line.strip():
            frame, address, request = line.split()
            slots.append([int(frame), SLOT_NAMES[int(address, 16)], int(request, 16)])
    read = {}
    for line in (work / 'peekat.txt').read_text().split('\n'):
        if line.strip():
            frame, address, data = line.split()
            read.setdefault(int(frame), {})[f'{int(address, 16):06X}'] = data
    words = (work / 'vram.txt').read_text().split()[1:]
    resets = [int(x) for x in (work / 'resets.txt').read_text().split()] if (work / 'resets.txt').exists() else []
    return slots, {str(f): read.get(f + origin, {}) for f in CHECKPOINTS}, words, resets


def returns_of(work: Path) -> list:
    rf = work / 'returns.txt'
    return [[int(f), int(r, 16)] for f, r in (l.split() for l in rf.read_text().splitlines() if l.strip())] if rf.exists() else []


def start_of(slots: list, resets: list, returned: list) -> dict | None:
    """What came before the first entry of request 2, and its frame; None when the game never got there."""
    entry = next((f for f, name, request in slots if name == 'USER' and request == 2), None)
    if entry is None:
        return None
    return {'entry': entry, 'reset': max((r for r in resets if r < entry), default=None),
            'request0': next((f for f, name, request in slots if name == 'USER' and request == 0), None),
            'return0': next((f for f, request in returned if request == 0 and f <= entry), None)}


def from_start(args, work: Path, cells) -> dict | None:
    """The signature measured from the start (the module's text): one boot, or two with --wave3."""
    boots = 2 if args.wave3 else 1
    starts = []
    for boot in range(boots):
        slots, _, _, resets = run(args, work, (), keep_home=boot > 0, frames=FIND_START, script='')
        starts.append(start_of(slots, resets, returns_of(work)))
    if None in starts:
        print(f'{args.game}: no entry of request 2 in {FIND_START} frames without input')
        return None
    parts = []
    for boot, found in enumerate(starts):
        origin = found['entry'] - START_ENTRY
        slots, read, words, resets = run(args, work, cells, keep_home=boot > 0, origin=origin)
        start = start_of(slots, resets, returns_of(work))
        if start is None or start['entry'] != found['entry']:
            print(f'{args.game}: boot {boot + 1}: the start moved between two runs: {found} then {start}')
            return None
        parts.append({'start': start, 'slots': [[f - origin, name, request] for f, name, request in slots if f >= start['entry']],
                      'resets': [r - origin for r in resets if r >= start['entry']], 'cells': read,
                      'returns': [[f - origin, request] for f, request in returns_of(work) if f > start['entry']],
                      'nonblank_fix_tiles': sum(1 for w in words if w not in ('0020', '00FF', '0320'))})
    signature = {'game': args.game, 'script': args.script, 'from_start': True, **parts[0], 'cell_names': {f'{a:06X}': name for name, a, _ in cells}}
    if boots == 2:
        signature['second_boot'] = parts[1]
    return signature


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roms', required=True)
    parser.add_argument('--game', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--mame', default=os.environ.get('NEO_OPEN_BIOS_MAME', ''))
    parser.add_argument('--bios', default='euro')
    parser.add_argument('--work', default='')
    parser.add_argument('--system', default='', help='our system ROM (build/sp-s2.bin): refuse to make a signature when the machine runs another one (spec/v5/50 §5)')
    parser.add_argument('--frames', type=int, default=800)
    parser.add_argument('--returns', action='store_true', help='also record the game\'s returns (SYSTEM_RETURN, its request) as "returns"; compare_signatures then measures what follows each from it (spec/v5/40 §5)')
    parser.add_argument('--script', default=SCRIPT, help='the input script (mame_harness.py --input; empty: no input at all); the standard one by default (spec/v5/40 uses longer ones)')
    parser.add_argument('--from-start', action='store_true', help='measure from the first entry of request 2: the script and the checkpoints move with it (spec/v5/50 §5)')
    parser.add_argument('--wave3', action='store_true', help='the cells of wave 3 and a second boot on the same machine')
    args = parser.parse_args()
    work = Path(args.work or (Path(args.out).parent / f'_work-{args.game}'))
    cells = CELLS + (CELLS_WAVE3 if args.wave3 else ())
    if args.from_start:
        signature = from_start(args, work, cells)
        if signature is None:
            return 1
        Path(args.out).write_text(json.dumps(signature, indent=1), encoding='utf-8', newline='\n')
        print(f'{args.game}: from its start at {signature["start"]["entry"]}' + (f' and {signature["second_boot"]["start"]["entry"]}' if args.wave3 else '')
              + f': {len(signature["slots"])} slot entries, {signature["nonblank_fix_tiles"]} non-blank fix tiles')
        return 0
    slots, read, words, resets = run(args, work, cells, keep_home=False)
    signature = {'game': args.game, 'script': args.script, 'slots': slots, 'resets': resets, 'cells': read,
                 'cell_names': {f'{a:06X}': name for name, a, _ in cells},
                 'nonblank_fix_tiles': sum(1 for w in words if w not in ('0020', '00FF', '0320')),
                 'fixmap_hash_unmasked': hashlib.sha256(' '.join(words).encode()).hexdigest()[:16]}
    if args.returns:
        signature['returns'] = returns_of(work)
    if args.wave3:
        slots2, read2, words2, resets2 = run(args, work, cells, keep_home=True)
        signature['second_boot'] = {'slots': slots2, 'resets': resets2, 'cells': read2, 'nonblank_fix_tiles': sum(1 for w in words2 if w not in ('0020', '00FF', '0320'))}
    Path(args.out).write_text(json.dumps(signature, indent=1), encoding='utf-8', newline='\n')
    extra = f'; second boot: {len(signature["second_boot"]["slots"])} slot entries' if args.wave3 else ''
    print(f'{args.game}: {len(slots)} slot entries, {signature["nonblank_fix_tiles"]} non-blank fix tiles{extra}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
