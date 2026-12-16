-- Standalone mGBA 0.10.5 diagnostic. No ROM/state/input changes, no Python.
-- Run once in Scripting. Both listeners use OS-assigned local ports.
-- Keep explicitly closed objects alive: 0.10.5's native destructor closes
-- the descriptor again without invalidating it. The experimental arm alone
-- deliberately releases one object to test descriptor reuse.
MKSC_socket_probe = MKSC_socket_probe or {retained = {}}
local retained = MKSC_socket_probe.retained

local function listener()
    local s, err = socket.bind("127.0.0.1", 0)
    if not s then error("bind: " .. tostring(err)) end
    local ok, why = s:listen(1)
    if not ok then
        retained[#retained + 1] = s
        error("listen: " .. tostring(why))
    end
    return s
end

local function probe(keep_closed)
    local old = listener()
    old:close()
    local live = listener()
    retained[#retained + 1] = live
    local before, before_error = live:hasdata()
    if keep_closed then retained[#retained + 1] = old end
    old = nil
    collectgarbage("collect")
    collectgarbage("collect")
    local after, after_error = live:hasdata()
    -- Retain the wrapper after close so cleanup cannot close reused handles.
    live:close()
    return before_error == nil, after_error == nil,
        tostring(before) .. "/" .. tostring(before_error),
        tostring(after) .. "/" .. tostring(after_error)
end

local ok, why = pcall(function()
    local cb, ca, cbt, cat = probe(true)
    local eb, ea, ebt, eat = probe(false)
    console:log("SOCKET PROBE control (retain closed): " .. cbt .. " -> " .. cat)
    console:log("SOCKET PROBE experiment (collect closed): " .. ebt .. " -> " .. eat)
    if cb and ca and eb and not ea then
        console:log("SOCKET PROBE: DOUBLE_CLOSE_REPRODUCED")
    else
        console:log("SOCKET PROBE: INCONCLUSIVE; preserve the two lines above")
    end
end)
if not ok then console:error("SOCKET PROBE failed: " .. tostring(why)) end
