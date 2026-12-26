# Build tools

## The two assemblers

`asm68k.py` (Motorola 68000) and `asmz80.py` (Zilog Z80) are small, generic,
dependency-free assemblers (Python 3.10+, standard library only). They know
nothing about any particular machine: they are written from the public CPU
manuals (the Motorola *M68000 Family Programmer's Reference Manual*, the Zilog
*Z80 CPU User Manual*) and validated against independent oracles (see
[Tests](#tests)). The engine they share (macros, expressions, directives,
passes, image, listing) is `asmcore.py`.

```
python tools/asm68k.py src.s -o out.bin [--list out.lst] [--map out.map]
                        [--base ADDR] [--size N] [--fill BYTE] [-I dir]... [-D SYM[=VAL]]...
python tools/asmz80.py src.s -o out.bin   (same options)
```

| Option | Meaning |
|---|---|
| `-o FILE` | the binary image (default: the source name with `.bin`) |
| `--list FILE` | listing: address, first 8 bytes, line number, source |
| `--map FILE` | symbol map, one `ADDRESS L\|E name` per line (`L` label, `E` constant), sorted by address |
| `--base ADDR` | address of the first byte of the image (default: the first `org`, or 0) |
| `--size N` | pad the image to `N` bytes; an **error** if the code does not fit |
| `--fill BYTE` | padding and gap byte (default 0) |
| `-I DIR` | extra include search folder (after the including file's folder) |
| `-D SYM[=VAL]` | predefine a constant (default value 1; `VAL` is an expression) |

Exit status: 0 on success, 1 when the source has errors, 2 for a bad command
line. Errors read `file:line: error: message`, with the macro call site on the
following lines when the error is inside a macro. All errors of the source are
listed (not only the first). The output is deterministic: same source, same
bytes, same listing.

Sources are read as ISO-8859-1, so a string character is one byte (UTF-8 text in
a string becomes its UTF-8 bytes).

### Syntax common to both

* A label starts in column 0 (the trailing `:` is optional, but required if the
  name is also an instruction or directive, e.g. `reset:`); instructions are
  indented. `name equ expr` and `name = expr` define constants; `name set expr`
  (68000) or `name defl expr` (Z80) define re-assignable ones.
* Local labels start with `.` and belong to the previous global label
  (`.loop` is `main.loop` after `main:`).
* Comments: `;` to the end of the line, and `*` in column 0 (68000).
* Numbers: `123`, `$1F`, `0x1F`, `%1010`, `'A'` (up to four characters, big-endian
  value: `'AB'` is `$4142`). Z80 also: `1Fh`, `1010b`, `17o`/`17q`, `10d`.
* Operators, highest precedence first: unary `- + ~ !`; `* / %`; `+ -`; `<< >>`;
  `< <= > >=`; `== = != <>`; `&`; `^`; `|`; `&&`; `||`. Division truncates toward
  zero. `*` or `.` (68000) and `$` alone (both) are the current address;
  `defined(sym)` is 1 when the symbol is already defined. Forward references
  work everywhere a value is not needed to *decide* something (`org`, `rept`,
  `if` use the value the symbol had at the end of the previous pass).
* Directives: `org`, `align n[,fill]`, `include "file"`, `incbin "file"[,skip[,length]]`,
  `end`, `if expr` / `ifdef sym` / `ifndef sym` / `else` / `elseif expr` / `endif`
  (`endc` also), `rept n` ... `endr`, `name macro` ... `endm` (also `macro name`).
* Macros: parameters `\1`..`\9`, `\0` is the size suffix of the call (`mac.w` gives
  `w`), `\@` a unique suffix per expansion (use it for labels: `loop\@:`), `narg` the
  number of arguments. Macros may call macros (64 levels).
* Data: 68000 `dc.b/w/l`, `ds.b/w/l n[,fill]`, `dcb.b/w/l n,value`, `even`, `reg`;
  Z80 `db/defb/defm/dm`, `dw/defw`, `ds/defs n[,fill]` (little-endian). Strings are
  `'...'` or `"..."` (a doubled quote is one quote) and are allowed as a whole `db`/`dc.b`
  operand; in other expressions they are character constants.

### 68000 (`asm68k.py`)

All original-68000 integer instructions, including the privileged ones
(`move to/from sr`, `move usp`, `andi/ori/eori to sr/ccr`, `stop`, `reset`, `rte`),
`movem` with register lists and ranges (`d0-d3/a0-a2`, `sp` is `a7`; a named list is
`name reg d0-d3/a0`), `movep`, `link/unlk`, `chk`, `mulu/muls/divu/divs` (word form),
`abcd/sbcd/nbcd`, `scc`, `dbcc` (and `dbra`), `bcc` with every condition and the
aliases `hs`/`lo`, `trap/trapv/illegal`.

* Sizes: `.b .w .l` (default `.w`), `.s` for branches.
* Addressing modes: `dn`, `an`/`sp`, `(an)`, `(an)+`, `-(an)`, `d(an)` or `(d,an)`,
  `d(an,xn.w|.l)` or `(d,an,xn)`, `(an,xn)`, `d(pc)` or `(d,pc)`, `d(pc,xn)`, `expr.w`,
  `expr.l`, `expr`, `#imm`. In the PC-relative forms the expression is the **target
  address** (the displacement is computed), as in most Motorola-syntax assemblers.
* An absolute address without a size is **long**; write `.w` for a short address
  (`$FFFF8000.w`, or any value `-$8000..$FFFF`).
* `bra`, `bsr` and `bcc` without a size choose short or word automatically. The
  choice is made over several passes: every branch starts short and can only grow
  to word when its target is known to be out of reach, so the result is stable and
  minimal for the common cases. A short branch can never target the next
  instruction (displacement 0 means "a word follows"): such a branch becomes a word
  branch. `.s`/`.b` and `.w` force the size; an explicit `.s` that does not reach is an
  error.
* Mnemonic aliases that assemble to the specific form: `add/sub/cmp` to `adda/suba/cmpa`
  (destination An), to `addi/subi/cmpi` (immediate source, destination not Dn), `cmp` to
  `cmpm`; `and/or/eor` to `andi/ori/eori` (also to SR and CCR); `move` to `movea`
  (destination An). Nothing else is optimised: `add #1,d0` stays `add` (not `addq`),
  `0(a0)` stays a displacement mode.
* An instruction, `dc.w/l`, `ds.w/l` and `dcb.w/l` at an odd address is an error.

### Z80 (`asmz80.py`)

The full documented instruction set: all of the main, CB, ED, DD/FD and DDCB/FDCB
groups, `(ix+d)`/`(iy+d)` (also `(ix)`, `(ix-3)`), `djnz`/`jr` with range checking,
`rst`, `im`, `in/out` in both forms, `ex af,af'`, `ld` in every documented form.
The 8-bit arithmetic accepts the accumulator operand or not (`add a,b`, `add b`,
`sub a,b`, `sub b`). `set` is the bit instruction; use `defl` for a re-assignable
constant.

## Limits (what is NOT supported)

Unsupported things fail with a message; nothing is silently approximated.

* 68010 and later: `movec`, `moves`, `rtd`, `bkpt`, `extb`, long branches, `mulu.l`/`divu.l`,
  bit fields, scaled index, 68020 addressing modes, the FPU and MMU. They are diagnosed
  as "not a 68000 instruction" or "a 68020 form".
* Z80: the undocumented instructions (`sll`, `ixh`/`ixl`/`iyh`/`iyl`, `in f,(c)`, `out (c),0`,
  the copy-to-register forms of `res/set (ix+d),r`) and the Z180/eZ80 extensions.
* No linker, relocations, sections, or object files: one source tree, one flat image.
  `org` may be used several times; segments must not overlap, gaps are filled.
* No named macro parameters (`name macro a,b` with `a`, `b` in the body); use `\1`, `\2`.
  No `\{n}` parameters beyond `\9`. No string functions, no structures, no `equr`,
  no `section`, `xdef`/`xref`, `cpu`/`processor` directives.
* `if`, `rept`, `org` and `ds` need values that settle: an expression that depends on
  itself ("`if x` ... defines `x`") is reported after 40 passes.
* Character constants are at most four characters; text is Latin-1 (see above).
* Case: mnemonics, registers, directives and size suffixes are case-insensitive;
  symbol names are case-sensitive.

## Tests

From the repository root:

```
python -B -m unittest discover -s tests -q
```

* `tests/test_asm68k.py`, `tests/test_asmz80.py`: encodings written by hand for every
  instruction family and addressing-mode class, directives, macros, conditionals,
  includes, sizing with forward references, error cases, command line, speed.
* `tests/test_asm68k_oracle.py`: round trip against Musashi's disassembler (MIT,
  Karl Stenerud), built on demand in a temporary folder and never copied here. It
  skips when the sources or a C compiler are missing. Point it with
  `NEO_OPEN_BIOS_MUSASHI_DIR` (a folder containing `m68k.h` and `m68kdasm.c`) and
  `NEO_OPEN_BIOS_CLANG` (a compiler). It checks every one of the 65 536 first words
  (about 46 000 are legal 68000 instructions: each is re-assembled from Musashi's
  own text and must give the same bytes), with random extension words (opcode word,
  length and meaning must survive), and about 2 900 instructions generated from the
  instruction formats of the manual.
* `tests/test_asmz80.py` (round trip part): every documented Z80 opcode is decoded by
  `tests/z80_decode.py`, an independent algorithmic decoder (the x/y/z/p/q field
  method, no shared tables), and must re-assemble to the same bytes.
