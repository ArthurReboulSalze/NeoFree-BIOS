; card.s - CARD_SCREEN, the memory card's messages in the middle of a play (spec/features/07). MIT licence, see ../../LICENSE.
;
; The game is stopped and all of its things are in place. So: no byte of its work RAM, a window of the text layer and the colours of one palette, read
; first and put back at the end; and the letters are the cartridge's own, colour 1 on a full colour 2, at the ASCII codes from $20 to $5D.
; The frames and the buttons are those of input.s, with A5 on the system's own memory in place of the menu's; card_frame calls the core once in each.

CARD_VARS       equ $10F300             ; 2,048 bytes of the system's; the menu's variables that input.s uses come first
CARD_VARS_END   equ $10FB00             ; (tests/test_f10_card.py: the highest window fits)
C_WINDOW        equ VARS_SIZE           ; .w the first cell of the window
C_PALETTE       equ VARS_SIZE+2         ; .w its palette, as the upper four bits of a map word
C_STEP          equ VARS_SIZE+4         ; .w the game's step of the video RAM
C_COUNT         equ VARS_SIZE+6         ; .w the list: how many saves
C_CHOSEN        equ VARS_SIZE+8         ; .w the one the mark is on
C_TOP           equ VARS_SIZE+10        ; .w the one on the first line
C_BEFORE        equ VARS_SIZE+12        ; .w the buttons held in the frame before, of either player
C_TITLE_OF      equ VARS_SIZE+16        ; .l the core's routine that gives a title
C_QUIET         equ VARS_SIZE+20        ; .l the frame of the last press
C_EVERY         equ VARS_SIZE+24        ; .l the core's routine to call in every frame
C_TITLE         equ VARS_SIZE+28        ; the title that C_TITLE_OF gives
C_COLOURS       equ VARS_SIZE+48        ; the game's colours 1 to 15 of that palette
C_CELLS         equ VARS_SIZE+78        ; the game's cells of the window, column by column

CARD_W          equ 32                  ; every window is as wide
CARD_X          equ (FIX_COLUMNS-CARD_W)/2
CARD_MOST_H     equ 18                  ; the list's
CARD_COLOURS    equ 15
CARD_DEAF       equ 30                  ; the first frames, in which no button counts
CARD_GOES_ON    equ 1200                ; the frames after which a message goes on by itself,
CARD_LEAVES     equ 3600                ; and those without a button after which the list is left
CARD_LIST       equ 5                   ; the screens, D0: 1 no data, 2 damaged, 3 protected, 4 format?, 5 the list
CARD_QUESTION   equ 4
TITLE_SIZE      equ 20
LIST_LINES      equ 8
LIST_Y          equ 5                   ; in the window
LIST_X          equ 6
LIST_MARK_X     equ 4
LIST_COUNT_X    equ 9
LIST_COUNT_Y    equ 14

; ---------------------------------------------------------------------------
; card_screen - CARD_SCREEN ($C1000C)
;   in:   d0.b  the screen, 1 to 5      d1.w, a0  the list: how many saves, and the routine that gives the title d0.w at a1
;         a2    a routine to call once in every frame: it counts the coins and keeps every register      SR = $2700
;   out:  d0.b  1 yes, or a save was chosen; 0 no, or the player leaves      d1.w  the save chosen      uses: every register
; ---------------------------------------------------------------------------
card_screen:
        moveq   #0,d7
        move.b  d0,d7                           ; d7 = the screen
        beq     .none
        cmp.w   #CARD_LIST,d7
        bhi     .none
        lea     CARD_VARS,a5
        movea.l a5,a1
        moveq   #C_COLOURS/4-1,d0
