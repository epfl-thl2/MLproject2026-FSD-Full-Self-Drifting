"""Stage 5.3 passive human-racing recorder.

The recorder observes a player who is driving mGBA normally.  It never injects
keys, steps frames, pauses, restores state, or runs the CNN.  The Lua bridge
appends one row per emulator frame with the *effective* GBA key mask
(``emu:getKeys()``), frame number and telemetry.  Python groups those rows into
races using the Stage 5.2 calibrated lap/checkpoint/timer/race_state semantics,
and writes frame-numbered screenshots at the configured decision interval.

Output is audit data under a non-training directory with an explicit
``data_source=human_passive_recording`` and ``split=integration_test``.  It is
never discovered by :mod:`dataset` and is not converted to supervised NPZ in
this stage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import select
import signal
import socket
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from . import common, evaluation, stage5_env

SUPERVISED_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = SUPERVISED_DIR.parent
RL_SRC_DIR = PROJECT_DIR / "ReinforceLearning" / "src"
if str(RL_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(RL_SRC_DIR))

import observation  # noqa: E402
import passive_bridge  # noqa: E402


ACTIVE_RACE_STATES = stage5_env.ACTIVE_RACE_STATES
PRESTART_LAP = stage5_env.PRESTART_LAP
# Stage 5.2 only calibrated Peach Circuit (Reference 35).  Never apply it as a
# global constant: other tracks use the Reference table in config.CHECKPOINT_SPANS.
DEFAULT_CHECKPOINT_SPAN = 29
# Frames to keep observing after lap=3 crossing before declaring the settlement
# unobserved.  The 5.4 race reached race_state=4 654 frames after crossing, well
# inside this window; ending on the first non-active state was premature.
SETTLE_FRAME_LIMIT = 1200
DECISION_FRAMES = int(common.DECISION_FRAMES)
CLASS_MASKS = (1, 17, 33)
# GBA button bits used by the current CNN action space.
GBA_A = 1 << common.KEY_BITS["a"]
GBA_RIGHT = 1 << common.KEY_BITS["right"]
GBA_LEFT = 1 << common.KEY_BITS["left"]


def repair_trailing_jsonl(path: str | Path) -> int:
    """Atomically remove one interrupted final row; reject interior damage."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return 0
    raw = path.read_bytes()
    lines = raw.splitlines(keepends=True)
    valid_end = 0
    for index, line in enumerate(lines):
        try:
            json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            if index != len(lines) - 1:
                raise RuntimeError(
                    f"Malformed passive frame row {index + 1} before EOF"
                ) from error
            temporary = path.with_name(path.name + ".repair.tmp")
            with temporary.open("wb") as handle:
                handle.write(raw[:valid_end])
                handle.flush()
                os.fsync(handle.fileno())
            temporary.replace(path)
            return 1
        valid_end += len(line)
    return 0


def compatible_action(keys: int) -> int | None:
    """Map effective player keys to {A, A+Right, A+Left}; None if unsupported.

    The mapping is conservative: any B/L/R/Start/Select or simultaneous left+
    right makes the raw input outside the current CNN action space and is
    marked unsupported rather than coerced into a different action.
    """
    keys = int(keys)
    supported = GBA_A | GBA_LEFT | GBA_RIGHT
    if keys & ~supported:
        return None
    if not keys & GBA_A:
        return None
    left, right = bool(keys & GBA_LEFT), bool(keys & GBA_RIGHT)
    if left and right:
        return None
    if left:
        return 33
    if right:
        return 17
    return 1


def decode_telemetry(name: str, value: str | int | None) -> int | None:
    """Decode one raw telemetry hex string with the shared memory map."""
    if value is None:
        return None
    if isinstance(value, (int, np.integer)):
        return int(value)
    try:
        _address, dtype = common.rl_config.MEMORY_FIELDS[name]
        return int(observation.decode_value(bytes.fromhex(str(value)), dtype))
    except (KeyError, TypeError, ValueError):
        return None


def checkpoint_span_from_telemetry(telemetry: dict[str, Any]) -> tuple[int | None, int | None, str]:
    """Resolve a Reference checkpoint span from the recorded track field.

    The field can be stale in a save-state-derived race, so callers must also
    compare it with observed checkpoint values before trusting it.
    """
    if not telemetry or telemetry.get("track") is None:
        return None, None, "unavailable"
    track_id = decode_telemetry("track", telemetry.get("track"))
    if track_id is None:
        return None, None, "undecodable"
    span = common.rl_config.CHECKPOINT_SPANS.get(track_id)
    if span is None:
        return None, track_id, "unknown_track"
    return span, track_id, "track_table"


def resolve_checkpoint_span(
    telemetry: dict[str, Any], observed_cp: int | None, explicit_span: int | None = None
) -> tuple[int, str, int | None, str]:
    """Choose a span without mutating Reference config.

    If the track table disagrees with an observed checkpoint value, prefer the
    smallest configured span that actually covers the observation and report
    the conflict.  This is how the 5.4 Riverside Park race (stale track=35 but
    cp up to 48) is attributed to Reference 23 / span 49.
    """
    if explicit_span:
        return int(explicit_span), "explicit_override", None, ""
    span, track_id, source = checkpoint_span_from_telemetry(telemetry)
    if span is not None and observed_cp is not None and observed_cp >= span:
        # The lap's last gate is span-1, so cp+1 is the natural span candidate.
        # Only accept it when the Reference table contains that exact value;
        # picking the smallest larger span would misclassify 32/36/40/44 as
        # different tracks instead of one 49-gate course.
        candidate = observed_cp + 1
        if candidate in common.rl_config.CHECKPOINT_SPANS.values():
            note = (
                f"observed cp={observed_cp} exceeds track {track_id} span={span}; "
                f"using configured span {candidate} implied by the gate sequence"
            )
            return candidate, "observed_cp_override", track_id, note
    if span is not None:
        return span, source, track_id, ""
    return DEFAULT_CHECKPOINT_SPAN, source or "default_peach_scope", track_id, ""


