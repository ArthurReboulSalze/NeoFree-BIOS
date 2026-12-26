; opening.s - the opening (spec/features/06): one of the project's three animations, in the time the core waits at boot anyway. Nothing a game sees moves.
; What it shows is made by font/make_opening.py (opening_data.s, font/opening.txt). What is heard with it is the sound CPU's (jingle.z80): here only
; the time is given, one command a frame. It writes 16 bytes of the menu's backup RAM: what it showed and played (next_draws, saved.s). MIT licence, see ../../LICENSE.
;
; The data. opening_starts: the steps of each opening. For each step .b its frames, .b its colours (1 the first; 0: the ones before stay), .w its
; picture (the same); a .w 0 ends them. A picture is what changes on the fix map: runs down a column, each .w the address, .b the kind, .b the number of
; cells, then RUN_LITERAL: a word for each; RUN_SAME: one word for all; RUN_COUNTING: the first word, one more each time; a .w 0 ends it.
; The colours are worked out a frame ahead (ready_colours), from two tables. opening_moods: SHADES colours for each mood, .w red, green, blue, 1,024 for a
; step of 31; the first is the ground, behind everything. opening_colours: what is lit, four parts of 6 bytes: .b .b the places of two shades, .w how far
; the part's full colour is from the first to the second, .w how far from the ground to that; $4000 is all the way. A part has seven colours of a palette,
; even steps from the ground to its full colour; the last one of each palette is the shade SHADE_EDGE.

RUN_SAME        equ 1
RUN_COUNTING    equ 2
OPENING_PALETTES equ 2
PART_SIZE       equ 6
PART_COLOURS    equ 7
SEVENTH         equ 65536/PART_COLOURS
TO_ROUND        equ 514                 ; half a step, and 2 for what the cut sums lose on the way
FADE            equ 7                   ; the frames of a fade before the full light, or after it: O_LIGHT, 0 black, FADE full
JINGLE_NEXT     equ $29                 ; the commands of jingle.z80: the next frame, a press, the end, the first frame of the tune 0, 1...
JINGLE_FADE     equ $2A
JINGLE_STOP     equ $2B                 ; to $2F: the end, in five commands
JINGLE_FIRST    equ $30
STARTED         equ 1                   ; O_SOUND after the first frame
        include "tune_count.inc"
ENDING_PRESSES  equ 1<<P_A|1<<P_B|1<<P_C|1<<P_D|1<<P_START

; ---------------------------------------------------------------------------
; opening - play it, then keep its last picture, until the time given is over. A press ends the animation, not the wait (06 §2). When a
; condition of the menu holds for ENTRY_FRAMES frames meanwhile, it gives way to the menu.
;   in:   d1.l  the vertical blanks waited for since the call of MENU_BOOT      d5.l  those left, at least 1
;   out:  d0.b  1 to open the menu (Z clear), 0 when the time is over      d1.l  the vertical blanks waited for, these included
;         the menu's work RAM zero again      uses: d2-d6, a1-a3, a5 (d7 and a0 are kept)
; ---------------------------------------------------------------------------
opening:
        movem.l d7/a0,-(sp)
        lea     VARS,a5                         ; zero since the core's init
        move.l  d1,V_FRAMES(a5)
        add.l   d5,d1
        move.l  d1,O_BUDGET(a5)
        bsr     next_draws
        moveq   #0,d0
        move.b  O_DRAWN+2(a5),d0
        mulu    #6*SHADES,d0
        add.l   #opening_moods,d0
        move.l  d0,O_MOOD(a5)
        moveq   #0,d0
        move.b  O_DRAWN(a5),d0
        lsl.w   #2,d0
        lea     opening_starts,a0
        move.l  0(a0,d0.w),O_STEP(a5)
        st      O_LIGHT(a5)                     ; no light yet: the first colours are made whatever it is
        move.b  O_DRAWN+1(a5),d0
        add.b   #JINGLE_FIRST,d0
        move.b  d0,O_TUNE(a5)
        bsr     start_buttons

