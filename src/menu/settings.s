; settings.s - the screen « Game settings » (spec/features/05): the cartridge's own settings. MIT licence, see ../../LICENSE.
;
; Rows: 9 the title and the game's name    11-24 the settings, one row each, or one in two when there is room    26 a remark    28 the buttons
; With more than twelve settings the frame has two rows more, and the remark goes down.
; The cartridge's layout: its name, six bytes of special settings, ten of simple ones, then the strings [W-029; spec/observations/
; soft-dip-layouts.md]. A line is known by the place of its value among the game's 16 bytes: 0 and 2 the times, 4 and 5 the counts, 6 to 15
; the simple settings. The layout is read byte by byte: nothing says that it starts at an even address.

LAYOUT_VALUES   equ 16                  ; the defaults: the six special bytes, then default << 4 | number of choices
LAYOUT_STRINGS  equ 32
STRING_SIZE     equ 12
SIMPLE          equ 6                   ; the first simple setting among the 16 bytes
COUNT_1         equ 4
COUNT_2         equ 5
UNUSED          equ $FF
MOST_MINUTES    equ $29                 ; BCD [W-029]
MOST_SECONDS    equ $59
SETTINGS_Y      equ 11
SETTINGS_ROWS   equ 12                  ; the rows in the frame, two more when there are more settings
NAME_X          equ 6
VALUE_COLUMN    equ 21

; ---------------------------------------------------------------------------
; settings_screen - an action of the main screen      out: d0.b = 0: back to it      uses: every register but A5
; ---------------------------------------------------------------------------
settings_screen:
        moveq   #PAGE_ROW,d0
        moveq   #LAST_ROW,d1
        bsr     clear_rows
        moveq   #NAME_X,d0
        moveq   #TITLE_ROW,d1
        move.w  #PAL_TITLE,d2
        lea     label_settings(pc),a0
        bsr     text
        bsr     game_layout                     ; there is one: the line is shown only then
        move.l  a0,V_LAYOUT(a5)
        lea     V_DEFAULTS(a5),a1
        bsr     default_values
        lea     V_VALUES(a5),a1
        move.b  V_REGION(a5),d2
        bsr     load_settings                   ; the values kept for this game, or its defaults
        tst.b   d4
        bne     .kept
        bsr     take_defaults
.kept:  movea.l V_LAYOUT(a5),a0
        moveq   #VALUE_COLUMN,d0
        moveq   #TITLE_ROW,d1
        move.w  #PAL_TEXT,d2
        moveq   #LAYOUT_VALUES,d3
        bsr     text_n
        bsr     list_settings
        moveq   #INFO_X,d0
        moveq   #SETTINGS_Y,d1
        moveq   #INFO_W,d2
        moveq   #2,d3
        add.b   V_HEIGHT(a5),d3
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bsr     box
        move.b  #-1,V_ROW(a5)
        tst.b   V_LINES(a5)
        beq     .empty
        lea     word_not_default(pc),a0
        moveq   #3,d0
        moveq   #SETTINGS_Y+3,d1
        add.b   V_HEIGHT(a5),d1
        cmp.w   #HELP_ROW,d1
        blo     .remark
        moveq   #HELP_ROW-1,d1
.remark:
        move.w  #PAL_DIM,d2
        bsr     text
        moveq   #1,d3
        bsr     next_setting
        bsr     draw_settings
        bra     .help
.empty: lea     word_no_settings(pc),a0
        moveq   #SETTINGS_Y+7,d1
        move.w  #PAL_PANEL,d2
        bsr     text_centred
        lea     help_back(pc),a0
        bsr     draw_help
.wait:  bsr     next_frame
        btst    #P_B,d0
        beq     .wait
        moveq   #0,d0
        rts

.help:  bsr     setting_help
.frame: bsr     next_frame
        btst    #P_B,d0
        bne     .back
        btst    #P_C,d0
        bne     .defaults
        moveq   #-1,d3
        btst    #P_UP,d0
        bne     .move
        btst    #P_LEFT,d0
        bne     .step
        moveq   #1,d3
        btst    #P_DOWN,d0
        bne     .move
        btst    #P_RIGHT,d0
        bne     .step
        btst    #P_A,d0
        beq     .frame
        bsr     current_setting
        cmp.w   #COUNT_1,d1                     ; A: a time's minutes, or as Right
        bhs     .step
        lea     V_VALUES(a5),a0
        moveq   #MOST_MINUTES,d2
        bsr     bcd_step
        bra     .changed
.step:  bsr     step_setting
.changed:
        moveq   #0,d4
        move.b  V_ROW(a5),d4
        bsr     draw_setting
        bra     .frame

