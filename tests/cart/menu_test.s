; menu_test.s - a menu module for the core's tests only (tests/test_contract_core.py), in place of the stub: it drives the core's side
; of spec/features/01 §3. It is not the features' menu. MENU_BOOT draws one cell and changes one colour, waits FRAMES vertical blanks by
; polling (kicking the watchdog), fills the 16-byte buffer, and returns values that are not the defaults.
;   buffer: +0 the D0.b it was given (the cartridge flag), +1 the upper byte of the SR it was given, +2..+15 $A2..$AF
;   returns: D0 = 1 (shown), D1 = FRAMES, D2 = 1 (USA), D3 = $00 (Home mode, or $80, Arcade mode, with ARCADE_MENU: a coin does nothing in Home mode,
;   spec v5/70 §3), D4 = 1 (the buffer holds the soft-DIP bytes)
; Define LONG_MENU for 400 frames (past request 0's frame), LONGER_MENU for 800 (past 278 + 470 too); 100 otherwise. DEFAULT_DIPS: D4 = 0 (the buffer is still filled).
; BAD_REGION: D2 = 5 and D4 = 0.
; MIT licence, see ../../LICENSE.

REG_DIPSW       equ $300001
REG_VRAMADDR    equ $3C0000
REG_VRAMRW      equ $3C0002
REG_LSPCMODE    equ $3C0006
LINE_BOTTOM     equ $1F0<<7
PALETTE_RAM     equ $400000
CELL            equ $7000+3*32+5        ; the fix map at column 3, row 5

        ifdef LONG_MENU
FRAMES  equ 400
        else
        ifdef LONGER_MENU
FRAMES  equ 800
        else
FRAMES  equ 100
        endif
        endif

        org     $C10000
        jmp     menu_boot
        rept    9
        jmp     no_entry
        endr

        org     $C10040
menu_boot:
        move.w  sr,d6
        move.b  d0,d7
        move.w  #CELL,REG_VRAMADDR
        move.w  #'M',REG_VRAMRW
        move.w  #$1234,PALETTE_RAM+2
        move.w  #FRAMES-1,d5
.frame:
.above: move.b  d0,REG_DIPSW
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        blo     .above
.below: move.b  d0,REG_DIPSW
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        bhs     .below
        dbra    d5,.frame
        move.b  d7,(a0)+
        lsr.w   #8,d6
        move.b  d6,(a0)+
        move.b  #$A2,d1
        moveq   #14-1,d2
.fill:  move.b  d1,(a0)+
        addq.b  #1,d1
        dbra    d2,.fill
        moveq   #1,d0
        move.l  #FRAMES,d1
        moveq   #1,d2
        moveq   #0,d3                           ; Home mode, or Arcade mode with ARCADE_MENU
        ifdef   ARCADE_MENU
        move.b  #$80,d3
        endif
        moveq   #1,d4
        ifdef   DEFAULT_DIPS
        moveq   #0,d4
        endif
        ifdef   BAD_REGION
        moveq   #5,d2
        moveq   #0,d4
        endif
no_entry:
        rts
