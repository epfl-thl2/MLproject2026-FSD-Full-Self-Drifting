"""Shared helpers for the supervised Mario Kart controller.

The new project deliberately keeps one decision every ``DECISION_FRAMES``
emulator frames.  Recording and driving both execute the selected key mask for
the same number of frames, so a label such as ``A+Left`` means exactly the same
thing during training and closed-loop deployment.

The mGBA/Lua plumbing is reused from ``ReinforceLearning/src`` rather than
copied: that module already implements the TCP bridge, native screenshots,
telemetry decoding and the fixed-frame ``STEP`` command.
"""

from __future__ import annotations

import hashlib
import json
import platform
import socket
import sys
import time
from pathlib import Path

import numpy as np

SUPERVISED_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = SUPERVISED_DIR.parent
RL_SRC_DIR = PROJECT_DIR / "ReinforceLearning" / "src"
if str(RL_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(RL_SRC_DIR))

import automatic  # noqa: E402
import config as rl_config  # noqa: E402
import observation  # noqa: E402

DEMONSTRATION_DIR = SUPERVISED_DIR / "demonstrations"
CHECKPOINT_DIR = SUPERVISED_DIR / "checkpoints"
LOG_DIR = SUPERVISED_DIR / "log"
TMP_DIR = SUPERVISED_DIR / "tmp"

FRAME_SIZE = (240, 160)          # (width, height) passed to the resizer
OBSERVATION_SHAPE = (160, 240)   # (height, width) used by the CNN
DECISION_FRAMES = 4              # ~15 decisions per emulator second at 60 fps
FPS = rl_config.FPS              # 59.7275 on the PAL/NTSC clock used by mGBA
HOST = "127.0.0.1"
PORT = 8766
CONNECT_TIMEOUT = 600.0        # allow time to load the Lua script by hand
SCREENSHOT_PATH = TMP_DIR / "mgba_frame.png"
LUA_PATH = TMP_DIR / "state_reader.lua"
# mGBA's "Save State" slot is stored as ``.ss0`` on macOS.  The older
# explicit-export file is ``.state``.  Prefer the slot file when both exist:
# in this project it is the newer user-created start snapshot, while the old
# ``mgba_start.state`` is a stale pre-existing snapshot.  Keep the .state
# fallbacks for Windows and older checkouts.
DEFAULT_LOCAL_STATE = CHECKPOINT_DIR / "mgba_start.ss0"
DEFAULT_LOCAL_STATE_FALLBACK = CHECKPOINT_DIR / "mgba_start.state"
DEFAULT_RL_STATE = PROJECT_DIR / "ReinforceLearning" / "checkpoints" / "mgba_start.ss0"
DEFAULT_RL_STATE_FALLBACK = PROJECT_DIR / "ReinforceLearning" / "checkpoints" / "mgba_start.state"

# GBA key bit positions from the mGBA scripting API.
KEY_BITS = {
    "a": 0,
    "b": 1,
    "select": 2,
    "start": 3,
    "right": 4,
    "left": 5,
    "up": 6,
    "down": 7,
    "r": 8,
    "l": 9,
}

# Only these buttons belong to a driving label.  Start/Select/L are menu, pause
# or item controls and must never become part of the learned action table.
DRIVING_BUTTONS = ("a", "b", "r", "up", "down", "left", "right")
DRIVING_MASK = 0
for _button in DRIVING_BUTTONS:
    DRIVING_MASK |= 1 << KEY_BITS[_button]

# Stable, readable name order for labels and logs.
BUTTON_ORDER = ("up", "down", "left", "right", "a", "b", "r")
BUTTON_DISPLAY = {
    "a": "A",
    "b": "B",
    "r": "R",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
}

_LEFT = 1 << KEY_BITS["left"]
_RIGHT = 1 << KEY_BITS["right"]
_UP = 1 << KEY_BITS["up"]
_DOWN = 1 << KEY_BITS["down"]
_A = 1 << KEY_BITS["a"]


