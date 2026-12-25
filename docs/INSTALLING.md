# Installing NeoFree BIOS

The zip holds the files of an arcade (MVS) system set, under the names emulators use:

| File | What it is |
|---|---|
| `sp-s2.sp1` | the system ROM itself (128 KB) |
| `sfix.sfix` | its letters, its logo and its openings |
| `sm1.sm1` | its sound program, with the seven tunes |
| `000-lo.lo` | the sprite scaling table |

Keep your own system files: put NeoFree BIOS in a folder of its own, never over them.

## MAME

Tried with MAME 0.289.

1. Copy `neofree-bios-0.2.zip` into a new folder as `neogeo.zip`.
2. Give that folder first, then the folder of your games:

```
mame mslug -rompath "neofree;roms" -bios euro
```

`-bios euro` chooses the file `sp-s2.sp1`, the only one in this set. The region is chosen in NeoFree BIOS's own menu.

MAME warns about wrong checksums at each start. It compares the files with the original ones, and these are different on purpose.

**The Irritating Maze** brings a system ROM of its own inside its archive, and MAME uses that one instead of NeoFree BIOS.

## Coming from version 0.1

Replace the old zip with the new one. The menu's choices are kept. The games on your board may start once more as if it were their first time.

## Other emulators, FPGA, real boards

Not tried yet. An emulator that refuses files with another checksum will refuse this set. On a board, `sp-s2.sp1` is in the byte order emulators
use: check what your programmer or your flash cartridge expects before writing it.

## Your scores and settings

The region, the mode, the settings of each game, and what the last two games saved, high scores included, are kept in the board's saved memory. In an emulator, they are in its own save folder, and
are separate from those of the original system ROM only if you give the emulator another folder (MAME: `-nvram_directory`).

## Check the file

The SHA-256 of the zip and of each file is in [`rom/SHA256SUMS`](../rom/SHA256SUMS).
