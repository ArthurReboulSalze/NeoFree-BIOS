; entry.s - how the menu is entered (spec/features/02 « Entering »). MIT licence, see ../../LICENSE.

ENTRY_FRAMES    equ 8                   ; the frames a condition must hold: a contact that bounces does not open the menu

; ---------------------------------------------------------------------------
; entry_condition - does one of the three conditions hold now?
;   out:  Z clear if yes, d0.b not zero      uses: d0
; Never asked on a home console (menu_boot).
; ---------------------------------------------------------------------------
entry_condition:
        btst    #TEST_SWITCH,REG_SYSTYPE        ; E1: the test switch
        beq     .yes
        btst    #DIP_SETTINGS,REG_DIPSW         ; E2: DIP switch 1
        beq     .yes
        btst    #START_P1,REG_STATUS_B          ; E3: player 1 holds Start and Up
        bne     .no
        btst    #P1_UP,REG_P1CNT
        bne     .no
.yes:   moveq   #1,d0
        rts
.no:    moveq   #0,d0
        rts

; ---------------------------------------------------------------------------
; entry_wanted - the same, confirmed over ENTRY_FRAMES frames. It writes no memory.
;   out:  d0.b  1 to open the menu, 0 if not (Z)      d1.l  the vertical blanks waited for: 0 when no condition held at the call
;   uses: d6
; ---------------------------------------------------------------------------
entry_wanted:
        moveq   #0,d6
.check: bsr     entry_condition
        beq     .out
        cmp.w   #ENTRY_FRAMES,d6
        beq     .out
        bsr     wait_frame
        addq.w  #1,d6
        bra     .check
.out:   move.l  d6,d1
        tst.b   d0
        rts
