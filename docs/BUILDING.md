# Building it yourself

Everything in the ROM is built from this repository, with [Python](https://www.python.org) 3.10 or later and nothing else: no other package, no
assembler to install, no file of an original system ROM. It takes a few seconds.

```
python tools/build.py
```

The files are written in `build/`:

| File | What it is |
|---|---|
| `build/mame/neogeo/` | the four files the release is made from: `sp-s2.sp1`, `sfix.sfix`, `sm1.sm1`, `000-lo.lo` |
| `build/mame/irrmaze/`, `build/mame/aes/` | the same system ROM under the names of the [two special cases](INSTALLING.md#two-special-cases) |
| `build/sp-s2.bin` | the system ROM in the byte order of the 68000 |
| `build/SHA256SUMS` | the SHA-256 of each file |

**The same sources give the same bytes.** From the source of a release, the SHA-256 of each of these four files is the one in [`rom/SHA256SUMS`](../rom/SHA256SUMS): that is how
you can check that the ROM offered here is made from this code. (`build/` also gets a test cartridge of ours, under the name `puzzledp`.)

The archive of a release is made by `python tools/package.py 0.3.2`, into `rom/`: it comes out the same each time too.

## What is where

| Folder | What it holds |
|---|---|
| `src/` | the system ROM (68000) and its sound program (Z80) |
| `src/menu/` | the menu, the test screens, the openings, the tunes |
| `font/` | the letters, the menu's logo and the pictures of the openings, with the programs that draw them |
| `tools/` | [the two assemblers](../tools/README.md), the build, the generators of the tables, the program that runs MAME for the tests |
| `tests/` | the tests, and small test cartridges of ours |
| `docs/sound/` | the programs that write the seven tunes |

## The tests

```
python -B -m unittest discover -s tests
```

Without an emulator, the tests of the assemblers, of the tables and of the files run; the others are skipped and say why. With MAME 0.289, set
`NEO_OPEN_BIOS_MAME` to the full path of its program: our test cartridges then run on the ROM too. It takes between half an hour and three quarters of an hour, and shows no window.

| For version 0.3.2, on 29 December 2026 | Tests | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| Without an emulator | 578 | 175 | 0 | 403 |
| With MAME 0.289 | 587 | 552 | 0 | 35 |

The tests on real games do not run here, and say so. They need recordings of what games see on an original system ROM, which we do not publish.

## What is not published

- **The specification**, which the comments of the code cite (`spec v3/20 §2`, `Q-044`), and the working rules with their log and
  the reviews (`docs/CLEAN_ROOM.md`, `docs/reviews/...`). They must be gone through first: they speak of the original in places.
- The recordings and notes of the side that watches, and the history of the work.
