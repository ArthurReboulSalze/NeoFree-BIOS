; hw.inc - the hardware the system ROM talks to: addresses and constants.
; Sources (spec/SOURCES.md): W-001 memory map, W-002 registers, W-005 interrupts, W-016 fix layer, W-017 sprites, W-069 VRAM, W-074 palettes.
; MIT licence, see ../LICENSE.

; ------------------------------------------- what a program reads of us ----
ROM_VERSION     equ 3               ; the mark at $C00600 (spec v5/80 §5): one more in each ROM delivered
ROM_SUPPORTS    equ 1               ; bit 0: the program that runs the ROM may hold Home; the others 0 until a page gives them a meaning

; ---------------------------------------------------------------- memory ----
WORK_RAM        equ $100000         ; $100000-$10FFFF, 64 KiB [W-001]
WORK_RAM_SIZE   equ $10000
STACK_TOP       equ $10F300         ; initial SSP; the system's RAM starts here [W-007, W-008]
SYSTEM_ROM      equ $C00000         ; this image [W-001]
PALETTE_RAM     equ $400000         ; one bank: 256 palettes of 16 colours [W-068, W-074]
PALETTE_WORDS   equ 4096

; ----------------------------------------------------- I/O (byte access) ----
REG_P1CNT       equ $300000         ; read, active low: bits 0-3 Up, Down, Left, Right, 4-7 A, B, C, D of player 1 [W-002, W-013, hardware-inputs.md]
REG_P2CNT       equ $340000         ; the same for player 2 [W-002, W-013]
REG_DIPSW       equ $300001         ; write: kicks the watchdog [W-002, W-011]
REG_SOUND       equ $320000         ; write: a command to the Z80; read: its last reply [W-002, W-024]
REG_STATUS_A    equ $320001         ; read, active low: bit 0 = coin 1, bit 1 = coin 2, bit 2 = the service button [W-002, spec v5/60 §2]
STATUS_A_COINS_3_4 equ %11000   ; bits 3 and 4 = coin 3 and coin 4: 1 on an arcade board; asked in init only (find_kind, spec v5/80 §2)
REG_STATUS_B    equ $380000         ; read, active low: bit 0 = start 1, bit 1 = select 1, bit 2 = start 2, bit 3 = select 2
STATUS_B_NO_CARD equ %110000        ; bits 4 and 5: both 0 when a memory card is in the slot
STATUS_B_PROTECTED equ 6            ; 1: that card is write-protected
STATUS_B_SELECTS equ %1010          ; (Select: read in Home mode only, spec v5/70 §5)
STATUS_B_ARCADE equ 7               ; REG_STATUS_B bit 7: 1 on an arcade board, 0 on a home console, or when the program that runs the ROM holds Home [W-002];
                                    ; asked once, in init (find_kind): every rule asks OUR_KIND (spec v5/80 §3)
REG_CONSOLE_OUT equ $380001         ; write: on a home console, $00 once in init (spec v5/90 §2)
REG_CARD_BANK   equ $380011         ; write: the memory card's bank [W-002]
REG_BALL_SELECT equ $380001         ; write: on the board with a trackball, bit 0 chooses the counter read at REG_P1CNT, 0 X, 1 Y (spec v5/30 §5)
REG_RTCCTRL     equ $380051         ; write: the clock chip's DIN (bit 0), clock (bit 1), strobe (bit 2) [W-002, spec v3/22]
RTC_CLK         equ $02
RTC_STB         equ $04
RTC_DATA_BIT    equ 7               ; REG_STATUS_A bit 7: the chip's data out [W-002]
RTC_HOLD        equ 0               ; the chip's serial commands [D-003, spec v3/22]
RTC_SHIFT       equ 1
RTC_TIME_READ   equ 3
REG_RESETCL1    equ $380065         ; any write: coin lockout 1 released (the coin is accepted) [W-002]
REG_RESETCL2    equ $380067         ; the same for coin 2
REG_SETCL1      equ $3800E5         ; any write: coin lockout 1 engaged (the mechanism gives the coin back) [W-002]
REG_SETCL2      equ $3800E7         ; the same for coin 2

