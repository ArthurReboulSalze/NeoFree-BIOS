; logo.s - the menu's header, made by font/make_logo.py: the logo of docs/logo/sun/, drawn for the board. Do not edit: run the tool again.
; MIT licence, see ../../LICENSE.

LOGO_ROWS       equ 5
LOGO_PALETTE    equ 13                      ; its palette
LOGO_PALETTES   equ 1

logo_map:                               ; 40 columns of LOGO_ROWS fix words, column by column
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D201,$D202,$D202,$D203,$D204
        dc.w    $D205,$D206,$D207,$D208,$D209
        dc.w    $D201,$D20A,$D20B,$D20C,$D20D
        dc.w    $D20E,$D20F,$D20F,$D210,$D211
        dc.w    $D212,$D213,$D214,$D215,$D211
        dc.w    $D216,$D217,$D218,$D219,$D21A
        dc.w    $D21B,$D21C,$D21D,$D21E,$D21F
        dc.w    $D220,$D21C,$D21D,$D221,$D222
        dc.w    $D223,$D224,$D225,$D226,$D227
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
        dc.w    $D200,$D200,$D200,$D200,$D200
logo_colours:                           ; LOGO_PALETTES palettes of 16 words: the ground, the steps to white, to the sun, the reflection
        dc.w    $0000,$7001,$0334,$6556,$1888,$6AAB,$0DDD,$7FFF,$2125,$3248,$426C,$138F,$115D,$0000,$0000,$0000
