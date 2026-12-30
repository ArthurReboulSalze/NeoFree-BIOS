<p align="center"><a href="../../releases/latest"><img src="docs/pictures/opening.gif" alt="The opening of NeoFree BIOS: the sun rises and becomes the O of NEO" width="640"></a></p>

<h1 align="center">NeoFree BIOS</h1>

<p align="center"><b>A free system ROM (BIOS) for Neo Geo MVS arcade boards, written from scratch.</b><br>
Open source, under the MIT licence: use it, change it, share it, commercially too.</p>

<p align="center"><a href="../../releases/latest"><img src="docs/pictures/download.svg" alt="Download NeoFree BIOS" width="270"></a></p>

<p align="center"><a href="docs/INSTALLING.md">Installing</a> · <a href="docs/COMPATIBILITY.md">Compatibility</a> · <a href="docs/MENU.md">The menu</a> · <a href="docs/BUILDING.md">Building</a> · <a href="docs/HOW_IT_WAS_MADE.md">How it was made</a> · <a href="../../issues/new?template=report-a-game.yml">Report a game</a></p>

<p align="center"><a href="docs/COMPATIBILITY.md"><img src="docs/pictures/results.svg" alt="135 of 135 games play in Arcade mode: 68 behave the same as with the original system ROM, 67 play with the same calls at the same moments. 939 automatic tests pass, none fails. 134 of 134 games start on MAME's home console." width="860"></a></p>

It replaces the original system ROM: it starts the cartridge, handles coins and credits, saves scores and settings, and has its own menu.
It contains no code, font, table or picture from another system ROM; the bytes of one chip of the board and two short marks are
[explained below](#how-it-was-made).

**Version 0.3.2, early.** One zip for MAME and Geolith, for the arcade board and for the home console. Tested in MAME 0.289, and in Geolith with
our own test cartridges only; never on a real board or a real console. [What changed](../../releases).

## What it does

| Feature | What you get |
|:---|:---|
| **Arcade mode** | coins and credits, as on the board |
| **Home mode** | no coin: press Start |
| **Region** | Japan, USA or Europe |
| **Game settings** | changed from the menu, and saved |
| **Memory card** | games save on it and find their save again, in both modes |
| **Test screens** | controls, sound, colours, picture |
| **After power-off** | high scores and settings are kept |

| Main menu | Region and mode |
|:---:|:---:|
| ![Main menu](docs/pictures/main.png) | ![Region and mode](docs/pictures/region.png) |
| **Game settings** | **Input test** |
| ![Game settings](docs/pictures/settings.png) | ![Input test](docs/pictures/inputs.png) |

To open the menu, hold **Start and Up** of player 1 while the machine starts, or press the cabinet's test switch. The opening above lasts about five
seconds, and comes in several colours and tunes.

## Compatibility

| Where | Games | |
|:---|:---:|:---|
| **Arcade mode** | **135 of 135** | play |
| **Home mode, arcade board** | **127 of 135** | play; the eight others refuse an arcade board by themselves |
| **Home console, in MAME** | **134 of 134** | start |

In Arcade mode, each game was compared with the original system ROM over its start, its demo and the beginning of a play. 68 behave the same.
The 67 others make the same calls at the same moments, but they read tables that are our own: a fight or a ball may take another course.

Each game was then played for less than two minutes at a time, by a program that presses buttons: **none was played to its end.** The full list and
the method are in [Compatibility](docs/COMPATIBILITY.md).

<details>
<summary><b>The automatic tests in detail</b></summary>

| Automatic tests | |
|:---|---:|
| Passed | 939 |
| Failed | 0 |
| Skipped | 108 |
| **Total** | **1,047** |

Nearly all the skipped tests compare the same games in a second way, and are run on request. This is our whole suite. Its tests on real games need
recordings that we do not publish, so there are fewer to run here: see [Building it yourself](docs/BUILDING.md#the-tests).

</details>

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

One file of the set, `000-lo.lo`, is made by a program of ours, but its bytes are those of a chip of the board: the video chip needs exactly this table.

**Two short marks in it are there because the original has them.** The four letters `BACK`, at one place of the board's saved memory: two games,
Crossed Swords and 2020 Super Baseball, look for them there and leave your play when they are missing. And the mark that says a memory card is
formatted, so that a card can be read by both. [More about them](docs/HOW_IT_WAS_MADE.md#two-short-marks).

---

Neo Geo, MVS, AES and the names of the games belong to their owners. This project is not linked to SNK.
