; services.s - the other jump-table entries of spec v1/13, as changed by v2/12, v3/23, v5/60 and v5/70: CREDIT_CHECK, CREDIT_DOWN,
; FIX_CLEAR, LSP_1st, HOW_TO_PLAY, and the shared RTS. (READ_CALENDAR: calendar.s; MESS_OUT: messages.s; CARD, CARD_ERROR: memcard.s.)
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; credit_check - $C00450: zero the request of a player who lacks the credits (BCD). A request that is kept is not written.
;   Japan and Europe, the credits of both in $D00034 (v2/12 §5): player 1's zeroed when credits < BIOS_CREDIT_DEC1; player 2's when credits
;   < BIOS_CREDIT_DEC2 + r, r = BIOS_CREDIT_DEC1 as left by that, raised to 1 when BIOS_USER_MODE is not 2 (no game being played: player 2 cannot be
;   the first to start). The US: each against the player's own credits (v5/60 §3). Home mode: every request stays as it is (v5/70 §4).
;   Keeps every register. (BCD bytes compare in the same order as their values.)
; ---------------------------------------------------------------------------
credit_check:
        tst.b   BIOS_VARS_BASE+V_MVS_FLAG
        beq     no_service
        movem.l d0-d2,-(sp)
        move.b  BRAM_CREDITS_P1,d0
        cmp.b   BIOS_VARS_BASE+V_CREDIT_DEC1,d0
        bhs     .player2
        clr.b   BIOS_VARS_BASE+V_CREDIT_DEC1
.player2:
        moveq   #0,d1                           ; what player 1 needs of the credits player 2's come from:
        cmp.b   #REGION_US,BIOS_VARS_BASE+V_COUNTRY_CODE
        bne     .shared
        move.b  BRAM_CREDITS_P2,d0              ; nothing in the US
        bra     .sum
.shared:
        move.b  BIOS_VARS_BASE+V_CREDIT_DEC1,d1 ; player 1's request,
        cmp.b   #USER_MODE_GAME,BIOS_VARS_BASE+V_USER_MODE
        beq     .sum
        tst.b   d1
        bne     .sum
        moveq   #1,d1                           ; one credit at least while no game is being played
.sum:   move.b  BIOS_VARS_BASE+V_CREDIT_DEC2,d2
        and.b   #$EF,ccr                        ; X clear for the BCD addition
        abcd    d2,d1                           ; plus player 2's
        bcs     .zero
        cmp.b   d1,d0
        bhs     .done
.zero:  clr.b   BIOS_VARS_BASE+V_CREDIT_DEC2
.done:  movem.l (sp)+,d0-d2
        rts

; ---------------------------------------------------------------------------
; credit_down - $C00456: BIOS_CREDIT_DEC1 and BIOS_CREDIT_DEC2 taken from the credits, never below 0, in BCD (W-048, v1/13, v3/23 §3): both from
; $D00034 in Japan and Europe, player 2's from $D00035 in the US (v5/60 §3); when a credit is taken, BIOS_SYSRET_STATUS = 3 (spec v3.2: the game
; refused the Start and takes its own credit). Home mode: nothing (v5/70 §4). Keeps every register.
; ---------------------------------------------------------------------------
credit_down:
        tst.b   BIOS_VARS_BASE+V_MVS_FLAG
        beq     no_service
        movem.l d0-d3/a0,-(sp)
        move.w  sr,d3                           ; no vertical blank (and its SYSTEM_IO, which locks backup RAM) inside our write (v3/20 §3b, v3.4)
        or.w    #$0700,sr
        moveq   #0,d2                           ; becomes non-zero when a credit is taken
        move.b  d0,REG_SRAMUNLOCK
        lea     BRAM_CREDITS_P1,a0
        move.b  BIOS_VARS_BASE+V_CREDIT_DEC1,d1
        bsr     .take
        cmp.b   #REGION_US,BIOS_VARS_BASE+V_COUNTRY_CODE
        bne     .player2
        lea     BRAM_CREDITS_P2,a0
.player2:
        move.b  BIOS_VARS_BASE+V_CREDIT_DEC2,d1
        bsr     .take
        move.b  d0,REG_SRAMLOCK
        move.w  d3,sr
        tst.b   d2
        beq     .done
        move.b  #SYSRET_PLAYING,BIOS_VARS_BASE+V_SYSRET_STATUS
.done:  movem.l (sp)+,d0-d3/a0
        rts
.take:  move.b  (a0),d0
        bsr     credits_less
        cmp.b   (a0),d0
        beq     .same
        st      d2
.same:  move.b  d0,(a0)
        rts