; ------------------------------------- system latches (odd byte, write only) ----
; The data written does not matter; address bit 4 is the value latched [W-002].
REG_NOSHADOW    equ $3A0001         ; normal video output
REG_SHADOW      equ $3A0011
REG_SWPBIOS     equ $3A0003         ; vectors 0-31 from the system ROM [W-078]
REG_SWPROM      equ $3A0013         ; vectors 0-31 from the cartridge
REG_BRDFIX      equ $3A000B         ; fix tiles and Z80 ROM from the board
REG_CRTFIX      equ $3A001B         ; fix tiles and Z80 ROM from the cartridge
REG_CRDLOCK1    equ $3A0015         ; memory card writes disabled
REG_CRDLOCK2    equ $3A0007
REG_CRDUNLOCK1  equ $3A0005         ; both: memory card writes enabled
REG_CRDUNLOCK2  equ $3A0017
REG_CRDNORMAL   equ $3A0019         ; the memory card's own memory, not its « register select »
REG_SRAMLOCK    equ $3A000D         ; backup RAM write-protected
REG_SRAMUNLOCK  equ $3A001D
REG_PALBANK0    equ $3A000F
REG_PALBANK1    equ $3A001F         ; the write that selects the palette bank everywhere (spec v1/00)

; ------------------------------------------------ video chip (word access) ----
REG_VRAMADDR    equ $3C0000         ; VRAM word address
REG_VRAMRW      equ $3C0002         ; VRAM data; the modulo is added after each write
REG_VRAMMOD     equ $3C0004         ; signed modulo
REG_LSPCMODE    equ $3C0006         ; write: timer interrupt and auto-animation control; read: line counter in bits 15-7 [W-072]
LSPCMODE_V1     equ $4000           ; the value written at init and at every cartridge entry (spec v1/00)
LINE_BOTTOM     equ $1F0<<7         ; a read at or above this is in the bottom border: lines $1F0-$1FF [W-072]
REG_IRQACK      equ $3C000C         ; write 1s to acknowledge: bit 2 VBlank, bit 1 timer, bit 0 post-reset [W-005]
IRQACK_ALL      equ $0007
IRQACK_VBLANK   equ $0004
IRQACK_TIMER    equ $0002

; ---------------------------------------------------------------- VRAM ----
VRAM_SCB2       equ $8000           ; shrink         } the upper zone: the sprite
VRAM_SCB3       equ $8200           ; Y, sticky, size } attribute tables, 512 words
VRAM_SCB4       equ $8400           ; X               } each [W-017]
VRAM_SCB_WORDS  equ $600            ; SCB2 to SCB4
FIX_MAP         equ $7000           ; 40 columns of 32 rows; entry = palette << 12 | tile [W-016]
FIX_COLUMNS     equ 40
FIX_ROWS        equ 32

; ------------------------------------------------------------- colours ----
COLOUR_REFERENCE equ $8000          ; the bank's first colour must be this black [W-074]
COLOUR_BLACK    equ $0000
COLOUR_WHITE    equ $7FFF           ; [W-073]

; ------------------------------------------------- backup RAM (spec v1/10) ----
BACKUP_RAM      equ $D00000         ; 64 KiB, arcade machines [W-001]
BACKUP_RAM_SIZE equ $10000
BRAM_MENU       equ $D0F000         ; $D0F000-$D0FFFF belongs to the menu: the core never writes there (spec/features/01 §4)
BRAM_LETTERS    equ $D00010         ; .l four letters that two games look for in a play (spec v3/20 §1, §3; docs/CLEAN_ROOM.md, « Short markers »)
GAME_LETTERS    equ 'BACK'
BRAM_CREDITS_P1 equ $D00034         ; BCD 0-99: the credits of both players in Japan and Europe, player 1's in the US (spec v5/60)
BRAM_CREDITS_P2 equ $D00035         ; player 2's in the US
BRAM_SLOTS      equ $D00046         ; .w the number of slots
SLOT_COUNT      equ 2
BRAM_RUNNING    equ $D00124         ; .w the running game's NGH, .w its place, then eight entries of two words (v3/20 §1, spec v3.5)
BRAM_PLACE_ENTRIES equ $D00128      ; $0000 $FFFF each; entry 1 $0001 $0000 while place 1 holds a game
PLACE_ENTRIES   equ 8
BRAM_D108       equ $D00108         ; $00 at F - 1 of every boot (spec v3/20 §3, v3.4)
BRAM_EYECATCH_CELL equ $D00058      ; $FF, or $00 for a game whose eye-catcher the system ROM shows: set at every boot (spec v3/20 §1, §3)

