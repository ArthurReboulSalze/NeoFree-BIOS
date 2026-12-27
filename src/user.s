; user.s - entering the game's USER slot, the dispatcher (SYSTEM_RETURN) and what follows each return (spec v1/11, v5/40, v5/50, v5/60 §6), the
; observed build's eye-catcher (v2/10), and counting frames.
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; enter_user - jump (never call) to the cartridge's USER slot with a request: the state of v1/11 « enter_user(r) ». Never returns.
;   in: d0.b the request (0, 2 or 3)
; ---------------------------------------------------------------------------
enter_user:
        move.w  #$2700,sr                       ; 1.
        lea     STACK_TOP,sp
        clr.b   OUR_OWN_PHASE                   ; the game's frames from now: the controller cells move at its calls only (spec v5/10 §1b)
        clr.b   OUR_INT1_CALL
        clr.b   OUR_IN_MESS                     ; a MESS_OUT call the game was abandoned in will not come back (v3/23 §4)
        clr.b   OUR_COIN_SEEN
        move.b  d0,OUR_REQUEST                  ; the request being served, for us (spec v5/60 §6)
        lea     BIOS_VARS_BASE,a5               ; 2. the variables
        move.b  d0,V_USER_REQUEST(a5)
        sne     d1                              ; 0 for request 0, $FF otherwise
        neg.b   d1                              ; the mode: 0 or 1
        move.b  d1,V_USER_MODE(a5)
        add.b   d1,d1
        move.b  d1,V_SYSRET_STATUS(a5)          ; 0 or 2 (Q-010: as the games see it at the entries)
        or.b    #SYSTEM_MODE_SYSTEM,d1          ; $80 or $82
        move.b  d1,V_SYSTEM_MODE(a5)
        clr.b   V_BLANK_SERVED(a5)              ; (spec v5/10 §1c; BIOS_CREDIT_DEC1 and 2 stay as they are, v1/11 step 2)
        clr.b   V_START_FLAG(a5)
        clr.b   V_FRAME_SKIP(a5)                ; 0 at request 0, 9 at requests 2 and 3 (spec v1/11 step 2, spec v2.4, v3.3)
        tst.b   d0
        beq     .skip
        move.b  #FRAME_SKIP_GAME,V_FRAME_SKIP(a5)
        move.l  #MESS_BUFFER,V_MESS_POINT(a5)   ; no message waits, none is being written (v3/23 §4, spec-v5.19)
        clr.b   V_MESS_BUSY(a5)
        cmp.b   #LINE_TRACKBALL,OUR_GAME_LINE   ; the game with a trackball: STATUS $00 until the next update (spec v5/30 §5)
        bne     .skip
        clr.b   V_P1_CONTROL(a5)
        clr.b   V_P2_CONTROL(a5)
.skip:

        move.b  d0,REG_SWPROM                   ; 3. the hardware, in the order of v1/11: the cartridge's vectors,
        cmp.b   #KIND_CONSOLE,OUR_KIND
        beq     .console
        move.b  d0,REG_CRTFIX                   ; its fix tiles and Z80 ROM,
        move.b  d0,REG_CRDLOCK1                 ; memory card locked,
        move.b  d0,REG_CRDLOCK2
        move.b  d0,REG_SRAMLOCK                 ; backup RAM locked,
        tst.b   d0
        bne     .palette
        move.l  #INIT_MARK_1,OUR_INIT_MARK      ; (request 0: our mark for init, until it returns, should the game restart the machine: spec v5/50 §2b)
        move.l  #INIT_MARK_2,OUR_INIT_MARK+4
        move.w  CART_NGH,OUR_INIT_NGH           ; (whose it is: a cartridge of several games may start another)
        bra     .palette
.console:                                       ; (of these four, a console has the card's two: spec v5/90 §2, v5/100 §1. Not by a BSR: a game's block may end
        move.b  d0,REG_CRDLOCK1                 ; where the stack begins)
        move.b  d0,REG_CRDLOCK2
.palette:
        clr.b   OUR_CARD_OPEN                   ; (the call that had opened it was left)
        move.b  d0,REG_PALBANK1                 ; the palette bank,
        move.w  #LSPCMODE_V1,REG_LSPCMODE
        move.w  #IRQACK_ALL,REG_IRQACK          ; then every pending interrupt acknowledged

        and.l   #$FF,d0                         ; 4. the registers: D0 = the request,
        move.l  #$80,d1                         ; D1 = $80 at request 0, $FF82 at the others
        tst.b   d0
        beq     .registers
        move.w  #$FF82,d1
