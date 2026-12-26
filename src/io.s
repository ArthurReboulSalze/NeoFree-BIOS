; io.s - SYSTEM_IO, SYSTEM_INT1, SYSTEM_INT2: coins, Start, the auto-start timer and the demo end (spec v1/12, as changed by v2/12 and v5/60);
; in Home mode (V_MVS_FLAG = 0; spec v5/70) Start alone begins a game, and there are no coins, no timer and no demo end.
; The game's vertical-blank handler calls SYSTEM_IO (JSR) once a frame, or jumps to SYSTEM_INT1. Both keep every register of the game.
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; system_io - $C0044A: a subroutine, called inside the game's level-1 interrupt.
; ---------------------------------------------------------------------------
system_io:
        movem.l d0-d7/a0-a6,-(sp)
        kick                                    ; 1.
        bsr     io_frame
        bsr     lock_backup                     ; every call leaves backup RAM locked, whatever the game did (spec v3/20 §3b)
        movem.l (sp)+,d0-d7/a0-a6
        rts

; lock_backup - backup RAM write-protected, where there is one (spec v5/90 §2).    uses: nothing but the flags
lock_backup:
        cmp.b   #KIND_CONSOLE,OUR_KIND
        beq     .done
        move.b  d0,REG_SRAMLOCK
.done:  rts

; ---------------------------------------------------------------------------
; system_int1 - $C00438: a complete vertical-blank handler the game jumps to.
; system_int2 - $C0043E: the timer interrupt.
; ---------------------------------------------------------------------------
system_int1:
        movem.l d0-d7/a0-a6,-(sp)
        move.w  #IRQACK_VBLANK,REG_IRQACK
        kick
        tst.b   OUR_IN_HOW_TO_PLAY              ; the game's messages, as MESS_OUT (spec v3/23 §4), but not over HOW_TO_PLAY's screen
        bne     .frame                          ; nor inside a game's own MESS_OUT call (v3.4)
        tst.b   OUR_IN_MESS
        bne     .frame
        bsr     mess_buffer
.frame: st      OUR_INT1_CALL                   ; the coins and the cells only (spec v5/60 §1)
        bsr     io_frame
        clr.b   OUR_INT1_CALL
        clr.b   BIOS_VARS_BASE+V_BLANK_SERVED   ; for the game's main program, which may wait on it (rbff2; spec v5/10 §1c)
        bsr     lock_backup                     ; (spec v3/20 §3b)
        movem.l (sp)+,d0-d7/a0-a6
        rte

system_int2:
        move.w  #IRQACK_TIMER,REG_IRQACK
        rte

