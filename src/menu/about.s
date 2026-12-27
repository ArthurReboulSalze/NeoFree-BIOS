; about.s - « About this ROM » (spec/features/02), and forgetting what the ROM keeps (spec/features/05, « Keeping the values »).
; MIT licence, see ../../LICENSE.
;
; Rows: 9 the title    11-17 what this ROM is    19-23 what it keeps on this board    26 the question    28 the buttons

ABOUT_Y         equ 11
ABOUT_H         equ 7
KEPT_Y          equ 19
KEPT_H          equ 5
KEPT_X          equ LABEL_X+21
ASK_ROW         equ 26

; ---------------------------------------------------------------------------
; about_screen - an action of the main screen      out: d0.b = 0: back to it      uses: every register but A5
; ---------------------------------------------------------------------------
about_screen:
        bsr     start_page
        moveq   #INFO_X,d0
        moveq   #ABOUT_Y,d1
        moveq   #INFO_W,d2
        moveq   #ABOUT_H,d3
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bsr     box
        lea     about_words(pc),a0
        bsr     text_list
.show:  bsr     draw_kept
        lea     help_about(pc),a0
        bsr     .help
.frame: bsr     next_frame
        btst    #P_B,d0
        bne     .back
        btst    #P_C,d0
        beq     .frame

        moveq   #ASK_ROW,d1                     ; the question
        move.w  #PAL_TITLE,d2
        lea     word_forget(pc),a0
        bsr     text_centred
        lea     help_forget(pc),a0
        bsr     .help
.ask:   bsr     next_frame
        btst    #P_B,d0
        bne     .no
        btst    #P_A,d0
        beq     .ask
        bsr     forget_all
.no:    moveq   #ASK_ROW,d0
        moveq   #ASK_ROW,d1
        bsr     clear_rows
        bra     .show
.back:  moveq   #0,d0
        rts
.help:  move.l  a0,-(sp)
        moveq   #HELP_ROW,d0
        moveq   #HELP_ROW,d1
        bsr     clear_rows
        movea.l (sp)+,a0
        bra     draw_help

draw_kept:                                      ; the second frame      uses: d0-d7, a0-a2
        moveq   #INFO_X,d0
        moveq   #KEPT_Y,d1
        moveq   #INFO_W,d2
        moveq   #KEPT_H,d3
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bsr     box
        lea     kept_words(pc),a0
        bsr     text_list
        bsr     saved_choices                   ; the region and the mode: the player's, or the defaults
        move.b  d2,d4
        move.b  d3,d5
        bsr     default_choices
        lea     word_default(pc),a0
        cmp.b   d2,d4
        bne     .chosen
        cmp.b   d3,d5
        beq     .choices
.chosen:
        lea     word_chosen(pc),a0
.choices:
        moveq   #KEPT_X,d0
        moveq   #KEPT_Y+2,d1
        move.w  #PAL_PANEL,d2
        bsr     text
        bsr     count_entries
        moveq   #KEPT_X,d0
        moveq   #KEPT_Y+3,d1
        bsr     at
        move.w  d4,d3
        bra     decimal_word

about_words:
        dc.b    LABEL_X,ABOUT_Y+1,PAL_PANEL>>12,'NeoFree BIOS',0
        dc.b    LABEL_X+30-VERSION_SIZE,ABOUT_Y+1,PAL_LABEL>>12
        MENU_VERSION
        dc.b    0
        dc.b    LABEL_X,ABOUT_Y+3,PAL_LABEL>>12,'A system ROM written from',0
        dc.b    LABEL_X,ABOUT_Y+4,PAL_LABEL>>12,'scratch, free for every board.',0
        dc.b    LABEL_X,ABOUT_Y+5,PAL_LABEL>>12,'MIT licence: use it, change it.',0
        dc.b    $FF
kept_words:
        dc.b    LABEL_X,KEPT_Y+1,PAL_PANEL>>12,'Kept on this board',0
        dc.b    LABEL_X,KEPT_Y+2,PAL_LABEL>>12,'Region and mode',0
        dc.b    LABEL_X,KEPT_Y+3,PAL_LABEL>>12,'Game settings kept',0
        dc.b    $FF
word_default:           dc.b    'default',0
word_chosen:            dc.b    'chosen',0
word_forget:            dc.b    'Forget all of it?',0
help_about:
        dc.b    3,(PAL_BUTTONS|TILE_C)>>8,TILE_C&$FF,' Forget all',0
        dc.b    31,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
help_forget:
        dc.b    3,(PAL_BUTTONS|TILE_A)>>8,TILE_A&$FF,' Yes, forget',0
        dc.b    31,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' No',0
        dc.b    $FF
        even
