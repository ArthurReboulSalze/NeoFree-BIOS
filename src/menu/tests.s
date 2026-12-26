; tests.s - « Hardware tests » (spec/features/04): the list of the tests, the colours and the crosshatch. MIT licence, see ../../LICENSE.

TESTS_MIDDLE    equ 16                  ; the middle row of the list
TESTS_BOX_Y     equ 21                  ; what the chosen test is for: a frame of two lines
TESTS_BOX_H     equ 4

; ---------------------------------------------------------------------------
; tests_screen - an action of the main screen      out: d0.b = 0: back to it      uses: every register but A5
; It is a list like the main screen's: V_ITEMS, V_COUNT and V_CURSOR are the main screen's again when it returns.
; ---------------------------------------------------------------------------
tests_screen:
        move.b  V_CURSOR(a5),-(sp)
        clr.b   V_CURSOR(a5)
.show:  lea     V_ITEMS(a5),a0
        moveq   #ITEM_TESTS_FIRST,d0
.item:  move.b  d0,(a0)+
        addq.b  #1,d0
        cmp.b   #ITEM_TESTS_LAST,d0
        bls     .item
        move.b  #ITEM_TESTS_LAST-ITEM_TESTS_FIRST+1,V_COUNT(a5)
        move.b  #TESTS_MIDDLE,V_MIDDLE(a5)
        lea     label_tests(pc),a0
        bsr     start_named_page
        bsr     draw_lines
        lea     help_tests(pc),a0
        bsr     draw_help
.about: bsr     draw_purpose
.frame: move.b  V_CURSOR(a5),V_ROW(a5)
        bsr     list_frame
        btst    #P_B,d0
        bne     .back
        and.w   #1<<P_A|1<<P_START,d0
        bne     .open
        move.b  V_ROW(a5),d0
        cmp.b   V_CURSOR(a5),d0
        beq     .frame
        bra     .about
.open:  bsr     item_at_cursor
        movea.l 4(a0),a0
        jsr     (a0)
        bra     .show
.back:  move.b  (sp)+,V_CURSOR(a5)
        moveq   #0,d0
        rts

draw_purpose:                                   ; the two lines about the chosen test      uses: d0-d7, a0-a2
        moveq   #INFO_X,d0
        moveq   #TESTS_BOX_Y,d1
        moveq   #INFO_W,d2
        moveq   #TESTS_BOX_H,d3
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bsr     box
        lea     purposes(pc),a0
        moveq   #0,d0
        move.b  V_CURSOR(a5),d0
        lsl.w   #6,d0                           ; two strings of 32 bytes
        adda.w  d0,a0
        moveq   #LABEL_X,d0
        moveq   #TESTS_BOX_Y+1,d1
        move.w  #PAL_PANEL,d2
        movea.l a0,a2
        bsr     text
        lea     32(a2),a0
        moveq   #LABEL_X,d0
        moveq   #TESTS_BOX_Y+2,d1
        bra     text

; skip_frame - wait for the next frame without reading the buttons: what follows is in the vertical blank      uses: nothing
skip_frame:
        bsr     wait_frame
        addq.l  #1,V_FRAMES(a5)
        rts

; restore_look - the header, the colours and the background after a test that changed them      uses: d0-d2, a0-a1
restore_look:
        moveq   #FIRST_ROW,d0
        moveq   #LAST_ROW,d1
        bsr     clear_rows
        bsr     skip_frame
        bsr     load_colours
        bra     draw_header

; ================================================================ colours ===
; Seven pictures. The first two: the 32 levels of two components side by side, and under each ramp the same with the dark bit [W-073]; then
; whole pictures of one colour, with the word « Back » for a second. The levels take the palettes of ramp_palettes, colours 1 to 15 of each: colour n of the picture (0 to 127)
; is the colour n mod 15 + 1 of the palette number n / 15 of that list.
RAMP_X          equ 4                   ; 32 columns, one for a level
RAMP_ROWS       equ 3
RAMP_PAGES      equ 2
COLOUR_PAGES    equ 7
DARK_BIT        equ $8000
WHOLE_HELP      equ 26                  ; the row of « Back » on a whole picture, and how long it stays
WHOLE_FRAMES    equ 60

