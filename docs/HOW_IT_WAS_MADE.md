# How it was made

NeoFree BIOS is a clean-room work: those who wrote its code never read the code of another system ROM, and nothing was copied from one.

## Two sides and a wall

- **One side watches and describes.** It reads public hardware documentation and records what games ask of the system ROM: which services they call,
  what they read, what they expect to find, and when. It writes this down as a specification, in its own words. It writes no code of the ROM.
- **The other side writes the ROM.** It reads the specification and a list of allowed public pages, nothing else.
- Nobody changes sides. The specification is always written before the code that follows it.

Some public pages quote pieces of an original system ROM. The side that watches came across two of them and wrote it down; the
side that writes the code never opens them.

## What is ours

- **The code**, for the main processor and for the sound processor.
- **The letters, the logo, the openings and the tunes**, made for this project.
- **The tables games look up** (angles, distances, random numbers and so on). No original value was copied or compared:
  ours come from formulas and a program of our own. This is why some games play well without being identical, frame for frame, to what they do with the original.

## How it is tested

- 855 automatic tests for this version: 747 pass, none fails, 108 are skipped. Nearly all of the skipped ones compare the same games in a second way, and are run on request.
- Each game is started in MAME with the original system ROM and with this one, and what the game does is compared. See
  [Compatibility](COMPATIBILITY.md).
- Each stage of the work was reviewed by an agent that had not taken part in it. The latest changes, Home mode among them, still wait for that review.
- All of it happens in one emulator. What a real board would say, nobody knows yet.

## Who

The project belongs to its owner, who decides what it does and how it looks. The specification, the code and the reviews were written by separate AI
agents (Claude), each held to its own side of the wall.
