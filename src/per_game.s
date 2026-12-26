; per_game.s - the per-game list (spec v5/30): a few named games our general rules cannot serve, each recognised by two keys and given one change of our
; own behaviour, stated as a rule in the spec. No game is known by its name here, and nothing of a game or of another system ROM is in a line but the keys.
; It lies after the lookup tables, where there is room.
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; find_game_line - once in a boot, before the menu (init): OUR_GAME_LINE = the line whose two keys are the cartridge's, or 0 as init left it. The sum is
; made only when the cartridge's number is in the list: the boot of every other game stays as it is.
;   uses: d1-d5, a0-a2 (d0 is kept)
; ---------------------------------------------------------------------------
find_game_line:
        lea     game_list(pc),a1
.line:  move.w  (a1),d1
        beq     .done
        cmp.w   CART_NGH,d1
        bne     .next
        move.l  OUR_GAME_SUM,d1
        bne     .sum
        bsr     program_sum
        move.l  d1,OUR_GAME_SUM
.sum:   cmp.l   2(a1),d1
        bne     .next
        move.w  6(a1),d1
        move.b  d1,OUR_GAME_LINE
.done:  rts
.next:  addq.l  #GAME_LINE_SIZE,a1
        bra     .line

; ---------------------------------------------------------------------------
; program_sum - d1.l = the CRC-32 (polynomial $EDB88320, reflected, $FFFFFFFF at both ends) of $000000-$001FFF as a game sees them: with the cartridge's
; vectors. Four bits at a time. About six frames, counted: each part starts where it fits before the bottom border (room_for).
;   uses: d2-d5, a0, a2 (d0 is kept)
; ---------------------------------------------------------------------------
program_sum:
        move.l  d0,-(sp)
        move.b  d0,REG_SWPROM
        lea     sum_nibbles(pc),a2
        suba.l  a0,a0
        moveq   #-1,d1
        moveq   #SUM_PARTS-1,d5
.part:  moveq   #SUM_LINES,d0
        bsr     room_for
        kick
        move.w  #SUM_PART-1,d4
.byte:  move.b  (a0)+,d2
        eor.b   d2,d1
        rept    2
        moveq   #$0F,d2
        and.b   d1,d2
        add.w   d2,d2
        add.w   d2,d2
        lsr.l   #4,d1
        move.l  0(a2,d2.w),d3
        eor.l   d3,d1
        endr
        dbra    d4,.byte
        dbra    d5,.part
        not.l   d1
        move.b  d0,REG_SWPBIOS
        move.l  (sp)+,d0
        rts

sum_nibbles:                                    ; the CRC-32 of each value of four bits, worked out by the assembler: four steps of the polynomial
NIBBLE  set     0
        rept    16
SUM     set     NIBBLE
        rept    4
SUM     set     (SUM>>1)^($EDB88320*(SUM&1))
        endr
        dc.l    SUM
NIBBLE  set     NIBBLE+1
        endr

; ---------------------------------------------------------------------------
; trackball - line 1 (spec v5/30 §5): one update of the controller cells of a game whose board has a trackball and four buttons in place of the joysticks,
; at the moments of `controllers`, which comes here (the counter $10FE8A already counted). The same six cells for both players and at $10FE0E.
; One update is whole, the interrupts masked for about 100 microseconds: a call that interrupted this one would choose the other counter between our
; choice and our read, and count a move twice. Bit 0 of REG_BALL_SELECT is left set: a read of the game's own gets Y.
;   in: a5 = BIOS_VARS_BASE    uses: d0-d2, a0
; ---------------------------------------------------------------------------
direction       macro                           ; \1.b, a move: 0, 1 (negative) or 2 (positive)
        tst.b   \1
        beq     .still\@
        smi     \1
        addq.b  #2,\1
.still\@:
        endm

trackball:
        movem.l d3-d5,-(sp)
        move.w  sr,-(sp)
        or.w    #$0700,sr
        moveq   #0,d0
        lea     V_BALL_X(a5),a0
        bsr     .axis
        move.b  d1,d3                           ; X: Left and Right, bits 2 and 3; in d3 for CURRENT, in d4 for CHANGE
        lsl.b   #2,d3
        move.b  d2,d4
        lsl.b   #2,d4
        moveq   #1,d0
        lea     V_BALL_Y(a5),a0
        bsr     .axis
        or.b    d1,d3                           ; Y: Up and Down, bits 0 and 1
        or.b    d2,d4
        move.b  REG_P2CNT,d0                    ; the four buttons
        not.b   d0
        and.b   #$F0,d0
        lea     V_P1_CONTROL(a5),a0
        move.b  2(a0),d1                        ; PREVIOUS
        move.b  d1,d2
        not.b   d2
        or.b    d0,d3                           ; CURRENT
        and.b   d2,d0
        or.b    d0,d4                           ; CHANGE: the buttons just pressed, and the directions of .axis
        move.b  5(a0),d5
        cmp.b   d1,d3
        bne     .changed
        moveq   #0,d0                           ; REPEAT and TIMER as v5/10, but for a change: the bits that are new
        subq.b  #1,d5
        bcc     .cells
        move.b  d3,d0
        moveq   #CTRL_AGAIN,d5
        bra     .cells
.changed:
        move.b  d3,d0
        and.b   d2,d0
        moveq   #CTRL_FIRST,d5
.cells: bsr     .six                            ; player 1,
        bsr     .six                            ; player 2, whose cells follow,
        lea     V_BALL_CELLS(a5),a0
        bsr     .six                            ; and the copy
        move.w  (sp)+,sr
        movem.l (sp)+,d3-d5
        rts

.six:   st      (a0)+                           ; STATUS
        move.b  d1,(a0)+
        move.b  d3,(a0)+
        move.b  d4,(a0)+
        move.b  d0,(a0)+
        move.b  d5,(a0)+
        rts

; .axis - one counter: d0.b chooses it (0 X, 1 Y), a0 its four cells: the value before, the value, the move, the value without its low four bits.
;   out: d1.b the direction of the move, d2.b that of the move from one multiple of 16 to another (0, 1 negative, 2 positive)    uses: d0, a0
.axis:  move.b  d0,REG_BALL_SELECT
        moveq   #BALL_WAIT,d1
.wait:  dbra    d1,.wait
        move.b  REG_P1CNT,d0
        not.b   d0
        move.b  1(a0),d2
        move.b  d2,(a0)+
        move.b  d0,(a0)+
        move.b  d0,d1
        sub.b   d2,d1
        move.b  d1,(a0)+
        and.b   #$F0,d0
        move.b  d0,(a0)
        and.b   #$F0,d2
        sub.b   d2,d0
        move.b  d0,d2
        direction d1
        direction d2
        rts

; ---------------------------------------------------------------------------
; game_list - the table of spec v5/30 §4: the NGH number, the CRC-32 of the first 8 KiB of the program, the line. A number of 0 ends it: a cartridge
; whose NGH is 0 matches no line. tools/build.py --game-list none leaves it empty (NO_GAME_LIST), the rest of the ROM as it is.
; It is the last thing of the core's unit: zeros follow, where the tests write longer lists of their own (tests/test_s10_per_game.py).
; ---------------------------------------------------------------------------
game_list:
        ifdef   NO_GAME_LIST
        dcb.b   GAME_LINE_SIZE,0
        else
        dc.w    $0236                           ; line 1, irrmaze: the trackball (§5)
        dc.l    $E825D8FD
        dc.w    LINE_TRACKBALL
        endif
        dc.w    0