.clear: clr.l   (a1)+
        dbra    d0,.clear
        move.w  d1,C_COUNT(a5)
        move.l  a0,C_TITLE_OF(a5)
        move.l  a2,C_EVERY(a5)
        bsr     start_buttons
        move.w  d7,d0
        lsl.w   #3,d0
        lea     card_screens-8(pc),a4
        adda.w  d0,a4                           ; a4 = its height and its words
        move.w  (a4)+,d6                        ; d6 = the height
        bsr     open_window
        movea.l 2(a4),a0
        bsr     card_words
        cmp.w   #CARD_LIST,d7
        bne     .shown
        bsr     card_titles
        bsr     card_mark
.shown: clr.l   V_FRAMES(a5)

.frame: bsr     card_frame
        move.w  V_PAD_1+PAD_HELD(a5),d1
        or.w    V_PAD_2+PAD_HELD(a5),d1
        move.w  C_BEFORE(a5),d2
        move.w  d1,C_BEFORE(a5)
        not.w   d2
        and.w   d1,d2                           ; d2 = pressed now
        cmp.l   #CARD_DEAF,V_FRAMES(a5)
        bhi     .hears
        clr.w   V_PAD_1+PAD_REPEATS(a5)         ; a direction held since then does not repeat either
        clr.w   V_PAD_2+PAD_REPEATS(a5)
        bra     .frame
.hears: cmp.w   #CARD_LIST,d7
        beq     .list
        cmp.w   #CARD_QUESTION,d7
        beq     .question
        and.w   #1<<P_A|1<<P_B|1<<P_C|1<<P_D,d0
        bne     .no
        cmp.l   #CARD_GOES_ON,V_FRAMES(a5)
        blo     .frame
        bra     .no

.question:
        btst    #P_B,d0                         ; both at once: no
        bne     .no
        btst    #P_A,d0
        beq     .frame
        bra     .yes

.list:  btst    #P_B,d0
        bne     .no
        btst    #P_A,d0
        bne     .yes
        tst.w   d2
        beq     .quiet
        move.l  V_FRAMES(a5),C_QUIET(a5)
.quiet: move.l  V_FRAMES(a5),d1
        sub.l   C_QUIET(a5),d1
        cmp.l   #CARD_LEAVES,d1
        bhs     .no
        move.w  C_CHOSEN(a5),d1
        btst    #P_UP,d0
        bne     .up
        btst    #P_DOWN,d0
        beq     .frame
        addq.w  #1,d1
        cmp.w   C_COUNT(a5),d1
        bhs     .frame                          ; it stops at both ends
        move.w  d1,C_CHOSEN(a5)
        subq.w  #LIST_LINES-1,d1
        cmp.w   C_TOP(a5),d1
        ble     .marked
        bra     .scroll
.up:    subq.w  #1,d1
        bmi     .frame
        move.w  d1,C_CHOSEN(a5)
        cmp.w   C_TOP(a5),d1
        bhs     .marked
.scroll:
        move.w  d1,C_TOP(a5)
        bsr     card_titles
.marked:
        bsr     card_mark
        bra     .frame

.yes:   moveq   #1,d5
        bra     .close
.no:    moveq   #0,d5
.close: bsr     close_window
        move.w  C_CHOSEN(a5),d1
        move.b  d5,d0
        rts
.none:  moveq   #0,d0
        rts

; card_frame - next_frame, then the core's turn (A2 of spec/features/07 §1): every frame of a screen is waited for here
;   out:  d0.w  the buttons that act in this frame      uses: d1-d2, a2
card_frame:
        bsr     next_frame
        movea.l C_EVERY(a5),a2
        jmp     (a2)

; ---------------------------------------------------------------------------
; open_window - the window's cells and colours kept, then its ground      in: d6.w its height      uses: d0-d5, a0-a3
; The palette is one that no cell around the window shows, the last such one, so that the game's text keeps its colours. A read does not move
; the video RAM's address: it is written for each.
; ---------------------------------------------------------------------------
open_window:
        bsr     card_frame
        lea     REG_VRAMADDR,a1
        move.w  REG_VRAMMOD-REG_VRAMADDR(a1),C_STEP(a5)
        moveq   #FIX_ROWS,d3
        sub.w   d6,d3
        lsr.w   #1,d3                           ; d3 = its first row
        move.w  d3,d0
        add.w   #FIX_MAP+CARD_X*FIX_ROWS,d0
        move.w  d0,C_WINDOW(a5)
        lea     C_CELLS(a5),a0
        moveq   #0,d5                           ; d5 = a bit for each palette seen around it
        moveq   #0,d4                           ; d4 = the column
