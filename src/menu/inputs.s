; inputs.s - the test of the inputs and switches (spec/features/04, « Inputs and switches »). MIT licence, see ../../LICENSE.
;
; Rows: 9 the title    11-15 the two players    16-27 the board: coins, switches, slots, card, the last press    28 the way back
; Every input our ROM can read is shown, on a blue plate while it is on. Each button is under test, so B goes back only when it is held.
; Select is shown in Home mode, where the core gives it to the games (spec/v5/70 §5); in Arcade mode the screen says that there is none.
; Nothing is written but the picture and the coin lockouts, released while the switches are shown and engaged again at the end (spec/v5/60 §2: the core
; releases them before the game): no credit, no coin counter.

INPUTS_Y        equ 11                  ; the two players' frames
INPUTS_H        equ 5
PLAYER_W        equ 17
PLAYER_1_X      equ INFO_X
PLAYER_2_X      equ INFO_X+PLAYER_W
BOARD_Y         equ 16                  ; the board's frame
BOARD_H         equ 12
BOARD_COINS     equ BOARD_Y+1
BOARD_DIPS      equ BOARD_Y+3           ; four rows of two
BOARD_TYPE      equ BOARD_Y+8
BOARD_CARD      equ BOARD_Y+9
BOARD_LAST      equ BOARD_Y+10
HOLD_ROW        equ HELP_ROW
HOLD_FRAMES     equ 120                 ; two seconds; less than HOLD_STUCK
HOLD_STUCK      equ $FF
RIGHT_COLUMN    equ 21
MOST_PRESSES    equ 99

SLOTS_BIT       equ 6                   ; of REG_SYSTYPE: 0 = one or two slots, 1 = four or six [W-002]
CARD_BITS       equ $30                 ; of REG_STATUS_B: both 0 = a card is in [W-002]
SELECT_P1       equ 1                   ; of REG_STATUS_B, beside the Starts [W-002]
SELECT_P2       equ 3
CARD_LOCKED     equ 6                   ; 1 = it is write-protected [W-002]

; An input: a byte register number, a byte bit, a byte x, a byte y, a byte group, a string and its zero. The character 1 to 4 is an arrow.
; Group 0: a switch that stays (not counted as a press); 1 and 2: player 1's and 2's; 3: the cabinet's.
R_P1            equ 0
R_P2            equ 1
R_STATUS_A      equ 2
R_STATUS_B      equ 3
R_SYSTYPE       equ 4
R_DIPSW         equ 5
REGISTERS       equ 6

; ---------------------------------------------------------------------------
; inputs_screen - a test      uses: every register but A5
; ---------------------------------------------------------------------------
inputs_screen:
        bsr     start_page
        move.b  d0,REG_RESETCL1
        move.b  d0,REG_RESETCL2
        moveq   #PLAYER_1_X,d0
        bsr     .player
        moveq   #PLAYER_2_X,d0
        bsr     .player
        moveq   #INFO_X,d0
        moveq   #BOARD_Y,d1
        moveq   #INFO_W,d2
        moveq   #BOARD_H,d3
        bsr     .frame_box
        lea     inputs_words(pc),a0
        bsr     text_list
        bsr     mode_given
        beq     .words
        lea     no_select(pc),a0
        bsr     text_list
.words: move.w  #HOLD_STUCK<<8|HOLD_STUCK,V_HOLD(a5)
        clr.b   V_PRESSES(a5)
        clr.l   V_LAST(a5)
        bsr     read_inputs                     ; what is on already is not a press
        lea     V_INPUTS(a5),a0
        move.l  (a0),V_BEFORE(a5)
        move.w  4(a0),V_BEFORE+4(a5)
        bsr     draw_inputs

.frame: bsr     next_frame
        bsr     read_inputs
        bsr     count_presses
        bsr     draw_inputs
        lea     V_INPUTS+R_P1(a5),a0            ; B held by one player: from a press seen here, not a contact stuck since before
        lea     V_HOLD(a5),a1
        moveq   #2-1,d1
.hold:  btst    #P_B,(a0)+
        bne     .down
        clr.b   (a1)
        bra     .next
.down:  cmp.b   #HOLD_STUCK,(a1)
        beq     .next
        addq.b  #1,(a1)
        cmp.b   #HOLD_FRAMES,(a1)
        bhs     .back
.next:  addq.l  #1,a1
        dbra    d1,.hold
        bra     .frame
.back:  move.b  d0,REG_SETCL1
        move.b  d0,REG_SETCL2
        moveq   #0,d0
        rts

.player:
        moveq   #INPUTS_Y,d1
        moveq   #PLAYER_W,d2
        moveq   #INPUTS_H,d3
.frame_box:
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bra     box

