; records.s - what our ROM keeps in backup RAM across a power cycle (spec v3/20, v3.2, v3.4): the board's two places, each held by a game (its
; NGH number) with its data area at $D00320 + $1000 x n, where the copy of its block lives. Our records are ours ($D02400-, BRAM_OURS in hw.inc).
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; find_kind - once in init, the work RAM just cleared, before anything else looks at backup RAM (spec v5/80 §1 and §2): OUR_KIND. Bit 7 of REG_STATUS_B at 1
; is an arcade board, and nothing more is asked. At 0, an arcade board whose program holds Home has its coin inputs, 1 when nobody puts a coin in, and a
; memory that answers; a console lacks one or the other. The coin inputs come first (spec-v5.41: a console's memory may answer): with one of the two at 0 the
; memory is not touched. It answers when our mark is there, and nothing is written then; or when two words written come back, read after both writes. (Where
; nothing answers, a read gives what is left on the bus, the word last fetched: so the two words are not in the instructions that read.)
;   uses: d0-d4, a0-a1
; ---------------------------------------------------------------------------
find_kind:
        btst    #STATUS_B_ARCADE,REG_STATUS_B
        bne     .done                           ; (KIND_ARCADE: the cell is zero)
        move.b  REG_STATUS_A,d0                 ; once, as a byte: the other half of the word is REG_SOUND
        not.b   d0
        and.b   #STATUS_A_COINS_3_4,d0
        bne     .console
        bsr     bram_marked
        beq     .held
        lea     BRAM_OURS,a0
        move.w  #BRAM_ASK_1,d1
        move.w  #BRAM_ASK_2,d2
        move.b  d0,REG_SRAMUNLOCK
        move.w  d1,(a0)+
        move.w  d2,(a0)
        move.w  -2(a0),d3
        move.w  (a0),d4
        move.b  d0,REG_SRAMLOCK
        cmp.w   d1,d3
        bne     .console
        cmp.w   d2,d4
        beq     .held
.console:
        move.b  #KIND_CONSOLE,OUR_KIND
.done:  rts
.held:  move.b  #KIND_HELD,OUR_KIND
        rts

; bram_marked - Z set (beq) when backup RAM holds our mark, whole.    uses: d0-d1, a0-a1
bram_marked:
        lea     BRAM_MARK,a0
        lea     bram_mark_text(pc),a1
        moveq   #BRAM_MARK_SIZE-1,d1
.check: move.b  (a0)+,d0
        cmp.b   (a1)+,d0
        bne     .done
        dbra    d1,.check                       ; (DBRA leaves the flags of the last comparison)
.done:  rts

; ---------------------------------------------------------------------------
; bram_prepare - init step 12 (v3/20 §3): backup RAM that holds our mark is kept as it is. Without it the machine is fresh: $D00000-$D0EFFF
; to zero (the menu's block is never touched, spec/features/01 §4), the number of slots, our mark. Then the check value of the places' records
; (v3/20 §2, spec-v5.16): when it does not hold, on a kept machine or on one just cleared, both places are free. Unlocked for our writes only
; (§3b): a used machine whose records hold is only read. Locked at the end.
;   uses: d0-d6, a0-a3
; ---------------------------------------------------------------------------
bram_prepare:
        bsr     bram_marked
        bne     .fresh
        st      OUR_KEPT                        ; a used machine
        lea     BACKUP_RAM,a0                   ; kept: the same 60 KiB are read instead of cleared, so that both paths take the same time
        moveq   #(BRAM_MENU-BACKUP_RAM)/4096-1,d6       ; and the first entry comes at the same frame (the clear lasts most of a frame)
.kept:  kick
        move.w  #4096/32-1,d5
.read:  movem.l (a0)+,d0-d4/a1-a3
        dbra    d5,.read
        dbra    d6,.kept
        bra     .records
.fresh: move.b  d0,REG_SRAMUNLOCK
        bsr     zero_regs
        lea     BRAM_MENU,a0
        moveq   #(BRAM_MENU-BACKUP_RAM)/4096-1,d6       ; 15 blocks of 4 KiB, a kick for each
.block: kick
        move.w  #4096/32-1,d5
.clear: movem.l d0-d4/a1-a3,-(a0)
        dbra    d5,.clear
        dbra    d6,.block
        move.w  #SLOT_COUNT,BRAM_SLOTS          ; (also at F - 4 of every boot with a cartridge: boot_cells)
        lea     BRAM_MARK,a0
        lea     bram_mark_text(pc),a1
        moveq   #BRAM_MARK_SIZE-1,d1
.mark:  move.b  (a1)+,(a0)+
        dbra    d1,.mark
.records:
        bsr     records_sum
        cmp.w   BRAM_CHECK,d1
        beq     .lock
        move.b  d0,REG_SRAMUNLOCK
        lea     BRAM_AGE,a1                     ; it does not hold: no game has a place, the ages start again (sealed when a game takes a place)
        moveq   #(BRAM_CHECK-BRAM_AGE)/2-1,d2
.free:  clr.w   (a1)+
        dbra    d2,.free
.lock:  move.b  d0,REG_SRAMLOCK
        rts

; ---------------------------------------------------------------------------
; records_sum - d1.w = the check value of our records as they are, from the age counter to the last place: each word added to a sum turned by one
; bit. One word changed always changes it.    uses: d2, a1
; seal_records - that value written behind them, after each change that leaves them whole (backup RAM unlocked by the caller). Keeps every register.
; ---------------------------------------------------------------------------
records_sum:
        lea     BRAM_AGE,a1
        move.w  #RECORDS_SEED,d1
        moveq   #(BRAM_CHECK-BRAM_AGE)/2-1,d2
.word:  rol.w   #1,d1
        add.w   (a1)+,d1
        dbra    d2,.word
        rts

seal_records:
        movem.l d1-d2/a1,-(sp)
        bsr     records_sum
        move.w  d1,BRAM_CHECK
        movem.l (sp)+,d1-d2/a1
        rts

bram_mark_text:
        dc.b    'NeoFree2'                      ; our mark (BRAM_MARK_SIZE bytes), our own text; its digit, the layout's version (2: two places)
        even

; ---------------------------------------------------------------------------
; game_place - does the game hold a place (v3/20 §2: then it counts as seen)? NGH 0 never holds one.
;   in: d0.w the NGH number    out: Z clear (bne) when it does, with d1.l = the place (0 or 1)    uses: a0
; ---------------------------------------------------------------------------
game_place:
        moveq   #0,d1
        tst.w   d0
        beq     .no
        lea     BRAM_PLACES,a0
.next:  cmp.w   (a0),d0
        beq     .yes
        addq.l  #PLACE_SIZE,a0
        addq.l  #1,d1
        cmp.l   #PLACES,d1
        blo     .next
.no:    moveq   #0,d1                           ; Z set
        rts
.yes:   tst.w   d0                              ; Z clear (the NGH is not 0)
        rts

; ---------------------------------------------------------------------------
; take_place - a new game, in the frame of its request-0 entry (v3/20 §2, v3.4): a free place, or the one booted least recently; its data area
; cleared; noted for this boot in OUR_PLACE ($FF: none, for NGH 0). The place is free while its area is cleared, the number written last, and the
; records are sealed in both states: a power cut during the clear leaves a free place, not a game with another game's bytes, and the other game keeps
; its own. (In the some tens of microseconds between a change and its seal, here and in boot_place, a power cut frees both places: §2 accepts it.)
;   in: d0.w the NGH number    uses: d1-d3, a0-a1
; ---------------------------------------------------------------------------
take_place:
        st      OUR_PLACE
        tst.w   d0
        beq     .done
        lea     BRAM_PLACES,a0
        moveq   #0,d1
        tst.w   (a0)
        beq     .take                           ; place 0 free
        moveq   #1,d1
        tst.w   PLACE_SIZE(a0)
        beq     .take                           ; place 1 free
        moveq   #0,d1
        move.l  PLACE_AGE(a0),d2
        cmp.l   PLACE_SIZE+PLACE_AGE(a0),d2
        bls     .take                           ; place 0 booted less recently (or as recently)
        moveq   #1,d1
.take:  move.b  d0,REG_SRAMUNLOCK
        move.b  d1,OUR_PLACE
        bsr     next_age
        move.l  d1,d3
        mulu    #PLACE_SIZE,d3
        adda.l  d3,a0                           ; the place
        clr.w   (a0)
        move.l  d2,PLACE_AGE(a0)
        bsr     seal_records
        bsr     place_area
        move.w  #BLOCK_MAX/4-1,d3
.clear: clr.l   (a1)+
        dbra    d3,.clear
        move.w  d0,(a0)
        bsr     seal_records
        move.b  d0,REG_SRAMLOCK
        kick
.done:  rts

; ---------------------------------------------------------------------------
; boot_place - a later boot of a game that holds a place: booted now (its age), and noted for this boot in OUR_PLACE.
;   in: d0.w the NGH number    uses: d1-d3, a0
; ---------------------------------------------------------------------------
boot_place:
        bsr     game_place
        beq     .done
        move.b  d1,OUR_PLACE
        move.b  d0,REG_SRAMUNLOCK
        bsr     next_age
        move.l  d2,PLACE_AGE(a0)                ; a0: the place game_place found
        bsr     seal_records
        move.b  d0,REG_SRAMLOCK
.done:  rts

; next_age - d2.l = the next value of our age counter, which is stored (backup RAM unlocked by the caller); 32 bits: no wrap in practice.
next_age:
        move.l  BRAM_AGE,d2
        addq.l  #1,d2
        move.l  d2,BRAM_AGE
        rts

; place_area - a1 = the data area of place d1.l: $D00320 + $1000 x n (v3/20 §2).    uses: d2
place_area:
        move.l  d1,d2
        lsl.l   #8,d2
        lsl.l   #4,d2
        lea     BRAM_GAME_DATA,a1
        adda.l  d2,a1
        rts

; ---------------------------------------------------------------------------
; game_block - the game's own block from its header (v3/20 §3): pointer $10E, size $112, at most 4,096 bytes, inside $100000-$10F2FF.
;   out: a2 = its address, d3.l = its size; Z set (beq) when there is none to keep    uses: d1
; ---------------------------------------------------------------------------
game_block:
        movea.l CART_BLOCK,a2
        moveq   #0,d3
        move.w  CART_BLOCK_SIZE,d3
        beq     .none
        cmp.w   #BLOCK_MAX,d3
        bhi     .none
        cmpa.l  #WORK_RAM,a2
        blo     .none
        move.l  #BLOCK_AREA_END,d1              ; its end: compared without a wrap (finding 17)
        sub.l   d3,d1
        cmpa.l  d1,a2
        bhi     .none
        moveq   #1,d1                           ; Z clear
        rts
.none:  moveq   #0,d1                           ; Z set
        rts

; ---------------------------------------------------------------------------
; save_block - when request 0 returns, and at every return from request 2 or 3 (v3/20 §3, spec-v5.19): the game's block into its place's data area.
; 7.5 ms for 4 KiB. A power cut in the middle leaves a mix of the old copy and the new, which the page accepts.
;   uses: d0-d3, a1-a2
; ---------------------------------------------------------------------------
save_block:
        bsr     game_block
        beq     .done
        moveq   #0,d1
        move.b  OUR_PLACE,d1
        bmi     .done
        bsr     place_area
        move.b  d0,REG_SRAMUNLOCK
        subq.w  #1,d3
.copy:  move.b  (a2)+,(a1)+
        dbra    d3,.copy
        move.b  d0,REG_SRAMLOCK
        kick
.done:  rts

; ---------------------------------------------------------------------------
; restore_pending - before the first entry of a later boot (v3/20 §3): the game's block back from its place's data area. The caller's stack is
; in our own cells (OUR_STACK), so that no return address of ours can lie under the block (finding 13).
;   uses: d0-d3, a1-a2
; ---------------------------------------------------------------------------
restore_pending:
        tst.b   OUR_RESTORE
        beq     .done
        clr.b   OUR_RESTORE
        bsr     game_block
        beq     .done
        moveq   #0,d1
        move.b  OUR_PLACE,d1
        bmi     .done
        bsr     place_area
        subq.w  #1,d3
.copy:  move.b  (a1)+,(a2)+
        dbra    d3,.copy
        kick
.done:  rts

; ---------------------------------------------------------------------------
; place_cells - the cells a game reads to learn its place (v3/20 §1, spec v3.5): $D00124 the running game's NGH, $D00126 its place (a word),
; $D00128-$D00147 eight entries of two words ($0000 $FFFF; entry 1 $0001 $0000 while place 1 holds a game). Written before the first entry on a
; used machine and when request 0 returns; on a fresh machine request 0 reads them as zeros, as on the reference (rotd, the mining).
;   uses: d1, a0
; ---------------------------------------------------------------------------
place_cells:
        move.b  d0,REG_SRAMUNLOCK
        lea     BRAM_RUNNING,a0
        move.w  CART_NGH,(a0)+
        moveq   #0,d1
        move.b  OUR_PLACE,d1
        bpl     .place
        moveq   #0,d1                           ; no place (NGH 0): 0
.place: move.w  d1,(a0)+
        moveq   #PLACE_ENTRIES-1,d1
.entry: clr.w   (a0)+
        move.w  #$FFFF,(a0)+
        dbra    d1,.entry
        tst.w   BRAM_PLACES+PLACE_SIZE
        beq     .lock
        move.l  #$00010000,BRAM_PLACE_ENTRIES+4
.lock:  move.b  d0,REG_SRAMLOCK
        rts

; ---------------------------------------------------------------------------
; boot_cells - four frames before the first entry, at every boot (v3/20 §3): the letters that two games look for; the number of slots (.w: $D00046 = 0, $D00047 = 2; written again
; at every boot, as a game or a weak battery may have spoilt it while our mark held); no credits kept; $D00058 = $FF, or $00 when the system ROM
; shows the eye-catcher ($114 = 0). ($D00108 = $00 comes at F - 1: before_first_entry.)
; ---------------------------------------------------------------------------
boot_cells:
        move.b  d0,REG_SRAMUNLOCK
        move.l  #GAME_LETTERS,BRAM_LETTERS
        move.w  #SLOT_COUNT,BRAM_SLOTS
        clr.b   BRAM_CREDITS_P1
        clr.b   BRAM_CREDITS_P2
        st      BRAM_EYECATCH_CELL
        tst.b   CART_EYECATCH
        bne     .lock
        clr.b   BRAM_EYECATCH_CELL
.lock:  move.b  d0,REG_SRAMLOCK
        rts