.column:
        kick
        moveq   #FIRST_ROW,d2                   ; d2 = the row
.cell:  move.w  d4,d0
        lsl.w   #5,d0
        add.w   d2,d0
        add.w   #FIX_MAP,d0
        move.w  d0,(a1)
        move.w  d4,d1
        sub.w   #CARD_X,d1
        cmp.w   #CARD_W,d1
        bhs     .around
        move.w  d2,d1
        sub.w   d3,d1
        cmp.w   d6,d1
        bhs     .around
        move.w  REG_VRAMRW-REG_VRAMADDR(a1),(a0)+
        bra     .next
.around:
        move.w  REG_VRAMRW-REG_VRAMADDR(a1),d0
        rol.w   #4,d0
        and.w   #$000F,d0
        bset    d0,d5
.next:  addq.w  #1,d2
        cmp.w   #LAST_ROW,d2
        bls     .cell
        addq.w  #1,d4
        cmp.w   #FIX_COLUMNS,d4
        blo     .column

        moveq   #CARD_COLOURS,d0                ; the palettes 15 to 1; 15 when none is free
.palette:
        btst    d0,d5
        beq     .free
        subq.w  #1,d0
        bne     .palette
        moveq   #CARD_COLOURS,d0
.free:  move.w  d0,d1
        ror.w   #4,d1
        move.w  d1,C_PALETTE(a5)
        bsr     card_frame                      ; the colours in the vertical blank [W-074]
        bsr     window_colours
        movea.l a0,a2
        moveq   #CARD_COLOURS-1,d1
.keep:  move.w  (a2)+,(a3)+
        dbra    d1,.keep
        lea     card_colours(pc),a2
        move.w  (a2)+,(a0)+                     ; the ink, the ground,
        move.w  (a2)+,(a0)+
        moveq   #CARD_COLOURS-2-1,d1            ; and one for all the others: some games shade their letters
.colour:
        move.w  (a2),(a0)+
        dbra    d1,.colour

        moveq   #' ',d2                         ; the ground: spaces, full tiles of colour 2
        add.w   C_PALETTE(a5),d2
        bsr     down_the_window
.ground:
        kick
        move.w  d0,REG_VRAMADDR-REG_VRAMRW(a1)
        move.w  d6,d3
        subq.w  #1,d3
.space: move.w  d2,(a1)                         ; 18 cycles a cell with the loop
        dbra    d3,.space
        add.w   #FIX_ROWS,d0
        dbra    d1,.ground
        rts

; ---------------------------------------------------------------------------
; close_window - the game's cells, colours and step again, in one vertical blank      in: d6.w the height      uses: d0-d3, a0-a3
; ---------------------------------------------------------------------------
close_window:
        bsr     card_frame
        bsr     window_colours
        moveq   #CARD_COLOURS-1,d1
.colour:
        move.w  (a3)+,(a0)+
        dbra    d1,.colour
        lea     C_CELLS(a5),a0
        bsr     down_the_window
.column:
        kick
        move.w  d0,REG_VRAMADDR-REG_VRAMRW(a1)
        move.w  d6,d3
        subq.w  #1,d3
.cell:  move.w  (a0)+,(a1)                      ; 22 cycles
        dbra    d3,.cell
        add.w   #FIX_ROWS,d0
        dbra    d1,.column
        move.w  C_STEP(a5),REG_VRAMMOD-REG_VRAMRW(a1)
        rts

; window_colours - out: a0 the colours 1 to 15 of the window's palette, a3 where the game's are kept      uses: d0
window_colours:
        move.w  C_PALETTE(a5),d0
        lsr.w   #7,d0                           ; 32 bytes for each
        lea     PALETTE_RAM+2,a0
        adda.w  d0,a0
        lea     C_COLOURS(a5),a3
        rts

