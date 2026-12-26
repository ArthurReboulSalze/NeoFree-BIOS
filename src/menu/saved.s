; saved.s - what the menu keeps across power cycles: its block of backup RAM, $D0F000-$D0FFFF (spec/features/01 §4). Our own layout.
; MIT licence, see ../../LICENSE.
;
;   +0    8 bytes   the mark: 'NeoFree1' (the last character is the version of this layout)
;   +8    .b        the region: 0 Japan, 1 USA, 2 Europe
;   +9    .b        the mode: $80 arcade, $00 home
;   +10   4 bytes   zero
;   +14   .w        the check of the 14 bytes before it (check_words)
;   +16   16 bytes  the opening's draws (below), with their own check
;   +32             the games' settings (below): each entry has its own check, so that one damage loses one thing
; Zeros, foreign bytes and a cut write all fail the mark or the check: they read as « nothing saved ».

CHOICES_CHECK   equ 14

; ---------------------------------------------------------------------------
; saved_choices - the region and the mode in effect: the player's when they are saved, the defaults otherwise. It writes no memory.
;   out:  d2.b  the region      d3.b  the mode      uses: d0-d1, a0
; When the program holds Home (KIND_HELD) the mode is still the one saved: what the game is given is menu_boot's and mode_given's to say.
; ---------------------------------------------------------------------------
saved_choices:
        lea     SAVED_BLOCK,a0
        cmp.l   #'NeoF',(a0)
        bne     default_choices
        cmp.l   #'ree1',4(a0)
        bne     default_choices
        moveq   #CHOICES_CHECK/2,d1
        bsr     check_words
        cmp.w   (a0),d0
        bne     default_choices
        move.b  9-CHOICES_CHECK(a0),d3
        beq     .mode                           ; home
        cmp.b   #MODE_ARCADE,d3
        bne     default_choices
.mode:  move.b  8-CHOICES_CHECK(a0),d2
        cmp.b   #REGION_EUROPE,d2
        bhi     default_choices
        rts

; ---------------------------------------------------------------------------
; save_choices - keep V_REGION and V_MODE; nothing is written when they are in effect already      uses: d0-d3, a0
; The check is written last: if the power goes in between, the block is damaged and the defaults apply.
; ---------------------------------------------------------------------------
save_choices:
        bsr     saved_choices
        cmp.b   V_REGION(a5),d2
        bne     .write
        cmp.b   V_MODE(a5),d3
        beq     .done
.write: move.b  d0,REG_SRAMUNLOCK
        lea     SAVED_BLOCK,a0
        move.l  #'NeoF',(a0)
        move.l  #'ree1',4(a0)
        move.b  V_REGION(a5),8(a0)
        move.b  V_MODE(a5),9(a0)
        clr.l   10(a0)
        moveq   #CHOICES_CHECK/2,d1
        bsr     check_words
        move.w  d0,(a0)
        move.b  d0,REG_SRAMLOCK
.done:  rts

; ---------------------------------------------------------------------------
; check_words - the check value of d1.w words from a0: a sum turned by one bit at each word, so that the order counts
;   out:  d0.w  the check      a0  after the words      uses: d1
; ---------------------------------------------------------------------------
check_words:
        move.w  #$5A3C,d0                       ; not zero: a block of zeros does not check
        subq.w  #1,d1
.word:  rol.w   #1,d0
        add.w   (a0)+,d0
        dbra    d1,.word
        rts