def load_frame_rows(path: str | Path) -> list[dict[str, Any]]:
    """Read JSONL without changing it; tolerate one interrupted final row."""
    rows: list[dict[str, Any]] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def decision_samples(rows: list[dict[str, Any]], interval: int = DECISION_FRAMES) -> list[dict[str, Any]]:
    """Align screenshots at frame F with the keys held over [F, F+interval-1].

    The Lua bridge captures a screenshot on frames divisible by ``interval``.
    A CNN label is held for exactly ``interval`` frames, so a sample is strict
    only when every frame in that window agrees with the anchor key mask.
    """
    by_frame: dict[int, dict[str, Any]] = {}
    for row in rows:
        try:
            frame = int(row["frame"])
        except (KeyError, TypeError, ValueError):
            continue
        by_frame[frame] = row
    samples: list[dict[str, Any]] = []
    for frame in sorted(by_frame):
        if frame % interval != 0:
            continue
        anchor = by_frame[frame]
        keys = int(anchor.get("keys", 0) or 0)
        window = [by_frame.get(frame + offset) for offset in range(interval)]
        window_keys = [
            None if row is None else int(row.get("keys", 0) or 0) for row in window
        ]
        complete = all(key is not None for key in window_keys)
        stable = complete and all(key == keys for key in window_keys)
        samples.append({
            "frame": frame,
            "keys": keys,
            "window_keys": window_keys,
            "complete": complete,
            "stable": stable,
            "anchor_action": compatible_action(keys),
            "strict_action": compatible_action(keys) if stable else None,
        })
    return samples