; The slot's data area (spec v3/20 §1, §3, spec v3.2): games write up to 4 KiB there in request 0, and the copy of the game's block lives there.
BRAM_GAME_DATA  equ $D00320
; Our records (spec v3/20 §2-§3; the layout is ours): $D02400-$D0EFFF, out of $D00000-$D0231F, which games write (Q-019), below the menu's block.
BRAM_OURS       equ $D02400
BRAM_MARK       equ BRAM_OURS       ; our mark: the records are valid (a machine without it is fresh)
BRAM_MARK_SIZE  equ 8
BRAM_ASK_1      equ $A55A           ; two words written at BRAM_OURS and read back, where the mark is not: does this memory answer (spec v5/80 §2)?
BRAM_ASK_2      equ $5AA5
BRAM_AGE        equ BRAM_OURS+8     ; .l our age counter: the place booted least recently is the one a new game takes
BRAM_PLACES     equ BRAM_OURS+$10   ; the board's two places (v3/20 §2, v3.4): NGH .w (0: free), age .l; place n's data at $D00320 + $1000 x n
PLACES          equ 2
PLACE_SIZE      equ 6
PLACE_AGE       equ 2
BRAM_CHECK      equ BRAM_PLACES+PLACES*PLACE_SIZE       ; .w the check value of the age counter and the places (v3/20 §2, spec-v5.16)
RECORDS_SEED    equ $4E46           ; where its sum starts: not 0, so that records all zero do not hold by themselves
BRAM_OURS_END   equ BRAM_CHECK+2
BLOCK_MAX       equ 4096
BLOCK_AREA_END  equ STACK_TOP       ; a game's block lies in $100000-$10F2FF
CREDITS_MAX     equ $99

; ------------------------------------------------- the cartridge [W-004] ----
CART_MAGIC      equ $000100         ; 'NEO-GEO'
CART_DIP_TABLES equ $000116         ; three pointers to the soft-DIP layouts: Japan, USA, Europe [spec v1/10, W-029]
CART_PROG_FIXED equ $000140         ; a layout may lie in the fixed program ROM, from the end of the header's fields on,
CART_PROG_FIXED_END equ $100000
CART_PROG_BANKED equ $200000        ; or in the banked program area (spec v2/00, Q-008)
CART_PROG_BANKED_END equ $300000
VECTOR_BUS_ERROR equ $000008       ; .l vector 2: ours (exception_stubs) or the cartridge's, by REG_SWPBIOS / REG_SWPROM
CART_NGH        equ $000108         ; .w the game's NGH number: our records are keyed by it (spec v3/20 §2) [W-004]
CART_BLOCK      equ $00010E         ; .l the game's own block in work RAM, and .w its size at $112 (spec v3/20 §3) [W-004]
CART_BLOCK_SIZE equ $000112
CART_EYECATCH   equ $000114         ; .b 0 = the system ROM shows the eye-catcher, 1 = the game does, 2 = none [W-004, spec v2/10]
MENU_BOOT       equ $C10000         ; the menu module's first entry, called once per boot (spec/features/01 §3)
CART_USER       equ $000122         ; the USER slot: jumped to, never called [W-031]
CART_PLAYER_START equ $000128       ; called (JSR) [W-032]
CART_DEMO_END   equ $00012E         ; called [W-034]
CART_COIN_SOUND equ $000134         ; called [W-033]
DIP_NAME_SIZE   equ 16              ; the layout: a name, 6 special bytes, 10 simple bytes [W-029]
DIP_SPECIAL     equ 6
DIP_SIMPLE      equ 10