; =========================================================== the opening's draws ===
; At +16, 16 bytes: what the opening showed and played (spec/features/06 §5). Three draws, each with an order of its own: the opening, the tune, the
; colours. In each, every member comes once before any comes back, and never the same twice in a row. What comes next follows from these bytes and from the
; board's clock, read once; from no counter. With wrong bytes, or none, any member can come first; without a clock too, the first member of each.
DRAWS           equ 3                   ; 0 the opening, 1 the tune, 2 the colours
SAVED_DRAWS     equ SAVED_BLOCK+16
S_SEED          equ 0                   ; .w the last number drawn
S_SEEN          equ 2                   ; .w for each draw: a bit for each member that came in this round
S_LAST          equ 8                   ; .b for each: the member that came last
S_COUNT         equ 11                  ; .b for each: how many the ROM had; another number starts a new round, not with the last one
S_CHECK         equ 14                  ; .w the check of the 14 bytes before it
DRAW_FACTOR     equ 25173               ; S_SEED's next number: x this, + DRAW_STEP. One more than a multiple of 4, and an odd step: all the
DRAW_STEP       equ 13849               ; 65,536 numbers come before one comes back
draw_counts:    dc.b    OPENINGS,TUNES,MOODS
        even

; ---------------------------------------------------------------------------
; next_draws - one more start: the three draws, kept at once      out: O_DRAWN, a byte for each      uses: d0-d7, a0-a3
; Never on a home console: the opening is not shown there.
; ---------------------------------------------------------------------------
next_draws:
        lea     SAVED_DRAWS,a0
        moveq   #S_CHECK/2,d1
        bsr     check_words
        lea     O_DRAWS(a5),a1                  ; the bytes are worked out here, in work RAM; zero until now
        moveq   #0,d6                           ; d6 = 0: nothing is kept, and no clock
        cmp.w   (a0),d0
        bne     .clock
        moveq   #1,d6                           ; 1: the bytes are right
        lea     SAVED_DRAWS,a0
        movea.l a1,a2
        move.l  (a0)+,(a2)+
        move.l  (a0)+,(a2)+
        move.l  (a0)+,(a2)+
        move.l  (a0)+,(a2)+
.clock: bsr     clock_number
        beq     .start
        add.w   d0,S_SEED(a1)
        tst.b   d6
        bne     .start
        moveq   #-1,d6                          ; -1: nothing is kept, but there is a clock
.start: movea.l a1,a2                           ; a2 its S_LAST and S_COUNT, a3 its S_SEEN
        lea     S_SEEN(a1),a3
        moveq   #0,d7                           ; d7 = the draw
.draw:  move.w  S_SEED(a1),d2
        mulu    #DRAW_FACTOR,d2
        add.w   #DRAW_STEP,d2
        move.w  d2,S_SEED(a1)
        moveq   #0,d3
        move.b  draw_counts(pc,d7.w),d3         ; d3 = the members
        moveq   #1,d5
        lsl.w   d3,d5
        subq.w  #1,d5                           ; d5 = a bit for each
        moveq   #0,d4                           ; d4 = the member
        move.w  d5,d0
        tst.b   d6
        bmi     .among                          ; any of them
        beq     .take                           ; the first
        cmp.b   S_COUNT(a2),d3
        bne     .round
        move.w  (a3),d0
        not.w   d0
        and.w   d5,d0                           ; d0 = those that did not come yet
        bne     .among
.round: clr.w   (a3)                            ; a new round, which does not start with the last one
        move.w  d5,d0
        move.b  S_LAST(a2),d1
        bclr    d1,d0
        tst.w   d0
        bne     .among
        moveq   #1,d0                           ; there is only one member
.among: moveq   #0,d1                           ; d1 = how many they are
        move.w  d0,d4
.count: lsr.w   #1,d4
        bcc     .none
        addq.w  #1,d1
.none:  tst.w   d4
        bne     .count
        mulu    d2,d1                           ; the upper half of the product: 0 to that number - 1
        swap    d1
        moveq   #-1,d4
.next:  addq.w  #1,d4
        btst    d4,d0
        beq     .next
        subq.w  #1,d1
        bpl     .next
