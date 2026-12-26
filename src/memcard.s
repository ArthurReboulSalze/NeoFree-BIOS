; memcard.s - the memory card: CARD ($C00468) and CARD_ERROR ($C0046E), on the three kinds of machine and in both modes (spec v5/100; without a card,
; v3/23 §1 and §2). The screens of CARD_ERROR are the menu module's (CARD_SCREEN, spec/features/07): nothing here draws.
; MIT licence, see ../LICENSE.
;
; The card's byte n is the low byte of the word at CARD_WINDOW + 2n: every offset below is counted in the window, twice the page's.
; All along: a4 = CARD_WINDOW, a5 = BIOS_VARS_BASE, a6 = CARD_AREA (the card's table 1 as it is or will be, and its layout), d7.w = the command.
; The game's vertical blank goes on meanwhile. The answer is in d0.b, Z set when it is $00.

; ---------------------------------------------------------------------------
; card - $C00468 (§3): the command $10FDC4 with the cells $10FDC8-$10FDD1; the answer in $10FDC6. A command above 7: the two locks and nothing else.
; card_error - $C0046E (§7): called by a game after CARD, to have the trouble dealt with.
;   Both keep every register, and SR.
; ---------------------------------------------------------------------------
card:
        move.w  sr,-(sp)
        movem.l d0-d7/a0-a6,-(sp)
        lea     BIOS_VARS_BASE,a5
        bsr     card_game_command
        bra     card_return

card_error:
        move.w  sr,-(sp)
        movem.l d0-d7/a0-a6,-(sp)
        lea     BIOS_VARS_BASE,a5
        bsr     card_trouble
card_return:
        bsr     card_lock
card_back:
        movem.l (sp)+,d0-d7/a0-a6
        move.w  (sp)+,sr
        rts

; card_lock - the card write-protected: at the end of every call, whether there is one or not (§1); before a screen, where the player may take it out; and in
; init, before the exception screen and before every entry, for a game abandoned in the middle of a call. No interrupt comes between the locks and
; OUR_CARD_OPEN: a Start there would open the card again behind us.
; card_unlock - the card open to our writes: OUR_CARD_OPEN first, for a Start that comes in between.
;   uses: nothing (card_unlock: the flags)
card_lock:
        move.w  sr,-(sp)
        or.w    #$0700,sr
        move.b  d0,REG_CRDLOCK2
        move.b  d0,REG_CRDLOCK1
        clr.b   OUR_CARD_OPEN
        move.w  (sp)+,sr
        rts

card_unlock:
        st      OUR_CARD_OPEN
        move.b  d0,REG_CRDUNLOCK1
        move.b  d0,REG_CRDUNLOCK2
        rts

; ---------------------------------------------------------------------------
; card_game_command - the game's own command, $10FDC4; card_command - the command d7.w (0 to 7), with the game's cells.
;   in: a5    out: d0.b the answer, in $10FDC6 too; Z set when it is $00    uses: every register but a5
; ---------------------------------------------------------------------------
card_game_command:
        moveq   #0,d7
        move.b  V_CARD_COMMAND(a5),d7
        cmp.w   #CARD_COMMANDS,d7
        bhs     no_service                      ; (an RTS)
card_command:
        kick                                    ; (the longest, 16 KiB, takes less than the watchdog's time)
        clr.b   V_CARD_STATUS(a5)
        bsr     card_ready
        bne     .answer
        move.w  d7,d0
        add.w   d0,d0
        lea     card_commands(pc),a0
        adda.w  (a0,d0.w),a0
        jsr     (a0)
        tst.b   d0
        bne     .answer
        moveq   #(1<<CARD_FORMAT)|(1<<CARD_SAVE)|(1<<CARD_DELETE)|(1<<CARD_SET_NAME),d1
        btst    d7,d1
        beq     .answer
        bsr     card_written                    ; « done » only of what is on a card that is still there
.answer:
        move.b  d0,V_CARD_STATUS(a5)
        rts

card_commands:
        dc.w    card_format-card_commands
        dc.w    card_search-card_commands
        dc.w    card_load-card_commands
        dc.w    card_save-card_commands
        dc.w    card_delete-card_commands
        dc.w    card_title-card_commands
        dc.w    card_set_name-card_commands
        dc.w    card_get_name-card_commands

; ---------------------------------------------------------------------------
; card_written - the second look (§3), after something was written, or loaded: is the card still there, and does it hold a save's entry as it was written?
;   in: d7.w; for a save d4.b its sub-number, a2 its entry, C_NEW its first block    out: d0.b $00 and Z set, $80 or $85    uses: d1-d3, a0
; card_there - is a card in the slot: Z set, and its bank and its own memory selected; or Z clear, and nothing written (§1).
;   out: d1.b = REG_STATUS_B    uses: d2
; ---------------------------------------------------------------------------
card_written:
        moveq   #STATUS_B_NO_CARD,d0
        and.b   REG_STATUS_B,d0
        bne     card_none
        cmp.w   #CARD_SAVE,d7
        bne     .right
        movea.l a2,a0
        bsr     card_entry
        cmp.b   d4,d1
        bne     card_refused
        cmp.w   V_CARD_NGH(a5),d2
        bne     card_refused
        cmp.b   C_NEW(a6),d3
        bne     card_refused
.right: moveq   #0,d0
        rts
card_none:
        moveq   #CARD_NONE,d0
        rts

card_there:
        move.b  REG_STATUS_B,d1
        moveq   #STATUS_B_NO_CARD,d2
        and.b   d1,d2
        bne     .none
        move.b  d0,REG_CRDNORMAL
        move.b  d2,REG_CARD_BANK                ; (d2 = 0)
.none:  rts

; ---------------------------------------------------------------------------
; card_ready - what comes before a command, in the order of §5: is a card there, may it be written, do we know it, is it formatted, are its tables right.
; Looked at again in every call: a player takes a card out when he likes.
;   in: d7.w, a5    out: d0.b $00 and Z set, or the answer; a4, a6; C_PROTECTED; for commands 2 to 5 the layout and the table    uses: d1-d3, a0-a1
; ---------------------------------------------------------------------------
card_ready:
        lea     CARD_WINDOW,a4
        lea     CARD_AREA,a6
        bsr     card_there
        bne     card_none
        cmp.w   #CARD_SEARCH,d7                 ; a search that finds nothing leaves 0, whatever its answer
        bne     .writable
        clr.w   V_CARD_SUB(a5)
.writable:
        and.b   #1<<STATUS_B_PROTECTED,d1
        move.b  d1,C_PROTECTED(a6)
        beq     .known
        moveq   #(1<<CARD_FORMAT)|(1<<CARD_SAVE)|(1<<CARD_DELETE),d0
        btst    d7,d0
        bne     .refused

; A card that we do not know may hold saves: never taken for one without a format. First the words in the high bytes, those of a 16-bit card,
.known: lea     $20(a4),a0
        lea     card_words(pc),a1
        moveq   #CARD_WORDS-1,d2
.wide:  move.w  (a0)+,d1
        lsr.w   #8,d1
        cmp.b   (a1)+,d1
        dbne    d2,.wide
        beq     .refused
        lea     2*CARD_WORDS_AT(a4),a0          ; then our own words,
        lea     card_words(pc),a1
        moveq   #CARD_WORDS-1,d2
.word:  move.w  (a0),d1
        addq.l  #4,a0
        cmp.b   (a1)+,d1
        dbne    d2,.word
        bne     .unformatted
        move.w  2*8(a4),d1                      ; and the header of another make: byte 8 or 9 set, or the word at 6 = 1
        or.w    2*9(a4),d1
        tst.b   d1
        bne     .refused
        move.w  2*6(a4),d1
        lsl.w   #8,d1
        move.w  2*7(a4),d0
        move.b  d0,d1
        subq.w  #1,d1
        beq     .refused
        cmp.w   #CARD_SET_NAME,d7
        bne     .tables
        tst.b   C_PROTECTED(a6)
        bne     .refused
.tables:
        moveq   #(1<<CARD_LOAD)|(1<<CARD_SAVE)|(1<<CARD_DELETE)|(1<<CARD_TITLE),d0
        btst    d7,d0
        bne     card_tables
.ready: moveq   #0,d0
        rts
.unformatted:
        tst.w   d7                              ; (command 0: the format)
        beq     .ready
        moveq   #CARD_UNFORMATTED,d0
        rts
.refused:
card_refused:
        moveq   #CARD_REFUSED,d0
        rts

card_words:
        dc.b    'NEO-GEO',$80
        even

; ---------------------------------------------------------------------------
; card_entries - d0.w = the entries of the directory, one for each block of the card, by the size in its header; Z set when that is none of the eight.
;   uses: d1
; card_layout - where the tables and the saves lie on a card of d0.w blocks (§2).    out: C_BLOCKS, C_TABLES, C_TABLE_SIZE, C_FIRST    uses: d0-d1
; ---------------------------------------------------------------------------
card_entries:
        move.w  2*$B(a4),d1                     ; the size, $0800 for each KiB: the low byte 0,
        tst.b   d1
        bne     .none
        move.w  2*$A(a4),d0
        and.w   #$FF,d0                         ; the high byte 8 for each KiB: 16 to 128, by 16
        moveq   #$F,d1
        and.w   d0,d1
        bne     .none
        cmp.w   #$80,d0
        bhi     .none
        add.w   d0,d0                           ; 16 blocks for each KiB
        rts
.none:  moveq   #0,d0
        rts

card_layout:
        move.w  d0,C_BLOCKS(a6)
        move.w  d0,d1
        lsl.w   #3,d1                           ; four bytes for each block, after the header
        add.w   #CARD_BLOCK,d1
        move.w  d1,C_TABLES(a6)
        add.w   #63,d0
        and.w   #$FFC0,d0                       ; one byte for each block, whole blocks
        move.w  d0,C_TABLE_SIZE(a6)
        lsl.w   #2,d0                           ; (two tables, in the window)
        add.w   d0,d1
        lsr.w   #CARD_BLOCK_SHIFT,d1
        move.w  d1,C_FIRST(a6)
        rts

; ---------------------------------------------------------------------------
; card_tables - §4: table 1 in C_TABLE when it is right, table 2 when only that one is; the wrong one is written again from the right one, but not on
; a protected card.
;   out: d0.b $00, or $83 when neither is right or the size is wrong    uses: d0-d3, a0-a1
; ---------------------------------------------------------------------------
card_tables:
        bsr     card_entries
        beq     .damaged
        bsr     card_layout
        moveq   #CARD_TABLE_1,d3
        bsr     card_sum
        bne     .second
        bsr     card_read_table
        moveq   #CARD_TABLE_2,d3
        bsr     card_sum
        beq     .right
        bra     .write
.second:
        moveq   #CARD_TABLE_2,d3
        bsr     card_sum
        bne     .damaged
        bsr     card_read_table
        moveq   #CARD_TABLE_1,d3
.write: tst.b   C_PROTECTED(a6)
        bne     .right
        bsr     card_unlock
        bsr     card_write_table
.right: moveq   #0,d0
        rts
.damaged:
        moveq   #CARD_DAMAGED,d0
        rts

; card_where - a0 = the table d3.w, d2.w = its bytes less one.    uses: d0
; card_sum - its bytes added up: Z set when the header says the same.    uses: d0-d2, a0
; card_read_table - it is copied to C_TABLE.    uses: d0, d2, a0-a1
; card_write_tables - C_TABLE written as table 1, with its sum, then as table 2; card_write_table - as the table d3.w alone.    uses: d0-d3, a0-a1
card_where:
        movea.l a4,a0
        adda.w  C_TABLES(a6),a0
        move.w  C_TABLE_SIZE(a6),d2
        tst.w   d3
        beq     .first
        adda.w  d2,a0
        adda.w  d2,a0
.first: subq.w  #1,d2
        rts

card_sum:
        bsr     card_where
        moveq   #0,d1
.byte:  move.w  (a0)+,d0
        add.b   d0,d1
        dbra    d2,.byte
        move.w  2*CARD_SUMS_AT(a4,d3.w),d0
        cmp.b   d0,d1
        rts

card_read_table:
        bsr     card_where
        lea     C_TABLE(a6),a1
.byte:  move.w  (a0)+,d0
        move.b  d0,(a1)+
        dbra    d2,.byte
        rts

card_write_tables:
        moveq   #CARD_TABLE_1,d3
        bsr     card_write_table
        moveq   #CARD_TABLE_2,d3
card_write_table:
        bsr     card_where
        lea     C_TABLE(a6),a1
        moveq   #0,d0
        moveq   #0,d1
.byte:  move.b  (a1)+,d0
        add.b   d0,d1
        move.w  d0,(a0)+
        dbra    d2,.byte
        move.w  d1,2*CARD_SUMS_AT(a4,d3.w)
        rts

; ---------------------------------------------------------------------------
; card_entry - the entry at a0, and a0 on the next: d1.b its sub-number ($FF: free), d2.w its game, d3.w its first block.    uses: d0
; card_directory - a0 = the first entry, d5.w = the number of entries less one (32 entries when the card's size is wrong).    uses: d0-d1
; card_find - the save d4.b of the game $10FDCE: Z clear, a3 = its entry, d3.w = its first block; or Z set, a2 = the first free entry, 0 when there is none.
;   uses: d0-d3, d5, a0, a2-a3
; card_nth - the used entry number d4.w, from 0, in the directory's order: Z clear, d1.b, d2.w, d3.w as card_entry; or Z set.    uses: d0-d5, a0
; (32 cycles an entry, used or free: the list asks for eight titles in a frame, of the last of 256 entries too: spec/features/07 §1, A0)
; card_count - d1.w = the used entries; Z set when there is none.    uses: d0, d2, d5, a0
; ---------------------------------------------------------------------------
card_entry:
        move.w  (a0)+,d1
        move.w  (a0)+,d2
        lsl.w   #8,d2
        move.w  (a0)+,d0
        move.b  d0,d2
        move.w  (a0)+,d3
        and.w   #$FF,d3
        rts

card_directory:
        bsr     card_entries
        bne     .known
        moveq   #CARD_LEAST_BLOCKS,d0
.known: move.w  d0,d5
        subq.w  #1,d5
        lea     CARD_BLOCK(a4),a0
        rts

card_find:
        bsr     card_directory
        suba.l  a2,a2
.entry: bsr     card_entry
        cmp.b   #CARD_FREE,d1
        beq     .free
        cmp.b   d4,d1
        bne     .next
        cmp.w   V_CARD_NGH(a5),d2
        bne     .next
        lea     -CARD_ENTRY(a0),a3
        moveq   #1,d0
        rts
.free:  move.l  a2,d0
        bne     .next
        lea     -CARD_ENTRY(a0),a2
.next:  dbra    d5,.entry
        moveq   #0,d0
        rts

card_nth:
        bsr     card_directory
        lsr.w   #2,d5                           ; four at a time: every card has a multiple of 32
        moveq   #0,d2
        moveq   #CARD_FREE-256,d3
.four:
        rept    4
        move.w  (a0)+,d1
        addq.l  #CARD_ENTRY-2,a0
        sub.b   d3,d1                           ; X: not $FF, a used one: one less to count
        subx.w  d2,d4
        bcs     .this
        endr
        dbra    d5,.four
        moveq   #0,d0
        rts
.this:  subq.l  #CARD_ENTRY,a0
        bsr     card_entry
        moveq   #1,d0
        rts

card_count:
        bsr     card_directory
        moveq   #0,d2
.entry: move.w  (a0),d0
        addq.l  #CARD_ENTRY,a0
        cmp.b   #CARD_FREE,d0
        beq     .next
        addq.w  #1,d2
.next:  dbra    d5,.entry
        move.w  d2,d1
        rts

; ---------------------------------------------------------------------------
; card_search - command 1: bit n of $10FDD0 for each save n of this game. The tables are not looked at.
; ---------------------------------------------------------------------------
card_search:
        bsr     card_directory
        moveq   #0,d4
.entry: bsr     card_entry
        cmp.b   #CARD_FREE,d1
        beq     .next
        cmp.w   V_CARD_NGH(a5),d2
        bne     .next
        and.w   #CARD_SUBS-1,d1
        bset    d1,d4
.next:  dbra    d5,.entry
        move.w  d4,V_CARD_SUB(a5)
        moveq   #0,d0
        rts

; card_own_sub - d4.w = the game's sub-number modulo 16, which its cell keeps.
; card_bytes - d6.l = the game's size, 0 being 65,536.
card_own_sub:
        moveq   #CARD_SUBS-1,d4
        and.b   V_CARD_SUB(a5),d4
        move.b  d4,V_CARD_SUB(a5)
        rts

card_bytes:
        moveq   #0,d6
        move.w  V_CARD_SIZE(a5),d6
        bne     .done
        move.l  #$10000,d6
.done:  rts

; ---------------------------------------------------------------------------
; card_load - command 2: the save's blocks to the game's memory, at any address, as many bytes as it asks and the save has; its pointer goes forward by them.
; A chain ends at any number that is no block of saves ($01, the last block's, is one), and after as many blocks as the card has. When the card has gone
; meanwhile, the pointer stays and the answer says so.
; ---------------------------------------------------------------------------
card_load:
        bsr     card_own_sub
        bsr     card_find
        beq     card_not_found
        bsr     card_bytes
        movea.l V_CARD_START(a5),a1
        move.w  C_BLOCKS(a6),d5
.block: cmp.w   C_FIRST(a6),d3
        blo     .end
        cmp.w   C_BLOCKS(a6),d3
        bhs     .end
        subq.w  #1,d5
        bcs     .end
        bsr     card_block
        moveq   #CARD_BLOCK/2-1,d2
.byte:  move.w  (a0)+,d0
        move.b  d0,(a1)+
        subq.l  #1,d6
        dbeq    d2,.byte
        beq     .end
        move.b  C_TABLE(a6,d3.w),d3
        bra     .block
.end:   bsr     card_written
        bne     .gone
        move.l  a1,V_CARD_START(a5)
.gone:  rts

card_not_found:
        moveq   #CARD_NOT_FOUND,d0
        rts

; card_block - a0 = the block d3.w.    uses: d0
card_block:
        move.w  d3,d0
        lsl.w   #CARD_BLOCK_SHIFT,d0
        lea     (a4,d0.w),a0
        rts

; ---------------------------------------------------------------------------
; card_save - command 3: in free blocks, the lowest first, an older save of the same number staying whole until the new one is; then (so that a card pulled
; out or a power cut never costs it: §3) the tables, the entry with its sub-number last, or only its first block, and at the end, once that is seen on the
; card, the older one's blocks. With too few free blocks, those that a save cut short has left taken count too.
; ---------------------------------------------------------------------------
card_save:
        bsr     card_own_sub
        bsr     card_find
        beq     .new
        movea.l a3,a2
        bsr     card_chain
        move.w  d3,C_OLD(a6)
        move.w  d5,C_OLD_BLOCKS(a6)
        bra     .room
.new:   move.l  a2,d0
        beq     .full
        clr.l   C_OLD(a6)                       ; (and C_OLD_BLOCKS)
.room:  bsr     card_bytes
        move.l  d6,d5
        moveq   #CARD_BLOCK/2-1,d0
        add.l   d0,d5
        lsr.l   #CARD_BLOCK_SHIFT-1,d5          ; d5 = the blocks it takes
        bsr     card_room
        cmp.w   d5,d1
        bhs     .fits
        bsr     card_lost
        bsr     card_room
        cmp.w   d5,d1
        blo     .full

.fits:  bsr     card_unlock
        movea.l V_CARD_START(a5),a1
        lea     C_NEW(a6),a3                    ; where the number of the next block goes: for the first one, here
        move.w  C_FIRST(a6),d3
.block: tst.b   C_TABLE(a6,d3.w)
        bne     .next
        move.b  d3,(a3)
        lea     C_TABLE(a6,d3.w),a3
        bsr     card_block
        moveq   #CARD_BLOCK/2-1,d2
        moveq   #0,d0
.byte:  move.b  (a1)+,d0
        move.w  d0,(a0)+
        subq.l  #1,d6
        dbeq    d2,.byte
        beq     .written
.next:  addq.w  #1,d3
        bra     .block
.written:
        move.b  #CARD_LAST,(a3)
        bsr     card_write_tables

        moveq   #0,d0
        tst.w   C_OLD_BLOCKS(a6)
        bne     .first
        move.b  V_CARD_NGH(a5),d0
        move.w  d0,2(a2)
        move.b  V_CARD_NGH+1(a5),d0
        move.w  d0,4(a2)
.first: move.b  C_NEW(a6),d0
        move.w  d0,6(a2)
        move.w  C_OLD_BLOCKS(a6),d5
        bne     .older
        move.w  d4,(a2)
        moveq   #0,d0
        rts
.older: move.w  d5,-(sp)
        bsr     card_written                    ; an entry that still leads to the older save: its blocks stay
        movem.w (sp)+,d5                        ; (the flags stay)
        bne     .done
        move.w  C_OLD(a6),d3
        bra     card_free
.full:  moveq   #CARD_FULL,d0
.done:  rts

; card_room - d1.w = the free blocks in C_TABLE.    uses: d3
card_room:
        moveq   #0,d1
        move.w  C_FIRST(a6),d3
.block: tst.b   C_TABLE(a6,d3.w)
        bne     .taken
        addq.w  #1,d1
.taken: addq.w  #1,d3
        cmp.w   C_BLOCKS(a6),d3
        bne     .block
        rts

; card_lost - in C_TABLE, not on the card: free again, every block of saves that no used entry's chain reaches (§3).    uses: d0-d3, a0-a1
card_lost:
        bsr     card_hold
        move.w  C_FIRST(a6),d3
.block: tst.b   (a1,d3.w)
        bne     .kept
        clr.b   C_TABLE(a6,d3.w)
.kept:  addq.w  #1,d3
        cmp.w   C_BLOCKS(a6),d3
        bne     .block
        rts

; card_hold - a1 = C_HELD, non-zero for each block of saves that the chain of a used entry reaches: the directory as it is on the card now, the chains in
; C_TABLE.    uses: d0-d3, a0
card_hold:
        move.w  d5,-(sp)
        lea     C_HELD(a6),a1
        movea.l a1,a0
        moveq   #256/4-1,d0
.clear: clr.l   (a0)+
        dbra    d0,.clear
        bsr     card_directory
.entry: bsr     card_entry
        cmp.b   #CARD_FREE,d1
        beq     .next
.held:  cmp.w   C_FIRST(a6),d3
        blo     .next
        cmp.w   C_BLOCKS(a6),d3
        bhs     .next
        tst.b   (a1,d3.w)                       ; (it turned round, or met another: the rest is marked)
        bne     .next
        st      (a1,d3.w)
        move.b  C_TABLE(a6,d3.w),d3
        bra     .held
.next:  dbra    d5,.entry
        move.w  (sp)+,d5
        rts

; card_chain - d5.w = how many blocks the save that begins at the block d3.w has: to its last one, or to one that is free or no block of saves.    uses: d0-d1
card_chain:
        moveq   #0,d5
        move.w  d3,d0
.block: cmp.w   C_FIRST(a6),d0
        blo     .end
        cmp.w   C_BLOCKS(a6),d0
        bhs     .end
        move.b  C_TABLE(a6,d0.w),d1
        beq     .end
        addq.w  #1,d5
        cmp.w   C_BLOCKS(a6),d5                 ; (a chain that turns round)
        beq     .end
        move.b  d1,d0
        bra     .block
.end:   rts

; card_free - the d5.w blocks of the save that begins at the block d3.w free again, and both tables written. Its entry is gone, or leads elsewhere: a block
; that another save's chain still reaches, on a card whose directory was damaged, is that one's (§3).    out: d0.b $00    uses: d0-d3, d5, a0-a1
card_free:
        move.w  d3,-(sp)
        bsr     card_hold
        move.w  (sp)+,d3
        moveq   #0,d0
        bra     .count
.block: tst.b   (a1,d3.w)
        bne     .last                           ; (the rest of the chain is that one's too)
        move.b  C_TABLE(a6,d3.w),d0
        beq     .last                           ; (freed already: it turned round)
        clr.b   C_TABLE(a6,d3.w)
        move.b  d0,d3
.count: dbra    d5,.block
.last:  bsr     card_write_tables
        moveq   #0,d0
        rts

; ---------------------------------------------------------------------------
; card_delete - command 4: the entry first, then its blocks. The sub-number counts whole here: $13 is not 3.
; card_delete_entry - the same for the entry a3, whose first block is d3.w.
; ---------------------------------------------------------------------------
card_delete:
        move.b  V_CARD_SUB(a5),d4
        bsr     card_find
        beq     card_not_found
card_delete_entry:
        bsr     card_chain
        bsr     card_unlock
        move.w  #CARD_FREE,(a3)
        bra     card_free

; ---------------------------------------------------------------------------
; card_title - command 5: the used entry number $10FDCC: the first 20 bytes of its save to the game's memory, its game, its sub-number; the number one more.
; card_title_of - the same for CARD_SCREEN's list (spec/features/07 §1): the save d0.w's title at a1. Keeps every register; needs nothing of CARD_AREA,
; which the screen may use. No card in the slot, or no such save: nothing at a1 changes.
; ---------------------------------------------------------------------------
card_title:
        move.w  V_CARD_SIZE(a5),d4
        bsr     card_nth
        beq     card_not_found
        move.w  d2,V_CARD_NGH(a5)
        move.b  d1,V_CARD_SUB(a5)
        clr.b   V_CARD_SUB+1(a5)
        addq.w  #1,V_CARD_SIZE(a5)
        movea.l V_CARD_START(a5),a1
card_copy_title:
        bsr     card_block
        moveq   #CARD_TITLE_SIZE-1,d2
card_copy:
        move.w  (a0)+,d0
        move.b  d0,(a1)+
        dbra    d2,card_copy
        moveq   #0,d0
        rts

card_title_of:
        movem.l d0-d5/a0-a1/a4,-(sp)
        moveq   #STATUS_B_NO_CARD,d1
        and.b   REG_STATUS_B,d1
        bne     .none
        lea     CARD_WINDOW,a4
        move.w  d0,d4
        bsr     card_nth
        beq     .none
        bsr     card_copy_title
.none:  movem.l (sp)+,d0-d5/a0-a1/a4
        rts

; ---------------------------------------------------------------------------
; card_set_name, card_get_name - commands 6 and 7: the player's name, 16 bytes; byte $0F of the header says whether there is one.
; ---------------------------------------------------------------------------
card_set_name:
        bsr     card_unlock
        movea.l V_CARD_START(a5),a1
        lea     2*CARD_NAME_AT(a4),a0
        moveq   #CARD_NAME_SIZE-1,d2
        moveq   #0,d0
.byte:  move.b  (a1)+,d0
        move.w  d0,(a0)+
        dbra    d2,.byte
        move.w  #$FF,2*CARD_NAMED_AT(a4)
        moveq   #0,d0
        rts

card_get_name:
        move.w  2*CARD_NAMED_AT(a4),d0
        tst.b   d0
        beq     card_not_found
        movea.l V_CARD_START(a5),a1
        lea     2*CARD_NAME_AT(a4),a0
        moveq   #CARD_NAME_SIZE-1,d2
        bra     card_copy

; ---------------------------------------------------------------------------
; card_format - command 0 (§6). The first of the card's words goes first and all of them come last: cut short, it leaves an unformatted card.
; ---------------------------------------------------------------------------
card_format:
        bsr     card_unlock
        moveq   #0,d0
        move.w  d0,2*CARD_WORDS_AT(a4)
        lea     (CARD_STEPS-1)*CARD_STEP(a4),a0 ; the size: a mark in each step of 2 KiB, the last step first; a smaller card repeats, and the first
        moveq   #CARD_STEPS-1,d1                ; step's mark covers the others
.mark:  moveq   #CARD_MARK,d0
        add.w   d1,d0
        move.w  d0,(a0)
        lea     -CARD_STEP(a0),a0
        dbra    d1,.mark
        movea.l a4,a0
        moveq   #0,d1                           ; d1 = the steps that keep their own
.step:  move.w  (a0),d0
        sub.b   d1,d0
        cmp.b   #CARD_MARK,d0
        bne     .size
        lea     CARD_STEP(a0),a0
        addq.w  #1,d1
        cmp.w   #CARD_STEPS,d1
        bne     .step
.size:  tst.w   d1
        beq     card_refused                    ; it does not hold what is written

        movea.l a4,a0
        moveq   #0,d0
        moveq   #CARD_NAME_AT-1,d2
.zero:  move.w  d0,(a0)+
        dbra    d2,.zero
        moveq   #' ',d0
        moveq   #CARD_NAME_SIZE-1,d2
.space: move.w  d0,(a0)+
        dbra    d2,.space
        move.b  V_COUNTRY_CODE(a5),d0
        move.w  d0,2*CARD_REGION_AT(a4)
        lsl.w   #4,d1
        move.w  d1,2*$A(a4)
        move.w  d1,d0
        add.w   d0,d0
        bsr     card_layout

        move.w  C_BLOCKS(a6),d2                 ; every entry free,
        subq.w  #1,d2
        lea     CARD_BLOCK(a4),a0
        move.w  #CARD_FREE,d0
.entry: move.w  d0,(a0)
        addq.l  #CARD_ENTRY,a0
        dbra    d2,.entry
        lea     C_TABLE(a6),a0                  ; and every block but the system's
        moveq   #0,d1
.table: moveq   #0,d0
        cmp.w   C_FIRST(a6),d1
        bhs     .set
        moveq   #CARD_SYSTEM,d0
.set:   move.b  d0,(a0)+
        addq.w  #1,d1
        cmp.w   C_TABLE_SIZE(a6),d1
        bne     .table
        bsr     card_write_tables

        lea     2*CARD_WORDS_AT(a4),a0
        lea     card_words(pc),a1
        moveq   #CARD_WORDS-1,d2
        moveq   #0,d0
.word:  move.b  (a1)+,d0
        move.w  d0,(a0)
        addq.l  #4,a0
        dbra    d2,.word
        moveq   #0,d0
        rts

; ---------------------------------------------------------------------------
; card_trouble - CARD_ERROR (§7): $10FDC7 = the answer, whatever it is; then, by the answer and the command, nothing, a message, a format and the command
; again, or the list of the saves. The player may have changed the card meanwhile: nothing is erased on one that the screen did not speak of. The game's
; command is made again first, and its answer is dealt with as if it had just come.
;   in: a5    uses: every register but a5
; card_wants - d0.b = the screen that the answer and the command ask for; 0 and Z set: nothing.    uses: d1, a0
; ---------------------------------------------------------------------------
card_trouble:
        move.b  V_CARD_STATUS(a5),V_CARD_ERROR(a5)
        clr.b   OUR_CARD_SCREEN
.serve: bsr     card_wants
        beq     .done
        cmp.b   #SCREEN_LIST,d0
        beq     .list
        cmp.b   #SCREEN_FORMAT,d0
        bne     card_show

        moveq   #0,d2                           ; d2.b = 0: the card of the question; or an arcade board, which has nobody to answer for it
        cmp.b   #MODE_HOME,V_MVS_FLAG(a5)
        beq     .question
        btst    #CARD_LISTED,OUR_CARD_SCREEN    ; but after a list, this card is another one, of which no screen spoke: it stays as it is
        beq     .again
        bra     .done
.question:
        bsr     card_ask
        bne     .done
.again: move.w  d2,-(sp)
        bsr     card_game_command
        move.w  (sp)+,d2
        tst.b   d2
        bne     .serve
        bsr     card_wants                      ; the same card, and it still asks for a format: that is done
        cmp.b   #SCREEN_FORMAT,d0
        bne     .serve
        moveq   #CARD_FORMAT,d7
        bsr     card_command
        beq     .formatted
        cmp.b   #CARD_NONE,d0                   ; (taken out meanwhile: nothing to say of it)
        beq     .done
        clr.b   V_CARD_COMMAND(a5)
        moveq   #SCREEN_PROTECTED,d0
        bra     card_show
.formatted:
        bsr     card_game_command
        bra     .done

; The list, as long as there is too little room. Nothing on the card to delete, or no card: as if the player had left.
.list:  moveq   #CARD_TITLE,d7
        bsr     card_ready
        bne     .done
        bsr     card_count
        beq     .done
        bset    #CARD_LISTED,OUR_CARD_SCREEN
        lea     card_title_of(pc),a0
        moveq   #SCREEN_LIST,d0
        bsr     card_ask
        bne     .done
        tst.b   d2
        bne     .again
        move.w  d1,d4                           ; that entry, by its place: another may have the same numbers
        moveq   #CARD_DELETE,d7
        bsr     card_ready
        bne     .tried
        bsr     card_nth
        beq     .done
        lea     -CARD_ENTRY(a0),a3
        bsr     card_delete_entry
.tried: bsr     card_game_command
        cmp.b   #CARD_FULL,d0
        beq     .list
.done:  tst.b   V_CARD_STATUS(a5)
        bne     .end
        btst    #CARD_LISTED,OUR_CARD_SCREEN    ; saved, after a list: both answers $00
        beq     .end
        clr.b   V_CARD_ERROR(a5)
.end:   rts

card_wants:
        moveq   #0,d0
        moveq   #0,d1
        move.b  V_CARD_COMMAND(a5),d1
        cmp.w   #CARD_COMMANDS,d1
        bhs     .nothing
        move.b  V_CARD_STATUS(a5),d0
        sub.w   #CARD_UNFORMATTED&$FF,d0
        blo     .nothing
        cmp.w   #(CARD_REFUSED-CARD_UNFORMATTED),d0
        bhi     .nothing
        lsl.w   #3,d0
        add.w   d1,d0
        lea     card_troubles(pc),a0
        move.b  (a0,d0.w),d0
        rts
.nothing:
        moveq   #0,d0
        rts

card_troubles:                                  ; commands 0 to 7
        dc.b    0,0,SCREEN_NO_DATA,SCREEN_FORMAT,0,0,SCREEN_FORMAT,SCREEN_NO_DATA                               ; $81
        dc.b    0,0,0,0,0,0,0,0                                                                                 ; $82
        dc.b    0,0,SCREEN_DAMAGED,SCREEN_FORMAT,0,0,0,0                                                        ; $83
        dc.b    0,0,0,SCREEN_LIST,0,0,0,0                                                                       ; $84
        dc.b    0,0,SCREEN_NO_DATA,SCREEN_PROTECTED,SCREEN_PROTECTED,0,SCREEN_PROTECTED,SCREEN_NO_DATA          ; $85

; ---------------------------------------------------------------------------
; card_ask - the screen d0.b, after which something may be erased: is the card in the slot the one it spoke of?
;   in: d0.b; d1.w and a0 for the list; a5    out: Z clear: no, or the player left. Z set: yes; d1.w the save chosen; d2.b = 0 only when no frame of the
;   screen was without a card and the card's mark is the same; a4    uses: every register but a5
; card_sign - the mark of a card (§7): d2.l = the CRC-32 of its header and its directory (of 32 entries when the header has no size that we know).
;   No card: OUR_CARD_SCREEN says so.    out: a4    uses: d0-d3, d5, a0-a1
; ---------------------------------------------------------------------------
card_ask:
        movem.l d0-d1/a0,-(sp)
        and.b   #1<<CARD_LISTED,OUR_CARD_SCREEN
        bsr     card_sign
        movem.l (sp)+,d0-d1/a0
        move.l  d2,-(sp)
        bsr     card_show
        bne     .no
        move.w  d1,-(sp)
        bsr     card_sign
        move.w  (sp)+,d1
        sub.l   (sp)+,d2
        sne     d2
        moveq   #STATUS_B_NO_CARD,d0
        and.b   OUR_CARD_SCREEN,d0
        or.b    d0,d2
        moveq   #0,d0
        rts
.no:    addq.l  #4,sp                           ; (the flags stay)
        rts

card_sign:
        lea     CARD_WINDOW,a4
        bsr     card_there
        bne     .none
        kick
        bsr     card_directory
        addq.w  #1,d5
        lsl.w   #2,d5
        add.w   #CARD_BLOCK/2-1,d5              ; d5 = its bytes less one
        lea     sum_nibbles(pc),a1
        movea.l a4,a0
        moveq   #-1,d2
.byte:  move.w  (a0)+,d0
        eor.b   d0,d2
        rept    2
        moveq   #$0F,d0
        and.b   d2,d0
        add.w   d0,d0
        add.w   d0,d0
        lsr.l   #4,d2
        move.l  (a1,d0.w),d1
        eor.l   d1,d2
        endr
        dbra    d5,.byte
        rts
.none:  or.b    d2,OUR_CARD_SCREEN
        rts

; ---------------------------------------------------------------------------
; card_coins - what CARD_SCREEN calls once in each of its frames (A2; §7, spec/features/07 §1): the coins as a SYSTEM_INT1 call serves them, the credits and
; COIN_SOUND, and nothing else. The demo end waits for the game's own SYSTEM_IO. And a look at the slot: a frame without a card is remembered.
;   Keeps every register, and SR.
; ---------------------------------------------------------------------------
card_coins:
        move.w  sr,-(sp)
        movem.l d0-d7/a0-a6,-(sp)
        moveq   #STATUS_B_NO_CARD,d0
        and.b   REG_STATUS_B,d0
        or.b    d0,OUR_CARD_SCREEN
        lea     BIOS_VARS_BASE,a5
        bsr     read_coins
        st      OUR_INT1_CALL
        bsr     io_coins
        clr.b   OUR_INT1_CALL
        bra     card_back

; ---------------------------------------------------------------------------
; card_show - the screen d0.b of the menu module, the card locked and the interrupts masked. At its end no button is a press: the controller cells are as
; after a frame served with the buttons held now.
;   in: d0.b; d1.w and a0 for the list; a5    out: Z set when its answer is 1; d1.w the save chosen    uses: every register but a5
; ---------------------------------------------------------------------------
card_show:
        bsr     card_lock
        move.w  sr,-(sp)
        or.w    #$0700,sr
        lea     card_coins(pc),a2
        jsr     CARD_SCREEN
        movem.l d0-d1,-(sp)
        lea     BIOS_VARS_BASE,a5
        bsr     our_look
        clr.b   V_STATCHANGE(a5)
        bsr     mirror_status
        lea     V_P1_CONTROL(a5),a0
        bsr     card_held
        lea     V_P2_CONTROL(a5),a0
        bsr     card_held
card_shown:                                     ; (where the tests look at the cells: the game's interrupt, which has waited, comes with its SR)
        movem.l (sp)+,d0-d1
        move.w  (sp)+,sr
        cmp.b   #1,d0
        rts
card_held:
        move.b  2(a0),1(a0)
        clr.b   3(a0)
        clr.b   4(a0)
        rts
