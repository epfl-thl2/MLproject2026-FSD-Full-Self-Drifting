-- Passive manual-lap recording. No key injection, reset or state restore.
-- API: https://mgba.io/docs/scripting.html (mGBA 0.10.x)
if MKSC_reader then MKSC_reader.stop() end
if MKSC_probe then MKSC_probe.stop() end
if MKSC_lap then MKSC_lap.stop() end
if MKSC_replay then MKSC_replay.stop() end

local settings = @SETTINGS@
local fields = @FIELDS@
local recorder = {callbacks = {}, phase = "waiting", output = "", offset = 1,
                  reads = {}, count = 0, ticks = 0}
MKSC_lap = recorder

local function quote(s)
    return '"' .. s:gsub('[%z\1-\31\\"]', function(c)
        if c == '"' then return '\\"' end
        if c == '\\' then return '\\\\' end
        return string.format('\\u%04x', string.byte(c))
    end) .. '"'
end

local function json(value)
    local kind = type(value)
    if kind == "string" then return quote(value) end
    if kind == "number" or kind == "boolean" then return tostring(value) end
    if kind ~= "table" then error("Unsupported JSON value: " .. kind) end
    local parts = {}
    if next(value) == nil or #value > 0 then
        for _, item in ipairs(value) do parts[#parts + 1] = json(item) end
        return "[" .. table.concat(parts, ",") .. "]"
    end
    for key, item in pairs(value) do parts[#parts + 1] = quote(key) .. ":" .. json(item) end
    return "{" .. table.concat(parts, ",") .. "}"
end

function recorder.stop()
    for _, id in ipairs(recorder.callbacks) do callbacks:remove(id) end
    recorder.callbacks = {}
    if recorder.sock then recorder.sock:close() end
    recorder.sock = nil
end

local function emit(value)
    recorder.output = recorder.output .. json(value) .. "\n"
    -- Never silently skip samples or stall manual driving to wait for Python.
    if #recorder.output > 4000000 then error("receiver_too_slow") end
end

local function flush()
    if recorder.output == "" then return end
    local last, err = recorder.sock:send(recorder.output, recorder.offset)
    if not last then
        if err ~= socket.ERRORS.AGAIN then error(tostring(err)) end
        return
    end
    recorder.offset = last + 1
    if recorder.offset > #recorder.output then recorder.output, recorder.offset = "", 1 end
end

local function snapshot()
    local raw = {}
    for _, field in ipairs(fields) do
        local bytes = {}
        for i = 0, field.width - 1 do
            bytes[#bytes + 1] = string.format("%02x", emu:read8(field.address + i))
        end
        raw[field.name] = table.concat(bytes)
    end
    return {frame = emu:currentFrame(), generation = 0, game_code = emu:getGameCode(),
            keys = emu:getKeys(), raw = raw, reads = recorder.reads}
end

local function capture(state, endpoint)
    state.image_path = string.format("frames/frame_%09d.png", state.frame)
    emu:screenshot(settings.output .. "/" .. state.image_path)
    if endpoint then
        state.state_path = "states/end.state"
        if not emu:saveStateFile(settings.output .. "/" .. state.state_path, 31) then error("save_failed") end
    elseif (state.frame - recorder.start_frame) % settings.interval == 0 then
        recorder.count = recorder.count + 1
        state.anchor_id = string.format("%s_a%05d", settings.race_id, recorder.count)
        state.state_path = "states/" .. state.anchor_id .. ".state"
        if not emu:saveStateFile(settings.output .. "/" .. state.state_path, 31) then error("save_failed") end
    end
    if emu:currentFrame() ~= state.frame then error("capture_crossed_frame") end
end

local function byte(raw, offset)
    return tonumber(raw:sub(offset * 2 + 1, offset * 2 + 2), 16)
end

local function lapNumber(raw)
    -- The project's lap dtype is ><n4, not a little-endian integer.
    return (byte(raw, 2) % 16) % 10 + 10 * ((byte(raw, 3) % 16) % 10)
        + 100 * ((byte(raw, 0) % 16) % 10) + 1000 * ((byte(raw, 1) % 16) % 10)
end

local function fail(reason)
    if recorder.phase == "done" then return end
    recorder.phase = "done"
    emit({type = "error", reason = reason})
    console:error("Lap recording stopped: " .. reason)
end

local function tick()
    flush()
    if recorder.phase == "done" then
        if recorder.output == "" then recorder.stop() end
        return
    end
    recorder.ticks = recorder.ticks + 1
    if recorder.ticks > settings.max_frames then error("recording_frame_limit") end
    local state = snapshot()
    recorder.reads = {}
    if state.game_code ~= "AGB-AMKE" and state.game_code ~= "AMKE" then error("expected_USA_Mario_Kart_AMKE") end
    if recorder.last_frame and state.frame ~= recorder.last_frame + 1 then error("frame_discontinuity") end
    recorder.last_frame = state.frame
    local lap, cp = lapNumber(state.raw.lap), byte(state.raw.cp, 0)
    local track, race = byte(state.raw.track, 0), byte(state.raw.race_state, 0)
    local active = track == 35 and (race == 113 or race == 115)
    if recorder.phase == "waiting" then
        -- Require an observed transition; attaching halfway through a lap
        -- cannot turn that partial lap into a complete one.
        if track == 35 and recorder.previous_lap then
            if (lap == 0 and recorder.previous_lap > 3)
                or (lap == recorder.previous_lap + 1 and lap < 3) then
                recorder.pending_lap = lap
            end
        end
        if active and lap == recorder.pending_lap and cp <= 2 then
            recorder.start_lap, recorder.start_frame = lap, state.frame
            recorder.phase = "recording"
            emit({type = "start", snapshot = state})
            console:log("Recording one full lap now. Keep driving normally.")
        elseif track == 35 and lap == 3 then
            error("race_finished_before_recording_started_restart_race")
        elseif recorder.ticks % 60 == 1 then
            emit({type = "waiting", frame = state.frame, lap = lap, cp = cp, track = track})
        end
        recorder.previous_lap = track == 35 and lap or nil
    end
    if recorder.phase ~= "recording" then return end
    if track ~= 35 then error("track_changed") end
    if lap < recorder.start_lap or lap > recorder.start_lap + 1 then error("lap_discontinuity") end
    if lap == recorder.start_lap + 1 and (cp <= 2 or lap == 3) then
        capture(state, true)
        emit({type = "done", snapshot = state, anchor_count = recorder.count})
        recorder.phase = "done"
        console:log("Lap complete. Recording stopped; inspect the Python terminal.")
        return
    end
    if not active then error("left_active_race") end
    state.type = "frame"
    capture(state, false)
    emit(state)
end

local err
local crc = emu:checksum(0)
local crcHex = crc:gsub(".", function(c) return string.format("%02x", string.byte(c)) end)
if settings.rom_crc32 and crcHex ~= settings.rom_crc32 then error("loaded_ROM_checksum_mismatch") end
recorder.sock, err = socket.connect(settings.host, settings.port)
if not recorder.sock then error("Start record_lap.py first: " .. tostring(err)) end
recorder.callbacks[#recorder.callbacks + 1] = callbacks:add("keysRead", function()
    -- Observe the real emulator input, including keyboard/controller mappings.
    if recorder.phase ~= "done" then
        recorder.reads[#recorder.reads + 1] = {frame = emu:currentFrame(), mask = emu:getKeys()}
    end
end)
recorder.callbacks[#recorder.callbacks + 1] = callbacks:add("reset", function() fail("external_reset") end)
recorder.callbacks[#recorder.callbacks + 1] = callbacks:add("frame", function()
    local ok, message = pcall(tick)
    if not ok then
        local reported = pcall(function() fail(tostring(message)); flush() end)
        if not reported then recorder.stop() end
    end
end)
emit({type = "ready", rom_crc32 = crcHex, game_code = emu:getGameCode(),
      game_title = emu:getGameTitle(), rom_size = emu:romSize(),
      frequency = emu:frequency(), frame_cycles = emu:frameCycles(), savestate_flags = 31})
flush()
console:log("Lap recorder ready. Drive Peach Circuit; recording starts at the next start/finish crossing.")