; ---------------------------------------------------------------------------
; io_frame - SYSTEM_IO after the kick, in the order of spec v2/12 §3 with the rules of v5/60. May not return: a demo end abandons the game.
; For SYSTEM_INT1 (OUR_INT1_CALL) it ends after COIN_SOUND: no timer, no demo end, no Start (v5/60 §1).
;   uses: d0-d4, a0, a5 (the game's slot subroutines may use any register: a5 is loaded again after each). d4.b = the presses of this call's own
;   reading, never in a cell: the main code of a game may be in here when its handler calls us again (docs/reviews/c7-c10.md, finding 2).
; ---------------------------------------------------------------------------
io_frame:
        lea     BIOS_VARS_BASE,a5
        bsr     read_buttons                    ; (v1/12 steps 2 and 7)
        bsr     controllers                     ; the controller cells, in every call (spec v5/10 §1)
io_coins:                                       ; (from here in a frame of the memory card's screens: card_coins, memcard.s)
        bsr     coins                           ; 1. the credits and the timer at once; COIN_SOUND waits for step 3
        tst.b   OUR_IN_HOW_TO_PLAY              ; HOW_TO_PLAY runs: no slot, no Start, no timer (v2/12 §6 step 4)
        bne     .done

; 2. The frames right after an entry: nothing more. Nor in request 0, whatever the frame: the credit only (v5/60 §2).
        tst.b   V_FRAME_SKIP(a5)
        beq     .sound
        subq.b  #1,V_FRAME_SKIP(a5)
        bcc     .done
        addq.b  #1,V_FRAME_SKIP(a5)             ; (a call that interrupted this one took the last)
.done:  rts

; 3. COIN_SOUND for each reading with a coin not yet sounded, the backup RAM unlocked around it (v1/11). The interrupts stay as the game's
; call left them: masking them would delay its timer interrupt.
.sound: tst.b   OUR_REQUEST
        beq     .done
.sounds:
        tst.b   OUR_COIN_SOUNDS
        beq     .timer
        subq.b  #1,OUR_COIN_SOUNDS
        bcc     .sound_one
        addq.b  #1,OUR_COIN_SOUNDS              ; (the same)
        bra     .timer
.sound_one:
        move.w  d4,-(sp)
        move.b  d0,REG_SRAMUNLOCK
        bsr     call_coin_sound
        move.b  d0,REG_SRAMLOCK
        move.w  (sp)+,d4
        bra     .sounds

; 4. The auto-start timer (v2/12 §4, v5/60 §4): at zero, a Start as if Start 1 were pressed. Never in the US, nor while a game is played
; (BIOS_USER_MODE 2), nor in a call that calls PLAYER_START; it is not cleared then (spec v3.2). In Home mode neither it nor the demo end (v5/70 §3).
.timer: tst.b   OUR_INT1_CALL
        bne     .done
        tst.b   V_MVS_FLAG(a5)
        beq     .start
        cmp.b   #REGION_US,V_COUNTRY_CODE(a5)
        beq     .start
        cmp.b   #USER_MODE_GAME,V_USER_MODE(a5)
        beq     .start
        bsr     start_edges
        bsr     start_allowed
        bne     .demo_end
        bsr     timer_tick
        bne     .demo_end
        bset    #0,V_STATCURNT(a5)
        bset    #0,V_STATCHANGE(a5)
        bsr     mirror_status
        moveq   #1,d0
        bra     start_players

; 5. The demo end, decided by the cells alone (v5/60 §5): not in the US, no game being played (both seen above), a credit, and the game does not
; show its title (BIOS_TITLE_MODE). BIOS_TITLE_MODE = 1, DEMO_END, the game abandoned, request 3 in the frame numbered DEMO_END's + 2 (spec v2.4).
.demo_end:
        tst.b   BRAM_CREDITS_P1
        beq     .start
        tst.b   V_TITLE_MODE(a5)
        bne     .start
        move.b  #SYSTEM_MODE_ROM_VBLANK,V_SYSTEM_MODE(a5)
        move.b  #SYSRET_DEMO_END,V_SYSRET_STATUS(a5)
        move.b  #FRAME_SKIP_DEMO_END,V_FRAME_SKIP(a5)
        move.b  #TITLE_MODE_SET,V_TITLE_MODE(a5)
        bsr     call_demo_end
        move.w  #$2700,sr                       ; abandon the game: its stack, its handler, no RTE
        lea     OUR_STACK,sp                    ; our own stack: a block that ends at $10F2FF stays as the game left it (v3/20 §3)
        st      OUR_OWN_PHASE                   ; our frames until the entry update the controller cells (spec v5/10 §1b)
        bsr     end_border                      ; two whole vertical blanks: the one we may be in does not count
        bsr     wait_frame
        bsr     sound_restart                   ; S5, S6 (v3/21): $03 one frame before the entry of request 3
        bsr     last_frame                      ; the demo's picture cleared (v1/11 step 3a)
        moveq   #REQUEST_TITLE,d0
        bra     enter_user

; 6. Start 1 and Start 2 (v5/60 §3; Home mode, v5/70 §2).
.start: bsr     start_edges
        bne     start_players
        rts

; ---------------------------------------------------------------------------
; read_buttons - step 2 of SYSTEM_IO (and the previous reading of step 7): the switches and buttons, active low, read now; d4.b = the ones pressed
; since the last reading (bits IN_...); the Start bits of BIOS_STATCURNT (held) and BIOS_STATCHANGE (just pressed: one call). At the first reading,
; in the boot's frame F, the coin switches count as up before (one already down is a coin), a Start button held is no edge (v5/60 §2).
; In Home mode (v5/70 §3, §5) the coin switches are not read at all (a console has none: v5/90 §2), and Select 1 and Select 2 are read as Start is,
; beside it in the same cells.
; One reading is whole, the interrupts masked for about 30 microseconds: each press belongs to one call, whichever interrupts the other.
;   in: a5 = BIOS_VARS_BASE    out: d4.b    uses: d0-d1
; ---------------------------------------------------------------------------
read_buttons:
        move.w  sr,-(sp)
        or.w    #$0700,sr
        bsr     coin_switches
        move.b  REG_STATUS_B,d1
        btst    #0,d1
        bne     .no_start1
        bset    #IN_START1,d0
.no_start1:
        btst    #2,d1
        bne     .no_start2
        bset    #IN_START2,d0
.no_start2:
        tst.b   V_MVS_FLAG(a5)
        bne     .arcade
        not.b   d1
        and.b   #STATUS_B_SELECTS,d1
        lsl.b   #IN_STARTS_AT,d1
        or.b    d1,d0
.arcade:
        tst.b   OUR_INPUT_READY
        bne     .ready
        move.b  d0,d1
        and.b   #IN_STARTS|IN_SELECTS,d1
        move.b  d1,OUR_INPUT_PREV
        st      OUR_INPUT_READY
.ready: move.b  OUR_INPUT_PREV,d1
        not.b   d1
        and.b   d0,d1                           ; released before, pressed now
        move.b  d1,d4
        move.b  d0,OUR_INPUT_PREV               ; 7. (done here: step 3 may never come back)
        and.b   #IN_STARTS|IN_SELECTS,d0
        lsr.b   #IN_STARTS_AT,d0
        move.b  d0,V_STATCURNT(a5)
        and.b   #IN_STARTS|IN_SELECTS,d1
        lsr.b   #IN_STARTS_AT,d1
        move.b  d1,V_STATCHANGE(a5)
        bsr     mirror_status
        move.w  (sp)+,sr
        rts

; read_coins - the coin switches and the service button alone, against the same last reading: d4.b = the ones pressed since; no cell. The interrupts are
; masked by the caller.    in: a5 = BIOS_VARS_BASE    uses: d0-d1
; coin_switches - d0.b = those that are closed now (bits IN_...); in Home mode none, and nothing is read.
read_coins:
        bsr     coin_switches
        move.b  OUR_INPUT_PREV,d1
        move.b  d1,d4
        not.b   d4
        and.b   d0,d4
        and.b   #$FF-IN_COINS,d1
        or.b    d0,d1
        move.b  d1,OUR_INPUT_PREV
        rts

coin_switches:
        moveq   #0,d0
        tst.b   V_MVS_FLAG(a5)
        beq     .done
        move.b  REG_STATUS_A,d0
        not.b   d0
        and.b   #IN_COINS,d0
.done:  rts

; mirror_status - $10FEDC-$10FEDD hold the same values as BIOS_STATCURNT and BIOS_STATCHANGE (spec v5/10 §1).    uses: nothing
mirror_status:
        move.w  V_STATCURNT(a5),V_STATCURNT_RAW(a5)
        rts

; ---------------------------------------------------------------------------
; our_look - one frame of ours, from the boot's frame F on: the Start and controller cells, and the coins (v5/60 §1 and §2). The game hears a
; coin's COIN_SOUND once it runs.
;   in: a5 = BIOS_VARS_BASE    uses: d0-d3, a0
; coins - the coin switches just pressed, d4.b (v5/60 §2): their credits, the auto-start timer set again, one COIN_SOUND to come for the reading. The
; credits are read and written with the interrupts masked (v3/20 §3b): a game may call SYSTEM_IO from its main code, and its handler too.
;   in: d4.b, a5 = BIOS_VARS_BASE    out: Z clear when there was one    uses: d0-d3, a0
; ---------------------------------------------------------------------------
our_look:
        move.w  d4,-(sp)
        bsr     read_buttons
        bsr     controllers
        bsr     coins
        beq     .done
        st      OUR_COIN_SEEN
.done:  move.w  (sp)+,d4
        rts

coins:
        moveq   #0,d1                           ; for $D00034,
        moveq   #0,d2                           ; for $D00035
        move.b  d4,d0
        move.b  V_COUNTRY_CODE(a5),d3
        btst    #IN_COIN1,d0
        beq     .coin2
        addq.b  #1,d1
.coin2: btst    #IN_COIN2,d0
        beq     .service
        cmp.b   #REGION_US,d3
        beq     .second                         ; the US: player 2's own credit
        addq.b  #1,d1
        cmp.b   #REGION_EUROPE,d3
        bne     .service
        addq.b  #1,d1                           ; Europe: two
        bra     .service
.second:
        addq.b  #1,d2
.service:
        btst    #IN_SERVICE,d0
        beq     .add
        addq.b  #1,d1
        cmp.b   #REGION_US,d3
        bne     .add
        addq.b  #1,d2
.add:   and.b   #IN_COINS,d0
        beq     .done
        move.b  #COMPULSION_SECONDS,V_COMPULSION_TIMER(a5)
        move.b  #FRAMES_PER_SECOND,V_COMPULSION_FRAME(a5)
        addq.b  #1,OUR_COIN_SOUNDS
        lea     BRAM_CREDITS_P1,a0
        bsr     add_credits
        lea     BRAM_CREDITS_P2,a0
        move.b  d2,d1
        bsr     add_credits
        moveq   #1,d0                           ; Z clear
.done:  rts

; ---------------------------------------------------------------------------
; add_credits - d1.b credits more in the cell a0 (BCD, up to 99); 0: nothing written.
; take_credit - one credit less, never below 0 (the game may have taken it by CREDIT_DOWN).
;   uses: d0-d1
; ---------------------------------------------------------------------------
add_credits:
        tst.b   d1
        bne     .add
        rts
.add:   move.w  sr,-(sp)
        or.w    #$0700,sr
        move.b  (a0),d0
        and.b   #$EF,ccr                        ; X clear for the BCD addition
        abcd    d1,d0
        bcc     store_credits
        move.b  #CREDITS_MAX,d0
        bra     store_credits

take_credit:
        move.w  sr,-(sp)
        or.w    #$0700,sr
        move.b  (a0),d0
        moveq   #1,d1
        bsr     credits_less
store_credits:                                  ; the end of both: d0.b written, SR as it was
        move.b  d0,REG_SRAMUNLOCK
        move.b  d0,(a0)
        move.b  d0,REG_SRAMLOCK
        move.w  (sp)+,sr
        rts

; ---------------------------------------------------------------------------
; controllers - one update (spec v5/10 §1b): the six controller cells of players 1 and 2 (§1): STATUS 0; PREVIOUS the CURRENT before; CURRENT
; the controller now, positive logic; CHANGE the buttons just pressed; REPEAT CURRENT at a change or when TIMER was 0, else 0; TIMER $10 at a
; change, else 8 when it was 0, else down by one; and the counter $10FE8A-8B one more. In every SYSTEM_IO and SYSTEM_INT1 call, in frame F
; (before_first_entry) and in each frame of our own phases (count_frame).
;   in: a5 = BIOS_VARS_BASE    uses: d0-d2, a0
; clear_controllers - F - 4 (spec v5/10 §1b): the cells of players 1 and 2 and $10FE88-$10FE8F zero.    in: a5 = BIOS_VARS_BASE
; ---------------------------------------------------------------------------
clear_controllers:
        clr.l   V_P1_CONTROL(a5)
        clr.l   V_P1_CONTROL+4(a5)
        clr.l   V_P1_CONTROL+8(a5)
        clr.l   V_COUNT_BLOCK(a5)
        clr.l   V_COUNT_BLOCK+4(a5)
        rts

controllers:
        addq.w  #1,V_CTRL_COUNT(a5)
        cmp.b   #LINE_TRACKBALL,OUR_GAME_LINE   ; the one game with a trackball: its cells are made otherwise (per_game.s, spec v5/30 §5)
        beq     trackball
        lea     V_P1_CONTROL(a5),a0
        move.b  REG_P1CNT,d0
        bsr     .player
        lea     V_P2_CONTROL(a5),a0
        move.b  REG_P2CNT,d0
.player:
        not.b   d0
        clr.b   (a0)                            ; STATUS
        move.b  2(a0),d1                        ; the CURRENT before
        move.b  d1,1(a0)                        ; PREVIOUS
        move.b  d0,2(a0)                        ; CURRENT
        move.b  d1,d2
        not.b   d2
        and.b   d0,d2
        move.b  d2,3(a0)                        ; CHANGE
        cmp.b   d1,d0
        bne     .changed
        tst.b   5(a0)
        bne     .count
        move.b  d0,4(a0)                        ; REPEAT once the timer has run out
        move.b  #CTRL_AGAIN,5(a0)
        rts
.count: clr.b   4(a0)
        subq.b  #1,5(a0)
        rts
.changed:
        move.b  d0,4(a0)                        ; REPEAT at a press or a release
        move.b  #CTRL_FIRST,5(a0)
        rts

; ---------------------------------------------------------------------------
; timer_tick - one call's worth of the auto-start timer (v2/12 §4): with credits and seconds left, the frame counter goes down,
; and at each wrap ($3B again) one BCD second.
;   in: a5 = BIOS_VARS_BASE    out: Z set when the seconds have just reached zero    uses: d0-d1
; ---------------------------------------------------------------------------
timer_tick:
        tst.b   BRAM_CREDITS_P1
        beq     .idle
        tst.b   V_COMPULSION_TIMER(a5)
        beq     .idle
        tst.b   V_COMPULSION_FRAME(a5)
        beq     .second
        subq.b  #1,V_COMPULSION_FRAME(a5)
        bcc     .idle
        addq.b  #1,V_COMPULSION_FRAME(a5)       ; (a call that interrupted this one took the last)
.idle:  moveq   #1,d0                           ; Z clear: time is not up
        rts
.second:
        move.b  #FRAMES_PER_SECOND,V_COMPULSION_FRAME(a5)
        move.b  V_COMPULSION_TIMER(a5),d0
        moveq   #1,d1
        and.b   #$EF,ccr                        ; X clear for the BCD subtraction
        sbcd    d1,d0
        move.b  d0,V_COMPULSION_TIMER(a5)       ; Z set when it reaches zero
        rts

; ---------------------------------------------------------------------------
; start_edges - d0.b = the Start buttons just pressed: bit 0 player 1, bit 1 player 2; Z set when none.    in: d4.b    uses: d0-d1
; start_allowed - who may start (v5/60 §3). Japan and Europe: the first Start of a game by player 2 starts both; all of them or, when the shared
; credits are too few, none. The US: each player who has a credit.
;   in: d0.b the bits of start_edges, a5 = BIOS_VARS_BASE    out: d0.b those who start; Z set when none    uses: d1
; start_players - a Start of the players d0.b: BIOS_START_FLAG as pressed, then as allowed; PLAYER_START; one credit taken for each player whose
; bit the game has kept (it clears them when it refuses the Start or takes the credit itself). In Home mode (v5/70 §2): the buttons pressed and
; nothing else, whatever the credits and BIOS_USER_MODE are, and nothing written after PLAYER_START.
;   in: d0.b (not 0), a5 = BIOS_VARS_BASE    uses: d0-d2, a0, a5
; ---------------------------------------------------------------------------
start_edges:
        move.b  d4,d0
        and.b   #IN_STARTS,d0
        lsr.b   #IN_STARTS_AT,d0                ; bits 0 and 2
        move.b  d0,d1
        lsr.b   #1,d1
        or.b    d1,d0
        and.b   #3,d0
        rts

start_allowed:
        cmp.b   #REGION_US,V_COUNTRY_CODE(a5)
        beq     .us
        btst    #1,d0
        beq     .count
        cmp.b   #USER_MODE_GAME,V_USER_MODE(a5)
        beq     .count
        bset    #0,d0
.count: moveq   #1,d1                           ; the credits they need
        cmp.b   #3,d0
        bne     .need
        moveq   #2,d1
.need:  cmp.b   BRAM_CREDITS_P1,d1
        bls     .done
        moveq   #0,d0
.done:  tst.b   d0
        rts
.us:    tst.b   BRAM_CREDITS_P1
        bne     .us2
        bclr    #0,d0
.us2:   tst.b   BRAM_CREDITS_P2
        bne     .done
        bclr    #1,d0
        bra     .done

start_players:
        move.b  d0,V_START_FLAG(a5)
        tst.b   V_MVS_FLAG(a5)
        beq     call_player_start               ; (its RTS ends this one)
        bsr     start_allowed
        move.b  d0,V_START_FLAG(a5)
        beq     .done
        bsr     call_player_start
        moveq   #3,d2
        and.b   V_START_FLAG(a5),d2
        beq     .done                           ; nothing is taken, nothing else written
        lea     BRAM_CREDITS_P1,a0
        btst    #0,d2
        beq     .second
        bsr     take_credit
.second:
        btst    #1,d2
        beq     .taken
        cmp.b   #REGION_US,V_COUNTRY_CODE(a5)
        bne     .take
        lea     BRAM_CREDITS_P2,a0
.take:  bsr     take_credit
.taken: move.b  #SYSRET_PLAYING,V_SYSRET_STATUS(a5)     ; Q-010: 3 once a player has started
        clr.b   V_COMPULSION_TIMER(a5)
        clr.b   V_COMPULSION_FRAME(a5)
.done:  rts

; ---------------------------------------------------------------------------
; call_player_start, call_demo_end, call_coin_sound - JSR a slot subroutine of the cartridge with the registers the reference gives (spec v5/10
; §2: values a game may test, not pointers our ROM uses), then point A5 at the variables again. PLAYER_START: D0 = BIOS_START_FLAG (v5/60 §3); it may
; come in the middle of a save, from the game's vertical blank, and never return: the memory card is shut around it (v5/100 §1).
; ---------------------------------------------------------------------------
call_player_start:
        tst.b   OUR_CARD_OPEN
        beq     .start
        bsr     card_lock
        bsr     .start
        bra     card_unlock
.start:
        movem.l slot_regs_start(pc),d0-d1/d3/d7/a0-a6
        move.b  BIOS_VARS_BASE+V_START_FLAG,d0
        jsr     CART_PLAYER_START
        lea     BIOS_VARS_BASE,a5
        rts

call_demo_end:
        movem.l slot_regs_demo_end(pc),d0-d1/d3-d5/d7/a0-a5
        jsr     CART_DEMO_END
        lea     BIOS_VARS_BASE,a5
        rts

call_coin_sound:
        moveq   #1,d0
        movem.l slot_regs_coin_sound(pc),d3-d5/a1-a6
        jsr     CART_COIN_SOUND
        lea     BIOS_VARS_BASE,a5
        rts

slot_regs_start:                                ; d0, d1, d3, d7, a0-a6
        dc.l    1,1,1,$FFFF,$10FD9A,$10FEEE,$380001,$D0003C,$D08000,$10F300,$D0002C
slot_regs_demo_end:                             ; d0, d1, d3, d4, d5, d7, a0-a5
        dc.l    1,6,0,$00FF00FF,$00FF00FF,$FFFF,$10FD9A,$10FEEE,$380001,$D0003C,$D08000,$10F300
slot_regs_coin_sound:                           ; d3, d4, d5, a1-a6
        dc.l    0,1,8,$D0A0D0,$D09BA0,$D0003C,$D08000,$10F300,$D00024
