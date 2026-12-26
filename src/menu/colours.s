; colours.s - the menu's palettes and tiles. The owner's choice (docs/logo/sun/menu/, 2026-12-23): white on the logo's ground, its sun's blue for
; the chosen line, no relief.
; MIT licence, see ../../LICENSE.

; rgb - a colour word from three components of 0-31: the upper four bits of each, then their lowest bits [W-073]
rgb     macro
        dc.w    ((\1)&1)<<14|((\2)&1)<<13|((\3)&1)<<12|((\1)>>1)<<8|((\2)>>1)<<4|((\3)>>1)
        endm

night   macro                           ; the picture's background: the logo's ground
        rgb     1,1,3
        endm
panel   macro                           ; the inside of a frame
        rgb     2,3,6
        endm
sun     macro                           ; the plate of the chosen line: the logo's sun
        rgb     6,16,31
        endm
rest    macro                           ; the unused colours of a palette
        dcb.w   \1,0
        endm

; The palettes of the fix layer, as the upper four bits of a map word. The logo's is 13 (logo.s); 14 and 15 are free.
PAL_SYSTEM      equ 0<<12               ; left as the core set it: white, no paper
PAL_TEXT        equ 1<<12               ; text on the night: colour 1 ink, 2 paper, 3 shadow
PAL_DIM         equ 2<<12
PAL_TITLE       equ 3<<12
PAL_PANEL       equ 4<<12               ; text in a frame
PAL_LABEL       equ 5<<12
PAL_PLATE       equ 6<<12               ; the blue plate of the chosen line, and its text
PAL_FRAME       equ 7<<12
PAL_BUTTONS     equ 8<<12               ; the buttons of the help line

TILE_BLANK      equ $020                ; what is behind shows through
TILE_PAPER      equ $100                ; + a character: the glyph on its paper (font/glyphs.txt, @paper)
TILE_FRAME      equ $180                ; eight tiles: top left, top, top right, left, right, bottom left, bottom, bottom right
TILE_FRAME_IN   equ $188                ; the same inside another frame
TILE_PLATE      equ $190                ; eight in the same order
TILE_PLATE_IN   equ $198                ; the same inside a frame
TILE_A          equ $1A0                ; A, B, C, D
TILE_B          equ $1A1
TILE_C          equ $1A2
TILE_UP_DOWN    equ $1A4
TILE_LEFT_RIGHT equ $1A5
TILE_SOLID      equ $1B0                ; + 1 to 15: a tile of that colour
TILE_GRID       equ $1C0                ; the crosshatch: 3 x the kind of column + the kind of row (crosshatch_screen)
TILE_DOT        equ $1CF
TILE_RING       equ $1D0                ; the mark at the centre: four tiles
TILE_ARROWS     equ $1AA                ; up, down, left, right, on paper like a character
TILE_UNKNOWN    equ $1A8                ; in place of a character our font does not have

night_colour:
        night

FIRST_PALETTE   equ 1
menu_colours:                           ; palettes 1 to 8
        dc.w    0                       ; 1 text
        rgb     31,31,31
        night
        night
        rest    12
        dc.w    0                       ; 2 dim
        rgb     15,17,20
        night
        night
        rest    12
        dc.w    0                       ; 3 title
        rgb     31,31,31
        night
        night
        rest    12
        dc.w    0                       ; 4 in a frame
        rgb     31,31,31
        panel
        night
        rest    12
        dc.w    0                       ; 5 a label in a frame
        rgb     13,20,29
        panel
        panel
        rest    12
        dc.w    0                       ; 6 the plate, flat: 1 ink, 2 paper, 3 shadow, 4 and 5 its edges, 6 outline, 7 the frame it lies in
        rgb     31,31,31
        sun
        sun
        sun
        sun
        night
        panel
        rest    8
        dc.w    0                       ; 7 a frame: 2 paper, 3 inner edge, 4 the line
        dc.w    0
        panel
        panel
        rgb     5,11,22
        rest    11
        dc.w    0                       ; 8 the buttons: 1 white, 4 red, 5 yellow, 6 green, 7 blue
        rgb     31,31,31
        night
        night
        rgb     26,3,4
        rgb     24,17,0
        rgb     2,19,6
        rgb     3,11,28
        rest    8
MENU_PALETTES   equ (*-menu_colours)/32