; ---------------------------- system variables seen by games (spec v1/10) ----
; Offsets from BIOS_VARS_BASE, which the code keeps in A5: the block is reached with d16(A5).
BIOS_VARS_BASE  equ $10FD00         ; also given in A3 at the entry of USER; the block the ROM owns is $10FD80-$10FEFF
V_SYSTEM_MODE   equ $80             ; $80 at request 0, $82 at 2 and 3: bit 7 = the game may take the vertical blank
V_SYSRET_STATUS equ $81             ; BIOS_SYSRET_STATUS, by moment (spec v2/12 §1)
V_MVS_FLAG      equ $82             ; $80 = Arcade mode, 0 = Home mode: the one cell every rule of spec v5/70 asks
MODE_HOME       equ 0
V_COUNTRY_CODE  equ $83
V_GAME_DIP      equ $84             ; 16 bytes: the soft-DIP defaults
V_P1_CONTROL    equ $94             ; $10FD94-$10FD99: player 1's STATUS, PREVIOUS, CURRENT, CHANGE, REPEAT, TIMER (spec v5/10 §1)
V_P2_CONTROL    equ $9A             ; $10FD9A-$10FD9F: player 2's
CTRL_FIRST      equ $10             ; TIMER after a change
CTRL_AGAIN      equ 8               ; TIMER after it ran out (a cycle of nine calls)
V_BALL_X        equ $102            ; $10FE02-$10FE05, line 1 of the per-game list only (spec v5/30 §5): X before, X, the move, X without its low four bits
V_BALL_Y        equ $108            ; $10FE08-$10FE0B: the same for Y
V_BALL_CELLS    equ $10E            ; $10FE0E-$10FE13: the six controller cells once more
V_COUNT_BLOCK   equ $188            ; $10FE88-$10FE8F: zero, cleared at F - 4 (spec v5/10 §1b)
V_BLANK_SERVED  equ $18C            ; $10FE8C: .b $00 once SYSTEM_INT1 has served a vertical blank; a game writes $01 and waits (spec v5/10 §1c)
V_CTRL_COUNT    equ $18A            ; $10FE8A-$10FE8B: .w the updates of the controller cells, one more at each (spec v5/10 §1b)
V_STATCURNT     equ $AC             ; bit 0 = start 1, bit 2 = start 2; in Home mode bit 1 = select 1, bit 3 = select 2 (spec v5/70 §5)
V_STATCHANGE    equ $AD
V_STATCURNT_RAW equ $1DC            ; $10FEDC, $10FEDD: the same values as $10FDAC, $10FDAD in every call (spec v5/10 §1)
V_USER_REQUEST  equ $AE
V_USER_MODE     equ $AF             ; written 0 or 1 at the entries; 2 = a game is being played (written by the game; spec v2/12 §5)
V_CREDIT_DEC1   equ $B0             ; written by the game before CREDIT_CHECK
V_CREDIT_DEC2   equ $B1
V_START_FLAG    equ $B4             ; bit 0 = player 1, bit 1 = player 2
V_MESS_POINT    equ $BE             ; .l BIOS_MESS_POINT: the end of the game's message entries (spec v3/23 §4)
V_MESS_BUSY     equ $C2             ; bit 0: the game is writing its entries, MESS_OUT does nothing
V_CARD_COMMAND  equ $C4             ; CARD (spec v5/100 §3): the command,
V_CARD_STATUS   equ $C6             ; its answer,
V_CARD_ERROR    equ $C7             ; the answer that CARD_ERROR was called for (§7),
V_CARD_START    equ $C8             ; .l an address in the game's memory,
V_CARD_SIZE     equ $CC             ; .w a size, 0 for 65,536; or the number of an entry,
V_CARD_NGH      equ $CE             ; .w a game's NGH number,
V_CARD_SUB      equ $D0             ; .b the sub-number; after a search a word, one bit for each
V_CALENDAR      equ $D2             ; $10FDD2-$10FDD8: the date and time READ_CALENDAR writes, BCD (spec v3/22 §1)
CAL_YEAR        equ 0
CAL_MONTH       equ 1
CAL_DAY         equ 2
CAL_WEEKDAY     equ 3
CAL_HOUR        equ 4
CAL_MINUTE      equ 5
CAL_SECOND      equ 6
CAL_SIZE        equ 7
V_COMPULSION_TIMER equ $DA          ; BCD seconds before the title starts the game itself
V_COMPULSION_FRAME equ $DB          ; frames of that second, 59..0
V_TITLE_MODE    equ $1C5            ; $10FEC5 BIOS_TITLE_MODE: 0 at init, 1 when we fire a demo end; newer games write 1 (spec v2/12 §3)
V_FRAME_SKIP    equ $1E1            ; $10FEE1: frames during which SYSTEM_IO skips Start and the timer

