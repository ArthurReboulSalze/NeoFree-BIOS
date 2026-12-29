# Installing NeoFree BIOS

Download `neofree-bios-0.3.1.zip` from the [latest release](../../../releases/latest). The same file is in [`rom/`](../rom/neofree-bios-0.3.1.zip).

The zip holds the files of an arcade (MVS) system set, under the names emulators use:

| File | What it is |
|---|---|
| `sp-s2.sp1` | the system ROM itself (128 KB) |
| `sfix.sfix` | its letters, its logo and its openings |
| `sm1.sm1` | its sound program, with the seven tunes |
| `000-lo.lo` | the sprite scaling table (the same bytes as the board's own chip) |

Keep your own system files: put NeoFree BIOS in a folder of its own, never over them.

## MAME

Tried with MAME 0.289.

1. Copy `neofree-bios-0.3.1.zip`, without unpacking it, into a new folder as `neogeo.zip`.
2. Give that folder first, then the folder of your games:

```
mame mslug -rompath "neofree;roms" -bios euro
```

`-bios euro` chooses the file `sp-s2.sp1`, the only one in this set. The region is chosen in NeoFree BIOS's own menu.

MAME warns about wrong checksums at each start. It compares the files with the original ones; ours are different on purpose, all but `000-lo.lo`.

### Two special cases

`neofree-bios-0.3.1-extras.zip`, in the [same release](../../../releases/latest), holds two folders. Unpack it in the same `neofree` folder: they go beside `neogeo.zip`.

- **`irrmaze`, for The Irritating Maze.** That game brings a system ROM of its own inside its archive, and MAME uses it instead of NeoFree BIOS. With this folder
  first in the search path, MAME takes ours. The trackball works.
- **`aes`, for MAME's home console.** NeoFree BIOS then takes the place of the console's own ROM. The game starts at once, in Europe, in Home mode; there is
  no opening and no menu, and scores are kept on a memory card only, as on the console.

```
mame aes mslug -rompath "neofree;roms" -bios asia
```

  The games are then those of MAME's cartridge list for this console, in a folder `neogeo` of your games.

## Coming from an earlier version

Replace the old zip with the new one. The menu's choices are kept. From version 0.1, the games on your board may start once more as if it were their
first time.

## Other emulators, FPGA, real boards

Not tried yet. An emulator that refuses files with another checksum will refuse this set. On a board, `sp-s2.sp1` is in the byte order emulators
use: check what your programmer or your flash cartridge expects before writing it.

## Your scores and settings

The region, the mode, the settings of each game, and what the last two games saved, high scores included, are kept in the board's saved memory. In an emulator, they are in its own save folder, and
are separate from those of the original system ROM only if you give the emulator another folder (MAME: `-nvram_directory`).

With a memory card in the slot, the games that know how to use one save on it, in Arcade and in Home mode. The card is in the same form as the original's: in the emulator, five
games found on ours what they had saved with the original, and the other way round.

## For those who write an emulator

A program that runs this ROM on an arcade board can choose Home mode for its player, in place of the menu. The eight games that refuse Home mode on an arcade
board play then.

1. **Look for the mark** at `$C00600` (`$600` in the ROM, in the 68000's byte order; the two bytes of each word are swapped in `sp-s2.sp1`): the seven
   letters `NeoFree` and a zero, then two words, the ROM's number and what it supports. **Bit 0 of the second word** says that this can be done. Without the
   mark or the bit, change nothing.
2. **Show bit 7 of `$380000` as 0** from the first instruction on, for the whole session, as a home console does; everything else stays an arcade board. For Arcade, show it as 1.
3. To change the mode, restart the machine.

The mode the game was told is at `$10FD82` once the game has started: `$00` Home, `$80` Arcade. The place and the form of the mark will not change.

## Check the file

The SHA-256 of each zip and of each file is in [`rom/SHA256SUMS`](../rom/SHA256SUMS).
