<p align="center"><img src="docs/logo/neofree-bios.svg" alt="NeoFree BIOS" width="360"></p>

# NeoFree BIOS

A free system ROM (BIOS) for Neo Geo MVS arcade boards, written from scratch. It replaces the original one: it starts the cartridge, handles
coins and credits, saves scores and settings, and has its own menu.

It contains no code, font, table or picture from another system ROM, and it is under the [MIT licence](LICENSE): anyone can use it, change it
and share it, commercially too.

**Status: version 0.2, early.** Tested in MAME 0.289 only, never on a real board.

## Compatibility

135 games were tried in MAME, on NeoFree BIOS and on the original system ROM, and what each one does was compared.

| Result in Arcade mode | Games |
|---|---:|
| Same behaviour as with the original | 65 |
| Plays, same course but not identical to the original | 67 |
| Plays in Home mode only (Crossed Swords) | 1 |
| Not tested: does not start in MAME with the original either | 2 |

**132 of the 133 games that could be tested play in Arcade mode.** The comparison covers the start, the demo and the beginning of a play; no
game was played to its end. The 67 differ because the ROM uses lookup tables of its own instead of copying the original's. The full list and the method are in [Compatibility](docs/COMPATIBILITY.md).

## Tests

| Automatic tests | |
|---|---:|
| Passed | 747 |
| Failed | 0 |
| Skipped | 108 |
| **Total** | **855** |

Nearly all the skipped tests compare the same games in a second way, and are run on request.

## Features

- Arcade mode (coins and credits) and Home mode (no coin, press Start)
- Region: Japan, USA or Europe
- Settings of each game, changed from the menu and saved
- Test screens: controls, sound, colours, picture
- High scores and settings kept after power-off
- An opening of about five seconds, with several colours and tunes

| | |
|---|---|
| ![Main menu](docs/pictures/main.png) | ![Input test](docs/pictures/inputs.png) |

To open the menu, hold **Start and Up** of player 1 while the machine starts, or press the cabinet's test switch. See [The menu](docs/MENU.md).

## Use it in MAME

1. Copy [`rom/neofree-bios-0.2.zip`](rom/neofree-bios-0.2.zip) into a new folder, for example `neofree`, and rename it `neogeo.zip`. Do not
   overwrite your own `neogeo.zip`.
2. Start a game with that folder first in the search path:

```
mame mslug -rompath "neofree;roms" -bios euro
```

MAME warns about wrong checksums: this is normal, the files are not the original ones. No game is included. More in
[Installing](docs/INSTALLING.md).

## Known limits

- Real boards, flash cartridges and FPGA are untested.
- Home consoles (AES) are not supported yet.
- Eight games refuse Home mode on an arcade board; they play in Arcade mode.
- The Irritating Maze: the trackball and button A do not work properly yet.
- The menu opens only while the machine starts, not during a game.
- No free play, memory card manager or cheats yet.

## How it was made

It is a clean-room work: one side observes what games ask of the system ROM and writes a specification, the other writes the code from that
specification alone. The specification, the code and the reviews were written by AI agents (Claude). See [How it was made](docs/HOW_IT_WAS_MADE.md).

---

Neo Geo, MVS, AES and the names of the games belong to their owners. This project is not linked to SNK.