SYSTEM_MODE_SYSTEM equ $80          ; at request 0
SYSTEM_MODE_GAME   equ $82          ; at requests 2 and 3
SYSTEM_MODE_ROM_VBLANK equ $02      ; bit 7 clear: the system ROM serves the frame (DEMO_END, HOW_TO_PLAY; v2/12 §3, §6)
SYSTEM_MODE_EYECATCH equ $01        ; BIOS_SYSTEM_MODE during our eye-catcher (v2/12 §2)
SYSRET_EYECATCH    equ $01          ; BIOS_SYSRET_STATUS during our eye-catcher (v2/12 §1, §2)
SYSRET_GAME        equ 2            ; BIOS_SYSRET_STATUS at the entries of requests 2 and 3, and in S3's frame (v3/21 rule 3)
SYSRET_PLAYING     equ 3            ; BIOS_SYSRET_STATUS after a Start that took a credit (v2/12 §1)
SYSRET_DEMO_END    equ 6            ; BIOS_SYSRET_STATUS from the call that calls DEMO_END to the next entry (v2/12 §1)
USER_MODE_GAME     equ 2            ; BIOS_USER_MODE: a game is being played (v2/12 §5)
REGION_US          equ 1            ; $10FD83: in the US each player has credits of their own and the demo goes on (spec v5/60)
REGION_EUROPE      equ 2            ; the region MENU_BOOT returns: 0 Japan, 1 USA, 2 Europe (spec/features/01 §3); a higher one is taken as 2
REGION_LAST        equ 2
FRAME_SKIP_ENTRY   equ 10           ; in our frame before an entry that follows a return (v5/40), and at the start of our eye-catcher (v2/12 §2)
FRAME_SKIP_GAME    equ 9            ; at the entries of requests 2 and 3: the value the games read (spec v1/11 step 2, spec v2.4)
TITLE_MODE_SET     equ 1            ; BIOS_TITLE_MODE written as we fire a demo end (v2/12 §3 step 5, spec v2.4)
FRAME_SKIP_DEMO_END equ $FF         ; written as DEMO_END is called (v2/12 §3 step 5)
COMPULSION_SECONDS equ $30          ; BCD, set by a coin
FRAMES_PER_SECOND  equ $3B          ; the frame timer counts $3B..0

REQUEST_INIT    equ 0               ; the game initialises its backup data
REQUEST_ATTRACT equ 2
REQUEST_TITLE   equ 3
OPENING_MARGIN  equ 6               ; the opening ends at the latest 6 frames before the first entry (spec/features/06 §3)
GAME_LINE_SIZE  equ 8               ; the per-game list (per_game.s, spec v5/30): NGH .w, CRC-32 .l, line .w
LINE_TRACKBALL  equ 1               ; its line 1: the controller cells come from a trackball
SUM_PARTS       equ 32              ; the CRC-32 of 8 KiB, in parts of 256 bytes
SUM_PART        equ 256
SUM_LINES       equ 50              ; lines of a part (about 35,000 cycles, 46 lines), with a margin
BALL_WAIT       equ 25              ; turns of DBRA (10 cycles each) between the choice of a counter and its read: 20 microseconds at least (design)
TABLES_END      equ $C04400         ; the lookup tables at $C02000-$C043FF are the build's (spec/v5/20): our code goes below and after
TEST_NGH_FIRST  equ $FFF0           ; NGH $FFF0-$FFFF: our own test cartridges (no game has such a number), which keep v0's « USER RETURNED »
RETURN_EYE_END  equ 468             ; after a return from request 2 with $114 = 0: request 2 at R + 469, R + 1 being our first frame (spec v5/40 §3)

MESS_BUFFER     equ $10FF00         ; BIOS_MESS_BUFFER: the game's message entries (spec v3/23 §4)
MESS_DEPTH      equ 8               ; calls of command lists ($0A) followed at most (the spec asks five)
MESS_CAP        equ 4096            ; words written by one command at most (design: a list with no end code stops there)
MESS_TEXT_END   equ $FF             ; the end of a text of commands $08, $09

