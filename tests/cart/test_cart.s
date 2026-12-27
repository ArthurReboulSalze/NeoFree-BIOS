; test_cart.s - the authored test cartridge of spec/v0/05: enters USER, leaves a mark, returns through SYSTEM_RETURN.
; 512 KiB program image (the build byte-swaps it into 202-p1.p1). Our own header values, not a game's. MIT licence, see ../../LICENSE.

SYSTEM_RETURN   equ $C00444
WORK_RAM        equ $100000
RETURN_AFTER    equ 40                          ; RETURN_TEST: the vertical blanks of a request 2 or 3 before it returns
SLOW_FRAMES     equ 20                          ; SLOW_INIT_TEST: the vertical blanks request 0 lasts, SYSTEM_IO called in each
INT1_FRAMES     equ 60                          ; INT1_FIRST_TEST: the vertical blanks SYSTEM_INT1 serves before SYSTEM_IO does
        ifdef   BLOCK_TOP_TEST
BLOCK_AT        equ $10F2F0                     ; the block of BLOCK_TEST ends at $10F2FF, under the stack's top (review of batch 1, finding 4)
        else
BLOCK_AT        equ $100200
        endif
        ifdef   KEEP_85_TEST                    ; the block of KEEP_TEST: 85 bytes, 2 KiB or 4 KiB; or 85 bytes that end at $10F2FF
KEEP_SIZE       equ 85
KEEP_AT         equ $101000
        endif
        ifdef   KEEP_2K_TEST
KEEP_SIZE       equ 2048
KEEP_AT         equ $101000
        endif
        ifdef   KEEP_4K_TEST
KEEP_SIZE       equ 4096
KEEP_AT         equ $101000
        endif
        ifdef   KEEP_TOP_TEST
KEEP_SIZE       equ 85
KEEP_AT         equ $10F300-85
        endif

        org     $000000
        dc.l    $0010F300                       ; 0: SSP
        dc.l    $00C00402                       ; 1: PC, the system ROM's init entry
        rept    23                              ; 2-31: every other vector returns at once
        dc.l    ignore
        endr
        ifdef   HOW_TO_PLAY_TEST                ; 25, IRQ1: a variant lets the vertical blank in, so it acknowledges it
        dc.l    vblank
        else
        ifdef   EYECATCH_TEST                   ; another runs like a game: SYSTEM_IO once a frame
        dc.l    vblank_io
        else
        dc.l    ignore
        endif
        endif
        rept    6
        dc.l    ignore
        endr

        org     $000100
        dc.b    'NEO-GEO',0                     ; the recognition bytes [W-004]
NGH     set     $FFFE                           ; $108: NGH number, our own value; others for the variants that play two or three games
        ifdef   NGH_ZERO_TEST
NGH     set     0                               ; never takes a place: request 0 at every boot (spec v3/20 §2)
        endif
        ifdef   NGH_B_TEST
NGH     set     $FFFD
        endif
        ifdef   NGH_C_TEST
NGH     set     $FFFC
        endif
        ifdef   RETURN_TEST
NGH     set     $7FFE                           ; below our own test numbers: its returns are followed as a game's (spec v5/40 §4)
        endif
        ifdef   OTHER_GAME_TEST
NGH     set     $7FFD                           ; with RETURN_TEST: another game on the same board
        endif
        dc.w    NGH
        org     $00010E                         ; the game's own block (spec v3/20 §3) [W-004]: none, unless a variant gives one
        ifdef   BLOCK_TEST
        dc.l    BLOCK_AT                        ; 16 bytes at $100200 (or, with BLOCK_TOP_TEST, the last 16 under $10F300)
        dc.w    16
        endif
        ifdef   KEEP_TEST
        dc.l    KEEP_AT
        dc.w    KEEP_SIZE
        endif
        ifdef   BLOCK_BIG_TEST
        dc.l    $00100200                       ; more than 4,096 bytes: none is kept
        dc.w    4097
        endif
        ifdef   BLOCK_1K_TEST
        dc.l    $00100400                       ; 1,024 bytes: S3's second $03 a frame later (v3/21 rule 3)
        dc.w    1024
        endif
        ifdef   BLOCK_4K_TEST
        dc.l    $00101000                       ; 4,096 bytes: S3 a frame later, and its second $03 one more
        dc.w    4096
        endif

        org     $000114                         ; the eye-catcher [W-004]: 1, the cartridge's own (v1's flow: request 2 four frames after request 0)
        ifdef   NO_EYECATCH_TEST                ; with EYECATCH_TEST: the same cartridge, no eye-catcher at all (spec v5/90 §1)
        dc.b    2
        else
        ifdef   OWN_EYECATCH_TEST               ; with EYECATCH_TEST: the same cartridge, its eye-catcher its own
        dc.b    1
        else
        ifdef   EYECATCH_TEST
        dc.b    0                               ; a variant: the system ROM's (spec v2/10)
        else
        dc.b    1
        endif
        endif
        endif

        org     $000116                         ; the soft-DIP layouts of Japan, USA, Europe [W-029]: none, unless a variant gives Europe one
        ifdef   SOFT_DIP_TEST
        dc.l    0,dips_usa,dips                 ; layouts in the fixed program ROM: the block is built from our region's (spec v1/10)
        endif
        ifdef   SOFT_DIP_OUTSIDE_TEST
        dc.l    0,$00013E,$0000F0               ; none; a word below the fixed area; in the vectors: the block stays zero (spec v2/00, Q-008)
        endif
        ifdef   SOFT_DIP_ODD_TEST
        dc.l    $000187,$100000,$300000         ; an odd one, a layout as any other (spec-v5.25); the first address after each area: zero
        endif
        ifdef   SOFT_DIP_LOW_TEST
        dc.l    $000186,$000200,$27F000         ; right after the header, as many games have it; where the program starts; in the banked area: a block for each
        endif

        org     $000122
        jmp     user                            ; USER
        ifdef   SLOTREG_TEST
        jmp     record_start                    ; PLAYER_START: the variant records its registers (spec v5/10 §2)
        else
        ifdef   OWN_CREDIT_TEST
        jmp     own_credit                      ; PLAYER_START: the variant refuses the Start and takes the credit itself
        else
        rts                                     ; PLAYER_START
        dcb.b   4,0
        endif
        endif
        ifdef   EYECATCH_TEST
        jmp     demo_end                        ; DEMO_END: the variant records what it sees
        else
        rts                                     ; DEMO_END
        dcb.b   4,0
        endif
        ifdef   SLOTREG_TEST
        jmp     record_coin_sound               ; COIN_SOUND: the same
        else
        rts                                     ; COIN_SOUND
        dcb.b   4,0
        endif

        ifdef   SOFT_DIP_OUTSIDE_TEST
        org     $00014E                         ; what a layout at $13E would give
        dcb.b   16,$5A
        endif
        ifdef   SOFT_DIP_ODD_TEST
        org     $000186
        dc.b    0,'NEOFREE TEST ODD'
        dc.b    $FE,$DC,$BA,$98,$76,$54
        dc.b    $3F,$4E,$5D,$6C,$7B,$8A,$99,$A8,$B7,$C6
        endif
        ifdef   SOFT_DIP_LOW_TEST
        org     $000186
        dc.b    'NEOFREE TEST LOW'
        dc.b    $01,$23,$45,$67,$89,$AB
        dc.b    $A1,$B2,$C3,$D4,$E5,$F6,$07,$18,$29,$3A
        endif

        org     $000200
        ifdef   SOFT_DIP_LOW_TEST
        dc.b    'NEOFREE TEST 200'
        dc.b    $CD,$EF,$02,$46,$8A,$CE
        dc.b    $9A,$8B,$7C,$6D,$5E,$4F,$30,$21,$12,$03
        endif