.take:  move.w  (a3),d0
        bset    d4,d0
        move.w  d0,(a3)+
        move.b  d4,S_LAST(a2)
        move.b  d3,S_COUNT(a2)
        move.b  d4,O_DRAWN-O_DRAWS(a2)
        addq.l  #1,a2
        addq.w  #1,d7
        cmp.w   #DRAWS,d7
        bne     .draw

        movea.l a1,a0
        moveq   #S_CHECK/2,d1
        bsr     check_words
        move.w  d0,(a0)
        lea     SAVED_DRAWS,a0
        move.b  d0,REG_SRAMUNLOCK
        move.l  (a1)+,(a0)+
        move.l  (a1)+,(a0)+
        move.l  (a1)+,(a0)+
        move.w  (a1)+,(a0)+
        move.w  (a1)+,(a0)+                     ; the check last, as above
        move.b  d0,REG_SRAMLOCK
        rts

; ---------------------------------------------------------------------------
; clock_number - the board's clock as a number for the draws (spec/features/06 §5, « The clock in the draw »)
;   out:  d0.w  the number, even: with a clock that stands still, S_SEED still takes its 65,536 values      Z set: there is no clock
;         the cells of READ_CALENDAR zero again, as a game that never calls it sees them      uses: d1-d3, a0
; Each cell is mixed in by a product whose two halves are both kept, then two rounds more: two starts a few seconds apart do not look alike.
; ---------------------------------------------------------------------------
clock_number:
        jsr     READ_CALENDAR
        lea     CALENDAR,a0
        move.l  (a0),d3
        sub.l   #NO_CLOCK,d3
        or.w    4(a0),d3
        or.b    6(a0),d3                        ; d3 = 0: the date that stands for no clock
        moveq   #0,d0
        moveq   #CALENDAR_SIZE+2-1,d2
.round: moveq   #0,d1
        cmp.w   #2,d2
        blo     .mix                            ; the last two: no cell
        move.b  (a0),d1
        clr.b   (a0)+
.mix:   add.w   d0,d1
        mulu    #DRAW_FACTOR,d1
        move.w  d1,d0
        swap    d1
        eor.w   d1,d0
        add.w   #DRAW_STEP,d0
        dbra    d2,.round
        bclr    #0,d0
        tst.l   d3
        rts

; ============================================================ the games' settings ===
; From +32, SAVED_MOST entries of 32 bytes, one for a cartridge and a region (spec/features/05 « Keeping the values »):
;   +0    .w        the game's number (NGH)
;   +2    .w        the check of the first 32 bytes of its layout, so that another game with that number does not match
;   +4    .b        the region      +5  .b  zero
;   +6    .w        the place in the order of saving: the newest has the highest; it stops at $FFFF
;   +8    16 bytes  the values, as the game reads them
;   +24   6 bytes   zero
;   +30   .w        the check of the 30 bytes before it. An entry whose check is wrong is free.
SAVED_GAMES     equ SAVED_BLOCK+32
SAVED_MOST      equ 127
E_NGH           equ 0
E_LAYOUT        equ 2
E_REGION        equ 4
E_ORDER         equ 6
E_VALUES        equ 8
E_CHECK         equ 30
E_SIZE          equ 32

; ---------------------------------------------------------------------------
; load_settings - the values kept for the cartridge in the region d2.b, if there are any that fit its layout. It writes no memory but them.
;   in:   d2.b  the region      a1  where to put the 16 bytes
;   out:  d4.b  1 if they were put there, 0 if nothing was written      uses: d0-d1, d3, d5-d6, a0, a2-a4
; Only with a cartridge, never on a home console.
; ---------------------------------------------------------------------------
load_settings:
        moveq   #0,d4
        bsr     layout_of
        beq     .out
        bsr     find_entry
        beq     .out
        bsr     values_fit
        bne     .out                            ; the defaults
        movem.l E_VALUES(a2),d0/d3-d5
        movem.l d0/d3-d5,(a1)
        moveq   #1,d4
.out:   rts

; ---------------------------------------------------------------------------
; layout_check - out: d3.w the check of the layout a0, read byte by byte (it may start at an odd address)      uses: d0-d1, a2
; ---------------------------------------------------------------------------
layout_check:
        movea.l a0,a2
        move.w  #$5A3C,d3
        moveq   #0,d0
        moveq   #32-1,d1
