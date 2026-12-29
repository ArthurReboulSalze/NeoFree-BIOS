"""Run a system ROM and a cartridge in MAME (a test oracle) and read back pictures and memory.

    python tools/mame_harness.py --roms DIR --game puzzledp --frames 300 --out OUTDIR [--snap 60,300] [--peek 100000:4] [--mame PATH]

DIR holds the files MAME loads, in folders named as MAME names its sets: `DIR/neogeo/` with the four system files (our own: sp-s2.sp1, sfix.sfix, sm1.sm1, 000-lo.lo),
and `DIR/<game>/` with the cartridge's files (for the test cartridge: see spec/v0/05-harness.md). MAME warns about checksums that are not the original ones and runs
anyway. The emulator needs no window and no sound. MAME's path comes from `--mame` or the environment variable NEO_OPEN_BIOS_MAME.
Writes OUTDIR/frame-NNNNNN.png for each requested frame, OUTDIR/peek.txt (one line per `--peek`: address and the bytes in hex) and OUTDIR/vram.txt
(one line per `--vram`: word address and the words in hex; this is how the fix map is checked: the video RAM is not in the 68000's address space)."""
from __future__ import annotations
import argparse, datetime, os, struct, subprocess, sys, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def write_png(path: Path, width: int, height: int, argb: bytes) -> None:
    """The emulator gives 32-bit pixels, blue first in memory; write them as an RGB PNG."""
    rows = []
    for y in range(height):
        line = argb[y * width * 4:(y + 1) * width * 4]
        rgb = bytearray(width * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = line[2::4], line[1::4], line[0::4]
        rows.append(b'\x00' + bytes(rgb))
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)) +
                     chunk(b'IDAT', zlib.compress(b''.join(rows), 6)) + chunk(b'IEND', b''))


