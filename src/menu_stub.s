; menu_stub.s - the core's stand-in for the menu module (spec/features/01 §3, « The stub »).
;
; Not in the ROM we ship: tools/build.py assembles it at $C10000 only when src/menu/menu.s does not exist, and it exists since F0. The core's tests
; use it (tests/test_contract_core.py, tests/test_s10_coins.py, in_region). A separate assembly unit: it shares no symbol with bios.s, and the one
; coupling is the address of its table. MENU_BOOT returns at once with the defaults; every other entry is an RTS.
; MIT licence, see ../LICENSE.

MODE_ARCADE     equ $80                 ; the mode to give the game (D3)
MODE_HOME       equ $00
        ifndef  REGION                  ; the region to give the game (D2): 0 Japan, 1 USA, 2 Europe; the tests of spec v5/60 assemble the others
REGION          equ 2
        endif                           ; HOME defined: Home mode on an arcade board, as the menu gives it (the tests of spec v5/70)

; ---------------------------------------------------------- the menu table ---
; Entries of 6 bytes, each a JMP absolute.l. $C10000 MENU_BOOT; $C10006 MENU_INGAME (kept for later: the core does not call it);
; $C1000C-$C1003F reserved: eight whole entries fit ($C1000C-$C1003B); an RTS at $C1003C fills the rest.
        org     $C10000
        jmp     menu_boot
        rept    9
        jmp     no_entry
        endr
        rts

        org     $C10040                 ; the code starts after the reserved table
; ---------------------------------------------------------------------------
; menu_boot - $C10000: no menu is shown. Returns at once, waits for no vertical blank, writes no memory.
;   in: d2.b the kind of machine: 0 an arcade board, else the mode is Home (spec v5/80 §4)
;       (d3.b, 1 after a game's own restart, spec v5/50 §2b: nothing to do here, no menu and no opening)
;   out: d0.b 0 (not shown), d1.l 0 (no frame waited for), d2.b the region, d3.b the mode, d4.b 0 (no soft-DIP bytes at A0)
; ---------------------------------------------------------------------------
menu_boot:
        moveq   #MODE_HOME,d3
        ifndef  HOME
        tst.b   d2
        bne     .mode
        move.b  #MODE_ARCADE,d3
        endif
.mode:  moveq   #0,d0
        moveq   #0,d1
        moveq   #REGION,d2
        moveq   #0,d4
no_entry:
        rts
