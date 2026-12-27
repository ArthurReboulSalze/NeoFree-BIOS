; main.s - the main screen (spec/features/02 « What the menu offers »). MIT licence, see ../../LICENSE.
;
; Rows (2 to 29 are shown):  3-7 the logo    9-19 the lines of the menu, one row in two    21-27 what the ROM knows    28 the buttons
; The first row and the last stay empty: the same margin above the logo and below the buttons (docs/logo/sun/menu/, the owner's choice).
; The chosen line lies on a blue plate, three rows high: it uses the empty rows above and below.

ITEMS_ROW       equ 9                   ; the first line when there are six
ITEMS_MOST      equ 6                   ; a seventh would lie on the logo and on the frame below: another layout first (the check is after `items`)
PLATE_X         equ 8
PLATE_W         equ 24
INFO_X          equ 3
INFO_Y          equ 21
INFO_W          equ 34
INFO_H          equ 7
INFO_GAME       equ INFO_Y+1            ; its three lines, one row in two
INFO_BOARD      equ INFO_Y+3
INFO_PLAYS      equ INFO_Y+5
LABEL_X         equ INFO_X+2
VALUE_X         equ LABEL_X+6
RIGHT_X         equ LABEL_X+15          ; the second label of the board's line
NUMBER_X        equ LABEL_X+23          ; and of the game's line
PAGE_ROW        equ LOGO_ROW+LOGO_ROWS  ; the first row under the header
TITLE_ROW       equ 9                   ; the title of the other screens
HELP_ROW        equ 28

; The items: a label and what it does. An action returns D0.b = 1 to leave the menu, 0 to go on.
ITEM_START      equ 0
ITEM_LEAVE      equ 1
ITEM_REGION     equ 2
ITEM_SETTINGS   equ 3
ITEM_TESTS      equ 4
ITEM_RESTART    equ 5
ITEM_ABOUT      equ 6
ITEM_TESTS_FIRST equ 7
ITEM_TESTS_LAST equ 10
ITEM_TONES_FIRST equ 11
ITEM_TONES_LAST equ 16
items:  dc.l    label_start,leave
        dc.l    label_leave,leave
        dc.l    label_region,region_screen
        dc.l    label_settings,settings_screen
        dc.l    label_tests,tests_screen
        dc.l    label_restart,restart
        dc.l    label_about,about_screen
        dc.l    label_colours,colour_screen     ; the tests (tests.s)
        dc.l    label_crosshatch,crosshatch_screen
        dc.l    label_inputs,inputs_screen
        dc.l    label_sound,sound_screen
        dc.l    label_square_1,0                ; the tones (sound.s), played by that screen itself
        dc.l    label_square_2,0
        dc.l    label_square_3,0
        dc.l    label_fm_left,0
        dc.l    label_fm_right,0
        dc.l    label_fm_both,0
        dcb.b   ITEMS_MOST-ITEM_ABOUT,0         ; no byte; an error if the list may have more lines (one of the first two is shown, never both)

; ---------------------------------------------------------------------------
; main_screen - until the player leaves the menu      uses: every register but A5
; ---------------------------------------------------------------------------
main_screen:
        clr.b   V_CURSOR(a5)
        bsr     list_items
.show:  bsr     draw_main
.frame: bsr     list_frame
        btst    #P_B,d0                         ; B: back to the first line
        bne     .first
        and.w   #1<<P_A|1<<P_START,d0
        beq     .frame
        bsr     item_at_cursor
        move.w  d0,-(sp)
        movea.l 4(a0),a0
        jsr     (a0)
        move.w  (sp)+,d5
        tst.b   d0
        bne     .leave
        bsr     list_items                      ; « Forget all » may have changed the lines: the cursor stays on its item, wherever that is now
        move.b  V_COUNT(a5),d4
.find:  subq.b  #1,d4
        beq     .found
        bsr     line_item
        cmp.w   d5,d0
        bne     .find
.found: move.b  d4,V_CURSOR(a5)
        bra     .show
.leave: rts
.first: moveq   #0,d3
        bsr     list_goto
        bra     .frame

; list_frame - one frame of a list: it moves the cursor      out: d0.w the buttons that act, none when the cursor moved
; list_goto - the cursor to the line d3.b      uses: d0-d7, a0-a1
list_frame:
        bsr     next_frame
        move.b  V_CURSOR(a5),d3
        btst    #P_UP,d0
        bne     .up
        btst    #P_DOWN,d0
        bne     .down
        rts
.up:    subq.b  #1,d3
        bpl     list_goto
        move.b  V_COUNT(a5),d3                  ; from the first line to the last
        subq.b  #1,d3
        bra     list_goto
.down:  addq.b  #1,d3
        cmp.b   V_COUNT(a5),d3
        blo     list_goto
        moveq   #0,d3
list_goto:
        move.b  V_CURSOR(a5),d4                 ; the old line first: the two plates may share a row
        cmp.b   d3,d4
        beq     .done
        move.b  d3,V_CURSOR(a5)
        bsr     draw_line
        move.b  V_CURSOR(a5),d4
        bsr     draw_line
.done:  moveq   #0,d0
        rts

; list_items - which items this board and this cartridge have: V_ITEMS, V_COUNT      uses: d0-d2, a0-a1
list_items:
        move.b  #ITEMS_ROW+ITEMS_MOST,V_MIDDLE(a5)
        lea     V_ITEMS(a5),a1
        moveq   #ITEM_LEAVE,d2
        tst.b   V_CART(a5)
        beq     .first
        moveq   #ITEM_START,d2
.first: move.b  d2,(a1)+
        move.b  #ITEM_REGION,(a1)+
        bsr     game_layout
        beq     .rest                           ; no settings for this region (or no game): no line
        move.b  #ITEM_SETTINGS,(a1)+
.rest:  move.b  #ITEM_TESTS,(a1)+
        move.b  #ITEM_RESTART,(a1)+
        move.b  #ITEM_ABOUT,(a1)+
        move.l  a1,d0
        sub.l   a5,d0
        sub.w   #V_ITEMS,d0
        move.b  d0,V_COUNT(a5)
        rts

; item_at_cursor - out: a0 the entry of `items` of the chosen line, d0.w its place there      line_item - the same for the line d4.b (kept)
item_at_cursor:
        move.b  V_CURSOR(a5),d4
line_item:
        moveq   #0,d0
        move.b  d4,d0
        move.b  V_ITEMS(a5,d0.w),d0
        lsl.w   #3,d0
        lea     items(pc),a0
        adda.w  d0,a0
        rts

; draw_main - the whole screen      uses: d0-d7, a0-a1
draw_main:
        moveq   #PAGE_ROW,d0
        moveq   #LAST_ROW,d1
        bsr     clear_rows
        bsr     draw_lines
        bsr     draw_info
        lea     help_main(pc),a0
        bra     draw_help

; draw_lines - every line of the list      uses: d0-d7, a0-a1
draw_lines:
        moveq   #0,d4
.line:  cmp.b   V_CURSOR(a5),d4                 ; the chosen line last: its plate covers the empty rows of its neighbours
        beq     .next
        bsr     draw_line
.next:  addq.b  #1,d4
        cmp.b   V_COUNT(a5),d4
        blo     .line
        move.b  V_CURSOR(a5),d4

; draw_line - the line d4.b of the menu, on the plate if the cursor is there      uses: d0-d3, d5-d7, a0-a1 (keeps d4)
draw_line:
        move.w  d4,-(sp)
        moveq   #0,d3
        move.b  d4,d3
        add.w   d3,d3                           ; one row in two
        moveq   #0,d0
        move.b  V_MIDDLE(a5),d0
        add.w   d0,d3
        moveq   #0,d0
        move.b  V_COUNT(a5),d0
        sub.w   d0,d3                           ; the list stays in the middle of its place
        bsr     line_item
        move.l  (a0),-(sp)
        cmp.b   V_CURSOR(a5),d4
        beq     .chosen
        move.w  d3,d0
        subq.w  #1,d0
        move.w  d3,d1
        addq.w  #1,d1
        bsr     clear_rows
        move.w  #PAL_TEXT,d2
        bra     .label
.chosen:
        moveq   #PLATE_X,d0
        move.w  d3,d1
        subq.w  #1,d1
        move.w  d3,-(sp)
        moveq   #PLATE_W,d2
        moveq   #3,d3
        move.w  #PAL_PLATE|TILE_PLATE,d4
        move.w  #PAL_PLATE|TILE_PAPER+' ',d5
        bsr     box
        move.w  (sp)+,d3
        move.w  #PAL_PLATE,d2
.label: movea.l (sp)+,a0
        move.w  d3,d1
        bsr     text_centred
        move.w  (sp)+,d4
        rts

; draw_info - the frame that says what the ROM knows of the board and the cartridge      uses: d0-d7, a0-a1
draw_info:
        moveq   #INFO_X,d0
        moveq   #INFO_Y,d1
        moveq   #INFO_W,d2
        moveq   #INFO_H,d3
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bsr     box
        lea     info_labels(pc),a0
        bsr     text_list
        move.w  #PAL_PANEL,d2

        moveq   #VALUE_X,d0                     ; the board
        moveq   #INFO_BOARD,d1
        lea     word_arcade(pc),a0              ; always: the menu does not open on a home console
        bsr     text

        moveq   #VALUE_X,d0                     ; the region and the mode the game will be given
        moveq   #INFO_PLAYS,d1
        lea     region_names(pc),a0
        moveq   #0,d3
        move.b  V_REGION(a5),d3
        lsl.w   #3,d3                           ; eight bytes each
        adda.w  d3,a0
        bsr     text
        lea     word_and_home(pc),a0
        bsr     mode_given
        beq     .mode
        lea     word_and_arcade(pc),a0
.mode:  bsr     text_more

        moveq   #VALUE_X,d0                     ; the game: its name in the layout, or nothing to say
        moveq   #INFO_GAME,d1
        lea     word_no_cartridge(pc),a0
        tst.b   V_CART(a5)
        beq     text
        bsr     game_layout
        beq     .no_name
        moveq   #VALUE_X,d0
        moveq   #INFO_GAME,d1
        moveq   #LAYOUT_NAME,d3
        bsr     text_n
        bra     .number
.no_name:
        moveq   #VALUE_X,d0
        moveq   #INFO_GAME,d1
        lea     word_no_name(pc),a0
        bsr     text
.number:
        lea     info_opening(pc),a0             ; who shows the opening logo, each value after its label
        bsr     text_list
        move.w  #PAL_PANEL,d2
        lea     word_by_rom(pc),a0
        move.b  CART_EYECATCH,d3
        beq     .opening
        lea     word_by_game(pc),a0
        subq.b  #1,d3
        beq     .opening
        lea     word_none(pc),a0
.opening:
        bsr     text_more
        lea     info_number(pc),a0              ; the game's number
        bsr     text_list
        move.w  #PAL_PANEL,d2
        move.w  CART_NGH,d3
        bra     hex_word

; ---------------------------------------------------------------------------
; game_layout - the settings layout of the cartridge for the chosen region (spec/features/05, « Where the settings come from » rule 1)
; layout_of - the same for the region d2.b, when there is a cartridge
;   out:  a0    the layout, Z clear; Z set if there is none      uses: d0
; ---------------------------------------------------------------------------
game_layout:
        tst.b   V_CART(a5)
        beq     no_layout
        moveq   #0,d0
        move.b  V_REGION(a5),d0
        bra     layout_at
layout_of:
        moveq   #0,d0
        move.b  d2,d0
layout_at:
        add.w   d0,d0
        add.w   d0,d0
        lea     CART_DIP_TABLES,a0
        move.l  0(a0,d0.w),d0
        cmp.l   #CART_FIXED,d0
        blo     no_layout
        cmp.l   #CART_FIXED_END,d0
        blo     .found
        cmp.l   #CART_BANKED,d0
        blo     no_layout
        cmp.l   #CART_BANKED_END,d0
        bhs     no_layout
.found: movea.l d0,a0
        tst.l   d0                              ; not zero: found
        rts
no_layout:
        moveq   #0,d0
        rts

; ---------------------------------------------------------------------------
; draw_help - the row HELP_ROW: which button does what. A list of: a byte x, a word tile and palette, a string and its zero; then a byte $FF
;   in:   a0    the list      uses: d0-d3, a0-a1
; ---------------------------------------------------------------------------
draw_help:
        moveq   #HELP_ROW,d3
draw_buttons:                                   ; the same on the row d3.w
.next:  moveq   #0,d0
        move.b  (a0)+,d0
        cmp.b   #$FF,d0
        beq     .done
        move.w  d3,d1
        bsr     at
        moveq   #0,d0
        move.b  (a0)+,d0                        ; the tile's upper byte, then its lower one: the list has no alignment
        lsl.w   #8,d0
        move.b  (a0)+,d0
        move.w  d0,(a1)
        move.w  #PAL_DIM,d2
        bsr     text_more
        bra     .next
.done:  rts

; ================================================================ actions ===
; leave - start the game, or leave the menu when there is none
leave:  moveq   #1,d0
        rts

; restart - the machine starts again, as at power-on
restart:
        move.w  #$2700,sr
        jmp     SYSTEM_RESTART

; start_page - a screen of the menu: the rows under the header empty, and its title, the label of the chosen line
; start_named_page - the same with the title a0      uses: d0-d2, a0-a1
start_page:
        bsr     item_at_cursor
        movea.l (a0),a0
start_named_page:
        move.l  a0,-(sp)
        moveq   #PAGE_ROW,d0
        moveq   #LAST_ROW,d1
        bsr     clear_rows
        movea.l (sp)+,a0
        moveq   #TITLE_ROW,d1
        move.w  #PAL_TITLE,d2
        bra     text_centred

; =================================================================== words ===
label_start:            dc.b    'Start the game',0
label_leave:            dc.b    'Leave the menu',0
label_region:           dc.b    'Region and mode',0
label_settings:         dc.b    'Game settings',0
label_tests:            dc.b    'Hardware tests',0
label_restart:          dc.b    'Restart the machine',0
label_about:            dc.b    'About this ROM',0
label_colours:          dc.b    'Colours',0
label_crosshatch:       dc.b    'Crosshatch',0
label_inputs:           dc.b    'Inputs and switches',0
label_sound:            dc.b    'Sound',0
label_square_1:         dc.b    'Square wave 1',0
label_square_2:         dc.b    'Square wave 2',0
label_square_3:         dc.b    'Square wave 3',0
label_fm_left:          dc.b    'FM tone, left',0
label_fm_right:         dc.b    'FM tone, right',0
label_fm_both:          dc.b    'FM tone, both',0

info_labels:            dc.b    LABEL_X,INFO_GAME,PAL_LABEL>>12,'Game',0
                        dc.b    LABEL_X,INFO_BOARD,PAL_LABEL>>12,'Board',0
                        dc.b    LABEL_X,INFO_PLAYS,PAL_LABEL>>12,'Plays',0
                        dc.b    $FF
info_opening:           dc.b    RIGHT_X,INFO_BOARD,PAL_LABEL>>12,'Intro ',0
                        dc.b    $FF
info_number:            dc.b    NUMBER_X,INFO_GAME,PAL_LABEL>>12,'No ',0
                        dc.b    $FF
word_arcade:            dc.b    'arcade',0
word_and_arcade:        dc.b    ', arcade',0
word_and_home:          dc.b    ', home',0
region_names:           dc.b    'Japan',0,0,0
                        dc.b    'USA',0,0,0,0,0
                        dc.b    'Europe',0,0
word_no_cartridge:      dc.b    'no cartridge',0
word_no_name:           dc.b    'gives no name',0
word_by_rom:            dc.b    'by ROM',0
word_by_game:           dc.b    'by game',0
word_none:              dc.b    'none',0

help_main:              dc.b    3,(PAL_BUTTONS|TILE_UP_DOWN)>>8,TILE_UP_DOWN&$FF,' Choose',0
                        dc.b    14,(PAL_BUTTONS|TILE_A)>>8,TILE_A&$FF,' OK',0
                        dc.b    35-VERSION_SIZE,PAL_BUTTONS>>8,TILE_BLANK,' '
                        MENU_VERSION
                        dc.b    0
                        dc.b    $FF
help_back:              dc.b    3,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
                        dc.b    $FF
                        even