.frame: move.l  V_FRAMES(a5),d0
        cmp.l   O_BUDGET(a5),d0
        bhs     .over
        tst.b   O_ENDED(a5)
        bne     .draw
        subq.w  #1,O_LEFT(a5)                   ; the step's frames; at 0 the next step
        bgt     .draw
        movea.l O_STEP(a5),a0
        moveq   #0,d0
        move.b  (a0)+,d0
        beq     .ended
        move.w  d0,O_LEFT(a5)
        move.b  (a0)+,O_COLOURS(a5)
        move.w  (a0)+,d1
        move.l  a0,O_STEP(a5)
        lsl.w   #2,d1
        beq     .draw
        lea     opening_pictures-4,a0
        move.l  0(a0,d1.w),O_PICTURE(a5)
        bra     .draw
.ended: st      O_ENDED(a5)

.draw:  bsr     ready_colours
        bsr     next_frame                      ; the vertical blank starts: the colours first, then the map. A map of about 900 cells
        move.w  d0,d4                           ; fits in it; the last cells of a full one (1,120) are seen a frame late, at the top right
        move.l  V_FRAMES(a5),d0                 ; nothing is drawn nor made ready in the last frame: the core needs it to go on in time
        cmp.l   O_BUDGET(a5),d0
        bhs     .quiet
        move.b  O_SOUND(a5),d0                  ; the music goes on by one frame, with the picture
        beq     .start
        subq.b  #STARTED,d0
        bne     .send
        moveq   #-$80,d0                        ; its first command is given until it is answered: the next ones mean nothing without it
        or.b    O_TUNE(a5),d0
        cmp.b   REG_SOUND,d0
        bne     .start
        moveq   #JINGLE_NEXT,d0
        bra     .next
.send:  addq.b  #STARTED,d0
.next:  move.b  #JINGLE_NEXT,O_SOUND(a5)
        bra     .sound
.start: move.b  #STARTED,O_SOUND(a5)
        move.b  O_TUNE(a5),d0
.sound: move.b  d0,REG_SOUND
        bsr     show_colours
        move.l  O_PICTURE(a5),d0
        beq     .drawn
        clr.l   O_PICTURE(a5)
        movea.l d0,a0
        tst.b   O_FROM_BLANK(a5)
        beq     .picture
        clr.b   O_FROM_BLANK(a5)
        bsr     clear_picture
.picture:
        bsr     draw_picture
.drawn: and.w   #ENDING_PRESSES,d4
        beq     .entry
        move.b  #JINGLE_FADE,O_SOUND(a5)        ; a press: the music fades, also while the last picture stays
        tst.b   O_ENDED(a5)
        bne     .entry
        st      O_ENDED(a5)                     ; and the last picture comes, in its colours
        st      O_FROM_BLANK(a5)
        move.l  #opening_last,O_PICTURE(a5)
        move.b  #LAST_COLOURS,O_COLOURS(a5)
        bra     .entry
.quiet: bsr     stop_jingle

.entry: addq.b  #1,O_ENTRY(a5)
        bsr     entry_condition
        bne     .held
        clr.b   O_ENTRY(a5)
.held:  cmp.b   #ENTRY_FRAMES,O_ENTRY(a5)
        blo     .frame
        bsr     skip_frame                      ; the menu: an empty screen first
        bsr     clear_picture
        bsr     stop_jingle
        moveq   #1,d2
        bra     .out
.over:  moveq   #0,d2
.out:   move.l  V_FRAMES(a5),d1
        movea.l a5,a0
        move.w  #O_SIZE/4-1,d0
.clear: clr.l   (a0)+
        dbra    d0,.clear
        movem.l (sp)+,d7/a0
        move.b  d2,d0
        rts