user:
        ifdef   ENTRY_STATE_TEST                ; a variant for the tests only: what the game sees at each entry (spec v1/11)
        move.w  sr,WORK_RAM+$F0                 ; first: nothing has changed the flags yet
        tst.b   d0                              ; request 0: the record at $100010, request 2: at $100090
        bne.s   .second
        movem.l d0-d7/a0-a7,WORK_RAM+$10        ; D0-D7, A0-A6 and SP (64 bytes), then SR
        move.w  WORK_RAM+$F0,WORK_RAM+$50
        move.b  $10FEE1,WORK_RAM+$EE            ; BIOS_FRAME_SKIP at request 0 (spec v3.3: 0)
        bra.s   .recorded
.second:
        movem.l d0-d7/a0-a7,WORK_RAM+$90
        move.w  WORK_RAM+$F0,WORK_RAM+$D0
.recorded:
        endif
        ifdef   CELLS_TEST                      ; a variant (spec v5/10 §1c, v1/11 step 2), with EYECATCH_TEST: each entry recorded from WORK_RAM+$600 on (the
        move.w  WORK_RAM+$5F0,d1                ; request, $10FE8C, $10FDB0-B1: 4 bytes), the number of entries at +$5F0; then $01 and $12 $34 left in the
        lea     WORK_RAM+$600,a1                ; cells. The main program below waits on $10FE8C: its turns counted at +$5F2
        move.b  d0,0(a1,d1.w)
        move.b  $10FE8C,1(a1,d1.w)
        move.b  $10FDB0,2(a1,d1.w)
        move.b  $10FDB1,3(a1,d1.w)
        addq.w  #4,WORK_RAM+$5F0
        move.b  #1,$10FE8C
        move.w  #$1234,$10FDB0
        endif
        move.l  #'OPEN',WORK_RAM
        ifdef   LOCKOUTS_OFF_TEST               ; a variant (spec v5/70 §3): the coin lockouts released by the game itself, as on a board without them: a
        move.b  d0,$380065                      ; coin reaches REG_STATUS_A
        move.b  d0,$380067
        endif
        ifdef   SERVICES_TEST                   ; a variant for the tests only: the services of spec v1/13, called the way games call them
        tst.b   d0
        bne     .picture
        move.b  d0,$3A001D                      ; credits: 2 for player 1 (the backup RAM unlocked by the test itself)
        move.b  #$02,$D00034
        move.b  d0,$3A000D
        move.w  #$0101,$10FDB0                  ; 1 credit asked by each player: both kept
        jsr     $C00450                         ; CREDIT_CHECK
        move.w  $10FDB0,WORK_RAM+$100
        move.w  #$0302,$10FDB0                  ; 3 and 2: both zeroed
        move.l  #$12345678,d0
        jsr     $C00450
        move.w  $10FDB0,WORK_RAM+$102
        move.l  d0,WORK_RAM+$108                ; kept by CREDIT_CHECK
        move.b  d0,$3A001D                      ; one credit, player 2 asks for one (spec/QUESTIONS.md Q-014):
        move.b  #$01,$D00034
        move.b  d0,$3A000D
        move.w  #$0001,$10FDB0                  ; no game played: zeroed (player 2 needs his credit and one more)
        jsr     $C00450
        move.w  $10FDB0,WORK_RAM+$10C
        move.b  #2,$10FDAF                      ; BIOS_USER_MODE 2, a game played (spec v2/12 §5): kept
        move.w  #$0001,$10FDB0
        jsr     $C00450
        move.w  $10FDB0,WORK_RAM+$10E
        move.w  #$0101,$10FDB0                  ; a game played, both ask for one: player 1 is served, player 2 zeroed
        jsr     $C00450
        move.w  $10FDB0,WORK_RAM+$112
        clr.b   $10FDAF
        move.b  #1,$10FDB6                      ; BIOS_PLAYER_MODE 1 does not decide: zeroed
        move.w  #$0001,$10FDB0
        jsr     $C00450
        move.w  $10FDB0,WORK_RAM+$114
        clr.b   $10FDB6
        move.b  d0,$3A001D                      ; CREDIT_DOWN: 12 - 3 = 9 for player 1, 5 - 7: 0 for player 2
        move.w  #$1205,$D00034
        move.b  d0,$3A000D
        move.w  #$0307,$10FDB0
        jsr     $C00456
        move.b  $D00034,WORK_RAM+$104
        move.b  $D00035,WORK_RAM+$105
        jsr     $C00468                         ; CARD
        move.b  $10FDC6,WORK_RAM+$106
        bra     .return