; ------------------------------------ the memory card (memcard.s, spec v5/100) ----
CARD_WINDOW     equ $800000         ; the card's byte n: the low byte of the word at +2n; read and written by words [W-002]
CARD_FORMAT     equ 0               ; the commands
CARD_SEARCH     equ 1
CARD_LOAD       equ 2
CARD_SAVE       equ 3
CARD_DELETE     equ 4
CARD_TITLE      equ 5
CARD_SET_NAME   equ 6
CARD_COMMANDS   equ 8
CARD_NONE       equ $80-256         ; the answers, as MOVEQ takes them: no card,
CARD_UNFORMATTED equ $81-256
CARD_NOT_FOUND  equ $82-256
CARD_DAMAGED    equ $83-256         ; no table right,
CARD_FULL       equ $84-256
CARD_REFUSED    equ $85-256         ; protected, or not a card of ours
CARD_BLOCK      equ 2*64            ; a block, in the window; the header is the first
CARD_BLOCK_SHIFT equ 7
CARD_ENTRY      equ 2*4             ; an entry of the directory: the sub-number, the game's two bytes, the first block
CARD_FREE       equ $FF             ; the sub-number of a free one
CARD_LEAST_BLOCKS equ 32            ; those of a card of 2 KiB
CARD_SUBS       equ 16
CARD_LAST       equ 1               ; in a table: a save's last block
CARD_SYSTEM     equ 2               ; a block of the system
CARD_SUMS_AT    equ $D              ; in the header: the sums of tables 1 and 2,
CARD_TABLE_1    equ 0               ; (which table: also where its sum is, in the window)
CARD_TABLE_2    equ 2
CARD_NAMED_AT   equ $F              ; $00: no name,
CARD_NAME_AT    equ $10             ; the player's name,
CARD_NAME_SIZE  equ 16
CARD_WORDS_AT   equ $20             ; the words that say a card is formatted, one byte in two,
CARD_WORDS      equ 8
CARD_REGION_AT  equ $30
CARD_TITLE_SIZE equ 20
CARD_STEP       equ 2*2048          ; the format looks for the size by steps of 2 KiB, eight at most,
CARD_STEPS      equ 8
CARD_MARK       equ $51             ; with a mark in each: this and the seven after it
CARD_SCREEN     equ $C1000C         ; the menu module's entry for the card's screens (spec/features/01 §3, 07 §1)
SCREEN_NO_DATA  equ 1
SCREEN_DAMAGED  equ 2
SCREEN_PROTECTED equ 3
SCREEN_FORMAT   equ 4
SCREEN_LIST     equ 5
; What a call needs is in $10F800-$10FA0D, inside the run $10F628-$10FBFF that no game of the panel writes; CARD_SCREEN may use it too: nothing is kept there
; from one command to the next.
CARD_AREA       equ $10F800
C_TABLE         equ 0               ; 256 bytes: the card's table, one byte for each block
C_BLOCKS        equ 256             ; .w the blocks of the card
C_TABLES        equ 258             ; .w where table 1 is, in the window; table 2 right after it
C_TABLE_SIZE    equ 260             ; .w the bytes of a table
C_FIRST         equ 262             ; .w the first block of the saves
C_OLD           equ 264             ; .w the first block of the older save, and .w how many it has
C_OLD_BLOCKS    equ 266
C_NEW           equ 268             ; .b the first block of the new one
C_PROTECTED     equ 269             ; .b non-zero: the card is write-protected
C_HELD          equ 270             ; 256 bytes: non-zero for each block that a save holds (looked for when there is too little room, and before a chain is freed)

; ------------------------------------ the system ROM's own cells (not seen by games) ----
; $10FB00-$10FBFF, inside the run $10F628-$10FBFF that no game of the panel writes (spec v2/12 §8, Q-012). Zero after init.
OUR_CELLS       equ $10FB00
OUR_FRAMES      equ OUR_CELLS+0     ; .l frames counted by polling since the end of init
OUR_INPUT_PREV  equ OUR_CELLS+4     ; .b the buttons pressed at the last reading (IN_COIN1 ... IN_START2; in Home mode IN_SELECTS too, no coin)
OUR_INPUT_READY equ OUR_CELLS+5     ; .b non-zero once OUR_INPUT_PREV holds a reading
OUR_GAME_LINE   equ OUR_CELLS+6     ; .b the line of the per-game list this boot's cartridge matches (spec v5/30 §1), or 0
OUR_GAME_SUM    equ OUR_CELLS+$2C   ; .l the CRC-32 of the start of its program, when its number is in the list
OUR_COIN_SOUNDS equ OUR_CELLS+7    ; .b the coins taken whose COIN_SOUND the game has not heard yet (v2/12 §3 steps 1-3)
OUR_REQUEST     equ OUR_CELLS+8     ; .b the request being served: a game may write $10FDAE (spec v5/60 §6)
OUR_IN_HOW_TO_PLAY equ OUR_CELLS+9  ; .b non-zero while HOW_TO_PLAY runs: SYSTEM_IO counts coins and does nothing else (v2/12 §6 step 4)
OUR_S4_FRAME    equ OUR_CELLS+12    ; .l the frame (our count) of the eye-catcher's music, $02 (v3/21 S4); 0 once sent (sent by the observed build only)
OUR_MESS_BASE   equ OUR_CELLS+$24   ; .w MESS_OUT: the address the last $03 or $05 set, to which $05 adds (v3/23 §4, spec v5.1)
OUR_OWN_PHASE   equ OUR_CELLS+$22   ; .b non-zero while the system ROM runs a phase of its own between a game's frames: from request 0's return or a
                                    ; demo end to the next entry; one update of the controller cells in each of its frames (spec v5/10 §1b)