.move:  move.b  V_ROW(a5),d4
        move.w  d4,-(sp)
        bsr     next_setting
        move.w  (sp)+,d4                        ; the old line, then the new one
        and.w   #$00FF,d4
        bsr     draw_setting
        moveq   #0,d4
        move.b  V_ROW(a5),d4
        bsr     draw_setting
        bra     .help

.defaults:
        bsr     take_defaults
        bsr     draw_settings
        bra     .frame

.back:  bsr     save_settings
        moveq   #0,d0
        rts

take_defaults:                                  ; uses: a0-a1
        lea     V_DEFAULTS(a5),a0
        lea     V_VALUES(a5),a1
        move.l  (a0)+,(a1)+
        move.l  (a0)+,(a1)+
        move.l  (a0)+,(a1)+
        move.l  (a0)+,(a1)+
        rts

; ---------------------------------------------------------------------------
; default_values - the 16 bytes a game reads, all at their defaults: the special bytes as they are, the upper half of each simple one
;   in:   a0 the layout, a1 the 16 bytes      uses: d0-d1, a0-a1
; ---------------------------------------------------------------------------
default_values:
        lea     LAYOUT_VALUES(a0),a0
        moveq   #SIMPLE-1,d1
.special:
        move.b  (a0)+,(a1)+
        dbra    d1,.special
        moveq   #16-SIMPLE-1,d1
.simple:
        move.b  (a0)+,d0
        lsr.b   #4,d0
        move.b  d0,(a1)+
        dbra    d1,.simple
        rts

; ---------------------------------------------------------------------------
; list_settings - the lines of the screen: V_TABLE (for each its place among the 16 bytes, then the address of its name), V_LINES, and
; where they go: V_TOP, V_STEP, V_HEIGHT      uses: d0-d3, a0-a2
; ---------------------------------------------------------------------------
list_settings:
        movea.l V_LAYOUT(a5),a0
        lea     LAYOUT_STRINGS(a0),a2
        lea     LAYOUT_VALUES(a0),a0
        lea     V_TABLE(a5),a1
        clr.b   V_LINES(a5)
        moveq   #0,d1                           ; the two times: unused when both bytes are $FF
.time:  move.b  0(a0,d1.w),d0
        and.b   1(a0,d1.w),d0
        cmp.b   #UNUSED,d0
        beq     .no_time
        bsr     .special
.no_time:
        addq.w  #2,d1
        cmp.w   #COUNT_1,d1
        bne     .time
.count: cmp.b   #UNUSED,0(a0,d1.w)
        beq     .no_count
        bsr     .special
.no_count:
        addq.w  #1,d1
        cmp.w   #SIMPLE,d1
        bne     .count

        moveq   #16,d2                          ; the simple settings, up to the last that has choices
.last:  subq.w  #1,d2
        cmp.w   #SIMPLE,d2
        blo     .places
        moveq   #$0F,d0
        and.b   0(a0,d2.w),d0
        beq     .last
.simple:
        bsr     .special                        ; its name
        moveq   #$0F,d0
        and.b   0(a0,d1.w),d0
        mulu    #STRING_SIZE,d0                 ; its choices
        adda.l  d0,a2
        addq.w  #1,d1
        cmp.w   d2,d1
        bls     .simple

.places:                                        ; one row in two when they fit, in the middle of the frame
        moveq   #0,d0
        move.b  V_LINES(a5),d0
        moveq   #SETTINGS_ROWS,d2               ; d2 = the rows of the frame
        cmp.w   d2,d0
        bls     .height
        moveq   #MAX_SETTINGS,d2
.height:
        move.b  d2,V_HEIGHT(a5)
        moveq   #1,d1
        cmp.w   #SETTINGS_ROWS/2,d0
        bhi     .top
        moveq   #2,d1
        add.w   d0,d0
.top:   move.b  d1,V_STEP(a5)
        move.w  d2,d1
        addq.w  #1,d1
        sub.w   d0,d1
        lsr.w   #1,d1
        add.w   #SETTINGS_Y+1,d1
        move.b  d1,V_TOP(a5)
        rts
.special:                                       ; one line more, whose name is the string a2
        move.w  d1,(a1)+
        move.l  a2,(a1)+
        lea     STRING_SIZE(a2),a2
        addq.b  #1,V_LINES(a5)
        rts

; ---------------------------------------------------------------------------
; setting_at - the line d4.w      current_setting - the chosen one
;   out:  d1.w  its place among the 16 bytes      a2  its name      d2.w  its number of choices (a simple setting)
;   uses: a0
; ---------------------------------------------------------------------------
current_setting:
        moveq   #0,d4
        move.b  V_ROW(a5),d4