.registers:
        movem.l user_registers(pc),d2-d7/a0-a6  ; D7, A3, A4, A5 as observed; the rest 0
        move.w  #$2700,sr                       ; exactly $2700 (the flags of the tests above cleared)
        jmp     CART_USER                       ; 5.

user_registers:
        dc.l    0,0,0,0,0,$FFFF                 ; d2-d7
        dc.l    0,0,0,BIOS_VARS_BASE,BACKUP_RAM+$8000,STACK_TOP,0       ; a0-a6

; ---------------------------------------------------------------------------
; system_return - $C00444, the dispatcher: the game's USER routine jumps here when it is done (v1/11 step 4).
;   request 0 served: S3, then request 2; for $114 = 0 the picture cleared and a coin watched before it (the short start, spec v5/50 §2).
;   request 3 served (a play has ended): the title if a credit is left, else the demo (spec v5/40 §2).
;   request 2 served (the demo has ended): the demo again (spec v5/40 §3; for $114 = 0, spec v5/50 §2). With BIOS_USER_MODE 2, whatever the
;   request, a play has ended (v5/60 §6: in the US it runs in request 2).
;   After each of them the game's block is saved (v3/20 §3, spec-v5.19): the high scores a player made outlive the power.
;   In the observed build (start_observed), $114 = 0 goes through our eye-catcher instead (v2/10, v5/40 §3).
;   Our own test cartridges (NGH TEST_NGH_FIRST and up) keep v0's « USER RETURNED r » screen for requests 2 and 3 (spec v5/40 §4).
; ---------------------------------------------------------------------------
system_return:
        move.w  #$2700,sr                       ; first: the game's stack and interrupts are left behind
        lea     STACK_TOP,sp
        clr.l   OUR_INIT_MARK                   ; request 0 has returned: a restart from now on is an ordinary one (spec v5/50 §2b)
        moveq   #0,d7
        move.b  OUR_REQUEST,d7                  ; ours: a game may write $10FDAE (spec v5/60 §6)
        move.l  d7,TEST_RETURN_REQ              ; the test words of v0
        addq.l  #1,TEST_RETURN_COUNT
        cmp.b   #KIND_CONSOLE,OUR_KIND
        beq     .console
        tst.b   d7
        bne     .returned
        lea     OUR_STACK,sp                    ; our own stack: a block that ends at $10F2FF is kept as request 0 left it (v3/20 §3; review of batch 1)
        st      OUR_OWN_PHASE                   ; our frames until the next entry update the controller cells (spec v5/10 §1b) and take coins
        bsr     end_border                      ; S3 (v3/21 rule 3, spec v3.3) never in the frame of the return: the next one,
        bsr     wait_frame
        bsr     save_block                      ; the game's block as request 0 left it (v3/20 §3), in a frame of its own (finding 7)
        bsr     place_cells                     ; and the cells of its place, for the entries that follow (v3/20 §1, v3.5)
        bsr     late_block                      ; or the one after for a block of more than 2 KiB
        tst.b   CART_EYECATCH                   ; S3's frame, before request 2: the cells (rotd); the eye-catcher games keep request 0's
        beq     .prepare                        ; (their signatures: 00 00 at 300-500)
        lea     BIOS_VARS_BASE,a5
        clr.b   V_SYSTEM_MODE(a5)
        move.b  #SYSRET_GAME,V_SYSRET_STATUS(a5)
        move.b  #1,V_USER_MODE(a5)
.prepare:
        move.l  OUR_FRAMES,d0                   ; S4 seven frames after this $01, counted from its frame (rule 8, v3.6)
        addq.l  #S4_AFTER,d0
        move.l  d0,OUR_S4_FRAME
        bsr     sound_prepare                   ; the game's program prepares,
        bsr     count_border                    ; (rule 8: a reply in the bottom border, that frame counted)
        move.b  d0,REG_CRTFIX                   ; the cartridge's ROMs,
        bsr     sound_restart                   ; its program from its reset; once more a little later, or a frame later for a block of
        cmp.w   #S3_SPLIT_BLOCK,CART_BLOCK_SIZE ; 1 KiB or more
        bhs     .split
        bsr     sound_gap
        bra     .again
.split: bsr     wait_frame
.again: bsr     sound_restart
        tst.b   CART_EYECATCH                   ; 0: the short start (spec v5/50); 1 or 2: the attract
        beq     after_s3
        bsr     last_frame                      ; the entry in the frame after S3's last $03
        bra     enter_next

