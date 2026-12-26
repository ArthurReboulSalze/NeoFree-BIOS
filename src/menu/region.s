; region.s - the screen « Region and mode » (spec/features/03). MIT licence, see ../../LICENSE.
;
; Rows: 9 the title    11-17 the region    18-24 the mode    26 when it applies    28 the buttons
; The value in effect lies on a plate: blue in the frame the player is in, an outline in the other. A change is kept when the player goes back.
; When the program that runs the game holds Home (KIND_HELD, spec/v5/80 §4) the player stays in the region's frame: the mode's says who set it, and
; the mode saved is left as it is.

REGION_Y        equ 11                  ; the two frames, seven rows each: the name and the default, the values, a remark
MODE_Y          equ 18
CHOICE_H        equ 7
OPTION_W        equ 10                  ; the plate of a value

; ---------------------------------------------------------------------------
; region_screen - an action of the main screen      out: d0.b = 0: back to it      uses: every register but A5
; ---------------------------------------------------------------------------
region_screen:
        clr.b   V_ROW(a5)
        bsr     start_page
        lea     region_when(pc),a0
        bsr     text_list
        lea     help_region(pc),a0
        tst.b   V_KIND(a5)
        beq     .help
        lea     help_region_only(pc),a0
.help:  bsr     draw_help
.show:  bsr     draw_choices
.frame: bsr     next_frame
        btst    #P_B,d0
        bne     .back
        btst    #P_C,d0
        bne     .defaults
        moveq   #1,d3
        btst    #P_RIGHT,d0
        bne     .step
        btst    #P_A,d0
        bne     .step
        moveq   #-1,d3
        btst    #P_LEFT,d0
        bne     .step
        and.w   #1<<P_UP|1<<P_DOWN,d0
        beq     .frame
        tst.b   V_KIND(a5)
        bne     .frame
        eor.b   #1,V_ROW(a5)                    ; two frames: up and down both go to the other
        bra     .show

.step:  tst.b   V_ROW(a5)
        bne     .mode
        add.b   V_REGION(a5),d3
        bpl     .above
        moveq   #REGION_EUROPE,d3               ; the ends meet
.above: cmp.b   #REGION_EUROPE,d3
        bls     .region
        moveq   #REGION_JAPAN,d3
.region:
        move.b  d3,V_REGION(a5)
        bra     .show
.mode:  eor.b   #MODE_ARCADE,V_MODE(a5)
        bra     .show

.defaults:
        bsr     default_choices
        move.b  d2,V_REGION(a5)
        tst.b   V_KIND(a5)
        bne     .show
        move.b  d3,V_MODE(a5)
        bra     .show

.back:  bsr     save_choices
        moveq   #0,d0
        rts

; draw_choices - the two frames      uses: d0-d7, a0-a2
draw_choices:
        lea     region_words(pc),a2
        moveq   #REGION_Y,d1
        moveq   #0,d4
        move.b  V_REGION(a5),d4
        tst.b   V_ROW(a5)
        seq     d5                              ; d5.b not zero: the player is in this frame
        bsr     draw_choice
        lea     mode_words(pc),a2
        tst.b   V_KIND(a5)
        beq     .words
        lea     mode_words_held(pc),a2
.words: moveq   #MODE_Y,d1
        moveq   #0,d4
        bsr     mode_given
        bne     .mode
        moveq   #1,d4
.mode:  tst.b   V_ROW(a5)
        sne     d5
        ; and the second frame

; draw_choice - one frame      in: a2 its words (region_words), d1.w its first row, d4.w the value in effect, d5.b not zero with the player
;                              uses: d0-d7, a0-a2
draw_choice:
        move.w  d4,-(sp)
        move.b  d5,-(sp)
        moveq   #INFO_X,d0
        moveq   #INFO_W,d2
        moveq   #CHOICE_H,d3
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bsr     box                             ; keeps d4, d5
        movea.l a2,a0
        bsr     text_list                       ; the name, the default, the remark
        move.b  (sp)+,d5
        move.w  (sp)+,d4
        movea.l a0,a2
.value: moveq   #0,d0                           ; the values: x, y, the string
        move.b  (a2)+,d0
        cmp.b   #$FF,d0
        beq     .done
        moveq   #0,d1
        move.b  (a2)+,d1
        move.w  #PAL_LABEL,d2
        dbra    d4,.word                        ; counts down to the value in effect
        movem.l d0-d1/d4-d5,-(sp)
        subq.w  #1,d1
        moveq   #OPTION_W,d2
        moveq   #3,d3
        move.w  #PAL_FRAME|TILE_FRAME_IN,d4
        tst.b   d5
        beq     .outline
        move.w  #PAL_PLATE|TILE_PLATE_IN,d4
        move.w  #PAL_PLATE|TILE_PAPER+' ',d5
        bra     .plate
.outline:
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
.plate: bsr     box
        movem.l (sp)+,d0-d1/d4-d5
        move.w  #PAL_PLATE,d2
        tst.b   d5
        bne     .word
        move.w  #PAL_PANEL,d2
.word:  addq.w  #2,d0
        movea.l a2,a0
        bsr     text
        movea.l a0,a2
        bra     .value
.done:  rts

; Each frame: a list for text_list, then its values: the x and the text row of the plate, the word. The word starts two columns in.
region_words:
        dc.b    LABEL_X,REGION_Y+1,PAL_PANEL>>12,'Region',0
        dc.b    LABEL_X+16,REGION_Y+1,PAL_LABEL>>12,'default Europe',0
        dc.b    LABEL_X,REGION_Y+5,PAL_LABEL>>12,'Some games change language.',0
        dc.b    $FF
        dc.b    4,REGION_Y+3,'Japan',0
        dc.b    15,REGION_Y+3,' USA',0
        dc.b    26,REGION_Y+3,'Europe',0
        dc.b    $FF
mode_words:
        dc.b    LABEL_X,MODE_Y+1,PAL_PANEL>>12,'Mode',0
        dc.b    LABEL_X+16,MODE_Y+1,PAL_LABEL>>12,'default arcade',0
        dc.b    LABEL_X,MODE_Y+5,PAL_LABEL>>12,'Home: no coin, press Start.',0
        dc.b    $FF
        dc.b    9,MODE_Y+3,'Arcade',0
        dc.b    21,MODE_Y+3,' Home',0
        dc.b    $FF
mode_words_held:
        dc.b    LABEL_X,MODE_Y+1,PAL_PANEL>>12,'Mode',0
        dc.b    LABEL_X,MODE_Y+5,PAL_LABEL>>12,'Set by the program you use.',0
        dc.b    $FF
        dc.b    9,MODE_Y+3,'Arcade',0
        dc.b    21,MODE_Y+3,' Home',0
        dc.b    $FF
region_when:
        dc.b    2,26,PAL_DIM>>12,'Kept for all games when you go back.',0
        dc.b    $FF
help_region:
        dc.b    1,(PAL_BUTTONS|TILE_UP_DOWN)>>8,TILE_UP_DOWN&$FF,' Line',0
help_region_only:
        dc.b    10,(PAL_BUTTONS|TILE_LEFT_RIGHT)>>8,TILE_LEFT_RIGHT&$FF,' Change',0
        dc.b    21,(PAL_BUTTONS|TILE_C)>>8,TILE_C&$FF,' Defaults',0
        dc.b    33,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
        even
