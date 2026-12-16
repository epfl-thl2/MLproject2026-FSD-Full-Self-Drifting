"""Minimal adapter from supervised model output to native system speech.

macOS uses ``say``; Windows uses System.Speech.Synthesis via PowerShell.

Model integration example::

    network, class_masks, _ = model.load_checkpoint(checkpoint, device)
    logits = network(observation_tensor)
    class_index = int(logits.argmax(dim=1).item())
    audio = AudioOutput()
    audio.announce(class_index, class_masks)

``class_masks`` comes from the checkpoint and maps a model class ID to a GBA
button mask. The adapter never assumes that class ID 1/2/3 means left/right/A.

Standalone tests::

    python3 audio_output.py --self-test
    python3 audio_output.py --self-test --speak --wait-for-speech
    python3 audio_output.py --lifecycle-test
    python3 audio_output.py --integration-test --iterations 120

State-aware evaluation and listening::

    python3 audio_output.py --evaluate-log path/to/events.jsonl
    python3 audio_output.py --replay-log path/to/events.jsonl \
        --policy stateful --debounce 0.35 --vocabulary full --limit-seconds 20
    python3 audio_output.py --listen-full
    python3 audio_output.py --listen-short
    python3 audio_output.py --listen-sustain
    python3 audio_output.py --listen-turns
"""

from __future__ import annotations

import argparse
import atexit
import json
import math
import platform
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

KEY_A = 1 << 0
KEY_RIGHT = 1 << 4
KEY_LEFT = 1 << 5

ACTION_TO_SPEECH = {
    KEY_A: "Accelerate",
    KEY_A | KEY_LEFT: "Turn left",
    KEY_A | KEY_RIGHT: "Turn right",
}

CLASS_INDEX_TO_SPEECH = {0: "Accelerate", 1: "Turn right", 2: "Turn left"}

DEMO_CLASS_MASKS = [KEY_A, KEY_A | KEY_RIGHT, KEY_A | KEY_LEFT]

ENGLISH_VOICE_PRIORITY = ("Albert", "Alex", "Samantha", "Daniel")

DEFAULT_SAY_COMMAND = "say"
DEFAULT_WINDOWS_COMMAND = "powershell"
WINDOWS_TTS_COMMANDS = ("powershell.exe", "powershell", "pwsh.exe", "pwsh")
DEFAULT_SPEECH_RATE_WPM = 180
WINDOWS_RATE_STEP_WPM = 20


def mask_to_speech(mask: int) -> str | None:
    """Return the English speech for a GBA button mask, or None if unsupported."""
    try:
        value = int(mask)
    except (TypeError, ValueError):
        return None
    return ACTION_TO_SPEECH.get(value)


STATE_A = "A"
STATE_LEFT = "LEFT"
STATE_RIGHT = "RIGHT"

MASK_TO_STATE = {
    KEY_A: STATE_A,
    KEY_A | KEY_LEFT: STATE_LEFT,
    KEY_A | KEY_RIGHT: STATE_RIGHT,
}

FULL_VOCABULARY = {
    "start_accelerate": "Accelerate",
    "keep_accelerating": "Keep accelerating",
    "turn_left": "Turn left",
    "keep_turning_left": "Keep turning left",
    "turn_right": "Turn right",
    "keep_turning_right": "Keep turning right",
    "straighten_up": "Straighten up",
}

SHORT_VOCABULARY = {
    "start_accelerate": "Go",
    "keep_accelerating": "Keep going",
    "turn_left": "Left",
    "keep_turning_left": "Keep left",
    "turn_right": "Right",
    "keep_turning_right": "Keep right",
    "straighten_up": "Straight",
}

VOCABULARIES = {"full": FULL_VOCABULARY, "short": SHORT_VOCABULARY}

SUSTAIN_THRESHOLD_SECONDS = {
    STATE_A: 2.5,
    STATE_LEFT: 1.8,
    STATE_RIGHT: 1.8,
}


def mask_to_state(mask: int | None) -> str | None:
    if mask is None:
        return None
    try:
        return MASK_TO_STATE.get(int(mask))
    except (TypeError, ValueError):
        return None


class StatefulSpeechMapper:
    """Map raw action runs to state-change and sustained-state speech."""

    def __init__(self, debounce: float = 0.35, vocabulary: str = "full"):
        if vocabulary not in VOCABULARIES:
            raise ValueError(f"Unknown vocabulary: {vocabulary}")
        self.debounce = float(debounce)
        if self.debounce < 0:
            raise ValueError("debounce must be non-negative")
        self.vocabulary = VOCABULARIES[vocabulary]
        self.reset()

    def reset(self) -> None:
        self.committed_state: str | None = None
        self.committed_since: float | None = None
        self.candidate_state: str | None = None
        self.candidate_since: float | None = None
        self.sustained_spoken = False
        self.raw_state: str | None = None
        self.raw_since: float | None = None
        self.raw_runs: list[dict] = []
        self.filtered_runs: list[dict] = []
        self.retained_runs: list[dict] = []
        self.semantic_events: list[dict] = []

    def _speech(self, key: str) -> str:
        return self.vocabulary[key]

    def _close_raw_run(self, now: float) -> None:
        if self.raw_state is None or self.raw_since is None:
            return
        duration = max(0.0, now - self.raw_since)
        run = {
            "state": self.raw_state,
            "start": self.raw_since,
            "end": now,
            "duration": duration,
        }
        self.raw_runs.append(run)
        if self.raw_state != self.committed_state and duration < self.debounce:
            self.filtered_runs.append(run)
        else:
            self.retained_runs.append(run)

    def finish(self, now: float) -> None:
        """Close the trailing raw run when a bounded replay ends."""
        self._close_raw_run(now)

    def update(self, state: str | None, now: float) -> tuple[str, str, float] | None:
        if state not in MASK_TO_STATE.values():
            return None

        if state != self.raw_state:
            self._close_raw_run(now)
            self.raw_state = state
            self.raw_since = now

        if state != self.candidate_state:
            self.candidate_state = state
            self.candidate_since = now

        if self.committed_state is None or self.committed_state != self.candidate_state:
            candidate_since = self.candidate_since if self.candidate_since is not None else now
            elapsed = now - candidate_since
            if elapsed < self.debounce:
                return None
            previous = self.committed_state
            self.committed_state = self.candidate_state
            self.committed_since = self.candidate_since
            self.sustained_spoken = False
            if previous is None:
                key = (
                    "start_accelerate" if state == STATE_A else
                    "turn_left" if state == STATE_LEFT else "turn_right"
                )
            elif state == STATE_A and previous in (STATE_LEFT, STATE_RIGHT):
                key = "straighten_up"
            elif state == STATE_LEFT:
                key = "turn_left"
            elif state == STATE_RIGHT:
                key = "turn_right"
            else:
                return None
            text = self._speech(key)
            self.semantic_events.append({
                "kind": "key",
                "key": key,
                "state": state,
                "previous_state": previous,
                "at": now,
                "state_changed_at": self.committed_since,
                "committed_at": now,
                "text": text,
            })
            return text, "key", self.committed_since

        if self.committed_since is not None and not self.sustained_spoken:
            held = now - self.committed_since
            threshold = SUSTAIN_THRESHOLD_SECONDS[self.committed_state]
            if held >= threshold:
                self.sustained_spoken = True
                key = {
                    STATE_A: "keep_accelerating",
                    STATE_LEFT: "keep_turning_left",
                    STATE_RIGHT: "keep_turning_right",
                }[self.committed_state]
                text = self._speech(key)
                self.semantic_events.append({
                    "kind": "sustained",
                    "key": key,
                    "state": self.committed_state,
                    "previous_state": self.committed_state,
                    "at": now,
                    "state_changed_at": self.committed_since,
                    "committed_at": self.committed_since,
                    "held": held,
                    "text": text,
                })
                return text, "sustained", self.committed_since
        return None


