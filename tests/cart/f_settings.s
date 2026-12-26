; f_settings.s - a test cartridge for the settings editor (spec/features/05): a layout for each region, in our own words. At request 0 it
; returns; at request 2 it stays. MIT licence, see ../../LICENSE.
; OTHER_LAYOUT: another game with the same number. ODD_LAYOUT: the layouts start at odd addresses. EMPTY_LAYOUT: a layout with no setting.
; FULL_LAYOUT: fourteen settings, the most a layout holds. NO_EUROPE, NO_USA: no layout for that region. LOW_LAYOUT: Japan's right
; after the header, the USA's at the lowest address there is, Europe's two bytes below it.

SYSTEM_RETURN   equ $C00444
REG_DIPSW       equ $300001

        org     $000000
        dc.l    $0010F300,$00C00402             ; SSP, PC
        rept    30                              ; every other vector returns at once
        dc.l    ignore
        endr

        org     $000100
        dc.b    'NEO-GEO',0
        dc.w    $FA05                           ; the NGH number, our own value

        org     $000114
        dc.b    1

        org     $000116
        ifdef   OTHER_LAYOUT
        dc.l    layout_other,layout_other,layout_other
        else
        ifdef   EMPTY_LAYOUT
        dc.l    layout_empty,layout_empty,layout_empty
        else
        ifdef   FULL_LAYOUT
        dc.l    layout_full,layout_full,layout_full
        else
        ifdef   LOW_LAYOUT
        dc.l    layout_low,layout_lowest,layout_lowest-2
        else
        dc.l    layout_japan
        ifdef   NO_USA
        dc.l    0
        else
        dc.l    layout_usa
        endif
        ifdef   NO_EUROPE
        dc.l    0
        else
        dc.l    layout_europe
        endif
        endif
        endif
        endif
        endif

        org     $000122
        jmp     user                            ; USER
        rept    3                               ; PLAYER_START, DEMO_END, COIN_SOUND
        rts
        dcb.b   4,0
        endr

        org     $000140
layout_lowest:                                  ; the lowest place a layout may have: a name and no setting
        dc.b    'JUST ABOVE      '
        dc.b    $FF,$FF,$FF,$FF,$FF,$FF
        dcb.b   10,0

        org     $000186
layout_low:                                     ; right after the header, as many games have it (spec/v2/00, Q-008)
        dc.b    'NEAR HARBOUR    '
        dc.b    $FF,$FF,$FF,$FF,$03,$FF
        dc.b    $12,0,0,0,0,0,0,0,0,0
        dc.b    'LIVES       ','MUSIC       ','OFF         ','ON          '

        org     $000200
user:   tst.b   d0
        bne.s   .stay
        jmp     SYSTEM_RETURN
.stay:  move.b  d0,REG_DIPSW
        bra.s   .stay
ignore: rte

        org     $001000
        ifdef   ODD_LAYOUT
        dc.b    0
        endif
layout_europe:                                  ; a time, the second count; ten simple settings: 15 choices, one, none (a page break)
        dc.b    'PIXEL HARBOUR 2 '
        dc.b    $01,$30,$FF,$FF,$FF,$64
        dc.b    $12,$4F,$01,$24,$02,$13,$00,$02,$15,$05
        dc.b    'BOAT TIME   ','CONTINUES   ','MUSIC       ','OFF         ','ON          '
        dc.b    'TIDE        ','LEVEL 1     ','LEVEL 2     ','LEVEL 3     ','LEVEL 4     '
        dc.b    'LEVEL 5     ','LEVEL 6     ','LEVEL 7     ','LEVEL 8     ','LEVEL 9     '
        dc.b    'LEVEL 10    ','LEVEL 11    ','LEVEL 12    ','LEVEL 13    ','LEVEL 14    '
        dc.b    'LEVEL 15    ','HARBOUR     ','NORTH QUAY  ','GULLS       ','NONE        '
        dc.b    'FEW         ','SOME        ','MANY        ','FOG         ','NO          '
        dc.b    'YES         ','NETS        ','SMALL       ','MEDIUM      ','LARGE       '
        dc.b    'NEXT PAGE   ','LAMPS       ','OFF         ','ON          ','CREW        '
        dc.b    '1           ','2           ','3           ','4           ','5           '
        dc.b    'LANGUAGE    ','ENGLISH     ','FRENCH      ','GERMAN      ','SPANISH     '
        dc.b    'ITALIAN     '
layout_usa:                                     ; the four special settings and one simple
        dc.b    'PIXEL HARBOR 2  '
        dc.b    $00,$00,$29,$59,$63,$00
        dc.b    $02,0,0,0,0,0,0,0,0,0
        dc.b    'BOAT TIME   ','BONUS TIME  ','LIVES       ','CONTINUES   ','MUSIC       '
        dc.b    'OFF         ','ON          '
layout_japan:                                   ; bytes our font does not have in the names
        dc.b    'PIXEL ',$B1,$C2,$D3,'       '
        dc.b    $FF,$FF,$FF,$FF,$03,$FF
        dc.b    $02,0,0,0,0,0,0,0,0,0
        dc.b    $0A,$B4,$B5,$B6,'        '
        dc.b    $B7,$B8,'          '
        dc.b    'OFF         ',$B9,$BA,$BB,$BC,'        '
layout_other:
        dc.b    'QUIET HARBOUR   '
        dc.b    $FF,$FF,$FF,$FF,$05,$FF
        dc.b    $12,$02,0,0,0,0,0,0,0,0
        dc.b    'LIVES       ','MUSIC       ','OFF         ','ON          ','FOG         '
        dc.b    'NO          ','YES         '
layout_empty:
        dc.b    'NOTHING TO SET  '
        dc.b    $FF,$FF,$FF,$FF,$FF,$FF
        dcb.b   10,0
layout_full:
        dc.b    'FULL HARBOUR    '
        dc.b    $01,$30,$02,$15,$03,$64
        dcb.b   10,$02
        dc.b    'BOAT TIME   ','BONUS TIME  ','LIVES       ','CONTINUES   '
        dc.b    'BUOY A      ','OFF         ','ON          '
        dc.b    'BUOY B      ','OFF         ','ON          '
        dc.b    'BUOY C      ','OFF         ','ON          '
        dc.b    'BUOY D      ','OFF         ','ON          '
        dc.b    'BUOY E      ','OFF         ','ON          '
        dc.b    'BUOY F      ','OFF         ','ON          '
        dc.b    'BUOY G      ','OFF         ','ON          '
        dc.b    'BUOY H      ','OFF         ','ON          '
        dc.b    'BUOY I      ','OFF         ','ON          '
        dc.b    'BUOY J      ','OFF         ','ON          '
