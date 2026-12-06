"""Unit tests for the Python<->Lua bridge auto-reconnect behaviour.

No emulator is involved: the reader is either a real ``ObservationReader`` with
its socket primitives mocked, or a ``mock.Mock`` shaped like the bridge.
"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RL_SRC = Path(__file__).resolve().parents[1] / "Project2" / "ReinforceLearning" / "src"
SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(RL_SRC))
sys.path.insert(0, str(SUPERVISED))

import observation  # noqa: E402
from src import common  # noqa: E402

try:
    from lupa import LuaRuntime
except ImportError:
    LuaRuntime = None


class ReadReconnectTests(unittest.TestCase):
    def _reader(self):
        return observation.ObservationReader()

    def test_read_failure_reconnects_and_continues(self):
        """READ failure -> reconnect -> continue with a fresh snapshot."""
        reader = self._reader()
        reader._read_raw = mock.Mock(
            side_effect=[ConnectionError("drop"), {"frame": 200}]
        )
        reader.reconnect = mock.Mock(return_value={"frame": 150})
        state = reader.read()
        self.assertEqual(state, {"frame": 150})
        reader.reconnect.assert_called_once()

    def test_reconnect_failure_raises_clear_error(self):
        """Reconnect failure -> limited retries -> BRIDGE ERROR."""
        reader = self._reader()
        reader._read_raw = mock.Mock(side_effect=ConnectionError("drop"))
        reader.reconnect = mock.Mock(side_effect=RuntimeError("no listener"))
        with mock.patch.object(observation.time, "sleep", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "reconnection failed"):
                reader.read()
        self.assertEqual(reader.reconnect.call_count, reader.reconnect_attempts)

    def test_ping_failure_reconnects(self):
        reader = self._reader()
        reader._send = mock.Mock(return_value=1)
        reader._receive = mock.Mock(side_effect=ConnectionError("drop"))
        reader.reconnect = mock.Mock(return_value={"frame": 99})
        result = reader.ping()
        self.assertEqual(result, {"frame": 99})
        reader.reconnect.assert_called_once()


class VerifyIdentityReconnectTests(unittest.TestCase):
    def test_startup_disconnect_reconnects(self):
        """Startup self-check HELLO drop -> auto-reconnect, no manual reload."""
        reader = mock.Mock()
        reader.session_token = None
        reader._send.return_value = 1
        reader._receive.side_effect = ConnectionError("drop")
        reader._recover.return_value = {"game_code": "AGB-AMKE", "frame": 100}
        reader.read.return_value = {"game_code": "AGB-AMKE", "frame": 110}
        with mock.patch.object(common.time, "sleep", return_value=None):
            later = common.verify_bridge_identity(reader, "token123")
        self.assertEqual(later["frame"], 110)
        reader._recover.assert_called_once()


class StepInterruptionTests(unittest.TestCase):
    def test_step_interrupted_raises_connection_error_not_resend(self):
        """A dropped STEP is marked as an anomaly, never blindly re-sent."""
        reader = observation.ObservationReader()
        reader._send = mock.Mock(side_effect=[1, 2])
        reader._receive = mock.Mock(
            side_effect=[{"generation": 1}, {"command": "RELEASE"}]
        )
        reader._read_raw = mock.Mock(side_effect=ConnectionError("drop"))
        with self.assertRaisesRegex(RuntimeError, "not blindly re-sent"):
            reader.step_input(1, 4, start_frame=10)
        step_sends = [c for c in reader._send.call_args_list if "STEP" in str(c)]
        self.assertEqual(len(step_sends), 1)


class StateCommandTests(unittest.TestCase):
    def test_save_records_completion(self):
        reader = observation.ObservationReader()
        reader._send = mock.Mock(return_value=1)
        reader._receive = mock.Mock(return_value={"command": "SAVE", "generation": 1})
        ack = reader.save_state()
        self.assertEqual(ack["command"], "SAVE")
        self.assertEqual(reader.last_completed, "SAVE")

    def test_save_drop_reports_unknown_not_duplicate(self):
        """SAVE drop -> completion unknown, never retried (no duplicate save)."""
        reader = observation.ObservationReader()
        reader._send = mock.Mock(return_value=1)
        reader._receive = mock.Mock(side_effect=ConnectionError("drop"))
        with self.assertRaisesRegex(RuntimeError, "completion unknown"):
            reader.save_state()
        self.assertIsNone(reader.last_completed)
        # Only one SAVE was ever sent.
        self.assertEqual(reader._send.call_count, 1)


class LuaRetryTemplateTests(unittest.TestCase):
    def test_generated_bridge_compiles(self):
        if LuaRuntime is None:
            self.skipTest("Install lupa to execute Lua regressions")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script_path = root / "reader.lua"
            observation.write_lua_bridge(
                path=script_path,
                host="127.0.0.1",
                port=8766,
                state_path=root / "runtime.state",
                screenshot_path=root / "frame.png",
                listen=True,
                initial_state_path=root / "source.state",
                session_token="abc123",
                socket_lifetime_check=True,
            )
            script = script_path.read_text(encoding="utf-8")
        LuaRuntime().execute('assert(load(...))', script)


# Model the *native* 0.10.5 bug, including descriptor reuse. Lua's real GC
# invokes __gc; tests assert socket liveness rather than matching comments.
NATIVE_SOCKET_MODEL = '''
fds = {}
closes = 0
function new_socket()
    local fd = 1
    while fds[fd] do fd = fd + 1 end
    fds[fd] = true
    local native = setmetatable({fd=fd}, {__gc=function(s)
        fds[s.fd] = nil
    end})
    return {
        _s=native, _onframecb=true,
        close=function(self)
            closes = closes + 1
            self._onframecb = nil
            fds[self._s.fd] = nil
        end,
        alive=function(self) return fds[self._s.fd] == true end
    }
end
'''


@unittest.skipIf(LuaRuntime is None, "Install lupa to execute Lua regressions")
class LuaSocketLifetimeTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime()
        self.lua.execute(NATIVE_SOCKET_MODEL)

    def test_reproduces_native_double_close_without_guard(self):
        self.lua.execute('''
            local old = new_socket()
            old:close()
            local live = new_socket()
            assert(live:alive())
            old = nil
            collectgarbage('collect')
            assert(not live:alive())
        ''')

    def test_guard_survives_gc_and_repeated_close(self):
        self.lua.execute(observation.LUA_SOCKET_LIFETIME + '''
            for i=1,100 do
                local old = protect_socket(new_socket())
                local before = closes
                old:close()
                assert(closes == before + 1)
                local live = protect_socket(new_socket())
                old:close()
                assert(closes == before + 1)
                old = nil
                collectgarbage('collect')
                assert(live:alive())
                live:close()
            end
        ''')

    def test_legacy_stop_is_protected_before_reload(self):
        self.lua.execute('''
            MKSC_reader = {sock=new_socket(), server=new_socket()}
            function MKSC_reader.stop()
                MKSC_reader.sock:close()
                MKSC_reader.server:close()
                MKSC_reader.sock = nil
            end
        ''')
        self.lua.execute(observation.LUA_SOCKET_LIFETIME + '''
            MKSC_reader = nil
            live = protect_socket(new_socket())
            collectgarbage('collect')
            assert(live:alive())
        ''')
        self.lua.execute(observation.LUA_SOCKET_LIFETIME + '''
            collectgarbage('collect')
            assert(live:alive())
            live:close()
        ''')

    def test_already_closed_legacy_socket_is_not_closed_twice(self):
        self.lua.execute('''
            local closed = new_socket()
            closed:close()
            live = new_socket()
            MKSC_reader = {server=closed}
            function MKSC_reader.stop() MKSC_reader.server:close() end
        ''')
        self.lua.execute(observation.LUA_SOCKET_LIFETIME + '''
            MKSC_reader = nil
            collectgarbage('collect')
            assert(live:alive())
            protect_socket(live):close()
        ''')


if __name__ == "__main__":
    unittest.main()
