# Compatibility

135 games were tried in MAME 0.289, on NeoFree BIOS and on the original system ROM. The Arcade mode results are those of this version, on 29 December 2026.

## Arcade mode

| Result | Games | What it means |
|---|---|---|
| **same** | 68 | the game asks the same things, within a tenth of a second, as with the original system ROM, over the first nine seconds or so of its demo and play |
| **plays** | 67 | the same calls at the same moments, but the picture is not compared: these games read tables that are our own (see [How it was made](HOW_IT_WAS_MADE.md)). A fight or a ball may take another course than with the original |

## Home mode

- **On an arcade board**, with no coin: 133 games were started twice each, and compared with the original home console.
  **Eight games refuse it** with a red warning of their own, because the board is an arcade one and a ROM cannot change that: Matrimelee, Metal Slug 4,
  Metal Slug 5, Nightmare in the Dark, Rage of the Dragons, Sengoku 3, The King of Fighters 2000 and Zupapa!. They play in Arcade mode. An emulator can lift this:
  [how](INSTALLING.md#for-those-who-write-an-emulator).
- **On MAME's home console**, NeoFree BIOS in place of the console's own ROM: the 134 games of its list we could try start, the eight above included.

## Good to know

- **Crossed Swords and 2020 Super Baseball** play since version 0.3. Before it, Crossed Swords did not start a play in Arcade mode; 2020 Super Baseball stopped at a pitch, or
  left the match when a pitch hit the batter. **Baseball Stars 2** stopped at a pitch too.
- **The Irritating Maze**: its trackball works since version 0.3. In MAME it needs [a second copy of the zip](INSTALLING.md#two-special-cases).
- **26 games restart the machine by themselves in Arcade mode, the first time only.** They write their settings, then restart; they do it with the original system ROM too.
  Since version 0.3.1 the opening is seen once: after the restart the game comes at once.
- **The memory card**: 75 games asked for it in their first two minutes. Six were followed all the way, saving and finding their save again, on ours and on the original.

## What was checked, and what was not

- **The start.** In Arcade mode, each game was started twice, given two coins and Start, and compared with the original system ROM.
- **A longer play.** Each game was then played by a program that presses buttons, for about a hundred seconds, and the pictures were looked at. Two more plays of each, on ours and on the
  original with the same presses, looked for a game that leaves its play on ours only: that is how the fault of 2020 Super Baseball was found.
- **What this does not show**: anything later than two minutes into a play, two players at once, Arcade mode set to the USA or Japan over a long play, the sound.
- **No game was played to its end**, and none was tried on a real board. A fault that needs a rare moment can still be there.
  If a game misbehaves, [tell us](../../../issues/new?template=report-a-game.yml).

## The list

| Game | MAME name | Arcade mode | Home mode |
|---|---|---|---|
| 2020 Super Baseball | `2020bb` | plays | plays |
| 3 Count Bout | `3countb` | plays | plays |
| Aero Fighters 2 | `sonicwi2` | same | plays |
| Aero Fighters 3 | `sonicwi3` | same | plays |
| Aggressors of Dark Kombat | `aodk` | same | plays |
| Alpha Mission II | `alpham2` | plays | plays |
| Andro Dunos | `androdun` | same | plays |
| Art of Fighting | `aof` | plays | plays |
| Art of Fighting 2 | `aof2` | plays | plays |
| Art of Fighting 3 - The Path of the Warrior | `aof3` | plays | plays |
| Bang Bead | `bangbead` | same | plays |
| Baseball Stars 2 | `bstars2` | plays | plays |
| Baseball Stars Professional | `bstars` | same | plays |
| Blazing Star | `blazstar` | same | plays |
| Blue's Journey | `bjourney` | same | plays |
| Breakers Revenge | `breakrev` | same | plays |
| Burning Fight | `burningf` | plays | plays |
| Captain Tomaday | `ctomaday` | same | plays |
| Crossed Swords | `crsword` | same | plays |
| Cyber-Lip | `cyberlip` | same | plays |
| Double Dragon (Neo-Geo) | `doubledr` | same | plays |
| Eight Man | `eightman` | plays | plays |
| Far East of Eden - Kabuki Klash | `kabukikl` | plays | plays |
| Fatal Fury - King of Fighters | `fatfury1` | plays | plays |
| Fatal Fury 2 | `fatfury2` | plays | plays |
| Fatal Fury 3 - Road to the Final Victory | `fatfury3` | plays | plays |
| Fatal Fury Special | `fatfursp` | plays | plays |
| Fight Fever | `fightfev` | same | plays |
| Flip Shot | `flipshot` | same | plays |
| Football Frenzy | `fbfrenzy` | plays | plays |
| Galaxy Fight - Universal Warriors | `galaxyfg` | same | plays |
| Ganryu | `ganryu` | same | plays |
| Garou - Mark of the Wolves | `garou` | plays | plays |
| Ghost Pilots | `gpilots` | same | plays |
| Ghostlop (prototype) | `ghostlop` | same | plays |
| Goal! Goal! Goal! | `goalx3` | same | plays |
| Gururin | `gururin` | same | plays |
| Karnov's Revenge | `karnovr` | same | plays |
| King of the Monsters | `kotm` | plays | plays |
| King of the Monsters 2 - The Next Thing | `kotm2` | plays | plays |
| Kizuna Encounter - Super Tag Battle | `kizuna` | plays | plays |
| Last Resort | `lresort` | plays | plays |
| League Bowling | `lbowling` | plays | plays |
| Legend of Success Joe | `legendos` | same | plays |
| Magical Drop II | `magdrop2` | same | plays |
| Magical Drop III | `magdrop3` | same | plays |
| Magician Lord | `maglord` | same | plays |
| Matrimelee | `matrim` | same | refuses on a board alone |
| Metal Slug - Super Vehicle-001 | `mslug` | same | plays |
| Metal Slug 2 - Super Vehicle-001/II | `mslug2` | same | plays |
| Metal Slug 3 | `mslug3` | same | plays |
| Metal Slug 4 | `mslug4` | same | refuses on a board alone |
| Metal Slug 5 | `mslug5` | same | refuses on a board alone |
| Metal Slug X - Super Vehicle-001 | `mslugx` | same | plays |
| Money Puzzle Exchanger | `miexchng` | same | plays |
| Mutation Nation | `mutnat` | same | plays |
| NAM-1975 | `nam1975` | same | plays |
| Neo Bomberman | `neobombe` | same | plays |
| Neo Drift Out - New Technology | `neodrift` | same | plays |
| Neo Mr. Do! | `neomrdo` | same | plays |
| Neo Turf Masters | `turfmast` | same | plays |
| Neo-Geo Cup '98 - The Road to the Victory | `neocup98` | plays | plays |
| Nightmare in the Dark | `nitd` | same | refuses on a board alone |
| Ninja Combat | `ncombat` | same | plays |
| Ninja Commando | `ncommand` | plays | plays |
| Ninja Master's - Haoh-ninpo-cho | `ninjamas` | same | plays |
| Over Top | `overtop` | plays | plays |
| Panic Bomber | `panicbom` | same | plays |
| Pleasure Goal | `pgoal` | plays | plays |
| Pochi and Nyaa (Ver 2.02) | `pnyaaa` | same | plays |
| Pop 'n Bounce | `popbounc` | same | plays |
| Power Spikes II | `pspikes2` | same | plays |
| Prehistoric Isle 2 | `preisle2` | plays | plays |
| Pulstar | `pulstar` | same | plays |
| Puzzle Bobble | `pbobblen` | same | plays |
| Puzzle Bobble 2 | `pbobbl2n` | same | plays |
| Puzzle De Pon! | `puzzledp` | same | plays |
| Puzzled | `joyjoy` | same | plays |
| Rage of the Dragons | `rotd` | same | refuses on a board alone |
| Real Bout Fatal Fury | `rbff1` | plays | plays |
| Real Bout Fatal Fury 2 - The Newcomers | `rbff2` | plays | plays |
| Real Bout Fatal Fury Special | `rbffspec` | plays | plays |
| Riding Hero | `ridhero` | same | plays |
| Robo Army | `roboarmy` | plays | plays |
| Samurai Shodown | `samsho` | plays | plays |
| Samurai Shodown II | `samsho2` | plays | plays |
| Samurai Shodown III | `samsho3` | plays | plays |
| Samurai Shodown IV - Amakusa's Revenge | `samsho4` | plays | plays |
| Samurai Shodown V | `samsho5` | plays | plays |
| Samurai Shodown V Special | `samsh5sp` | plays | plays |
| Savage Reign | `savagere` | plays | plays |
| Sengoku | `sengoku` | plays | plays |
| Sengoku 2 | `sengoku2` | plays | plays |
| Sengoku 3 | `sengoku3` | same | refuses on a board alone |
| Shock Troopers | `shocktro` | plays | plays |
| Shock Troopers - 2nd Squad | `shocktr2` | plays | plays |
| Soccer Brawl | `socbrawl` | plays | plays |
| Spin Master | `spinmast` | same | plays |
| Stakes Winner | `stakwin` | same | plays |
| Stakes Winner 2 | `stakwin2` | plays | plays |
| Street Hoop | `strhoop` | same | plays |
| Strikers 1945 Plus | `s1945p` | same | plays |
| Super Dodge Ball | `sdodgeb` | same | plays |
| Super Sidekicks | `ssideki` | plays | plays |
| Super Sidekicks 2 - The World Championship | `ssideki2` | plays | plays |
| Super Sidekicks 3 - The Next Glory | `ssideki3` | plays | plays |
| Tecmo World Soccer '96 | `twsoc96` | same | plays |
| The Irritating Maze | `irrmaze` | plays | plays |
| The King of Fighters '94 | `kof94` | plays | plays |
| The King of Fighters '95 | `kof95` | plays | plays |
| The King of Fighters '96 | `kof96` | plays | plays |
| The King of Fighters '97 | `kof97` | plays | plays |
| The King of Fighters '98 - The Slugfest | `kof98` | plays | plays |
| The King of Fighters '99 - Millennium Battle | `kof99` | plays | plays |
| The King of Fighters 2000 | `kof2000` | plays | refuses on a board alone |
| The King of Fighters 2001 | `kof2001` | plays | plays |
| The King of Fighters 2002 | `kof2002` | plays | plays |
| The King of Fighters 2003 | `kof2003` | plays | plays |
| The Last Blade | `lastblad` | plays | plays |
| The Last Blade 2 | `lastbld2` | plays | plays |
| The Super Spy | `superspy` | same | plays |
| The Ultimate 11 - The SNK Football Championship | `ssideki4` | plays | plays |
| Top Hunter - Roddy & Cathy | `tophuntr` | plays | plays |
| Top Player's Golf | `tpgolf` | plays | plays |
| Twinkle Star Sprites | `twinspri` | plays | plays |
| Viewpoint | `viewpoin` | same | plays |
| Voltage Fighter - Gowcaizer | `gowcaizr` | same | plays |
| Waku Waku 7 | `wakuwak7` | same | plays |
| Windjammers | `wjammers` | same | plays |
| World Heroes | `wh1` | plays | plays |
| World Heroes 2 | `wh2` | plays | plays |
| World Heroes 2 Jet | `wh2j` | plays | plays |
| World Heroes Perfect | `whp` | plays | plays |
| Zed Blade | `zedblade` | same | plays |
| Zupapa! | `zupapa` | same | refuses on a board alone |