colour_screen:
        clr.b   V_ROW(a5)
.page:  cmp.b   #RAMP_PAGES,V_ROW(a5)
        bhs     .whole
        bsr     restore_look
        bsr     draw_ramps
        clr.w   V_TIMER(a5)
        bra     .frame
.whole: moveq   #FIRST_ROW,d0
        moveq   #LAST_ROW,d1
        bsr     clear_rows
        bsr     skip_frame
        moveq   #0,d0
        move.b  V_ROW(a5),d0
        add.w   d0,d0
        lea     whole_colours-2*RAMP_PAGES(pc),a0
        move.w  0(a0,d0.w),BACKDROP
        moveq   #WHOLE_HELP,d3
        lea     help_whole(pc),a0
        bsr     draw_buttons
        move.w  #WHOLE_FRAMES,V_TIMER(a5)
.frame: tst.w   V_TIMER(a5)
        beq     .read
        subq.w  #1,V_TIMER(a5)
        bne     .read
        moveq   #WHOLE_HELP,d0
        moveq   #WHOLE_HELP,d1
        bsr     clear_rows
.read:  bsr     next_frame
        btst    #P_B,d0
        bne     restore_look_and_back
        move.b  V_ROW(a5),d1
        btst    #P_LEFT,d0
        bne     .before
        and.w   #1<<P_RIGHT|1<<P_A,d0
        beq     .frame
        addq.b  #1,d1
        cmp.b   #COLOUR_PAGES,d1
        blo     .go
        moveq   #0,d1
        bra     .go
.before:
        subq.b  #1,d1
        bpl     .go
        moveq   #COLOUR_PAGES-1,d1
.go:    move.b  d1,V_ROW(a5)
        bra     .page

restore_look_and_back:
        bsr     restore_look
        moveq   #0,d0
        rts

draw_ramps:                                     ; uses: d0-d7, a0-a3
        bsr     start_page
        lea     ramp_pages(pc),a3               ; two components a page: a mask of the colour word, a row, a name
        tst.b   V_ROW(a5)
        beq     .first
        lea     ramp_pages_2(pc),a3
.first: movea.l a3,a0                           ; the colours before they are used
        moveq   #0,d4
        bsr     .component
        lea     RAMP_ENTRY(a0),a0
        bsr     .component

        moveq   #0,d4                           ; then the picture
        bsr     .ramps
        bsr     .ramps
        lea     help_colours(pc),a0
        bra     draw_help

.component:                                     ; the 64 colours of the component a0, from the colour d4
        move.w  (a0),d3
        moveq   #0,d5                           ; without the dark bit, then with it
.dark:  bsr     skip_frame                      ; 32 colours in a vertical blank
        moveq   #0,d6
.level: move.w  d6,d0                           ; the level: its upper four bits three times, then its lowest bit three times
        lsr.w   #1,d0
        mulu    #$111,d0
        btst    #0,d6
        beq     .even
        or.w    #$7000,d0
.even:  and.w   d3,d0
        or.w    d5,d0
        bsr     ramp_colour
        move.w  d0,0(a1,d2.w)
        addq.w  #1,d4
        addq.w  #1,d6
        cmp.w   #32,d6
        bne     .level
        eor.w   #DARK_BIT,d5
        bmi     .dark
        rts

.ramps: move.w  (a3)+,d0                        ; the names, and the two ramps, of the component a3
        movea.l a3,a0
        bsr     text_list
        move.w  RAMP_ROW-2(a3),d5               ; the first row
        lea     RAMP_ENTRY-2(a3),a3
        bsr     .ramp
.ramp:  moveq   #0,d6
.column:
        moveq   #RAMP_X,d0
        add.w   d6,d0
        move.w  d5,d1
        bsr     at
        move.w  #1,REG_VRAMMOD-REG_VRAMRW(a1)
        lea     ramp_palettes(pc),a0
        moveq   #0,d0
        move.w  d4,d0
        divu    #15,d0
        move.b  0(a0,d0.w),d1
        ror.w   #4,d1
        and.w   #$F000,d1
        swap    d0
        add.w   d0,d1
        add.w   #TILE_SOLID+1,d1
        moveq   #RAMP_ROWS-1,d0
