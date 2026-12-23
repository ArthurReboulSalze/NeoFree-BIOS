<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo/neofree-bios-dark-page.svg">
    <img src="docs/logo/neofree-bios-light-page.svg" alt="NeoFree BIOS" width="420">
  </picture>
</p>

<p align="center"><b>A free system ROM for Neo Geo arcade boards, written from scratch.</b></p>

NeoFree BIOS starts your cartridge, takes the coins, keeps the scores and settings, and gives you a menu to change the region, the game's
settings and to test the machine. It holds no code, font, table or picture from another system ROM.

It is free under the [MIT licence](LICENSE): use it, share it, change it, sell it with your board. You do not need to own any particular
hardware, and there is nobody to ask.

<p align="center"><img src="docs/pictures/opening.gif" alt="The opening: a sun rises, the letters come out of it" width="480"></p>

> **Version 0.1, an early version.** It has been tried in emulators only, never on a real board yet.

## Download

[`rom/neofree-bios-0.1.zip`](rom/neofree-bios-0.1.zip) (36 KB). It holds the four files an emulator looks for, and the licence. No game is in it.

## Start it in MAME

1. Make a new folder, for example `neofree`, and copy the zip into it under the name `neogeo.zip`.
   **Do not put it over your own `neogeo.zip`.**
2. Start a game with that folder first in the search path:

```
mame mslug -rompath "neofree;roms" -bios euro
```

MAME says that the checksums are wrong: that is normal, since these are not the original files. The game then starts.

More in [Installing](docs/INSTALLING.md).

## Open the menu

Hold **Start and Up** of player 1 while the machine starts (in MAME: `1` and the up arrow), or the cabinet's **test switch**.

| | |
|---|---|
| ![Main menu](docs/pictures/main.png) | ![Region and mode](docs/pictures/region.png) |
| ![Game settings](docs/pictures/settings.png) | ![Input test](docs/pictures/inputs.png) |

Every screen is described in [The menu](docs/MENU.md). The game in these pictures, Pixel Harbour, is our own test cartridge.

## Does my game work?

135 games were tried in MAME: 132 start, take a coin and play. One does not (Crossed Swords), and two could not be started in MAME even with the
original system ROM. The list, and what was really checked, is in [Compatibility](docs/COMPATIBILITY.md).

## What is missing

- The menu cannot be opened during a game, only while the machine starts.
- Home consoles (AES): only arcade boards are supported today.
- A memory card manager, cheats and a jukebox are planned.
- After the opening, some games leave a few seconds of black where the original system ROM shows its maker's logo.
- Real boards, flash cartridges and FPGA have not been tried.

## How it was made

From public hardware documentation and from watching what games ask of the system ROM, with a wall between those who watch and those who write.
See [How it was made](docs/HOW_IT_WAS_MADE.md).

## Names

Neo Geo, MVS, AES and the names of the games belong to their owners. They are used here only to say what this ROM works with. This project is not
linked to SNK.