def _as_index(value) -> int | None:
    if isinstance(value, bool):
        return None
    if hasattr(value, "argmax"):
        argmax = value.argmax
        try:
            result = argmax(dim=1) if getattr(value, "ndim", 0) > 1 else argmax()
        except TypeError:
            result = argmax()
        if hasattr(result, "item"):
            result = result.item()
        try:
            return int(result)
        except (TypeError, ValueError):
            return None
    if isinstance(value, dict):
        for key in ("class_index", "index", "class_id"):
            if key in value:
                return _as_index(value[key])
        return None
    if isinstance(value, (list, tuple)):
        return max(range(len(value)), key=lambda index: value[index])
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def model_output_to_mask(output, class_masks=None) -> int | None:
    """Convert a class index / logits / decision record into a button mask.

    ``class_masks`` must be supplied for class indices and logits. Without it,
    a plain integer is treated as an already-decoded button mask.
    """
    if isinstance(output, dict):
        for key in ("predicted_mask", "executed_mask", "mask"):
            if key in output:
                try:
                    return int(output[key])
                except (TypeError, ValueError):
                    return None
        if "output" in output:
            return model_output_to_mask(output["output"], class_masks)
        if class_masks is None:
            return None
        index = _as_index(output)
    elif class_masks is not None:
        index = _as_index(output)
    else:
        if hasattr(output, "argmax"):
            return None
        try:
            return int(output)
        except (TypeError, ValueError):
            return None

    if index is None or index < 0 or index >= len(class_masks):
        return None
    try:
        return int(class_masks[index])
    except (TypeError, ValueError, IndexError):
        return None


def _is_windows_tts_command(command: str) -> bool:
    return Path(str(command)).name.lower() in WINDOWS_TTS_COMMANDS


def _resolve_tts_backend(command: str) -> tuple[str, str]:
    if platform.system() == "Windows" and command == DEFAULT_SAY_COMMAND:
        return DEFAULT_WINDOWS_COMMAND, "windows"
    if _is_windows_tts_command(command):
        return command, "windows"
    return command, "say"


def _windows_powershell_command(command: str) -> str:
    if _is_windows_tts_command(command):
        return command
    for candidate in WINDOWS_TTS_COMMANDS:
        if shutil.which(candidate) is not None:
            return candidate
    return DEFAULT_WINDOWS_COMMAND


def _powershell_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _windows_rate(rate: int | None) -> int:
    if rate is None:
        return 0
    return max(
        -10,
        min(10, int(round(
            (int(rate) - DEFAULT_SPEECH_RATE_WPM) / WINDOWS_RATE_STEP_WPM
        ))),
    )


def _windows_voice_list_script() -> str:
    return (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.GetInstalledVoices() | ForEach-Object { "
        "$v = $_.VoiceInfo; "
        "Write-Output ($v.Name + '|' + $v.Culture.Name) "
        "}; $s.Dispose()"
    )


def _say_argv(command: str, voice: str | None, rate: int | None,
              text: str) -> list[str]:
    argv = [command]
    if voice:
        argv.extend(["-v", voice])
    if rate is not None:
        argv.extend(["-r", str(rate)])
    argv.append(text)
    return argv


def _windows_tts_argv(command: str, voice: str | None, rate: int | None,
                      text: str) -> list[str]:
    script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    )
    if voice:
        script += f"$s.SelectVoice({_powershell_quote(voice)}); "
    script += (
        f"$s.Rate = {_windows_rate(rate)}; "
        f"$s.Speak({_powershell_quote(text)}); $s.Dispose()"
    )
    return [command, "-NoProfile", "-NonInteractive", "-Command", script]