def mask_to_names(mask: int) -> list[str]:
    mask = int(mask)
    return [button for button in BUTTON_ORDER if mask & (1 << KEY_BITS[button])]


def mask_label(mask: int) -> str:
    names = mask_to_names(mask)
    return "+".join(BUTTON_DISPLAY[name] for name in names) if names else "Release"


def is_ambiguous_mask(mask: int) -> bool:
    """Reject physically contradictory teacher samples.

    Pressing Left and Right together, or Up and Down together, is not a driving
    command the model should imitate.  Such samples are counted and skipped
    rather than silently becoming a class of their own.
    """
    mask = int(mask)
    return bool((mask & _LEFT and mask & _RIGHT) or (mask & _UP and mask & _DOWN))


def _key_down(name: str) -> bool:
    return automatic.key_down(name)


def key_down_for_operator(name: str) -> bool:
    """Read a Stage 2 control key only while mGBA owns keyboard focus.

    macOS key-state queries are process-global.  Without this guard, typing
    ``y``/``n``/``c`` in a terminal or chat window could save, retry or resume
    a demonstration.  Fail closed if the frontmost application cannot be
    identified so a capture session never acts on unseen keystrokes.
    """
    if not automatic.frontmost_is_mgba():
        return False
    return _key_down(name)


def read_driving_mask() -> int:
    """Read the teacher's currently held GBA driving buttons from the keyboard."""
    mask = 0
    for button in DRIVING_BUTTONS:
        if _key_down(button):
            mask |= 1 << KEY_BITS[button]
    return mask


def read_operator_driving_mask() -> int:
    """Teacher driving mask, gated on mGBA being the frontmost application."""
    if not automatic.frontmost_is_mgba():
        return 0
    return read_driving_mask()


def resolve_state_path(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit)
        if not path.exists():
            raise FileNotFoundError(f"Start state not found: {path}")
        return path
    for candidate in (
        DEFAULT_LOCAL_STATE,
        DEFAULT_LOCAL_STATE_FALLBACK,
        DEFAULT_RL_STATE,
        DEFAULT_RL_STATE_FALLBACK,
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "No start state found. Pass --state pointing to an mGBA .state file, "
        f"or place one at {DEFAULT_LOCAL_STATE} (or its .state fallback)."
    )


class FixedFrameReader(observation.ObservationReader):
    """ObservationReader with a chained fixed-frame input helper.

    Recording and driving must use the same cadence.  Each call arms the key
    mask with a long hold window, waits until ``frames`` emulator frames have
    elapsed, then returns with the mask still active.  The next call replaces
    the mask on the next ``keysRead``; a final RELEASE ends the session.  This
    makes "the same key on the next decision" a genuine continuous hold instead
    of a sequence of short taps separated by idle screenshot frames.
    """

    # The Lua template rejects STEP frame counts above 360.  At ~15 decisions
    # per second the next STEP replaces this long before it expires.
    HOLD_FRAMES = 300

    def step_keys(self, mask: int, frames: int,
                  start_frame: int | None = None,
                  continuous: bool = True) -> tuple[int, dict]:
        frames = int(frames)
        if frames < 1:
            raise ValueError("frames must be positive")
        if start_frame is None:
            start = int(self.read()["frame"])
        else:
            start = int(start_frame)
        hold = max(frames, self.HOLD_FRAMES) if continuous else frames
        acknowledgement = self._receive(self._send(f"STEP {int(mask)} {hold}"))
        target = start + frames
        deadline = time.monotonic() + max(
            self.timeout, frames / FPS + self.timeout
        )
        last_state = None
        while time.monotonic() < deadline:
            try:
                last_state = self._read_raw()
            except (ConnectionError, OSError) as error:
                raise RuntimeError(
                    "Bridge connection dropped during a fixed-frame STEP. "
                    "The STEP was not blindly re-sent; this case is marked "
                    f"as a connection error. ({error})"
                ) from error
            if last_state["generation"] != acknowledgement["generation"]:
                raise RuntimeError("mGBA reset while a fixed-frame action was running")
            if last_state["frame"] >= target:
                return start, last_state
        actual = None if last_state is None else last_state["frame"]
        raise TimeoutError(
            "Timed out waiting for fixed-frame input to finish: "
            f"target={target}, actual={actual}"
        )

    def release(self) -> None:
        if self.client is None:
            return
        try:
            self._receive(self._send("RELEASE"))
        except (OSError, RuntimeError, TimeoutError, ValueError):
            pass

    def close(self) -> None:
        self.release()
        super().close()


