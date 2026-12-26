# The menu

## Opening it

The menu opens while the machine starts, during the opening (about five seconds), when you:

- hold **Start and Up** of player 1, or
- press the **test switch** inside the cabinet, or
- turn on **DIP switch 1** of the board: the menu then opens at every start, until you turn it off.

It cannot be opened during a game yet.

A, B, C, D or Start takes the opening straight to the finished logo.

## Moving around

Everything works with player 1's stick and buttons. The line at the foot of each screen says what the buttons do; **B** goes back.

## Main screen

![Main screen](pictures/main.png)

It shows the game in the slot, its number, the kind of board, and the region and mode the game will be told.

## Region and mode

![Region and mode](pictures/region.png)

- **Region:** Japan, USA or Europe. Many games change their language, title or content with it. The default is Europe.
- **Mode:** Arcade or Home. In Home mode there is no coin: press Start, for one player or two. Some games offer more options in it, and it skips the
  instructions some games show before a play. Eight games refuse it on an arcade board: see [Compatibility](COMPATIBILITY.md).
  If the program that runs the ROM holds Home mode itself, the screen says so and the mode cannot be changed here.

The choice is kept for every game.

## Game settings

![Game settings](pictures/settings.png)

The settings the game itself offers: lives, difficulty, time, language and so on. A white value is not the game's default. **C** puts the defaults
back. They are kept for each game.

A game that has no settings for the chosen region does not show this line. The Japanese names some games use are shown as placeholders for now.

## Hardware tests

![Hardware tests](pictures/tests.png)

| Test | What it is for |
|---|---|
| **Colours** | the 32 levels of red, green, blue and white, then one plain colour at a time: a missing colour line shows as a jump |
| **Crosshatch** | a grid over the whole picture, to set a monitor's size and position; **A** shows dots |
| **Inputs and switches** | every button, coin and switch, live, with a count of the last button's presses to find a worn one; Select is shown in Home mode; hold **B** two seconds to leave |
| **Sound** | the three square waves, and a tone on the left, on the right and on both |

| | |
|---|---|
| ![Colours](pictures/colours.png) | ![Crosshatch](pictures/crosshatch.png) |
| ![Inputs and switches](pictures/inputs.png) | ![Sound](pictures/sound.png) |

## About this ROM

![About](pictures/about.png)

What the ROM is, and what is kept on the board. The number on this screen and on the main one is the version of the ROM. **C** forgets every choice made in the menu.