.picture:                                       ; request 2, whose picture is cleared before the entry (spec v1/11 step 3a): $1234 where the two services write,
        move.w  #1,$3C0004                      ; and in the attribute words of sprite 0, which LSP_1st leaves (spec-v5.33)
        move.w  #$0000,$3C0000
        moveq   #64-1,d1
        bsr     .fill
        move.w  #$7000,$3C0000
        move.w  #1280-1,d1
        bsr     .fill
        move.w  #$8000,$3C0000
        move.w  #1536-1,d1
        bsr     .fill
        jsr     $C004C2                         ; FIX_CLEAR
        jsr     $C004C8                         ; LSP_1st
        bra     .stay                           ; stay, so that the video RAM keeps what they wrote
.fill:  move.w  #$1234,$3C0002
        dbra    d1,.fill
        rts
.stay:  move.b  d0,$300001                      ; the watchdog, forever
        bra.s   .stay
.return:
        endif
        ifdef   HOME_SERVICES_TEST              ; a variant (spec v5/70 §4), at request 0: with BIOS_USER_MODE 1, then 2, CREDIT_CHECK on the requests 01 01,
        tst.b   d0                              ; 00 01 and 01 00, what it leaves from WORK_RAM+$700 on; then CREDIT_DOWN with 2 credits in both cells and 1
        bne     .home_done                      ; asked by each: the credits at +$70C, the requests at +$70E, BIOS_SYSRET_STATUS at +$710. The registers
HOME_AT set     WORK_RAM+$700                   ; after CREDIT_CHECK at +$720 and after CREDIT_DOWN at +$760
HOME_MODE set   1
        rept    2
        move.b  #HOME_MODE,$10FDAF
        move.w  #$0101,$10FDB0
        jsr     $C00450
        move.w  $10FDB0,HOME_AT
        move.w  #$0001,$10FDB0
        jsr     $C00450
        move.w  $10FDB0,HOME_AT+2
        move.w  #$0100,$10FDB0
        jsr     $C00450
        move.w  $10FDB0,HOME_AT+4
HOME_AT set     HOME_AT+6
HOME_MODE set   HOME_MODE+1
        endr
        movem.l known_home(pc),d0-d7/a0-a6
        jsr     $C00450
        movem.l d0-d7/a0-a6,WORK_RAM+$720
        move.b  d0,$3A001D
        move.w  #$0202,$D00034
        move.b  d0,$3A000D
        move.w  #$0101,$10FDB0
        clr.b   $10FD81
        movem.l known_home(pc),d0-d7/a0-a6
        jsr     $C00456
        movem.l d0-d7/a0-a6,WORK_RAM+$760
        move.w  $D00034,WORK_RAM+$70C
        move.w  $10FDB0,WORK_RAM+$70E
        move.b  $10FD81,WORK_RAM+$710
.home_done:
        endif
        ifdef   KEEP_TEST                       ; a variant (spec v3/20 §3, spec-v5.19): request 0 fills its whole block, byte i = the high byte of i x $0123;
        lea     $10F000,sp                      ; requests 2 and 3 add their number to each byte. (The stack below a block that ends at $10F2FF.)
        lea     KEEP_AT,a1
        move.w  #KEEP_SIZE-1,d1
        tst.b   d0
        bne.s   .keep_more
        moveq   #0,d2
.keep_fill:
        move.w  d2,d3
        lsr.w   #8,d3
        move.b  d3,(a1)+
        add.w   #$0123,d2
        dbra    d1,.keep_fill
        bra.s   .keep_done
.keep_more:
        add.b   d0,(a1)+
        dbra    d1,.keep_more
.keep_done:
        endif
        ifdef   BLOCK_TEST                      ; a variant (spec v3/20 §3): request 0 fills the block with 1..16; request 2 records it at
        tst.b   d0                              ; WORK_RAM+$180, then writes $EE over it
        bne.s   .block_attract
        lea     BLOCK_AT,a1
        moveq   #1,d1                           ; 1..16, or $41.. for game B, $61.. for game C
        ifdef   NGH_B_TEST
        moveq   #$41,d1
        endif
        ifdef   NGH_C_TEST
        moveq   #$61,d1
        endif
        moveq   #16-1,d2
.block_fill:
        move.b  d1,(a1)+
        addq.b  #1,d1
        dbra    d2,.block_fill
        bra.s   .block_done
.block_attract:
        lea     BLOCK_AT,a1
        lea     WORK_RAM+$180,a2
        moveq   #16-1,d2