class MacFixedFrameReader(FixedFrameReader):
    """Connect to a Lua listener, avoiding mGBA's unstable client socket."""

    def start(self):
        return self

    def _open_client(self):
        """Open a fresh TCP connection to the Lua listener."""
        self.client = socket.create_connection(
            (self.host, self.port), timeout=min(1.0, self.timeout)
        )
        self.client.settimeout(self.timeout)
        self.client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.buffer = b""

    def wait_for_mgba(self, timeout=CONNECT_TIMEOUT):
        deadline = time.monotonic() + float(timeout)
        last_error = None
        while time.monotonic() < deadline:
            try:
                self._open_client()
                return
            except OSError as error:
                last_error = error
                time.sleep(0.1)
        raise TimeoutError(
            f"Could not connect to the mGBA Lua listener at "
            f"{self.host}:{self.port}: {last_error}"
        )

    def reconnect(self):
        """Reconnect to the existing Lua listener and re-prove identity.

        Keeps the same port and session token, re-runs HELLO and READ, then
        returns a fresh snapshot so the current session can continue without
        reloading the Lua script.
        """
        if self.client is not None:
            try:
                self.client.close()
            except OSError:
                pass
            self.client = None
        self.buffer = b""
        self._open_client()
        token = getattr(self, "session_token", None)
        ack = self._receive(self._send("HELLO"))
        if token is not None and ack.get("payload") != token:
            raise RuntimeError("Bridge identity mismatch after reconnect")
        return self._receive(self._send("READ"))

def open_bridge(
    state_path: str | Path,
    host: str = HOST,
    port: int = PORT,
    connect_timeout: float = CONNECT_TIMEOUT,
    screenshot_path: str | Path = SCREENSHOT_PATH,
    auto_load_lua: bool = False,
    initial_state_path: str | Path | None = None,
    lua_path: str | Path | None = None,
    socket_lifetime_check: bool = False,
) -> FixedFrameReader:
    """Start the Python listener and generate the matching mGBA Lua script."""
    state_path = Path(state_path).resolve()
    screenshot_path = Path(screenshot_path).resolve()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    screenshot_path.parent.mkdir(parents=True, exist_ok=True)
    macos = platform.system() == "Darwin"
    if macos and int(port) == 0:
        # A fresh port prevents a stale Lua script from a previous run from
        # accepting commands intended for the newly generated script.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind((host, 0))
            port = int(probe.getsockname()[1])
    # The token binds the Python side to the exact Lua file written below.
    # A stale script from an earlier run cannot answer HELLO with this token,
    # so state SAVE/LOAD commands can never reach a different runtime path.
    session_token = hashlib.sha256(
        f"{host}:{port}|{state_path}|{initial_state_path}|{time.time_ns()}"
        .encode("utf-8")
    ).hexdigest()[:16]
    reader_class = MacFixedFrameReader if macos else FixedFrameReader
    reader = reader_class(host=host, port=port, screenshot_path=screenshot_path)
    reader.start()
    lua_path = observation.write_lua_bridge(
        path=LUA_PATH if lua_path is None else lua_path,
        host=host,
        port=reader.port,
        state_path=state_path,
        screenshot_path=screenshot_path,
        listen=macos,
        initial_state_path=initial_state_path,
        session_token=session_token,
        socket_lifetime_check=socket_lifetime_check,
    )
    if macos:
        print(f"Waiting for mGBA Lua listener on {reader.host}:{reader.port}", flush=True)
    else:
        print(f"Listening on {reader.host}:{reader.port}", flush=True)
    print("Load this script in mGBA: Tools > Scripting", flush=True)
    print(f"Lua script: {lua_path}", flush=True)
    print(f"Start state: {state_path}", flush=True)
    print(f"Session token: {session_token}", flush=True)
    if auto_load_lua:
        automatic.load_mgba_script(lua_path)
    reader.wait_for_mgba(timeout=connect_timeout)
    automatic.focus_mgba()
    verify_bridge_identity(reader, session_token)
    return reader


