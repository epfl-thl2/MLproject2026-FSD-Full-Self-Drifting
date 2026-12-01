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
DEFAULT_LOCAL_STATE = CHECKPOINT_DIR / "mgba_start.state"
DEFAULT_RL_STATE = PROJECT_DIR / "ReinforceLearning" / "checkpoints" / "mgba_start.state"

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


def read_driving_mask() -> int:
    """Read the teacher's currently held GBA driving buttons from the keyboard."""
    mask = 0
    for button in DRIVING_BUTTONS:
        if _key_down(button):
            mask |= 1 << KEY_BITS[button]
    return mask


def resolve_state_path(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit)
        if not path.exists():
            raise FileNotFoundError(f"Start state not found: {path}")
        return path
    for candidate in (DEFAULT_LOCAL_STATE, DEFAULT_RL_STATE):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "No start state found. Pass --state pointing to an mGBA .state file, "
        f"or place one at {DEFAULT_LOCAL_STATE}."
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
            last_state = self.read()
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

    def wait_for_mgba(self, timeout=CONNECT_TIMEOUT):
        deadline = time.monotonic() + float(timeout)
        last_error = None
        while time.monotonic() < deadline:
            try:
                self.client = socket.create_connection(
                    (self.host, self.port), timeout=min(1.0, self.timeout)
                )
                self.client.settimeout(self.timeout)
                self.client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.buffer = b""
                return
            except OSError as error:
                last_error = error
                time.sleep(0.1)
        raise TimeoutError(
            f"Could not connect to the mGBA Lua listener at "
            f"{self.host}:{self.port}: {last_error}"
        )

def open_bridge(
    state_path: str | Path,
    host: str = HOST,
    port: int = PORT,
    connect_timeout: float = CONNECT_TIMEOUT,
    screenshot_path: str | Path = SCREENSHOT_PATH,
    auto_load_lua: bool = False,
) -> FixedFrameReader:
    """Start the Python listener and generate the matching mGBA Lua script."""
    state_path = Path(state_path).resolve()
    screenshot_path = Path(screenshot_path).resolve()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    screenshot_path.parent.mkdir(parents=True, exist_ok=True)
    macos = platform.system() == "Darwin"
    reader_class = MacFixedFrameReader if macos else FixedFrameReader
    reader = reader_class(host=host, port=port, screenshot_path=screenshot_path)
    reader.start()
    lua_path = observation.write_lua_bridge(
        path=LUA_PATH,
        host=host,
        port=reader.port,
        state_path=state_path,
        screenshot_path=screenshot_path,
        listen=macos,
    )
    if macos:
        print(f"Waiting for mGBA Lua listener on {reader.host}:{reader.port}", flush=True)
    else:
        print(f"Listening on {reader.host}:{reader.port}", flush=True)
    print("Load this script in mGBA: Tools > Scripting", flush=True)
    print(f"Lua script: {lua_path}", flush=True)
    print(f"Start state: {state_path}", flush=True)
    if auto_load_lua:
        automatic.load_mgba_script(lua_path)
    reader.wait_for_mgba(timeout=connect_timeout)
    automatic.focus_mgba()
    return reader


def is_valid_start_state(state: dict) -> bool:
    """Accept known race states plus the prestart lap sentinel transition."""
    race_state = int(state.get("race_state", -1))
    lap = state.get("lap")
    return race_state in (113, 115, 117) or (race_state == 81 and lap == 2005)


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


def capture_observation(reader: FixedFrameReader) -> np.ndarray:
    frame = reader.capture_gray(size=FRAME_SIZE)
    if frame.shape != OBSERVATION_SHAPE:
        raise RuntimeError(
            f"Unexpected observation shape {frame.shape}, "
            f"expected {OBSERVATION_SHAPE}"
        )
    return frame.astype(np.uint8, copy=False)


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
