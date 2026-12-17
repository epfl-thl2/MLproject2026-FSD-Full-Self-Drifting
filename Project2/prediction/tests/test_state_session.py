"""Save-session shutdown regression checks with a synthetic Lua peer."""

import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tmp" / "branch_probe_test_deps"))
from Project2.SupervisedLearning.src import common, state_tool

HAS_LUA = importlib.util.find_spec("lupa") is not None

MOCK = r'''
incoming, outgoing, errors, messages = '', '', {}, {}
closed, disconnected, block_once, fragment = false, false, false, false
callbacks = {next_id = 0, handlers = {}}
function callbacks:add(event, fn)
    self.next_id = self.next_id + 1
    self.handlers[self.next_id] = {event, fn}
    return self.next_id
end
function callbacks:remove(id) self.handlers[id] = nil end
function advance()
    for _, entry in pairs(callbacks.handlers) do
        if entry[1] == 'frame' then entry[2]() end
    end
end
console = {}
function console:log(message) messages[#messages + 1] = message end
function console:error(message) errors[#errors + 1] = message end
emu = {keys = 1}
function emu:setKeys(keys) self.keys = keys end
function emu:getKeys() return self.keys end
function emu:currentFrame() return 100 end
function emu:getGameCode() return 'AMKE' end
function emu:read8(_) return 0 end
function emu:saveStateFile(path) write_state(path); return true end
local connection = {}
function connection:hasdata()
    if disconnected then return nil, 'disconnected' end
    return #incoming > 0
end
function connection:receive(_)
    local result = incoming
    incoming = ''
    return result
end
function connection:send(data, offset)
    if block_once then block_once = false; return nil, 'again' end
    local last = fragment and math.min(#data, offset + 2) or #data
    outgoing = outgoing .. data:sub(offset, last)
    return last
end
function connection:close() closed = true end
socket = {ERRORS = {AGAIN = 'again'}, connect = function() return connection end}
'''


class LuaPeer:
    def __init__(self, lua):
        self.lua = lua

    def sendall(self, data):
        state = self.lua.globals()
        if state.closed:
            raise BrokenPipeError("Peer already closed")
        state.incoming += data.decode("ascii")

    def recv(self, size):
        state = self.lua.globals()
        for _ in range(100):
            if state.outgoing:
                result = state.outgoing[:size]
                state.outgoing = state.outgoing[size:]
                return result.encode("ascii")
            if state.closed:
                return b""
            state.advance()
        raise TimeoutError("No synthetic Lua response")

    def settimeout(self, _):
        pass

    def close(self):
        pass


@unittest.skipUnless(HAS_LUA, "optional lupa runtime unavailable")
class StateSessionTests(unittest.TestCase):
    def setUp(self):
        from lupa import LuaRuntime
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / "sample.state"
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().write_state = lambda path: Path(path).write_bytes(b"TEST STATE")
        self.lua.execute(MOCK)
        script = common.observation.write_lua_bridge(
            path=Path(self.temp.name) / "bridge.lua", state_path=self.output,
            screenshot_path=Path(self.temp.name) / "frame.png")
        self.lua.execute(script.read_text(encoding="utf-8"))
        self.reader = common.FixedFrameReader()
        self.reader.client = LuaPeer(self.lua)

    def test_save_exits_with_files_and_normal_lua_shutdown(self):
        args = state_tool.build_parser().parse_args(["--output", str(self.output)])
        console = io.StringIO()
        with patch.object(common, "open_bridge", return_value=self.reader), contextlib.redirect_stdout(console):
            self.assertEqual(state_tool.save_state(args), 0)
        self.assertTrue(self.output.is_file())
        self.assertTrue(self.output.with_suffix(".json").is_file())
        self.assertIn("Save complete.", console.getvalue())
        state = self.lua.globals()
        self.assertTrue(state.closed)
        self.assertEqual(len(state.errors), 0)
        self.assertEqual(state.emu["keys"], 0)
        self.assertTrue(self.lua.eval("next(callbacks.handlers) == nil"))
        self.assertIsNone(self.reader.client)

    def test_close_ack_survives_backpressure_and_fragmentation(self):
        self.lua.globals().block_once = True
        self.lua.globals().fragment = True
        response = self.reader.finish()
        self.assertEqual(response["command"], "CLOSE")
        self.assertTrue(self.lua.globals().closed)
        self.assertEqual(len(self.lua.globals().errors), 0)
        self.reader.close()  # Cleanup after finish must be safe and idempotent.

    def test_wrong_close_ack_is_rejected_and_sockets_are_closed(self):
        with patch.object(self.reader, "_receive", return_value={"command": "RELEASE"}):
            with self.assertRaisesRegex(RuntimeError, "did not acknowledge"):
                self.reader.finish()
        self.assertIsNone(self.reader.client)
        self.reader.close()

    def test_failed_save_does_not_announce_completion(self):
        self.lua.execute("function emu:saveStateFile(_) return false end")
        args = state_tool.build_parser().parse_args(["--output", str(self.output)])
        console = io.StringIO()
        with patch.object(common, "open_bridge", return_value=self.reader), contextlib.redirect_stdout(console):
            with self.assertRaisesRegex(RuntimeError, "save_failed"):
                state_tool.save_state(args)
        self.assertNotIn("Save complete.", console.getvalue())
        self.assertFalse(self.output.with_suffix(".json").exists())
        self.assertIsNone(self.reader.client)

    def test_unexpected_disconnect_is_still_an_error(self):
        self.lua.globals().disconnected = True
        self.lua.globals().advance()
        self.assertTrue(self.lua.globals().closed)
        self.assertIn("disconnected", self.lua.globals().errors[1])


if __name__ == "__main__":
    unittest.main()