def verify_bridge_identity(reader: FixedFrameReader,
                           expected_token: str | None = None) -> dict:
    """Prove the connected Lua is the generated one before any state command.

    Checks the HELLO token, the ROM game code and that the frame counter is
    advancing.  A connected TCP socket alone is explicitly not sufficient.
    """
    if expected_token is not None and getattr(reader, "session_token", None) is None:
        reader.session_token = expected_token
    token = getattr(reader, "session_token", None)
    try:
        ack = reader._receive(reader._send("HELLO"))
    except (ConnectionError, OSError) as error:
        # Startup handshake dropped mid-flight: reconnect to the same listener
        # and re-run HELLO + READ automatically.
        state = reader._recover(error)
    except Exception as error:
        raise RuntimeError(
            "Connected Lua did not answer HELLO; it is probably a stale script. "
            f"Reload the generated Lua script. ({error})"
        ) from error
    else:
        if token is not None and ack.get("payload") != token:
            raise RuntimeError(
                f"Bridge identity mismatch: expected token {token}, got "
                f"{ack.get('payload')!r}. Do not send SAVE/LOAD until the generated "
                "Lua has been reloaded in mGBA."
            )
        state = reader.read()
    if str(state.get("game_code", "")) != "AGB-AMKE":
        raise RuntimeError(
            f"Unexpected ROM connected to the bridge: {state.get('game_code')!r}"
        )
    time.sleep(0.15)
    later = reader.read()
    if int(later.get("frame", -1)) <= int(state.get("frame", -1)):
        raise RuntimeError(
            "Lua answered but emulator frames are not advancing. The emulator "
            "itself is paused; resume it before collecting."
        )
    return later


def is_valid_start_state(state: dict) -> bool:
    """Accept countdown, active-race, and prestart sentinel snapshots.

    ``mgba_race8_native.state`` is intentionally captured a few seconds after
    the race has started, so the game can report ``race_state == 81`` with a
    normal lap value (usually 0).  State 81 with ``lap == 3`` is instead the
    post-lap-3 settlement candidate and must not be treated as a reusable
    start.  The special lap value 2005 remains the prestart sentinel used by
    the older countdown save.
    """
    race_state = int(state.get("race_state", -1))
    lap = state.get("lap")
    if race_state in (113, 115, 117):
        return True
    if race_state != 81 or not isinstance(lap, int):
        return False
    return lap == 2005 or 0 <= lap < int(rl_config.TOTAL_LAPS)


def load_start_state(reader: FixedFrameReader,
                     state_path: str | Path | None = None) -> dict:
    """Load the embedded start state and validate that it is a race snapshot."""
    if state_path is None:
        reader.load_state()
    else:
        reader.load_state_path(state_path)
    time.sleep(0.15)
    state = reader.read()
    race_state = int(state.get("race_state", -1))
    if not is_valid_start_state(state):
        raise RuntimeError(
            "Loaded state is not a race/countdown snapshot: "
            f"race_state={race_state}"
        )
    lap = state.get("lap")
    if isinstance(lap, int) and not (0 <= lap <= rl_config.TOTAL_LAPS):
        # The prestart save uses a sentinel lap value (2005); that is valid.
        if lap != 2005:
            raise RuntimeError(f"Unexpected lap value in start state: {lap}")
    first_frame = int(state.get("frame", -1))
    time.sleep(0.2)
    later = reader.read()
    if int(later.get("frame", -1)) <= first_frame:
        print(
            "WARNING: the emulator frame counter is not advancing. "
            "Unpause mGBA (the Lua bridge only runs on frame callbacks).",
            flush=True,
        )
    return state