; credits_less - d0.b = max(0, d0.b - d1.b), in BCD.
credits_less:
        and.b   #$EF,ccr                        ; X clear
        sbcd    d1,d0
        bcc     .done
        moveq   #0,d0                           ; a borrow: not enough, none left
.done:  rts

; ---------------------------------------------------------------------------
; fix_clear - $C004C2: the fix map to tile $FF, palette 0, but columns 0 and 39 to tile $20 (v1/13).
;   uses: d0-d1, a0 (the caller must not expect them to survive)
; ---------------------------------------------------------------------------
fix_clear:
        lea     REG_VRAMADDR,a0
        move.w  #1,REG_VRAMMOD-REG_VRAMADDR(a0)
        move.w  #FIX_MAP,(a0)
        move.w  #' ',d0
        bsr     .column                         ; column 0
        move.w  #$FF,d0
        move.w  #(FIX_COLUMNS-2)*FIX_ROWS-1,d1  ; columns 1-38
.inner: move.w  d0,2(a0)
        dbra    d1,.inner
        move.w  #' ',d0                         ; column 39
.column:
        moveq   #FIX_ROWS-1,d1
.cell:  move.w  d0,2(a0)
        dbra    d1,.cell
        rts

; ---------------------------------------------------------------------------
; lsp_1st - $C004C8: the sprite tables to their idle values (W-050, v1/13): SCB2 = $0FFF (full size), SCB3 = 0 (no height),
; SCB4 = $BE00 (off the right edge), and the 32 tile words of the first sprite's map = $00FF; the words between them are not written (spec-v5.33).
;   uses: d0-d1, a0
; ---------------------------------------------------------------------------
lsp_1st:
        lea     REG_VRAMADDR,a0
        move.w  #2,REG_VRAMMOD-REG_VRAMADDR(a0)
        move.w  #0,(a0)                         ; SCB1 of sprite 0, the lower zone
        moveq   #32-1,d1
.map:   move.w  #$00FF,2(a0)
        dbra    d1,.map
        move.w  #1,REG_VRAMMOD-REG_VRAMADDR(a0)
        ; fall through

; sprites_off - its three tables alone, for our own screens (v0/02 step 8): with SCB2 and SCB4 at zero the sprites stand at the left edge, one pixel wide.
;   in: a0 = REG_VRAMADDR, the increment 1    uses: d0.w, d1
sprites_off:
        move.w  #VRAM_SCB2,(a0)                 ; the upper zone: its own address [W-069]
        move.w  #$0FFF,d0
        bsr     .table
        moveq   #0,d0
        bsr     .table
        move.w  #$BE00,d0
.table: move.w  #VRAM_SCB_WORDS/3-1,d1          ; 512 words
.word:  move.w  d0,2(a0)
        dbra    d1,.word
        rts

; ---------------------------------------------------------------------------
; how_to_play - $C00474, called (JSR) by the game, once after a Start (spec v2/12 §6). Our own instruction screen over the whole fix map,
; the board's fix tiles, BIOS_SYSTEM_MODE with bit 7 clear (the game's vertical-blank handler jumps to SYSTEM_INT1, which counts the coins
; and calls nothing: OUR_IN_HOW_TO_PLAY); until a press of A, B, C, D or Start of either player (2 frames after it) or for
; HOW_TO_PLAY_SCREEN frames from the call. Then the fix map all $0020, the cartridge's fix tiles, BIOS_SYSTEM_MODE = $82, every register kept.
; The Z80: S7 at the call, rule 5 at the return (v3/21), every frame counted from the call (rule 8).
; In Home mode: nothing at all, the game goes straight on (v5/70 §5a).
; ---------------------------------------------------------------------------
how_to_play:
        tst.b   BIOS_VARS_BASE+V_MVS_FLAG
        beq     no_service
        movem.l d0-d7/a0-a6,-(sp)
        move.w  sr,d6
        or.w    #$0700,sr                       ; nothing of the game's between our VRAM writes
        lea     BIOS_VARS_BASE,a5
        bclr    #7,V_SYSTEM_MODE(a5)            ; $82 -> $02: the vertical blank is ours
        st      OUR_IN_HOW_TO_PLAY
        bsr     end_border                      ; rule 8 (v3.4): a call inside the bottom border lets it end first
        move.l  OUR_FRAMES,d4                   ; C, the frame of the call: HOW_TO_PLAY's frames count from it (rule 8, v3.6)
        bsr     sound_prepare                   ; S7 (v3/21): the game's program prepares in the frame of the call,
        bsr     count_border
        move.l  d4,d0
        addq.l  #1,d0
        bsr     wait_until_frame                ; then in the next frame (none to wait if a late reply has reached it)
        move.b  d0,REG_BRDFIX                   ; the board's fix and Z80 ROMs, its program from its reset
        bsr     sound_restart
        moveq   #HTP_SCREEN_LINES,d0            ; the screen drawn within a frame (rule 8)
        bsr     room_for
        bsr     htp_screen
        bsr     htp_buttons
        move.w  d0,d5                           ; held at the call: no press
        and.w   #$F8FF,sr                       ; the interrupts let through while we wait
        add.l   #HOW_TO_PLAY_SCREEN+1,d4        ; the screen until the call + 981 (980 frames, v2/12 §6), or a press