OUR_INT1_CALL   equ OUR_CELLS+$23   ; .b non-zero: io_frame runs for SYSTEM_INT1 (spec v5/60 §1)
OUR_EYE_END     equ OUR_CELLS+$28   ; .l the frame (our count) of the entry at the end of our eye-catcher, without a coin (the observed build's)
OUR_EYE_AGAIN   equ OUR_CELLS+$26   ; .b non-zero: the eye-catcher follows a return from request 2 (cells one frame before its end; spec v5/40 §3)
OUR_COIN_SEEN   equ OUR_CELLS+$27   ; .b non-zero: a coin came in our own frames since the game's last one (it ends the observed build's eye-catcher)
OUR_KEPT        equ OUR_CELLS+$21   ; .b non-zero when backup RAM held our mark at boot: a used machine (in the observed build its first entry is at 241, v3.5)
OUR_PLACE       equ OUR_CELLS+11    ; .b the place of this boot's game ($FF: none, NGH 0)
OUR_IN_MESS     equ OUR_CELLS+$20   ; .b non-zero while a game's MESS_OUT call runs: SYSTEM_INT1 leaves the buffer alone (v3/23 §4, v3.4)
OUR_KIND        equ OUR_CELLS+$30   ; .b the kind of machine, found once in init (spec v5/80 §1):
KIND_ARCADE     equ 0               ; an arcade board: the mode is what the menu says
KIND_HELD       equ 1               ; an arcade board whose program holds Home: the mode is Home, the rest an arcade board's
KIND_CONSOLE    equ 2               ; a home console: Home, and only the registers of spec v5/90 §2
OUR_CARD_SCREEN equ OUR_CELLS+$31   ; .b while CARD_ERROR runs (spec v5/100 §7): bits 4 and 5, those of STATUS_B_NO_CARD, once a frame of the screen had no card;
CARD_LISTED     equ 0               ; and this bit once the list of the saves was shown
OUR_CARD_OPEN   equ OUR_CELLS+$32   ; .b non-zero while the memory card is open to our writes: a Start may come then (spec v5/100 §1)
OUR_RESTARTED   equ OUR_CELLS+$33   ; .b 1: this boot follows a restart that the game made in its request 0 (spec v5/50 §2b), else 0; MENU_BOOT's D3.b
OUR_INIT_MARK   equ OUR_CELLS+$34   ; 8 bytes: INIT_MARK_1 and INIT_MARK_2 from an entry with request 0 to its return, on an arcade board; init reads them
OUR_INIT_NGH    equ OUR_CELLS+$3C   ; .w and with them the number of the game (spec v5/50 §2b, spec-v5.40)
INIT_MARK_1     equ 'InR0'          ; before it clears the work RAM, which a restart leaves as it was (our own letters: any would do)
INIT_MARK_2     equ 'NeoF'
OUR_STACK       equ OUR_CELLS+$F0   ; the top of our own stack on the paths that give a block back ($10FB3E-$10FBEF; v3/20 §3, finding 13)
                                    ; (our cells above use OUR_CELLS+0 to +$3D)