.byte:  rol.w   #1,d3
        move.b  (a2)+,d0
        add.w   d0,d3
        dbra    d1,.byte
        rts

; ---------------------------------------------------------------------------
; find_entry - the entry of the cartridge whose layout is a0, in the region d2.b
;   out:  Z clear and a2 = the entry; Z set if there is none      d3.w  the layout's check      uses: d0-d1, d5
; ---------------------------------------------------------------------------
find_entry:
        bsr     layout_check
        lea     SAVED_GAMES,a2
        moveq   #SAVED_MOST-1,d5
.entry: move.w  CART_NGH,d0
        cmp.w   E_NGH(a2),d0
        bne     .next
        cmp.w   E_LAYOUT(a2),d3
        bne     .next
        cmp.b   E_REGION(a2),d2
        bne     .next
        bsr     entry_good
        beq     .found
.next:  lea     E_SIZE(a2),a2
        dbra    d5,.entry
        moveq   #0,d0
        rts
.found: moveq   #1,d0
        rts

entry_good:                                     ; out: Z set if the check of the entry a2 is right      uses: d0-d1
        move.l  a0,-(sp)
        movea.l a2,a0
        moveq   #E_CHECK/2,d1
        bsr     check_words
        cmp.w   (a0),d0
        movea.l (sp)+,a0                        ; keeps the flags
        rts

; ---------------------------------------------------------------------------
; values_fit - can the game of the layout a0 be given the values of the entry a2? Each one is the layout's default, or in its range.
;   out:  Z set if yes      uses: d0-d1, d3, d6, a3-a4
; ---------------------------------------------------------------------------
values_fit:
        lea     LAYOUT_VALUES(a0),a3
        lea     E_VALUES(a2),a4
        moveq   #0,d6                           ; the place among the 16 bytes
.value: move.b  (a3)+,d3
        move.b  (a4)+,d0
        cmp.w   #SIMPLE,d6
        bhs     .simple
        cmp.b   d3,d0
        beq     .good
        cmp.b   #UNUSED,d3
        beq     .bad                            ; unused in the layout: it must stay so
        cmp.w   #COUNT_2,d6
        beq     .count_2
        cmp.w   #COUNT_1,d6
        beq     .count_1
        moveq   #MOST_MINUTES,d1                ; a time: minutes at the even places
        btst    #0,d6
        beq     .bcd
        moveq   #MOST_SECONDS,d1
.bcd:   cmp.b   d1,d0
        bhi     .bad
        and.b   #$0F,d0
        cmp.b   #9,d0
        bhi     .bad
        bra     .good
.count_1:
        tst.b   d0
        beq     .bad
        cmp.b   #99,d0
        bhi     .bad
        bra     .good
.count_2:
        cmp.b   #100,d0
        bhi     .bad
        bra     .good
.simple:
        moveq   #$0F,d1
        and.b   d3,d1                           ; its number of choices
        lsr.b   #4,d3
        cmp.b   d3,d0
        beq     .good
        cmp.b   d1,d0
        bhs     .bad
.good:  addq.w  #1,d6
        cmp.w   #16,d6
        bne     .value
        rts                                     ; Z set
.bad:   moveq   #1,d0
        rts

; ---------------------------------------------------------------------------
; save_settings - keep V_VALUES for the cartridge in the region chosen. The defaults are not kept: an entry that would hold them is freed.
; Nothing is written when nothing changed.      uses: d0-d7, a0-a4
; ---------------------------------------------------------------------------
save_settings:
        movea.l V_LAYOUT(a5),a0
        move.b  V_REGION(a5),d2
        bsr     find_entry
        beq     .new
        lea     E_VALUES(a2),a3
        lea     V_VALUES(a5),a4
        bsr     same_values
        beq     .done                           ; kept already
        bsr     .defaults
        bne     .change
        move.b  d0,REG_SRAMUNLOCK               ; the defaults again: the entry is free
        moveq   #E_SIZE/4-1,d0
.free:  clr.l   (a2)+
        dbra    d0,.free
        move.b  d0,REG_SRAMLOCK
