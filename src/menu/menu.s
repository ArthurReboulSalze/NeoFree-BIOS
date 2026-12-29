; menu.s - the menu module of NeoFree BIOS (spec/features/00 to 07): the ROM's own screens, in $C10000-$C1FFFF.
;
; A separate assembly unit: it shares no symbol with the core (src/bios.s). The one coupling is spec/features/01: the table at $C10000,
; the registers of MENU_BOOT, the memory each side may use. tools/build.py assembles this file with --base $C10000 --size 65536.
; Our own design, words and glyphs (docs/CLEAN_ROOM.md). MIT licence, see ../../LICENSE.

; Files: hw.inc (addresses, the menu's work RAM), menu.s (the table, MENU_BOOT), entry.s (when the menu opens), input.s (frames and buttons),
; draw.s (the fix layer), colours.s (palettes and tiles), main.s (the main screen), region.s (region and mode), settings.s (the game's
; settings), tests.s, inputs.s and sound.s (the hardware tests), about.s, card.s (the memory card's messages, in the middle of a play), saved.s (backup RAM), logo.s (made by font/make_logo.py), opening.s
; and opening_data.s (the opening; the data made by font/make_opening.py), tune_count.inc (made by make_jingle.py); and sound.z80, a program of its own, the Z80's side: the
; sound test, and the opening's music (jingle.z80; jingle_data.z80, made by make_jingle.py from tunes/).

        include "hw.inc"

MENU_VERSION    macro                   ; the version the menu shows: the number of the ROM's public release (spec/features/02)
        dc.b    'v0.3.2'
        endm
VERSION_SIZE    equ 6                   ; its letters: both screens place it by its last one

; ========================================================== the menu table ===
; spec/features/01 §3. Entries of 6 bytes, each a JMP absolute.l. A reserved entry has an RTS behind it.
        org     MENU_BASE
        jmp     menu_boot                       ; $C10000 MENU_BOOT: called by the core once per boot
        jmp     no_entry                        ; $C10006 MENU_INGAME: reserved (wave 4)
        jmp     card_screen                     ; $C1000C CARD_SCREEN: called by the core in the middle of a play (spec/features/07)
        rept    7                               ; $C10012-$C1003B: reserved
        jmp     no_entry
        endr
        rts                                     ; $C1003C: the rest of the reserved table, too short for an entry

        org     MENU_CODE
; ---------------------------------------------------------------------------
; menu_boot - MENU_BOOT, the one call of the core (spec/features/01 §3).
;   in:   d0.b  1 if a cartridge is present, 0 if not
;         a0    the core's buffer of 16 bytes for the player's soft-DIP bytes
;         d1.l  the vertical blanks the opening may wait for (spec/features/06 §3); 0 or less: no opening
;         d2.b  the kind of machine (KIND_..., spec/v5/80 §1)
;         d3.b  AFTER_RESTART: the game has just restarted the machine by itself (spec/v5/50 §2b); 0 at any other boot
;         SR = $2700, at least 1 KiB of stack
;   out:  d0.b  1 if the menu or the opening was shown      d1.l  the vertical blanks waited for
;         d2.b  the region for the game      d3.b  the mode for the game
;         d4.b  1 if the buffer was filled   (d5-d7, a0-a6 may change)
; After a game's restart no entry condition is looked at and no opening is drawn or played, whatever d1 says.
; With no entry condition and no opening (no time for it, or no cartridge) it returns the choices in effect (saved.s) at once, waits for no
; vertical blank and writes no memory but its stack and, when settings are saved for the game, the core's buffer. The opening writes 16 bytes of
; the menu's backup RAM (next_draws, saved.s).
; On a home console it returns the defaults at once, whatever is held: everything after the first test runs on an arcade board only.
; ---------------------------------------------------------------------------
menu_boot:
        cmp.b   #KIND_CONSOLE,d2
        bne     .arcade
        moveq   #0,d0
        moveq   #0,d1
        moveq   #REGION_EUROPE,d2
        moveq   #MODE_HOME,d3
        moveq   #0,d4
        rts
.arcade:
        move.b  d2,-(sp)
        bsr     .board
        tst.b   (sp)+
        beq     no_entry                        ; KIND_ARCADE: the mode chosen
        moveq   #MODE_HOME,d3
        rts

.board: moveq   #0,d7                           ; d7 = the kind in its upper word, the cartridge in its lower byte
        move.b  d2,d7
        swap    d7
        move.b  d0,d7
        cmp.b   #AFTER_RESTART,d3
        beq     .restarted
        move.l  d1,d5
        bsr     entry_wanted                    ; d1 = the frames it waited
        bne     .open
        tst.b   d7                              ; no cartridge: the core's own screen comes at once (Q-047)
        beq     .at_once
        sub.l   d1,d5
        ble     .at_once
        bsr     opening
        bne     .open
        moveq   #1,d5
        bra     .return
.restarted:
        moveq   #0,d1
.at_once:
        moveq   #0,d5
.return:
        movea.l a0,a1
        movem.l d1/d5,-(sp)
        bsr     saved_choices
        bsr     .settings
        movem.l (sp)+,d1/d5
        move.b  d5,d0
        rts

.settings:                                      ; in: a1 the core's buffer, d2 the region, d7.b the cartridge      out: d4.b
        moveq   #0,d4
        tst.b   d7
        beq     no_entry
        movem.l d2-d3/d7,-(sp)
        bsr     load_settings
        movem.l (sp)+,d2-d3/d7
        rts

.open:  lea     VARS,a5                         ; zero since the core's init
        move.l  d1,V_FRAMES(a5)
        move.l  a0,V_BUFFER(a5)
        move.b  d7,V_CART(a5)
        swap    d7
        move.b  d7,V_KIND(a5)
        bsr     saved_choices
        move.b  d2,V_REGION(a5)
        move.b  d3,V_MODE(a5)
        bsr     start_buttons
        bsr     next_frame
        bsr     load_colours                    ; in the vertical blank, before the header: no black band on the ground of the opening
        bsr     draw_header
        bsr     main_screen

        move.b  V_REGION(a5),d2
        move.b  V_MODE(a5),d3
        movea.l V_BUFFER(a5),a1
        move.b  V_CART(a5),d7
        bsr     .settings
        move.l  V_FRAMES(a5),d1
        moveq   #VARS_SIZE/4-1,d0               ; the work RAM zero again
.clear: clr.l   (a5)+
        dbra    d0,.clear
        moveq   #1,d0
no_entry:
        rts

; ---------------------------------------------------------------------------
; default_choices - the region and the mode when nothing is saved (spec/features/03 « Defaults »): Europe, arcade.
;   out:  d2.b  the region      d3.b  the mode      uses: nothing else
; ---------------------------------------------------------------------------
default_choices:
        moveq   #REGION_EUROPE,d2
        move.b  #MODE_ARCADE,d3
        rts

; ---------------------------------------------------------------------------
; mode_given - the mode the game will be given, for the screens: the one chosen, or Home when the program holds it
;   out:  d3.b  the mode, Z set for Home      uses: nothing else
; ---------------------------------------------------------------------------
mode_given:
        moveq   #MODE_HOME,d3
        tst.b   V_KIND(a5)
        bne     .out
        move.b  V_MODE(a5),d3
.out:   tst.b   d3
        rts

        include "entry.s"
        include "input.s"
        include "draw.s"
        include "colours.s"
        include "main.s"
        include "region.s"
        include "settings.s"
        include "tests.s"
        include "inputs.s"
        include "sound.s"
        include "about.s"
        include "card.s"
        include "saved.s"
        include "logo.s"
        include "opening.s"
        include "opening_data.s"
opening_end:
