"""Stage 5.2 lap/segment environments and restorable controller snapshots.

This module deliberately records audit JSON/JSONL only.  It is not a training
collector and its output is never discovered by :mod:`dataset`.
"""

from __future__ import annotations

import argparse
import copy
import json
import shutil
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import torch

from . import common, evaluation, model, steering


ACTIVE_RACE_STATES = frozenset(int(v) for v in common.rl_config.ACTIVE_RACE_STATES)
PRESTART_LAP = 2005


def _atomic_npy(path: Path, value: np.ndarray) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as handle:
        np.save(handle, value, allow_pickle=False)
    temporary.replace(path)


@dataclass(frozen=True)
class EpisodeSpec:
    episode_id: str
    episode_type: str
    state_path: str
    split: str = "integration_test"
    parent_state_id: str | None = None
    target_cp: int | None = None
    target_lap: int | None = None
    checkpoint_span: int = 29
    capture_flying_state_path: str | None = None
    max_frames: int = 18000
    max_game_time_raw: int = 30000

    def __post_init__(self) -> None:
        if self.episode_type not in {"standing_lap", "flying_lap", "segment"}:
            raise ValueError(f"Unknown episode_type: {self.episode_type}")
        if self.split not in {"training", "tuning", "sealed_test", "integration_test"}:
            raise ValueError(f"Unknown split: {self.split}")
        if self.episode_type == "segment" and self.target_cp is None:
            raise ValueError("segment requires target_cp")
        if self.max_frames < 1 or self.max_game_time_raw < 1:
            raise ValueError("episode budgets must be positive")
        if self.checkpoint_span < 2:
            raise ValueError("checkpoint_span must be at least 2")

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "EpisodeSpec":
        return cls(**row)


@dataclass
class Stage5Snapshot:
    """A file savestate paired with the Python state affecting future actions."""

    snapshot_id: str
    state_path: Path
    observation_path: Path
    metadata_path: Path
    telemetry: dict[str, Any]
    frame: int
    current_keys: int
    limiter_direction: str | None
    limiter_elapsed_frames: int | None
    counters: dict[str, Any] = field(default_factory=dict)
    time_bases: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def capture(
        cls, reader, limiter: steering.SteeringLimiter, directory: str | Path,
        snapshot_id: str, *, counters: dict[str, Any] | None = None,
        time_bases: dict[str, Any] | None = None, frame_lock: bool = False,
    ) -> "Stage5Snapshot":
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        state_path = directory / f"{snapshot_id}.state"
        observation_path = directory / f"{snapshot_id}.npy"
        metadata_path = directory / f"{snapshot_id}.json"
        atomic = bool(frame_lock) and hasattr(reader, "atomic_capture")
        if atomic:
            shot_path = directory / f"{snapshot_id}.atomic.png"
            state, acknowledgement = reader.atomic_capture(state_path, shot_path)
            observation = reader.capture_gray_from(shot_path)
            frame = int(state["frame"])
        else:
            acknowledgement = None
            observation = common.capture_observation(reader)
            state = reader.read()
            frame = int(state["frame"])
            reader.save_state_path(state_path)
        _atomic_npy(observation_path, observation)
        elapsed = (
            None if limiter.start_frame is None
            else max(0, frame - int(limiter.start_frame))
        )
        snapshot = cls(
            snapshot_id=snapshot_id,
            state_path=state_path,
            observation_path=observation_path,
            metadata_path=metadata_path,
            telemetry=common.telemetry_snapshot(state),
            frame=frame,
            current_keys=int(state.get("keys", 0)),
            limiter_direction=limiter.direction,
            limiter_elapsed_frames=elapsed,
            counters=copy.deepcopy(counters or {}),
            time_bases=copy.deepcopy(time_bases or {}),
        )
        payload = snapshot.to_dict()
        payload["atomic_capture"] = {
            "used": atomic,
            "frame": frame,
            "generation": None if acknowledgement is None else acknowledgement.get("generation"),
        }
        payload["state_sha256"] = evaluation.sha256_file(state_path)
        payload["observation_sha256"] = evaluation.sha256_file(observation_path)
        evaluation.write_json(metadata_path, payload)
        return snapshot

    def restore(self, reader, limiter: steering.SteeringLimiter,
                runtime_state_path: str | Path, *,
                frame_lock: bool = False) -> dict[str, Any]:
        """Restore emulator and Python state, rebasing limiter age to its frame."""
        runtime_state_path = Path(runtime_state_path)
        runtime_state_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.state_path, runtime_state_path)
        atomic = bool(frame_lock) and hasattr(reader, "atomic_load")
        if atomic:
            shot_path = runtime_state_path.parent / (
                runtime_state_path.stem + ".atomic.png"
            )
            hold_frames = getattr(reader, "HOLD_FRAMES", 300)
            restored, acknowledgement = reader.atomic_load(
                self.state_path, self.current_keys, hold_frames, shot_path
            )
            restored_frame = int(restored["frame"])
            observation = reader.capture_gray_from(shot_path)
        else:
            acknowledgement = None
            reader.release()
            reader.load_state()
            time.sleep(0.05)
            restored = reader.read()
            restored_frame = int(restored["frame"])
            observation = common.capture_observation(reader)
        limiter.direction = self.limiter_direction
        limiter.start_frame = (
            None if self.limiter_elapsed_frames is None
            else restored_frame - int(self.limiter_elapsed_frames)
        )
        return {
            "state": restored,
            "observation": observation,
            "current_keys": self.current_keys,
            "counters": copy.deepcopy(self.counters),
            "time_bases": copy.deepcopy(self.time_bases),
            "atomic_restore": {
                "used": atomic,
                "frame": restored_frame,
                "generation": (
                    None if acknowledgement is None else acknowledgement.get("generation")
                ),
            },
        }

    def to_dict(self) -> dict[str, Any]:
        row = asdict(self)
        for name in ("state_path", "observation_path", "metadata_path"):
            row[name] = str(row[name])
        return row