.block_record:
        move.b  (a1),(a2)+
        move.b  #$EE,(a1)+
        dbra    d2,.block_record
.block_done:
        endif
        ifdef   BLOCK_BIG_TEST                  ; a variant: a block of 4,097 bytes (too large to keep), request 0 fills its first 16 bytes
        tst.b   d0
        bne.s   .big_done
        lea     $100200,a1
        moveq   #1,d1
        moveq   #16-1,d2
.big_fill:
        move.b  d1,(a1)+
        addq.b  #1,d1
        dbra    d2,.big_fill
.big_done:
        endif
        ifdef   MESS3_TEST                      ; a variant (spec v3/23 §4, v3.6), at request 0: the auto-increment $20 set, MESS_OUT on an empty
        tst.b   d0                              ; buffer, then two words written: the second $20 after the first (MESS_OUT wrote nothing to the
        bne.s   .mess3_done                     ; video chip); then it stays
        move.w  #$7200,$3C0000
        move.w  #$20,$3C0004
        move.l  #$0010FF00,$10FDBE
        jsr     $C004CE
        move.w  #$1111,$3C0002
        move.w  #$2222,$3C0002
        move.w  #$20,$3C0004                    ; then the auto-increment $20 again, and a list with no $02: written with 1
        move.l  #mess3_list,$10FF00
        move.l  #$0010FF04,$10FDBE
        jsr     $C004CE
.mess3_stay:
        move.b  d0,$300001
        bra.s   .mess3_stay
.mess3_done:
        endif
        ifdef   EYECATCH_TEST                   ; a variant (spec v2/10): request 0 returns; requests 2 and 3 run like a game, with SYSTEM_IO
        ifdef   SLOW_INIT_TEST                  ; with it (spec v5/60 §2): request 0 lasts SLOW_FRAMES vertical blanks, SYSTEM_IO called in each
        tst.b   d0
        bne.s   .slow_done
        clr.w   WORK_RAM+$504
        move.w  #$2000,sr
.slow:  cmp.w   #SLOW_FRAMES,WORK_RAM+$504
        blo.s   .slow
        move.w  #$2700,sr
        bra     .eye_done
.slow_done:
        endif
        ifdef   CREDITS_98_TEST                 ; with it (spec v5/60 §2): 98 credits in both cells as request 2 is entered
        move.b  d0,$3A001D
        move.w  #$9898,$D00034
        move.b  d0,$3A000D
        endif
        tst.b   d0                              ; called from the vertical blank, and never return
        beq     .eye_done
        ifdef   LOCK_TEST                       ; with it (spec v3/20 §3b): backup RAM unlocked by the game and $A5 written at $D00102;
        move.b  d0,$3A001D                      ; frames later, SYSTEM_IO having run, $5A written at $D00101: lost
        move.b  #$A5,$D00102
        move.w  #$2000,sr
        move.l  #120000,d1
.lock_wait:
        move.b  d0,$300001
        subq.l  #1,d1
        bne.s   .lock_wait
        move.b  #$5A,$D00101
        endif
        ifdef   USERMODE2_TEST                  ; with it: BIOS_USER_MODE = 2 at the entries of requests 2 and 3, as a game being played
        move.b  #2,$10FDAF                      ; (the timer does not count then, v2/12 §4, v3.2)
        endif
        ifdef   TITLE_MODE_TEST                 ; with it, as the newer games do: BIOS_TITLE_MODE = 1 as request 2 or 3 is entered (v2/12 §3)
        move.b  #1,$10FEC5
        endif
        ifdef   OWN_CREDIT_TEST                 ; with it: BIOS_TITLE_MODE = 1 in request 3 only, 0 in the demo
        cmp.b   #3,d0
        seq     d1
        neg.b   d1
        move.b  d1,$10FEC5
        endif
        ifdef   RETURN_TEST                     ; with it (spec v5/40, v5/50): requests 2 and 3 return after RETURN_AFTER vertical blanks,
        clr.w   WORK_RAM+$500                   ; as a demo or a play that ends
        endif
        move.w  #$2000,sr
        ifdef   NESTED_IO_TEST                  ; with it: the main code calls SYSTEM_IO without a pause, and the handler SYSTEM_IO or SYSTEM_INT1 too
.nested:
        jsr     $C0044A
        bra.s   .nested
        endif
        ifdef   MAIN_IO_TEST                    ; with it: SYSTEM_IO is called from the main code, the interrupts on; the handler only counts
.main_io:
        move.w  WORK_RAM+$500,d2
.main_wait:
        move.b  d0,$300001
        cmp.w   WORK_RAM+$500,d2
        beq.s   .main_wait
        jsr     $C0044A
        bra.s   .main_io
        endif
        ifdef   JUMP_INIT_TEST                  ; with it: the game starts the machine again by a jump to the first init entry, once
        tst.b   $D00102
        bne.s   .eye_run
        move.b  d0,$3A001D
        st      $D00102
        move.b  d0,$3A000D
        jmp     $C00402
        endif
        ifdef   WATCHDOG_2_TEST                 ; with it (spec v5/50 §2b): request 2 stops serving the watchdog, once
        tst.b   $D00102
        bne.s   .eye_run
        move.b  d0,$3A001D
        st      $D00102
        move.b  d0,$3A000D
        move.w  #$2700,sr
.starve_2:
        bra.s   .starve_2
        endif
.eye_run:
        ifdef   CELLS_TEST
        tst.b   $10FE8C
        bne.s   .cells_wait
        addq.w  #1,WORK_RAM+$5F2
        move.b  #1,$10FE8C
