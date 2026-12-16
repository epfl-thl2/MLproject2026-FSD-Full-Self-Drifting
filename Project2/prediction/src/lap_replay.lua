-- Replay original keysRead events; compare the resulting frames in Python.
if MKSC_reader then MKSC_reader.stop() end
if MKSC_probe then MKSC_probe.stop() end
if MKSC_lap then MKSC_lap.stop() end
if MKSC_replay then MKSC_replay.stop() end
local settings = @SETTINGS@
local fields = @FIELDS@
local replay = {callbacks = {}, phase = "load", index = 1, reads = {}, output = "", offset = 1}
MKSC_replay = replay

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
    if kind ~= "table" then error("Unsupported JSON type") end
    local parts = {}
    if next(value) == nil or #value > 0 then
        for _, item in ipairs(value) do parts[#parts + 1] = json(item) end
        return "[" .. table.concat(parts, ",") .. "]"
    end
    for key, item in pairs(value) do parts[#parts + 1] = quote(key) .. ":" .. json(item) end
    return "{" .. table.concat(parts, ",") .. "}"
end
function replay.stop()
    for _, id in ipairs(replay.callbacks) do callbacks:remove(id) end
    replay.callbacks = {}
    pcall(function() emu:setKeys(0) end)
    if replay.sock then replay.sock:close() end
    replay.sock = nil
end
local function emit(row)
    replay.output = replay.output .. json(row) .. "\n"
    if #replay.output > 4000000 then error("receiver_too_slow") end
end
local function flush()
    if replay.output == "" then return end
    local last, err = replay.sock:send(replay.output, replay.offset)
    if not last then
        if err ~= socket.ERRORS.AGAIN then error(tostring(err)) end
        return
    end
    replay.offset = last + 1
    if replay.offset > #replay.output then replay.output, replay.offset = "", 1 end
end
local function capture(kind)
    local frame, raw = emu:currentFrame(), {}
    for _, field in ipairs(fields) do
        local bytes = {}
        for i = 0, field.width - 1 do bytes[#bytes + 1] = string.format("%02x", emu:read8(field.address + i)) end
        raw[field.name] = table.concat(bytes)
    end
    local image = string.format("frames/frame_%09d.png", frame)
    emu:screenshot(settings.output .. "/" .. image)
    if emu:currentFrame() ~= frame then error("capture_crossed_frame") end
    emit({type = kind, frame = frame, game_code = emu:getGameCode(), raw = raw,
          reads = replay.reads, image_path = image})
    replay.reads = {}
end
local function fail(message)
    if replay.phase ~= "done" then
        replay.phase = "done"
        emit({type = "error", reason = tostring(message)})
        console:error("Replay stopped: " .. tostring(message))
    end
end
local function tick()
    flush()
    if replay.phase == "done" then
        if replay.output == "" then replay.stop() end
        return
    end
    if replay.phase == "load" then
        replay.loading = true
        local ok = emu:loadStateFile(settings.state_path, settings.restore_flags)
        replay.loading = false
        if not ok then error("load_failed") end
        if emu:currentFrame() ~= settings.start_frame then error("restore_frame_mismatch") end
        replay.reads = {}
        capture("start")
        replay.phase = "run"
        return
    end
    local expected = settings.updates[replay.index]
    if emu:currentFrame() ~= expected.frame then error("replay_frame_gap") end
    if #replay.reads ~= #expected.reads then error("input_read_count_mismatch") end
    capture("frame")
    replay.index = replay.index + 1
    if replay.index > #settings.updates then
        emit({type = "done"})
        replay.phase = "done"
        console:log("Replay finished. Inspect Python comparisons before claiming an exact replay.")
    end
end
local crc = emu:checksum(0):gsub(".", function(c) return string.format("%02x", string.byte(c)) end)
if crc ~= settings.rom_crc32 then error("loaded_ROM_checksum_mismatch") end
local err
replay.sock, err = socket.connect(settings.host, settings.port)
if not replay.sock then error("Start replay_lap.py first: " .. tostring(err)) end
replay.callbacks[#replay.callbacks + 1] = callbacks:add("reset", function()
    if not replay.loading then fail("external_reset") end
end)
replay.callbacks[#replay.callbacks + 1] = callbacks:add("keysRead", function()
    if replay.phase == "run" and not replay.loading then
        local expected = settings.updates[replay.index].reads[#replay.reads + 1]
        if not expected then fail("extra_input_read"); return end
        emu:setKeys(expected.mask)
        replay.reads[#replay.reads + 1] = {frame = emu:currentFrame(), mask = emu:getKeys()}
    else
        emu:setKeys(0)
    end
end)
replay.callbacks[#replay.callbacks + 1] = callbacks:add("frame", function()
    local ok, message = pcall(tick)
    if not ok then
        local reported = pcall(function() fail(message); flush() end)
        if not reported then replay.stop() end
    end
end)
console:log("Replay ready. Resume emulation; do not press game keys, reset or load another state.")
