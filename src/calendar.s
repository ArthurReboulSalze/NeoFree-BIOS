; calendar.s - READ_CALENDAR (spec v3/22): the board's clock chip, a uPD4990A taking serial commands [W-020, W-081, D-003]. Our own code.
; MIT licence, see ../LICENSE.

; ---------------------------------------------------------------------------
; read_calendar - $C0045C: the chip's date and time into $10FDD2-$10FDD8, all BCD: year, month, day, weekday (Sunday 0), hour, minute,
; second. « Time read » (3), « register shift » (1), the 48 bits on REG_STATUS_A bit 7 one per clock pulse, the lowest first: seconds, minutes,
; hours, day (8 bits BCD each), weekday (4 bits), month (4 bits, binary: made BCD), year (8 bits BCD); then « register hold » (0). A field that no
; clock can show (a dead chip, one never set): the seven cells are 1 January 1996, a Monday, 00:00:00. A home console has no such chip: the call returns at
; once and writes no cell (spec v5/90 §2). Keeps every register.
; ---------------------------------------------------------------------------
read_calendar:
        cmp.b   #KIND_CONSOLE,OUR_KIND
        beq     no_service
        movem.l d0-d4/a0-a1,-(sp)
        moveq   #RTC_TIME_READ,d0
        bsr     rtc_command
        moveq   #RTC_SHIFT,d0
        bsr     rtc_command
        lea     BIOS_VARS_BASE+V_CALENDAR,a0
        moveq   #8,d1
        bsr     rtc_bits
        move.b  d2,CAL_SECOND(a0)
        moveq   #8,d1
        bsr     rtc_bits
        move.b  d2,CAL_MINUTE(a0)
        moveq   #8,d1
        bsr     rtc_bits
        move.b  d2,CAL_HOUR(a0)
        moveq   #8,d1
        bsr     rtc_bits
        move.b  d2,CAL_DAY(a0)
        moveq   #4,d1
        bsr     rtc_bits
        move.b  d2,CAL_WEEKDAY(a0)
        moveq   #4,d1
        bsr     rtc_bits
        cmp.b   #10,d2                          ; the month: binary 1-12 from the chip, BCD in the cell
        blo     .month
        addq.b  #6,d2
.month: move.b  d2,CAL_MONTH(a0)
        moveq   #8,d1
        bsr     rtc_bits
        move.b  d2,CAL_YEAR(a0)
        moveq   #RTC_HOLD,d0
        bsr     rtc_command
        lea     calendar_limits(pc),a1          ; each cell between its two limits, its low digit 9 at most (the limits hold the high one)
        moveq   #CAL_SIZE-1,d1
.check: move.b  (a0)+,d0
        cmp.b   (a1)+,d0
        blo     .fixed
        cmp.b   (a1)+,d0
        bhi     .fixed
        and.b   #$0F,d0
        cmp.b   #9,d0
        bhi     .fixed
        dbra    d1,.check
        bra     .done
.fixed: lea     BIOS_VARS_BASE+V_CALENDAR,a0
        lea     calendar_fixed(pc),a1
        moveq   #CAL_SIZE-1,d1
.copy:  move.b  (a1)+,(a0)+
        dbra    d1,.copy
.done:  movem.l (sp)+,d0-d4/a0-a1
        rts

; In the order of the cells: year, month, day, weekday, hour, minute, second.
calendar_limits:                                ; the lowest and the highest value of each, BCD
        dc.b    $00,$99,$01,$12,$01,$31,$00,$06,$00,$23,$00,$59,$00,$59
calendar_fixed:
        dc.b    $96,$01,$01,$01,$00,$00,$00
        even

; rtc_command - a 4-bit command to the chip: its bits into DIN, the lowest first, one rising edge of the clock each, then a strobe pulse.
;   in: d0.b the command    uses: d0-d2
rtc_command:
        moveq   #4-1,d1
.bit:   moveq   #1,d2
        and.b   d0,d2                           ; DIN, the clock low
        move.b  d2,REG_RTCCTRL
        or.b    #RTC_CLK,d2
        move.b  d2,REG_RTCCTRL                  ; the rising edge
        lsr.b   #1,d0
        dbra    d1,.bit
        move.b  #RTC_STB,REG_RTCCTRL            ; the strobe pulse
        clr.b   REG_RTCCTRL
        rts

; rtc_bits - d1 bits from the chip, the lowest first: each read on REG_STATUS_A bit 7, then a clock pulse.
;   in: d1 the count    out: d2.b the bits    uses: d1-d3
rtc_bits:
        moveq   #0,d2
        moveq   #0,d3
.bit:   btst    #RTC_DATA_BIT,REG_STATUS_A
        beq     .zero
        bset    d3,d2
.zero:  move.b  #RTC_CLK,REG_RTCCTRL
        clr.b   REG_RTCCTRL
        addq.b  #1,d3
        subq.b  #1,d1
        bne     .bit
        rts