; down_the_window - out: d0.w its first cell, d1.w its columns - 1, a1 REG_VRAMRW, which goes down
down_the_window:
        lea     REG_VRAMRW,a1
        move.w  #1,REG_VRAMMOD-REG_VRAMRW(a1)
        move.w  C_WINDOW(a5),d0
        moveq   #CARD_W-1,d1
        rts

; ---------------------------------------------------------------------------
; card_words - several strings: for each a byte x in the window, 0 for the middle, a byte y, the string and its zero; then a byte $FF
;   in:   a0    the list      uses: d0-d2, a0-a1
; ---------------------------------------------------------------------------
card_words:
.next:  moveq   #0,d0
        move.b  (a0)+,d0
        cmp.b   #$FF,d0
        beq     .done
        moveq   #0,d1
        move.b  (a0)+,d1
        tst.w   d0
        bne     .at
        movea.l a0,a1
.length:
        tst.b   (a1)+
        bne     .length
        suba.l  a0,a1                           ; the length + 1
        moveq   #CARD_W+1,d0
        sub.w   a1,d0
        lsr.w   #1,d0
.at:    bsr     card_at
.char:  move.b  (a0)+,d0
        beq     .next
        bsr     card_char
        bra     .char
.done:  rts

; card_at - ready to write to the right from the column d0.w of the window, its row d1.w      out: a1 REG_VRAMRW      uses: d0
card_at:
        lea     REG_VRAMRW,a1
        move.w  #FIX_ROWS,REG_VRAMMOD-REG_VRAMRW(a1)
        lsl.w   #5,d0
        add.w   d1,d0
        add.w   C_WINDOW(a5),d0
        move.w  d0,REG_VRAMADDR-REG_VRAMRW(a1)
        rts

; card_char - the character d0.b in the cartridge's letters: a small letter as a capital; $40 and what is not in $20-$5D as a space:
; there the cartridges have pieces of drawings (Q-066)      uses: d0
card_char:
        cmp.b   #'a',d0
        blo     .capital
        cmp.b   #'z',d0
        bhi     .capital
        sub.b   #'a'-'A',d0
.capital:
        cmp.b   #' ',d0
        blo     .space
        cmp.b   #'@',d0
        beq     .space
        cmp.b   #']',d0
        bls     .put
.space: moveq   #' ',d0
.put:   and.w   #$007F,d0
        add.w   C_PALETTE(a5),d0
        move.w  d0,(a1)
        rts

; ---------------------------------------------------------------------------
; card_titles - the titles of the lines shown, from C_TOP on      uses: d0-d4, a0-a2
; The core's routine reads the card for each: the watchdog is kicked between two. It leaves the buffer alone when the save is gone, the card
; taken out: spaces are put there first.
; ---------------------------------------------------------------------------
card_titles:
        moveq   #0,d4                           ; d4 = the line
.line:  kick
        move.w  C_TOP(a5),d0
        add.w   d4,d0
        cmp.w   C_COUNT(a5),d0
        bhs     .done                           ; fewer saves than lines: the ground stays
        lea     C_TITLE(a5),a1
        moveq   #TITLE_SIZE/4-1,d1
.blank: move.l  #'    ',(a1)+
        dbra    d1,.blank
        lea     C_TITLE(a5),a1
        movea.l C_TITLE_OF(a5),a0
        jsr     (a0)
        moveq   #LIST_X,d0
        moveq   #LIST_Y,d1
        add.w   d4,d1
        bsr     card_at
        lea     C_TITLE(a5),a0
        moveq   #TITLE_SIZE-1,d3
.char:  move.b  (a0)+,d0
        bsr     card_char
        dbra    d3,.char
        addq.w  #1,d4
        cmp.w   #LIST_LINES,d4
        blo     .line
.done:  rts

