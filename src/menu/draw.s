; draw.s - drawing on the fix layer. The cell (x, y) is the word FIX_MAP + x*32 + y [W-016]; two data writes are always more than 12 cycles
; apart, and a write 16 or more after its address [W-069]. Every routine keeps D3-D7 and A2-A6 unless it says otherwise.
; MIT licence, see ../../LICENSE.

; ---------------------------------------------------------------------------
; at - the video chip ready to write from the cell (x, y), to the right
;   in:   d0.w  x      d1.w  y
;   out:  a1    REG_VRAMRW      uses: d0
; ---------------------------------------------------------------------------
at:     lea     REG_VRAMRW,a1
        move.w  #FIX_ROWS,REG_VRAMMOD-REG_VRAMRW(a1)
        lsl.w   #5,d0
        add.w   d1,d0
        add.w   #FIX_MAP,d0
        move.w  d0,REG_VRAMADDR-REG_VRAMRW(a1)
        rts

; ---------------------------------------------------------------------------
; text - a string on its paper      text_n - a field of d3.w characters (at least 1), with no end mark
;   in:   d0.w  x      d1.w  y      d2.w  the palette (PAL_...)      a0  the string, ended by a zero
;   out:  a0    after the string (its zero included); the next write goes on after it      uses: d0-d2, a1 (text_n: d3)
; A byte outside $20-$7E is shown as TILE_UNKNOWN: a game's text may hold characters our font does not have (spec/features/05).
; ---------------------------------------------------------------------------
text:   bsr     at
text_more:                              ; go on from the last write
        lea     REG_VRAMRW,a1
.next:  move.b  (a0)+,d0
        beq     .done
        bsr     put_char
        bra     .next
.done:  rts

text_n: bsr     at
.next:  move.b  (a0)+,d0
        bsr     put_char
        subq.w  #1,d3
        bne     .next
        rts

put_char:                               ; the character d0.b, in the palette d2
        cmp.b   #' ',d0
        blo     .unknown
        cmp.b   #'~',d0
        bhi     .unknown
        and.w   #$007F,d0
        add.w   #TILE_PAPER,d0
        bra     .put
.unknown:
        move.w  #TILE_UNKNOWN,d0
.put:   add.w   d2,d0
        move.w  d0,(a1)
        rts

; ---------------------------------------------------------------------------
; text_centred - a string in the middle of its row
;   in:   d1.w  y      d2.w  the palette      a0  the string      out: a0 after it      uses: d0-d2, a1
; ---------------------------------------------------------------------------
text_centred:
        movea.l a0,a1
.length:
        tst.b   (a1)+
        bne     .length
        suba.l  a0,a1                   ; the length + 1
        move.w  #FIX_COLUMNS+1,d0
        sub.w   a1,d0
        lsr.w   #1,d0
        bra     text

; ---------------------------------------------------------------------------
; text_list - several strings: for each, a byte x, a byte y, a byte palette number, the string and its zero; then a byte $FF
;   in:   a0    the list      out: a0 after it      uses: d0-d2, a1
; ---------------------------------------------------------------------------
text_list:
.next:  moveq   #0,d0
        move.b  (a0)+,d0
        cmp.b   #$FF,d0
        beq     .done
        moveq   #0,d1
        move.b  (a0)+,d1
        moveq   #0,d2
        move.b  (a0)+,d2
        ror.w   #4,d2                   ; the number to the upper four bits
        bsr     text
        bra     .next
.done:  rts

; ---------------------------------------------------------------------------
; hex_word - the word d3.w in four hexadecimal digits, after the last write      in: d2.w the palette      uses: d0-d1, d3, a1
; ---------------------------------------------------------------------------
hex_word:
        lea     REG_VRAMRW,a1
        moveq   #4-1,d1
.digit: rol.w   #4,d3
        move.w  d3,d0
        and.w   #$000F,d0
        cmp.w   #10,d0
        blo     .decimal
        addq.w  #'A'-'0'-10,d0
.decimal:
        add.w   #TILE_PAPER+'0',d0
        add.w   d2,d0
        move.w  d0,(a1)
        dbra    d1,.digit
        rts

; ---------------------------------------------------------------------------
; decimal_word - the word d3.w in decimal, after the last write      in: d2.w the palette      uses: d0-d1, d3, a1
; ---------------------------------------------------------------------------
decimal_word:
        lea     REG_VRAMRW,a1
        moveq   #0,d1                   ; the digits on the stack, the last first
