; hw.inc - the hardware the menu talks to: the menu's own equates (spec/features/01 §2: nothing is shared with the core's files).
; Sources: spec/v0/01 to 04, spec/features/01 to 06, spec/observations/hardware-inputs.md; [W-nnn]: spec/SOURCES.md.
; MIT licence, see ../../LICENSE.

MENU_BASE       equ $C10000             ; this unit: $C10000-$C1FFFF (spec/features/01 §2)
MENU_CODE       equ $C10040             ; the first byte after the menu table

; ----------------------------------------------------------- inputs (read) ----
REG_STATUS_B    equ $380000             ; bit 0 Start P1, active low (observations/hardware-inputs.md). Its bit 7 is the core's to read: see KIND_...

; ---------------------------------- the kind of machine, D2 of MENU_BOOT (spec/v5/80 §1) ----
KIND_ARCADE     equ 0
KIND_HELD       equ 1                   ; an arcade board whose program holds Home: the mode is Home, whatever is saved
KIND_CONSOLE    equ 2                   ; no fix ROM of ours to draw with, no backup RAM: the menu stays shut
AFTER_RESTART   equ 1                   ; d3.b of MENU_BOOT: a game has just restarted the machine by itself (spec/v5/50 §2b)

; ------------------------------------------------- what the game is told (03) ----
REGION_JAPAN    equ 0
REGION_USA      equ 1
REGION_EUROPE   equ 2
MODE_HOME       equ $00
MODE_ARCADE     equ $80
REG_P1CNT       equ $300000             ; bits 0-3 up, down, left, right; 4-7 A, B, C, D; active low
REG_P2CNT       equ $340000             ; the same for player 2
REG_STATUS_A    equ $320001             ; bits 0-1 coins 1 and 2, 2 service, 3-4 coins 3 and 4, active low
REG_DIPSW       equ $300001             ; read: the board's DIP switches, switch 1 = bit 0, active low; any write kicks the watchdog [W-011]
REG_SYSTYPE     equ $300081             ; bit 7: the test switch, active low
START_P1        equ 0                   ; bits of REG_STATUS_B
START_P2        equ 2
P1_UP           equ 0                   ; a bit of REG_P1CNT
DIP_SETTINGS    equ 0                   ; a bit of REG_DIPSW: switch 1, settings mode
TEST_SWITCH     equ 7                   ; a bit of REG_SYSTYPE

; ----------------------------------------------------- the video chip (word access) ----
REG_VRAMADDR    equ $3C0000             ; the address, then the data, then the step added after each write [W-069]
REG_VRAMRW      equ $3C0002
REG_VRAMMOD     equ $3C0004
REG_LSPCMODE    equ $3C0006             ; read: the picture line in bits 15-7 [W-072]
LINE_BOTTOM     equ $1F0<<7             ; the bottom border: lines $1F0-$1FF, then the next frame starts at $0F8
FIX_MAP         equ $7000               ; 40 columns of 32 rows, column by column; a word = palette << 12 | tile [W-016]
FIX_COLUMNS     equ 40
FIX_ROWS        equ 32
FIRST_ROW       equ 2                   ; the rows the picture shows: 2 to 29
LAST_ROW        equ 29
LOGO_ROW        equ FIRST_ROW+1         ; the header: LOGO_ROWS rows (logo.s) from here
PALETTE_RAM     equ $400000             ; palettes of 16 words; the fix layer uses the first 16 [W-074]
BACKDROP        equ $401FFE             ; the colour behind everything [W-074]

; ------------------------------------------------------- the coin lockouts [W-002] ----
REG_RESETCL1    equ $380065             ; a write of any byte: lockout 1 released, the mechanism takes coins
REG_RESETCL2    equ $380067
REG_SETCL1      equ $3800E5             ; and engaged: it gives them back
REG_SETCL2      equ $3800E7

; ------------------------------------------------------- backup RAM [W-002] ----
SAVED_BLOCK     equ $D0F000             ; the menu's block, 4 KiB (spec/features/01 §4; saved.s)
REG_SRAMLOCK    equ $3A000D             ; a write of any byte
REG_SRAMUNLOCK  equ $3A001D

; ------------------------------------------------------- the cartridge's header [W-004] ----
CART_NGH        equ $000108             ; .w the game's number
CART_EYECATCH   equ $000114             ; .b 0 by the system ROM, 1 by the game, 2 none
CART_DIP_TABLES equ $000116             ; three pointers to the settings layouts: Japan, USA, Europe (spec/features/05)
CART_FIXED      equ $000140             ; a layout lies in the fixed program ROM after the header's fields,
CART_FIXED_END  equ $100000
CART_BANKED     equ $200000             ; or in the banked area as mapped at power-on
CART_BANKED_END equ $300000
LAYOUT_NAME     equ 16                  ; a layout starts with the game's name

SYSTEM_RESTART  equ $C00402             ; the public init entry: MENU_BOOT may jump there (spec/features/01 §3)
READ_CALENDAR   equ $C0045C             ; the public entry that reads the clock into CALENDAR; it keeps every register (spec/v3/22 §1)
CALENDAR        equ $10FDD2             ; year, month, day, weekday, hour, minute, second, BCD; zero until a game calls READ_CALENDAR
CALENDAR_SIZE   equ 7
NO_CLOCK        equ $96010101           ; its first four cells when the chip is absent, not set or wrong; the three others are zero