.row:   move.w  d1,(a1)
        nop
        dbra    d0,.row
        addq.w  #1,d4
        addq.w  #1,d6
        cmp.w   #32,d6
        bne     .column
        addq.w  #RAMP_ROWS,d5
        rts

ramp_colour:                                    ; the colour d4 in palette RAM: a1 + d2.w      uses: d1-d2, a1, a2 (keeps d0)
        moveq   #0,d1
        move.w  d4,d1
        divu    #15,d1
        lea     ramp_palettes(pc),a2
        moveq   #0,d2
        move.b  0(a2,d1.w),d2
        lsl.w   #4,d2
        swap    d1
        add.w   d1,d2
        addq.w  #1,d2
        add.w   d2,d2
        lea     PALETTE_RAM,a1
        rts

RAMP_ENTRY      equ 40
RAMP_ROW        equ 38
ramp_pages:
        dc.w    $4F00
        dc.b    RAMP_X,11,PAL_TEXT>>12,'Red',0
        dc.b    RAMP_X+17,11,PAL_DIM>>12,'dark bit below',0,$FF
        dcb.b   RAMP_ROW-28,0
        dc.w    12
        dc.w    $20F0
        dc.b    RAMP_X,19,PAL_TEXT>>12,'Green',0
        dc.b    RAMP_X+17,19,PAL_DIM>>12,'dark bit below',0,$FF
        dcb.b   RAMP_ROW-30,0
        dc.w    20
ramp_pages_2:
        dc.w    $100F
        dc.b    RAMP_X,11,PAL_TEXT>>12,'Blue',0
        dc.b    RAMP_X+17,11,PAL_DIM>>12,'dark bit below',0,$FF
        dcb.b   RAMP_ROW-29,0
        dc.w    12
        dc.w    $7FFF
        dc.b    RAMP_X,19,PAL_TEXT>>12,'White',0
        dc.b    RAMP_X+17,19,PAL_DIM>>12,'dark bit below',0,$FF
        dcb.b   RAMP_ROW-30,0
        dc.w    20
whole_colours:                                  ; black, white, red, green, blue
        rgb     0,0,0
        rgb     31,31,31
        rgb     31,0,0
        rgb     0,31,0
        rgb     0,0,31
ramp_palettes:                                  ; those that neither the header nor the words of this screen use
        dc.b    PAL_SYSTEM>>12,PAL_PANEL>>12,PAL_LABEL>>12,PAL_PLATE>>12,PAL_FRAME>>12,9,10,11,12
        even

