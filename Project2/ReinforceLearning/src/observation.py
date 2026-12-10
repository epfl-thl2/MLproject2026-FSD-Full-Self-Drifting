"""Read mGBA telemetry through a local Lua TCP bridge.

Run test2.py, then load state_reader.lua in mGBA Tools > Scripting.
The fixed-frame path injects emulator keys through Lua rather than OS keyboard
events, polls real emulator frame numbers, and uses explicit state save/load.
This reads track ID/progress/terrain, not a full map, position or heading.

Sources:
https://mgba.io/docs/scripting.html
https://github.com/mgba-emu/mgba/blob/0.10.5/src/script/engines/lua.c
https://github.com/openai/retro/blob/master/src/memory.cpp
Reference/MarioKartSuperCircuit-GbAdvance/data.json
"""

import ctypes
import hashlib
import json
import socket
import struct
import time
from ctypes import wintypes
from pathlib import Path

import numpy as np

import config


def decode_value(raw, dtype):
    """Decode bytes using Retro's integer, BCD and mixed-endian conventions."""
    width = int(dtype[-1])
    if len(raw) != width:
        raise ValueError(f"Expected {width} bytes for {dtype}, got {len(raw)}")
    endian, representation = dtype[:-2], dtype[-2]
    if endian == "><":
        order = list(range(width // 2, width)) + list(range(width // 2))
    elif endian == "<>":
        order = list(range(width // 2 - 1, -1, -1)) + list(range(width - 1, width // 2 - 1, -1))
    elif endian == ">":
        order = list(reversed(range(width)))
    elif endian in ("<", "|", "="):
        order = list(range(width))  # GBA and the reference Windows host are little-endian.
    else:
        raise ValueError(f"Unsupported byte order: {dtype}")

    value, place = 0, 1
    for index in order:
        byte = raw[index]
        if representation == "d":
            digit, base = (byte & 15) % 10 + ((byte >> 4) % 10) * 10, 100
        elif representation == "n":
            digit, base = (byte & 15) % 10, 10
        elif representation in ("u", "i"):
            digit, base = byte, 256
        else:
            raise ValueError(f"Unsupported representation: {dtype}")
        value += digit * place
        place *= base
    if representation == "i" and value >= 1 << (8 * width - 1):
        value -= 1 << (8 * width)
    return value


def schema_id(fields):
    """Identify the address/type list so an old Lua script cannot silently match."""
    return hashlib.sha256(repr(list(fields.items())).encode()).hexdigest()[:12]


def parse_packet(line, fields=config.MEMORY_FIELDS):
    """Return decoded values plus original bytes from one complete snapshot."""
    parts = line.decode("ascii").strip().split("\t")
    if len(parts) != 7 + len(fields) or parts[:2] != ["MKSC1", schema_id(fields)]:
        raise ValueError("Telemetry format differs; regenerate and reload state_reader.lua.")
    state = {
        "request_id": int(parts[2]), "generation": int(parts[3]),
        "frame": int(parts[4]), "game_code": parts[5],
        "keys": int(parts[6]), "raw": {}, "received_at": time.monotonic(),
    }
    for (name, (_, dtype)), hex_bytes in zip(fields.items(), parts[7:]):
        raw = bytes.fromhex(hex_bytes)
        state["raw"][name] = raw
        state[name] = decode_value(raw, dtype)
    return state


def checkpoint_span(state):
    """Return the configured span; unknown track IDs remain unknown."""
    return config.CHECKPOINT_SPAN_OVERRIDE or config.CHECKPOINT_SPANS.get(state["track"])


def race_progress(state):
    """Raw unwrapped checkpoint index; None means uncalibrated data.

    This is only a candidate value. It is NOT monotonic across a lap boundary:
    the game increments ``lap`` a few frames before resetting ``cp``, so
    ``(lap=1, cp=28)`` computes ``1 * span + 28`` and credits a lap that has not
    been driven. Use :class:`RaceProgressTracker` for reward, curriculum and
    logging; keep this helper for raw diagnostics only.
    """
    span = checkpoint_span(state)
    if span is None or not 0 <= state["lap"] <= config.TOTAL_LAPS:
        return None
    if not 0 <= state["cp"] < span:
        return None
    return state["lap"] * span + state["cp"]


class RaceProgressTracker:
    """Accumulate lap-aware progress from confirmed lap and gate events.

    ``race_progress()`` mis-scores the frame window where the lap counter has
    advanced but the checkpoint number still holds the previous lap's value.
    A teacher trace shows the sequence ``(0, 28) -> (1, 28) -> (1, 0) -> (1, 4)``
    where only the third reading is the real start of lap 1.

    The tracker keeps the last accepted ``(lap, cp)`` pair. On a lap change it
    records the checkpoint number belonging to the finished lap and, until a
    reading arrives that is clearly smaller, reports the new lap's start. This
    also covers samplers that skip the intermediate frames entirely.
    """

    def __init__(self, span=None):
        self.span = span
        self.reset(span=span)

    def reset(self, span=None):
        """Clear the event history; keep a known span if none is supplied."""
        if span is not None:
            self.span = span
        self.lap = None
        self.cp = None
        self.progress = None
        self.lap_events = 0
        self.gate_events = 0
        self._stale_cp = None

    def _resolve_span(self, state):
        if self.span is not None:
            return self.span
        span = checkpoint_span(state)
        if span is not None:
            self.span = span
        return span

    def update(self, state):
        """Feed one telemetry snapshot; return accumulated progress or None."""
        span = self._resolve_span(state)
        if span is None:
            return None
        lap = state.get("lap")
        cp = state.get("cp")
        if lap is None or cp is None:
            return self.progress
        lap, cp = int(lap), int(cp)
        if not 0 <= lap <= config.TOTAL_LAPS or not 0 <= cp < span:
            return self.progress

        if self.lap is None:
            self.lap, self.cp = lap, cp
            self.progress = lap * span + cp
            return self.progress

        if lap > self.lap:
            # The lap counter moved before the checkpoint number reset.
            self._stale_cp = self.cp
            self.lap, self.cp = lap, 0
            self.progress = lap * span
            self.lap_events += 1
        elif lap < self.lap:
            # Rewound across the line (reverse) or the race was restarted.
            self.lap, self.cp = lap, 0
            self.progress = lap * span

        if self._stale_cp:
            if cp >= self._stale_cp:
                # Still the previous lap's carry-over checkpoint number.
                return self.progress
            self._stale_cp = None

        if cp != self.cp:
            self.gate_events += 1
        self.cp = cp
        self.progress = self.lap * span + cp
        return self.progress


def _signed_speed(raw):
    """Decode a raw speed field that may arrive as unsigned 16-bit."""
    raw = int(raw or 0)
    return raw - 65536 if raw >= 32768 else raw


def observation_features(state, progress=None, no_progress_seconds=0.0):
    """Return the scalar observation vector that accompanies the frame.

    The CNN only sees pixels, so it cannot distinguish standing still from
    800 km/h, nor learn where it is on the course. These six normalised values
    are concatenated with the visual features instead.
    """
    speed = _signed_speed(state.get("speed", 0))
    heading = float(state.get("isGoingBackwards", 0) or 0)
    lap = state.get("lap", 0)
    # Before the start line the lap field holds a nonsense value (2005).
    lap = (
        int(lap)
        if isinstance(lap, int) and 0 <= lap <= config.TOTAL_LAPS
        else 0
    )
    gate_progress = 0.0 if progress is None else float(progress)
    stalled = float(no_progress_seconds) / config.REFERENCE_REWARD[
        "no_progress_seconds"
    ]
    values = (
        max(-1.0, min(2.0, speed / config.SPEED_NORM)),
        max(0.0, min(1.0, heading / 24.0)),
        max(0.0, min(1.0, gate_progress / config.MAX_RACE_PROGRESS)),
        max(0.0, min(1.0, lap / config.TOTAL_LAPS)),
        max(0.0, min(1.0, float(state.get("time", 0) or 0) / config.TIME_NORM)),
        max(0.0, min(1.0, stalled)),
    )
    return np.asarray(values, dtype=np.float32)


def progress_report(tracker):
    """Summarise a tracker for episode-level training and evaluation logs."""
    if tracker is None:
        return {}
    return {
        "progress": tracker.progress,
        "lap": tracker.lap,
        "cp": tracker.cp,
        "lap_events": tracker.lap_events,
        "gate_events": tracker.gate_events,
    }


def write_lua_bridge(path=config.LUA_PATH, host=config.HOST, port=config.PORT,
                     fields=config.MEMORY_FIELDS, state_path=config.MGBA_STATE_PATH,
                     screenshot_path=config.SCREENSHOT_PATH, listen=False,
                     initial_state_path=None, session_token=None,
                     socket_lifetime_check=False):
    """Generate the mGBA side from config, keeping addresses in one place.

    ``session_token`` is embedded in the script and returned by HELLO so a new
    Python process can prove it is talking to this exact generated script, not
    to a stale Lua from an earlier run.
    """
    state_path = Path(state_path)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    if (initial_state_path is not None
            and state_path.resolve() == Path(initial_state_path).resolve()):
        raise ValueError(
            "Lua runtime state must be separate from the read-only source state"
        )
    screenshot_path = Path(screenshot_path)
    screenshot_path.parent.mkdir(parents=True, exist_ok=True)
    if session_token is None:
        session_token = hashlib.sha256(
            f"{host}:{port}|{state_path}|{initial_state_path}|{time.time_ns()}"
            .encode("utf-8")
        ).hexdigest()[:16]
    if not str(session_token).replace("_", "").isalnum():
        raise ValueError("session_token must be a plain alphanumeric token")
    rows = [f"    {{0x{address:08X}, {int(dtype[-1])}}},"
            for address, dtype in fields.values()]
    script = LUA_TEMPLATE.replace("@FIELDS@", "\n".join(rows))
    script = script.replace("@SOCKET_LIFETIME@", LUA_SOCKET_LIFETIME)
    script = script.replace("@SOCKET_LIFETIME_CHECK@",
                            LUA_SOCKET_LIFETIME_CHECK if socket_lifetime_check else "")
    script = script.replace("@HOST@", host).replace("@PORT@", str(port))
    script = script.replace("@SCHEMA@", schema_id(fields))
    script = script.replace("@STATE_PATH@", json.dumps(state_path.as_posix()))
    initial_state = (
        "nil" if initial_state_path is None
        else json.dumps(Path(initial_state_path).resolve().as_posix())
    )
    script = script.replace("@INITIAL_STATE_PATH@", initial_state)
    script = script.replace("@SESSION_TOKEN@", json.dumps(str(session_token)))
    script = script.replace("@SCREENSHOT_PATH@", json.dumps(screenshot_path.as_posix()))
    socket_setup = LUA_LISTEN_SETUP if listen else LUA_CONNECT_SETUP
    socket_setup = socket_setup.replace("@HOST@", host).replace("@PORT@", str(port))
    script = script.replace("@SOCKET_SETUP@", socket_setup)
    Path(path).write_text(script, encoding="utf-8")
    return Path(path)


class ObservationReader:
    """Python TCP listener. Each read requests a new frame-end RAM snapshot."""

    def __init__(self, host=config.HOST, port=config.PORT, timeout=config.READ_TIMEOUT,
                 fields=None, screenshot_path=config.SCREENSHOT_PATH):
        self.host, self.port, self.timeout = host, port, timeout
        self.fields = dict(config.MEMORY_FIELDS if fields is None else fields)
        self.screenshot_path = Path(screenshot_path)
        self.server = self.client = None
        self.buffer = b""
        self.request_id = 0
        # Bridge-recovery bookkeeping.
        self.session_token = None
        self.reconnect_count = 0
        self.last_completed = None       # last SAVE/LOAD that was acknowledged
        self.reconnect_attempts = 3
        self.reconnect_delay = 0.2

    def start(self):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.server.bind((self.host, self.port))
            self.server.listen(1)
        except OSError:
            self.close()
            raise
        self.port = self.server.getsockname()[1]
        return self

    def wait_for_mgba(self, timeout=config.CONNECT_TIMEOUT):
        """Wait while the user loads Lua; mGBA initiates the local connection."""
        self.server.settimeout(timeout)
        self.client, _ = self.server.accept()
        self.client.settimeout(self.timeout)
        self.client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.buffer = b""

    def _send(self, command):
        """Send one command and return its request id."""
        self.request_id += 1
        self.client.sendall(f"{command} {self.request_id}\n".encode("ascii"))
        return self.request_id

    def _send_path(self, command, path):
        """Send an operation with an absolute UTF-8 path payload."""
        path = str(Path(path).resolve())
        if "\n" in path or "\r" in path:
            raise ValueError("State path must not contain newlines")
        self.request_id += 1
        message = f"{command} {self.request_id} {path}\n"
        self.client.sendall(message.encode("utf-8"))
        return self.request_id

    def _receive(self, request_id):
        """Read one matching snapshot, acknowledgement or error line."""
        deadline = time.monotonic() + self.timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("No mGBA response; check Lua and emulator pause state.")
            if b"\n" not in self.buffer:
                self.client.settimeout(remaining)
                chunk = self.client.recv(8192)
                if not chunk:
                    raise ConnectionError("mGBA disconnected. Restart test2.py and reload Lua.")
                self.buffer += chunk
                continue
            line, self.buffer = self.buffer.split(b"\n", 1)
            text = line.decode("ascii", errors="replace").strip()
            if not text:
                continue
            parts = text.split(" ")
            if text.startswith("MKSC1\t") or text.startswith("MKSC1 "):
                state = parse_packet(line, self.fields)
                if state["request_id"] == request_id:
                    return state
                continue
            if text.startswith("MKSC_ACK "):
                if len(parts) < 4:
                    raise ValueError(f"Malformed mGBA acknowledgement: {text}")
                response_id, command, generation = int(parts[1]), parts[2], int(parts[3])
                if response_id == request_id:
                    response = {
                        "request_id": response_id,
                        "command": command,
                        "generation": generation,
                    }
                    if len(parts) > 4:
                        response["payload"] = parts[4]
                    return response
                continue
            if text.startswith("MKSC_ERR "):
                if len(parts) < 3:
                    raise RuntimeError(f"Malformed mGBA error: {text}")
                response_id = int(parts[1])
                if response_id == request_id:
                    reason = " ".join(parts[2:])
                    raise RuntimeError(f"mGBA command failed: {reason}")
                continue
            raise ValueError(f"Unexpected mGBA response: {text}")

    @staticmethod
    def _atomic_path(path):
        """Reject delimiters that would break the tab-separated Lua command."""
        text = str(Path(path).resolve())
        if any(character in text for character in ("\n", "\r", "\t")):
            raise ValueError("Atomic command paths must not contain tabs or newlines")
        return text

    def _send_atomic_line(self, build):
        self.request_id += 1
        request = self.request_id
        self.client.sendall(build(request).encode("utf-8"))
        return request

    def _receive_atomic(self, request, command):
        state = self._receive(request)
        acknowledgement = self._receive(request)
        if acknowledgement.get("command") != command:
            raise RuntimeError(
                f"Unexpected atomic acknowledgement: {acknowledgement.get('command')}"
            )
        if state["generation"] != acknowledgement["generation"]:
            raise RuntimeError("mGBA reset during an atomic command")
        return state, acknowledgement

    def atomic_capture(self, state_path, shot_path):
        """Save state, screenshot and telemetry in one Lua frame callback."""
        state = self._atomic_path(state_path)
        shot = self._atomic_path(shot_path)
        request = self._send_atomic_line(
            lambda rid: f"ATOMIC_CAPTURE\t{rid}\t{shot}\t{state}\n"
        )
        return self._receive_atomic(request, "ATOMIC_CAPTURE")

    def atomic_load(self, state_path, mask, hold_frames, shot_path):
        """Load state, arm a key hold and capture telemetry in one callback."""
        state = self._atomic_path(state_path)
        shot = self._atomic_path(shot_path)
        request = self._send_atomic_line(
            lambda rid: (
                f"ATOMIC_LOAD\t{rid}\t{int(mask)}\t{int(hold_frames)}\t{shot}\t{state}\n"
            )
        )
        return self._receive_atomic(request, "ATOMIC_LOAD")

    def atomic_step(self, start_frame, frames, mask, shot_path):
        """Arm one exact-frame action; fail loudly if Python missed the boundary."""
        shot = self._atomic_path(shot_path)
        start_frame = int(start_frame)
        frames = int(frames)
        request = self._send_atomic_line(
            lambda rid: (
                f"ATOMIC_STEP\t{rid}\t{start_frame}\t{frames}\t{int(mask)}\t{shot}\n"
            )
        )
        started = self._receive(request)
        if started.get("command") != "ATOMIC_STEP":
            raise RuntimeError(f"Atomic step did not arm: {started}")
        state, acknowledgement = self._receive_atomic(request, "ATOMIC_STEP")
        armed_frame = int(state["frame"]) - frames
        return state, acknowledgement, armed_frame

    def atomic_sequence(self, state_path, result_path, shot_dir, actions,
                        initial_mask=0):
        """Run exact-frame actions inside Lua, independent of Python timing."""
        state = self._atomic_path(state_path)
        result = self._atomic_path(result_path)
        directory = self._atomic_path(shot_dir)
        encoded = ",".join(
            f"{int(mask)}:{int(frames)}" for mask, frames in actions
        )
        if not encoded:
            raise ValueError("atomic_sequence requires at least one action")
        request = self._send_atomic_line(
            lambda rid: (
                f"ATOMIC_SEQUENCE\t{rid}\t{state}\t{result}\t{directory}\t"
                f"{int(initial_mask)}\t{encoded}\n"
            )
        )
        started = self._receive(request)
        finished = self._receive(request)
        if started.get("command") != "ATOMIC_SEQUENCE":
            raise RuntimeError(f"Atomic sequence did not start: {started}")
        if finished.get("command") != "ATOMIC_SEQUENCE_DONE":
            raise RuntimeError(f"Atomic sequence did not finish: {finished}")
        if started["generation"] != finished["generation"]:
            raise RuntimeError("mGBA reset during an atomic sequence")
        return started, finished

    def read(self):
        """Request one decoded telemetry snapshot, reconnecting if the bridge drops.

        ``READ`` is retryable: when the socket fails we reconnect to the same
        listener, re-run HELLO and return a fresh snapshot.
        """
        try:
            return self._read_raw()
        except (ConnectionError, OSError) as error:
            return self._recover(error)

    def _read_raw(self):
        """Send READ without any reconnect handling (used inside STEP polling)."""
        return self._receive(self._send("READ"))

    def reconnect(self):
        """Re-establish the bridge and return a fresh READ snapshot.

        The base connect-mode bridge cannot be re-established without reloading
        the Lua script; the macOS listen-mode reader overrides this method.
        """
        raise RuntimeError(
            "Bridge reconnection is not supported in connect mode; reload the "
            "generated Lua script in mGBA."
        )

    def _recover(self, original_error):
        """Reconnect (with limited attempts) and return a fresh READ snapshot."""
        last_error = original_error
        for attempt in range(1, self.reconnect_attempts + 1):
            print(
                f"BRIDGE RECONNECTING (attempt {attempt}/{self.reconnect_attempts})",
                flush=True,
            )
            try:
                state = self.reconnect()
            except (OSError, RuntimeError, TimeoutError, ValueError) as error:
                last_error = error
                time.sleep(self.reconnect_delay)
                continue
            self.reconnect_count += 1
            print("BRIDGE RECONNECTED", flush=True)
            return state
        print("BRIDGE ERROR", flush=True)
        raise RuntimeError(
            f"Bridge reconnection failed after {self.reconnect_attempts} attempts "
            f"({last_error}). Original error: {original_error}."
        ) from original_error

    def step_input(self, keys, frames, start_frame=None):
        """Hold a key mask for an exact number of real emulator frames."""
        frames = int(frames)
        if frames < 1:
            raise ValueError("frames must be positive")
        if start_frame is None:
            start_frame = self.read()["frame"]
        start_frame = int(start_frame)
        acknowledgement = self._receive(self._send(
            f"STEP {int(keys)} {frames}"
        ))
        target_frame = start_frame + frames
        deadline = time.monotonic() + max(
            self.timeout,
            frames / config.FPS + self.timeout,
        )
        last_state = None
        try:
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
                    raise RuntimeError(
                        "mGBA reset while a fixed-frame action was running"
                    )
                if last_state["frame"] >= target_frame:
                    break
            else:
                actual = None if last_state is None else last_state["frame"]
                raise TimeoutError(
                    "Timed out waiting for fixed-frame input to finish: "
                    f"target={target_frame}, actual={actual}"
                )
        finally:
            try:
                self._receive(self._send("RELEASE"))
            except (OSError, RuntimeError, TimeoutError, ValueError):
                if last_state is not None and last_state["frame"] >= target_frame:
                    raise
        return last_state

    def ping(self):
        """Check that the Lua bridge is still processing commands (retryable)."""
        try:
            return self._receive(self._send("PING"))
        except (ConnectionError, OSError) as error:
            return self._recover(error)

    def _state_command(self, command, path=None):
        """Send a non-retryable state command and record its completion.

        SAVE/LOAD must never be retried blindly: if the bridge drops before the
        acknowledgement, the operation may already have completed on the
        emulator side.  We record the outcome and raise a clear error instead of
        resending and risking a duplicate save/load.
        """
        try:
            if path is None:
                ack = self._receive(self._send(command))
            else:
                ack = self._receive(self._send_path(command, path))
        except (ConnectionError, OSError) as error:
            raise RuntimeError(
                f"{command} completion unknown: the bridge dropped before the "
                "acknowledgement arrived. The operation may already have "
                "completed; not retrying to avoid a duplicate. ({error})"
            ) from error
        self.last_completed = command
        return ack

    def save_state(self):
        """Save the current emulator state to config.MGBA_STATE_PATH."""
        return self._state_command("SAVE")

    def load_state(self):
        """Load config.MGBA_STATE_PATH without sending game controls."""
        return self._state_command("LOAD")

    def save_state_path(self, path):
        """Save emulator state to a caller-selected path."""
        return self._state_command("SAVE_PATH", path)

    def load_state_path(self, path):
        """Load emulator state from a caller-selected path."""
        return self._state_command("LOAD_PATH", path)

    def read_screenshot(self):
        """Ask mGBA to write its native 240x160 frame to config.SCREENSHOT_PATH."""
        previous = (self.screenshot_path.stat().st_mtime_ns
                    if self.screenshot_path.exists() else 0)
        response = self._receive(self._send("SHOT"))
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            if (self.screenshot_path.exists()
                    and self.screenshot_path.stat().st_mtime_ns != previous):
                return response
            time.sleep(0.005)
        raise TimeoutError("mGBA acknowledged SHOT but did not update the screenshot")

    @staticmethod
    def screenshot_frame(response):
        """Emulator frame that produced a screenshot, or None if unknown.

        The Lua bridge appends the frame to the SHOT acknowledgement.  A bridge
        that was loaded from an older script answers without the frame; the
        value is then reported as unknown instead of being guessed.
        """
        payload = str((response or {}).get("payload", ""))
        try:
            return int(payload)
        except ValueError:
            return None

    def read_effective_frame(self):
        """Frame on which the last step keys were first applied by keysRead.

        Returns ``{"frame": int | None, "mask": int | None}``.  The values are
        observations only: the reader never changes the control flow because of
        this query.
        """
        response = self._receive(self._send("EFFECTIVE"))
        payload = str(response.get("payload", ""))
        frame_text, _, mask_text = payload.partition(":")
        try:
            frame = int(frame_text)
        except ValueError:
            frame = None
        try:
            mask = int(mask_text)
        except ValueError:
            mask = None
        return {"frame": frame, "mask": mask}

    def wait_for_screenshot(self, path, previous_mtime_ns=0, timeout=None):
        """Wait for a screenshot written by an atomic Lua command."""
        path = Path(path)
        deadline = time.monotonic() + float(timeout or self.timeout)
        while time.monotonic() < deadline:
            if path.exists() and path.stat().st_mtime_ns != previous_mtime_ns:
                return path
            time.sleep(0.005)
        raise TimeoutError(f"mGBA did not update atomic screenshot {path}")

    def capture_rgb_from(self, path, previous_mtime_ns=0):
        """Read a native screenshot produced by an atomic Lua command."""
        path = self.wait_for_screenshot(path, previous_mtime_ns)
        try:
            from PIL import Image
        except ImportError as error:
            raise RuntimeError("Pillow is required to read mGBA screenshots") from error
        with Image.open(path) as image:
            return np.asarray(image.convert("RGB"), dtype=np.uint8).copy()

    def capture_gray_from(self, path, size=config.FRAME_SIZE, previous_mtime_ns=0):
        """Read and normalize an atomic screenshot with the shared pipeline."""
        return resize_nearest(
            rgb_to_gray(self.capture_rgb_from(path, previous_mtime_ns)), size
        )

    def capture_rgb(self):
        """Return the native mGBA frame as an RGB array."""
        self.read_screenshot()
        try:
            from PIL import Image
        except ImportError as error:
            raise RuntimeError("Pillow is required to read mGBA screenshots") from error
        with Image.open(self.screenshot_path) as image:
            return np.asarray(image.convert("RGB"), dtype=np.uint8).copy()

    def capture_gray(self, size=config.FRAME_SIZE):
        """Return a resized grayscale observation from the native mGBA frame."""
        return resize_nearest(rgb_to_gray(self.capture_rgb()), size)

    def capture_gray_timed(self, size=config.FRAME_SIZE):
        """Return the observation together with the frame that produced it.

        The screenshot frame is an observation only; the capture path and the
        control flow are identical to :meth:`capture_gray`.
        """
        response = self.read_screenshot()
        try:
            from PIL import Image
        except ImportError as error:
            raise RuntimeError("Pillow is required to read mGBA screenshots") from error
        with Image.open(self.screenshot_path) as image:
            rgb = np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
        return (
            resize_nearest(rgb_to_gray(rgb), size),
            self.screenshot_frame(response),
        )

    def close(self):
        for connection in (self.client, self.server):
            if connection is not None:
                connection.close()
        self.client = self.server = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *_):
        self.close()


class _BitmapInfoHeader(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class _BitmapInfo(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", _BitmapInfoHeader),
        ("bmiColors", wintypes.DWORD * 3),
    ]


def rgb_to_gray(frame):
    """Convert an RGB uint8 image to luminance without extra image libraries."""
    frame = np.asarray(frame, dtype=np.uint16)
    gray = (77 * frame[..., 0] + 150 * frame[..., 1] + 29 * frame[..., 2]) >> 8
    return gray.astype(np.uint8)


def resize_nearest(frame, size=config.FRAME_SIZE):
    """Resize a 2-D image to (width, height) using nearest-neighbour sampling."""
    width, height = int(size[0]), int(size[1])
    source_height, source_width = frame.shape[:2]
    if width <= 0 or height <= 0:
        raise ValueError("Frame size must be positive")
    y_index = np.minimum(np.arange(height) * source_height // height,
                         source_height - 1)
    x_index = np.minimum(np.arange(width) * source_width // width,
                         source_width - 1)
    return frame[y_index[:, None], x_index[None, :]]


def max_frames(first, second):
    """Combine two equal-shaped frames with element-wise maximum."""
    if first.shape != second.shape:
        raise ValueError("Frames must have the same shape")
    return np.maximum(first, second)


def save_bmp(path, rgb):
    """Save an RGB array as a 24-bit BMP for visual debugging."""
    rgb = np.asarray(rgb, dtype=np.uint8)
    height, width = rgb.shape[:2]
    row_size = (width * 3 + 3) & ~3
    padding = b"\x00" * (row_size - width * 3)
    rows = []
    for y in range(height - 1, -1, -1):
        rows.append(rgb[y, :, ::-1].tobytes() + padding)
    pixels = b"".join(rows)
    file_header = struct.pack("<2sIHHI", b"BM", 54 + len(pixels), 0, 0, 54)
    dib_header = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24,
                             0, len(pixels), 0, 0, 0, 0)
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(file_header + dib_header + pixels)
    return output


def clear_temp_screenshots():
    """Remove only PNG frames generated by the mGBA screenshot bridge."""
    directory = config.SCREENSHOT_PATH.parent
    if not directory.exists():
        return []
    removed = []
    for path in directory.glob("mgba_frame*.png"):
        if path.is_file():
            path.unlink()
            removed.append(path)
    return removed


class ScreenCapture:
    """Capture the visible mGBA game viewport using the Windows GDI."""

    SRCCOPY = 0x00CC0020
    CAPTUREBLT = 0x40000000
    PW_RENDERFULLCONTENT = 0x00000002
    BI_RGB = 0
    DIB_RGB_COLORS = 0

    def __init__(self, title_parts=config.CAPTURE_WINDOW_TITLE):
        if not hasattr(ctypes, "windll"):
            raise RuntimeError("ScreenCapture requires Windows")
        self.title_parts = tuple(part.lower() for part in title_parts)
        self.user32 = ctypes.windll.user32
        self.gdi32 = ctypes.windll.gdi32
        self._configure_prototypes()

    def _configure_prototypes(self):
        """Set Win64-safe handle return types; ctypes defaults can truncate them."""
        self.user32.EnumWindows.restype = wintypes.BOOL
        self.user32.IsWindowVisible.argtypes = [wintypes.HWND]
        self.user32.IsWindowVisible.restype = wintypes.BOOL
        self.user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        self.user32.GetWindowTextLengthW.restype = ctypes.c_int
        self.user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.user32.GetWindowTextW.restype = ctypes.c_int
        self.user32.GetDC.argtypes = [wintypes.HWND]
        self.user32.GetDC.restype = ctypes.c_void_p
        self.user32.ReleaseDC.argtypes = [wintypes.HWND, ctypes.c_void_p]
        self.user32.ReleaseDC.restype = ctypes.c_int
        self.user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        self.user32.GetClientRect.restype = wintypes.BOOL
        self.user32.PrintWindow.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.UINT]
        self.user32.PrintWindow.restype = wintypes.BOOL
        self.user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        self.user32.ClientToScreen.restype = wintypes.BOOL
        self.gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
        self.gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
        self.gdi32.CreateCompatibleBitmap.argtypes = [
            ctypes.c_void_p, wintypes.INT, wintypes.INT,
        ]
        self.gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
        self.gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.gdi32.SelectObject.restype = ctypes.c_void_p
        self.gdi32.BitBlt.argtypes = [
            ctypes.c_void_p, wintypes.INT, wintypes.INT, wintypes.INT, wintypes.INT,
            ctypes.c_void_p, wintypes.INT, wintypes.INT, wintypes.DWORD,
        ]
        self.gdi32.BitBlt.restype = wintypes.BOOL
        self.gdi32.GetDIBits.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
            ctypes.c_void_p, ctypes.POINTER(_BitmapInfo), wintypes.UINT,
        ]
        self.gdi32.GetDIBits.restype = ctypes.c_int
        self.gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
        self.gdi32.DeleteObject.restype = wintypes.BOOL
        self.gdi32.DeleteDC.argtypes = [ctypes.c_void_p]
        self.gdi32.DeleteDC.restype = wintypes.BOOL

    def find_window(self):
        """Return the visible mGBA game window handle."""
        windows = []

        def callback(hwnd, _):
            if not self.user32.IsWindowVisible(hwnd):
                return True
            length = self.user32.GetWindowTextLengthW(hwnd)
            if length:
                title = ctypes.create_unicode_buffer(length + 1)
                self.user32.GetWindowTextW(hwnd, title, length + 1)
                normalized = title.value.lower()
                if all(part in normalized for part in self.title_parts):
                    windows.append(hwnd)
            return True

        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        self.user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
        if not self.user32.EnumWindows(callback_type(callback), 0) and not windows:
            raise RuntimeError("Could not enumerate mGBA windows")
        if not windows:
            raise RuntimeError(
                f"Could not find a visible window matching {self.title_parts}"
            )
        return windows[0]

    def _capture_client_bgra(self):
        """Capture the window client area as a top-down BGRA array."""
        hwnd = self.find_window()
        rect = wintypes.RECT()
        if not self.user32.GetClientRect(hwnd, ctypes.byref(rect)):
            raise ctypes.WinError()
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width <= 0 or height <= 0:
            raise RuntimeError("mGBA client area is empty")

        window_dc = self.user32.GetDC(hwnd)
        if not window_dc:
            raise ctypes.WinError()
        memory_dc = self.gdi32.CreateCompatibleDC(window_dc)
        bitmap = self.gdi32.CreateCompatibleBitmap(window_dc, width, height)
        if not memory_dc or not bitmap:
            if bitmap:
                self.gdi32.DeleteObject(bitmap)
            if memory_dc:
                self.gdi32.DeleteDC(memory_dc)
            self.user32.ReleaseDC(hwnd, window_dc)
            raise ctypes.WinError()
        previous = self.gdi32.SelectObject(memory_dc, bitmap)
        screen_dc = None
        try:
            info = _BitmapInfo()
            info.bmiHeader.biSize = ctypes.sizeof(_BitmapInfoHeader)
            info.bmiHeader.biWidth = width
            info.bmiHeader.biHeight = -height
            info.bmiHeader.biPlanes = 1
            info.bmiHeader.biBitCount = 32
            info.bmiHeader.biCompression = self.BI_RGB
            buffer = ctypes.create_string_buffer(width * height * 4)

            self.user32.PrintWindow(hwnd, memory_dc, self.PW_RENDERFULLCONTENT)
            lines = self.gdi32.GetDIBits(
                memory_dc, bitmap, 0, height, buffer, ctypes.byref(info),
                self.DIB_RGB_COLORS,
            )
            if lines == 0:
                raise ctypes.WinError()
            bgra = np.frombuffer(buffer, dtype=np.uint8).reshape(height, width, 4).copy()

            # Qt/OpenGL windows sometimes print as a blank surface. In that case
            # copy from the screen DC while mGBA is in the foreground.
            if np.ptp(bgra[:, :, :3]) <= 2:
                screen_dc = self.user32.GetDC(None)
                origin = wintypes.POINT(0, 0)
                if screen_dc and self.user32.ClientToScreen(hwnd, ctypes.byref(origin)):
                    if self.gdi32.BitBlt(
                        memory_dc, 0, 0, width, height, screen_dc, origin.x, origin.y,
                        self.SRCCOPY | self.CAPTUREBLT,
                    ):
                        lines = self.gdi32.GetDIBits(
                            memory_dc, bitmap, 0, height, buffer, ctypes.byref(info),
                            self.DIB_RGB_COLORS,
                        )
                        if lines:
                            bgra = np.frombuffer(
                                buffer, dtype=np.uint8
                            ).reshape(height, width, 4).copy()
            return bgra
        finally:
            if previous:
                self.gdi32.SelectObject(memory_dc, previous)
            self.gdi32.DeleteObject(bitmap)
            self.gdi32.DeleteDC(memory_dc)
            if screen_dc:
                self.user32.ReleaseDC(None, screen_dc)
            self.user32.ReleaseDC(hwnd, window_dc)

    @staticmethod
    def _crop_game_viewport(rgb):
        """Trim black letterboxing and keep the GBA's 3:2 viewport."""
        height, width = rgb.shape[:2]
        mask = np.any(rgb > 8, axis=2)
        row_counts = mask.sum(axis=1)
        col_counts = mask.sum(axis=0)
        rows = np.flatnonzero(row_counts > max(1, width // 100))
        cols = np.flatnonzero(col_counts > max(1, height // 100))
        if not len(rows) or not len(cols):
            return rgb
        crop = rgb[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
        height, width = crop.shape[:2]
        target_ratio = 3 / 2
        if width / height > target_ratio:
            new_width = int(height * target_ratio)
            left = (width - new_width) // 2
            crop = crop[:, left:left + new_width]
        elif width / height < target_ratio:
            new_height = int(width / target_ratio)
            top = (height - new_height) // 2
            crop = crop[top:top + new_height]
        return crop

    def capture_rgb(self):
        """Return the cropped game viewport as an H x W x 3 RGB array."""
        bgra = self._capture_client_bgra()
        rgb = bgra[:, :, 2::-1].copy()
        return self._crop_game_viewport(rgb)

    def capture_gray(self, size=config.FRAME_SIZE):
        """Return a resized grayscale observation."""
        return resize_nearest(rgb_to_gray(self.capture_rgb()), size)

    def save_bmp(self, path, rgb=None):
        """Save a captured frame as a 24-bit BMP for visual debugging."""
        rgb = self.capture_rgb() if rgb is None else np.asarray(rgb, dtype=np.uint8)
        return save_bmp(path, rgb)


LUA_SOCKET_LIFETIME = '''-- mGBA 0.10.5 closes the native fd again on garbage collection.
-- Keep CLOSED wrappers alive across dofile() reloads, and close each only once.
-- OS sockets ARE closed immediately; only small Lua/native wrappers remain
-- until the scripting engine exits. Never clear or weaken this table.
MKSC_closed_sockets = MKSC_closed_sockets or {}
local function protect_socket(sock, already_closed)
    if not sock then return nil end
    if already_closed then MKSC_closed_sockets[sock] = true end
    if sock._mksc_close_protected then return sock end
    local original_close = sock.close
    sock.close = function(self)
        if MKSC_closed_sockets[self] then return end
        MKSC_closed_sockets[self] = true
        return original_close(self)
    end
    sock._mksc_close_protected = true
    return sock
end
-- Migrate the previous generated script before its legacy stop() closes
-- anything. A formerly connected/listening wrapper without _onframecb has
-- already been closed by mGBA's public socket.close().
if MKSC_reader then
    local old = MKSC_reader
    protect_socket(old.sock, old.sock and old.sock._onframecb == nil)
    protect_socket(old.server, old.server and old.server._onframecb == nil)
    old.stop()
end
'''

LUA_CONNECT_SETUP = '''local err
bridge.sock, err = socket.connect("@HOST@", @PORT@)
if bridge.sock then
    protect_socket(bridge.sock)
    start_bridge()
    console:log("MKSC reader connected. Resume the game for frame callbacks.")
else
    console:error("Start the Python reader first, then reload this script: " .. tostring(err))
end'''

LUA_LISTEN_SETUP = '''local function bind_and_accept()
    local server, bindError = socket.bind("@HOST@", @PORT@)
    if not server then
        console:error("MKSC reader bind failed: " .. tostring(bindError))
        return
    end
    protect_socket(server)
    local ok, listenError = server:listen(1)
    if not ok then
        console:error("MKSC reader listen failed: " .. tostring(listenError))
        server:close()
        return
    end
    bridge.server = server
    -- Keep the server listening for the whole session. Each Python connection
    -- is accepted here; on disconnect, fail() only closes the client socket and
    -- the next connection is accepted automatically (no rebind, which can fail
    -- while a closed socket's port is still held).
    server:add("received", function()
        local client, acceptError = server:accept()
        if not client then
            console:error("MKSC reader accept failed: " .. tostring(acceptError))
            return
        end
        protect_socket(client)
        if bridge.sock then bridge.sock:close() end
        bridge.sock = client
        bridge.input, bridge.output, bridge.offset = "", "", 1
        bridge.retry_errors = 0
        start_bridge()
        console:log("MKSC reader connected. Resume the game for frame callbacks.")
    end)
    console:log("MKSC reader listening on @HOST@:@PORT@. Resume the game so Python can connect.")
end
start_bridge()
bind_and_accept()'''


LUA_SOCKET_LIFETIME_CHECK = '''-- Opt-in live regression, using the production guard above.
-- Do not start the Python bridge if any newly opened socket dies during GC.
collectgarbage("collect")
collectgarbage("collect")
local function probe_listener()
    local sock, err = socket.bind("127.0.0.1", 0)
    assert(sock, "SOCKET FIX bind failed: " .. tostring(err))
    protect_socket(sock)
    local ok, why = sock:listen(1)
    if not ok then sock:close() end
    assert(ok, "SOCKET FIX listen failed: " .. tostring(why))
    return sock
end
for attempt = 1, 20 do
    local old = probe_listener()
    old:close()
    local live = probe_listener()
    old:close() -- must not close the reused descriptor
    old = nil
    collectgarbage("collect")
    collectgarbage("collect")
    local ready, err = live:hasdata()
    live:close()
    assert(ready == false and err == nil,
        "SOCKET FIX failed at " .. attempt .. ": " .. tostring(err))
end
console:log("SOCKET FIX: PASS 20/20 (repeated close + forced GC)")
'''


LUA_TEMPLATE = '''-- Generated by observation.py. Edit config.py, then regenerate.
-- Telemetry plus explicit state save/load; no key injection.
-- API: https://mgba.io/docs/scripting.html (mGBA 0.10.x)
@SOCKET_LIFETIME@
@SOCKET_LIFETIME_CHECK@

local fields = {
@FIELDS@
}
local statePath = @STATE_PATH@
local initialStatePath = @INITIAL_STATE_PATH@
local sessionToken = @SESSION_TOKEN@
local screenshotPath = @SCREENSHOT_PATH@

-- For macOS collection, restore the requested source state before opening the
-- socket. Loading a native state after Python connects can reset mGBA's
-- scripting transport. The runtime copy is used for later in-session retries.
if initialStatePath then
    local okLoad, loaded = pcall(function()
        return emu:loadStateFile(initialStatePath)
    end)
    if not okLoad or not loaded then
        console:error("MKSC reader initial state load failed: " .. tostring(initialStatePath))
        return
    end
    local okSave, saved = pcall(function()
        return emu:saveStateFile(statePath)
    end)
    if not okSave or not saved then
        console:error("MKSC reader runtime state save failed: " .. tostring(statePath))
        return
    end
    console:log("MKSC reader restored start state and prepared retry snapshot.")
end

local bridge = {generation = 0, input = "", output = "", offset = 1, retry_errors = 0}
bridge.sequence = nil
bridge.actionQueue = nil
bridge.exact = nil
MKSC_reader = bridge

function bridge.stop()
    if bridge.frameCallback then callbacks:remove(bridge.frameCallback) end
    if bridge.keysReadCallback then callbacks:remove(bridge.keysReadCallback) end
    if bridge.resetCallback then callbacks:remove(bridge.resetCallback) end
    if bridge.sock then bridge.sock:close() end
    if bridge.server then bridge.server:close() end
    pcall(function() emu:setKeys(0) end)
    bridge.frameCallback, bridge.keysReadCallback = nil, nil
    bridge.resetCallback, bridge.sock = nil, nil
    bridge.server = nil
    bridge.stepKeys, bridge.stepFramesRemaining = nil, nil
    bridge.releaseStepKeys = false
    if bridge.sequence then
        pcall(function() bridge.sequence.file:close() end)
    end
    bridge.sequence, bridge.actionQueue, bridge.exact = nil, nil, nil
end

local function fail(message)
    console:error("MKSC reader: " .. tostring(message))
    if bridge.sock then bridge.sock:close() end
    bridge.sock = nil
    pcall(function() emu:setKeys(0) end)
    bridge.stepKeys, bridge.stepFramesRemaining = nil, nil
    bridge.releaseStepKeys = false
    if bridge.sequence then
        pcall(function() bridge.sequence.file:close() end)
    end
    bridge.sequence, bridge.actionQueue, bridge.exact = nil, nil, nil
    bridge.input, bridge.output, bridge.offset = "", "", 1
    bridge.retry_errors = 0
    if bridge.server then
        -- Listen mode: keep the bound server and the frame/keysRead callbacks
        -- alive. The next Python connection is accepted automatically by the
        -- server's "received" handler. This avoids rebind, which can fail while
        -- the just-closed socket's port is still held (TIME_WAIT/CLOSED).
        return
    end
    bridge.stop()
end

local function snapshot(request)
    local values = {"MKSC1", "@SCHEMA@", request,
        tostring(bridge.generation), tostring(emu:currentFrame()),
        emu:getGameCode(), tostring(emu:getKeys())}
    for _, field in ipairs(fields) do
        local bytes = {}
        for i = 0, field[2] - 1 do
            bytes[#bytes + 1] = string.format("%02x", emu:read8(field[1] + i))
        end
        values[#values + 1] = table.concat(bytes)
    end
    return table.concat(values, "\\t") .. "\\n"
end

local function respond(line)
    bridge.output, bridge.offset = line .. "\\n", 1
end

-- emu:currentFrame() can still report the pre-LOAD frame inside the callback
-- that issued LOAD.  The telemetry frame in snapshot() is already restored.
local function snapshot_frame(line)
    return tonumber(line:match("^MKSC1\t[^\t]+\t[^\t]+\t[^\t]+\t(%d+)"))
end

-- Atomic replies carry the telemetry snapshot and its acknowledgement in one
-- output buffer, so Python never needs another READ round trip after LOAD.
local function respond_atomic(request, command)
    local frame = tostring(emu:currentFrame())
    local keys = tostring(emu:getKeys())
    bridge.output, bridge.offset = snapshot(request)
        .. "MKSC_ACK " .. request .. " " .. command .. " " .. bridge.generation
        .. " " .. frame .. " " .. keys .. "\\n", 1
end

local function sequence_shot_path(sequence, index)
    return sequence.shotDir .. "/seq_" .. sequence.request .. "_" .. index .. ".png"
end

local function write_sequence_boundary(sequence, index, target)
    local frame = emu:currentFrame()
    local shot = sequence_shot_path(sequence, index)
    pcall(function() emu:screenshot(shot) end)
    sequence.file:write(snapshot(sequence.request))
    sequence.file:write(string.format(
        '{"schema":"stage5_atomic_boundary_v1","request":%d,"index":%d,'
        .. '"scheduled_frame":%d,"observed_frame":%d,"frame_overshoot":%d,'
        .. '"shot":"%s"}\\n',
        sequence.request, index, target, frame, frame - target, shot
    ))
    sequence.file:flush()
end

local function sequence_tick()
    local sequence = bridge.sequence
    if not sequence or bridge.output ~= "" then return false end
    local frame = emu:currentFrame()
    if not sequence.startFrame then
        sequence.startFrame = frame
        sequence.targets = {}
        local cumulative = 0
        for _, action in ipairs(sequence.actions) do
            cumulative = cumulative + action.frames
            sequence.targets[#sequence.targets + 1] = sequence.startFrame + cumulative
        end
        write_sequence_boundary(sequence, 0, sequence.startFrame)
        sequence.index = 1
        return true
    end
    local target = sequence.targets[sequence.index]
    if not target or frame < target then return false end
    write_sequence_boundary(sequence, sequence.index, target)
    sequence.index = sequence.index + 1
    if sequence.index > #sequence.targets then
        pcall(function() sequence.file:close() end)
        bridge.sequence = nil
        bridge.actionQueue = nil
        respond("MKSC_ACK " .. sequence.request .. " ATOMIC_SEQUENCE_DONE "
            .. bridge.generation .. " " .. tostring(frame))
    end
    return true
end

local function exact_tick()
    local job = bridge.exact
    if not job or bridge.output ~= "" then return false end
    local frame = emu:currentFrame()
    if not job.target then
        -- Closed-loop model inference legitimately costs several emulator
        -- frames.  Keep the action window exact from the arming callback and
        -- report the lag; only reject an unbounded miss.
        if frame > job.start + 300 then
            bridge.exact = nil
            respond("MKSC_ERR " .. job.request .. " atomic_step_missed")
            return true
        end
        job.target = frame + job.frames
        return false
    end
    if frame < job.target then return false end
    pcall(function() emu:screenshot(job.shot) end)
    respond_atomic(job.request, "ATOMIC_STEP")
    bridge.exact = nil
    return true
end

-- Only AGAIN is a documented would-block result. unknown error/unsupported
-- can indicate an invalid/reused descriptor; do not silently spin on them.
local function retryable_socket_error(err)
    return err == socket.ERRORS.AGAIN
end

local function note_socket_error(context, err)
    -- AGAIN is idle/backpressure, not a dead connection. Python bounds each
    -- request with a wall-clock timeout and limits reconnection attempts.
    bridge.retry_errors = (bridge.retry_errors or 0) + 1
end

local function note_socket_success()
    bridge.retry_errors = 0
end

local function handle(command)
    local captureRequest, captureShot, captureState = command:match(
        "^ATOMIC_CAPTURE\t(%d+)\t([^\t]+)\t(.+)$"
    )
    if captureRequest then
        local okSaved, saved = pcall(function() return emu:saveStateFile(captureState) end)
        if not okSaved or not saved then
            respond("MKSC_ERR " .. captureRequest .. " atomic_capture_save_failed")
            return
        end
        pcall(function() emu:screenshot(captureShot) end)
        respond_atomic(captureRequest, "ATOMIC_CAPTURE")
        return
    end
    local loadRequest, loadMask, loadHold, loadShot, loadState = command:match(
        "^ATOMIC_LOAD\t(%d+)\t(%d+)\t(%d+)\t([^\t]+)\t(.+)$"
    )
    if loadRequest then
        local okLoaded, loaded = pcall(function() return emu:loadStateFile(loadState) end)
        if not okLoaded or not loaded then
            respond("MKSC_ERR " .. loadRequest .. " atomic_load_failed")
            return
        end
        bridge.stepKeys = tonumber(loadMask)
        bridge.stepFramesRemaining = tonumber(loadHold)
        bridge.releaseStepKeys = false
        -- The external key mask is not part of the savestate; make the
        -- restored frame's reported keys deterministic before capturing it.
        pcall(function() emu:setKeys(bridge.stepKeys) end)
        pcall(function() emu:screenshot(loadShot) end)
        respond_atomic(loadRequest, "ATOMIC_LOAD")
        return
    end
    local stepRequest, stepStart, stepFrames, stepMask, stepShot = command:match(
        "^ATOMIC_STEP\t(%d+)\t(%d+)\t(%d+)\t(%d+)\t([^\t]+)$"
    )
    if stepRequest then
        local frames = tonumber(stepFrames)
        local start = tonumber(stepStart)
        if not frames or frames < 1 or frames > 360 then
            respond("MKSC_ERR " .. stepRequest .. " atomic_step_invalid_frames")
            return
        end
        bridge.stepKeys = tonumber(stepMask)
        bridge.stepFramesRemaining = frames
        bridge.releaseStepKeys = false
        -- The exact arming frame is taken on the next callback, when
        -- emu:currentFrame() has caught up with the restored emulator state.
        bridge.exact = {
            request = tonumber(stepRequest), target = nil, start = start,
            frames = frames, shot = stepShot,
        }
        respond("MKSC_ACK " .. stepRequest .. " ATOMIC_STEP "
            .. bridge.generation .. " 0")
        return
    end
    local sequenceRequest, sequenceState, sequenceResult, sequenceDir,
        sequenceInitialMask, sequenceActions = command:match(
        "^ATOMIC_SEQUENCE\t(%d+)\t([^\t]+)\t([^\t]+)\t([^\t]+)\t(%d+)\t(.+)$"
    )
    if sequenceRequest then
        local okLoaded, loaded = pcall(function() return emu:loadStateFile(sequenceState) end)
        if not okLoaded or not loaded then
            respond("MKSC_ERR " .. sequenceRequest .. " atomic_sequence_load_failed")
            return
        end
        pcall(function() emu:setKeys(tonumber(sequenceInitialMask)) end)
        local file, openError = io.open(sequenceResult, "w")
        if not file then
            respond("MKSC_ERR " .. sequenceRequest .. " atomic_sequence_open_failed")
            return
        end
        local actions = {}
        for mask, frames in string.gmatch(sequenceActions, "(%d+):(%d+),?") do
            local count = tonumber(frames)
            if not count or count < 1 then
                pcall(function() file:close() end)
                respond("MKSC_ERR " .. sequenceRequest .. " atomic_sequence_bad_action")
                return
            end
            actions[#actions + 1] = {mask = tonumber(mask), frames = count}
        end
        if #actions == 0 then
            pcall(function() file:close() end)
            respond("MKSC_ERR " .. sequenceRequest .. " atomic_sequence_no_actions")
            return
        end
        -- emu:currentFrame() is stale inside the LOAD callback, so the real
        -- start frame and target list are established on the next frame.
        local sequence = {
            request = tonumber(sequenceRequest), file = file,
            shotDir = sequenceDir, actions = actions, targets = nil,
            index = 0, startFrame = nil,
        }
        bridge.stepKeys = actions[1].mask
        bridge.stepFramesRemaining = actions[1].frames
        bridge.releaseStepKeys = false
        bridge.actionQueue = {}
        for index = 2, #actions do
            bridge.actionQueue[index - 1] = actions[index]
        end
        bridge.sequence = sequence
        respond("MKSC_ACK " .. sequenceRequest .. " ATOMIC_SEQUENCE "
            .. bridge.generation .. " 0 " .. #actions)
        return
    end
    local pathOp, pathRequest, requestedPath = command:match(
        "^(%u+_PATH)%s+(%d+)%s+(.+)$"
    )
    if pathOp then
        local ok, changed
        if pathOp == "SAVE_PATH" then
            ok, changed = pcall(function() return emu:saveStateFile(requestedPath) end)
        elseif pathOp == "LOAD_PATH" then
            ok, changed = pcall(function() return emu:loadStateFile(requestedPath) end)
        else
            respond("MKSC_ERR " .. pathRequest .. " unknown_path_command")
            return
        end
        if ok and changed then
            respond("MKSC_ACK " .. pathRequest .. " " .. pathOp .. " " .. bridge.generation)
        else
            respond("MKSC_ERR " .. pathRequest .. " " .. string.lower(pathOp) .. "_failed")
        end
        return
    end
    local step_keys, step_frames, step_request = command:match(
        "^STEP%s+(%d+)%s+(%d+)%s+(%d+)$"
    )
    if step_request then
        local frames = tonumber(step_frames)
        if not frames or frames < 1 or frames > 360 then
            respond("MKSC_ERR " .. step_request .. " invalid_frame_count")
            return
        end
        -- Do not call setKeys() from the generic frame callback: that can
        -- stall the scripting callback. Arm the input for the next keysRead.
        bridge.stepKeys = tonumber(step_keys)
        bridge.stepFramesRemaining = frames
        bridge.releaseStepKeys = false
        respond(
            "MKSC_ACK " .. step_request ..
            " STEP " .. bridge.generation
        )
        return
    end
    local op, request = command:match("^(%u+)%s+(%d+)$")
    if not op then
        respond("MKSC_ERR 0 bad_command")
        return
    end
    if op == "READ" then
        bridge.output, bridge.offset = snapshot(request), 1
    elseif op == "HELLO" then
        -- Identity handshake: refuses to drive a stale script from a previous
        -- session even if TCP happens to be connected to the same port.
        respond("MKSC_ACK " .. request .. " HELLO " ..
            bridge.generation .. " " .. sessionToken)
    elseif op == "RELEASE" then
        pcall(function() emu:setKeys(0) end)
        bridge.stepKeys, bridge.stepFramesRemaining = nil, nil
        bridge.releaseStepKeys = false
        respond("MKSC_ACK " .. request .. " RELEASE " .. bridge.generation)
    elseif op == "PING" then
        respond("MKSC_ACK " .. request .. " PING " .. bridge.generation)
    elseif op == "SAVE" then
        local ok, saved = pcall(function() return emu:saveStateFile(statePath) end)
        if ok and saved then
            respond("MKSC_ACK " .. request .. " SAVE " .. bridge.generation)
        else
            respond("MKSC_ERR " .. request .. " save_failed")
        end
    elseif op == "LOAD" then
        local ok, loaded = pcall(function() return emu:loadStateFile(statePath) end)
        if ok and loaded then
            respond("MKSC_ACK " .. request .. " LOAD " .. bridge.generation)
        else
            respond("MKSC_ERR " .. request .. " load_failed")
        end
    elseif op == "SHOT" then
        local ok = pcall(function() emu:screenshot(screenshotPath) end)
        if ok then
            -- The frame is appended as an observation only.  It does not change
            -- the command, the timing or the screenshot itself.
            local okFrame, shotFrame = pcall(function() return emu:currentFrame() end)
            respond("MKSC_ACK " .. request .. " SHOT " .. bridge.generation
                .. " " .. tostring(okFrame and shotFrame or -1))
        else
            respond("MKSC_ERR " .. request .. " screenshot_failed")
        end
    elseif op == "EFFECTIVE" then
        -- Reports when the last step keys were first applied by keysRead and
        -- which mask was applied.  Observation only, no control flow change.
        respond("MKSC_ACK " .. request .. " EFFECTIVE " .. bridge.generation
            .. " " .. tostring(bridge.appliedFrame or -1)
            .. ":" .. tostring(bridge.appliedMask or -1))
    else
        respond("MKSC_ERR " .. request .. " unknown_command")
    end
end

local function flush_output()
    if bridge.output == "" then return end
    local last, err = bridge.sock:send(bridge.output, bridge.offset)
    if not last then
        if retryable_socket_error(err) then
            note_socket_error("send", err)
        else
            fail("send: " .. tostring(err))
        end
        return
    end
    note_socket_success()
    bridge.offset = last + 1
    if bridge.offset > #bridge.output then bridge.output = "" end
end

local function tick()
    if not bridge.sock then return end
    if bridge.output == "" then
        -- hasdata() calls native select directly; public sockets already
        -- register their own frame poll. A second poll is unnecessary.
        local ready, err = bridge.sock:hasdata()
        if err then
            if retryable_socket_error(err) then
                note_socket_error("hasdata", err)
            else
                fail("hasdata: " .. tostring(err))
            end
            return
        end
        note_socket_success()
        if ready then
            local chunk, readError = bridge.sock:receive(1024)
            if not chunk then
                if retryable_socket_error(readError) then
                    note_socket_error("receive", readError)
                else
                    fail("receive: " .. tostring(readError))
                end
                return
            end
            note_socket_success()
            bridge.input = bridge.input .. chunk
        end
        local newline = bridge.input:find("\\n", 1, true)
        if newline then
            local command = bridge.input:sub(1, newline - 1)
            bridge.input = bridge.input:sub(newline + 1)
            handle(command)
        end
    end
    flush_output()
end

local function start_bridge()
    if bridge.frameCallback then return end
    bridge.resetCallback = callbacks:add("reset", function()
        pcall(function() emu:setKeys(0) end)
        bridge.stepKeys, bridge.stepFramesRemaining = nil, nil
        bridge.releaseStepKeys = false
        bridge.sequence, bridge.actionQueue, bridge.exact = nil, nil, nil
        bridge.generation = bridge.generation + 1
    end)
    bridge.keysReadCallback = callbacks:add("keysRead", function()
        if bridge.releaseStepKeys then
            emu:setKeys(0)
            bridge.releaseStepKeys = false
        end
        if not bridge.stepKeys then return end
        if bridge.stepFramesRemaining > 0 then
            emu:setKeys(bridge.stepKeys)
            -- Observation only: remember the first keysRead frame on which this
            -- action became effective.  The control flow is unchanged.
            local okFrame, appliedFrame = pcall(function() return emu:currentFrame() end)
            bridge.appliedFrame = okFrame and appliedFrame or -1
            bridge.appliedMask = bridge.stepKeys
            bridge.stepFramesRemaining = bridge.stepFramesRemaining - 1
            if bridge.stepFramesRemaining == 0 then
                local nextAction = bridge.actionQueue and table.remove(bridge.actionQueue, 1)
                if nextAction then
                    bridge.stepKeys = nextAction.mask
                    bridge.stepFramesRemaining = nextAction.frames
                else
                    bridge.stepKeys = nil
                    bridge.releaseStepKeys = true
                end
            end
        end
    end)
    bridge.frameCallback = callbacks:add("frame", function()
        if not sequence_tick() and not exact_tick() then
            local ok, message = pcall(tick)
            if not ok then fail(message) end
        else
            local ok, message = pcall(flush_output)
            if not ok then fail(message) end
        end
    end)
end

@SOCKET_SETUP@
'''