.frame: bsr     wait_frame                      ; polls the line counter: works with the interrupts on
        bsr     htp_buttons
        move.w  d5,d1
        move.w  d0,d5
        not.w   d1
        and.w   d0,d1                           ; released at the last frame, pressed now
        bne     .end
        cmp.l   OUR_FRAMES,d4
        bhi     .frame
.end:   move.l  OUR_FRAMES,d4                   ; v3/21 rule 5: $01 to the board's program in this frame, the return in the next
        bsr     sound_prepare
        bsr     count_border
        move.l  d4,d0
        addq.l  #1,d0
        bsr     wait_until_frame
        or.w    #$0700,sr
        bsr     htp_clear
        move.b  d0,REG_CRTFIX                   ; the cartridge's fix and Z80 ROMs again,
        bsr     sound_restart                   ; the game's program from its reset
        clr.b   OUR_IN_HOW_TO_PLAY
        move.b  #SYSTEM_MODE_GAME,V_SYSTEM_MODE(a5)     ; $82, whatever the game had (v2/12 §6 step 4)
        move.w  d6,sr
        movem.l (sp)+,d0-d7/a0-a6
        rts

; htp_buttons - d0.w, 1 = held (the registers are active low): player 1's A, B, C, D in bits 0-3, player 2's in bits 4-7, Start 1 and Start 2 in
; bits 8 and 10 (v2/12 §6 step 3, spec-v5.19: either player ends the screen).    uses: d1
htp_buttons:
        move.b  REG_STATUS_B,d0
        not.b   d0
        and.w   #%101,d0
        lsl.w   #8,d0
        move.b  REG_P1CNT,d0
        not.b   d0
        lsr.b   #4,d0
        move.b  REG_P2CNT,d1
        not.b   d1
        and.b   #$F0,d1
        or.b    d1,d0
        rts

; htp_screen - htp_picture to the fix map, column by column; a space of the picture is written HTP_SPACE: blank on the screen, but not the
; word $0020 of an empty map (v2/12 §6 step 2: every word other than $0020, $00FF and $0320, tiles $20-$7E only).
;   uses: d0-d3, a0-a2
HTP_SPACE       equ $1000|' '                   ; the blank glyph, palette 1: colour 0 is transparent in every palette
htp_screen:
        lea     REG_VRAMADDR,a0
        move.w  #1,REG_VRAMMOD-REG_VRAMADDR(a0)
        lea     htp_picture(pc),a1
        move.w  #FIX_MAP,d2
        moveq   #FIX_COLUMNS-1,d3
.column:
        move.w  d2,(a0)
        movea.l a1,a2
        moveq   #FIX_ROWS-1,d1
.row:   moveq   #0,d0
        move.b  (a2),d0
        cmp.b   #' ',d0
        bne     .put
        move.w  #HTP_SPACE,d0
.put:   move.w  d0,2(a0)
        lea     FIX_COLUMNS(a2),a2
        dbra    d1,.row
        kick
        addq.l  #1,a1
        add.w   #FIX_ROWS,d2
        dbra    d3,.column
        rts

; htp_clear - the fix map all $0020 (v2/12 §6 step 4).
;   uses: d0-d1, a0
htp_clear:
        lea     REG_VRAMADDR,a0
        move.w  #1,REG_VRAMMOD-REG_VRAMADDR(a0)
        move.w  #FIX_MAP,(a0)
        move.w  #' ',d0
        move.w  #FIX_COLUMNS*FIX_ROWS-1,d1
.cell:  move.w  d0,2(a0)
        dbra    d1,.cell
        kick
        rts

; ---------------------------------------------------------------------------
; no_service - every entry with no service, and CREDIT_CHECK, CREDIT_DOWN and HOW_TO_PLAY in Home mode (v5/70 §4, §5a): an RTS.
; ---------------------------------------------------------------------------
no_service:
        rts