; ---------------------------------------------------------------------------
; stop_jingle - every note released at the fastest rate (gone in a few milliseconds), the sound chip's registers emptied, a command for each voice, then the
; « silence » of 01 §5; each reply waited for (06 §3): about four milliseconds. Given up at once if the sound CPU does not answer      uses: d0-d2
; ---------------------------------------------------------------------------
stop_jingle:
        moveq   #JINGLE_STOP,d2
.next:  move.b  d2,d0
        bsr     ask_sound                       ; sound.s
        bne     .done
        addq.b  #1,d2
        cmp.b   #JINGLE_FIRST,d2
        blo     .next
        moveq   #SOUND_SILENCE,d0
        bra     ask_sound
.done:  rts

; ---------------------------------------------------------------------------
; clear_picture - every cell the picture shows blank      uses: d0-d2, a1
; draw_picture - the changes a0 to the fix map      uses: d0-d2, a0-a1
; ---------------------------------------------------------------------------
clear_picture:
        moveq   #FIRST_ROW,d0
        moveq   #LAST_ROW,d1
        bra     clear_rows

draw_picture:
        lea     REG_VRAMRW,a1
        move.w  #1,REG_VRAMMOD-REG_VRAMRW(a1)
.run:   move.w  (a0)+,d0
        beq     .done
        move.w  d0,REG_VRAMADDR-REG_VRAMRW(a1)
        move.b  (a0)+,d0
        moveq   #0,d1
        move.b  (a0)+,d1
        subq.w  #1,d1
        cmp.b   #RUN_SAME,d0
        beq     .same
        bhi     .counting
.literal:
        move.w  (a0)+,(a1)
        dbra    d1,.literal
        bra     .run
.same:  move.w  (a0)+,d2
.again: move.w  d2,(a1)
        dbra    d1,.again
        bra     .run
.counting:
        move.w  (a0)+,d2
.one_more:
        move.w  d2,(a1)
        addq.w  #1,d2
        dbra    d1,.one_more
        bra     .run
.done:  rts

; ---------------------------------------------------------------------------
; show_colours - the colours made ready, if there are; call it in the vertical blank [W-074]      uses: d1, a0-a1
; ---------------------------------------------------------------------------
show_colours:
        tst.b   O_READY(a5)
        beq     .done
        clr.b   O_READY(a5)
        lea     O_WORDS(a5),a0
        move.w  (a0),BACKDROP
        lea     PALETTE_RAM+32*FIRST_PALETTE,a1
        moveq   #OPENING_PALETTES*8-1,d1
.two:   move.l  (a0)+,(a1)+
        dbra    d1,.two
.done:  rts

; ---------------------------------------------------------------------------
; ready_colours - before the vertical blank: the colours of the next frame, if they change, in O_WORDS: up to 1.3 ms, 20 lines of the screen
; The first frames come from black, the last ones the opening may draw in go back to it (06 §5). A press shows the last picture in its full light at once.
; The same sums, bit for bit: rom_colours of font/make_opening.py      uses: d0-d3, a0-a1
; ---------------------------------------------------------------------------
ready_colours:
        moveq   #FADE,d2                        ; d2 = the light, in frames of the fade: the smaller of the two fades
        tst.b   O_ENDED(a5)
        bne     .out
        cmp.b   O_FADED(a5),d2
        beq     .out
        move.b  O_FADED(a5),d2
        addq.b  #1,O_FADED(a5)
.out:   move.l  O_BUDGET(a5),d0                 ; the last frame drawn in is the one before the last: black
        sub.l   V_FRAMES(a5),d0
        subq.l  #2,d0
        blt     .done                           ; nothing more is drawn
        cmp.l   d2,d0
        bge     .light
        move.w  d0,d2
.light: move.b  O_COLOURS(a5),d0
        beq     .same
        clr.b   O_COLOURS(a5)
        move.b  d0,O_LIT(a5)
        bra     .make
.same:  cmp.b   O_LIGHT(a5),d2
        beq     .done