OUR_RESTORE     equ OUR_CELLS+10    ; .b non-zero on a later boot until the first entry: the game's block is given back then (v3/20 §3)
OUR_MENU_DIPS   equ OUR_CELLS+$10   ; 16 bytes: the buffer given to MENU_BOOT in A0 (spec/features/01 §3); zero again once copied
IN_COIN1        equ 0               ; the bits of OUR_INPUT_PREV and of a reading's presses: REG_STATUS_A's for the switches,
IN_COIN2        equ 1
IN_SERVICE      equ 2
IN_START1       equ 3               ; and BIOS_STATCURNT's three places up for Start, and for Select (Home mode: 4 and 6)
IN_START2       equ 5
IN_COINS        equ (1<<IN_COIN1)|(1<<IN_COIN2)|(1<<IN_SERVICE)
IN_STARTS       equ (1<<IN_START1)|(1<<IN_START2)
IN_STARTS_AT    equ 3
IN_SELECTS      equ STATUS_B_SELECTS<<IN_STARTS_AT

; ---------------------------------- timing of the requests (spec v1/11, design) ----
; Frames counted by wait_frame from the end of init, two fewer than the harness's. Request 2 comes two frames after request 0's return, one or two more
; for a large block (S3_SPLIT_BLOCK, S3_LATE_BLOCK); request 3 two frames after DEMO_END's return (tests/test_s2_mame.py, test_s6_services.py,
; test_s10_short_start.py).
FRAME_FIRST_ENTRY  equ 298          ; the first entry of every boot: 300 of the harness (spec v5/50 §2a), the time of the opening and its tune;
FRAME_RESTARTED    equ 10           ; but after a restart that the game made in its request 0: 12 frames after it (§2b), no opening and no menu
CONSOLE_FIRST      equ 4            ; on a home console, every game: 5 of the harness, the original's; never earlier (spec v5/90 §1)
FIRST_STEPS        equ 4            ; the first entry comes that many frames after S1 (v3/21), also when a long menu has passed its frame
; The observed start only (tools/build.py --start observed, spec v5/50 §4): the reference's first entries, and the eye-catcher phase.
FRAME_USER_INIT    equ 278          ; a fresh machine: request 0 at frame 280 of the harness (v1/11)
FRAME_LATER_BOOT   equ 239          ; a used machine: the first entry at frame 241, new game or not (spec v3/20 §2, v3.5)
EYECATCH_FRAMES    equ 470          ; our eye-catcher: request 2 that many frames after request 0 (spec v2/10 step 2)
EYECATCH_LATER     equ 467          ; the same on a boot without request 0, after its frame F (spec v5/50 §4)
HOW_TO_PLAY_SCREEN equ 980          ; HOW_TO_PLAY's screen with no press, from the call; then rule 5's two frames: the return at call + 982 (v3/21, v3.2)
                                   ; (the frame after a press goes to rule 5 of v3/21: the reference switches back 2 frames of the harness after the
                                    ; press, probes-v2.2 §3: 900, 902, and our loop sees a press one frame after it is made)
SOUND_PREPARE      equ $01          ; the commands of the sound handshake [W-024] (spec v3/21)
SOUND_EYECATCH     equ $02
SOUND_RESTART      equ $03
SOUND_FRAMES       equ 2            ; the frames the wait for the reply to $01 may cross, counted (v3/21 rules 2 and 8, v3.4)
SOUND_GAP          equ 1000         ; S3's second $03 comes about 2 ms after the first (the reference: the same frame or the next)
CLEAR_LINES        equ 150          ; lines (64 us each) kept for clear_picture (about 7 ms), with a margin (more than moveq holds: move.w); the entry's frame hangs on it
HTP_SCREEN_LINES   equ 110          ; lines of htp_screen (about 6.4 ms), with a margin
S4_AFTER           equ 7            ; the eye-catcher's music: seven frames after S3's $01 (v3/21 S4)
S3_LATE_BLOCK      equ 2048         ; a game's block larger than this: S3 one frame later (v3/21 rule 3, spec v3.3)
S3_SPLIT_BLOCK     equ 1024         ; a block of this or more: S3's second $03 in the next frame

; ------------------------------- test support words (spec 02 step 4, spec 03; at $10FBF0 since spec v2/12 §8) ----
; Tests take these addresses from the symbol map (build/sp-s2.map), not as constants.
TEST_INIT_COUNT   equ $10FBF0       ; +1 per run of the init code, never cleared by it
TEST_RETURN_REQ   equ $10FBF4       ; the request that USER was serving when it last returned
TEST_RETURN_COUNT equ $10FBF8       ; number of returns through SYSTEM_RETURN

; --------------------------------------------------------------- macros ----
; kick: restart the watchdog (any byte written to REG_DIPSW) [W-011].
kick    macro
        move.b  d0,REG_DIPSW
        endm