# GBA Start is physical Return on the existing mGBA keymap.  Injecting it
# through Lua toggles the *game's* pause menu while emulator frame callbacks
# (and therefore the Python bridge) keep running.  This works without macOS
# Accessibility permission, unlike clicking the Emulation menu.
START_MASK = 1 << KEY_BITS["start"]
# A selects the highlighted "Continue" entry in Mario Kart Super Circuit's
# pause menu (Continue / Retry / Quit).  Start merely toggles the menu, so the
# resume path must press A to unambiguously continue — never Retry (Down+A) or
# Quit (Down+Down+A).
CONTINUE_MASK = 1 << KEY_BITS["a"]

# race_state 4 is reported both when the race officially finishes and while the
# in-game pause menu is on screen (see config.FINISH_RACE_STATES).  It is only a
# confirming signal; the freeze of the race timer is the primary signal.
MENU_RACE_STATE = 4


def _time_value(state: dict) -> int | None:
    value = state.get("time")
    return None if value is None else int(value)


def is_game_paused(state: dict) -> bool:
    """True when the in-game pause menu (or finish screen) reports race_state 4.

    This is intentionally ambiguous: race_state 4 also means the race finished.
    Use :func:`classify_pause` to distinguish a real freeze of the race timer.
    """
    return int(state.get("race_state", -1)) == MENU_RACE_STATE


def classify_pause(first: dict, last: dict) -> str:
    """Classify two consecutive telemetry samples.

    Returns one of:

    * ``"menu_detected"``        — pause menu confirmed: ``race_state`` is the
      menu value and the race timer froze while frames still advanced.
    * ``"unknown_frozen_timer"`` — the timer froze while frames advanced but
      ``race_state`` did not report the menu (pending calibration).
    * ``"frame_stalled"``        — the emulator frame counter stopped (the
      emulator itself is paused, not the in-game menu).
    * ``"running"``              — the race timer is still advancing.
    """
    frame_advanced = int(last.get("frame", -1)) > int(first.get("frame", -1))
    first_time = _time_value(first)
    last_time = _time_value(last)
    time_frozen = (
        first_time is not None and last_time is not None
        and first_time == last_time
    )
    if not frame_advanced:
        return "frame_stalled"
    if time_frozen:
        if int(last.get("race_state", -1)) == MENU_RACE_STATE:
            return "menu_detected"
        return "unknown_frozen_timer"
    return "running"


def _pause_telemetry(first: dict, last: dict, pause_state: str) -> dict:
    return {
        "pause_state": pause_state,
        "frame_before": int(first.get("frame", -1)),
        "frame_after": int(last.get("frame", -1)),
        "time_before": _time_value(first),
        "time_after": _time_value(last),
        "race_state": last.get("race_state"),
        "lap": last.get("lap"),
        "cp": last.get("cp"),
    }


def _diagnostic(state: dict, *, lua_status: str, last_command: str) -> dict:
    """Telemetry block attached to every pause/resume failure."""
    return {
        "frame": state.get("frame"),
        "time": state.get("time"),
        "lap": state.get("lap"),
        "cp": state.get("cp"),
        "race_state": state.get("race_state"),
        "isGoingBackwards": state.get("isGoingBackwards"),
        "terrainType": state.get("terrainType"),
        "lua_status": lua_status,
        "last_command": last_command,
    }


def _tap_start(reader: FixedFrameReader) -> None:
    reader.step_keys(START_MASK, 1, continuous=False)
    reader.release()


def _tap_continue(reader: FixedFrameReader) -> None:
    """Press A, which selects the highlighted "Continue" in the pause menu."""
    reader.step_keys(CONTINUE_MASK, 1, continuous=False)
    reader.release()


def _sample_game_window(reader: FixedFrameReader,
                        seconds: float = 0.32) -> tuple[dict, dict]:
    first = reader.read()
    time.sleep(seconds)
    last = reader.read()
    return first, last


