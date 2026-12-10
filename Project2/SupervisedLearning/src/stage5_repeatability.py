"""Same-state reload and fixed-frame repeatability test for Stage 5.2."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path

import numpy as np

from . import common, evaluation


BEHAVIOUR_FIELDS = (
    "speed", "lap", "cp", "place", "time", "isGoingBackwards",
    "race_state", "terrainType", "keys",
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stage 5.2 state repeatability test")
    parser.add_argument("--state", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--repeats", type=int, default=10)
    parser.add_argument("--actions", default="1,17,1,33,1",
                        help="Comma-separated masks; each runs for --frames")
    parser.add_argument("--frames", type=int, default=common.DECISION_FRAMES)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--auto-load-lua", action="store_true")
    parser.add_argument("--frame-lock", action="store_true",
                        help="Opt in to atomic Lua-side restore/action sequence")
    return parser


def _observation_hash(value: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()


def _behaviour(state: dict) -> dict:
    return {name: state.get(name) for name in BEHAVIOUR_FIELDS}


def _atomic_result(reader, result_path: Path) -> tuple[list[dict], list[dict]]:
    """Parse the Lua-written snapshots and boundary audit rows."""
    snapshots: list[dict] = []
    boundaries: list[dict] = []
    for line in result_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("MKSC1"):
            snapshots.append(
                common.observation.parse_packet(line.encode("ascii"), reader.fields)
            )
        elif line.strip():
            boundaries.append(json.loads(line))
    if len(snapshots) != len(boundaries):
        raise RuntimeError("Atomic result has unmatched snapshot/boundary rows")
    return snapshots, boundaries


def run(args) -> int:
    if args.repeats < 10:
        raise ValueError("Stage 5.2 acceptance requires at least 10 repeats")
    if args.frames < 1:
        raise ValueError("--frames must be positive")
    actions = [int(value, 0) for value in args.actions.split(",") if value.strip()]
    if not actions:
        raise ValueError("--actions must not be empty")
    source = Path(args.state).resolve()
    runtime = common.TMP_DIR / f"stage5_repeatability_{int(time.time())}.state"
    runtime.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, runtime)
    reader = common.open_bridge(
        runtime, port=args.port, initial_state_path=source,
        auto_load_lua=args.auto_load_lua,
    )
    rows = []
    atomic = bool(getattr(args, "frame_lock", False)) and hasattr(reader, "atomic_sequence")
    shot_dir = runtime.parent / f"stage5_repeatability_shots_{int(time.time())}"
    if atomic:
        shot_dir.mkdir(parents=True, exist_ok=True)
    try:
        for repeat in range(1, args.repeats + 1):
            if atomic:
                result_path = shot_dir / f"repeat_{repeat:02d}.jsonl"
                started, finished = reader.atomic_sequence(
                    source, result_path, shot_dir,
                    [(mask, args.frames) for mask in actions],
                )
                snapshots, boundaries = _atomic_result(reader, result_path)
                initial = snapshots[0]
                observation = reader.capture_gray_from(boundaries[0]["shot"])
                steps = []
                previous_frame = int(initial["frame"])
                for index, boundary in enumerate(boundaries[1:], start=1):
                    current_state = snapshots[index]
                    frame_end = int(current_state["frame"])
                    steps.append({
                        "mask": actions[index - 1],
                        "frame_start": previous_frame,
                        "frame_end": frame_end,
                        "scheduled_target": boundary["scheduled_frame"],
                        "observed_frame": boundary["observed_frame"],
                        "frame_overshoot": boundary["frame_overshoot"],
                        "requested_frames": args.frames,
                        "actual_frames": frame_end - previous_frame,
                    })
                    previous_frame = frame_end
                current = snapshots[-1]
            else:
                if repeat > 1:
                    shutil.copy2(source, runtime)
                    reader.release()
                    reader.load_state()
                    time.sleep(0.05)
                observation = common.capture_observation(reader)
                initial = reader.read()
                steps = []
                current = initial
                for mask in actions:
                    start = int(current["frame"])
                    frame_start, current = reader.step_keys(
                        mask, args.frames, start_frame=start, continuous=False
                    )
                    steps.append({
                        "mask": mask, "frame_start": frame_start,
                        "frame_end": int(current["frame"]),
                        "requested_frames": args.frames,
                        "actual_frames": int(current["frame"]) - int(frame_start),
                    })
            rows.append({
                "repeat": repeat,
                "initial_observation_sha256": _observation_hash(observation),
                "initial": _behaviour(initial),
                "steps": steps,
                "final": _behaviour(current),
            })
    finally:
        reader.close()

    reference = rows[0]
    observation_equal = all(
        row["initial_observation_sha256"] == reference["initial_observation_sha256"]
        for row in rows
    )
    initial_equal = all(row["initial"] == reference["initial"] for row in rows)
    final_equal = all(row["final"] == reference["final"] for row in rows)
    frame_errors = [
        step["actual_frames"] - step["requested_frames"]
        for row in rows for step in row["steps"]
    ]
    exact_steps = all(error == 0 for error in frame_errors)
    overshoots = [
        step["frame_overshoot"] for row in rows for step in row["steps"]
        if "frame_overshoot" in step
    ]
    overshoot_zero = not overshoots or all(value == 0 for value in overshoots)
    passed = (
        observation_equal and initial_equal and final_equal
        and exact_steps and overshoot_zero
    )
    report = {
        "schema": "stage5_2_repeatability_v1",
        "atomic_sequence": atomic,
        "frame_overshoot_max": max(overshoots) if overshoots else None,
        "source_state": str(source),
        "source_state_sha256": evaluation.sha256_file(source),
        "repeats": args.repeats, "actions": actions,
        "requested_frames_per_action": args.frames,
        "observation_equal": observation_equal,
        "initial_behaviour_equal": initial_equal,
        "final_behaviour_equal": final_equal,
        "exact_step_frames": exact_steps,
        "frame_error_min": min(frame_errors),
        "frame_error_max": max(frame_errors),
        "pass": passed,
        "rows": rows,
        "data_usage": "integration_audit_only_not_training",
    }
    evaluation.write_json(args.output, report)
    print(f"Repeatability: {'PASS' if passed else 'FAIL'}")
    print(f"Frame error range: {min(frame_errors)}..{max(frame_errors)}")
    print(f"Report: {args.output}")
    return 0 if passed else 1


def main() -> int:
    return run(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