.done:  rts
.defaults:
        lea     V_VALUES(a5),a3
        lea     V_DEFAULTS(a5),a4
        bra     same_values

.new:   bsr     .defaults
        beq     .done
        suba.l  a2,a2
.change:
        bsr     choose_entry
        move.b  d0,REG_SRAMUNLOCK
        move.w  CART_NGH,E_NGH(a2)
        move.w  d3,E_LAYOUT(a2)
        move.b  d2,E_REGION(a2)
        clr.b   E_REGION+1(a2)
        move.w  d4,E_ORDER(a2)
        lea     V_VALUES(a5),a3
        move.l  (a3)+,E_VALUES(a2)
        move.l  (a3)+,E_VALUES+4(a2)
        move.l  (a3)+,E_VALUES+8(a2)
        move.l  (a3)+,E_VALUES+12(a2)
        clr.l   E_VALUES+16(a2)
        clr.w   E_VALUES+20(a2)
        movea.l a2,a0
        moveq   #E_CHECK/2,d1
        bsr     check_words
        move.w  d0,(a0)                         ; last: a cut write leaves a free entry
        move.b  d0,REG_SRAMLOCK
        rts

same_values:                                    ; are the 16 bytes at a3 and a4 the same?      out: Z set if yes      uses: d1, a3-a4
        moveq   #16-1,d1
.byte:  cmpm.b  (a3)+,(a4)+
        dbne    d1,.byte
        rts

; ---------------------------------------------------------------------------
; choose_entry - where to write, and its place in the order
;   in:   a2    the game's own entry, or 0: then a free one, or if there is none the one saved longest ago
;   out:  a2    the entry      d4.w  one more than the newest      uses: d0-d1, d5-d7, a3-a4 (keeps d2-d3)
; ---------------------------------------------------------------------------
choose_entry:
        movea.l a2,a4                           ; a4 = the game's own, or 0
        lea     SAVED_GAMES,a2
        suba.l  a3,a3                           ; a3 = the oldest so far, d6 = its order
        moveq   #0,d4
        moveq   #0,d6
        moveq   #SAVED_MOST-1,d5
.entry: bsr     entry_good
        beq     .good
        move.l  a4,d0
        bne     .next
        movea.l a2,a4                           ; the first free one
        bra     .next
.good:  move.w  E_ORDER(a2),d0
        cmp.w   d4,d0
        bls     .oldest
        move.w  d0,d4
.oldest:
        move.l  a3,d7
        beq     .take
        cmp.w   d6,d0
        bhs     .next
.take:  movea.l a2,a3
        move.w  d0,d6
.next:  lea     E_SIZE(a2),a2
        dbra    d5,.entry
        movea.l a4,a2
        move.l  a4,d0
        bne     .order
        movea.l a3,a2
.order: addq.w  #1,d4
        bcc     .done
        moveq   #-1,d4                          ; $FFFF is the last
.done:  rts

; ---------------------------------------------------------------------------
; count_entries - out: d4.w how many settings are kept, one for a game and a region      uses: d0-d1, d5, a2
; ---------------------------------------------------------------------------
count_entries:
        lea     SAVED_GAMES,a2
        moveq   #0,d4
        moveq   #SAVED_MOST-1,d5
.entry: bsr     entry_good
        bne     .next
        addq.w  #1,d4
.next:  lea     E_SIZE(a2),a2
        dbra    d5,.entry
        rts

; ---------------------------------------------------------------------------
; forget_all - the whole block zero, and the defaults in effect      uses: d0-d3, a0
; ---------------------------------------------------------------------------
forget_all:
        lea     SAVED_BLOCK,a0
        move.w  #$1000/4-1,d1
        move.b  d0,REG_SRAMUNLOCK
.clear: clr.l   (a0)+
        kick
        dbra    d1,.clear
        move.b  d0,REG_SRAMLOCK
        bsr     default_choices
        move.b  d2,V_REGION(a5)
        move.b  d3,V_MODE(a5)
        rts
