; sound.s - the sound handshake with the Z80 (spec v3/21, O-2): the commands of W-024 the system ROM sends, $01 prepare, $02 the eye-catcher's
; music, $03 restart. The Z80's replies come back in REG_SOUND [W-024]. MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; sound_prepare - $01, then wait for the reply $01 (v3/21 rule 2): the Z80's program then waits in its RAM and the ROMs may be switched. The
; latch may still hold the $01 of an earlier handshake: the program clears it first (W-024: it writes 0 to port $0C), so the wait is for a byte
; other than $01, then for $01. At most SOUND_FRAMES frames, counted as wait_frame counts them (rule 8, v3.4): the watchdog kicked at each.
;   uses: d1
; ---------------------------------------------------------------------------
sound_prepare:
        movem.l d2-d3,-(sp)
        move.b  #SOUND_PREPARE,REG_SOUND
        moveq   #SOUND_FRAMES,d2
        moveq   #0,d3                           ; bit 0: the old reply is gone; bit 1: in the bottom border at the last look
.poll:  move.b  REG_SOUND,d1
        cmp.b   #SOUND_PREPARE,d1
        bne     .cleared
        btst    #0,d3
        bne     .done                           ; $01 after the clear: the reply
        bra     .line
.cleared:
        bset    #0,d3
.line:  cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        bhs     .border
        bclr    #1,d3                           ; out of the border: a frame has passed if we were in it
        beq     .poll
        bsr     count_frame
        kick
        subq.w  #1,d2
        bne     .poll
        bra     .done
.border:
        bset    #1,d3
        bra     .poll
.done:  movem.l (sp)+,d2-d3
        rts

; sound_to_board - before a screen of ours after a game has run (v3/21 rule 7, v3.4): rule 2 the other way, the Z80 to our program. A console has none: the
; cartridge's starts from its reset, silent (spec v5/90 §2).    uses: d1
sound_to_board:
        cmp.b   #KIND_CONSOLE,OUR_KIND
        beq     sound_restart
        bsr     sound_prepare
        move.b  d0,REG_BRDFIX
        bra     sound_restart

; sound_gap - about 2 ms: between S3's two $03 (v3/21 rule 3).    uses: d1
sound_gap:
        move.w  #SOUND_GAP,d1
.wait:  kick
        dbra    d1,.wait
        rts

; sound_restart - $03: the program of the selected Z80 ROM starts from its reset (v3/21). No reply is awaited [W-024].
sound_restart:
        move.b  #SOUND_RESTART,REG_SOUND
        rts