def decision_stats(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Report anchor vs strict decision-interval compatibility separately."""
    anchor = Counter(sample["anchor_action"] for sample in samples)
    strict = Counter(sample["strict_action"] for sample in samples)
    return {
        "interval_frames": DECISION_FRAMES,
        "sample_count": len(samples),
        "complete_windows": sum(1 for sample in samples if sample["complete"]),
        "incomplete_windows": sum(1 for sample in samples if not sample["complete"]),
        "stable_windows": sum(1 for sample in samples if sample["stable"]),
        "mixed_windows": sum(
            1 for sample in samples if sample["complete"] and not sample["stable"]
        ),
        "anchor_compatible_counts": {
            str(key): value for key, value in sorted(anchor.items(), key=lambda item: str(item[0]))
        },
        "strict_compatible_counts": {
            str(key): value for key, value in sorted(strict.items(), key=lambda item: str(item[0]))
        },
        "anchor_unsupported_frames": anchor.get(None, 0),
        "strict_unsupported_samples": strict.get(None, 0),
    }


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class PassiveRaceTracker:
    """Pure lifecycle state machine for one continuous human race."""

    def __init__(self, race_id: str, parent_state_id: str | None = None,
                 checkpoint_span: int | None = None, span_source: str = "manual",
                 settle_frame_limit: int = SETTLE_FRAME_LIMIT):
        self.race_id = race_id
        self.parent_state_id = parent_state_id
        self.checkpoint_span = checkpoint_span
        self.span_source = span_source if checkpoint_span is not None else "unresolved"
        self.span_note = ""
        self.track_id: int | None = None
        self.settle_frame_limit = int(settle_frame_limit)
        self.span_conflicts: list[dict[str, Any]] = []
        self.settle_start_frame: int | None = None
        self.official_place_raw: int | None = None
        self.rows: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.started = False
        self.finished = False
        self.termination_reason: str | None = None
        self.previous: dict[str, Any] | None = None
        self.start_frame: int | None = None
        self.start_time: int | None = None
        self.lap_start_time: int | None = None
        self.start_lap: int | None = None
        self.last_lap: int | None = None
        self.last_cp: int | None = None
        self.checkpoints: list[dict[str, Any]] = []
        self.laps: list[dict[str, Any]] = []
        self.forward_cp_progress = 0
        self.last_effective_keys: int | None = None
        self.action_changes: list[dict[str, Any]] = []
        self.pause_frames = 0
        self.settlement_frames = 0
        self.phase = "waiting"  # waiting / recording / paused / settling / ended
        self.pause_events: list[dict[str, Any]] = []
        self.resume_events: list[dict[str, Any]] = []
        self.last_pause_frame: int | None = None

    @staticmethod
    def _telemetry(row: dict[str, Any]) -> dict[str, Any]:
        return dict(row.get("telemetry") or {})

    @staticmethod
    def _decode_field(name: str, value: str | int | None) -> int | None:
        return decode_telemetry(name, value)

    def normalized(self, row: dict[str, Any]) -> dict[str, Any]:
        t = self._telemetry(row)
        out = dict(t)
        out["frame"] = int(row.get("frame", -1))
        out["keys"] = int(row.get("keys", 0) or 0)
        for name in ("lap", "cp", "time", "race_state", "speed", "place", "terrainType", "isGoingBackwards"):
            out[name] = self._decode_field(name, t.get(name))
        return out

    @staticmethod
    def _active(state: dict[str, Any]) -> bool:
        lap = state.get("lap")
        return state.get("race_state") in ACTIVE_RACE_STATES and isinstance(lap, int) and 0 <= lap < 3

    def _looks_like_restart(self, state: dict[str, Any]) -> bool:
        """Joint signal: prestart sentinel + timer reset + state/frame continuity.

        A single lap/CP backshift is not enough: checkpoints wrap and the menu
        can briefly show stale lap values.  Require the calibrated prestart
        sentinel (or a large lap backshift) together with a timer reset while
        frames keep advancing.
        """
        prev = self.previous or {}
        prev_lap, lap = prev.get("lap"), state.get("lap")
        prev_time, curr_time = prev.get("time"), state.get("time")
        frame_ok = isinstance(state.get("frame"), int) and isinstance(prev.get("frame"), int) \
            and state["frame"] > prev["frame"]
        sentinel = lap == PRESTART_LAP or prev_lap == PRESTART_LAP
        big_backshift = (
            isinstance(prev_lap, int) and isinstance(lap, int)
            and 0 <= lap < 3 and prev_lap >= 3 and lap <= 1
        )
        timer_reset = (
            isinstance(prev_time, int) and isinstance(curr_time, int)
            and prev_time > 0 and curr_time < prev_time
        )
        return frame_ok and (sentinel or big_backshift) and timer_reset

    def _looks_like_abandon(self, state: dict[str, Any]) -> bool:
        """Reliable abandon signal: active race telemetry drops to a menu state
        *without* a prior lap3 crossing.  Otherwise退出原因保持中性。"""
        if self.termination_reason == "lap3_crossing":
            return False
        prev = self.previous or {}
        finish_states = frozenset(int(v) for v in common.rl_config.FINISH_RACE_STATES)
        state_rs = state.get("race_state")
        return (
            prev.get("race_state") in ACTIVE_RACE_STATES
            and state_rs not in ACTIVE_RACE_STATES
            and state_rs != 4
            and state_rs not in finish_states
            and isinstance(state.get("lap"), int)
            and 0 <= state["lap"] < 3
        )

    def update(self, frame_row: dict[str, Any]) -> list[dict[str, Any]]:
        """Consume one Lua frame row; return lifecycle events emitted."""
        state = self.normalized(frame_row)
        telemetry = self._telemetry(frame_row)
        self.rows.append({"frame": state["frame"], "keys": state["keys"], "telemetry": telemetry})
        events: list[dict[str, Any]] = []

        if self.checkpoint_span is None or self.span_source == "track_table":
            # Do not switch spans on an isolated high cp: a single lap can show
            # 32/36/40 that also fit other Reference tables.  Wrap evidence is
            # handled in the checkpoint block below.
            span, source, track_id, note = resolve_checkpoint_span(telemetry, None)
            if track_id is not None:
                self.track_id = track_id
            if span is not None and span != self.checkpoint_span:
                if self.checkpoint_span is not None:
                    conflict = {
                        "frame": state["frame"], "from": self.checkpoint_span,
                        "to": span, "source": source, "note": note,
                    }
                    if conflict not in self.span_conflicts:
                        self.span_conflicts.append(conflict)
                        self.events.append({"type": "checkpoint_span_recalibrated", **conflict})
                self.checkpoint_span = span
                self.span_source = source
                self.span_note = note

        if self.last_effective_keys != state["keys"]:
            self.action_changes.append({
                "frame": state["frame"], "from": self.last_effective_keys,
                "to": state["keys"], "compatible_action": compatible_action(state["keys"]),
            })
            self.last_effective_keys = state["keys"]

        # Restart detection takes precedence while recording: close this race
        # with a neutral reason and let the manager create a fresh one on the
        # next confirmed standing start.
        if self.phase == "recording" and self._looks_like_restart(state):
            self.finished = True
            self.phase = "ended"
            self.termination_reason = "race_restarted"
            event = {"type": "race_restarted", "frame": state["frame"], "lap": state.get("lap"), "time": state.get("time")}
            events.append(event)
            self.events.append(event)
            self.previous = state
            return events

        if not self.started:
            prev = self.previous or {}
            crossed = prev.get("lap") == PRESTART_LAP and state.get("lap") == 0 and self._active(state)
            timer_started = (
                self._active(state) and isinstance(state.get("time"), int)
                and isinstance(prev.get("time"), int) and state["time"] > prev["time"]
            )
            if crossed or timer_started:
                self.started = True
                self.phase = "recording"
                self.start_frame = state["frame"]
                self.start_time = state["time"]
                self.lap_start_time = state["time"]
                self.start_lap = state["lap"]
                self.last_lap = state["lap"]
                self.last_cp = state["cp"]
                events.append({"type": "race_start", "frame": state["frame"], "lap": state["lap"], "time": state["time"]})
            self.events.extend(events)
            self.previous = state
            return events

        if self.finished:
            self.previous = state
            return events

        lap, cp, race_state = state.get("lap"), state.get("cp"), state.get("race_state")

        if race_state == 4 and isinstance(lap, int) and lap < 3:
            self.pause_frames += 1
            if self.phase != "paused":
                self.phase = "paused"
                self.last_pause_frame = state["frame"]
                event = {"type": "pause", "frame": state["frame"], "lap": lap, "time": state["time"]}
                self.pause_events.append(event)
                events.append(event)
            self.previous = state
            return events

        if self.phase == "paused" and self._active(state):
            self.phase = "recording"
            event = {"type": "resume", "frame": state["frame"], "lap": lap, "time": state["time"],
                     "paused_frames": state["frame"] - (self.last_pause_frame or state["frame"])}
            self.resume_events.append(event)
            events.append(event)

        if lap is not None and lap >= 3 and self.termination_reason != "lap3_crossing":
            final_lap_time = (state["time"] or 0) - (self.lap_start_time or 0)
            final_lap_index = self.last_lap
            if isinstance(final_lap_index, int):
                self.laps.append({
                    "lap_index": final_lap_index,
                    "end_frame": state["frame"],
                    "end_time": state["time"],
                    "lap_time_raw": final_lap_time,
                    "kind": "standing" if final_lap_index == 0 else "flying",
                })
            self.termination_reason = "lap3_crossing"
            self.phase = "settling"
            self.settle_start_frame = state["frame"]
            self.last_lap = int(lap)  # prevent ghost lap_complete in settling
            events.append({"type": "lap3_crossing", "frame": state["frame"], "lap": lap,
                           "time": state["time"], "final_lap_time_raw": final_lap_time})
            self.events.extend(events)
            self.previous = state
            return events

        if self.termination_reason == "lap3_crossing":
            self.settlement_frames += 1
            finish_states = frozenset(int(v) for v in common.rl_config.FINISH_RACE_STATES)
            if race_state == 4:
                self.finished = True
                self.phase = "ended"
                self.termination_reason = "official_finish_candidate"
                self.official_place_raw = state.get("place")
                events.append({
                    "type": "official_finish_candidate", "frame": state["frame"],
                    "lap": lap, "time": state["time"], "settlement_frames": self.settlement_frames,
                    "place_raw": self.official_place_raw,
                    "place_display": None if self.official_place_raw is None else self.official_place_raw + 1,
                    "place_status": "observed_raw_unverified_for_this_track",
                })
                self.events.extend(events)
                self.previous = state
                return events
            if race_state in finish_states or (
                self.settle_start_frame is not None
                and state["frame"] - self.settle_start_frame >= self.settle_frame_limit
            ):
                self.finished = True
                self.phase = "ended"
                self.termination_reason = "race_finished_unsettled"
                events.append({"type": "race_finished_unsettled", "frame": state["frame"],
                               "race_state": race_state, "settlement_frames": self.settlement_frames})
                self.events.extend(events)
                self.previous = state
                return events
            # Intermediate result/menu animation states (e.g. 150/231) are not
            # proof of settlement.  Keep observing within the bounded window.
            self.previous = state
            return events

        if race_state not in ACTIVE_RACE_STATES:
            self.finished = True
            self.phase = "ended"
            if self._looks_like_abandon(state):
                self.termination_reason = "race_abandoned"
                events.append({"type": "race_abandoned", "frame": state["frame"], "race_state": race_state})
            else:
                # Neutral label: do not infer player intent from ambiguous exit.
                self.termination_reason = "race_ended_unspecified"
                events.append({"type": "race_ended_unspecified", "frame": state["frame"], "race_state": race_state})
            self.events.extend(events)
            self.previous = state
            return events

        if self.phase == "settling":
            # Settlement frames are not driving frames; do not emit lap/checkpoint.
            self.previous = state
            return events

        span = self.checkpoint_span or DEFAULT_CHECKPOINT_SPAN
        if (
            isinstance(cp, int) and isinstance(self.last_cp, int)
            and cp < self.last_cp and self.last_cp + 1 != span
            and self.last_cp + 1 in common.rl_config.CHECKPOINT_SPANS.values()
        ):
            old_span = span
            span = self.last_cp + 1
            conflict = {
                "frame": state["frame"], "from": old_span, "to": span,
                "source": "observed_wrap_override",
                "note": f"checkpoint wrapped from {self.last_cp} to {cp}",
            }
            self.checkpoint_span = span
            self.span_source = "observed_wrap_override"
            self.span_note = conflict["note"]
            if conflict not in self.span_conflicts:
                self.span_conflicts.append(conflict)
                self.events.append({"type": "checkpoint_span_recalibrated", **conflict})
        if isinstance(lap, int) and isinstance(self.last_lap, int) and lap > self.last_lap:
            lap_time = (state["time"] or 0) - (self.lap_start_time or 0)
            self.laps.append({
                "lap_index": self.last_lap, "end_frame": state["frame"], "end_time": state["time"],
                "lap_time_raw": lap_time,
                "kind": "standing" if self.last_lap == 0 else "flying",
            })
            events.append({"type": "lap_complete", "frame": state["frame"], "lap": self.last_lap,
                           "lap_time_raw": lap_time})
            self.lap_start_time = state["time"]
            self.last_lap = lap

        if isinstance(cp, int) and isinstance(self.last_cp, int) and cp != self.last_cp:
            delta = (cp - self.last_cp) % span
            if 0 < delta <= span // 2 and (state.get("isGoingBackwards") or 0) <= common.rl_config.BACKWARDS_THRESHOLD:
                self.forward_cp_progress += delta
                self.checkpoints.append({"frame": state["frame"], "checkpoint": cp, "lap": lap,
                                         "forward_delta": delta, "checkpoint_span": span})
                events.append({"type": "checkpoint", "frame": state["frame"], "checkpoint": cp,
                               "lap": lap, "forward_delta": delta})
            self.last_cp = cp

        self.events.extend(events)
        self.previous = state
        return events

    def summary(self) -> dict[str, Any]:
        actions = Counter(r["keys"] for r in self.rows)
        compatible = Counter(compatible_action(r["keys"]) for r in self.rows)
        return {
            "schema": "stage5_3_race_summary_v1",
            "race_id": self.race_id,
            "parent_state_id": self.parent_state_id,
            "data_source": "human_passive_recording",
            "split": "integration_test",
            "data_usage": "human_raw_recording_not_training",
            "started": self.started,
            "finished": self.finished,
            "termination_reason": self.termination_reason,
            "checkpoint_span": self.checkpoint_span,
            "checkpoint_span_source": self.span_source,
            "checkpoint_span_note": self.span_note,
            "track_id_from_memory": self.track_id,
            "checkpoint_span_conflicts": self.span_conflicts,
            "settlement_frames": self.settlement_frames,
            "official_place_raw": self.official_place_raw,
            "official_place_status": (
                "observed_raw_unverified_for_this_track" if self.official_place_raw is not None else None
            ),
            "frame_count": len(self.rows),
            "frame_start": self.rows[0]["frame"] if self.rows else None,
            "frame_end": self.rows[-1]["frame"] if self.rows else None,
            "start_frame": self.start_frame,
            "start_time_raw": self.start_time,
            "lap_events": self.laps,
            "checkpoint_count": len(self.checkpoints),
            "forward_cp_progress": self.forward_cp_progress,
            "checkpoints": self.checkpoints,
            "action_changes": self.action_changes,
            "raw_key_counts": {str(k): v for k, v in sorted(actions.items())},
            "compatible_action_counts": {str(k): v for k, v in compatible.items()},
            "unsupported_action_frames": compatible.get(None, 0),
            "pause_frames": self.pause_frames,
            "phase": self.phase,
            "pause_events": self.pause_events,
            "resume_events": self.resume_events,
            "events": self.events,
        }


@dataclass
class PassiveRecorder:
    collection_id: str
    output_root: Path
    host: str = "127.0.0.1"
    port: int = 0
    capture_every: int = DECISION_FRAMES
    checkpoint_span: int | None = None
    max_races: int = 0
    session_id: str = ""
    lua_path: Path | None = None
    jsonl_path: Path | None = None
    screenshot_root: Path | None = None
    reader: Any = None
    races: list[PassiveRaceTracker] = field(default_factory=list)
    current: PassiveRaceTracker | None = None
    waiting_probe: PassiveRaceTracker | None = None
    interrupted: bool = False
    trailing_partial_rows_removed: int = 0
    reached_max_races: bool = False
    stop_requested: bool = False
    stop_reason: str = ""
    session_active: bool = False
    passive_started: bool = False
    listen_stdin: bool = True
    decision_analysis: dict[str, Any] = field(default_factory=dict)
    _stopped: bool = False
    _previous_sigint: Any = None

    def __post_init__(self) -> None:
        self.output_root = Path(self.output_root)
        if not self.session_id:
            self.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.session_dir = self.output_root / self.collection_id / self.session_id
        self.session_dir.mkdir(parents=True, exist_ok=False)
        self.screenshot_root = self.session_dir / "screenshots"
        self.screenshot_root.mkdir(parents=True, exist_ok=True)
        self.jsonl_path = self.session_dir / "frames.jsonl"
        self.lua_path = self.session_dir / "passive_state_reader.lua"
        generated = passive_bridge.write_passive_bridge(
            self.lua_path, host=self.host, port=self.port,
            screenshot_dir=self.screenshot_root, capture_every=self.capture_every,
        )
        self.session_token = generated["session_token"]

    def _new_tracker(self, race_id: str) -> PassiveRaceTracker:
        return PassiveRaceTracker(
            race_id=race_id, parent_state_id="current_player_state",
            checkpoint_span=self.checkpoint_span,
            span_source="explicit_override" if self.checkpoint_span else "unresolved",
        )

    def _new_race(self) -> PassiveRaceTracker:
        race_id = f"race_{len(self.races) + 1:03d}"
        tracker = self._new_tracker(race_id)
        self.races.append(tracker)
        self.current = tracker
        return tracker

    def _persist_race(self, tracker: PassiveRaceTracker) -> None:
        race_dir = self.session_dir / tracker.race_id
        race_dir.mkdir(parents=True, exist_ok=True)
        evaluation.write_json(race_dir / "summary.json", tracker.summary())
        (race_dir / "events.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in tracker.events),
            encoding="utf-8",
        )
        # Per-race frame rows are slices of the global JSONL by frame index;
        # keep a copy so a race remains self-contained and traceable.
        (race_dir / "frames.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in tracker.rows),
            encoding="utf-8",
        )

    def _dashboard(self, status: str, tracker: PassiveRaceTracker | None = None,
                   detail: str = "") -> None:
        line = f"[DASHBOARD] {status}"
        if tracker is not None:
            line += (f" race={tracker.race_id} phase={tracker.phase} "
                     f"laps={len(tracker.laps)} samples={len(tracker.rows)} "
                     f"reason={tracker.termination_reason or '-'}")
        if detail:
            line += f" | {detail}"
        print(line, flush=True)

    def start_session(self) -> None:
        """Arm session-level recording; races are still detected automatically."""
        if self.session_active:
            return
        self.session_active = True
        self._dashboard("START SESSION", detail=f"session={self.session_id} read-only observation armed")

    def end_session(self, reason: str = "operator_request") -> None:
        """Request a clean end; the running loop performs the actual shutdown."""
        if self.stop_requested:
            return
        self.stop_requested = True
        self.stop_reason = reason
        self.interrupted = reason in ("sigint", "keyboard_interrupt")
        self._dashboard("END SESSION REQUESTED", detail=reason)

    def _handle_sigint(self, _signum: int, _frame: Any) -> None:
        self.end_session("sigint")

    def _install_signal_handlers(self) -> None:
        try:
            self._previous_sigint = signal.getsignal(signal.SIGINT)
            signal.signal(signal.SIGINT, self._handle_sigint)
        except (ValueError, OSError):
            self._previous_sigint = None

    def _restore_signal_handlers(self) -> None:
        if self._previous_sigint is None:
            return
        try:
            signal.signal(signal.SIGINT, self._previous_sigint)
        except (ValueError, OSError):
            pass
        self._previous_sigint = None

    def _poll_stdin(self) -> None:
        """Accept `start` / `end` from the controlling terminal without blocking."""
        if not self.listen_stdin:
            return
        try:
            ready, _, _ = select.select([sys.stdin], [], [], 0)
        except (OSError, ValueError):
            return
        if not ready:
            return
        try:
            command = sys.stdin.readline().strip().lower()
        except (OSError, ValueError):
            return
        if command in ("end", "stop", "quit", "q"):
            self.end_session("stdin_end")
        elif command == "start":
            self.start_session()

    def _finish_current(self, tracker: PassiveRaceTracker) -> None:
        self._persist_race(tracker)
        self._dashboard("SAVED", tracker,
                        f"laps={len(tracker.laps)} samples={len(tracker.rows)} "
                        f"termination={tracker.termination_reason}")
        self.current = None
        if self.max_races and len(self.races) >= self.max_races:
            self.reached_max_races = True
        else:
            self._dashboard("WAITING FOR RACE")

    def _event_status(self, event: dict[str, Any]) -> str | None:
        mapping = {
            "race_start": "RECORDING", "pause": "PAUSED", "resume": "RESUMED",
            "lap_complete": "LAP COMPLETE", "lap3_crossing": "RACE COMPLETE",
            "official_finish_candidate": "RACE COMPLETE",
            "race_restarted": "RACE RESTARTED", "race_abandoned": "RACE ABANDONED",
            "race_ended_unspecified": "WAITING FOR RACE",
            "race_finished_unsettled": "RACE COMPLETE",
        }
        return mapping.get(event.get("type"))

    def start(self) -> bool:
        macos = platform.system() == "Darwin"
        if macos and self.port == 0:
            # A new port makes stale mGBA 0.10.5 listener wrappers harmless;
            # they cannot accept connections intended for this session.
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.bind((self.host, 0))
                self.port = int(probe.getsockname()[1])
        reader_class = common.MacFixedFrameReader if macos else observation.ObservationReader
        self.reader = reader_class(
            host=self.host, port=self.port,
            screenshot_path=str(self.session_dir / "passive_frame.png"),
        )
        self.reader.start()
        self.port = self.reader.port
        # Regenerate with the actual bound port.
        generated = passive_bridge.write_passive_bridge(
            self.lua_path, host=self.host, port=self.port,
            screenshot_dir=self.screenshot_root, capture_every=self.capture_every,
            session_token=self.session_token, listen=macos,
        )
        print("PASSIVE RECORDER (read-only)")
        print(f"Collection: {self.collection_id}  Session: {self.session_id}")
        print(f"Output: {self.session_dir}")
        print("Load this script in mGBA: Tools > Scripting")
        print(f"Lua script: {self.lua_path}")
        print(f"Listener: {self.host}:{self.port}  token={self.session_token}")
        print("The recorder will not drive, pause, reset, or alter the player's race.")
        print("Session controls: START SESSION is armed automatically; "
              "type 'end' here or press Ctrl+C for END SESSION.")
        deadline = time.monotonic() + 600.0
        reported_stale_token = None
        while True:
            if self.stop_requested:
                return False
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Timed out waiting for the generated passive Lua")
            # Short bounded waits keep SIGINT / stdin 'end' responsive while the
            # Lua script has not been loaded yet.
            try:
                self.reader.wait_for_mgba(timeout=min(remaining, 0.25))
            except TimeoutError:
                continue
            if self.stop_requested:
                return False
            ack = self.reader._receive(self.reader._send("HELLO"))
            token = (
                str(ack.get("payload", "")).split()[-1]
                if ack.get("payload") else ""
            )
            if token == self.session_token:
                break
            # A previous session can still be listening on the fixed port.
            # Close only this Python client and keep retrying until the operator
            # loads the newly generated script, which closes the stale listener.
            try:
                self.reader.client.close()
            except OSError:
                pass
            self.reader.client = None
            self.reader.buffer = b""
            if token != reported_stale_token:
                print(
                    f"Ignoring stale passive Lua token {token!r}; waiting for "
                    f"{self.session_token}.", flush=True,
                )
                reported_stale_token = token
            time.sleep(0.25)
        if self.stop_requested:
            return False
        # The screenshot directory is embedded in the generated script;
        # PASSIVE_START carries only the append-only frame JSONL path.
        self.reader._state_command("PASSIVE_START", self.jsonl_path)
        self.passive_started = True
        self.current = None
        self.start_session()
        self._dashboard("WAITING FOR RACE")
        return True

    def poll(self) -> None:
        if self.stop_requested:
            return
        assert self.reader is not None
        state = self.reader.read()
        telemetry = common.telemetry_snapshot(state)
        # Keep the track evidence in per-race rows too.  The field can be stale,
        # so it is audited rather than trusted blindly.
        for name in ("track", "courseType"):
            if state.get(name) is not None:
                telemetry[name] = state[name]
        frame_row = {
            "frame": int(state["frame"]),
            "keys": int(state.get("keys", 0) or 0),
            "telemetry": telemetry,
        }
        if self.current is None:
            # Do not create empty races for menu/countdown frames.  A persistent
            # probe observes transitions across polls; once a confirmed start
            # is seen, its buffered rows become the race's first rows.
            if self.waiting_probe is None:
                self.waiting_probe = self._new_tracker(
                    f"race_{len(self.races) + 1:03d}")
            self.waiting_probe.update(frame_row)
            if self.waiting_probe.started:
                probe = self.waiting_probe
                self.waiting_probe = None
                self.races.append(probe)
                self.current = probe
                self._dashboard("RECORDING", probe)
                for event in probe.events:
                    status = self._event_status(event)
                    if status and status != "RECORDING":
                        self._dashboard(status, probe)
            return

        tracker = self.current
        events = tracker.update(frame_row)
        for event in events:
            status = self._event_status(event)
            if status:
                self._dashboard(status, tracker)
        if tracker.finished:
            self._finish_current(tracker)

    def run(self, max_seconds: float = 0.0, poll_interval: float = 0.05) -> None:
        self._install_signal_handlers()
        try:
            # start() is inside try/finally: an interrupt while waiting for Lua
            # must still close the socket and write a session summary.
            if not self.start():
                return
            deadline = time.monotonic() + max_seconds if max_seconds > 0 else None
            while not self.stop_requested:
                if deadline and time.monotonic() >= deadline:
                    break
                if self.reached_max_races:
                    break
                self._poll_stdin()
                if self.stop_requested:
                    break
                self.poll()
                time.sleep(poll_interval)
        except KeyboardInterrupt:
            self.end_session("keyboard_interrupt")
        finally:
            self.stop()
            self._restore_signal_handlers()

    def stop(self) -> None:
        """Idempotent session teardown; never rewrites already saved races."""
        if self._stopped:
            return
        self._stopped = True
        if not self.stop_reason:
            self.stop_reason = "max_or_normal_completion"
        self._dashboard("END SESSION", detail=self.stop_reason)

        if self.reader is not None:
            if self.passive_started and getattr(self.reader, "client", None) is not None:
                try:
                    self.reader._receive(self.reader._send("PASSIVE_STOP"))
                except Exception:
                    pass
            # MacFixedFrameReader.close() issues RELEASE, which the read-only
            # Lua intentionally does not implement.  Close the sockets directly.
            try:
                observation.ObservationReader.close(self.reader)
            except Exception:
                pass
            self.reader = None

        if self.jsonl_path is not None and self.jsonl_path.exists():
            self.trailing_partial_rows_removed = repair_trailing_jsonl(self.jsonl_path)
            rows = load_frame_rows(self.jsonl_path)
            self.decision_analysis = decision_stats(decision_samples(rows))

        if self.current is not None and not self.current.finished:
            last_frame = self.current.rows[-1]["frame"] if self.current.rows else None
            self.current.termination_reason = "session_ended"
            self.current.events.append({
                "type": "session_ended", "frame": last_frame, "reason": self.stop_reason,
            })
            self._persist_race(self.current)
            self.current = None
        self.session_active = False

        payload = {
            "schema": "stage5_3_session_summary_v1",
            "collection_id": self.collection_id,
            "session_id": self.session_id,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "ended_at": datetime.now().isoformat(timespec="seconds"),
            "session_state": "ended",
            "data_source": "human_passive_recording",
            "split": "integration_test",
            "data_usage": "human_raw_recording_not_training",
            "interrupted": self.interrupted,
            "stopped_by": self.stop_reason,
            "races": [str(r.race_id) for r in self.races],
            "race_count": len(self.races),
            "finished_races": sum(1 for r in self.races if r.finished),
            "trailing_partial_rows_removed": self.trailing_partial_rows_removed,
            "decision_analysis": self.decision_analysis,
        }
        evaluation.write_json(self.session_dir / "session_summary.json", payload)


def analyze_session(session_dir: str | Path, output_root: str | Path | None = None) -> dict[str, Any]:
    """Recompute segment/laps/decision statistics without touching raw files.

    The original JSONL and summaries remain byte-identical; the result is a new
    derived audit file under ``stage5_4/analysis`` (or ``output_root``).
    """
    session_dir = Path(session_dir)
    global_path = session_dir / "frames.jsonl"
    rows = load_frame_rows(global_path)
    telemetry_with_track = next(
        (row.get("telemetry") or {} for row in rows if (row.get("telemetry") or {}).get("track") is not None),
        {},
    )
    observed_cp = max(
        (value for row in rows
         if (value := decode_telemetry("cp", (row.get("telemetry") or {}).get("cp"))) is not None),
        default=None,
    )
    span, source, track_id, note = resolve_checkpoint_span(telemetry_with_track, observed_cp)

    raw_files = sorted(
        path for path in session_dir.rglob("*")
        if path.is_file() and path.suffix in (".json", ".jsonl")
    )
    hashes_before = {str(path.relative_to(session_dir)): sha256_file(path) for path in raw_files}

    races: list[dict[str, Any]] = []
    for race_dir in sorted(session_dir.glob("race_*")):
        summary_path = race_dir / "summary.json"
        if not summary_path.exists():
            continue
        original = json.loads(summary_path.read_text(encoding="utf-8"))
        frame_start = original.get("frame_start")
        frame_end = original.get("frame_end")
        if frame_start is None or frame_end is None:
            race_rows = load_frame_rows(race_dir / "frames.jsonl")
            frame_start = frame_start if frame_start is not None else race_rows[0]["frame"]
            frame_end = frame_end if frame_end is not None else race_rows[-1]["frame"]
        # The old recorder could close a race at a transition state before the
        # results screen.  Look ahead by one bounded settlement window for the
        # calibrated race_state=4 / lap=3 evidence, without changing raw files.
        extended_end = frame_end
        settlement_frame = None
        if "lap3_crossing" in {event.get("type") for event in original.get("events", [])} \
                or original.get("termination_reason") in ("lap3_crossing", "race_finished_unsettled"):
            for row in rows:
                frame = int(row["frame"])
                if not frame_end < frame <= frame_end + SETTLE_FRAME_LIMIT:
                    continue
                telemetry = row.get("telemetry") or {}
                state_rs = decode_telemetry("race_state", telemetry.get("race_state"))
                lap = decode_telemetry("lap", telemetry.get("lap"))
                if state_rs == 4 and lap == 3:
                    extended_end = frame
                    settlement_frame = frame
                    break
        race_rows = [row for row in rows if frame_start <= int(row["frame"]) <= extended_end]
        tracker = PassiveRaceTracker(race_dir.name, checkpoint_span=span, span_source=source)
        for row in race_rows:
            tracker.update(row)
        corrected = tracker.summary()
        samples = decision_samples(race_rows)
        races.append({
            "race_id": race_dir.name,
            "frame_range": [frame_start, extended_end],
            "original_frame_end": frame_end,
            "settlement_frame_found": settlement_frame,
            "global_rows_in_range": len(race_rows),
            "original": {
                "termination_reason": original.get("termination_reason"),
                "lap_events": original.get("lap_events", []),
                "checkpoint_count": original.get("checkpoint_count"),
                "forward_cp_progress": original.get("forward_cp_progress"),
                "compatible_action_counts": original.get("compatible_action_counts", {}),
            },
            "corrected": {
                "termination_reason": corrected["termination_reason"],
                "lap_events": corrected["lap_events"],
                "checkpoint_count": corrected["checkpoint_count"],
                "forward_cp_progress": corrected["forward_cp_progress"],
                "checkpoint_span": corrected["checkpoint_span"],
                "checkpoint_span_source": corrected["checkpoint_span_source"],
                "official_place_raw": corrected["official_place_raw"],
                "compatible_action_counts": corrected["compatible_action_counts"],
            },
            "decision": decision_stats(samples),
        })

    hashes_after = {str(path.relative_to(session_dir)): sha256_file(path) for path in raw_files}
    if hashes_before != hashes_after:
        raise RuntimeError("Raw files changed during reanalysis; refusing to report")

    summary_path = session_dir / "session_summary.json"
    session_meta = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    collection_id = session_meta.get("collection_id") or session_dir.parent.name
    target = (
        Path(output_root) if output_root else SUPERVISED_DIR / "stage5_4" / "analysis"
    ) / collection_id / session_dir.name / "reanalysis.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "stage5_4_passive_reanalysis_v1",
        "session_dir": str(session_dir),
        "checkpoint_span": span,
        "checkpoint_span_source": source,
        "track_id_from_memory": track_id,
        "observed_max_cp": observed_cp,
        "span_note": note,
        "global_frame_rows": len(rows),
        "races": races,
        "raw_sha256_before": hashes_before,
        "raw_sha256_after": hashes_after,
        "raw_files_unchanged": hashes_before == hashes_after,
    }
    evaluation.write_json(target, payload)
    return {"output": str(target), "payload": payload}


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage 5.3 passive human-racing recorder")
    parser.add_argument("--collection-id", default="human_passive_recording_integration")
    parser.add_argument("--output-dir", default=str(SUPERVISED_DIR / "stage5_3" / "integration_output"))
    parser.add_argument("--port", type=int, default=0,
                        help="Bridge port (0 selects a fresh port per macOS session)")
    parser.add_argument("--capture-every", type=int, default=DECISION_FRAMES)
    parser.add_argument("--checkpoint-span", type=int, default=None,
                        help="Explicit Reference checkpoint span; overrides inference")
    parser.add_argument("--max-races", type=int, default=0)
    parser.add_argument("--max-seconds", type=float, default=0.0)
    parser.add_argument("--no-stdin", action="store_true",
                        help="Disable stdin 'start'/'end' commands")
    parser.add_argument("--analyze", metavar="SESSION_DIR", default=None,
                        help="Recompute derived calibration for an existing session")
    args = parser.parse_args()
    if args.analyze:
        result = analyze_session(Path(args.analyze))
        print(json.dumps({
            "output": result["output"],
            "checkpoint_span": result["payload"]["checkpoint_span"],
            "raw_files_unchanged": result["payload"]["raw_files_unchanged"],
        }, ensure_ascii=False))
        return
    recorder = PassiveRecorder(
        collection_id=args.collection_id, output_root=Path(args.output_dir),
        port=args.port, capture_every=args.capture_every, max_races=args.max_races,
        checkpoint_span=args.checkpoint_span, listen_stdin=not args.no_stdin,
    )
    recorder.run(max_seconds=args.max_seconds)


if __name__ == "__main__":
    main()