; A home console (spec v5/90 §1), whatever $114 is: $03 and the picture cleared in R + 2, request 2 in R + 3. For $114 = 0 the shadow off after request 0. Nothing is saved: there is no board's
; memory. The same after a return from request 2 (Q-067); after a play BIOS_TITLE_MODE is cleared, as in play_ended.
.console:
        lea     OUR_STACK,sp                    ; (as above: the game's block stays as the game left it)
        st      OUR_OWN_PHASE
        cmp.b   #USER_MODE_GAME,BIOS_VARS_BASE+V_USER_MODE
        bne     .wait
        clr.b   BIOS_VARS_BASE+V_TITLE_MODE
.wait:  bsr     end_border
        bsr     wait_frame                      ; R + 1
        bsr     wait_frame                      ; R + 2
        bsr     sound_restart
        or.b    CART_EYECATCH,d7                ; the shadow off where the original shows its own opening, and nowhere else (v1/11 step 3a)
        bne     .shadow
        move.b  d0,REG_NOSHADOW
.shadow:
        bsr     last_frame                      ; R + 3
        bra     enter_next

.returned:
        cmp.w   #TEST_NGH_FIRST,CART_NGH        ; our test cartridge: the screen of v0
        bhs     .screen
        lea     OUR_STACK,sp                    ; (as above: the block is kept as the game left it)
        st      OUR_OWN_PHASE                   ; our frames until the next entry update the controller cells (spec v5/10 §1b)
        lea     BIOS_VARS_BASE,a5               ; in frame R: $10FEE1 = $FF, $10FD80 = $02 (spec v5/40 §2, §3)
        move.b  #FRAME_SKIP_DEMO_END,V_FRAME_SKIP(a5)
        move.b  #SYSTEM_MODE_ROM_VBLANK,V_SYSTEM_MODE(a5)
        cmp.b   #USER_MODE_GAME,V_USER_MODE(a5) ; a game was being played: a play's end (v5/60 §6)
        bne     .r1
        moveq   #REQUEST_TITLE,d7
.r1:    bsr     end_border
        bsr     wait_frame                      ; R + 1
        bsr     save_block                      ; whatever comes next (v3/20 §3, spec-v5.19)
        cmp.b   #REQUEST_TITLE,d7
        beq     play_ended
        bra     demo_ended

.screen:
        bsr     sound_to_board                  ; our program on the Z80 before our screen (v3/21 rule 7)
        bsr     video_init                      ; our vectors and fix tiles again, and a clean picture for our text
        moveq   #12,d0
        moveq   #16,d1
        lea     text_user_returned(pc),a0
        bsr     print
        move.w  d7,d0
        bsr     put_dec
        bra     idle

; ---------------------------------------------------------------------------
; late_block - after save_block, one frame more for a block of more than 2 KiB: its copy takes a good part of the frame, and what follows is
; counted from a frame's start (v3/21 rule 8, v5/40 §2: the reference takes that frame too).    uses: nothing but the flags
; ---------------------------------------------------------------------------
late_block:
        cmp.w   #S3_LATE_BLOCK,CART_BLOCK_SIZE
        bhi     wait_frame
        rts

; ---------------------------------------------------------------------------
; play_ended - spec v5/40 §2: in frame R + 1 after a return from request 3 (R + 2 for a large block: late_block, and the entry in R + 3),
; BIOS_TITLE_MODE cleared and the cells of the coming entry, $03 (as S5); in R + 2 the next request: the title if a credit is left (and the
; DEMO_END of v5/60 §5), else the demo.
; demo_ended - spec v5/40 §3: in frame R + 1 after a return from request 2. $114 = 0: S3 in R + 1, then the short start (spec v5/50 §2; in the
; observed build our eye-catcher again, counted from R: S4 in R + 8, request 2 in R + 469 without a coin). Otherwise: S3 in R + 2, its second
; $03 in R + 3, the entry in R + 4 ($114 = 2 is served as 1).
;   in: a5 = BIOS_VARS_BASE, our own phase    Never return.
; ---------------------------------------------------------------------------
play_ended:
        bsr     late_block
        clr.b   V_TITLE_MODE(a5)                ; $10FEC5 = $00
        move.b  #SYSRET_GAME,V_SYSRET_STATUS(a5)
        move.b  #SYSTEM_MODE_ROM_VBLANK,V_SYSTEM_MODE(a5)
        move.b  #FRAME_SKIP_ENTRY,V_FRAME_SKIP(a5)
        move.b  #1,V_USER_MODE(a5)
        bsr     next_request                    ; a credit left: the auto-start timer set again, as a coin sets it (spec-v5.10, v5/40 §2)
        cmp.b   #REQUEST_TITLE,d0
        bne     .restart
        move.b  #COMPULSION_SECONDS,V_COMPULSION_TIMER(a5)
        move.b  #FRAMES_PER_SECOND,V_COMPULSION_FRAME(a5)
.restart:
        bsr     sound_restart                   ; $03 one frame before the entry
        bsr     last_frame                      ; R + 2
        ; fall through

; ---------------------------------------------------------------------------
; next_request - d0.b = the request to enter where request 2 or 3 comes next (v5/60 §6): the title when a credit is left (never in the US, nor in
; Home mode: v5/70 §3), else the demo.    uses: d0
; enter_next - enter it.    Never returns.
; ---------------------------------------------------------------------------
enter_next:
        bsr     next_request
        bra     enter_user

next_request:
        moveq   #REQUEST_ATTRACT,d0
        tst.b   BIOS_VARS_BASE+V_MVS_FLAG
        beq     .done
        cmp.b   #REGION_US,BIOS_VARS_BASE+V_COUNTRY_CODE
        beq     .done
        tst.b   BRAM_CREDITS_P1
        beq     .done
        moveq   #REQUEST_TITLE,d0
.done:  rts

demo_ended:
        tst.b   CART_EYECATCH
        beq     .eyecatcher
        move.b  #SYSRET_GAME,V_SYSRET_STATUS(a5)
        bsr     wait_frame                      ; R + 2: S3
        bsr     sound_prepare
        bsr     count_border                    ; (v3/21 rule 8: a reply in the bottom border, that frame counted)
        move.b  d0,REG_CRTFIX
        bsr     sound_restart
        bsr     wait_frame                      ; R + 3: its second $03
        bsr     sound_restart
        lea     BIOS_VARS_BASE,a5
        move.b  #SYSTEM_MODE_ROM_VBLANK,V_SYSTEM_MODE(a5)
        move.b  #FRAME_SKIP_ENTRY,V_FRAME_SKIP(a5)
        move.b  #1,V_USER_MODE(a5)
        bsr     last_frame                      ; R + 4
        bra     enter_next
.eyecatcher:
        bsr     late_block
        move.b  start_observed(pc),d0
        beq     .s3
        move.b  #SYSRET_EYECATCH,V_SYSRET_STATUS(a5)            ; the observed build: the eye-catcher's cells,
        clr.b   V_USER_MODE(a5)
        move.b  #SYSTEM_MODE_EYECATCH,V_SYSTEM_MODE(a5)
        move.l  OUR_FRAMES,d0                   ; its end and S4, counted from this frame, R + 1
        move.l  d0,d1
        add.l   #RETURN_EYE_END,d0
        move.l  d0,OUR_EYE_END
        addq.l  #S4_AFTER,d1
        move.l  d1,OUR_S4_FRAME
        st      OUR_EYE_AGAIN
.s3:    bsr     sound_prepare                   ; S3: $01, the cartridge's ROMs, $03 twice
        bsr     count_border
        move.b  d0,REG_CRTFIX
        bsr     sound_restart
        bsr     sound_gap
        bsr     sound_restart
        move.b  start_observed(pc),d0
        bne     eyecatcher_phase
        bra     short_start

; ---------------------------------------------------------------------------
; The short start, spec v5/50 §2: a game that leaves its eye-catcher to the system ROM ($114 = 0) is entered as soon as its sound program has
; restarted and its picture is clean, with no wait of ours.
; after_s3 - request 0 served and S3 done: the short start, or our eye-catcher in the observed build.
; short_start - the picture cleared, then the entry in the next frame, which is later than S3's last $03: at the latest 8 frames after the
; game's return.
;   Never return.
; ---------------------------------------------------------------------------
after_s3:
        move.b  start_observed(pc),d0
        bne     eyecatcher
short_start:
        move.w  #CLEAR_LINES,d0                 ; within one frame (v3/21 rule 8)
        bsr     room_for
        move.b  d0,REG_NOSHADOW                 ; the shadow off, on this way only (v1/11 step 3a)
        bsr     last_frame                      ; the cartridge's fix and Z80 ROMs stay: its sound program runs
        bra     enter_next

; ---------------------------------------------------------------------------
; last_frame - the frame before an entry of request 2 or 3 (spec v1/11 step 3a): the picture cleared, then the next frame, counted. The entry's frame does not
; move: when the work before the clearing has left too little of this frame (a late reply to $01), the border that passes meanwhile is the one waited for.
;   uses: d0-d5, a0-a3
; clear_picture - the picture as step 3a has it, about 110 lines of a frame: every colour of the bank of $3A001F at 0, the sprites as LSP_1st leaves them, a
; blank fix map. Nothing else: not the other maps of SCB1, not $7500-$7FFF, not the other bank.
; The colours first, about 25 lines, the time of the vertical blank: the game's backdrop would show, for a frame, where its sprites are gone (sengoku3's is white).
; clear_colours - that part alone, for init too.
;   uses: d0-d5, a0-a3
; ---------------------------------------------------------------------------
last_frame:
        move.w  REG_LSPCMODE,-(sp)
        bsr     clear_picture
        move.w  REG_LSPCMODE,d0
        cmp.w   (sp)+,d0
        bhs     wait_frame
        bra     count_frame