setting_at:
        move.w  d4,d1
        add.w   d1,d1
        add.w   d4,d1
        add.w   d1,d1                           ; six bytes a line
        lea     V_TABLE(a5),a0
        adda.w  d1,a0
        move.w  (a0)+,d1
        movea.l (a0),a2
        movea.l V_LAYOUT(a5),a0
        moveq   #$0F,d2
        and.b   LAYOUT_VALUES(a0,d1.w),d2
        rts

; next_setting - the cursor to the next line (d3 = 1) or the one before (-1); the ends meet; a line with no choice (a game's page break) is
; passed over: the last line always has one      uses: d0-d2, d4, a0, a2
next_setting:
        move.b  V_ROW(a5),d0
        add.b   d3,d0
        bpl     .above
        move.b  V_LINES(a5),d0
        subq.b  #1,d0
.above: cmp.b   V_LINES(a5),d0
        blo     .there
        moveq   #0,d0
.there: move.b  d0,V_ROW(a5)
        bsr     current_setting
        cmp.w   #SIMPLE,d1
        blo     .done
        tst.w   d2
        beq     next_setting
.done:  rts

; ---------------------------------------------------------------------------
; step_setting - the chosen setting one step on (d3 = 1) or back (-1); the ends meet. For a time: its seconds      uses: d0-d2, d4, a0, a2
; ---------------------------------------------------------------------------
step_setting:
        bsr     current_setting
        lea     V_VALUES(a5),a0
        cmp.w   #COUNT_1,d1
        blo     .time
        moveq   #0,d4                           ; d4 = the lowest value, d2 = the highest
        cmp.w   #SIMPLE,d1
        bhs     .simple
        moveq   #100,d2
        cmp.w   #COUNT_2,d1
        beq     .range
        moveq   #1,d4
        moveq   #99,d2
        bra     .range
.simple:
        subq.w  #1,d2
.range: moveq   #0,d0
        move.b  0(a0,d1.w),d0
        add.w   d3,d0
        cmp.w   d4,d0
        blt     .highest
        cmp.w   d2,d0
        ble     .set
        move.w  d4,d0
        bra     .set
.highest:
        move.w  d2,d0
.set:   move.b  d0,0(a0,d1.w)
        rts
.time:  addq.w  #1,d1
        moveq   #MOST_SECONDS,d2

; bcd_step - the BCD byte at a0 + d1.w one step on (d3 = 1) or back (-1), between 0 and d2.b; the ends meet      uses: d0, d4
bcd_step:
        move.b  0(a0,d1.w),d0
        move.b  d0,d4
        and.b   #$0F,d4
        tst.b   d3
        bmi     .back
        cmp.b   d2,d0
        bhs     .lowest
        addq.b  #1,d0
        cmp.b   #9,d4
        blo     .set
        addq.b  #6,d0
        bra     .set
.lowest:
        moveq   #0,d0
        bra     .set
.back:  tst.b   d0
        beq     .highest
        subq.b  #1,d0
        tst.b   d4
        bne     .set
        subq.b  #6,d0
        bra     .set
.highest:
        move.b  d2,d0
.set:   move.b  d0,0(a0,d1.w)
        rts

; ---------------------------------------------------------------------------
; draw_settings - every line      draw_setting - the line d4.w: on a blue row if the cursor is there; its value white when it is not the
; game's default      uses: d0-d7, a0-a2 (draw_setting keeps d4)
; ---------------------------------------------------------------------------
draw_settings:
        moveq   #0,d4
.line:  bsr     draw_setting
        addq.w  #1,d4
        cmp.b   V_LINES(a5),d4
        blo     .line
        rts

draw_setting:
        move.w  d4,-(sp)
        moveq   #0,d5                           ; d5 = the row
        move.b  V_STEP(a5),d5
        mulu    d4,d5
        moveq   #0,d0
        move.b  V_TOP(a5),d0
        add.w   d0,d5
        bsr     setting_at
        move.w  d1,d6                           ; d6 = its place among the 16 bytes
        move.w  d2,d7
        move.w  #PAL_PANEL,d4                   ; d4 = the palette of the name
        move.b  1(sp),d0
        cmp.b   V_ROW(a5),d0
        bne     .paper
        move.w  #PAL_PLATE,d4
.paper: moveq   #INFO_X+1,d0
        move.w  d5,d1
        bsr     at
        move.w  d4,d0
        add.w   #TILE_PAPER+' ',d0
        moveq   #INFO_W-2-1,d1
.cell:  move.w  d0,(a1)
        nop
        dbra    d1,.cell
        moveq   #NAME_X,d0
        move.w  d5,d1
        move.w  d4,d2
        moveq   #STRING_SIZE,d3
        movea.l a2,a0
        bsr     text_n

        cmp.w   #SIMPLE,d6
        blo     .value
        tst.w   d7
        beq     .done                           ; a page break: its name alone
.value: cmp.w   #PAL_PLATE,d4
        bne     .colour
        cmp.w   #SIMPLE,d6
        blo     .arrows
        subq.w  #1,d7
        beq     .print                          ; one choice: nothing to change
.arrows:
        moveq   #VALUE_COLUMN-2,d0
        move.w  d5,d1
        bsr     at
        move.w  #PAL_PLATE|TILE_PAPER+'<',(a1)
        moveq   #VALUE_COLUMN+STRING_SIZE+1,d0
        bsr     at
        move.w  #PAL_PLATE|TILE_PAPER+'>',(a1)
        bra     .print
.colour:
        bsr     is_default
        bne     .print
        move.w  #PAL_LABEL,d4
.print: moveq   #VALUE_COLUMN,d0
        move.w  d5,d1
        bsr     at
        move.w  d4,d2
        lea     V_VALUES(a5),a0
        moveq   #0,d0
        move.b  0(a0,d6.w),d0
        cmp.w   #SIMPLE,d6
        blo     .special
        addq.w  #1,d0                           ; the string of the choice, after the name
        mulu    #STRING_SIZE,d0
        lea     0(a2,d0.l),a0
        moveq   #STRING_SIZE,d3
.choice:
        move.b  (a0)+,d0
        bsr     put_char
        subq.w  #1,d3
        bne     .choice
        bra     .done
.special:
        cmp.w   #COUNT_1,d6
        blo     .time
        beq     .number
        lea     word_no_limit(pc),a0
        cmp.w   #100,d0
        beq     .word
        lea     word_none(pc),a0
        tst.w   d0
        beq     .word
.number:
        divu    #10,d0                          ; at most two digits
        move.l  d0,d3
        tst.w   d0
        beq     .units
        add.b   #'0',d0
        bsr     put_char
.units: swap    d3
        move.w  d3,d0
        add.b   #'0',d0
        bsr     put_char
        bra     .done
.word:  bsr     text_more
        bra     .done
.time:  move.b  1(a0,d6.w),-(sp)
        bsr     two_digits
        moveq   #':',d0
        bsr     put_char
        move.b  (sp)+,d0
        bsr     two_digits
.done:  move.w  (sp)+,d4
        rts

two_digits:                                     ; the BCD byte d0.b      uses: d0, d3
        move.b  d0,d3
        lsr.b   #4,d0
        add.b   #'0',d0
        bsr     put_char
        moveq   #$0F,d0
        and.b   d3,d0
        add.b   #'0',d0
        bra     put_char

is_default:                                     ; is the value at the place d6.w the game's default?      out: Z set if yes      uses: d0, a0
        lea     V_VALUES(a5),a0
        move.b  0(a0,d6.w),d0
        cmp.b   V_DEFAULTS-V_VALUES(a0,d6.w),d0
        bne     .done
        cmp.w   #COUNT_1,d6
        bhs     .same
        move.b  1(a0,d6.w),d0                   ; a time: its seconds too
        cmp.b   V_DEFAULTS-V_VALUES+1(a0,d6.w),d0
.done:  rts
.same:  moveq   #0,d0
        rts

setting_help:                                   ; the buttons for the chosen line      uses: d0-d2, d4, a0-a2
        moveq   #HELP_ROW,d0
        moveq   #HELP_ROW,d1
        bsr     clear_rows
        bsr     current_setting
        lea     help_setting(pc),a0
        cmp.w   #COUNT_1,d1
        bhs     draw_help
        lea     help_time(pc),a0
        bra     draw_help

word_not_default:       dc.b    'A white value is not the default.',0
word_no_settings:       dc.b    'This game has no settings.',0
word_no_limit:          dc.b    'no limit',0
help_setting:
        dc.b    1,(PAL_BUTTONS|TILE_UP_DOWN)>>8,TILE_UP_DOWN&$FF,' Line',0
        dc.b    10,(PAL_BUTTONS|TILE_LEFT_RIGHT)>>8,TILE_LEFT_RIGHT&$FF,' Change',0
        dc.b    21,(PAL_BUTTONS|TILE_C)>>8,TILE_C&$FF,' Defaults',0
        dc.b    33,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
help_time:
        dc.b    1,(PAL_BUTTONS|TILE_UP_DOWN)>>8,TILE_UP_DOWN&$FF,' Line',0
        dc.b    8,(PAL_BUTTONS|TILE_LEFT_RIGHT)>>8,TILE_LEFT_RIGHT&$FF,' Secs',0
        dc.b    15,(PAL_BUTTONS|TILE_A)>>8,TILE_A&$FF,' Mins',0
        dc.b    22,(PAL_BUTTONS|TILE_C)>>8,TILE_C&$FF,' Defaults',0
        dc.b    33,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
        even
