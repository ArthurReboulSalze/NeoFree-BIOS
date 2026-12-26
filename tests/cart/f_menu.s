; f_menu.s - a test cartridge of the features' tests: a game with a settings layout for each region, in our own words (spec/features/05).
; At request 0 it marks its work RAM and returns; at request 2 it stays. MIT licence, see ../../LICENSE.
;   $100000  'GAME'    $100008  the longwords of $100000-$107FFF that were not zero at request 0 (the menu must leave them zero)

SYSTEM_RETURN   equ $C00444
REG_DIPSW       equ $300001
WORK            equ $100000

        org     $000000
        dc.l    $0010F300,$00C00402             ; SSP, PC
        rept    30                              ; every other vector returns at once
        dc.l    ignore
        endr

        org     $000100
        dc.b    'NEO-GEO',0
        dc.w    $FA01                           ; the NGH number, our own value

        org     $000114
        ifdef   EYECATCH_BY_ROM
        dc.b    0
        else
        ifdef   EYECATCH_NONE
        dc.b    2
        else
        dc.b    1
        endif
        endif

        org     $000116
        ifdef   NO_LAYOUT
        dc.l    0,0,0
        else
        ifdef   BAD_LAYOUT                      ; outside both program areas: no settings
        dc.l    $000100,$100000,$300000
        else
        dc.l    layout_japan,layout_usa,layout_europe
        endif
        endif

        org     $000122
        jmp     user                            ; USER
        rept    3                               ; PLAYER_START, DEMO_END, COIN_SOUND
        rts
        dcb.b   4,0
        endr

        org     $000200
user:   tst.b   d0
        bne.s   .stay
        moveq   #0,d1
        lea     WORK,a0
        move.w  #$8000/4-1,d2
.look:  tst.l   (a0)+
        beq.s   .zero
        addq.l  #1,d1
.zero:  move.b  d0,REG_DIPSW
        dbra    d2,.look
        move.l  d1,WORK+8
        move.l  #'GAME',WORK
        jmp     SYSTEM_RETURN
.stay:  move.b  d0,REG_DIPSW
        bra.s   .stay

ignore: rte

        org     $001000
layout_europe:
        dc.b    'PIXEL HARBOUR EU'              ; 16 characters
        dc.b    $FF,$FF,$FF,$FF,$03,$FF         ; one count: 3
        dc.b    $12,0,0,0,0,0,0,0,0,0           ; one setting: choice 1 of 2
        dc.b    'LIVES       ','SOUND       ','OFF         ','ON          '
layout_usa:
        dc.b    'PIXEL HARBOR US '
        dc.b    $FF,$FF,$FF,$FF,$04,$FF
        dc.b    $02,0,0,0,0,0,0,0,0,0
        dc.b    'LIVES       ','SOUND       ','OFF         ','ON          '
layout_japan:
        dc.b    'PIXEL ',$B1,$C2,$D3,'       '  ; three bytes our font does not have
        dc.b    $FF,$FF,$FF,$FF,$05,$FF
        dc.b    $02,0,0,0,0,0,0,0,0,0
        dc.b    'LIVES       ','SOUND       ','OFF         ','ON          '