def _finish_pause(first: dict, last: dict, pause_state: str) -> tuple[dict, dict]:
    telemetry = _pause_telemetry(first, last, pause_state)
    print("pause detected:", flush=True)
    for key, value in telemetry.items():
        print(f"  {key}: {value}", flush=True)
    enriched = dict(last)
    enriched["pause_state"] = pause_state
    return first, enriched


def pause_game(reader: FixedFrameReader,
               *, timeout: float = 6.0) -> tuple[dict, dict]:
    """Pause the race through Lua and prove that game time actually stopped.

    Returns the two telemetry samples proving the freeze; ``last`` carries a
    ``pause_state`` key (``"menu_detected"`` or ``"unknown_frozen_timer"``).
    A real failure is only raised when the emulator frame counter stops or the
    Lua bridge stops responding.
    """
    last_seen: dict = {}
    try:
        last_seen = reader.read()
    except (OSError, TimeoutError, RuntimeError) as error:
        raise RuntimeError(
            "Lua bridge stopped responding while checking the pause state. "
            f"Diagnostics: {_diagnostic(last_seen, lua_status='disconnected', last_command='READ')}"
        ) from error

    # Already paused from a previous attempt: confirm the freeze and return.
    try:
        first, last = _sample_game_window(reader)
    except (OSError, TimeoutError, RuntimeError) as error:
        raise RuntimeError(
            "Lua bridge stopped responding while checking the pause state. "
            f"Diagnostics: {_diagnostic(last_seen, lua_status='disconnected', last_command='READ')}"
        ) from error
    last_seen = last
    state = classify_pause(first, last)
    if state in ("menu_detected", "unknown_frozen_timer"):
        return _finish_pause(first, last, state)
    if state == "frame_stalled":
        raise RuntimeError(
            "Emulator frame counter stopped while confirming the pause. "
            f"Diagnostics: {_diagnostic(last, lua_status='responsive', last_command='READ')}"
        )

    _tap_start(reader)
    deadline = time.monotonic() + float(timeout)
    frozen: tuple[dict, dict] | None = None
    while time.monotonic() < deadline:
        try:
            first, last = _sample_game_window(reader)
        except (OSError, TimeoutError, RuntimeError) as error:
            raise RuntimeError(
                "Lua bridge stopped responding while waiting for the pause menu. "
                f"Diagnostics: {_diagnostic(last_seen, lua_status='disconnected', last_command='READ')}"
            ) from error
        last_seen = last
        state = classify_pause(first, last)
        if state == "menu_detected":
            return _finish_pause(first, last, state)
        if state == "unknown_frozen_timer":
            frozen = (first, last)
        elif state == "frame_stalled":
            raise RuntimeError(
                "Emulator frame counter stopped while waiting for the pause menu. "
                f"Diagnostics: {_diagnostic(last, lua_status='responsive', last_command='READ')}"
            )
        time.sleep(0.05)

    if frozen is not None:
        # The timer froze but the menu state could not be confirmed.  Treat it
        # as a pending-calibration pause, never as a silent failure.
        return _finish_pause(frozen[0], frozen[1], "unknown_frozen_timer")

    raise TimeoutError(
        "Could not confirm the in-game pause: the race timer never froze. "
        f"Diagnostics: {_diagnostic(last_seen, lua_status='responsive', last_command='STEP start')}"
    )