def available_voices(command: str = "say") -> dict[str, str]:
    """List installed English voices for the detected native TTS backend."""
    if platform.system() == "Windows" or _is_windows_tts_command(command):
        powershell = _windows_powershell_command(command)
        if shutil.which(powershell) is None:
            return {}
        try:
            result = subprocess.run(
                [powershell, "-NoProfile", "-NonInteractive", "-Command",
                 _windows_voice_list_script()],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5.0,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return {}
        voices: dict[str, str] = {}
        for line in result.stdout.splitlines():
            if "|" not in line:
                continue
            name, culture = (part.strip() for part in line.split("|", 1))
            language = culture.replace("-", "_")
            if name and language.startswith("en"):
                voices[name] = language
        return voices

    if shutil.which(command) is None:
        return {}
    try:
        result = subprocess.run(
            [command, "-v", "?"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=2.0,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    voices: dict[str, str] = {}
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].startswith("en_"):
            voices[parts[0]] = parts[1]
    return voices


def choose_english_voice(command: str = "say", preferred: str | None = None) -> str:
    """Pick an installed English voice, preferring en-US."""
    voices = available_voices(command)
    if not voices:
        raise RuntimeError(f"No English voice is available for TTS command {command!r}")

    if preferred:
        if preferred in voices:
            return preferred
        needle = preferred.lower()
        for name in voices:
            if name.split()[0].lower() == needle or needle in name.lower():
                return name
        raise ValueError(f"Voice {preferred!r} is not installed or not English")

    for candidate in ENGLISH_VOICE_PRIORITY:
        if candidate in voices:
            return candidate
    for name, language in voices.items():
        if language == "en_US":
            return name
    for name in voices:
        return name
    raise RuntimeError("No English voice is available")


class AudioOutput:
    """Non-blocking speech adapter with single-active-process replacement."""

    def __init__(self, command: str = "say", enabled: bool = True,
                 speaker=None, rate: int | None = None, dry_run: bool = False,
                 voice: str | None = "auto", stop_timeout: float = 0.25,
                 policy: str = "baseline", debounce: float = 0.35,
                 vocabulary: str = "full"):
        if policy not in ("baseline", "stateful"):
            raise ValueError(f"Unknown speech policy: {policy}")
        self.command, self.backend = _resolve_tts_backend(command)
        self.enabled = enabled
        self.speaker = speaker
        self.rate = rate
        self.dry_run = dry_run
        self.stop_timeout = stop_timeout
        self.policy = policy
        self.mapper = StatefulSpeechMapper(debounce, vocabulary) if policy == "stateful" else None
        self.speech_events: list[dict] = []
        self.last_mask: int | None = None
        self.voice: str | None = None
        self.errors: list[str] = []
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._pending_text: str | None = None
        self._pending_mask: int | None = None
        self._pending_event: dict | None = None
        self._current_process: subprocess.Popen | None = None
        self._current_mask: int | None = None
        self._current_event: dict | None = None
        self._last_exit_code: int | None = None
        self._suppress_exit_error = False
        self._closed = False
        self._worker: threading.Thread | None = None
        self._metrics = {
            "announce_calls": 0,
            "play_requests": 0,
            "actual_starts": 0,
            "completed": 0,
            "cancellations": 0,
            "dropped": 0,
            "max_concurrent": 0,
            "startup_failures": 0,
            "nonzero_exits": 0,
        }

        self._initialise_voice(voice)
        if self.speaker is None and self.enabled and not self.dry_run:
            self._start_worker()
        atexit.register(self.close)

    def _initialise_voice(self, voice: str | None) -> None:
        if voice is None:
            return
        try:
            if voice == "auto":
                if self.speaker is None and self.enabled:
                    self.voice = choose_english_voice(self.command)
            else:
                voices = available_voices(self.command)
                if voices:
                    self.voice = choose_english_voice(self.command, preferred=voice)
                else:
                    self.voice = voice
        except (RuntimeError, ValueError) as exc:
            self._record_error(str(exc))

    def _start_worker(self) -> None:
        self._worker = threading.Thread(
            target=self._worker_loop,
            name="audio-output-worker",
            daemon=True,
        )
        self._worker.start()

    def _worker_loop(self) -> None:
        while not self._stop.is_set():
            self._check_current_process()
            with self._lock:
                text = self._pending_text
                mask = self._pending_mask
                event = self._pending_event
                self._pending_text = None
                self._pending_mask = None
                self._pending_event = None
            if text is not None:
                self._replace_and_start(text, mask, event)
            self._wake.wait(timeout=0.05)
            self._wake.clear()
        self._check_current_process()

    def _reset_failed_mask(self, mask: int | None) -> None:
        if mask is not None and mask == self.last_mask:
            self.last_mask = None

    def _finish_event(self, event: dict | None, outcome: str) -> None:
        if event is None:
            return
        ended = time.perf_counter()
        event["ended_at"] = ended
        event["outcome"] = outcome
        started = event.get("started_at")
        event["duration"] = ended - started if started is not None else None

    def _check_current_process(self) -> None:
        process = self._current_process
        if process is None or process.poll() is None:
            return
        code = int(process.returncode)
        mask = self._current_mask
        event = self._current_event
        self._last_exit_code = code
        self._current_process = None
        self._current_mask = None
        self._current_event = None
        if code == 0:
            self._metrics["completed"] += 1
            self._finish_event(event, "completed")
        elif not self._suppress_exit_error:
            self._metrics["nonzero_exits"] += 1
            self._finish_event(event, f"exit_{code}")
            self._reset_failed_mask(mask)
            self._record_error(f"TTS process exited with code {code}")

    def _stop_current_process(self) -> None:
        process = self._current_process
        if process is None or process.poll() is not None:
            return
        self._suppress_exit_error = True
        process.terminate()
        try:
            process.wait(timeout=self.stop_timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        self._suppress_exit_error = False
        self._metrics["cancellations"] += 1
        self._finish_event(self._current_event, "cancelled")
        self._current_process = None
        self._current_mask = None
        self._current_event = None

    def _build_tts_argv(self, text: str) -> list[str]:
        if self.backend == "windows":
            return _windows_tts_argv(
                self.command, self.voice, self.rate, text
            )
        return _say_argv(self.command, self.voice, self.rate, text)

    def _replace_and_start(self, text: str, mask: int | None,
                           event: dict | None = None) -> None:
        self._stop_current_process()
        argv = self._build_tts_argv(text)
        try:
            process = subprocess.Popen(
                argv,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except (OSError, ValueError) as exc:
            self._metrics["startup_failures"] += 1
            self._finish_event(event, "startup_failed")
            self._reset_failed_mask(mask)
            self._record_error(f"Failed to start TTS process: {exc}")
            return
        self._current_process = process
        self._current_mask = mask
        self._current_event = event
        if event is not None:
            started_at = time.perf_counter()
            event["started_at"] = started_at
            requested_at = event.get("requested_at")
            if requested_at is not None:
                logical_requested_at = event.get("logical_requested_at", event.get("at"))
                if logical_requested_at is not None:
                    event["logical_started_at"] = (
                        float(logical_requested_at) + (started_at - requested_at)
                    )
        self._metrics["actual_starts"] += 1
        self._metrics["max_concurrent"] = max(
            self._metrics["max_concurrent"], self.active_count()
        )

    def _record_error(self, message: str) -> None:
        self.errors.append(message)
        print(f"[audio_output] ERROR: {message}", file=sys.stderr, flush=True)

    def speak_text(self, text: str, mask: int | None = None,
                   event: dict | None = None) -> bool:
        if not self.enabled or not text:
            return False
        if event is not None:
            event["requested_at"] = time.perf_counter()
            event["logical_requested_at"] = event.get("logical_now", event.get("at"))
        self._metrics["play_requests"] += 1
        if self.speaker is not None:
            if event is not None:
                event["started_at"] = event["requested_at"]
                logical = event.get("logical_requested_at")
                if logical is not None:
                    event["logical_started_at"] = logical
                self._finish_event(event, "captured")
            self.speaker(text)
            return True
        if self.dry_run:
            argv = self._build_tts_argv(text)
            print(f"[dry-run] {' '.join(argv)}")
            if event is not None:
                event["started_at"] = event["requested_at"]
                logical = event.get("logical_requested_at")
                if logical is not None:
                    event["logical_started_at"] = logical
                self._finish_event(event, "dry_run")
            return True
        if self._initial_error_present() or shutil.which(self.command) is None:
            self._metrics["startup_failures"] += 1
            self._finish_event(event, "unavailable")
            self._record_error(f"TTS command {self.command!r} is unavailable")
            return False
        if self._closed:
            self._finish_event(event, "closed")
            self._record_error("AudioOutput is closed")
            return False
        with self._lock:
            if self._pending_text is not None:
                self._metrics["dropped"] += 1
            self._pending_text = text
            self._pending_mask = mask
            self._pending_event = event
        self._wake.set()
        return True

    def play_sequential(self, texts: list[str]) -> dict:
        """Play a fixed sequence to completion; used only by listening demos."""
        result = {
            "requested": 0,
            "started": 0,
            "completed": 0,
            "cancelled": 0,
            "dropped": 0,
        }
        if self._initial_error_present() or shutil.which(self.command) is None:
            self._record_error(f"TTS command {self.command!r} is unavailable")
            return result
        for text in texts:
            result["requested"] += 1
            argv = self._build_tts_argv(text)
            try:
                process = subprocess.Popen(
                    argv,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except (OSError, ValueError) as exc:
                self._record_error(f"Failed to start TTS process: {exc}")
                continue
            result["started"] += 1
            code = process.wait()
            if code == 0:
                result["completed"] += 1
            else:
                self._record_error(f"TTS process exited with code {code}")
        return result

    def _initial_error_present(self) -> bool:
        return any("voice" in message.lower() for message in self.errors)

    def announce(self, model_output, class_masks=None,
                 now: float | None = None) -> bool:
        self._metrics["announce_calls"] += 1
        mask = model_output_to_mask(model_output, class_masks)
        if mask is None:
            return False
        logical_now = time.perf_counter() if now is None else float(now)

        if self.policy == "stateful" and self.mapper is not None:
            state = mask_to_state(mask)
            result = self.mapper.update(state, logical_now)
            if result is None:
                return False
            text, kind, state_changed_at = result
            if not self.mapper.semantic_events:
                return False
            event = dict(self.mapper.semantic_events[-1])
            event.update({
                "policy": "stateful",
                "kind": kind,
                "state": state,
                "operation_at_request": state,
                "mask": mask,
                "at": logical_now,
                "logical_now": logical_now,
                "state_changed_at": state_changed_at,
            })
            self.speech_events.append(event)
            if not self.speak_text(text, mask=mask, event=event):
                event.setdefault("outcome", "request_failed")
                return False
            return True

        text = mask_to_speech(mask)
        if text is None or mask == self.last_mask:
            return False
        baseline_keys = {
            KEY_A: "start_accelerate",
            KEY_A | KEY_LEFT: "turn_left",
            KEY_A | KEY_RIGHT: "turn_right",
        }
        state = mask_to_state(mask)
        event = {
            "policy": "baseline",
            "kind": "action_change",
            "key": baseline_keys.get(mask),
            "state": state,
            "operation_at_request": state,
            "previous_state": (
                mask_to_state(self.last_mask) if self.last_mask is not None else None
            ),
            "mask": mask,
            "at": logical_now,
            "logical_now": logical_now,
            "state_changed_at": logical_now,
            "committed_at": logical_now,
            "text": text,
        }
        self.speech_events.append(event)
        if not self.speak_text(text, mask=mask, event=event):
            event.setdefault("outcome", "request_failed")
            return False
        self.last_mask = mask
        return True

    def reset(self) -> None:
        self.last_mask = None
        if self.mapper is not None:
            self.mapper.reset()
        self.speech_events.clear()

    def active_count(self) -> int:
        process = self._current_process
        return 1 if process is not None and process.poll() is None else 0

    def metrics(self) -> dict:
        with self._lock:
            values = dict(self._metrics)
        values["active_processes"] = self.active_count()
        values["residual_processes"] = self.active_count()
        values["error_count"] = len(self.errors)
        return values

    def wait_for_completion(self, timeout: float | None = None) -> bool:
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            with self._lock:
                pending = self._pending_text is not None
                process = self._current_process
            if not pending and process is None:
                return True
            if deadline is not None and time.monotonic() >= deadline:
                return False
            time.sleep(0.01)

    def wait_all(self) -> list[int]:
        self.wait_for_completion(timeout=10.0)
        return [] if self._last_exit_code is None else [self._last_exit_code]

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._stop.set()
        self._wake.set()
        if self._worker is not None and self._worker.is_alive():
            self._worker.join(timeout=1.0)
        self._stop_current_process()
        with self._lock:
            self._pending_text = None
            self._pending_mask = None
            self._pending_event = None
            self._current_event = None


def load_class_masks(checkpoint: str | Path) -> list[int]:
    """Read the action table from a behavior-cloning checkpoint, if torch exists."""
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError("torch is required to read checkpoint class_masks") from exc
    payload = torch.load(Path(checkpoint), map_location="cpu")
    class_masks = payload.get("class_masks")
    if not class_masks:
        raise ValueError(f"{checkpoint} has no class_masks")
    return [int(mask) for mask in class_masks]


def _percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * fraction))))
    return ordered[index]


def _stats(values: list[float]) -> dict:
    return {
        "p50_ms": _percentile(values, 0.50),
        "p95_ms": _percentile(values, 0.95),
        "max_ms": max(values) if values else None,
    }


COMPARISON_CONFIGS = (
    {"name": "baseline", "policy": "baseline", "debounce": 0.0, "vocabulary": "full"},
    {"name": "stateful_d025_full", "policy": "stateful", "debounce": 0.25, "vocabulary": "full"},
    {"name": "stateful_d035_full", "policy": "stateful", "debounce": 0.35, "vocabulary": "full"},
    {"name": "stateful_d050_full", "policy": "stateful", "debounce": 0.50, "vocabulary": "full"},
    {"name": "stateful_d035_short", "policy": "stateful", "debounce": 0.35, "vocabulary": "short"},
)

DIRECTION_KEYS = ("turn_left", "turn_right", "straighten_up")


def _load_control_steps(path: Path) -> list[dict]:
    steps: list[dict] = []
    previous_time: float | None = None
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if payload.get("type") != "control_step":
                continue
            mask_value = payload.get("predicted_mask")
            if mask_value is None:
                mask_value = payload.get("executed_mask")
            state = mask_to_state(mask_value)
            if state is None:
                continue
            try:
                mask = int(mask_value)
            except (TypeError, ValueError):
                continue
            try:
                raw_time = float(payload.get("wall_time"))
            except (TypeError, ValueError):
                raw_time = float("nan")
            if not math.isfinite(raw_time):
                raw_time = 0.0 if previous_time is None else previous_time + 0.1
            if previous_time is not None and raw_time <= previous_time:
                raw_time = previous_time + 0.001
            steps.append({
                "t": raw_time,
                "mask": mask,
                "state": state,
                "label": payload.get("predicted_label"),
                "segment": payload.get("segment"),
            })
            previous_time = raw_time
    return steps


def _raw_segments(steps: list[dict]) -> list[dict]:
    if not steps:
        return []
    intervals = [
        later["t"] - earlier["t"]
        for earlier, later in zip(steps, steps[1:])
        if later["t"] > earlier["t"]
    ]
    tail = _percentile(intervals, 0.50) or 0.1
    segments: list[dict] = []
    for step in steps:
        if not segments or segments[-1]["state"] != step["state"]:
            segments.append({
                "state": step["state"],
                "start": step["t"],
                "count": 1,
            })
        else:
            segments[-1]["count"] += 1
    for index, segment in enumerate(segments):
        segment["end"] = (
            segments[index + 1]["start"]
            if index + 1 < len(segments)
            else segment["start"] + tail
        )
        segment["duration"] = max(0.0, segment["end"] - segment["start"])
    return segments


def _offline_run(steps: list[dict], policy: str, debounce: float,
                 vocabulary: str) -> tuple[StatefulSpeechMapper | None, list[dict]]:
    events: list[dict] = []
    if policy == "baseline":
        baseline_keys = {
            KEY_A: "start_accelerate",
            KEY_A | KEY_LEFT: "turn_left",
            KEY_A | KEY_RIGHT: "turn_right",
        }
        last_mask: int | None = None
        for step in steps:
            mask = step["mask"]
            text = mask_to_speech(mask)
            if text is None or mask == last_mask:
                continue
            events.append({
                "policy": "baseline",
                "kind": "action_change",
                "key": baseline_keys.get(mask),
                "state": step["state"],
                "previous_state": mask_to_state(last_mask),
                "state_changed_at": step["t"],
                "committed_at": step["t"],
                "at": step["t"],
                "text": text,
            })
            last_mask = mask
        return None, events

    mapper = StatefulSpeechMapper(debounce=debounce, vocabulary=vocabulary)
    for step in steps:
        result = mapper.update(step["state"], step["t"])
        if result is None:
            continue
        text, kind, state_changed_at = result
        event = dict(mapper.semantic_events[-1])
        event.update({
            "policy": "stateful",
            "kind": kind,
            "state_changed_at": state_changed_at,
            "text": text,
        })
        events.append(event)
    if steps:
        mapper.finish(steps[-1]["t"])
    return mapper, events


def _summarize_offline(steps: list[dict], config: dict) -> dict:
    mapper, events = _offline_run(
        steps, config["policy"], config["debounce"], config["vocabulary"]
    )
    segments = _raw_segments(steps)
    raw_duration = {state: 0.0 for state in MASK_TO_STATE.values()}
    for segment in segments:
        raw_duration[segment["state"]] += segment["duration"]

    if mapper is None:
        filtered_runs: list[dict] = []
        retained_runs: list[dict] = segments
    else:
        filtered_runs = mapper.filtered_runs
        retained_runs = mapper.retained_runs
    retained_duration = {state: 0.0 for state in MASK_TO_STATE.values()}
    for run in retained_runs:
        retained_duration[run["state"]] += run["duration"]

    retention: dict[str, float | None] = {}
    for state, duration in raw_duration.items():
        retention[state] = (
            round(retained_duration[state] / duration, 4) if duration > 0 else None
        )

    key_counts: dict[str, int] = {}
    for event in events:
        key = event.get("key")
        if key is not None:
            key_counts[key] = key_counts.get(key, 0) + 1

    return {
        **config,
        "raw_segment_count": len(segments),
        "filtered_segment_count": len(filtered_runs),
        "filtered_duration_seconds": round(
            sum(run["duration"] for run in filtered_runs), 3
        ),
        "per_action_retention": retention,
        "speech_event_count": len(events),
        "key_counts": key_counts,
        "directional_instruction_count": sum(
            key_counts.get(key, 0) for key in DIRECTION_KEYS
        ),
        "first_events": [
            {key: event.get(key) for key in (
                "key", "state", "previous_state", "at", "state_changed_at", "text"
            )}
            for event in events[:12]
        ],
    }


def _evaluate_log(path: Path) -> int:
    steps = _load_control_steps(path)
    if not steps:
        print(f"No control_step rows with a supported mask in {path}", file=sys.stderr)
        return 2
    report = {
        "log": str(Path(path).resolve()),
        "control_steps": len(steps),
        "duration_seconds": round(steps[-1]["t"] - steps[0]["t"], 3),
        "configs": [_summarize_offline(steps, config) for config in COMPARISON_CONFIGS],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _replay_log(path: Path, policy: str, debounce: float, vocabulary: str,
                rate: int | None, voice: str, start_second: float,
                limit_seconds: float | None, time_scale: float,
                dry_run: bool) -> int:
    if time_scale <= 0:
        print("--time-scale must be positive", file=sys.stderr)
        return 2
    steps = _load_control_steps(path)
    if not steps:
        print(f"No control_step rows with a supported mask in {path}", file=sys.stderr)
        return 2
    start_time = steps[0]["t"] + start_second
    end_time = None if limit_seconds is None else start_time + limit_seconds
    selected = [
        step for step in steps
        if step["t"] >= start_time and (end_time is None or step["t"] <= end_time)
    ]
    if not selected:
        print("No control_step rows in the requested replay window", file=sys.stderr)
        return 2

    base_time = selected[0]["t"]
    timeline = [(step["t"] - base_time, step["state"]) for step in selected]

    def state_at(logical_time: float | None) -> str | None:
        if logical_time is None:
            return None
        found: str | None = None
        for step_time, state in timeline:
            if step_time > logical_time:
                break
            found = state
        return found

    adapter = AudioOutput(
        rate=rate, voice=voice, dry_run=dry_run,
        policy=policy, debounce=debounce, vocabulary=vocabulary,
    )
    call_times: list[float] = []
    previous_logical: float | None = None
    for step in selected:
        logical_time = step["t"] - base_time
        if previous_logical is not None:
            delay = (logical_time - previous_logical) / time_scale
            if delay > 0:
                time.sleep(delay)
        announce_started = time.perf_counter()
        adapter.announce(step["mask"], now=logical_time)
        call_times.append((time.perf_counter() - announce_started) * 1000.0)
        previous_logical = logical_time
    if adapter.mapper is not None and previous_logical is not None:
        adapter.mapper.finish(previous_logical)

    window_seconds = selected[-1]["t"] - selected[0]["t"]
    wait_timeout = max(10.0, window_seconds / max(time_scale, 1.0) + 10.0)
    wait_completed = adapter.wait_for_completion(timeout=wait_timeout)
    adapter.close()

    events = adapter.speech_events
    outcome_counts: dict[str, int] = {}
    state_change_latencies: list[float] = []
    sustained_latencies: list[float] = []
    changed_at_start = 0
    for event in events:
        outcome = str(event.get("outcome", "pending"))
        outcome_counts[outcome] = outcome_counts.get(outcome, 0) + 1
        logical_started_at = event.get("logical_started_at")
        state_changed_at = event.get("state_changed_at")
        kind = event.get("kind")
        if logical_started_at is not None and state_changed_at is not None:
            if kind in ("key", "action_change"):
                state_change_latencies.append(
                    max(0.0, logical_started_at - state_changed_at)
                )
            elif kind == "sustained" and event.get("at") is not None:
                sustained_latencies.append(
                    max(0.0, logical_started_at - event["at"])
                )
        observed_state = state_at(logical_started_at)
        if observed_state is not None and observed_state != event.get("state"):
            changed_at_start += 1

    started = sum("started_at" in event for event in events)
    completed = outcome_counts.get("completed", 0)
    cancelled = outcome_counts.get("cancelled", 0)
    report = {
        "log": str(Path(path).resolve()),
        "policy": policy,
        "debounce": debounce,
        "vocabulary": vocabulary,
        "voice": adapter.voice,
        "rate": rate,
        "dry_run": dry_run,
        "replay": {
            "start_second": start_second,
            "limit_seconds": limit_seconds,
            "time_scale": time_scale,
            "steps": len(selected),
            "window_seconds": round(window_seconds, 3),
        },
        "adapter": adapter.metrics(),
        "adapter_call_latency_ms": _stats(call_times),
        "speech_events": {
            "requested": len(events),
            "started": started,
            "outcome_counts": outcome_counts,
            "full_playback_rate": round(completed / started, 4) if started else None,
            "cancellation_rate": round(cancelled / started, 4) if started else None,
            "state_change_to_speech_latency_ms": _stats(
                [latency * 1000.0 for latency in state_change_latencies]
            ),
            "sustained_trigger_to_speech_latency_ms": _stats(
                [latency * 1000.0 for latency in sustained_latencies]
            ),
            "operation_changed_at_start": changed_at_start,
        },
        "wait_completed": wait_completed,
        "events": [
            {
                "key": event.get("key"),
                "state": event.get("state"),
                "text": event.get("text"),
                "outcome": event.get("outcome"),
                "logical_started_at": event.get("logical_started_at"),
                "state_changed_at": event.get("state_changed_at"),
            }
            for event in events[:20]
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _listen_vocabulary(vocabulary: str, rate: int | None, voice: str) -> int:
    keys = (
        "start_accelerate", "keep_accelerating", "turn_left", "keep_turning_left",
        "turn_right", "keep_turning_right", "straighten_up",
    )
    texts = [VOCABULARIES[vocabulary][key] for key in keys]
    adapter = AudioOutput(rate=rate, voice=voice)
    print(f"mode=sequential vocabulary={vocabulary}")
    print(f"voice={adapter.voice}")
    for key, text in zip(keys, texts):
        print(f"playing key={key} speech={text}")
    metrics = adapter.play_sequential(texts)
    print("playback_metrics=" + json.dumps(metrics, ensure_ascii=False))
    adapter.close()
    expected = {
        "requested": len(texts),
        "started": len(texts),
        "completed": len(texts),
        "cancelled": 0,
        "dropped": 0,
    }
    return 0 if metrics == expected else 1


def _listen_stateful_sequence(scenario: str, vocabulary: str,
                              rate: int | None, voice: str) -> int:
    schedule = (
        [(STATE_A, 4.2)] if scenario == "sustain" else [
            (STATE_LEFT, 3.6),
            (STATE_A, 2.0),
            (STATE_RIGHT, 3.6),
            (STATE_A, 1.5),
        ]
    )
    state_to_mask = {
        STATE_A: KEY_A,
        STATE_LEFT: KEY_A | KEY_LEFT,
        STATE_RIGHT: KEY_A | KEY_RIGHT,
    }
    adapter = AudioOutput(
        policy="stateful", debounce=0.35, vocabulary=vocabulary,
        rate=rate, voice=voice,
    )
    print(f"mode=stateful_sequence scenario={scenario} vocabulary={vocabulary}")
    print(f"voice={adapter.voice}")
    for state, duration in schedule:
        print(f"hold state={state} seconds={duration}")
    started = time.perf_counter()
    for state, duration in schedule:
        segment_end = time.perf_counter() + duration
        while time.perf_counter() < segment_end:
            now = time.perf_counter() - started
            adapter.announce(state_to_mask[state], now=now)
            time.sleep(0.05)
    if adapter.mapper is not None:
        adapter.mapper.finish(time.perf_counter() - started)
    adapter.wait_for_completion(timeout=15.0)
    adapter.close()
    events = [
        {
            "key": event.get("key"),
            "state": event.get("state"),
            "text": event.get("text"),
            "outcome": event.get("outcome"),
        }
        for event in adapter.speech_events
    ]
    print("semantic_events=" + json.dumps(events, ensure_ascii=False))
    print("playback_metrics=" + json.dumps(adapter.metrics(), ensure_ascii=False))
    expected_keys = (
        ("start_accelerate", "keep_accelerating") if scenario == "sustain" else
        ("turn_left", "keep_turning_left", "straighten_up",
         "turn_right", "keep_turning_right", "straighten_up")
    )
    actual_keys = tuple(event["key"] for event in events)
    return 0 if actual_keys == expected_keys else 1


def _self_test(speak: bool, wait: bool, rate: int | None, voice: str) -> int:
    class_masks = [KEY_A, KEY_A | KEY_RIGHT, KEY_A | KEY_LEFT]
    expected = [CLASS_INDEX_TO_SPEECH[index] for index in range(3)]

    for index, text in enumerate(expected):
        mask = model_output_to_mask(index, class_masks)
        assert mask == class_masks[index]
        assert mask_to_speech(mask) == text

    expected_backend = "windows" if platform.system() == "Windows" else "say"
    probe = AudioOutput(speaker=lambda _text: None, voice=None)
    assert probe.backend == expected_backend, probe.backend
    assert probe.command == (
        DEFAULT_WINDOWS_COMMAND if expected_backend == "windows" else DEFAULT_SAY_COMMAND
    ), probe.command
    probe.close()

    win_argv = _windows_tts_argv(
        "powershell", "Microsoft David", 220, "Turn right"
    )
    assert win_argv[0] == "powershell"
    assert "System.Speech.Synthesis.SpeechSynthesizer" in win_argv[-1]
    assert "SelectVoice('Microsoft David')" in win_argv[-1]
    assert "$s.Rate = 2" in win_argv[-1]
    assert _say_argv("say", "Albert", 220, "Turn right") == [
        "say", "-v", "Albert", "-r", "220", "Turn right"
    ]

    calls: list[str] = []
    adapter = AudioOutput(speaker=calls.append, voice=None)
    sequence = [0, 0, 1, 1, 2, 2, 0]
    started = time.monotonic()
    for index in sequence:
        adapter.announce(index, class_masks)
    elapsed = time.monotonic() - started

    assert calls == [
        "Accelerate", "Turn right", "Turn left", "Accelerate"
    ], calls
    assert elapsed < 0.5, elapsed
    assert model_output_to_mask(99, class_masks) is None
    assert model_output_to_mask({"predicted_mask": "abc"}) is None
    assert mask_to_speech(0) is None
    assert mask_to_speech(2) is None
    adapter.reset()
    assert adapter.announce(0, class_masks) is True
    adapter.close()

    mapper = StatefulSpeechMapper(debounce=0.35, vocabulary="full")
    for timestamp, state in (
        (0.0, STATE_A), (0.1, STATE_A), (0.4, STATE_A), (2.5, STATE_A),
        (3.0, STATE_LEFT), (3.1, STATE_A), (3.2, STATE_LEFT),
        (3.6, STATE_LEFT), (5.1, STATE_LEFT), (5.4, STATE_A), (5.8, STATE_A),
    ):
        mapper.update(state, timestamp)
    mapper.finish(5.9)
    assert [event["key"] for event in mapper.semantic_events] == [
        "start_accelerate", "keep_accelerating", "turn_left",
        "keep_turning_left", "straighten_up",
    ], mapper.semantic_events
    assert len(mapper.filtered_runs) == 1, mapper.filtered_runs

    print("mapping=3/3")
    print(f"tts_backend={expected_backend}")
    print("unknown_actions=ignored")
    print("duplicate_suppression=PASS")
    print("stateful_mapping=PASS")
    print("nonblocking_call=PASS")

    if speak:
        real = AudioOutput(rate=rate, voice=voice)
        print(f"voice={real.voice}")
        for text in expected:
            assert real.speak_text(text)
        codes = real.wait_all() if wait else None
        print(f"tts_requests={real.metrics()['play_requests']}")
        print(f"tts_actual_starts={real.metrics()['actual_starts']}")
        print(f"tts_exit_codes={codes if wait else 'not_waited'}")
        print("tts_errors=" + json.dumps(real.errors))
        real.close()
    else:
        print("tts=not_tested")

    return 0


def _lifecycle_test(rate: int, voice: str) -> int:
    class_masks = [KEY_A, KEY_A | KEY_RIGHT, KEY_A | KEY_LEFT]
    adapter = AudioOutput(rate=rate, voice=voice)

    sequences = {
        "same": [0, 0, 0],
        "left_right": [0, 2, 1],
        "left_return": [0, 2, 0],
        "rapid": [2, 1] * 8,
    }
    for name, sequence in sequences.items():
        delay = 0.04 if name != "rapid" else 0.006
        for index in sequence:
            adapter.announce(index, class_masks)
            time.sleep(delay)

    invalid_return = adapter.announce(99, class_masks)
    adapter.wait_for_completion(timeout=10.0)
    metrics = adapter.metrics()
    residual = adapter.active_count()
    adapter.close()

    error_adapter = AudioOutput(command="/usr/bin/false", voice=None)
    error_adapter.speak_text("x")
    error_adapter.wait_for_completion(timeout=5.0)
    error_observable = bool(error_adapter.errors)
    error_metrics = error_adapter.metrics()
    error_adapter.close()

    report = {
        "sequences": sequences,
        "invalid_action_returned": invalid_return,
        "playback_metrics": metrics,
        "residual_processes_after_close": residual,
        "tts_error_observable": error_observable,
        "tts_error_metrics": error_metrics,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    assert metrics["max_concurrent"] <= 1
    assert residual == 0
    assert not invalid_return
    assert error_observable
    return 0


def _integration_test(checkpoint: Path, iterations: int, rate: int, voice: str) -> int:
    sys.path.insert(0, str(checkpoint.parents[1]))
    import torch
    from src import model

    network, class_masks, _ = model.load_checkpoint(checkpoint, torch.device("cpu"))
    generator = torch.Generator().manual_seed(2026)
    observations = torch.rand(
        iterations, 1, 1, 160, 240, generator=generator, dtype=torch.float32
    )

    def run(adapter: AudioOutput) -> dict:
        adapter.reset()
        decision_times: list[float] = []
        adapter_times: list[float] = []
        indices: list[int] = []
        loop_start = time.perf_counter()
        with torch.inference_mode():
            for observation in observations:
                decision_start = time.perf_counter()
                logits = network(observation)
                index = int(logits.argmax(dim=1).item())
                adapter_start = time.perf_counter()
                adapter.announce(index, class_masks)
                adapter_times.append((time.perf_counter() - adapter_start) * 1000.0)
                decision_times.append((time.perf_counter() - decision_start) * 1000.0)
                indices.append(index)
        loop_seconds = time.perf_counter() - loop_start
        return {
            "loop_seconds": loop_seconds,
            "decision_latency": _stats(decision_times),
            "adapter_call_latency": _stats(adapter_times),
            "indices": indices,
        }

    disabled = AudioOutput(enabled=False, voice=None)
    disabled_result = run(disabled)
    disabled.close()

    enabled = AudioOutput(rate=rate, voice=voice)
    enabled_result = run(enabled)
    enabled.wait_for_completion(timeout=10.0)
    enabled_metrics = enabled.metrics()
    enabled_errors = list(enabled.errors)
    enabled.close()

    report = {
        "checkpoint": str(checkpoint),
        "class_masks": class_masks,
        "iterations": iterations,
        "voice": enabled.voice,
        "rate": rate,
        "disabled": {key: value for key, value in disabled_result.items() if key != "indices"},
        "enabled": {key: value for key, value in enabled_result.items() if key != "indices"},
        "decision_indices_match": disabled_result["indices"] == enabled_result["indices"],
        "enabled_playback_metrics": enabled_metrics,
        "enabled_errors": enabled_errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    assert report["decision_indices_match"]
    assert report["enabled"]["adapter_call_latency"]["p95_ms"] <= 5.0
    return 0


def _listen_demo(checkpoint: Path, rate: int, voice: str) -> int:
    del checkpoint
    adapter = AudioOutput(rate=rate, voice=voice)
    print("mode=sequential")
    print(f"voice={adapter.voice}")
    texts = [CLASS_INDEX_TO_SPEECH[index] for index in (0, 1, 2)]
    for index, text in zip((0, 1, 2), texts):
        print(f"playing class_index={index} speech={text}")
    metrics = adapter.play_sequential(texts)
    print("playback_metrics=" + json.dumps(metrics, ensure_ascii=False))
    adapter.close()
    expected = {"requested": 3, "started": 3, "completed": 3, "cancelled": 0, "dropped": 0}
    return 0 if metrics == expected else 1


def _listen_simulate(checkpoint: Path, rate: int, voice: str) -> int:
    del checkpoint
    adapter = AudioOutput(rate=rate, voice=voice)
    print("mode=realtime_replacement")
    print(f"voice={adapter.voice}")
    sequence = [0, 0, 0, 2, 1, 0, 2, 1, 2, 1, 0]
    for index in sequence:
        print(f"action class_index={index} speech={CLASS_INDEX_TO_SPEECH[index]}")
        adapter.announce(index, DEMO_CLASS_MASKS)
        time.sleep(0.18)
    adapter.wait_for_completion(timeout=10.0)
    print("playback_metrics=" + json.dumps(adapter.metrics(), ensure_ascii=False))
    adapter.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--speak", action="store_true",
                        help="With --self-test, actually speak the three mapped phrases")
    parser.add_argument("--wait-for-speech", action="store_true",
                        help="For tests only: wait for spawned TTS process")
    parser.add_argument("--rate", type=int, default=None,
                        help="Speech rate; higher is faster (say WPM, mapped on Windows)")
    parser.add_argument("--voice", default="auto",
                        help="System TTS voice; default selects an installed en-US voice")
    parser.add_argument("--phrase", default=None, help="Speak an arbitrary test phrase")
    parser.add_argument("--mask", type=int, default=None, help="Speak one raw GBA button mask")
    parser.add_argument("--checkpoint", default=None,
                        help="Checkpoint providing class_masks for --class-index")
    parser.add_argument("--class-index", type=int, default=None,
                        help="Model class index to speak; requires --checkpoint")
    parser.add_argument("--policy", choices=("baseline", "stateful"), default="baseline",
                        help="Speech policy used by announce and --replay-log")
    parser.add_argument("--debounce", type=float, default=0.35,
                        help="Minimum stable state duration before stateful speech")
    parser.add_argument("--vocabulary", choices=("full", "short"), default="full",
                        help="Stateful speech vocabulary")
    parser.add_argument("--lifecycle-test", action="store_true")
    parser.add_argument("--integration-test", action="store_true")
    parser.add_argument("--iterations", type=int, default=120)
    parser.add_argument("--listen-demo", action="store_true",
                        help="Baseline sequential demo of the three original phrases")
    parser.add_argument("--listen-simulate", action="store_true",
                        help="Baseline realtime-replacement demo")
    parser.add_argument("--listen-full", action="store_true",
                        help="Sequentially speak the full stateful vocabulary")
    parser.add_argument("--listen-short", action="store_true",
                        help="Sequentially speak the short stateful vocabulary")
    parser.add_argument("--listen-sustain", action="store_true",
                        help="Stateful demo: sustained acceleration and Keep accelerating")
    parser.add_argument("--listen-turns", action="store_true",
                        help="Stateful demo: left/right turns and Straighten up")
    parser.add_argument("--evaluate-log", type=Path, default=None,
                        help="Offline comparison over one real events.jsonl")
    parser.add_argument("--replay-log", type=Path, default=None,
                        help="Replay one real events.jsonl through AudioOutput")
    parser.add_argument("--start-second", type=float, default=0.0,
                        help="Offset into the replay log, in seconds")
    parser.add_argument("--limit-seconds", type=float, default=None,
                        help="Bound the replay window, in seconds")
    parser.add_argument("--time-scale", type=float, default=1.0,
                        help="Replay rate multiplier; 1.0 preserves original intervals")
    parser.add_argument("--dry-run", action="store_true", help="Do not start TTS")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    default_checkpoint = Path(__file__).resolve().parent / (
        "Project2/SupervisedLearning/checkpoints/bc_model_v8.pt"
    )
    checkpoint = Path(args.checkpoint) if args.checkpoint else default_checkpoint

    if args.self_test:
        return _self_test(args.speak, args.wait_for_speech, args.rate, args.voice)

    if args.lifecycle_test:
        return _lifecycle_test(args.rate or 220, args.voice)

    if args.integration_test:
        return _integration_test(checkpoint, args.iterations, args.rate or 220, args.voice)

    if args.listen_demo:
        return _listen_demo(checkpoint, args.rate, args.voice)

    if args.listen_simulate:
        return _listen_simulate(checkpoint, args.rate, args.voice)

    if args.listen_full:
        return _listen_vocabulary("full", args.rate, args.voice)

    if args.listen_short:
        return _listen_vocabulary("short", args.rate, args.voice)

    if args.listen_sustain:
        return _listen_stateful_sequence("sustain", args.vocabulary, args.rate, args.voice)

    if args.listen_turns:
        return _listen_stateful_sequence("turns", args.vocabulary, args.rate, args.voice)

    if args.evaluate_log is not None:
        return _evaluate_log(args.evaluate_log)

    if args.replay_log is not None:
        return _replay_log(
            args.replay_log, args.policy, args.debounce, args.vocabulary,
            args.rate, args.voice, args.start_second, args.limit_seconds,
            args.time_scale, args.dry_run,
        )

    adapter = AudioOutput(
        rate=args.rate, voice=args.voice, dry_run=args.dry_run,
        policy=args.policy, debounce=args.debounce, vocabulary=args.vocabulary,
    )

    if args.phrase is not None:
        print(f"speech={args.phrase!r}")
        return 0 if adapter.speak_text(args.phrase) else 1

    if args.mask is not None:
        text = mask_to_speech(args.mask)
        if text is None:
            print(f"unsupported_mask={args.mask}", file=sys.stderr)
            return 2
        print(f"speech={text!r}")
        return 0 if adapter.speak_text(text) else 1

    if args.class_index is not None:
        class_masks = load_class_masks(checkpoint)
        spoken = adapter.announce(args.class_index, class_masks)
        adapter.wait_for_completion(timeout=10.0)
        adapter.close()
        if not spoken:
            print("unsupported_or_duplicate_action", file=sys.stderr)
            return 2
        return 0

    parser.print_help()
    adapter.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