; ------------------------------------------------------ the menu's work RAM ----
; In $100000-$107FFF, zero when MENU_BOOT returns (spec/features/01 §3). Offsets from VARS, kept in A5 while the menu is shown.
VARS            equ $100000
V_FRAMES        equ 0                   ; .l the vertical blanks waited for (D1)
V_BUFFER        equ 4                   ; .l the core's 16-byte buffer
V_PRESSED       equ 10                  ; .w those that act in this frame: a new press, or a direction that repeats
V_KIND          equ 12                  ; .b the kind of machine: KIND_ARCADE or KIND_HELD
V_CART          equ 14                  ; .b 1 with a cartridge
V_REGION        equ 15                  ; .b the region chosen
V_MODE          equ 16                  ; .b the mode chosen; the game is given another when the program holds Home (mode_given)
V_CURSOR        equ 17                  ; .b the line of the main screen the cursor is on
V_COUNT         equ 18                  ; .b the number of lines of the main screen
V_ITEMS         equ 20                  ; the item of each line, MAX_ITEMS bytes
MAX_ITEMS       equ 8
V_ROW           equ 28                  ; .b the line the cursor is on in a screen of the menu
V_LINES         equ 29                  ; .b the settings editor (settings.s): the number of settings it shows
V_TOP           equ 30                  ; .b the row of the first
V_STEP          equ 31                  ; .b the rows from one to the next
V_LAYOUT        equ 32                  ; .l the cartridge's layout
V_VALUES        equ 36                  ; the 16 bytes the game reads, as chosen
V_DEFAULTS      equ 52                  ; the same at their defaults
V_TABLE         equ 68                  ; for each setting shown: .w its place among the 16 bytes, .l the address of its name
MAX_SETTINGS    equ 14                  ; four special ones, ten simple ones
V_HEIGHT        equ 152                 ; .b the rows inside its frame
V_MIDDLE        equ 153                 ; .b the row in the middle of a list
V_LAST          equ 156                 ; .l the test of the inputs (inputs.s): the last one pressed
V_INPUTS        equ 160                 ; the six input registers, 1 = on
V_BEFORE        equ 166                 ; the same in the frame before
V_HOLD          equ 172                 ; .b for each player, how long B has been held; HOLD_STUCK = since before the screen
V_TIMER         equ 172                 ; .w the colours (tests.s): the frames the word « Back » still stays
V_PRESSES       equ 174                 ; .b the presses in a row of the last one
V_ANSWERS       equ 175                 ; .b 1 if the sound CPU answered the last command (sound.s)
V_PAD_1         equ 176                 ; each player's controls (input.s), 6 bytes:
V_PAD_2         equ 182
PAD_HELD        equ 0                   ; .w the buttons held now, 1 = held (the bits P_... below)
PAD_REPEATS     equ 2                   ; .w the directions that repeat: those of the last press, while they are held
PAD_COUNT       equ 4                   ; .w frames before they act again
VARS_SIZE       equ 188                 ; a multiple of 4
; the opening's own (opening.s), after those it shares with the menu; zero again before the menu opens
O_BUDGET        equ VARS_SIZE           ; .l the count of V_FRAMES at which it returns
O_STEP          equ VARS_SIZE+4         ; .l the next step
O_PICTURE       equ VARS_SIZE+8         ; .l the changes to draw in the next vertical blank, 0 = none
O_LEFT          equ VARS_SIZE+12        ; .w the frames left of this step
O_ENDED         equ VARS_SIZE+14        ; .b not 0: the last picture is shown, or about to be
O_FROM_BLANK    equ VARS_SIZE+15        ; .b not 0: O_PICTURE starts from an empty screen
O_COLOURS       equ VARS_SIZE+16        ; .b the colours of the next frame (opening_colours, 1 the first), 0 = those of this one
O_ENTRY         equ VARS_SIZE+17        ; .b the frames a condition of the menu has held
O_SOUND         equ VARS_SIZE+18        ; .b the command to the sound CPU in the next frame (jingle.z80), 0 = the first, 1 = the first given
O_TUNE          equ VARS_SIZE+19        ; .b that first command: which tune
O_DRAWS         equ VARS_SIZE+20        ; 16 bytes: those kept in backup RAM, worked out here (next_draws, saved.s)
O_DRAWN         equ VARS_SIZE+36        ; .b for each draw, the member that came: the opening, the tune, the colours
O_LIT           equ VARS_SIZE+39        ; .b the colours of this frame
O_MOOD          equ VARS_SIZE+40        ; .l the shades of the mood that came
O_FADED         equ VARS_SIZE+44        ; .b the frames shown, up to those of the fade
O_LIGHT         equ VARS_SIZE+45        ; .b the light of the colours made ready last: 0 black, FADE full
O_READY         equ VARS_SIZE+46        ; .b not 0: O_WORDS goes to the palettes in the next vertical blank
O_SHADES        equ VARS_SIZE+48        ; the shades of the mood in that light: .w red, green, blue of each
O_WORDS         equ O_SHADES+6*SHADES   ; the colour words, 16 for each palette
O_SIZE          equ O_WORDS+OPENING_PALETTES*32 ; a multiple of 4

P_UP            equ 0                   ; the bits of PAD_HELD and V_PRESSED: those of REG_P1CNT, then Start
P_DOWN          equ 1
P_LEFT          equ 2
P_RIGHT         equ 3
P_A             equ 4
P_B             equ 5
P_C             equ 6
P_D             equ 7
P_START         equ 8
P_DIRECTIONS    equ $000F
REPEAT_DELAY    equ 20                  ; frames before a held direction repeats, then between two repeats
REPEAT_RATE     equ 6

; ------------------------------------------------------------------ macros ----
kick    macro                           ; the watchdog: a write of any byte [W-011]
        move.b  d0,REG_DIPSW
        endm