@dataclass
class EpisodeResult:
    done: bool = False
    termination_reason: str | None = None
    start_event: dict[str, Any] | None = None
    end_event: dict[str, Any] | None = None


class LapSegmentTracker:
    """Pure telemetry state machine for standing/flying lap and segment runs."""

    def __init__(self, spec: EpisodeSpec, initial: dict[str, Any]):
        self.spec = spec
        self.initial = dict(initial)
        self.previous = dict(initial)
        self.loaded_frame = int(initial.get("frame", 0))
        self.loaded_time = int(initial.get("time", 0) or 0)
        self.result = EpisodeResult()
        self.start_lap: int | None = None
        self.start_cp = initial.get("cp")
        self.left_start_cp = False
        self.last_cp = initial.get("cp")
        self.forward_cp_progress = 0
        self.start_frame: int | None = None
        self.start_time: int | None = None
        if spec.episode_type in {"flying_lap", "segment"}:
            self._start(initial, "loaded_driving_state")

    @staticmethod
    def _active(state: dict[str, Any]) -> bool:
        lap = state.get("lap")
        return (
            state.get("race_state") in ACTIVE_RACE_STATES
            and isinstance(lap, int) and 0 <= lap < 3
        )

    @staticmethod
    def _forward(state: dict[str, Any]) -> bool:
        value = state.get("isGoingBackwards")
        return isinstance(value, int) and value <= common.rl_config.BACKWARDS_THRESHOLD

    @staticmethod
    def _event(kind: str, state: dict[str, Any]) -> dict[str, Any]:
        row = {"type": kind, **common.telemetry_snapshot(state)}
        row["frame"] = int(state.get("frame", -1))
        return row

    def _start(self, state: dict[str, Any], reason: str) -> None:
        if not self._active(state):
            raise ValueError(f"Episode start is not an active driving state: {state}")
        self.start_lap = int(state["lap"])
        self.start_frame = int(state["frame"])
        self.start_time = int(state.get("time", 0) or 0)
        self.result.start_event = self._event(reason, state)

    def _finish(self, reason: str, state: dict[str, Any]) -> list[dict[str, Any]]:
        event = self._event(reason, state)
        self.result.done = True
        self.result.termination_reason = reason
        self.result.end_event = event
        return [event]

    def update(self, state: dict[str, Any]) -> list[dict[str, Any]]:
        if self.result.done:
            return []
        events: list[dict[str, Any]] = []
        if self.result.start_event is None:
            if int(state.get("frame", self.loaded_frame)) - self.loaded_frame >= self.spec.max_frames:
                return self._finish("start_timeout_frames", state)
            if int(state.get("time", self.loaded_time) or 0) - self.loaded_time >= self.spec.max_game_time_raw:
                return self._finish("start_timeout_game_time", state)
            crossed_start = (
                self.previous.get("lap") == PRESTART_LAP
                and state.get("lap") == 0 and self._active(state)
            )
            timer_started = (
                self._active(state)
                and int(state.get("time", 0) or 0)
                > int(self.previous.get("time", 0) or 0)
            )
            if crossed_start or timer_started:
                self._start(state, "standing_start")
                events.append(dict(self.result.start_event))
            self.previous = dict(state)
            return events

        if state.get("race_state") == 4 and int(state.get("lap", -1)) < 3:
            self.previous = dict(state)  # pause is not an episode end
            return events
        if state.get("race_state") not in ACTIVE_RACE_STATES:
            return self._finish("abnormal_race_state", state)
        if not isinstance(state.get("lap"), int):
            return self._finish("invalid_telemetry", state)
        if int(state["frame"]) - int(self.start_frame) >= self.spec.max_frames:
            return self._finish("max_frames", state)
        if int(state.get("time", self.start_time) or 0) - int(self.start_time) >= self.spec.max_game_time_raw:
            return self._finish("max_game_time", state)
        if int(state["lap"]) >= 3:
            return self._finish("race_finished", state)

        if self.spec.episode_type in {"standing_lap", "flying_lap"}:
            if int(state["lap"]) > int(self.start_lap) and self._forward(state):
                return self._finish("lap_complete", state)
        else:
            cp = state.get("cp")
            forward_transition = False
            if isinstance(cp, int) and isinstance(self.last_cp, int) and cp != self.last_cp:
                delta = (cp - self.last_cp) % self.spec.checkpoint_span
                # Normal Peach Circuit gates advance by four, while 28 -> 0 is
                # the one-step wrap.  A delta over half a lap is a reverse pass.
                forward_transition = 0 < delta <= self.spec.checkpoint_span // 2
                if forward_transition and self._forward(state):
                    self.forward_cp_progress += delta
                    self.left_start_cp = True
                self.last_cp = cp
            target_lap_ok = (
                self.spec.target_lap is None
                or int(state["lap"]) >= int(self.spec.target_lap)
            )
            minimum_progress = (
                self.spec.checkpoint_span
                if self.spec.target_cp == self.start_cp else 1
            )
            if (self.left_start_cp and forward_transition
                    and self.forward_cp_progress >= minimum_progress
                    and cp == self.spec.target_cp and target_lap_ok
                    and self._forward(state)):
                return self._finish("target_gate", state)
        self.previous = dict(state)
        return events