.cells_wait:
        endif
        ifdef   RETURN_TEST
        cmp.w   #RETURN_AFTER,WORK_RAM+$500
        blo.s   .eye_run
        move.w  #$2700,sr
        else
        bra.s   .eye_run
        endif
.eye_done:
        endif
        ifdef   RETURN_TEST                     ; every return, request 0's too, leaves something on the fix map: 32 tiles from column 4 on, and in
        move.w  #1,$3C0004                      ; the three sprite tables: 32 words of $8000 on, of $8200 and of $8400 [spec v0/02 step 8]
        move.w  #$8000,d2
.sprites:
        move.w  d2,$3C0000
        moveq   #32-1,d1
.sprite:
        move.w  #$0001,$3C0002
        nop
        nop
        dbra    d1,.sprite
        add.w   #$0200,d2
        cmp.w   #$8600,d2
        bne.s   .sprites
        move.w  #1,$3C0004
        move.w  #$7080,$3C0000
        moveq   #32-1,d1
.draw:  move.w  #$0041,$3C0002
        nop
        nop
        dbra    d1,.draw
        endif
        ifdef   HOW_TO_PLAY_TEST                ; a variant: HOW_TO_PLAY (spec/QUESTIONS.md Q-013) called at request 0: its length, the registers kept
        ifdef   HTP_REQ2_TEST                   ; with it: called at request 2 instead, after a phase of the system ROM's own (spec v5/10 §1b)
        cmp.b   #2,d0
        else
        tst.b   d0
        endif
        bne.s   .htp_done                       ; at request 0 only (or 2)
        move.b  #1,WORK_RAM+$110                ; inside the call
        ifdef   HTP_MESS_TEST                   ; with it: an entry waits in the message buffer during the call; SYSTEM_INT1 must leave it
        move.l  #htp_mess_list,$10FF00          ; (v3/23 §4, v3.4)
        move.l  #$0010FF04,$10FDBE
        endif
        movem.l known(pc),d0-d7/a0-a6
        ifdef   HTP_BORDER_TEST                 ; with it: the call comes inside the bottom border (v3/21 rule 8)
.htp_border:
        cmp.w   #$1F0<<7,$3C0006
        blo.s   .htp_border
        endif
        jsr     $C00474
        movem.l d0-d7/a0-a6,WORK_RAM+$120       ; what the call gave back: 60 bytes
        move.b  #2,WORK_RAM+$110                ; returned
.htp_stay:
        move.b  d0,$300001                      ; and stay, so that the video RAM keeps what the call left (the watchdog, forever)
        bra.s   .htp_stay
.htp_done:
        endif
        ifdef   SERVICES3_TEST                  ; a variant (spec v3/23 §1-§3), at request 0: CARD with the commands 0 to 7, each record at
        tst.b   d0                              ; WORK_RAM+$200+16*n ($10FDC4-$10FDD1 after the call); CARD_ERROR at +$280; CREDIT_DOWN
        bne     .services3_done                 ; at +$290 (credits) and +$292 (the needs)
        lea     WORK_RAM+$200,a1
        moveq   #0,d1
.card:  lea     $10FDC4,a2
        move.b  d1,(a2)+                        ; the command
        moveq   #13-1,d2
        move.b  #$51,d3
.fill:  move.b  d3,(a2)+                        ; the other cells: $51, $52, ...
        addq.b  #1,d3
        dbra    d2,.fill
        jsr     $C00468
        lea     $10FDC4,a2
        moveq   #14-1,d2
.keep:  move.b  (a2)+,(a1)+
        dbra    d2,.keep
        addq.l  #2,a1
        addq.b  #1,d1
        cmp.b   #8,d1
        bne.s   .card
        clr.b   $10FDC7
        jsr     $C0046E                         ; CARD_ERROR
        move.w  $10FDC6,WORK_RAM+$280
        move.b  d0,$3A001D                      ; CREDIT_DOWN: credits 2 and 2, needs 1 and 3
        move.w  #$0202,$D00034
        move.b  d0,$3A000D
        move.w  #$0103,$10FDB0
        jsr     $C00456
        move.w  $D00034,WORK_RAM+$290
        move.w  $10FDB0,WORK_RAM+$292
        move.b  $10FD81,WORK_RAM+$294
        clr.b   $10FD81                         ; CREDIT_DOWN that takes nothing leaves BIOS_SYSRET_STATUS: needs 0 and 0
        clr.w   $10FDB0
        movem.l known_services3(pc),d0-d7/a0-a6 ; and keeps every register: at +$2C0
        jsr     $C00456
        movem.l d0-d7/a0-a6,WORK_RAM+$2C0
        move.b  $10FD81,WORK_RAM+$295
        lea     $10FDC4,a2                      ; CARD_ERROR changes nothing but $10FDC7: the cells $10FDC4-$10FDD1 before and after it
        moveq   #14-1,d2
.ce_fill:
        move.b  d2,(a2)+
        dbra    d2,.ce_fill
        jsr     $C0046E
        lea     $10FDC4,a2
        lea     WORK_RAM+$2B0,a1
        moveq   #14-1,d2
.ce_keep:
        move.b  (a2)+,(a1)+
        dbra    d2,.ce_keep
.services3_done:
        endif
        ifdef   MESS_TEST                       ; a variant (spec v3/23 §4), at request 0: two entries (a list by pointer, one in place),
        tst.b   d0                              ; MESS_OUT, the pointer at WORK_RAM+$2A0; then with BIOS_MESS_BUSY set, an entry and a
        bne     .mess_done                      ; call that writes nothing, the pointer at +$2A4; then it stays, the video RAM kept
        bset    #0,$10FDC2
        lea     $10FF00,a1
        move.l  #mess_list_a,(a1)+
        clr.l   (a1)+
        lea     mess_inline,a2
        moveq   #mess_inline_end-mess_inline-1,d1