clear_picture:
        bsr     clear_colours
        bsr     lsp_1st
        move.w  #FIX_MAP,(a0)
        moveq   #' ',d0
        move.w  #FIX_COLUMNS*FIX_ROWS-1,d1
.fix:   move.w  d0,2(a0)                        ; 22 cycles a write: more than the 12 needed [W-069]
        dbra    d1,.fix
        kick
        rts

clear_colours:
        move.b  d0,REG_PALBANK1
        bsr     zero_regs
        lea     PALETTE_RAM+PALETTE_WORDS*2,a0
        moveq   #PALETTE_WORDS/64-1,d5
.colours:
        rept    4
        movem.l d0-d4/a1-a3,-(a0)               ; 16 colours a store, from the top down: the backdrop is the first
        endr
        dbra    d5,.colours
        kick
        rts

; ---------------------------------------------------------------------------
; eyecatcher - the observed build only (tools/build.py --start observed: the reference's timing, spec v5/50 §4); the shipped ROM never comes here.
; spec v2/10: request 0 served (or a later boot), and the cartridge leaves the eye-catcher to the system ROM ($114 = 0). We stay
; on our side (our vectors, interrupts masked, the vertical blank polled) with the cartridge's fix and Z80 ROMs kept: the game's sound program
; plays the eye-catcher's music, $02, S4 of v3/21. Our screen is blank (spec v3.1: no board fix while the game's program runs). Request 2
; EYECATCH_FRAMES frames after request 0's frame (EYECATCH_LATER after F on a boot without request 0; F as it was, late after a long menu), and
; $03 one frame before it, which ends the music (v5/50 §4). BIOS_FRAME_SKIP is 10 at the start and goes down to 0, one a frame (v2/12 §2). A coin
; meanwhile (our_look, each frame) ends it: $03 one frame before the next request (S5), entered two frames later: 3, or 2 in the US (v5/60 §6). The
; game hears its COIN_SOUND once it runs (SYSTEM_IO, io.s; v2/12 §3). Never returns.
; eyecatcher_phase - the same after a return from request 2 (demo_ended: OUR_EYE_END, OUR_S4_FRAME and OUR_EYE_AGAIN set; spec v5/40 §3).
; ---------------------------------------------------------------------------
eyecatcher:
        clr.b   OUR_EYE_AGAIN                   ; (OUR_EYE_END: before_first_entry)