def clock_setting(text: str) -> str:
    """--clock for harness.lua: a date as seconds after 1970, read as if in UTC, so that the PC's time zone changes nothing."""
    if text in ('host', 'none'):
        return '' if text == 'host' else text
    still = 'still:' if text.startswith('still:') else ''
    return still + str(int(datetime.datetime.fromisoformat(text[len(still):]).replace(tzinfo=datetime.timezone.utc).timestamp()))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roms', required=True)
    parser.add_argument('--game', required=True)
    parser.add_argument('--frames', type=int, default=300)
    parser.add_argument('--out', required=True)
    parser.add_argument('--snap', default='')
    parser.add_argument('--peek', default='', help='hex address:length, comma separated (the 68000 program space)')
    parser.add_argument('--vram', default='', help='hex word address:count, comma separated: video RAM words, read at the last frame (the fix map is at 7000)')
    parser.add_argument('--input', default='', help='frame:button:frames, comma separated; frame 0 = held from power-on (coin, coin2, start, start2, a, b, c, d, up, down, left, right, '
                        'p2a, p2b, p2c, p2d, p2up, p2down, p2left, p2right, select, select2, service, test)')
    parser.add_argument('--z80log', action='store_true', help='log the Z80 command bytes, replies, REG_SOUND writes (by class) and ROM switches in z80.txt')
    parser.add_argument('--entry-log', default='', help='hex address of a public jump-table entry: log each call with the --entry-cells (entries.txt)')
    parser.add_argument('--entry-cells', default='', help='hex address:bytes, comma separated, read at each call of --entry-log')
    parser.add_argument('--read-log', default='', help='hex address:bytes, comma separated: every read of those bytes by game code, with the value (entries.txt)')
    parser.add_argument('--write-log', default='', help='hex address:bytes, comma separated: every write to those bytes, with the class of the writer, r or g (entries.txt)')
    parser.add_argument('--log-from', type=int, default=0, help='the frame from which --entry-log and --read-log record')
    parser.add_argument('--returns', action='store_true', help='every jump of game code to SYSTEM_RETURN, "frame request" in OUT/returns.txt (spec/v5/40 §5)')
    parser.add_argument('--call-time', default='', help='hex public jump-table entries, comma separated: from --log-from on, each call with the microseconds it took (entry fetch to the read of its return address), in entries.txt (Q-044)')
    parser.add_argument('--callers', default='', help='hex public jump-table entries, comma separated: from --log-from on, each fetch of them with the class of whoever came there, g (the game) or r (the system ROM), in entries.txt (Q-055)')
    parser.add_argument('--wav', action='store_true', help='record the sound output in OUT/sound.wav (MAME -wavwrite: 16 bits, left and right, at MAME\'s sample rate, with no sound device) and the emulated time of each frame in OUT/frametimes.txt, in microseconds (Q-041)')
    parser.add_argument('--read-map', default='', help='hex START:END inclusive, comma separated: the bytes read there (from --log-from on) by game code (g) and by the system ROM (r), with the frame of the first read, in readmap.txt')
    parser.add_argument('--write-map', default='', help='hex START:END inclusive: the bytes written there by game code (g) and by the system ROM (r), in writemap.txt')
    parser.add_argument('--poke-at', default='', help='frame:hex address:hex byte, comma separated: write that byte at the end of that frame (an experiment)')
    parser.add_argument('--dips', default='', help='board DIP switches on from power-on, by number 1-8, comma separated (switch 1 = settings mode)')
    parser.add_argument('--peek-at', default='', help='frame:hex address:length, comma separated: memory read at those frames (peekat.txt)')
    parser.add_argument('--regs-at', default='', help='hex addresses of game code, comma separated: the registers each time the 68000 starts an instruction there (entries.txt; pointers into the system ROM written "rom")')
    parser.add_argument('--clock', default='host', help="the board's clock chip: host (MAME's own, from the PC's time), none (a dead chip: its data line at 0), a date YYYY-MM-DDTHH:MM:SS shown at power-on and running with the emulated time, or still:YYYY-MM-DDTHH:MM:SS, a clock that stands still. The log says which (harness.log)")
    parser.add_argument('--force-read', default='', help='hex address:mask:value, comma separated: every read of that byte returns those bits forced (380000:80:00 = a home board for bit 7 of REG_STATUS_B)')
    parser.add_argument('--watch', default='', help='hex 68000 addresses whose reads or fetches are logged with their frame (watch.txt)')
    parser.add_argument('--system', default='', help='a system ROM as the 68000 sees it (build/sp-s2.bin): check that the machine runs this one, else say so and exit 3 (some archives bring their own: irrmaze)')
    parser.add_argument('--bios', default='', help="MAME's -bios choice (default euro; asia with --console)")
    parser.add_argument('--console', action='store_true', help='the cartridge --game on MAME\'s home console (the machine aes and its list of cartridges): --roms then needs aes.zip and a folder "neogeo" with the cartridges; '
                        'no coin, no board switch; the buttons select and select2 besides the others')
    parser.add_argument('--trackball', default='', help='frame:x|y:value:step:frames, comma separated: a trackball read at $300000 in place of the joystick, on any cartridge (irrmaze: spec/v5/30): '
                        'the counter holds that value at that frame, then goes by step each frame, for that many frames; 255 before its first entry')
    parser.add_argument('--card', default='', help='a memory card in the slot: "blank" (2 KiB of zeros) or a file; the machine works on a copy, OUT/card.neo, which holds the card as the run left it; '
                        'a file of 4 to 16 KiB is held by the harness, the emulator having no card of that size')
    parser.add_argument('--overlay', default='', help='a file, one line per piece "hex address hex bytes": a program of ours put over the cartridge\'s in the emulator\'s memory (tools/check_card.py); OUT/overlay.txt says "done"')
    parser.add_argument('--mame', default=os.environ.get('NEO_OPEN_BIOS_MAME', ''))
    parser.add_argument('--timeout', type=int, default=300)
    args = parser.parse_args()
    if not args.mame:
        parser.error('give --mame or set NEO_OPEN_BIOS_MAME')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    home = out / '_home'
    if not os.environ.get('HARNESS_KEEP_HOME'):         # a fresh machine every run: the battery-backed RAM and the settings of an earlier run would change what a game does at boot
        import shutil
        shutil.rmtree(home, ignore_errors=True)
    home.mkdir(exist_ok=True)
    env = dict(os.environ, HARNESS_OUT=str(out), HARNESS_FRAMES=str(args.frames), HARNESS_SNAP_AT=args.snap, HARNESS_OVERLAY=str(Path(args.overlay).resolve()) if args.overlay else '', HARNESS_PEEK=args.peek, HARNESS_VRAM=args.vram, HARNESS_INPUT=args.input, HARNESS_TRACKBALL=args.trackball, HARNESS_DIPS=args.dips, HARNESS_Z80LOG='1' if args.z80log else '', HARNESS_ENTRYLOG=args.entry_log, HARNESS_ENTRYCELLS=args.entry_cells, HARNESS_READLOG=args.read_log, HARNESS_WRITELOG=args.write_log, HARNESS_LOGFROM=str(args.log_from), HARNESS_WRITEMAP=args.write_map, HARNESS_READMAP=args.read_map, HARNESS_POKEAT=args.poke_at, HARNESS_WATCH=args.watch, HARNESS_PEEKAT=args.peek_at, HARNESS_FORCE_READ=args.force_read, HARNESS_CLOCK=clock_setting(args.clock), HARNESS_REGS_AT=args.regs_at, HARNESS_WAV='1' if args.wav else '', HARNESS_CALL_TIME=args.call_time, HARNESS_CALLERS=args.callers, HARNESS_RETURNS='1' if args.returns else '', HARNESS_SYSTEM=str(Path(args.system).resolve()) if args.system else '')
    # each folder of the list on its own: resolving the whole list would turn a network folder (two backslashes, host, share) into a local one
    rompath = ';'.join(p if p.startswith('\\') else str(Path(p).resolve()) for p in args.roms.split(';') if p)
    machine = ['aes', args.game, '-hashpath', str(Path(args.mame).resolve().parent / 'hash')] if args.console else [args.game]
    command = [args.mame, *machine, '-rompath', rompath, '-video', 'none', '-sound', 'none', '-nothrottle',
               '-seconds_to_run', str(args.frames // 20 + 30), '-bios', args.bios or ('asia' if args.console else 'euro'), '-homepath', str(home), '-nvram_directory', str(home / 'nv'),
               '-cfg_directory', str(home / 'cfg'), '-snapshot_directory', str(home / 'snap'), '-skip_gameinfo', '-autoboot_script', str(HERE / 'lua' / 'harness.lua'), '-autoboot_delay', '0']
    if args.wav:
        command += ['-wavwrite', str(out / 'sound.wav')]
    if args.card:
        card = out / 'card.neo'
        card.write_bytes(bytes(2048) if args.card == 'blank' else Path(args.card).read_bytes())
        if card.stat().st_size > 2048:
            (out / 'slot.neo').write_bytes(bytes(2048))         # the emulator's own card only says « a card is there »
            env['HARNESS_BIG_CARD'] = str(card)
        command += ['-memcard', str(out / 'slot.neo' if card.stat().st_size > 2048 else card)]
    for name in ('system.txt', 'peek.txt', 'harness.log'):       # what says that the run was good must be this run's
        (out / name).unlink(missing_ok=True)
    flags = (0x08000000 | 0x00004000) if os.name == 'nt' else 0   # no console window, below normal priority
    for again in (True, True, False) if args.console else (False,):         # the home console that lost the cartridge's first word (Q-070): twice more at most, then the run goes on as it is
        (out / 'lost.txt').unlink(missing_ok=True)
        subprocess.run(command, env=dict(env, HARNESS_HEADER='1' if again else ''), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=args.timeout, creationflags=flags)
        if not (out / 'lost.txt').exists():
            break
        print("the console started without the first word of the cartridge's header: run again")
    for raw in sorted(out.glob('frame-*.raw')):
        data = raw.read_bytes()
        width, height = struct.unpack('<II', data[:8])
        write_png(raw.with_suffix('.png'), width, height, data[8:])
        if not os.environ.get('HARNESS_KEEP_RAW'): raw.unlink()
    log = out / 'harness.log'
    print(log.read_text() if log.exists() else 'no log: the emulator did not start')
    if args.system:
        found = (out / 'system.txt').read_text().strip() if (out / 'system.txt').exists() else 'not checked'
        if found != 'same':
            print(f'the system ROM of the machine is not {args.system} ({found})')
            return 3
    return 0 if (out / 'peek.txt').exists() else 1


if __name__ == '__main__':
    sys.exit(main())