def resume_game(reader: FixedFrameReader, *, paused_time: int | None = None,
                timeout: float = 6.0) -> tuple[dict, dict]:
    """Leave the pause menu through Lua and prove that race time advances.

    Sends the Continue action (A) — never Retry or Quit — then verifies the Lua
    bridge is still connected, the frame counter is advancing and the race
    timer is advancing again.
    """
    last_seen: dict = {}
    try:
        last_seen = reader.read()
    except (OSError, TimeoutError, RuntimeError) as error:
        raise RuntimeError(
            "Lua bridge stopped responding before the resume action. "
            f"Diagnostics: {_diagnostic(last_seen, lua_status='disconnected', last_command='READ')}"
        ) from error

    _tap_continue(reader)
    deadline = time.monotonic() + float(timeout)
    while time.monotonic() < deadline:
        try:
            first, last = _sample_game_window(reader)
        except (OSError, TimeoutError, RuntimeError) as error:
            raise RuntimeError(
                "Lua bridge stopped responding while verifying the resume. "
                f"Diagnostics: {_diagnostic(last_seen, lua_status='disconnected', last_command='STEP continue')}"
            ) from error
        last_seen = last
        resumed = (
            int(last["frame"]) > int(first["frame"])
            and _time_value(first) is not None
            and _time_value(last) is not None
            and _time_value(last) > _time_value(first)
        )
        if resumed:
            if paused_time is not None and _time_value(last) < int(paused_time) - 5:
                raise RuntimeError(
                    "Resume selected a restart instead of CONTINUE: race time "
                    f"went from {paused_time} to {_time_value(last)}. "
                    f"Diagnostics: {_diagnostic(last, lua_status='responsive', last_command='STEP continue')}"
                )
            print("resume detected:", flush=True)
            for key, value in {
                "resume_action": "Continue (A)",
                "frame_before": int(first.get("frame", -1)),
                "frame_after": int(last.get("frame", -1)),
                "time_before": _time_value(first),
                "time_after": _time_value(last),
                "race_state_before": first.get("race_state"),
                "race_state_after": last.get("race_state"),
            }.items():
                print(f"  {key}: {value}", flush=True)
            return first, last
        time.sleep(0.05)

    raise TimeoutError(
        "Could not auto-select Continue in the pause menu: the race timer did "
        "not advance after the A tap. Waiting for manual selection instead of "
        "leaving the vehicle stalled. "
        f"Diagnostics: {_diagnostic(last_seen, lua_status='responsive', last_command='STEP continue')}"
    )


def capture_observation(reader: FixedFrameReader) -> np.ndarray:
    frame = reader.capture_gray(size=FRAME_SIZE)
    if frame.shape != OBSERVATION_SHAPE:
        raise RuntimeError(
            f"Unexpected observation shape {frame.shape}, "
            f"expected {OBSERVATION_SHAPE}"
        )
    return frame.astype(np.uint8, copy=False)


def capture_observation_with_frame(reader: FixedFrameReader) -> tuple[np.ndarray, int | None]:
    """Capture an observation and report the emulator frame that produced it.

    The frame is an observation only.  It is used by the deployment timing
    probe to record the real screenshot response frame; the capture path and
    the control flow are identical to :func:`capture_observation`.
    """
    frame, screenshot_frame = reader.capture_gray_timed(size=FRAME_SIZE)
    if frame.shape != OBSERVATION_SHAPE:
        raise RuntimeError(
            f"Unexpected observation shape {frame.shape}, "
            f"expected {OBSERVATION_SHAPE}"
        )
    return frame.astype(np.uint8, copy=False), screenshot_frame


TELEMETRY_FIELDS = (
    "speed",
    "lap",
    "cp",
    "place",
    "time",
    "isGoingBackwards",
    "race_state",
    "terrainType",
)


def telemetry_snapshot(state: dict) -> dict:
    snapshot = {}
    for name in TELEMETRY_FIELDS:
        value = state.get(name)
        snapshot[name] = int(value) if isinstance(value, (int, np.integer)) else value
    snapshot["frame"] = int(state.get("frame", -1))
    return snapshot


def format_masks(masks) -> str:
    counts: dict[int, int] = {}
    for mask in masks:
        counts[int(mask)] = counts.get(int(mask), 0) + 1
    parts = [
        f"{mask_label(mask)}={count}"
        for mask, count in sorted(counts.items(), key=lambda item: -item[1])
    ]
    return ", ".join(parts) if parts else "none"


def write_json(path: str | Path, payload) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    temporary.replace(path)
    return path
