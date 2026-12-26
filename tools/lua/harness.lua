-- Harness script run inside MAME by tools/mame_harness.py: runs N frames, then writes the screen and the requested memory bytes, and exits.
-- Parameters come from the environment: HARNESS_OUT (a folder), HARNESS_FRAMES, HARNESS_SNAP_AT (comma list of frames), HARNESS_PEEK ("addr:len,addr:len", hex),
-- HARNESS_VRAM ("addr:words,addr:words", hex word addresses of the video RAM: read at the last frame through the video chip's registers, one address write per word,
-- which leaves the chip's address register changed: test-only).
-- HARNESS_INPUT ("frame:button:frames,...": press `button` at `frame` and hold it `frames` frames; frame 0 = already held at power-on; buttons: coin, coin2, start, start2,
-- a, b, c, d, up, down, left, right (player 1), p2a, p2b, p2c, p2d, p2up, p2down, p2left, p2right (player 2), service (the service button), test (the test switch)).
-- HARNESS_Z80LOG ("1"): log in z80.txt, one line per event, "frame event value": "r00 vv" a command byte read by the Z80 from port $00, "w0C vv" a reply
-- written to port $0C, "w08"/"w18" NMI enabled/disabled, "snd-r vv"/"snd-g vv" a byte written by the 68000 to REG_SOUND by the system ROM (r) or by game
-- code (g): a class only, never an address; "BRDFIX"/"CRTFIX" the board's or the cartridge's fix and Z80 ROMs selected. At most 6000 lines.
-- HARNESS_DIPS ("1,7": the board's DIP switches turned on from power-on, by switch number 1-8; switch n is bit n-1 of REG_DIPSW, active low: spec/observations/hardware-inputs.md).
-- HARNESS_PEEKAT ("frame:addr:len,...", hex address): read memory at those frames of the run (peekat.txt: "frame address bytes").
-- HARNESS_WATCH ("addr,addr", hex): log the frame of every read or fetch of those 68000 addresses (watch.txt: "frame address request", the request being the byte at $10FDAE at that moment), the way to see which cartridge entry slot is entered when.
-- MAME runs the autoboot script again at each machine reset (a watchdog reset, a game that restarts the machine): the first instance's taps and frame
-- notifier stay installed, so a second instance would log every event twice with a second clock. One instance, one clock counted from power-on.
if HARNESS_LOADED then return end
HARNESS_LOADED = true
local OUT = os.getenv("HARNESS_OUT") or "."
-- HARNESS_WAV ("1"): MAME records the sound itself (-wavwrite, given by mame_harness.py); the harness writes the emulated time at the end of each
-- frame in frametimes.txt ("frame microseconds", integers: no decimal separator of the locale), so that a frame can be found in the recording
-- (sample = microseconds x the recording's rate / 1,000,000).
FRAMETIMES = (os.getenv("HARNESS_WAV") == "1") and {} or nil
local FRAMES = tonumber(os.getenv("HARNESS_FRAMES") or "300")
-- HARNESS_SYSTEM (a file: a 128 KiB system ROM as the 68000 sees it): in frame 2, compare it with what the machine has at $C00000 and write "same" or
-- "other" in system.txt, nothing more. MAME takes the system ROM of some games from the game's own archive (irrmaze), whatever the rompath begins with.
local SYSTEM = os.getenv("HARNESS_SYSTEM") or ""
-- HARNESS_HEADER ("1", with --console): MAME's home console sometimes starts with $FFFFFFFF in place of the first word of the cartridge's header ($000100),
-- about one run in 260, for the whole run (Q-070). In frame 2, such a machine writes lost.txt and stops; tools/mame_harness.py then runs it again.
local HEADER = os.getenv("HARNESS_HEADER") == "1"
local SNAP_AT = {}
for f in (os.getenv("HARNESS_SNAP_AT") or ""):gmatch("%d+") do SNAP_AT[tonumber(f)] = true end
SNAP_AT[FRAMES] = true
local PEEK = {}
for a, l in (os.getenv("HARNESS_PEEK") or ""):gmatch("(%x+):(%d+)") do PEEK[#PEEK + 1] = { tonumber(a, 16), tonumber(l) } end
local VRAM = {}
for a, l in (os.getenv("HARNESS_VRAM") or ""):gmatch("(%x+):(%d+)") do VRAM[#VRAM + 1] = { tonumber(a, 16), tonumber(l) } end
local PEEKAT = {}
for f, a, l in (os.getenv("HARNESS_PEEKAT") or ""):gmatch("(%d+):(%x+):(%d+)") do PEEKAT[#PEEKAT + 1] = { tonumber(f), tonumber(a, 16), tonumber(l) } end
local PEEKAT_OUT = {}
local INPUT = {}
for f, b, n in (os.getenv("HARNESS_INPUT") or ""):gmatch("(%d+):(%w+):(%d+)") do INPUT[#INPUT + 1] = { tonumber(f), b, tonumber(n) } end
local DIPS = {}
for n in (os.getenv("HARNESS_DIPS") or ""):gmatch("%d+") do DIPS[#DIPS + 1] = tonumber(n) end
local Z80LOG = os.getenv("HARNESS_Z80LOG") == "1"
-- HARNESS_ENTRYLOG ("C00450", hex: a public jump-table entry) with HARNESS_ENTRYCELLS ("10FDB0:2,D00034:2", hex address:bytes): at every fetch of the
-- entry, log "frame E" and the bytes of those cells (entries.txt). HARNESS_READLOG ("10FDB0:2"): every read of those bytes by game code (not by the
-- system ROM), "frame R address value" in entries.txt too. HARNESS_LOGFROM (a frame): both logs start at that frame. At most 8000 lines.
-- HARNESS_WRITEMAP ("10F300:10FBFF", hex inclusive): the bytes of that range written by game code ("g") and by the system ROM ("r"), as merged ranges
-- in writemap.txt; a class only, never an address of code.
local ENTRYLOG = tonumber(os.getenv("HARNESS_ENTRYLOG") or "", 16)
local ENTRYCELLS = {}
for a, l in (os.getenv("HARNESS_ENTRYCELLS") or ""):gmatch("(%x+):(%d+)") do ENTRYCELLS[#ENTRYCELLS + 1] = { tonumber(a, 16), tonumber(l) } end
local READLOG = {}
for a, l in (os.getenv("HARNESS_READLOG") or ""):gmatch("(%x+):(%d+)") do READLOG[#READLOG + 1] = { tonumber(a, 16), tonumber(l) } end
local LOGFROM = tonumber(os.getenv("HARNESS_LOGFROM") or "0") or 0
-- HARNESS_WRITELOG ("10FDB0:2"): every write to those bytes, "frame W r|g address value" in entries.txt (r = by the system ROM, g = by game code).
local WRITELOG = {}
for a, l in (os.getenv("HARNESS_WRITELOG") or ""):gmatch("(%x+):(%d+)") do WRITELOG[#WRITELOG + 1] = { tonumber(a, 16), tonumber(l) } end
local WMAP_LO, WMAP_HI = (os.getenv("HARNESS_WRITEMAP") or ""):match("(%x+):(%x+)")
-- HARNESS_READMAP ("D00000:D0FFFF,000000:0FFFFF", hex inclusive ranges): the bytes of those ranges read (from LOGFROM on) by game code ("g") and by
-- the system ROM ("r"), as merged ranges with the frame of their first read, in readmap.txt; a class only, never an address of code. Code fetches
-- count as reads: a range of game program shows the game's own code too.
local RMAP = {}
for a, b in (os.getenv("HARNESS_READMAP") or ""):gmatch("(%x+):(%x+)") do RMAP[#RMAP + 1] = { tonumber(a, 16), tonumber(b, 16) } end
-- HARNESS_POKEAT ("frame:addr:value,...", hex address and byte): write that byte at the end of that frame (an experiment on a game-visible cell).
local POKEAT = {}
for f, a, v in (os.getenv("HARNESS_POKEAT") or ""):gmatch("(%d+):(%x+):(%x+)") do POKEAT[#POKEAT + 1] = { tonumber(f), tonumber(a, 16), tonumber(v, 16) } end
-- HARNESS_FORCE_READ ("380000:80:00,...": hex byte address, mask, value): every read of that byte by anyone returns its bits under the mask
-- forced to the value (an experiment on the board model, for instance bit 7 of REG_STATUS_B read as a home board's 0; the rest of the board stays).
-- HARNESS_TRACKBALL ("800:x:252:-4:20,...": frame, x or y, value, step, frames): a trackball in place of player 1's joystick, on any cartridge: two
-- 8-bit counters, each read at $300000 according to bit 0 of the last byte written to $380001 (0: x, 1: y). A counter holds `value` at `frame`, then
-- goes by `step` each frame for `frames` frames, and stays where it is until its next entry. $FF both before the first (a joystick with nothing held).
local BALL = {}
for f, a, v, st, n in (os.getenv("HARNESS_TRACKBALL") or ""):gmatch("(%d+):([xy]):(%-?%d+):(%-?%d+):(%d+)") do
  BALL[#BALL + 1] = { tonumber(f), a, tonumber(v), tonumber(st), tonumber(n) }
end
local FORCE = {}
for a, m, v in (os.getenv("HARNESS_FORCE_READ") or ""):gmatch("(%x+):(%x+):(%x+)") do FORCE[#FORCE + 1] = { tonumber(a, 16), tonumber(m, 16), tonumber(v, 16) } end
-- HARNESS_CLOCK: "" the emulator's clock chip (it starts from the PC's time), "none" a dead chip (its data line at 0), "still:N" or "N" a chip of our own
-- that shows N seconds after 1970 at power-on, standing still or running with the emulated time (features/06, the opening's draw from the clock).
local CLOCK = os.getenv("HARNESS_CLOCK") or ""
-- HARNESS_REGS_AT ("B094,...", hex even addresses of game code): each time that word is fetched or read (from LOGFROM on), log "frame REGS address"
-- and the registers at that moment in entries.txt (for the address a call returns to: the registers the game gets back; the fetch comes while the
-- instruction before, the RTS, is still the current one); a value that points into the system ROM's code or data is written "rom" (never such an address, as the miner).
-- HARNESS_CALL_TIME ("C0044A,C00438", hex public jump-table entries): from LOGFROM on, each call of those entries with the time it took, from the
-- fetch of the entry to the read of its return address on the stack (the RTS), in microseconds of emulated time, and when in its frame the call came
-- (microseconds since the end of the previous frame): "frame T entry microseconds offset" in entries.txt (Q-044: how long a service takes, as a game can measure it; nothing of its code).
-- HARNESS_RETURNS ("1"): every jump of game code to SYSTEM_RETURN ($C00444), "frame request" in returns.txt (the request byte at $10FDAE), once a
-- frame; the system ROM's own fetches there are not counted (spec/v5/40 §5, Q-044: what follows a game's return is measured from it).
local RETURNS = os.getenv("HARNESS_RETURNS") == "1"
RETURNED = {}
local CALLTIME = {}
for a in (os.getenv("HARNESS_CALL_TIME") or ""):gmatch("%x+") do CALLTIME[#CALLTIME + 1] = tonumber(a, 16) end
-- HARNESS_CALLERS ("C0044A,C00438", hex public jump-table entries): from LOGFROM on, each fetch of those entries with the class of whoever came there,
-- "frame C g|r entry" in entries.txt (g = game code, r = the system ROM itself, its reading ahead included): a class only, never an address (Q-055).
local CALLERS = {}
for a in (os.getenv("HARNESS_CALLERS") or ""):gmatch("%x+") do CALLERS[#CALLERS + 1] = tonumber(a, 16) end
local REGS_AT = {}
for a in (os.getenv("HARNESS_REGS_AT") or ""):gmatch("%x+") do REGS_AT[#REGS_AT + 1] = tonumber(a, 16) end
-- HARNESS_OVERLAY (a file, one line per piece: "hex address hex bytes"): a program of ours put over the cartridge's, in the emulator's memory only, before
-- the machine reaches it: the original system ROM runs a cartridge only if it holds the block of words that $000182 points to (spec/v0/03), which this
-- project neither holds nor reads. The pointer and that block stay as the player's cartridge has them; a piece that would cover them is refused
-- (overlay.txt: "done" or the reason, with no address).
local OVERLAY = os.getenv("HARNESS_OVERLAY") or ""
-- HARNESS_BIG_CARD (a file of 4 to 16 KiB): an 8-bit memory card larger than the emulator's own 2 KiB, held by this script over $800000-$BFFFFF (its data on
-- the low byte, repeated over the whole range as a real card's is); the file is written back at the end.
local BIGCARD = os.getenv("HARNESS_BIG_CARD") or ""
BIG = nil
local WATCH = {}
for a in (os.getenv("HARNESS_WATCH") or ""):gmatch("%x+") do WATCH[#WATCH + 1] = tonumber(a, 16) end
local LOG = io.open(OUT .. "/harness.log", "w")
local function log(...) LOG:write(string.format(...), "\n"); LOG:flush() end

local function main()
  local m = manager.machine
  local screen = m.screens[":screen"]
  local mem = m.devices[":maincpu"].spaces["program"]
  local frame = 0
  -- the harness's own reads and writes (peeks, pokes, the cells of the entry log, the request of the watch) go through the same taps as the game's:
  -- `own` keeps every log of this script from counting them as the game's (they were, until 2026-12-23: a peek logged as a « game read »)
  local own = 0
  local function own_read(a)
    own = own + 1
    -- the memory card answers to a whole word only (its data on the low byte)
    local v = a >= 0x800000 and a < 0xC00000 and (mem:read_u16(a & ~1) >> (a & 1 == 0 and 8 or 0)) & 0xff or mem:read_u8(a)
    own = own - 1
    return v
  end
  local function own_write(a, v) own = own + 1; mem:write_u8(a, v); own = own - 1 end
  local ports = m.ioport.ports
  local FIELDS = {
    coin = { ":AUDIO_COIN", "Coin 1" }, coin2 = { ":AUDIO_COIN", "Coin 2" }, start = { ":edge:joy:START", "1 Player Start" }, start2 = { ":edge:joy:START", "2 Players Start" },
    a = { ":edge:joy:JOY1", "P1 A" }, b = { ":edge:joy:JOY1", "P1 B" }, c = { ":edge:joy:JOY1", "P1 C" }, d = { ":edge:joy:JOY1", "P1 D" },
    up = { ":edge:joy:JOY1", "P1 Up" }, down = { ":edge:joy:JOY1", "P1 Down" }, left = { ":edge:joy:JOY1", "P1 Left" }, right = { ":edge:joy:JOY1", "P1 Right" },
    p2a = { ":edge:joy:JOY2", "P2 A" }, p2b = { ":edge:joy:JOY2", "P2 B" }, p2c = { ":edge:joy:JOY2", "P2 C" }, p2d = { ":edge:joy:JOY2", "P2 D" },
    p2up = { ":edge:joy:JOY2", "P2 Up" }, p2down = { ":edge:joy:JOY2", "P2 Down" }, p2left = { ":edge:joy:JOY2", "P2 Left" }, p2right = { ":edge:joy:JOY2", "P2 Right" },
    service = { ":AUDIO_COIN", "Service 1" }, test = { ":TEST", "Service Mode" },
  }
  if m.system.name == "aes" then                                  -- the home console (--console): two joysticks with Start and Select, no coin, no switch
    FIELDS = {}
    for n, who in ipairs({ "", "p2" }) do
      for _, b in ipairs({ "A", "B", "C", "D", "Up", "Down", "Left", "Right" }) do
        FIELDS[who .. b:lower()] = { ":ctrl" .. n .. ":joy:JOY", "P" .. n .. " " .. b }
      end
      FIELDS[n == 1 and "start" or "start2"] = { ":ctrl" .. n .. ":joy:START_SELECT", "P" .. n .. " Start" }
      FIELDS[n == 1 and "select" or "select2"] = { ":ctrl" .. n .. ":joy:START_SELECT", "P" .. n .. " Select" }
    end
  end
  if BIGCARD ~= "" then
    local f = io.open(BIGCARD, "rb"); local bytes = f:read("a"); f:close()
    BIG = { size = #bytes }
    for i = 1, #bytes do BIG[i - 1] = bytes:byte(i) end
    BIGR = mem:install_read_tap(0x800000, 0xbfffff, "bigr", function(off) return 0xff00 | BIG[((off - 0x800000) >> 1) % BIG.size] end)
    BIGW = mem:install_write_tap(0x800000, 0xbfffff, "bigw", function(off, data, mask) if mask & 0xff ~= 0 then BIG[((off - 0x800000) >> 1) % BIG.size] = data & 0xff end end)
  end
  if OVERLAY ~= "" then
    local region, said = m.memory.regions[":cslot1:maincpu"] or m.memory.regions[":maincpu"], "done"
    local at = region:read_u16(0x182) * 65536 + region:read_u16(0x184)
    local pieces = {}
    for line in io.lines(OVERLAY) do
      local a, bytes = line:match("^(%x+) (%x+)")
      if a then pieces[#pieces + 1] = { tonumber(a, 16), bytes } end
    end
    for _, p in ipairs(pieces) do
      local first, last = p[1], p[1] + #p[2] // 2 - 1
      if (first < 0x186 and last >= 0x182) or (first < at + 0x100 and last >= at - 0x100) then said = "a piece covers the second recognition code" end
    end
    if said == "done" then
      for _, p in ipairs(pieces) do
        local words = {}
        for i = 0, #p[2] // 4 - 1 do words[p[1] + 2 * i] = tonumber(p[2]:sub(4 * i + 1, 4 * i + 4), 16) end
        if m.system.name == "aes" then
          -- the console machine reads a copy that no script can write: our words are given at each read instead; at $000000-$00007F only while the
          -- cartridge's own vectors are there (the system ROM's come first, and whenever it selects them)
          OVERLAID = OVERLAID or {}
          OVERLAID[#OVERLAID + 1] = mem:install_read_tap(p[1], p[1] + #p[2] // 2 - 1, "overlay" .. p[1], function(off, data, mask)
            if off < 0x80 and (data ~ region:read_u16(off)) & mask ~= 0 then return end
            return words[off]
          end)
        else
          for a, w in pairs(words) do region:write_u16(a, w) end
        end
      end
      for _, p in ipairs(pieces) do                                 -- the 68000 must see what was written (from $80 on: the vectors may be the system ROM's)
        if p[1] >= 0x80 and mem:read_u16(p[1]) ~= tonumber(p[2]:sub(1, 4), 16) then said = "the 68000 does not see it" end
      end
    end
    local f = io.open(OUT .. "/overlay.txt", "w"); f:write(said, "\n"); f:close()
  end
  -- Select on an arcade board: MAME's one-slot boards have no such input; the board has the line (REG_STATUS_B bits 1 and 3 [W-002]), so a press is
  -- made here, on what the 68000 reads.
  local selects = 0
  local function select_field(bit)
    if not STAP then
      STAP = mem:install_read_tap(0x380000, 0x380001, "select", function(off, data, mask)
        if selects ~= 0 and mask & 0xff00 ~= 0 then return data & ~(selects << 8) end
      end)
    end
    return { set_value = function(_, v) if v ~= 0 then selects = selects | bit else selects = selects & ~bit end end, clear_value = function() selects = selects & ~bit end }
  end
  -- A cartridge MAME wires to another controller than the joystick (popbounc's dial, irrmaze's trackball: Q-040) has the same buttons under
  -- other names: the joystick's names are tried first, then, in every port of the edge connector, the names below (A, B, C, D are its buttons
  -- 1 to 4). A button the controller lacks is said in harness.log.
  local OTHER = { start = { "1 Player Start" }, start2 = { "2 Players Start" }, a = { "P1 Button 1" }, b = { "P1 Button 2" }, c = { "P1 Button 3" },
    d = { "P1 Button 4" }, up = { "P1 Up" }, down = { "P1 Down" }, left = { "P1 Left" }, right = { "P1 Right" },
    p2a = { "P2 Button 1" }, p2b = { "P2 Button 2" }, p2c = { "P2 Button 3" }, p2d = { "P2 Button 4" },
    p2up = { "P2 Up" }, p2down = { "P2 Down" }, p2left = { "P2 Left" }, p2right = { "P2 Right" } }
  local function field(name)
    local spec = FIELDS[name]
    if not spec and m.system.name ~= "aes" and (name == "select" or name == "select2") then return select_field(name == "select" and 2 or 8) end
    if not spec then error("unknown button " .. tostring(name)) end
    if ports[spec[1]] then return ports[spec[1]].fields[spec[2]] end
    for _, wanted in ipairs(OTHER[name] or {}) do
      for tag, port in pairs(ports) do
        if tag:sub(1, 6) == ":edge:" and port.fields[wanted] then return port.fields[wanted] end
      end
    end
    error("no " .. name .. " on this machine's controller")
  end
  for _, i in ipairs(INPUT) do                                    -- a button this machine's controller lacks: said at once, in harness.log,
    local ok, f = pcall(field, i[2])                             -- and its presses skipped
    if ok and f then i[4] = f else log("input %s: %s", i[2], ok and "no such field" or tostring(f)) end
  end
  for _, n in ipairs(DIPS) do                                      -- a switch on reads 0 (active low); a field may span several switches
    local bit = 1 << (n - 1)
    for _, f in pairs(ports[":DSW"].fields) do
      if f.mask & bit ~= 0 then f.user_value = f.user_value & ~bit; log("dip %d on", n) end
    end
  end
  for _, i in ipairs(INPUT) do
    if i[1] == 0 and i[4] then i[4]:set_value(1) end            -- held from power-on
  end
  WATCHED = {}
  WTAPS = {}
  FTAPS = {}
  for _, fz in ipairs(FORCE) do
    local a, m, v = fz[1], fz[2], fz[3]
    local shift = ((a & 1) == 0) and 8 or 0                    -- the 68000 bus is 16 bits wide: an even address is the high byte
    FTAPS[#FTAPS + 1] = mem:install_read_tap(a & ~1, a | 1, "force" .. a, function(off, data, mask)
      if ((mask >> shift) & 0xff) ~= 0 then return (data & ~(m << shift)) | ((v & m) << shift) end
    end)
    log("force read %06X mask %02X value %02X", a, m, v)
  end
  if #BALL > 0 then
    local which = 0
    FTAPS[#FTAPS + 1] = mem:install_write_tap(0x380000, 0x380001, "ballw", function(off, data, mask) if mask & 0xff ~= 0 then which = data & 1 end end)
    FTAPS[#FTAPS + 1] = mem:install_read_tap(0x300000, 0x300001, "ballr", function(off, data, mask)
      if mask & 0xff00 == 0 then return end
      local value = 0xff
      for _, b in ipairs(BALL) do
        if frame >= b[1] and b[2] == (which == 0 and "x" or "y") then value = (b[3] + b[4] * math.min(frame - b[1], b[5] - 1)) % 256 end
      end
      return (data & 0x00ff) | value << 8
    end)
    log("trackball: %d moves", #BALL)
  end
  log("clock %s", CLOCK ~= "" and CLOCK or os.date("host, %Y-%m-%d %H:%M:%S"))
  if CLOCK == "none" then
    FTAPS[#FTAPS + 1] = mem:install_read_tap(0x320000, 0x320001, "clock", function(off, data, mask) if mask & 0xff ~= 0 then return data & ~0x80 end end)
  elseif CLOCK ~= "" then                                        -- the serial chip of W-081 and D-003: four command bits, a strobe, 48 bits out, the lowest first
    local start, still = tonumber(CLOCK:match("%d+")), CLOCK:sub(1, 5) == "still"
    local before, command, register, shifting = 0, 0, 0, false
    local function bcd(n) return (n // 10) << 4 | n % 10 end
    local function now()
      local t = os.date("!*t", start + (still and 0 or math.floor(manager.machine.time:as_double())))
      return bcd(t.sec) | bcd(t.min) << 8 | bcd(t.hour) << 16 | bcd(t.day) << 24 | (t.wday - 1) << 32 | t.month << 36 | bcd(t.year % 100) << 40
    end
    FTAPS[#FTAPS + 1] = mem:install_write_tap(0x380050, 0x380051, "clockw", function(off, data, mask)
      if mask & 0xff == 0 then return end
      local up = data & ~before
      before = data & 0xff
      if up & 2 ~= 0 then                                        -- the clock line rises: a command bit in, and in shift mode the next bit of the date
        command = command >> 1 | (data & 1) << 3
        if shifting then register = register >> 1 end
      end
      if up & 4 ~= 0 then                                        -- the strobe: 0 hold, 1 shift, 3 time read; the others change nothing here
        if command == 3 then register = now() end
        if command < 4 then shifting = command == 1 end
      end
    end)
    FTAPS[#FTAPS + 1] = mem:install_read_tap(0x320000, 0x320001, "clockr", function(off, data, mask)
      if shifting and mask & 0xff ~= 0 then return data & ~0x80 | (register & 1) << 7 end
    end)
  end
  for _, a in ipairs(WATCH) do
    WTAPS[#WTAPS + 1] = mem:install_read_tap(a, a + 1, "w" .. a, function(off, data, mask)
      if own > 0 or mask & 0xffff ~= 0xffff then return end      -- a fetch is always a word: a byte read is data (our sum of a listed cartridge, Q-063)
      if #WATCHED < 2000 then WATCHED[#WATCHED + 1] = string.format("%d %06X %02X", frame, off, own_read(0x10FDAE)) end
    end)
  end
  ZLOG = {}
  ZTAPS = {}
  local function zlog(...) if frame >= LOGFROM and #ZLOG < 6000 then ZLOG[#ZLOG + 1] = string.format(...) end end   -- from --log-from on
  if Z80LOG then
    local cpu = m.devices[":maincpu"]
    local snd = m.devices[":audiocpu"].spaces["io"]
    ZTAPS[#ZTAPS + 1] = snd:install_read_tap(0x0000, 0xffff, "zr", function(off, data, mask)
      if (off & 0xff) == 0x00 then zlog("%d r00 %02X", frame, data & 0xff) end
    end)
    ZTAPS[#ZTAPS + 1] = snd:install_write_tap(0x0000, 0xffff, "zw", function(off, data, mask)
      local port = off & 0xff
      if port == 0x0C then zlog("%d w0C %02X", frame, data & 0xff) elseif port == 0x08 or port == 0x18 then zlog("%d w%02X", frame, port) end
    end)
    ZTAPS[#ZTAPS + 1] = mem:install_write_tap(0x320000, 0x320001, "snd", function(off, data, mask)
      if mask & 0xff00 ~= 0 then
        local pc = cpu.state["PC"].value
        local who = (pc >= 0xC00000 and pc <= 0xC1FFFF) and "r" or "g"
        zlog("%d snd-%s %02X", frame, who, (data >> 8) & 0xff)
      end
    end)
    ZTAPS[#ZTAPS + 1] = mem:install_write_tap(0x3A000A, 0x3A001B, "fix", function(off, data, mask)
      local a = (off & ~1) | (((mask & 0x00ff) ~= 0) and 1 or 0)
      if a == 0x3A000B then zlog("%d BRDFIX", frame) elseif a == 0x3A001B then zlog("%d CRTFIX", frame) end
    end)
  end
  ELOG = {}
  ETAPS = {}
  WMAP = { g = {}, r = {} }
  RMAPSEEN = { g = {}, r = {} }
  do
    local cpu = m.devices[":maincpu"]
    local function in_rom() local pc = cpu.state["PC"].value; return pc >= 0xC00000 and pc <= 0xC1FFFF end
    local function elog(...) if #ELOG < 8000 then ELOG[#ELOG + 1] = string.format(...) end end
    if ENTRYLOG then
      ETAPS[#ETAPS + 1] = mem:install_read_tap(ENTRYLOG, ENTRYLOG + 1, "entry", function(off, data, mask)
        if own > 0 or frame < LOGFROM then return end
        local parts = {}
        for _, c in ipairs(ENTRYCELLS) do
          local bytes = {}
          for i = 0, c[2] - 1 do bytes[#bytes + 1] = string.format("%02X", own_read(c[1] + i)) end
          parts[#parts + 1] = string.format("%06X=%s", c[1], table.concat(bytes))
        end
        elog("%d E %s", frame, table.concat(parts, " "))
      end)
    end
    for _, ea in ipairs(CALLERS) do
      ETAPS[#ETAPS + 1] = mem:install_read_tap(ea, ea + 1, "callers" .. ea, function(off, data, mask)
        if own > 0 or frame < LOGFROM or off ~= ea then return end
        elog("%d C %s %06X", frame, in_rom() and "r" or "g", ea)           -- in_rom: the instruction still current is the jump, as for the returns
      end)
    end
    if RETURNS then
      ETAPS[#ETAPS + 1] = mem:install_read_tap(0xC00444, 0xC00445, "returns", function(off, data, mask)
        if own > 0 or off ~= 0xC00444 or in_rom() then return end           -- in_rom: the instruction still current is the jump, the game's or ours
        local last = RETURNED[#RETURNED]
        if last and last[1] == frame then return end
        RETURNED[#RETURNED + 1] = { frame, own_read(0x10FDAE) }
      end)
    end
    if #CALLTIME > 0 then
      local armed = {}                                             -- the stack address of each call not yet returned -> { entry, start, line }
      for _, ea in ipairs(CALLTIME) do
        ETAPS[#ETAPS + 1] = mem:install_read_tap(ea, ea + 1, "ct" .. ea, function(off, data, mask)
          if own > 0 or frame < LOGFROM or off ~= ea then return end
          local sp = cpu.state["SP"].value
          armed[sp] = { ea, m.time:as_double(), m.time:as_double() - (FRAME_T0 or 0) }
        end)
      end
      ETAPS[#ETAPS + 1] = mem:install_read_tap(0x10E000, 0x10FFFF, "ctstack", function(off, data, mask)
        if own > 0 or frame < LOGFROM then return end
        local c = armed[off]
        if c then
          armed[off] = nil
          elog("%d T %06X %d %d", frame, c[1], math.floor((m.time:as_double() - c[2]) * 1e6 + 0.5), math.floor(c[3] * 1e6 + 0.5))
        end
      end)
    end
    for _, ra in ipairs(REGS_AT) do
      ETAPS[#ETAPS + 1] = mem:install_read_tap(ra & ~1, ra | 1, "regs" .. ra, function(off, data, mask)
        if own > 0 or frame < LOGFROM or ((mask & 0xff00) ~= 0 and off ~= (ra & ~1)) then return end
        local function masked(v) if v >= 0xC00600 and v <= 0xC1FFFF and not (v >= 0xC02000 and v <= 0xC043FF) then return "rom" end return string.format("%08X", v) end
        local parts = {}
        for _, n in ipairs({ "D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "A0", "A1", "A2", "A3", "A4", "A5", "A6", "SP", "SR" }) do
          parts[#parts + 1] = n .. "=" .. masked(cpu.state[n].value)
        end
        elog("%d REGS %06X %s", frame, ra, table.concat(parts, " "))
      end)
    end
    for _, c in ipairs(READLOG) do
      ETAPS[#ETAPS + 1] = mem:install_read_tap(c[1] & ~1, (c[1] + c[2] - 1) | 1, "rl" .. c[1], function(off, data, mask)
        if own > 0 or frame < LOGFROM or in_rom() then return end
        local base = off & ~1
        if mask & 0xff00 ~= 0 and base >= c[1] and base < c[1] + c[2] then elog("%d R %06X %02X", frame, base, (data >> 8) & 0xff) end
        if mask & 0x00ff ~= 0 and base + 1 >= c[1] and base + 1 < c[1] + c[2] then elog("%d R %06X %02X", frame, base + 1, data & 0xff) end
      end)
    end
    for _, c in ipairs(WRITELOG) do
      ETAPS[#ETAPS + 1] = mem:install_write_tap(c[1] & ~1, (c[1] + c[2] - 1) | 1, "wl" .. c[1], function(off, data, mask)
        if own > 0 or frame < LOGFROM then return end
        local who = in_rom() and "r" or "g"
        local base = off & ~1
        if mask & 0xff00 ~= 0 and base >= c[1] and base < c[1] + c[2] then elog("%d W %s %06X %02X", frame, who, base, (data >> 8) & 0xff) end
        if mask & 0x00ff ~= 0 and base + 1 >= c[1] and base + 1 < c[1] + c[2] then elog("%d W %s %06X %02X", frame, who, base + 1, data & 0xff) end
      end)
    end
    for i, c in ipairs(RMAP) do
      local lo, hi = c[1], c[2]
      ETAPS[#ETAPS + 1] = mem:install_read_tap(lo & ~1, hi | 1, "rmap" .. i, function(off, data, mask)
        if own > 0 or frame < LOGFROM then return end
        local t = in_rom() and RMAPSEEN.r or RMAPSEEN.g
        local base = off & ~1
        if mask & 0xff00 ~= 0 and base >= lo and base <= hi and not t[base] then t[base] = frame end
        if mask & 0x00ff ~= 0 and base + 1 >= lo and base + 1 <= hi and not t[base + 1] then t[base + 1] = frame end
      end)
    end
    if WMAP_LO then
      local lo, hi = tonumber(WMAP_LO, 16), tonumber(WMAP_HI, 16)
      ETAPS[#ETAPS + 1] = mem:install_write_tap(lo & ~1, hi | 1, "wmap", function(off, data, mask)
        if own > 0 then return end
        local t = in_rom() and WMAP.r or WMAP.g
        local base = off & ~1
        if mask & 0xff00 ~= 0 and base >= lo and base <= hi then t[base] = true end
        if mask & 0x00ff ~= 0 and base + 1 >= lo and base + 1 <= hi then t[base + 1] = true end
      end)
    end
  end
  local function write_extra_logs()
    if ENTRYLOG or #READLOG > 0 or #WRITELOG > 0 or #REGS_AT > 0 or #CALLTIME > 0 or #CALLERS > 0 then
      local f = io.open(OUT .. "/entries.txt", "w")
      for _, line in ipairs(ELOG) do f:write(line, "\n") end
      f:close()
    end
    if #RMAP > 0 then
      local f = io.open(OUT .. "/readmap.txt", "w")
      for _, class in ipairs({ "g", "r" }) do
        local keys = {}
        for a, _ in pairs(RMAPSEEN[class]) do keys[#keys + 1] = a end
        table.sort(keys)
        local s, e, first = nil, nil, nil
        for _, a in ipairs(keys) do
          if s and a == e + 1 then e = a; if RMAPSEEN[class][a] < first then first = RMAPSEEN[class][a] end else
            if s then f:write(string.format("%s %06X-%06X %d\n", class, s, e, first)) end
            s, e, first = a, a, RMAPSEEN[class][a]
          end
        end
        if s then f:write(string.format("%s %06X-%06X %d\n", class, s, e, first)) end
      end
      f:close()
    end
    if WMAP_LO then
      local f = io.open(OUT .. "/writemap.txt", "w")
      for _, class in ipairs({ "g", "r" }) do
        local keys = {}
        for a, _ in pairs(WMAP[class]) do keys[#keys + 1] = a end
        table.sort(keys)
        local s, e = nil, nil
        for _, a in ipairs(keys) do
          if s and a == e + 1 then e = a else
            if s then f:write(string.format("%s %06X-%06X\n", class, s, e)) end
            s, e = a, a
          end
        end
        if s then f:write(string.format("%s %06X-%06X\n", class, s, e)) end
      end
      f:close()
    end
  end
  local function snap(n)
    local w, h = screen.width, screen.height
    local pixels = screen:pixels()
    local f = io.open(string.format("%s/frame-%06d.raw", OUT, n), "wb")
    f:write(string.pack("<II", w, h)); f:write(pixels); f:close()
    log("snapshot %d %dx%d", n, w, h)
  end
  RESETS = {}
  RESET_NOTIFIER = emu.add_machine_reset_notifier(function()       -- a machine reset after power-on, by its frame (resets.txt)
    RESETS[#RESETS + 1] = tostring(frame)
    log("reset %d", frame)
    local f = io.open(OUT .. "/resets.txt", "w"); f:write(table.concat(RESETS, "\n"), "\n"); f:close()
  end)
  NOTIFIER = emu.add_machine_frame_notifier(function()
    frame = frame + 1
    FRAME_T0 = m.time:as_double()
    if FRAMETIMES then FRAMETIMES[#FRAMETIMES + 1] = string.format("%d %d", frame, math.floor(m.time:as_double() * 1e6 + 0.5)) end
    if frame == 2 and HEADER then
      local lost = true
      for a = 0x100, 0x103 do lost = lost and own_read(a) == 0xff end
      if lost then
        local f = io.open(OUT .. "/lost.txt", "w"); f:write("the first word of the cartridge's header reads FFFFFFFF\n"); f:close()
        FRAMES = -1; m:exit(); return
      end
    end
    if frame == 2 and SYSTEM ~= "" then
      local f = io.open(SYSTEM, "rb")
      local want = f and f:read("*a") or ""
      if f then f:close() end
      local same = #want > 0
      for i = 1, #want do
        if own_read(0xC00000 + i - 1) ~= want:byte(i) then same = false; break end
      end
      local s = io.open(OUT .. "/system.txt", "w"); s:write(same and "same" or "other", "\n"); s:close()
    end
    for _, i in ipairs(INPUT) do
      if i[4] then if frame == i[1] then i[4]:set_value(1) elseif frame == i[1] + i[3] then i[4]:set_value(0) end end
    end
    for _, p in ipairs(POKEAT) do
      if frame == p[1] then own_write(p[2], p[3]) end
    end
    for _, q in ipairs(PEEKAT) do
      if frame == q[1] then
        local bytes = {}
        for i = 0, q[3] - 1 do bytes[#bytes + 1] = string.format("%02X", own_read(q[2] + i)) end
        PEEKAT_OUT[#PEEKAT_OUT + 1] = string.format("%d %06X %s", q[1], q[2], table.concat(bytes))
      end
    end
    if SNAP_AT[frame] then snap(frame) end
    if frame == FRAMES then
      local f = io.open(OUT .. "/peek.txt", "w")
      for _, p in ipairs(PEEK) do
        local bytes = {}
        for i = 0, p[2] - 1 do bytes[#bytes + 1] = string.format("%02X", own_read(p[1] + i)) end
        f:write(string.format("%06X %s\n", p[1], table.concat(bytes)))
      end
      f:close()
      local v = io.open(OUT .. "/vram.txt", "w")
      for _, r in ipairs(VRAM) do
        local words = {}
        for i = 0, r[2] - 1 do
          mem:write_u16(0x3C0000, r[1] + i)                      -- REG_VRAMADDR
          words[#words + 1] = string.format("%04X", mem:read_u16(0x3C0002))   -- REG_VRAMRW
        end
        v:write(string.format("%04X %s", r[1], table.concat(words, " ")), "\n")
      end
      v:close()
      local pa = io.open(OUT .. "/peekat.txt", "w")
      for _, line in ipairs(PEEKAT_OUT) do pa:write(line, "\n") end
      pa:close()
      write_extra_logs()
      if RETURNS then
        local rf = io.open(OUT .. "/returns.txt", "w")
        for _, r in ipairs(RETURNED) do rf:write(string.format("%d %02X", r[1], r[2]), "\n") end
        rf:close()
      end
      if FRAMETIMES then local t = io.open(OUT .. "/frametimes.txt", "w"); t:write(table.concat(FRAMETIMES, "\n"), "\n"); t:close() end
      if Z80LOG then
        local z = io.open(OUT .. "/z80.txt", "w")
        for _, line in ipairs(ZLOG) do z:write(line, "\n") end
        z:close()
      end
      local w = io.open(OUT .. "/watch.txt", "w")
      for _, line in ipairs(WATCHED) do w:write(line, "\n") end
      w:close()
      if BIG then
        local f = io.open(BIGCARD, "wb")
        for i = 0, BIG.size - 1 do f:write(string.char(BIG[i])) end
        f:close()
      end
      log("done")
    end
    if frame >= FRAMES then m:exit() end
  end)
end
local ok, err = pcall(main)
if not ok then log("ERROR %s", tostring(err)) end
