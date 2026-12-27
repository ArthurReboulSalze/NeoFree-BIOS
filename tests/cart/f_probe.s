; f_probe.s - a test cartridge of the features' tests (tests/test_f0_menu_boot.py): at request 0 it calls MENU_BOOT itself, with the
; registers of spec/features/01 §3, and records what comes back. No soft-DIP layout. The records lie above the work RAM the menu uses.
; D1, the vertical blanks the opening may wait for, is 0; BUDGET_ONE: 1; BUDGET_SHORT: 40; BUDGET_LONG: 120; BUDGET_MINUS: -1.
; D2, the kind of machine (spec/v5/80 §1), is 0; KIND_HELD: 1; KIND_CONSOLE: 2.
; D3 is $D3D3D3D3; NO_RESTART: $D3D3D300; AFTER_RESTART: $D3D3D301 (spec/v5/50 §2b).
; MIT licence, see ../../LICENSE.
;   $108010  the 16-byte buffer given in A0, filled with $5A before the call
;   $108020  D0-D7, A0-A6, SP after the call (64 bytes); $108060 SR after the call
;   $108066  SP before the call
;   $10806A  1 just before the call, 2 just after it (marks for the write log)

SYSTEM_RETURN   equ $C00444
MENU_BOOT       equ $C10000
REG_DIPSW       equ $300001
BUFFER          equ $108010
AFTER           equ $108020
SR_AFTER        equ $108060
SP_BEFORE       equ $108066
MARK            equ $10806A

        org     $000000
        dc.l    $0010F300,$00C00402             ; SSP, PC
        rept    30                              ; every other vector returns at once
        dc.l    ignore
        endr

        org     $000100
        dc.b    'NEO-GEO',0
        dc.w    $FFFD                           ; the NGH number, our own value

        org     $000114
        dc.b    1                               ; no eye-catcher of the system ROM

        org     $000122
        jmp     user                            ; USER
        rept    3                               ; PLAYER_START, DEMO_END, COIN_SOUND
        rts
        dcb.b   4,0
        endr

        org     $000200
user:   tst.b   d0
        bne     .stay
        lea     BUFFER,a0
        move.l  #$5A5A5A5A,d1
        rept    4
        move.l  d1,(a0)+
        endr
        move.b  d0,REG_DIPSW
        move.l  #$D0D0D001,d0                   ; D0.b = 1: a cartridge is present; the rest is not zero
        moveq   #0,d1
        ifdef   BUDGET_ONE
        moveq   #1,d1
        endif
        ifdef   BUDGET_SHORT
        moveq   #40,d1
        endif
        ifdef   BUDGET_LONG
        moveq   #120,d1
        endif
        ifdef   BUDGET_MINUS
        moveq   #-1,d1
        endif
        move.l  #$D2D2D200,d2
        ifdef   KIND_HELD
        addq.b  #1,d2
        endif
        ifdef   KIND_CONSOLE
        addq.b  #2,d2
        endif
        move.l  #$D3D3D3D3,d3
        ifdef   NO_RESTART
        clr.b   d3
        endif
        ifdef   AFTER_RESTART
        move.b  #1,d3
        endif
        move.l  #$D4D4D4D4,d4
        lea     BUFFER,a0
        move.l  sp,SP_BEFORE
        move.w  #$2700,sr
        move.b  #1,MARK
        jsr     MENU_BOOT
        move.b  #2,MARK
        movem.l d0-d7/a0-a7,AFTER
        move.w  sr,SR_AFTER
        jmp     SYSTEM_RETURN
.stay:  move.b  d0,REG_DIPSW
        bra.s   .stay

ignore: rte