; read_inputs - V_INPUTS: the six registers, 1 = on      uses: d0, a0
read_inputs:
        lea     V_INPUTS(a5),a0
        move.b  REG_P1CNT,d0
        not.b   d0
        move.b  d0,(a0)+
        move.b  REG_P2CNT,d0
        not.b   d0
        move.b  d0,(a0)+
        move.b  REG_STATUS_A,d0
        not.b   d0
        move.b  d0,(a0)+
        move.b  REG_STATUS_B,d0
        not.b   d0
        move.b  d0,(a0)+
        move.b  REG_SYSTYPE,d0
        not.b   d0
        move.b  d0,(a0)+
        move.b  REG_DIPSW,d0
        not.b   d0
        move.b  d0,(a0)+
        rts

; count_presses - V_LAST and V_PRESSES: the last button pressed, and how many times in a row. A frame is what a game sees: a worn switch
; that opens for a frame counts twice.      uses: d0-d3, a0-a1
count_presses:
        bsr     inputs_of_the_mode
.input: moveq   #0,d0
        move.b  (a0),d0
        bmi     .out
        move.b  1(a0),d1
        tst.b   4(a0)
        beq     .next
        lea     V_INPUTS(a5),a1
        btst    d1,0(a1,d0.w)
        beq     .next
        lea     V_BEFORE(a5),a1
        btst    d1,0(a1,d0.w)
        bne     .next
        cmpa.l  V_LAST(a5),a0
        beq     .again
        move.l  a0,V_LAST(a5)
        clr.b   V_PRESSES(a5)
.again: cmp.b   #MOST_PRESSES,V_PRESSES(a5)
        bhs     .next
        addq.b  #1,V_PRESSES(a5)
.next:  addq.w  #5,a0
        bsr     skip_string
        bra     .input
.out:   move.l  V_INPUTS(a5),V_BEFORE(a5)
        move.w  V_INPUTS+4(a5),V_BEFORE+4(a5)
        rts

inputs_of_the_mode:                             ; a0 = the list, with the two Selects at its head in Home mode      uses: d3
        lea     inputs_home(pc),a0
        bsr     mode_given
        beq     .home
        lea     inputs(pc),a0
.home:  rts

skip_string:                                    ; a0 after the string and its zero
        tst.b   (a0)+
        bne     skip_string
        rts

; draw_inputs - every input in its colour, the board's words, the last press      uses: d0-d4, a0-a1
draw_inputs:
        bsr     inputs_of_the_mode
.input: moveq   #0,d3
        move.b  (a0)+,d3
        bmi     .board
        move.b  (a0)+,d4
        moveq   #0,d0
        move.b  (a0)+,d0
        moveq   #0,d1
        move.b  (a0)+,d1
        addq.w  #1,a0
        move.w  #PAL_LABEL,d2
        lea     V_INPUTS(a5),a1
        btst    d4,0(a1,d3.w)
        beq     .put
        move.w  #PAL_PLATE,d2
.put:   bsr     at
        bsr     put_name
        bra     .input

.board: move.w  #PAL_PANEL,d2
        lea     word_slots_4(pc),a0
        btst    #SLOTS_BIT,V_INPUTS+R_SYSTYPE(a5)
        beq     .slots                          ; inverted: 0 is a bit that reads 1
        lea     word_slots_2(pc),a0
.slots: moveq   #RIGHT_COLUMN+6,d0
        moveq   #BOARD_TYPE,d1
        bsr     text
        lea     word_no_card(pc),a0
        moveq   #CARD_BITS,d3
        and.b   V_INPUTS+R_STATUS_B(a5),d3
        cmp.b   #CARD_BITS,d3
        bne     .card
        lea     word_card_locked(pc),a0
        btst    #CARD_LOCKED,V_INPUTS+R_STATUS_B(a5)
        beq     .card
        lea     word_card(pc),a0
.card:  moveq   #LABEL_X+6,d0
        moveq   #BOARD_CARD,d1
        bsr     text

        move.l  V_LAST(a5),d0                   ; the last press: « P1 A  3 presses »
        beq     .done
        movea.l d0,a0
        moveq   #0,d3
        move.b  4(a0),d3
        addq.w  #5,a0
        move.l  a0,-(sp)
        lea     group_names-4(pc),a0
        lsl.w   #2,d3
        adda.w  d3,a0
        moveq   #LABEL_X+6,d0
        moveq   #BOARD_LAST,d1
        bsr     text
        movea.l (sp)+,a0
        bsr     put_name
        lea     word_spaces(pc),a0              ; over a longer name
        bsr     text_more
        moveq   #RIGHT_COLUMN+2,d0
        moveq   #BOARD_LAST,d1
        bsr     at
        moveq   #0,d0
        move.b  V_PRESSES(a5),d0
        divu    #10,d0
        move.l  d0,d3
        add.b   #'0',d0
        cmp.b   #'0',d0
        bne     .tens
        moveq   #' ',d0
.tens:  bsr     put_char
        swap    d3
        move.w  d3,d0
        add.b   #'0',d0
        bsr     put_char
        lea     word_presses(pc),a0
        bsr     text_more
.done:  rts

put_name:                                       ; the name of an input, in the palette d2, after the last address      out: a0 after it      uses: d0, a1
        lea     REG_VRAMRW,a1
