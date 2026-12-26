; text.s - text on the fix layer (spec/v0/04). Reused by later specs.
; The fix map is 40 columns of 32 rows at VRAM $7000, stored column by column: the cell (x, y) is at $7000 + x*32 + y [W-016, W-019].
; A text row is written with a modulo of 32. Tile number = ASCII code; palette 0.
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; print - draw a zero-terminated string with palette 0
;   in:   d0.w  column x (0-39)
;         d1.w  row y (0-31)
;         a0    the string; byte $0A starts the next row at the same column
;   out:  a0    the byte after the terminator
;         d1.w  the row of the last character
;         the VRAM address is the cell after the last character, REG_VRAMMOD = 32 (put_dec continues there)
;   uses: d2, a1
; The watchdog is kicked at every row. Two data writes are always more than 12 cycles apart [W-069].
; ---------------------------------------------------------------------------
print:
        lea     REG_VRAMADDR,a1
        move.w  #FIX_ROWS,4(a1)                 ; REG_VRAMMOD: next column, same row
.row:   kick
        move.w  d0,d2
        lsl.w   #5,d2                           ; x * 32
        add.w   d1,d2                           ; + y
        add.w   #FIX_MAP,d2
        move.w  d2,(a1)                         ; REG_VRAMADDR
        moveq   #0,d2                           ; palette 0 in the upper nibble
.char:  move.b  (a0)+,d2
        beq     .done
        cmp.b   #$0A,d2
        beq     .newline
        move.w  d2,2(a1)                        ; REG_VRAMRW: the tile is the character
        bra     .char
.newline:
        addq.w  #1,d1
        bra     .row
.done:  rts

; ---------------------------------------------------------------------------
; put_dec - draw an unsigned number in decimal, from the current VRAM address on (after print)
;   in:   d0.w  the number (0-65535)
;   uses: d0-d2, a1; 2 bytes of stack per digit
; ---------------------------------------------------------------------------
put_dec:
        lea     REG_VRAMRW,a1
        moveq   #0,d1
        move.w  d0,d1                           ; 32-bit dividend: the quotient always fits a word
        moveq   #-1,d2                          ; digits - 1
.divide:
        divu    #10,d1                          ; d1 = remainder:quotient
        swap    d1
        add.w   #'0',d1
        move.w  d1,-(sp)                        ; the digits come out lowest first
        addq.w  #1,d2
        clr.w   d1
        swap    d1                              ; d1 = the quotient; Z when it is 0
        bne     .divide
.draw:  move.w  (sp)+,(a1)
        dbra    d2,.draw
        rts