.mess_copy:
        move.b  (a2)+,(a1)+
        dbra    d1,.mess_copy
        move.l  a1,$10FDBE
        bclr    #0,$10FDC2
        jsr     $C004CE
        move.l  $10FDBE,WORK_RAM+$2A0
        bset    #0,$10FDC2
        move.l  #mess_list_c,$10FF00
        move.l  #$0010FF04,$10FDBE
        jsr     $C004CE
        move.l  $10FDBE,WORK_RAM+$2A4
        bclr    #0,$10FDC2
.mess_stay:
        move.b  d0,$300001
        bra.s   .mess_stay
.mess_done:
        endif
        ifdef   MESS2_TEST                      ; a variant (spec v3/23 §4, v3.4), at request 0: a call whose list has $06 before any $04;
        tst.b   d0                              ; a call of three lists: $04, $07, $06; an unknown command; a list never reached. Then it stays
        bne     .mess2_done
        move.l  #mess_list_e,$10FF00
        move.l  #$0010FF04,$10FDBE
        movem.l known_mess2(pc),d0-d7/a0-a6
        jsr     $C004CE
        movem.l d0-d7/a0-a6,WORK_RAM+$300       ; MESS_OUT keeps every register
        move.l  #mess_list_d,$10FF00
        move.l  #mess_list_f,$10FF04
        move.l  #mess_list_g,$10FF08
        move.l  #$0010FF0C,$10FDBE
        jsr     $C004CE
        move.l  $10FDBE,WORK_RAM+$340
.mess2_stay:
        move.b  d0,$300001
        bra.s   .mess2_stay
.mess2_done:
        endif
        ifdef   CALENDAR_TEST                   ; a variant (spec v3/22): READ_CALENDAR at request 0 with known registers; the seven cells
        tst.b   d0                              ; at WORK_RAM+$190, the registers it gave back at WORK_RAM+$1A0
        bne.s   .calendar_done
        ifdef   CALENDAR_55_TEST                ; with it (spec v5/90 §2): the cells hold $55 before the call
        move.l  #$55555555,$10FDD2
        move.l  #$55555555,$10FDD6
        endif
        movem.l known_calendar(pc),d0-d7/a0-a6
        jsr     $C0045C
        movem.l d0-d7/a0-a6,WORK_RAM+$1A0
        move.l  $10FDD2,WORK_RAM+$190
        move.l  $10FDD6,WORK_RAM+$194
.calendar_done:
        endif
        ifdef   SLOT_WRITE_TEST                 ; a variant: request 0 writes 4 KiB of $AA at $D00320, as blazstar and pulstar do on our ROM
        tst.b   d0                              ; (spec/QUESTIONS.md Q-019)
        bne.s   .slot_done
        move.b  d0,$3A001D
        lea     $D00320,a1
        move.w  #4096-1,d1
.slot_fill:
        move.b  #$AA,(a1)+
        dbra    d1,.slot_fill
        move.b  d0,$3A000D
.slot_done:
        endif
        ifdef   OWN_DATA_TEST                   ; a variant (spec v3/20 §1, v3.5): request 0 records $D00124-$D00147 at WORK_RAM+$350, then
        tst.b   d0                              ; writes its own settings and data, 16 bytes each, where $D00126 says: $D00220 + $10 x n,
        bne.s   .own_done                       ; $D00320 + $1000 x n, backup RAM unlocked by itself
        lea     $D00124,a1
        lea     WORK_RAM+$350,a2
        moveq   #36-1,d2
.own_keep:
        move.b  (a1)+,(a2)+
        dbra    d2,.own_keep
        move.w  $D00126,d1
        move.b  d0,$3A001D
        lea     $D00220,a1
        move.w  d1,d2
        lsl.w   #4,d2
        adda.w  d2,a1
        lea     $D00320,a2
        move.w  d1,d2
        moveq   #12,d3
        lsl.l   d3,d2
        adda.l  d2,a2
        moveq   #16-1,d2
.own_write:
        move.b  #$C5,(a1)+
        move.b  #$D6,(a2)+
        dbra    d2,.own_write
        move.b  d0,$3A000D
.own_done:
        endif
        ifdef   WHITE_TEST                      ; a variant (spec v5/50 §2b): request 0 makes every colour white
        tst.b   d0
        bne.s   .white_done
        lea     $400000,a1
        move.w  #4096-1,d1
.white: move.w  #$7FFF,(a1)+
        dbra    d1,.white
.white_done:
        endif
        ifdef   JUMP_IN_INIT_TEST               ; a variant (spec v5/50 §2b): request 0 starts the machine again by a jump to the first init entry
        tst.b   d0
        bne.s   .jump_done
        jmp     $C00402
.jump_done:
        endif
        ifdef   WATCHDOG_TEST                   ; a variant (spec v3/20 §4): request 0 stops serving the watchdog, so the board resets
        tst.b   d0
        bne.s   .watchdog_done
.starve:
        bra.s   .starve