eyecatcher_phase:
        lea     OUR_STACK,sp                    ; our own stack: a block given back before the entry cannot lie under it (finding 13)
        st      OUR_OWN_PHASE                   ; (a later boot comes here from its frame F)
        move.w  #CLEAR_LINES,d0                 ; the picture cleared within a frame (rule 8); 150: too large for moveq (review of batch 1)
        bsr     room_for
        move.b  d0,REG_NOSHADOW
        bsr     clear_picture
        lea     BIOS_VARS_BASE,a5
        move.b  #SYSTEM_MODE_EYECATCH,V_SYSTEM_MODE(a5)
        move.b  #SYSRET_EYECATCH,V_SYSRET_STATUS(a5)
        move.b  #FRAME_SKIP_ENTRY,V_FRAME_SKIP(a5)
.frame: bsr     wait_frame
        move.l  OUR_S4_FRAME,d0                 ; S4: the eye-catcher's music
        beq     .music
        cmp.l   OUR_FRAMES,d0
        bhi     .music
        move.b  #SOUND_EYECATCH,REG_SOUND
        clr.l   OUR_S4_FRAME
.music: lea     BIOS_VARS_BASE,a5
        tst.b   V_FRAME_SKIP(a5)
        beq     .read
        subq.b  #1,V_FRAME_SKIP(a5)
