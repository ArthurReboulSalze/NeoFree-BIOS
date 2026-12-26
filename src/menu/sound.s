; sound.s - the sound test (spec/features/04, « Sound »): tones of the sound chip, and does the sound CPU answer? The tones are made by the
; Z80 (sound.z80); this side sends a command to REG_SOUND and reads the reply there: the command with bit 7 set [W-024; spec/features/01 §5].
; MIT licence, see ../../LICENSE.
;
; Rows: 9 the title    11-21 the tones, one row in two    23-26 the sound CPU and the tone    28 the buttons

REG_SOUND       equ $320000             ; .b write: a command to the Z80; read: its last reply [W-024]
SOUND_SILENCE   equ $20
SOUND_ASK       equ $3F                 ; no tone: answered like the others, and nothing else
SOUND_MIDDLE    equ 17
SOUND_Y         equ 23
SOUND_X         equ LABEL_X+11

; ---------------------------------------------------------------------------
; sound_screen - a test      uses: every register but A5
; ---------------------------------------------------------------------------
sound_screen:
        bsr     start_page
        move.b  V_CURSOR(a5),-(sp)
        clr.b   V_CURSOR(a5)
        lea     V_ITEMS(a5),a0
        moveq   #ITEM_TONES_FIRST,d0
.item:  move.b  d0,(a0)+
        addq.b  #1,d0
        cmp.b   #ITEM_TONES_LAST,d0
        bls     .item
        move.b  #ITEM_TONES_LAST-ITEM_TONES_FIRST+1,V_COUNT(a5)
        move.b  #SOUND_MIDDLE,V_MIDDLE(a5)
        bsr     draw_lines
        lea     help_sound(pc),a0
        bsr     draw_help
        moveq   #INFO_X,d0
        moveq   #SOUND_Y,d1
        moveq   #INFO_W,d2
        moveq   #4,d3
        move.w  #PAL_FRAME|TILE_FRAME,d4
        move.w  #PAL_FRAME|TILE_PAPER+' ',d5
        bsr     box
        lea     sound_words(pc),a0
        bsr     text_list

.stop:  bsr     silence                         ; also the first question to the sound CPU
.nothing:
        lea     word_no_tone(pc),a0
        bra     .show
.play:  bsr     silence                         ; between two tones: the reply to each command differs from the one before it
        bne     .nothing
        moveq   #SOUND_SILENCE+1,d0
        add.b   V_CURSOR(a5),d0
        bsr     send_sound
        bne     .nothing
        bsr     item_at_cursor
        movea.l (a0),a0
.show:  moveq   #SOUND_Y+2,d1                   ; the tone
        move.w  #PAL_PANEL,d2
        bsr     .value
        lea     word_answers(pc),a0             ; the sound CPU
        move.w  #PAL_PANEL,d2
        tst.b   V_ANSWERS(a5)
        bne     .answer
        lea     word_no_answer(pc),a0
        move.w  #PAL_PLATE,d2
.answer:
        moveq   #SOUND_Y+1,d1
        bsr     .value

.frame: bsr     list_frame
        btst    #P_B,d0
        bne     .back
        btst    #P_C,d0
        bne     .stop
        and.w   #1<<P_A|1<<P_START,d0
        beq     .frame
        bra     .play
.back:  bsr     silence
        move.b  (sp)+,V_CURSOR(a5)
        moveq   #0,d0
        rts
.value: movem.l d1-d2/a0,-(sp)                  ; the words a0 on the row d1, over what was there up to the frame
        moveq   #SOUND_X,d0
        lea     word_field(pc),a0
        bsr     text
        movem.l (sp)+,d1-d2/a0
        moveq   #SOUND_X,d0
        bra     text

; silence - every channel off      send_sound - the command d0.b to the Z80, and its reply waited for
;   out:  Z set if it answered; V_ANSWERS = 1, or 0 if it did not      uses: d0-d1
; The last reply stays in the register: silence asks another question first, so that an old reply to $20 is not taken for a new one. With no answer
; to that question it sends $20 all the same, and does not look at the register again.
silence:
        moveq   #SOUND_ASK,d0
        bsr     send_sound
        beq     .answers
        move.b  #SOUND_SILENCE,REG_SOUND
        moveq   #1,d0
        rts
.answers:
        moveq   #SOUND_SILENCE,d0
send_sound:
        bsr     ask_sound
        seq     d0
        and.b   #1,d0
        move.b  d0,V_ANSWERS(a5)
        eor.b   #1,d0
        rts

; ask_sound - the command d0.b to the Z80, and its reply waited for within the frame: it takes a millisecond at most (01 §5), and the wait ends
; after two when there is none.      out: Z set if it answered      uses: d0-d1
ask_sound:
        move.b  d0,REG_SOUND
        or.b    #$80,d0
        move.w  #1000-1,d1
.wait:  cmp.b   REG_SOUND,d0
        dbeq    d1,.wait
        rts

sound_words:
        dc.b    LABEL_X,SOUND_Y+1,PAL_LABEL>>12,'Sound CPU',0
        dc.b    LABEL_X,SOUND_Y+2,PAL_LABEL>>12,'Playing',0
        dc.b    $FF
word_field:             dc.b    '                    ',0
word_answers:           dc.b    'answers',0
word_no_answer:         dc.b    'does not answer',0
word_no_tone:           dc.b    'nothing',0
help_sound:
        dc.b    1,(PAL_BUTTONS|TILE_UP_DOWN)>>8,TILE_UP_DOWN&$FF,' Choose',0
        dc.b    12,(PAL_BUTTONS|TILE_A)>>8,TILE_A&$FF,' Play',0
        dc.b    21,(PAL_BUTTONS|TILE_C)>>8,TILE_C&$FF,' Stop',0
        dc.b    33,(PAL_BUTTONS|TILE_B)>>8,TILE_B&$FF,' Back',0
        dc.b    $FF
        even
