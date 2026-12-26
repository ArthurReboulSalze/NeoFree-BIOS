; f_card.s - a test cartridge of the features' tests (tests/test_f10_card.py): from its request 2 it fills the picture, the colours and its work RAM with
; a pattern, then calls CARD_SCREEN itself with the registers of spec/features/07 §1. Our own words. MIT licence, see ../../LICENSE.
;
; What to call is in the words at OPTIONS, which the test puts there:
;   +0  the screen (D0)    +2  how many saves (D1)    +4  not 0: the other palette bank    +6  the fix map has the palettes 0 to this one
;   +8  the card is taken out: the title routine gives nothing for the saves from this number on
; What came back: D0 and D1 at `called`, from the harness (--regs-at 000400); the call itself is at 0003F8.
;   $108000  the video RAM's step after the call    $108002  SR after it    $108004  SP before, $108008 SP after
;   $108010  the registers of the title routine's caller, kept while it works
;   $108038  how many times CARD_SCREEN called the routine of A2 (at 000FF0: --regs-at gives the frame of each)
; The stack below the call is full of $5A: what is left of it says how much was used.

SYSTEM_RETURN   equ $C00444
CARD_SCREEN     equ $C1000C
REG_DIPSW       equ $300001
REG_PALBANK_1   equ $3A000F
REG_PALBANK_0   equ $3A001F
REG_VRAMADDR    equ $3C0000
REG_VRAMRW      equ $3C0002
REG_VRAMMOD     equ $3C0004
OUT             equ $108000
KEPT            equ $108010
CALLS           equ $108038
STACK_LOW       equ $10F100
STEP            equ $0123

        org     $000000
        dc.l    $0010F300,$00C00402             ; SSP, PC
        rept    30                              ; every other vector returns at once
        dc.l    ignore
        endr

        org     $000100
        dc.b    'NEO-GEO',0
        dc.w    $FA07                           ; the NGH number, our own value

        org     $000114
        dc.b    2                               ; request 2 at once
        dcb.b   13,0                            ; and no settings

        org     $000122
        jmp     user                            ; USER
        rept    3                               ; PLAYER_START, DEMO_END, COIN_SOUND
        rts
        dcb.b   4,0
        endr

        org     $000200
user:   move.w  #$2700,sr
        move.b  d0,REG_DIPSW
        cmp.b   #2,$10FDAE
        beq     .play
        jmp     SYSTEM_RETURN
.play:  lea     STACK_LOW,a0
.stack: move.w  #$5A5A,(a0)+
        cmpa.l  sp,a0
        blo     .stack
        lea     $100000,a0                      ; the work RAM: each word its place, turned
        move.w  #$8000/2-1,d0
.ram:   move.w  a0,d1
        eor.w   #$5AA5,d1
        move.w  d1,(a0)+
        dbra    d0,.ram
        tst.b   REG_DIPSW
        move.b  d0,REG_DIPSW
        tst.w   OPTIONS+4
        beq     .bank
        bsr     colours                         ; (the bank that is not shown has them too)
        move.b  d0,REG_PALBANK_1
.bank:  bsr     colours
        move.w  #1,REG_VRAMMOD
        move.w  #$7000,REG_VRAMADDR             ; the text layer: a letter in every cell, their palettes in turn
        move.w  #$04FF,d0
        moveq   #0,d1
.fix:   move.w  d1,d2
        ror.w   #4,d2
        add.w   #$0041,d2
        move.w  d2,REG_VRAMRW
        addq.w  #1,d1
        cmp.w   OPTIONS+6,d1
        bls     .same
        moveq   #0,d1
.same:  dbra    d0,.fix
        move.b  d0,REG_DIPSW
        move.w  #$7500,REG_VRAMADDR             ; the rest above it, then the sprites' own cells: their number
        move.w  #$0AFF,d0
.rest:  move.w  d0,REG_VRAMRW
        dbra    d0,.rest
        move.w  #$8000,REG_VRAMADDR
        move.w  #$05FF,d0
.scb:   move.w  d0,REG_VRAMRW
        dbra    d0,.scb
        move.b  d0,REG_DIPSW
        moveq   #20,d7                          ; the picture as it is, for some frames
.frame: bsr     blank
        dbra    d7,.frame
        move.w  #STEP,REG_VRAMMOD
        movem.l patterns(pc),d2-d7/a1-a6
        move.l  #$D0D0D000,d0
        move.b  OPTIONS+1,d0
        move.w  OPTIONS+2,d1
        lea     title,a0
        lea     every,a2
        clr.l   CALLS
        move.l  sp,OUT+4
        jmp     call

        org     $0003F8
call:   jsr     CARD_SCREEN
        nop
        org     $000400
called: move.l  sp,OUT+8
        move.w  sr,OUT+2
        move.w  REG_VRAMMOD,OUT
.stay:  move.b  d0,REG_DIPSW
        bra     .stay

blank:  move.b  d0,REG_DIPSW                    ; the bottom of the picture, then its top
        cmp.w   #$F800,$3C0006
        blo     blank
.top:   cmp.w   #$F800,$3C0006
        bhs     .top
        rts

colours:                                        ; the palette bank: each colour its place, times 37
        lea     $400000,a0
        moveq   #0,d1
        move.w  #$0FFF,d0
.next:  move.w  d1,(a0)+
        add.w   #37,d1
        dbra    d0,.next
        move.w  #$8000,$400000
        rts

; title - what the core gives: the title of the save d0.w, 20 bytes at a1; every register as it was
title:  cmp.w   OPTIONS+8,d0
        bhs     .gone
        movem.l d0-d2/a0-a1,KEPT
        lea     words(pc),a0
        moveq   #20-1,d1
.copy:  move.b  (a0)+,(a1)+
        dbra    d1,.copy
        cmp.w   #1,d0
        bne     .number
        lea     odd(pc),a0                      ; the second one has bytes that are no letters
        lea     -20(a1),a1
        moveq   #20-1,d1
.odd:   move.b  (a0)+,(a1)+
        dbra    d1,.odd
        bra     .done
.number:
        moveq   #3-1,d1                         ; its number, at the end
.digit: and.l   #$FFFF,d0
        divu    #10,d0
        swap    d0
        add.b   #'0',d0
        move.b  d0,-(a1)
        swap    d0
        dbra    d1,.digit
.done:  movem.l KEPT,d0-d2/a0-a1
.gone:  rts
words:  dc.b    'PIXEL HARBOUR       '
odd:    dc.b    'small ',$1F,$60,$7B,$7F,$80,$B1,$FF,' @[A]^_'
        even

ignore: rte

patterns:
        dc.l    $D2D2D2D2,$D3D3D3D3,$D4D4D4D4,$D5D5D5D5,$D6D6D6D6,$D7D7D7D7
        dc.l    $A1A1A1A1,$A2A2A2A2,$A3A3A3A3,$A4A4A4A4,$A5A5A5A5,$A6A6A6A6

        org     $000FF0
every:  addq.l  #1,CALLS                        ; what the core gives for every frame: nothing here but its count
        rts

        org     $001000
OPTIONS:
        dc.w    1,1,0,0,$FFFF