.next:  moveq   #0,d0
        move.b  (a0)+,d0
        beq     .done
        cmp.b   #' ',d0
        bhs     .char
        add.w   #TILE_ARROWS-1,d0               ; 1 to 4: up, down, left, right
        add.w   d2,d0
        move.w  d0,(a1)
        bra     .next
.char:  bsr     put_char
        bra     .next
.done:  rts

player  macro                           ; the inputs of a player: register, x of the frame, group, the bit of Start
        dc.b    \1,0,\2+2,INPUTS_Y+2,\3,1,0
        dc.b    \1,1,\2+4,INPUTS_Y+2,\3,2,0
        dc.b    \1,2,\2+6,INPUTS_Y+2,\3,3,0
        dc.b    \1,3,\2+8,INPUTS_Y+2,\3,4,0
        dc.b    \1,4,\2+2,INPUTS_Y+3,\3,'A',0
        dc.b    \1,5,\2+4,INPUTS_Y+3,\3,'B',0
        dc.b    \1,6,\2+6,INPUTS_Y+3,\3,'C',0
        dc.b    \1,7,\2+8,INPUTS_Y+3,\3,'D',0
        dc.b    R_STATUS_B,\4,\2+10,INPUTS_Y+2,\3,'Start',0
        endm

inputs_home:
        dc.b    R_STATUS_B,SELECT_P1,PLAYER_1_X+10,INPUTS_Y+3,1,'Select',0
        dc.b    R_STATUS_B,SELECT_P2,PLAYER_2_X+10,INPUTS_Y+3,2,'Select',0
inputs:
        player  R_P1,PLAYER_1_X,1,START_P1
        player  R_P2,PLAYER_2_X,2,START_P2
        dc.b    R_STATUS_A,0,LABEL_X,BOARD_COINS,3,'Coin 1',0
        dc.b    R_STATUS_A,1,LABEL_X+7,BOARD_COINS,3,'Coin 2',0
        dc.b    R_STATUS_A,3,LABEL_X+14,BOARD_COINS,3,'Coin 3',0
        dc.b    R_STATUS_A,4,LABEL_X+21,BOARD_COINS,3,'Coin 4',0
        dc.b    R_STATUS_A,2,LABEL_X,BOARD_COINS+1,3,'Service',0
        dc.b    R_SYSTYPE,TEST_SWITCH,LABEL_X+14,BOARD_COINS+1,3,'Test',0
        dc.b    R_DIPSW,0,LABEL_X,BOARD_DIPS+1,0,'1 Open menu',0
        dc.b    R_DIPSW,1,LABEL_X,BOARD_DIPS+2,0,'2 Coin slots',0
        dc.b    R_DIPSW,2,LABEL_X,BOARD_DIPS+3,0,'3 Mahjong pad',0
        dc.b    R_DIPSW,3,LABEL_X,BOARD_DIPS+4,0,'4 Cabinet ID',0
        dc.b    R_DIPSW,4,RIGHT_COLUMN,BOARD_DIPS+1,0,'5 Cabinet ID',0
        dc.b    R_DIPSW,5,RIGHT_COLUMN,BOARD_DIPS+2,0,'6 Linked',0
        dc.b    R_DIPSW,6,RIGHT_COLUMN,BOARD_DIPS+3,0,'7 Free play',0
        dc.b    R_DIPSW,7,RIGHT_COLUMN,BOARD_DIPS+4,0,'8 Freeze',0
        dc.b    $FF

inputs_words:
        dc.b    PLAYER_1_X+2,INPUTS_Y+1,PAL_PANEL>>12,'Player 1',0
        dc.b    PLAYER_2_X+2,INPUTS_Y+1,PAL_PANEL>>12,'Player 2',0
        dc.b    LABEL_X,BOARD_DIPS,PAL_PANEL>>12,'Switches of the board',0
        dc.b    LABEL_X,BOARD_TYPE,PAL_PANEL>>12,'Board arcade',0
        dc.b    RIGHT_COLUMN,BOARD_TYPE,PAL_PANEL>>12,'Slots ',0
        dc.b    LABEL_X,BOARD_CARD,PAL_PANEL>>12,'Card',0
        dc.b    LABEL_X,BOARD_LAST,PAL_PANEL>>12,'Last',0
        dc.b    3,HOLD_ROW,PAL_DIM>>12,'Hold B for two seconds to go back.',0
        dc.b    $FF
no_select:
        dc.b    LABEL_X+21,BOARD_COINS+1,PAL_PANEL>>12,'No Select',0
        dc.b    $FF
word_slots_2:           dc.b    '1 or 2',0
word_slots_4:           dc.b    '4 or 6',0
word_no_card:           dc.b    'none         ',0
word_card:              dc.b    'in           ',0
word_card_locked:       dc.b    'in, protected',0
word_presses:           dc.b    ' in a row',0
word_spaces:            dc.b    '       ',0
group_names:            dc.b    'P1 ',0,'P2 ',0,0,0,0,0
        even
