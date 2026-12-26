; input.s - the frame and the buttons. Every screen of the menu runs on next_frame. MIT licence, see ../../LICENSE.

; ---------------------------------------------------------------------------
; wait_frame - until the line counter leaves the bottom border: the vertical blank, 24 lines of it left. The watchdog is kicked all along.
; The core counts its frames at the same moment, so the count MENU_BOOT returns fits its own (spec/features/01 §3, D1).   uses: nothing
; ---------------------------------------------------------------------------
wait_frame:
.above: kick
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        blo     .above
.below: kick
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        bhs     .below
        rts

; ---------------------------------------------------------------------------
; next_frame - wait for the next frame, count it, read the buttons
;   out:  d0.w  V_PRESSED: the buttons that act in this frame      uses: d1-d2
; Either player's controls work, each read apart: a contact of one player that is stuck takes nothing from the other. A button acts once when
; it goes down; a direction acts again while the player who pressed it holds it. A button already held when the menu opens does nothing until
; it is released (start_buttons).
; ---------------------------------------------------------------------------
next_frame:
        bsr     wait_frame
        addq.l  #1,V_FRAMES(a5)
        move.l  a0,-(sp)
        moveq   #START_P1,d1
        moveq   #0,d0
        move.b  REG_P1CNT,d0
        lea     V_PAD_1(a5),a0
        bsr     .pad
        move.w  d0,V_PRESSED(a5)
        moveq   #START_P2,d1
        moveq   #0,d0
        move.b  REG_P2CNT,d0
        lea     V_PAD_2(a5),a0
        bsr     .pad
        or.w    V_PRESSED(a5),d0
        move.w  d0,V_PRESSED(a5)
        movea.l (sp)+,a0
        rts

.pad:   not.b   d0                              ; one player: d0 the controls (active low), d1 the bit of its Start      out: d0 what acts
        btst    d1,REG_STATUS_B
        bne     .read
        bset    #P_START,d0
.read:  move.w  PAD_HELD(a0),d1
        move.w  d0,PAD_HELD(a0)
        not.w   d1
        and.w   d0,d1                           ; d1 = the new presses
        move.w  d1,d2
        and.w   #P_DIRECTIONS,d2
        beq     .same
        move.w  d2,PAD_REPEATS(a0)              ; a new direction: it acts now, and again after the delay
        move.w  #REPEAT_DELAY,PAD_COUNT(a0)
        bra     .done
.same:  and.w   PAD_REPEATS(a0),d0
        beq     .released
        subq.w  #1,PAD_COUNT(a0)
        bne     .done
        move.w  #REPEAT_RATE,PAD_COUNT(a0)
        or.w    d0,d1
        bra     .done
.released:
        clr.w   PAD_REPEATS(a0)
.done:  move.w  d1,d0
        rts

start_buttons:
        move.w  #$FFFF,V_PAD_1+PAD_HELD(a5)     ; as if everything were held: nothing is a new press
        move.w  #$FFFF,V_PAD_2+PAD_HELD(a5)
        clr.w   V_PAD_1+PAD_REPEATS(a5)
        clr.w   V_PAD_2+PAD_REPEATS(a5)
        rts