.watchdog_done:
        endif
        ifdef   Z80_TEST                        ; a variant (spec/features/01 §5, C4): commands to the board's Z80 program at request 0, each
        tst.b   d0                              ; reply read back from REG_SOUND into WORK_RAM+$160..$164
        bne.s   .z80_done
        move.b  d0,$3A000B                      ; REG_BRDFIX: the board's own program, not the copy in the cartridge's M1
        lea     WORK_RAM+$160,a1
        moveq   #$20,d1                         ; the menu's silence: the reply $A0
        bsr     z80_command
        moveq   #$05,d1                         ; not a command of ours: no reply ($A0 still)
        bsr     z80_command
        moveq   #$40,d1                         ; above the menu's commands: ignored too
        bsr     z80_command
        moveq   #-1,d1                          ; $FF: ignored
        bsr     z80_command
        moveq   #$01,d1                         ; prepare: the reply $01, then the Z80 waits in its RAM
        bsr     z80_command
        moveq   #$03,d1                         ; restart: no reply ($01 still)
        bsr     z80_command
        moveq   #$21,d1                         ; restarted, its NMI on again: the reply $A1
        bsr     z80_command
        move.b  d0,$3A001B                      ; REG_CRTFIX: the cartridge's again
.z80_done:
        endif
        ifdef   EXCEPTION_TEST                  ; a variant for tests/test_s2_mame.py only: an exception with the system ROM's vectors
        move.b  d0,$3A0003                      ; REG_SWPBIOS
        move.b  d0,$3A001D                      ; backup RAM left open: the screen must lock it
        illegal                                 ; vector 4: the screen must read EXCEPTION 4
        endif
        jmp     SYSTEM_RETURN

ignore: rte

        ifdef   Z80_TEST
z80_command:                                    ; d1.b to REG_SOUND, about 6 ms (the watchdog kicked), then the reply to (a1)+
        move.b  d1,$320000
        move.w  #3000,d2
.wait:  move.b  d0,$300001
        dbra    d2,.wait
        move.b  $320000,(a1)+
        rts
        endif

        ifdef   EYECATCH_TEST
vblank_io:
        ifdef   INT1_TEST                       ; with it, the handler hands the whole vertical blank over: SYSTEM_INT1
        jmp     $C00438
        endif
        ifdef   RETURN_TEST
        addq.w  #1,WORK_RAM+$500
        endif
        move.w  #4,$3C000C                      ; REG_IRQACK: the vertical blank
        ifdef   MAIN_IO_TEST
        addq.w  #1,WORK_RAM+$500
        rte
        endif
        ifdef   SLOW_INIT_TEST
        addq.w  #1,WORK_RAM+$504
        endif
        ifdef   INT1_FIRST_TEST                 ; with it (spec v5/60 §1): SYSTEM_INT1 serves the first INT1_FRAMES vertical blanks, SYSTEM_IO the rest
        cmp.w   #INT1_FRAMES,WORK_RAM+$502
        bhs.s   .io
        addq.w  #1,WORK_RAM+$502
        jmp     $C00438
.io:
        endif
        ifdef   LATE_IO_TEST                    ; with it, about 1.5 ms of work first: SYSTEM_IO comes after the bottom border
        move.l  d0,-(sp)
        move.w  #1800,d0
.late:  dbra    d0,.late
        move.l  (sp)+,d0
        endif
        jsr     $C0044A                         ; SYSTEM_IO, as a game's handler calls it
        rte
demo_end:                                       ; what DEMO_END sees: BIOS_SYSTEM_MODE, BIOS_SYSRET_STATUS, BIOS_FRAME_SKIP
        ifdef   SLOTREG_TEST
        movem.l d0-d7/a0-a6,WORK_RAM+$440       ; and its registers
        endif
        move.b  $10FD80,WORK_RAM+$140
        move.b  $10FD81,WORK_RAM+$141
        move.b  $10FEE1,WORK_RAM+$142
        rts
        endif

        ifdef   OWN_CREDIT_TEST
own_credit:                                     ; as popbounc, sonicwi2, sonicwi3 by their signatures: the start flag cleared, a game being
        ifndef  KEEP_START_TEST                 ; played, one credit taken by CREDIT_DOWN (with KEEP_START_TEST the flag stays: both would take one)
        clr.b   $10FDB4
        endif
        move.b  #2,$10FDAF
        ifdef   DIRECT_CREDIT_TEST              ; with it: the credits put to 0 by the game's own write, CREDIT_DOWN not called
        move.b  d0,$3A001D
        clr.b   $D00034
        move.b  d0,$3A000D
        else
        move.w  #$0100,$10FDB0
        jsr     $C00456
        endif
        ifdef   TITLE_OFF_TEST                  ; with it: BIOS_TITLE_MODE = 0 while it is played
        clr.b   $10FEC5
        endif
        rts
        endif

        ifdef   HOME_SERVICES_TEST
known_home:
        dc.l    $D0D0D0D0,$D1D1D1D1,$D2D2D2D2,$D3D3D3D3,$D4D4D4D4,$D5D5D5D5,$D6D6D6D6,$D7D7D7D7
        dc.l    $A0A0A0A0,$A1A1A1A1,$A2A2A2A2,$A3A3A3A3,$A4A4A4A4,$A5A5A5A5,$A6A6A6A6
        endif
        ifdef   MESS2_TEST
known_mess2:
        dc.l    $D0D0D0D0,$D1D1D1D1,$D2D2D2D2,$D3D3D3D3,$D4D4D4D4,$D5D5D5D5,$D6D6D6D6,$D7D7D7D7
        dc.l    $A0A0A0A0,$A1A1A1A1,$A2A2A2A2,$A3A3A3A3,$A4A4A4A4,$A5A5A5A5,$A6A6A6A6
mess_list_e:
        dc.w    $0003,$7095,$0006,$0000         ; $06 with no $04 in this call: nothing
mess_list_d:
        dc.w    $2002                           ; auto-increment $20
        dc.w    $0003,$7090                     ; column 4, row 16
        dc.w    $0101,$1003                     ; bytes and a count of 3, the high byte $10
        dc.w    $0004
        dc.l    mess_table                      ; 'ABC'
        dc.w    $0007
        dc.b    'XYZ',0                         ; in the list: 'XYZ', then the pad
        dc.w    $0006                           ; 'DEF': from where $04 stopped, not from the list
        dc.w    $0000