.make:  move.b  d2,O_LIGHT(a5)
        st      O_READY(a5)
        movem.l d4-d7/a2-a4/a6,-(sp)
        add.w   d2,d2
        move.w  .lights(pc,d2.w),d2
        movea.l O_MOOD(a5),a0                   ; the shades in this light
        lea     O_SHADES(a5),a3
        movea.l a3,a1
        moveq   #3*SHADES-1,d1
.dim:   move.w  (a0)+,d0
        mulu    d2,d0
        swap    d0
        move.w  d0,(a1)+
        dbra    d1,.dim

        moveq   #0,d0
        move.b  O_LIT(a5),d0
        subq.w  #1,d0
        mulu    #2*OPENING_PALETTES*PART_SIZE,d0
        lea     opening_colours,a2
        adda.l  d0,a2                           ; a2 = the parts
        lea     O_WORDS(a5),a6                  ; a6 = the words
        moveq   #OPENING_PALETTES-1,d7
.palette:
        movem.w (a3),d3-d5                      ; the colour 0: the ground
        bsr     .word
        bsr     .part
        bsr     .part
        movem.w 6*SHADE_EDGE(a3),d3-d5
        bsr     .word
        dbra    d7,.palette
        movem.l (sp)+,d4-d7/a2-a4/a6
.done:  rts

.lights:
        dc.w    0,$2492,$4925,$6DB7,$9249,$B6DB,$DB6E,$FFFF     ; the sevenths of 65,536

.word:  add.w   #TO_ROUND,d3                    ; the colour d3, d4, d5, rounded, to a word
        add.w   #TO_ROUND,d4
        add.w   #TO_ROUND,d5
.pack:  move.w  d3,d0                           ; bits 14-11 of each are the upper four of its five, bit 10 the lowest
        lsr.w   #3,d0
        and.w   #$0F00,d0
        move.w  d3,d1
        lsl.w   #4,d1
        and.w   #$4000,d1
        or.w    d1,d0
        move.w  d4,d1
        lsr.w   #7,d1
        and.w   #$00F0,d1
        or.w    d1,d0
        move.w  d4,d1
        lsl.w   #3,d1
        and.w   #$2000,d1
        or.w    d1,d0
        move.w  d5,d1
        rol.w   #5,d1
        and.w   #$000F,d1
        or.w    d1,d0
        move.w  d5,d1
        lsl.w   #2,d1
        and.w   #$1000,d1
        or.w    d1,d0
        move.w  d0,(a6)+
        rts

.part:  moveq   #0,d0
        move.b  (a2)+,d0
        lea     0(a3,d0.w),a0                   ; a0, a1 = its two shades
        move.b  (a2)+,d0
        lea     0(a3,d0.w),a1
        move.w  (a2)+,d1                        ; d1 = the way to the second
        move.w  (a2)+,d2                        ; d2 = the way from the ground
        movea.l a3,a4                           ; a4 = the ground
        bsr     .step
        move.w  d3,-(sp)
        bsr     .step
        move.w  d3,-(sp)
        bsr     .step
        movea.w d3,a4                           ; a0, a1, a4 = one of the seven steps of each component
        movea.w (sp)+,a1
        movea.w (sp)+,a0
        movem.w (a3),d3-d5
        add.w   #TO_ROUND,d3
        add.w   #TO_ROUND,d4
        add.w   #TO_ROUND,d5
        moveq   #PART_COLOURS-1,d6
.next:  add.w   a0,d3
        add.w   a1,d4
        add.w   a4,d5
        bsr     .pack
        dbra    d6,.next
        rts

.step:  move.w  (a0)+,d0                        ; a component: d3.w = a seventh of the way from the ground to the full colour
        move.w  (a1)+,d3
        sub.w   d0,d3
        muls    d1,d3
        lsl.l   #2,d3
        swap    d3
        add.w   d0,d3
        sub.w   (a4)+,d3
        muls    d2,d3
        lsl.l   #2,d3
        swap    d3
        muls    #SEVENTH,d3
        swap    d3
        rts