.read:  tst.b   OUR_COIN_SEEN                   ; (read as the frame was counted) a coin ends the phase, in the US too,
        bne     .coin
        bsr     next_request                    ; and so does one the game took in request 0
        cmp.b   #REQUEST_TITLE,d0
        beq     .coin
        move.l  OUR_EYE_END,d0
        subq.l  #1,d0
        cmp.l   OUR_FRAMES,d0
        bne     .last
        bsr     restore_pending                 ; a later boot: the block back in the frame before the entry (v3/20 §3, finding 7)
        bsr     sound_restart                   ; $03 one frame before the entry: the music ends (spec v5/50 §4)
        tst.b   OUR_EYE_AGAIN
        beq     .last
        lea     BIOS_VARS_BASE,a5               ; after a return from request 2: $10FD81 = $02, $10FDAF = $01 (spec v5/40 §3)
        move.b  #SYSRET_GAME,V_SYSRET_STATUS(a5)
        move.b  #1,V_USER_MODE(a5)
.last:  move.l  OUR_EYE_END,d0
        cmp.l   OUR_FRAMES,d0
        bhi     .frame
        bra     .enter
.coin:  bsr     wait_frame
        bsr     sound_restart                   ; S5: $03 one frame before the entry
        bsr     restore_pending                 ; a later boot: the block back in that frame (v3/20 §3, finding 7)
        bsr     wait_frame
.enter: bsr     restore_pending                 ; on every way out of the phase (nothing the second time)
        bra     enter_next                      ; the picture is still the blank one of the phase's start: no clearing again, the entry comes
                                                ; early in its frame (turfmast: $82 at 607, $10FEC5 at 612, probes-v3 §18-§19)

; ---------------------------------------------------------------------------
; wait_frame - wait for the next frame, by polling the line counter (interrupts stay masked), and count it.
;   A frame is counted when the counter leaves the bottom border (lines $1F0-$1FF) [W-072]. The watchdog is kicked all along.
;   uses: nothing but the flags
; wait_until_frame - wait_frame until OUR_FRAMES >= d0.l.
; ---------------------------------------------------------------------------
wait_frame:
.above: kick
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        blo     .above                          ; until the bottom border
.below: kick
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        bhs     .below                          ; until it wraps to the next frame
        bra     count_frame

; count_frame - one frame more on our count; in a phase of our own (OUR_OWN_PHASE), one update of the controller cells (spec v5/10 §1b: the
; reference updates them once in each frame of its own phases) and one look at the coins (v5/60 §2).
;   uses: nothing but the flags
count_frame:
        addq.l  #1,OUR_FRAMES
        tst.b   OUR_OWN_PHASE
        beq     .done
        movem.l d0-d3/a0/a5,-(sp)
        lea     BIOS_VARS_BASE,a5
        bsr     our_look
        movem.l (sp)+,d0-d3/a0/a5
.done:  rts

; end_border - if the line counter is in the bottom border, wait until it leaves it, without counting a frame: the next wait_frame is then a
; whole frame. For a wait that starts inside a vertical-blank interrupt (SYSTEM_IO runs in the border; review of wave 1, finding 1).
;   uses: nothing but the flags
end_border:
        kick
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        bhs     end_border
        rts

; room_for - work of d0 lines is about to start: if fewer lines are left before the bottom border, wait for the next frame first (counted),
; so that the work does not cross a border our count would miss (v3/21 rule 8; a late reply to $01 leaves little of its frame).
;   in: d0.w the lines    uses: d0
room_for:
        lsl.w   #7,d0
        neg.w   d0
        add.w   #LINE_BOTTOM,d0                 ; the last line at which the work still fits
        cmp.w   REG_LSPCMODE,d0
        bhs     .fits
        bra     wait_frame
.fits:  rts

; count_border - if the line counter is in the bottom border, wait until it leaves it and count that frame, as wait_frame does: for a step
; that ended inside a border (a reply to $01 that came in it; v3/21 rule 8, spec v3.6).
;   uses: nothing but the flags
count_border:
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        blo     .done
.wait:  kick
        cmp.w   #LINE_BOTTOM,REG_LSPCMODE
        bhs     .wait
        bra     count_frame
.done:  rts

wait_until_frame:
        cmp.l   OUR_FRAMES,d0
        bls     .done
        bsr     wait_frame
        bra     wait_until_frame
.done:  rts