mess_list_f:
        dc.w    $0003,$70A0,$0055               ; an unknown command: the whole buffer ends
mess_list_g:
        dc.w    $0003,$70A5,$0101,$1001,$0007
        dc.b    'Q',0
        dc.w    $0000
mess_table:
        dc.b    'ABCDEF'
        even
        endif
        ifdef   SERVICES3_TEST
known_services3:
        dc.l    $D0D0D0D0,$D1D1D1D1,$D2D2D2D2,$D3D3D3D3,$D4D4D4D4,$D5D5D5D5,$D6D6D6D6,$D7D7D7D7
        dc.l    $A0A0A0A0,$A1A1A1A1,$A2A2A2A2,$A3A3A3A3,$A4A4A4A4,$A5A5A5A5,$A6A6A6A6
        endif
        ifdef   MESS_TEST
mess_list_a:
        dc.w    $2002                           ; auto-increment $20
        dc.w    $0003,$7042                     ; the address: column 2, row 2
        dc.w    $0101,$1003                     ; bytes and a count: the high byte $10, 3 of them
        dc.w    $0004
        dc.l    mess_abc                        ; 'ABC'
        dc.w    $0006                           ; 'DEF', from where $04 stopped
        dc.w    $0005,$0001                     ; plus 1 to the address of the last $03 ($7042): $7043 (Q-026)
        dc.w    $0001,$20FF                     ; bytes and an end code: the high byte $20, the end $FF
        dc.w    $0007
        dc.b    'XY',$FF,0                      ; in the list, then the pad
        dc.w    $000A
        dc.l    mess_list_b                     ; a call
        dc.w    $0000
mess_list_b:
        dc.w    $0003,$7305
        dc.w    $0301,$0002                     ; words and a count of 2
        dc.w    $0007,$1234,$5678
        dc.w    $030C,$3041                     ; $3041 three times
        dc.w    $040D,$4030                     ; $4030 to $4033
        dc.w    $000B
mess_list_c:
        dc.w    $0003,$7500,$0301,$0001,$0007,$7777,$0000
mess_abc:
        dc.b    'ABCDEF'
        even
mess_inline:                                    ; copied into the buffer after a null longword
        dc.w    $0102                           ; auto-increment 1
        dc.w    $0003,$7010
        dc.w    $0201,$FFFF                     ; words and an end code $FFFF
        dc.w    $0007,$5001,$5002,$FFFF
        dc.w    $0000
mess_inline_end:
        endif
        ifdef   HTP_MESS_TEST
htp_mess_list:
        dc.w    $0003,$70A4,$0301,$0001,$0007,$1234,$0000
        endif
        ifdef   MESS3_TEST
mess3_list:                                     ; no $02: the auto-increment of the call, 1
        dc.w    $0003,$7300,$0301,$0002,$0007,$AAAA,$BBBB,$0000
        endif
        ifdef   CALENDAR_TEST
known_calendar:
        dc.l    $D0D0D0D0,$D1D1D1D1,$D2D2D2D2,$D3D3D3D3,$D4D4D4D4,$D5D5D5D5,$D6D6D6D6,$D7D7D7D7
        dc.l    $A0A0A0A0,$A1A1A1A1,$A2A2A2A2,$A3A3A3A3,$A4A4A4A4,$A5A5A5A5,$A6A6A6A6
        endif
        ifdef   SLOTREG_TEST
record_start:
        movem.l d0-d7/a0-a6,WORK_RAM+$400
        rts
record_coin_sound:
        movem.l d0-d7/a0-a6,WORK_RAM+$480
        rts
        endif
        ifdef   HOW_TO_PLAY_TEST
vblank: btst    #7,$10FD80                      ; as games do: while bit 7 of BIOS_SYSTEM_MODE is clear, the frame is the system ROM's
        bne.s   .own
        jmp     $C00438                         ; SYSTEM_INT1
.own:   move.w  #4,$3C000C                      ; REG_IRQACK: the vertical blank
        rte
known:  dc.l    $D0D0D0D0,$D1D1D1D1,$D2D2D2D2,$D3D3D3D3,$D4D4D4D4,$D5D5D5D5,$D6D6D6D6,$D7D7D7D7
        dc.l    $A0A0A0A0,$A1A1A1A1,$A2A2A2A2,$A3A3A3A3,$A4A4A4A4,$A5A5A5A5,$A6A6A6A6
        endif

        ifdef   SOFT_DIP_LOW_TEST
        org     $07F000                         ; $27F000 too: the emulator shows a program this small once more in the banked area
        dc.b    'NEOFREE TEST BNK'
        dc.b    $13,$57,$9B,$DF,$24,$68
        dc.b    $1F,$2E,$3D,$4C,$5B,$6A,$79,$88,$97,$A6
        endif
        ifdef   SOFT_DIP_TEST
        org     $07F000                         ; our own layout: a name, six special bytes, ten simple bytes (default choice in the upper nibble)
dips:   dc.b    'NEOFREE TEST    '
        dc.b    $FF,$FF,$12,$34,$05,$FF
        dc.b    $02,$13,$24,$35,$46,$57,$68,$79,$8A,$9B
dips_usa:                                       ; another for the USA, for a menu that gives region 1 (tests/test_contract_core.py)
        dc.b    'NEOFREE TEST USA'
        dc.b    $11,$22,$33,$44,$55,$66
        dc.b    $90,$81,$72,$63,$54,$45,$36,$27,$18,$09
        endif