def load_specs(path: str | Path) -> list[EpisodeSpec]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = payload.get("episodes", payload)
    specs = [EpisodeSpec.from_dict(row) for row in rows]
    ids = [row.episode_id for row in specs]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate episode_id")
    return specs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stage 5.2 lap/segment environment")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output-dir", default=str(common.LOG_DIR / "stage5_2_integration"))
    parser.add_argument("--device", default="auto")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--max-steer-seconds", type=float, default=0.3)
    parser.add_argument("--auto-load-lua", action="store_true")
    parser.add_argument("--frame-lock", action="store_true",
                        help="Opt in to atomic restore/capture/step; default is real-time")
    parser.add_argument("--baseline-reset", action="store_true",
                        help="Experiment only: atomically reset to the exact start state before a real-time baseline")
    parser.add_argument("--progress-every", type=int, default=30)
    return parser


def _device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


def run(args) -> int:
    specs = load_specs(args.manifest)
    if not specs:
        raise ValueError("Manifest has no episodes")
    checkpoint = Path(args.checkpoint)
    device = _device(args.device)
    network, class_masks, payload = model.load_checkpoint(checkpoint, device)
    decision_frames = int(payload.get("decision_frames", common.DECISION_FRAMES))
    runtime = common.TMP_DIR / f"stage5_env_runtime_{int(time.time())}.state"
    first_state = Path(specs[0].state_path).resolve()
    shutil.copy2(first_state, runtime)
    reader = common.open_bridge(
        runtime, port=args.port, initial_state_path=first_state,
        auto_load_lua=args.auto_load_lua,
    )
    output_root = Path(args.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)
    session_id = datetime.now().strftime("stage5_2_%Y%m%d_%H%M%S")
    summaries = []
    frame_lock = bool(getattr(args, "frame_lock", False)) and hasattr(reader, "atomic_step")
    baseline_reset = (
        bool(getattr(args, "baseline_reset", False))
        and hasattr(reader, "atomic_load")
    )
    try:
        for index, spec in enumerate(specs):
            state_path = Path(spec.state_path).resolve()
            run_dir = output_root / session_id / spec.episode_id
            run_dir.mkdir(parents=True, exist_ok=False)
            observation = None
            if frame_lock or baseline_reset:
                shot = run_dir / "episode_load.png"
                initial, _acknowledgement = reader.atomic_load(
                    state_path, 0, 1, shot
                )
                observation = reader.capture_gray_from(shot)
            elif index:
                shutil.copy2(state_path, runtime)
                reader.release()
                reader.load_state()
                time.sleep(0.05)
                initial = reader.read()
            else:
                initial = reader.read()
            limiter = steering.SteeringLimiter.from_class_masks(
                class_masks, args.max_steer_seconds
            )
            tracker = LapSegmentTracker(spec, initial)
            event_path = run_dir / "events.jsonl"
            start_frame = int(initial["frame"])
            start_time = int(initial.get("time", 0) or 0)
            steps = 0
            command_lags: list[int] = []
            last = initial
            before = initial
            with event_path.open("w", encoding="utf-8", buffering=1) as events:
                def emit(row: dict[str, Any]) -> None:
                    events.write(json.dumps(evaluation.json_ready(row), ensure_ascii=False) + "\n")
                emit({
                    "type": "episode_loaded", "telemetry": common.telemetry_snapshot(initial),
                    "frame_lock": frame_lock,
                })
                while not tracker.result.done:
                    if not frame_lock:
                        observation = common.capture_observation(reader)
                        before = reader.read()
                    boundary_frame = int(before["frame"])
                    tensor = torch.from_numpy(observation).to(
                        device=device, dtype=torch.float32
                    ).div_(255).unsqueeze(0).unsqueeze(0)
                    with torch.inference_mode():
                        predicted = int(network(tensor).argmax(dim=1).item())
                    predicted_mask = int(class_masks[predicted])
                    executed, overridden = limiter.apply(predicted_mask, boundary_frame)
                    command_lag = None
                    if frame_lock:
                        shot = run_dir / f"step_{steps + 1:04d}.png"
                        after, _acknowledgement, frame_start = reader.atomic_step(
                            boundary_frame, decision_frames, executed, shot
                        )
                        observation = reader.capture_gray_from(shot)
                        command_lag = frame_start - boundary_frame
                        command_lags.append(command_lag)
                    else:
                        frame_start, after = reader.step_keys(
                            executed, decision_frames, start_frame=boundary_frame
                        )
                    steps += 1
                    last = after
                    pre_state = before
                    before = after
                    emit({
                        "type": "control_step", "step": steps,
                        "frame_start": frame_start, "frame_end": int(after["frame"]),
                        "requested_frames": decision_frames,
                        # Continuous model control intentionally holds the mask
                        # until the next decision replaces it.  This is the
                        # target cadence, not a claim about physical hold time.
                        "decision_target_frames": decision_frames,
                        "observed_wait_frames": int(after["frame"]) - int(frame_start),
                        "observed_target_overshoot": max(
                            0, int(after["frame"]) - int(frame_start) - decision_frames
                        ),
                        "command_lag_frames": command_lag,
                        "predicted_mask": predicted_mask, "executed_mask": executed,
                        "steering_limiter_override": overridden,
                        "pre": common.telemetry_snapshot(pre_state),
                        "post": common.telemetry_snapshot(after),
                    })
                    for event in tracker.update(after):
                        emit(event)
                    if (tracker.result.done
                            and tracker.result.termination_reason == "lap_complete"
                            and spec.episode_type == "standing_lap"
                            and spec.capture_flying_state_path):
                        flying_path = Path(spec.capture_flying_state_path).resolve()
                        flying_path.parent.mkdir(parents=True, exist_ok=True)
                        reader.save_state_path(flying_path)
                        evaluation.write_json(flying_path.with_suffix(".json"), {
                            "schema": "stage5_2_generated_state_v1",
                            "state_type": "flying_lap_start",
                            "source_episode_id": spec.episode_id,
                            "parent_state": str(state_path),
                            "parent_state_sha256": evaluation.sha256_file(state_path),
                            "state_path": str(flying_path),
                            "state_sha256": evaluation.sha256_file(flying_path),
                            "telemetry": common.telemetry_snapshot(after),
                            "split": spec.split,
                            "data_usage": "integration_state_not_training_data",
                        })
                        emit({"type": "flying_state_saved", "path": str(flying_path)})
                    if args.progress_every and steps % args.progress_every == 0:
                        print(f"{spec.episode_id}: step={steps} lap={after.get('lap')} cp={after.get('cp')}", flush=True)
            summary = {
                "schema": "stage5_2_episode_v1", "session_id": session_id,
                "propagation_mode": "frame_lock" if frame_lock else "real_time",
                "baseline_reset": baseline_reset,
                "episode": asdict(spec), "checkpoint": str(checkpoint.resolve()),
                "checkpoint_sha256": evaluation.sha256_file(checkpoint),
                "state_sha256": evaluation.sha256_file(state_path),
                "start_event": tracker.result.start_event,
                "end_event": tracker.result.end_event,
                "termination_reason": tracker.result.termination_reason,
                "steps": steps,
                "command_lag_frames": {
                    "min": min(command_lags) if command_lags else None,
                    "max": max(command_lags) if command_lags else None,
                    "mean": sum(command_lags) / len(command_lags) if command_lags else None,
                },
                "loaded_to_end_frames": int(last["frame"]) - start_frame,
                "actual_frames": (
                    int(last["frame"])
                    - int(tracker.result.start_event.get("frame", start_frame))
                ),
                "loaded_to_end_game_time_raw": (
                    int(last.get("time", start_time) or 0) - start_time
                ),
                "game_time_raw": (
                    int(last.get("time", start_time) or 0)
                    - int(tracker.result.start_event.get("time", start_time))
                ),
                "game_time_seconds": (
                    int(last.get("time", start_time) or 0)
                    - int(tracker.result.start_event.get("time", start_time))
                ) * 0.01,
                "pre_telemetry": common.telemetry_snapshot(initial),
                "post_telemetry": common.telemetry_snapshot(last),
                "data_usage": "integration_audit_only_not_training",
            }
            evaluation.write_json(run_dir / "summary.json", summary)
            summaries.append(summary)
            print(f"{spec.episode_id}: {summary['termination_reason']}", flush=True)
    finally:
        reader.close()
    evaluation.write_json(output_root / session_id / "session_summary.json", {
        "schema": "stage5_2_session_v1", "session_id": session_id,
        "episodes": summaries, "data_usage": "integration_audit_only_not_training",
    })
    return 0 if all(row["termination_reason"] in {"lap_complete", "target_gate"} for row in summaries) else 1


def main() -> int:
    return run(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())

