; bios.s - the open system ROM, the core's unit: the entry table, the init, the boot's steps, our screens.
;
; Written from spec/v0 to spec/v5, spec/features/01 and 06 §3 only; see docs/CLEAN_ROOM.md. Build: python tools/build.py.
; The menu module is a separate unit at $C10000 (src/menu/ or the stub src/menu_stub.s), reached only through MENU_BOOT.
;
; Image (spec/v0/01): 128 KiB at $C00000, big-endian (the file is byte-swapped by the build).
;   $000-$07F  vectors 0-31 (the switchable part)      $402-$5FF  the jump table, 85 entries of 6 bytes (JMP absolute.l)
;   $080-$401  zero                                     $600-$1FFF our mark (spec v5/80 §5), code
;   $2000-$43FF  the lookup tables, put there by the build (tools/gen_tables.py, spec/v5/20)
;   $4400-     HOW_TO_PLAY's picture, the calendar, the memory card, MESS_OUT, the per-game list; zero to $FFFF    $10000-$1FFFF  the menu's unit
;
; Files: hw.inc (addresses), bios.s (vectors, jump table, init, the boot's steps, exceptions), user.s (entering the game, the dispatcher, the
; returns, frames), io.s (SYSTEM_IO, SYSTEM_INT1: coins, Start, the controller cells, the auto-start timer, the demo end), services.s (the credits,
; the card, the fix and sprite clears, HOW_TO_PLAY), records.s (backup RAM), sound.s (the handshake with the Z80), calendar.s (READ_CALENDAR), memcard.s (the memory card),
; messages.s (MESS_OUT), text.s (the fix layer), htp_picture.s (HOW_TO_PLAY's screen), per_game.s (the per-game list); sm1.z80, the board's Z80 program, is a ROM of its own.
; The system ROM's own code runs with interrupts masked (SR = $2700) and polls the vertical blank; the game's interrupts reach it only
; through the game's own handler (SYSTEM_IO) or by a jump to SYSTEM_INT1. HOW_TO_PLAY alone lets them through, while its screen waits.
; MIT licence, see ../LICENSE.

        include "hw.inc"

JT_FIRST        equ SYSTEM_ROM+$402     ; the first jump-table entry: also the reset PC
JT_END          equ SYSTEM_ROM+$600     ; 85 entries, $C00402 to $C005FA

; ============================================================ vectors 0-31 ===
        org     SYSTEM_ROM
        dc.l    STACK_TOP                       ; 0: SSP
        dc.l    JT_FIRST                        ; 1: PC = the init entry [spec v0/01]
vector  set     2
        rept    30                              ; 2-31: each to its own stub, which knows its number
        dc.l    exception_stubs+(vector-2)*STUB_SIZE
vector  set     vector+1
        endr

; ============================================================ jump table ===
; spec v1/13. Every entry is a JMP absolute.l; an entry with no service jumps to a shared RTS.
        org     JT_FIRST
        rept    9                               ; $C00402-$C00432
        jmp     init
        endr
        jmp     system_int1                     ; $C00438 SYSTEM_INT1 (a complete vertical-blank handler)
        jmp     system_int2                     ; $C0043E SYSTEM_INT2
        jmp     system_return                   ; $C00444 SYSTEM_RETURN
        jmp     system_io                       ; $C0044A SYSTEM_IO
        jmp     credit_check                    ; $C00450 CREDIT_CHECK
        jmp     credit_down                     ; $C00456 CREDIT_DOWN
        jmp     read_calendar                   ; $C0045C READ_CALENDAR
        jmp     no_service                      ; $C00462 SETUP_CALENDAR (v3/22 §2: RTS)
        jmp     card                            ; $C00468 CARD
        jmp     card_error                      ; $C0046E CARD_ERROR
        jmp     how_to_play                     ; $C00474 HOW_TO_PLAY
        rept    12                              ; $C0047A ... $C004BC
        jmp     no_service
        endr
        jmp     fix_clear                       ; $C004C2 FIX_CLEAR
        jmp     lsp_1st                         ; $C004C8 LSP_1st
        jmp     mess_out                        ; $C004CE MESS_OUT
        rept    50                              ; $C004D4 ... $C005FA
        jmp     no_service
        endr
        if      *-JT_END                        ; the table must end exactly at $C00600:
        org     0                               ; code below the image base makes the build fail
        dc.w    0
        endif

; ================================================================ code ===
        org     JT_END                          ; an overlap with the table is an assembly error
; The mark a program reads to know that a ROM can be told to hold Home (spec v5/80 §5). Its place, its form and the meaning of a bit never change.
rom_mark:
        dc.b    'NeoFree',0
        dc.w    ROM_VERSION
        dc.w    ROM_SUPPORTS
        dc.b    'NeoFree BIOS 2 MIT',0          ; for a reader: the same version; no program reads it
        even

; ---------------------------------------------------------------------------
; init - the target of the nine init entries (spec v0/02 with the changes of v1/00, then v1/11 steps 1-3). Never returns.
; ---------------------------------------------------------------------------
init:
        move.w  #$2700,sr                       ; 1. supervisor, interrupts masked
        lea     STACK_TOP,sp
        kick                                    ; 2.
        move.w  #IRQACK_ALL,REG_IRQACK          ; 3. acknowledge all pending interrupts
        bsr     card_lock                       ; the memory card shut, on the three kinds: a game may have been left in the middle of a save (spec v5/100 §1)

; A game that restarts the machine in its request 0 (spec v5/50 §2b): the mark enter_user left is still whole, and the cartridge is the one it was left for.
; Read here, before the clear, kept in a6: 0 if so.
        movem.l OUR_INIT_MARK,d5-d6
        sub.l   #INIT_MARK_1,d5
        sub.l   #INIT_MARK_2,d6
        or.l    d5,d6
        moveq   #0,d5
        move.w  OUR_INIT_NGH,d5
        sub.w   CART_NGH,d5
        or.l    d5,d6
        movea.l d6,a6
        bne     .clear_ram
        bsr     clear_colours                   ; its picture gone at once: black until the entry
.clear_ram:

; 4. Clear the work RAM, all but the init counter, which goes up by one. The return address of zero_regs is popped before the clear.
        move.l  TEST_INIT_COUNT,d7
        addq.l  #1,d7
        bsr     zero_regs
        lea     WORK_RAM+WORK_RAM_SIZE,a0
        moveq   #WORK_RAM_SIZE/8192-1,d6        ; 8 blocks of 8 KiB, a kick for each
.ram:   kick
        move.w  #8192/32-1,d5
.ram32: movem.l d0-d4/a1-a3,-(a0)               ; 32 bytes per store, from the top down
        dbra    d5,.ram32
        dbra    d6,.ram
        move.l  d7,TEST_INIT_COUNT
        move.l  a6,d0
        bne     .kind
        addq.b  #1,OUR_RESTARTED
.kind:
        bsr     find_kind                       ; an arcade board, one whose program holds Home, or a console (records.s, spec v5/80)
        cmp.b   #KIND_CONSOLE,OUR_KIND
        bne     .board
        moveq   #0,d0                           ; a console: its one output, and nothing else of the board (spec v5/90 §2; no CLR, which reads first)
        move.b  d0,REG_CONSOLE_OUT
        bsr     video_init
        clr.w   PALETTE_RAM+2                   ; and no colour for a letter: the picture is blank whatever the cartridge's tiles hold, or no cartridge
        bsr     cart_present
        bra     .no_list
.board: lea     exception_stubs(pc),a0          ; a reset selects our vectors: with others, a game jumped here, and its sound program runs. The
        cmpa.l  VECTOR_BUS_ERROR,a0             ; Z80 goes back to ours before the board's ROMs are selected (our design, for the reason of v3/21 rule 7)
        beq     .reset
        bsr     sound_to_board                  ; (the frames it waits for a reply count towards the first entry)
.reset: bsr     video_init                      ; 5-10. (11: the Z80 is left alone)

; 12. Backup RAM: kept when it holds our records, cleared on a fresh machine (records.s, spec v3/20 §3).
        bsr     bram_prepare

; The coin lockouts engaged, as a reset leaves them (a game may have jumped here): no coin is swallowed in our opening or menu (v5/60 §2).
        move.b  d0,REG_SETCL1
        move.b  d0,REG_SETCL2

; The menu module, once per boot (spec/features/01 §3): told whether a cartridge is present, the kind of machine and whether the game has just restarted
; it, it returns the region, the mode and maybe the player's soft-DIP bytes. It may change d5-d7 and a0-a6: the cartridge is looked for again after it (nothing is left on the stack).
        bsr     cart_present
        tst.b   d0
        beq     .no_list
        bsr     find_game_line                  ; a game with a line of its own (spec v5/30): looked for here, so that the opening gives the time it takes
.no_list:
        lea     OUR_MENU_DIPS,a0
        moveq   #0,d1                           ; the opening's budget in d1.l (spec/features/01 §3, 06 §3; C5): the frames up to F - 6, F
        cmp.b   #KIND_CONSOLE,OUR_KIND          ; this boot's first entry (first_frame), less those counted since init; 0 on a console, after a
        beq     .budget                         ; game's restart (spec v5/50 §2b), or when none are left
        tst.b   OUR_RESTARTED
        bne     .budget
        bsr     first_frame
        move.l  d6,d1
        subq.l  #OPENING_MARGIN,d1
        sub.l   OUR_FRAMES,d1
        bpl     .budget
        moveq   #0,d1
.budget:
        kick
        move.b  OUR_KIND,d2
        move.b  OUR_RESTARTED,d3
        jsr     MENU_BOOT
        tst.b   OUR_KIND                        ; the program's Home wins over the menu's choice, and a console has no other (spec v5/80 §1)
        beq     .mode
        moveq   #MODE_HOME,d3
.mode:
        add.l   d1,OUR_FRAMES                   ; 1. the frames the menu waited count towards request 0
        move.b  d0,d7                           ; shown or not
        move.b  d2,d6                           ; the region (video_init uses d1-d2): 0, 1 or 2, else ours
        cmp.b   #REGION_LAST,d6
        bls     .region
        moveq   #REGION_EUROPE,d6
.region:
        bsr     cart_present
        move.b  d0,d5                           ; the cartridge flag
        tst.b   d7
        beq     .not_shown
        bsr     video_init                      ; 2. the menu used the picture
.not_shown:
        lea     BIOS_VARS_BASE,a5               ; 3. the variables the games see (v1/10); the rest of the block is zero
        move.b  d6,V_COUNTRY_CODE(a5)
        move.b  d3,V_MVS_FLAG(a5)
        move.l  #MESS_BUFFER,V_MESS_POINT(a5)   ; an empty message buffer (spec v3/23 §4)
        tst.b   d5
        beq     no_cartridge
        lea     OUR_MENU_DIPS,a0                ; the player's 16 bytes if D4 = 1; the buffer zero again either way
        lea     V_GAME_DIP(a5),a1
        moveq   #16-1,d1
.copy:  tst.b   d4
        beq     .clear
        move.b  (a0),(a1)+
.clear: clr.b   (a0)+
        dbra    d1,.copy
        tst.b   d4
        bne     .request0
        bsr     load_soft_dips                  ; the cartridge's defaults for that region
.request0:
        cmp.b   #KIND_CONSOLE,OUR_KIND
        beq     console_boot
        move.w  CART_NGH,d0                     ; 4. a game that holds a place on this board gets no request 0 (spec v3/20 §2)
        bsr     game_place
        bne     later_boot
        bsr     first_frame                     ; v1/11 step 3: request 0 at a fixed frame (later after a long menu: before_first_entry)
        bsr     before_first_entry
        move.w  CART_NGH,d0
        bsr     take_place                      ; its place, in the frame of the request-0 entry (§2, v3.4; a game may restart in it)
        tst.b   OUR_KEPT
        beq     .enter
        bsr     place_cells                     ; a used machine: the game learns its place before request 0 (v3.5)
.enter: moveq   #REQUEST_INIT,d0
        bra     enter_user

; console_boot - a home console (spec v5/90 §1): it keeps nothing, so request 0 at every power-on and restart, at the same frame for every game, its sound
; program started from its reset one frame before. (The cells of before_first_entry are zero already: no menu, no frame of ours since the clear.)
console_boot:
        moveq   #CONSOLE_FIRST-1,d0
        bsr     wait_until_frame
        bsr     sound_restart
        bsr     wait_frame
        bsr     our_look                        ; the first reading, as in frame F of every boot: a button held is no press (spec v5/10 §1b, v5/60 §2)
        moveq   #REQUEST_INIT,d0
        bra     enter_user

; later_boot - spec v3/20 §2: no request 0. The first entry, at the frame first_frame gave, is request 2, for $114 = 0 too (spec v5/50 §2; the observed build shows
; the eye-catcher first), whatever came in frame F (v5/60 §6); the game's block is given back just before it (restore_pending).
later_boot:
        lea     OUR_STACK,sp                    ; our own stack: the block given back cannot lie under it (finding 13)
        move.w  CART_NGH,d0
        bsr     boot_place
        st      OUR_RESTORE
        bsr     first_frame
        bsr     before_first_entry
        bsr     place_cells                     ; the cells of its place (v3/20 §1, v3.5)
        tst.b   CART_EYECATCH
        bne     .enter
        move.b  start_observed(pc),d0
        bne     eyecatcher
.enter: bsr     restore_pending
        moveq   #REQUEST_ATTRACT,d0
        bra     enter_user

; first_frame - d6.l = F, the frame of this boot's first entry on our count: the same on a fresh machine and on a used one (spec v5/50 §2a), and a few
; frames only after a restart that the game made in its request 0 (§2b). The observed build keeps the reference's, one for a fresh machine and one for the others (v1/11, v3/20 §2).    uses: d6
first_frame:
        move.b  start_observed(pc),d6
        bne     .observed
        move.l  #FRAME_FIRST_ENTRY,d6
        tst.b   OUR_RESTARTED
        beq     .done
        moveq   #FRAME_RESTARTED,d6
        rts
.observed:
        move.l  #FRAME_USER_INIT,d6
        tst.b   OUR_KEPT
        beq     .done
        move.l  #FRAME_LATER_BOOT,d6
.done:  rts

; before_first_entry - the steps of every boot before its first entry, then wait for that entry's frame (v3/20 §3).
;   in: d6.l the frame of the first entry (our count); when the menu was left too late for it, F is FIRST_STEPS frames from now, so that the
;   steps keep their distances and the game's sound program has its frame between the last $03 and the entry (v3/21 rules 3-4, v5/50 §2 rule 1)
before_first_entry:
        move.l  OUR_FRAMES,d0
        addq.l  #FIRST_STEPS,d0
        cmp.l   d0,d6
        bhs     .steps
        move.l  d0,d6
.steps: move.l  d6,d0
        subq.l  #FIRST_STEPS,d0
        bsr     wait_until_frame
        bsr     boot_cells                      ; F - 4: the cells,
        lea     BIOS_VARS_BASE,a5
        bsr     clear_controllers               ; the controller cells and their counter (spec v5/10 §1b),
        clr.b   V_CREDIT_DEC1(a5)               ; the credits the players need: this once in a boot (v1/11 step 2, spec-v5.17),
        clr.b   V_CREDIT_DEC2(a5)
        bsr     sound_prepare                   ; S1 (v3/21): the board's program waits in its RAM,
        move.b  d0,REG_CRTFIX                   ; and the cartridge's ROMs are selected
        move.l  OUR_FRAMES,d0
        addq.l  #S4_AFTER,d0                    ; S4 of a later boot (design): seven frames after S1
        move.l  d0,OUR_S4_FRAME
        move.l  d6,d0                           ; and the end of our eye-catcher, counted from this boot's F (the observed build, spec v5/50 §4)
        add.l   #EYECATCH_FRAMES,d0
        tst.b   OUR_RESTORE
        beq     .end
        add.l   #EYECATCH_LATER-EYECATCH_FRAMES,d0
.end:   move.l  d0,OUR_EYE_END
        move.l  d6,d0
        subq.l  #2,d0
        bsr     wait_until_frame                ; F - 2: the coin lockouts released (v5/60 §2; until then no coin reaches REG_STATUS_A [W-002]),
        tst.b   BIOS_VARS_BASE+V_MVS_FLAG       ; but in Home mode, where a coin does nothing and is given back (v5/70 §3);
        beq     .locked
        move.b  d0,REG_RESETCL1
        move.b  d0,REG_RESETCL2
.locked:
        tst.b   OUR_RESTORE                     ; S2 there on a later boot, and $03 once more at F - 1 (rule 4)
        beq     .s2
        move.b  d0,REG_CRTFIX
        bsr     sound_restart
.s2:    move.l  d6,d0
        subq.l  #1,d0
        bsr     wait_until_frame
        move.b  d0,REG_CRTFIX                   ; F - 1: S2, the game's program from its reset
        bsr     sound_restart
        move.b  d0,REG_SRAMUNLOCK               ; $D00108 = $00 at F - 1 (v3/20 §3, v3.4)
        clr.b   BRAM_D108
        move.b  d0,REG_SRAMLOCK
        tst.b   OUR_RESTORE                     ; a later boot enters request 2: no colour of ours is left (v1/11 step 3a)
        beq     .f
        bsr     clear_picture
.f:     move.l  d6,d0
        bsr     wait_until_frame
        lea     BIOS_VARS_BASE,a5               ; frame F: one update of the controller cells before the entry (spec v5/10 §1b), and the first
        bra     our_look                        ; look at the coins (v5/60 §2)

no_cartridge:                                   ; the A1 screen (on a console its letters have no colour: the picture stays blank, spec v5/90 §1)
        moveq   #14,d0
        moveq   #12,d1
        lea     text_title(pc),a0
        bsr     print
        moveq   #14,d0
        moveq   #14,d1
        lea     text_no_cartridge(pc),a0
        bsr     print
        ; fall through

; idle - the end of the paths that show a screen of ours: keep the watchdog quiet, forever.
idle:   kick
        bra     idle

; cart_present - a cartridge is present when its header starts with 'NEO-GEO' [v0/03, W-004].
;   out: d0.l 1 if present, 0 if not    uses: a0
cart_present:
        moveq   #0,d0
        lea     CART_MAGIC,a0
        cmp.l   #'NEO-',(a0)+
        bne     .done
        cmp.w   #'GE',(a0)+
        bne     .done
        cmp.b   #'O',(a0)
        bne     .done
        moveq   #1,d0
.done:  rts

; zero_regs - d0-d4 and a1-a3 to zero, for the 32-byte stores of init.
zero_regs:
        moveq   #0,d0
        moveq   #0,d1
        moveq   #0,d2
        moveq   #0,d3
        moveq   #0,d4
        movea.l d0,a1
        movea.l d0,a2
        movea.l d0,a3
        rts

; ---------------------------------------------------------------------------
; load_soft_dips - fill BIOS_GAME_DIP from the cartridge's layout for our region (v1/10, W-029):
; the 6 special bytes as they are, then the default (upper nibble) of each of the 10 simple bytes.
;   uses: d0-d1, a0-a1
; ---------------------------------------------------------------------------
load_soft_dips:
        moveq   #0,d0
        move.b  BIOS_VARS_BASE+V_COUNTRY_CODE,d0
        add.w   d0,d0
        add.w   d0,d0
        lea     CART_DIP_TABLES,a0
        move.l  0(a0,d0.w),d0                   ; the layout of this region, if it lies in one of the two program areas (spec v2/00, Q-008):
        cmp.l   #CART_PROG_FIXED,d0             ; $000140-$0FFFFF, the fixed program ROM: many games have theirs right after the header
        blo     .none                           ; (a null pointer, or one in the header or the vectors: the block stays zero)
        cmp.l   #CART_PROG_FIXED_END,d0
        blo     .read
        cmp.l   #CART_PROG_BANKED,d0            ; or $200000-$2FFFFF, the banked area as mapped at power-on (mslug)
        blo     .none
        cmp.l   #CART_PROG_BANKED_END,d0
        bhs     .none
.read:  movea.l d0,a0
        lea     DIP_NAME_SIZE(a0),a0            ; past the game's name
        lea     BIOS_VARS_BASE+V_GAME_DIP,a1
        moveq   #DIP_SPECIAL-1,d1
.special:
        move.b  (a0)+,(a1)+
        dbra    d1,.special
        moveq   #DIP_SIMPLE-1,d1
.simple:
        move.b  (a0)+,d0
        lsr.b   #4,d0
        move.b  d0,(a1)+
        dbra    d1,.simple
.none:  rts

; ---------------------------------------------------------------------------
; video_init - steps 5 to 10 of spec v0/02 (v1: palette bank by $3A001F, REG_LSPCMODE = $4000): board fix tiles, our vectors,
; the palette bank cleared, a blank fix map, no sprites, palette 0 = white text, the picture on.
;   uses: d1-d2, a0-a1 (d0 and d3-d7 are kept)
; ---------------------------------------------------------------------------
video_init:
        cmp.b   #KIND_CONSOLE,OUR_KIND          ; (a console has the cartridge's only: spec v5/90 §2)
        beq     video_keep_fix
        move.b  d0,REG_BRDFIX                   ; 5.
; video_keep_fix - the same without the board's fix tiles. (Before the entries of requests 2 and 3 the picture is cleared by clear_picture, user.s.)
video_keep_fix:
        move.b  d0,REG_SWPBIOS
        lea     REG_VRAMADDR,a0
        move.w  #LSPCMODE_V1,REG_LSPCMODE-REG_VRAMADDR(a0)      ; 6. timer interrupt off
        move.w  #1,REG_VRAMMOD-REG_VRAMADDR(a0)

        move.b  d0,REG_PALBANK1                 ; 7. the bank first, then all of it to zero
        lea     PALETTE_RAM,a1
        moveq   #0,d1
        move.w  #PALETTE_WORDS/2-1,d2
.palette:
        move.l  d1,(a1)+
        dbra    d2,.palette
        move.w  #COLOUR_REFERENCE,PALETTE_RAM
        move.w  #COLOUR_BLACK,PALETTE_RAM+PALETTE_WORDS*2-2     ; the backdrop
        kick

        move.w  #FIX_MAP,(a0)                   ; 8. the fix map: the blank tile, palette 0
        move.w  #' ',d1
        move.w  #FIX_COLUMNS*FIX_ROWS-1,d2
.fix:   move.w  d1,2(a0)                        ; 22 cycles a write: more than the 12 needed [W-069]
        dbra    d2,.fix
        kick
        move.l  d0,d2
        bsr     sprites_off                     ; no height, off the right edge (step 8, spec-v5.18)
        move.l  d2,d0
        kick

        move.w  #COLOUR_WHITE,PALETTE_RAM+2     ; 9. palette 0, colour 1 (2-15 are zero)
        move.b  d0,REG_NOSHADOW                 ; 10. the picture on
        rts

; ---------------------------------------------------------------------------
; Exceptions: vectors 2-31 each enter a stub that loads its number, then show « EXCEPTION nn » and idle (spec v0/01).
; ---------------------------------------------------------------------------
STUB_SIZE       equ 6
exception_stubs:
vector  set     2
        rept    30
        moveq   #vector,d0
        bra.w   exception
vector  set     vector+1
        endr

exception:
        move.w  #$2700,sr
        clr.l   OUR_INIT_MARK                   ; a reset from this screen is a person's: an ordinary boot (spec v5/50 §2b, spec-v5.40)
        lea     STACK_TOP,sp
        bsr     card_lock                       ; the memory card shut, as in init
        move.w  d0,d7
        cmp.b   #KIND_CONSOLE,OUR_KIND
        beq     .screen                         ; (a console has none of these)
        move.b  d0,REG_SRAMLOCK                 ; the game may have left backup RAM open; and nobody counts a coin any more: given back
        move.b  d0,REG_SETCL1
        move.b  d0,REG_SETCL2
.screen:
        bsr     sound_to_board                  ; our program on the Z80 before our screen (v3/21 rule 7)
        bsr     video_init
        moveq   #12,d0
        moveq   #12,d1
        lea     text_exception(pc),a0
        bsr     print
        move.w  d7,d0
        bsr     put_dec
        bra     idle

        include "user.s"
        include "io.s"
        include "services.s"
        include "records.s"
        include "sound.s"
        include "text.s"
        org     TABLES_END                      ; $C02000-$C043FF hold the lookup tables (spec/v5/20, tools/gen_tables.py): the rest after them
        include "htp_picture.s"
        include "calendar.s"
        include "memcard.s"
        even
        include "messages.s"

; ================================================================ text ===
text_title:             dc.b    'NeoFree BIOS',0
text_no_cartridge:      dc.b    'NO CARTRIDGE',0
text_user_returned:     dc.b    'USER RETURNED ',0
text_exception:         dc.b    'EXCEPTION ',0

; start_observed - the one byte that tells the ROM we ship (0: the short start of spec v5/50 §2, the first entry of §2a) from the build with the reference's timing
; (non-zero: tools/build.py --start observed, §4), for the comparisons with the signatures of waves 1 to 5.
start_observed:
        ifdef   START_OBSERVED
        dc.b    1
        else
        dc.b    0
        endif
        even

        include "per_game.s"                    ; the last: its list ends the core's unit (the tests write longer ones over the zeros that follow)
