; messages.s - MESS_OUT (spec v3/23 §4): the game's message buffer to video RAM. Our own code, from the command words the spec restates.
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; mess_out - $C004CE, called by the game. Keeps every register.
; ---------------------------------------------------------------------------
mess_out:
        movem.l d0-d7/a0-a6,-(sp)
        st      OUR_IN_MESS                     ; SYSTEM_INT1 leaves the buffer alone meanwhile (v3.4)
        bsr     mess_buffer
        clr.b   OUR_IN_MESS
        movem.l (sp)+,d0-d7/a0-a6
        rts

; ---------------------------------------------------------------------------
; mess_buffer - the entries from BIOS_MESS_BUFFER up to BIOS_MESS_POINT, unless BIOS_MESS_BUSY is set; then the pointer back to the start.
; An entry is a pointer to a command list, or a null longword followed by a list written in place. SYSTEM_INT1 runs it too.
;   state through the lists: d2 the video RAM address, d3 its auto-increment, d4 the data format (bit 1 words, bit 0 a count), d5 the
;   format's second word, a1 where the data of $04/$06 are, a2 = REG_VRAMADDR
;   uses: d0-d7, a0-a5
; ---------------------------------------------------------------------------
mess_buffer:
        lea     BIOS_VARS_BASE,a5
        btst    #0,V_MESS_BUSY(a5)
        bne     .done
        lea     MESS_BUFFER,a4
        cmpa.l  V_MESS_POINT(a5),a4             ; an empty buffer: nothing written to the video chip (v3/23 §4, v3.6)
        bhs     .end
        lea     REG_VRAMADDR,a2
        moveq   #1,d3                           ; a fresh state at each call (v3.4): the auto-increment 1, written,
        move.w  d3,REG_VRAMMOD-REG_VRAMADDR(a2)
        moveq   #0,d4                           ; bytes and an end code 0 until a command $01 (design),
        moveq   #0,d5
        moveq   #0,d2
        clr.w   OUR_MESS_BASE
        suba.l  a1,a1                           ; and no data point: a $06 before any $04 writes nothing
.entry: cmpa.l  V_MESS_POINT(a5),a4
        bhs     .end
        move.l  (a4)+,d0
        beq     .inline
        movea.l d0,a0
        bsr     mess_list
        bmi     .end                            ; an unknown command ends the whole buffer (v3.4)
        bra     .entry
.inline:
        movea.l a4,a0
        bsr     mess_list
        bmi     .end
        movea.l a0,a4                           ; past the list
        bra     .entry
.end:   move.l  #MESS_BUFFER,V_MESS_POINT(a5)
.done:  rts

; ---------------------------------------------------------------------------
; mess_list - one command list: words, the low byte the command, the high byte its parameter. A list called by $0A ends with $0B (or $00,
; taken the same way); the outer list ends with $00. An unknown command ends the entry (design).
;   in: a0 the list    out: a0 past the outer list's end; N set (bmi) after an unknown command    uses: d0-d1, d6-d7, a3, a6 (and the state)
; ---------------------------------------------------------------------------
mess_list:
        moveq   #0,d6                           ; the depth of the calls
.next:  move.w  (a0)+,d0                        ; (no watchdog here: the game's own loop serves it, v3.4)
        move.w  d0,d7
        lsr.w   #8,d7                           ; d7 = the parameter
        and.w   #$FF,d0
        beq     .return                         ; $00
        subq.w  #1,d0
        beq     .format
        subq.w  #1,d0
        beq     .increment
        subq.w  #1,d0
        beq     .address
        subq.w  #1,d0
        beq     .pointer
        subq.w  #1,d0
        beq     .add
        subq.w  #1,d0
        beq     .again
        subq.w  #1,d0
        beq     .inline
        subq.w  #1,d0
        beq     .text
        subq.w  #1,d0
        beq     .text
        subq.w  #1,d0
        beq     .call
        subq.w  #1,d0
        beq     .return
        subq.w  #1,d0
        beq     .repeat
        subq.w  #1,d0
        beq     .count
.stop:  tst.w   d6                              ; not a command: the calls unwound, and the whole buffer ends
        beq     .unknown
        movea.l (sp)+,a0
        subq.w  #1,d6
        bra     .stop
.unknown:
        moveq   #-1,d0
        rts
.out:   moveq   #0,d0
        rts

.format:                                        ; $01: bit 9 = words, bit 8 = a count (the parameter's bits 1 and 0); the next word
        moveq   #3,d4
        and.b   d7,d4
        move.w  (a0)+,d5
        bra     .next
.increment:                                     ; $02: the auto-increment
        move.w  d7,d3
        move.w  d3,REG_VRAMMOD-REG_VRAMADDR(a2)
        bra     .next
.address:                                       ; $03: the address (also the base of $05)
        move.w  (a0)+,d2
        move.w  d2,OUR_MESS_BASE
        move.w  d2,(a2)
        bra     .next
.pointer:                                       ; $04: the data at the next longword, now
        movea.l (a0)+,a1
        bsr     mess_data
        bra     .next
.add:                                           ; $05: add the next word to the address the last $03 or $05 set, not to where the writes
        move.w  OUR_MESS_BASE,d2                ; have moved it (v3/23 §4, spec v5.1, Q-026: « next line »)
        add.w   (a0)+,d2
        move.w  d2,OUR_MESS_BASE
        move.w  d2,(a2)
        bra     .next
.again:                                         ; $06: the next data, from where the last $04 or $06 stopped (nothing before a $04)
        move.l  a1,d0
        beq     .next
        bsr     mess_data
        bra     .next
.inline:                                        ; $07: the data in the list, then a pad to a word; $06's point is kept (v3.4)
        movea.l a1,a6
        movea.l a0,a1
        bsr     mess_data
        move.l  a1,d0
        addq.l  #1,d0
        and.w   #$FFFE,d0
        movea.l d0,a0
        movea.l a6,a1
        bra     .next
.text:                                          ; $08, $09: text of the 8x16 font, which v3 does not specify. Design (v3/23 §4): each
        lsl.w   #8,d7                           ; character with the 8x8 font in the top row (tile = the character, bank 0, the palette of
        and.w   #$F000,d7                       ; the parameter), the row below left, the next character one column on
.char:  moveq   #0,d0
        move.b  (a0)+,d0
        cmp.b   #MESS_TEXT_END,d0
        beq     .text_end
        or.w    d7,d0
        move.w  d2,(a2)
        nop                                     ; 16 cycles from the address to the data (v0/02 step 8)
        move.w  d0,2(a2)
        add.w   #FIX_ROWS,d2
        bra     .char
.text_end:
        move.w  d2,(a2)
        move.l  a0,d0
        addq.l  #1,d0
        and.w   #$FFFE,d0
        movea.l d0,a0
        bra     .next
.call:                                          ; $0A: call the list at the next longword
        movea.l (a0)+,a3
        cmp.w   #MESS_DEPTH,d6
        bhs     .stop
        move.l  a0,-(sp)
        addq.w  #1,d6
        movea.l a3,a0
        bra     .next
.return:                                        ; $0B (and $00): back to the calling list, or the end of the outer one
        tst.w   d6
        beq     .out
        movea.l (sp)+,a0
        subq.w  #1,d6
        bra     .next
.repeat:                                        ; $0C: the next word, as many times as the parameter
        move.w  (a0)+,d0
        moveq   #0,d1
        bra     .times
.count:                                         ; $0D: the same, the low byte one more each time (within the byte)
        move.w  (a0)+,d0
        moveq   #1,d1
.times: subq.w  #1,d7
        bmi     .next
.write: move.w  d0,2(a2)
        add.w   d3,d2
        add.b   d1,d0
        dbra    d7,.write
        bra     .next

; ---------------------------------------------------------------------------
; mess_data - the data at a1 to video RAM in the current format (d4, d5): bytes (the high byte of each word d5's high byte) or words, a count
; (d5's low byte for bytes, d5 for words) or an end code (not written). At most MESS_CAP words (design). a1 is left past the data.
;   uses: d0-d1
; ---------------------------------------------------------------------------
mess_data:
        move.w  #MESS_CAP-1,d0
        btst    #1,d4
        bne     .words
        move.w  d5,d1
        and.w   #$FF00,d1                       ; bytes: the constant high byte
        btst    #0,d4
        beq     .bytes_end
        moveq   #0,d0
        move.b  d5,d0                           ; a count
        subq.w  #1,d0
        bmi     .done
.byte:  move.b  (a1)+,d1
        move.w  d1,2(a2)
        add.w   d3,d2
        dbra    d0,.byte
.done:  rts
.bytes_end:
        move.b  (a1)+,d1                        ; an end code
        cmp.b   d5,d1
        beq     .done
        move.w  d1,2(a2)
        add.w   d3,d2
        dbra    d0,.bytes_end
        rts
.words: btst    #0,d4
        beq     .words_end
        move.w  d5,d0                           ; a count
        subq.w  #1,d0
        bmi     .done
.word:  move.w  (a1)+,2(a2)
        add.w   d3,d2
        dbra    d0,.word
        rts
.words_end:
        move.w  (a1)+,d1                        ; an end code
        cmp.w   d5,d1
        beq     .done
        move.w  d1,2(a2)
        add.w   d3,d2
        dbra    d0,.words_end
        rts
