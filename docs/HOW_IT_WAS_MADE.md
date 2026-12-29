# How it was made

NeoFree BIOS is a clean-room work: those who wrote its code were never shown the code of another system ROM. What it has in common with the original
on purpose is short, and is listed below.

## Two sides and a wall

- **One side watches and describes.** It reads public documentation, and it runs the games in an emulator with an original system ROM and with ours. It
  notes what a game can see: which services it calls, what it finds in memory and in the processor's registers, and when. It also notes what the
  machine shows and receives. It writes this down as a specification, in its own words. It does not write the ROM's program.
- **The other side writes the ROM.** It reads the specification, a list of allowed public pages, and its own code and tests. It never opens a system ROM.
- Nobody changes sides. The specification comes first. Where it was silent, the writer of the code took a provisional choice and wrote the question
  down, and the specification answered it.

The code is published here. The specification is not yet: it speaks of the original in places, and must be gone through first.

These agents are language models trained on public text. What such a model has seen before cannot be shown by any log: the wall is about what they were
given and what they opened here.

## What is ours

- **The code**, for the main processor and for the sound processor. Two short routines of the sound program, the ones that stop it and
  start it again, follow a public-domain sample of the [Neo Geo development wiki](https://wiki.neogeodev.org).
- **The letters, the logo, the openings and the tunes**, made for this project by AI agents under the owner's direction. The logo began with two ideas
  picked from pictures of an image generator, then drawn again as plain shapes and arranged by the owner. Four of the seven tunes were asked for in the
  mood of a film score; no piece was given as a model, and nobody has compared them with existing music.
- **The tables games look up** (angles, distances, random numbers and so on). No original value was copied: ours come from formulas and a program of
  our own. Where they sit, their size and what they are for come from a public page and from what games read. The height of one was corrected by
  trying values of ours on our own ROM. This is one reason why some games play well without being identical, frame for frame, to what they do with the
  original.

## What is the same as the original, on purpose

- Two short marks (below).
- What a game finds in memory, in the hardware and in the processor's registers when the system ROM calls it.
- The form of the memory card, so that a card can be read by both.
- `000-lo.lo`, the sprite scaling table. A program of ours makes it, from a rule we found by studying the data of the board's own chip. Its bytes are the
  same as the chip's, because the video chip needs exactly these. It is not part of a system ROM.

## Two short marks

The original system ROM leaves a short text in the board's saved memory. Two games of the 135, **Crossed Swords** and **2020 Super Baseball**, check
in Arcade mode that its first four letters, `BACK`, are there. Without them Crossed Swords goes back to its title right after Start, and 2020 Super
Baseball leaves the match when a pitch hits the batter. Other letters do not do: we tried ours first.

So NeoFree BIOS writes these four letters at that place, and nothing else of that text. Watching showed which games look, and where; the letters were
then taken from the saved memory the original leaves, not from its program. Two public pages the watching side had read earlier also give this text.

The second mark says that a memory card is formatted. A public page gives it. Without it, a card could not pass from the original to ours and back.

The rule we keep: **a short mark that is checked may be there, and is told here; content never is** (code, pictures, letters, music, sentences, the
tables games look up). These two are the only ones today.

## What went wrong, and is written down

- Some public pages quote pieces of an original system ROM, or give places inside it. The side that watches read four of them on the first day; the
  side that writes never opened them.
- On 25 and 26 December 2026, tools of the side that watches showed it more than it was looking for, three times: old values that looked like addresses inside
  the original, a few real ones, and numbers a game had worked out from its tables.
- On both days it also ran the original with our own tables in place of the original's, to see whether a fault came from them. By its reports, it did
  not read what stood there. But the result still says something about it, so this is now forbidden. Such results stood in our notes for a day, and one of
  them in the specification for three hours, where the side that writes read it. It held no value; the new height of our table comes from trials on our
  own ROM.

By our record, nothing of all this went into the ROM, and no value and no address of the original crossed the wall.

## How it is tested

- 1,047 automatic tests for this version: 939 pass, none fails, 108 are skipped. Nearly all of the skipped ones compare the same games in a second
  way, and are run on request.
- Each game is started in MAME with the original system ROM and with this one, and what the game does is compared. See
  [Compatibility](COMPATIBILITY.md).
- The work was reviewed by agents that had not taken part in it: the first stages together, the later ones one by one, the memory card three times. Before
  version 0.3, another one went through the sources, the pages and the history, looking for the origin of what is in the ROM; before each version since, what
  had changed was looked at in the same way. The ROM was not compared with an original, byte for byte. These looks found no code, picture, letter shape, tune or game table taken from one, and asked for much of what this page tells.
- Nearly all of it happens in one emulator. What a real board would say, nobody knows yet.

## Who

The project belongs to its owner, who decides what it does and how it looks. The specification, the code and the reviews were written by separate AI
agents (Claude), each held to its own side of the wall.