.digit: moveq   #0,d0
        move.w  d3,d0
        divu    #10,d0
        move.w  d0,d3
        swap    d0
        move.w  d0,-(sp)
        addq.w  #1,d1
        tst.w   d3
        bne     .digit
.put:   move.w  (sp)+,d0
        add.b   #'0',d0
        bsr     put_char
        subq.w  #1,d1
        bne     .put
        rts

; ---------------------------------------------------------------------------
; clear_rows - blank whole rows of the picture      in: d0.w the first row, d1.w the last      uses: d0-d2, a1
; ---------------------------------------------------------------------------
clear_rows:
        lea     REG_VRAMRW,a1
        move.w  #FIX_ROWS,REG_VRAMMOD-REG_VRAMRW(a1)
        add.w   #FIX_MAP,d0
        add.w   #FIX_MAP,d1
.row:   kick
        move.w  d0,REG_VRAMADDR-REG_VRAMRW(a1)
        moveq   #FIX_COLUMNS-1,d2
.cell:  move.w  #TILE_BLANK,(a1)        ; 22 cycles a cell with the loop
        dbra    d2,.cell
        addq.w  #1,d0
        cmp.w   d1,d0
        bls     .row
        rts

; ---------------------------------------------------------------------------
; box - a filled frame made of eight tiles in the order of TILE_FRAME
;   in:   d0.w  x      d1.w  y      d2.w  width, d3.w  height in tiles (each at least 3)
;         d4.w  its first tile and palette      d5.w  the word of the inside
;   uses: d0-d3, d6-d7, a1
; ---------------------------------------------------------------------------
box:    subq.w  #2,d2
        subq.w  #2,d3
        bsr     at                      ; d0 = the address
        move.w  d0,d6
        moveq   #0,d0                   ; top: tiles 0, 1, 2
        move.w  d4,d1
        addq.w  #1,d1
        bsr     .line
.inside:
        moveq   #3,d0                   ; the middle rows: tile 3, the inside, tile 4
        move.w  d5,d1
        bsr     .line
        subq.w  #1,d3
        bne     .inside
        moveq   #5,d0                   ; bottom: tiles 5, 6, 7
        move.w  d4,d1
        addq.w  #6,d1
.line:  move.w  d6,REG_VRAMADDR-REG_VRAMRW(a1)
        addq.w  #1,d6
        add.w   d4,d0
        move.w  d0,(a1)
        move.w  d2,d7
        subq.w  #1,d7
.middle:
        nop
        move.w  d1,(a1)
        dbra    d7,.middle
        addq.w  #1,d0                   ; the right tile: 2 after 0, 4 after 3, 7 after 5
        cmp.w   d5,d1
        beq     .right
        addq.w  #1,d0
.right: move.w  d0,(a1)
        rts

; ---------------------------------------------------------------------------
; draw_header - the logo at the top of every screen: LOGO_ROWS rows from LOGO_ROW, all forty columns      uses: d0-d2, a0-a1
; ---------------------------------------------------------------------------
draw_header:
        lea     logo_map(pc),a0
        lea     REG_VRAMRW,a1
        move.w  #1,REG_VRAMMOD-REG_VRAMRW(a1)           ; down the columns
        move.w  #FIX_MAP+LOGO_ROW,d0
        moveq   #FIX_COLUMNS-1,d1
.column:
        kick
        move.w  d0,REG_VRAMADDR-REG_VRAMRW(a1)
        moveq   #LOGO_ROWS-1,d2
.cell:  move.w  (a0)+,(a1)
        dbra    d2,.cell
        add.w   #FIX_ROWS,d0
        dbra    d1,.column
        rts

; ---------------------------------------------------------------------------
; load_colours - every palette of the menu and the backdrop; call it in the vertical blank [W-074]      uses: d0, a0-a1
; ---------------------------------------------------------------------------
load_colours:
        lea     menu_colours(pc),a0
        lea     PALETTE_RAM+32*FIRST_PALETTE,a1
        moveq   #MENU_PALETTES*8-1,d0
.menu:  move.l  (a0)+,(a1)+
        dbra    d0,.menu
        lea     logo_colours(pc),a0
        lea     PALETTE_RAM+32*LOGO_PALETTE,a1
        moveq   #LOGO_PALETTES*8-1,d0
.logo:  move.l  (a0)+,(a1)+
        dbra    d0,.logo
        move.w  night_colour(pc),BACKDROP
        rts
