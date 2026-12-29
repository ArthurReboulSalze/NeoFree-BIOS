<p align="center"><img src="docs/logo/neofree-bios.svg" alt="NeoFree BIOS" width="360"></p>

# NeoFree BIOS

A free system ROM (BIOS) for Neo Geo MVS arcade boards, written from scratch. It replaces the original one: it starts the cartridge, handles
coins and credits, saves scores and settings, and has its own menu.

It contains no code, font, table or picture from another system ROM, and it is under the [MIT licence](LICENSE): anyone can use it, change it
and share it, commercially too. One file of the set, `000-lo.lo`, is made by a program of ours, but its bytes are those of a chip of the board: the
video chip needs exactly this table.

**Two short marks in it are there because the original has them.** The four letters `BACK`, at one place of the board's saved memory: two games,
Crossed Swords and 2020 Super Baseball, look for them there and leave your play when they are missing. And the mark that says a memory card is
formatted, so that a card can be read by both. [More about them](docs/HOW_IT_WAS_MADE.md#two-short-marks).

**[Download NeoFree BIOS](../../releases/latest)**: the compiled ROM, ready to use. The versions since 0.3.1, and what changed in each, are in [Releases](../../releases).

**Status: version 0.3.2, early.** Tested in MAME 0.289, and in Geolith with our own test cartridges only; never on a real board or a real console.

**New in 0.3.2:** one zip for MAME and Geolith, for the arcade board and for the home console; and Geolith's home console, which stopped with the versions before, now starts.

## Compatibility

135 games were tried in MAME, on NeoFree BIOS and on the original system ROM, and what each one does was compared.

| Result in Arcade mode | Games |
|---|---:|
| Same behaviour as with the original | 68 |
| Plays, but not identical to the original | 67 |

**All 135 games play in Arcade mode**, as far as they were played. The comparison covers the start, the demo and the beginning of a play. Then each
game was played twice more on both, by a program that presses buttons, for less than two minutes. **No game was played to its end.** The full list, the
method and its limits are in [Compatibility](docs/COMPATIBILITY.md).

## Tests

| Automatic tests | |
|---|---:|
| Passed | 939 |
| Failed | 0 |
| Skipped | 108 |
| **Total** | **1,047** |

Nearly all the skipped tests compare the same games in a second way, and are run on request. This is our whole suite. Its tests on real games need
recordings that we do not publish, so there are fewer to run here: see [Building it yourself](docs/BUILDING.md#the-tests).

## Features

- Arcade mode (coins and credits) and Home mode (no coin, press Start)
- Region: Japan, USA or Europe
- Settings of each game, changed from the menu and saved
- Memory card: games save on it and find their save again, in both modes
- Test screens: controls, sound, colours, picture
- High scores and settings kept after power-off
- An opening of about five seconds, with several colours and tunes

| | |
|---|---|
| ![Main menu](docs/pictures/main.png) | ![Input test](docs/pictures/inputs.png) |

To open the menu, hold **Start and Up** of player 1 while the machine starts, or press the cabinet's test switch. See [The menu](docs/MENU.md).

## Use it in MAME

1. Download `neofree-bios-0.3.2.zip` from the [latest release](../../releases/latest). Do not unpack it.
2. Put it in a new folder, for example `neofree`, and rename it `neogeo.zip`. Do not overwrite your own `neogeo.zip`.
3. Start a game with that folder first in the search path:

```
mame mslug -rompath "neofree;roms" -bios euro
```

MAME warns about wrong checksums: this is normal, the files are not the original ones. No game is included. More in
[Installing](docs/INSTALLING.md).

## Build it yourself

The source is here, and rebuilds these files byte for byte with Python alone:

```
python tools/build.py
```

See [Building it yourself](docs/BUILDING.md).

## Known limits

- Real boards, real consoles, flash cartridges and FPGA are untested.
- Eight games refuse Home mode on an arcade board; they play in Arcade mode.
- On a home console (tried in MAME, and in Geolith with our test cartridges) the games start and save on the memory card, but there is no opening and no menu.
- The menu opens only while the machine starts, not during a game.
- No free play, memory card manager or cheats yet.

**A game misbehaves?** [Report it](../../issues/new?template=report-a-game.yml): there are surely faults we have not met.

## How it was made

It is a clean-room work. One side runs the games in an emulator, with an original system ROM and with ours, notes what a game can see, and writes a
specification. The other side writes the code from that specification and from public hardware pages; it never sees the original. The specification,
the code and the reviews were written by AI agents (Claude). See [How it was made](docs/HOW_IT_WAS_MADE.md).

---

Neo Geo, MVS, AES and the names of the games belong to their owners. This project is not linked to SNK.