; ---------------------------------------------------------------------------
; card_mark - the mark beside the chosen line, and which one it is of how many      uses: d0-d4, a0-a1
; ---------------------------------------------------------------------------
card_mark:
        move.w  C_CHOSEN(a5),d4
        sub.w   C_TOP(a5),d4                    ; d4 = its line
        moveq   #LIST_LINES-1,d3
.line:  moveq   #LIST_MARK_X,d0
        moveq   #LIST_Y,d1
        add.w   d3,d1
        bsr     card_at
        moveq   #' ',d0
        cmp.w   d3,d4
        bne     .put
        moveq   #'>',d0
.put:   bsr     card_char
        dbra    d3,.line
        moveq   #LIST_COUNT_X,d0
        moveq   #LIST_COUNT_Y,d1
        bsr     card_at
        lea     word_save(pc),a0
        bsr     .word
        move.w  C_CHOSEN(a5),d3
        addq.w  #1,d3
        bsr     .number
        bsr     .word
        move.w  C_COUNT(a5),d3
        bsr     .number                         ; then the string that covers what a longer line left
.word:  move.b  (a0)+,d0
        beq     .done
        bsr     card_char
        bra     .word
.done:  rts

.number:                                        ; the word d3.w in decimal      uses: d0-d1, d3
        moveq   #0,d1                           ; the digits on the stack, the last first
.digit: moveq   #0,d0
        move.w  d3,d0
        divu    #10,d0
        move.w  d0,d3
        swap    d0
        move.w  d0,-(sp)
        addq.w  #1,d1
        tst.w   d3
        bne     .digit
.next:  move.w  (sp)+,d0
        add.b   #'0',d0
        bsr     card_char
        subq.w  #1,d1
        bne     .next
        rts

card_colours:
        rgb     31,31,31                        ; the ink
        panel                                   ; the ground
        rgb     13,20,29                        ; the others

card_screens:                                   ; for each screen: .w the rows of its window, .w 0, .l its words
        dc.w    10,0
        dc.l    card_no_data
        dc.w    10,0
        dc.l    card_damaged
        dc.w    10,0
        dc.l    card_protected
        dc.w    12,0
        dc.l    card_format
        dc.w    CARD_MOST_H,0
        dc.l    card_list

card_no_data:
        dc.b    0,1,'MEMORY CARD',0
        dc.b    0,3,'NO SAVED GAME WAS FOUND',0
        dc.b    0,5,'ON THIS CARD.',0
        dc.b    0,8,'A: GO ON',0
        dc.b    $FF
card_damaged:
        dc.b    0,1,'MEMORY CARD',0
        dc.b    0,3,'THIS CARD IS DAMAGED:',0
        dc.b    0,5,'ITS SAVES CANNOT BE READ.',0
        dc.b    0,8,'A: GO ON',0
        dc.b    $FF
card_protected:                                 ; locked, or of another make: true of both
        dc.b    0,1,'MEMORY CARD',0
        dc.b    0,3,'THIS CARD CANNOT BE WRITTEN:',0
        dc.b    0,5,'IT IS LOCKED, OR UNKNOWN.',0
        dc.b    0,8,'A: GO ON',0
        dc.b    $FF
card_format:
        dc.b    0,1,'MEMORY CARD',0
        dc.b    0,3,'THIS CARD MUST BE FORMATTED.',0
        dc.b    0,5,'THAT ERASES ALL ITS SAVES.',0
        dc.b    0,8,'FORMAT IT NOW?',0
        dc.b    0,10,'A: YES     B: NO',0
        dc.b    $FF
card_list:
        dc.b    0,1,'THE MEMORY CARD IS FULL.',0
        dc.b    0,3,'DELETE ONE TO SAVE THIS GAME.',0
        dc.b    0,16,'A: DELETE   B: DO NOT SAVE',0
        dc.b    $FF
word_save:
        dc.b    'SAVE ',0
        dc.b    ' OF ',0
        dc.b    '    ',0
        even