; ============================================================= crosshatch ===
; A grid over the whole picture: white lines every 16 pixels from the first pixel, and on the last column and row; in gold the ring at the
; centre and the two edges of the text area (columns 1 and 38; its first and last rows are the picture's). The second view: a dot at each
; crossing.
GRID_ROWS       equ LAST_ROW-FIRST_ROW+1
GRID_CENTRE     equ FIX_MAP+(FIX_COLUMNS/2-1)*FIX_ROWS+FIRST_ROW+GRID_ROWS/2-1
GRID_HELP       equ 26                  ; the row of the buttons: inside the picture, away from its edges and its centre

crosshatch_screen:
        clr.b   V_ROW(a5)                       ; 0 the grid, 1 the dots
        moveq   #FIRST_ROW,d0
        moveq   #LAST_ROW,d1
        bsr     clear_rows
        bsr     skip_frame
        move.w  #0,BACKDROP
.show:  bsr     draw_grid
        moveq   #GRID_HELP,d3
        lea     help_grid(pc),a0
        tst.b   V_ROW(a5)
        beq     .words
        lea     help_dots(pc),a0
.words:
        bsr     draw_buttons
.frame: bsr     next_frame
        btst    #P_B,d0
        bne     restore_look_and_back
        and.w   #1<<P_A|1<<P_LEFT|1<<P_RIGHT,d0
        beq     .frame
        eor.b   #1,V_ROW(a5)
        bra     .show

draw_grid:                                      ; uses: d0-d5, a0-a1
        lea     REG_VRAMRW,a1
        move.w  #1,REG_VRAMMOD-REG_VRAMRW(a1)
        move.w  #FIX_MAP+FIRST_ROW,d5
        moveq   #0,d3                           ; the column
.column:                                        ; d0 = its tile on even rows, d1 on odd rows, d2 on the last row
        kick
        move.w  d5,REG_VRAMADDR-REG_VRAMRW(a1)
        tst.b   V_ROW(a5)
        bne     .dots
        moveq   #2,d0                           ; the kind of column: three tiles for each, one for a kind of row
        cmp.w   #1,d3
        beq     .kind
        moveq   #3,d0
        cmp.w   #FIX_COLUMNS-2,d3
        beq     .kind
        moveq   #4,d0
        cmp.w   #FIX_COLUMNS-1,d3
        beq     .kind
        moveq   #1,d0
        and.w   d3,d0
.kind:  move.w  d0,d1
        add.w   d0,d0
        add.w   d1,d0
        add.w   #PAL_BUTTONS|TILE_GRID,d0
        move.w  d0,d1
        addq.w  #1,d1
        move.w  d1,d2
        addq.w  #1,d2
        bra     .rows
.dots:  moveq   #TILE_BLANK,d0
        moveq   #TILE_BLANK,d1
        moveq   #TILE_BLANK,d2
        btst    #0,d3
        bne     .rows
        move.w  #PAL_BUTTONS|TILE_DOT,d0
.rows:  moveq   #GRID_ROWS/2-1,d4
        bra     .last
.two:   move.w  d0,(a1)
        nop
        nop
        move.w  d1,(a1)
.last:  subq.w  #1,d4
        bpl     .two
        move.w  d0,(a1)
        nop
        nop
        move.w  d2,(a1)
        add.w   #FIX_ROWS,d5
        addq.w  #1,d3
        cmp.w   #FIX_COLUMNS,d3
        bne     .column

        tst.b   V_ROW(a5)
        bne     .done
        move.w  #FIX_ROWS,REG_VRAMMOD-REG_VRAMRW(a1)
        move.w  #GRID_CENTRE,REG_VRAMADDR-REG_VRAMRW(a1)
        move.w  #PAL_BUTTONS|TILE_RING,d0
        bsr     .pair
        move.w  #GRID_CENTRE+1,REG_VRAMADDR-REG_VRAMRW(a1)
        bsr     .pair                           ; a call: 16 cycles and more after the address
.done:  rts
.pair:  move.w  d0,(a1)
        addq.w  #1,d0
        nop
        move.w  d0,(a1)
        addq.w  #1,d0
        rts

; =================================================================== words ===
purposes:       ; two lines of at most 31 characters for each test
        dc.b    'The colour lines of the board,',0,0
        dc.b    'then one colour at a time.',0,0,0,0,0,0
        dc.b    'A grid to set the size and the',0,0
        dc.b    'shape of the picture.',0,0,0,0,0,0,0,0,0,0,0
        dc.b    'Each stick, button and switch,',0,0
        dc.b    'live, with a count of presses.',0,0
        dc.b    'Tones left, right and on both;',0,0
        dc.b    'does the sound CPU answer?',0,0,0,0,0,0
help_tests:
        dc.b    3,(PAL_BUTTONS|TILE_UP_DOWN)>>8,TILE_UP_DOWN&$FF,' Choose',0
        dc.b    14,(PAL_BUTTONS|TILE_A)>>8,TILE_A&$FF,' OK',0
        dc.b    31,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
help_grid:
        dc.b    12,(PAL_BUTTONS|TILE_A)>>8,TILE_A&$FF,' Dots  ',0
        dc.b    20,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
help_dots:
        dc.b    12,(PAL_BUTTONS|TILE_A)>>8,TILE_A&$FF,' Grid  ',0
        dc.b    20,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
help_whole:
        dc.b    17,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
help_colours:
        dc.b    3,(PAL_BUTTONS|TILE_LEFT_RIGHT)>>8,TILE_LEFT_RIGHT&$FF,' Other pictures',0
        dc.b    31,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
        even
