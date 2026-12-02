"""Generate auditable evaluation states without collecting training data."""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

from . import common, evaluation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate controlled start variants")
    parser.add_argument("--base-state", default=None)
    parser.add_argument("--capture-current-base", default=None,
                        help="Save current emulator state here before generation")
    parser.add_argument("--output-dir", default=str(common.CHECKPOINT_DIR / "eval_states"))
    parser.add_argument("--manifest", default=str(common.LOG_DIR / "baseline" / "eval_states_manifest.json"))
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--delay-step", type=int, default=3)
    parser.add_argument("--takeover-frame", type=int, default=300)
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--auto-load-lua", action="store_true")
    return parser


def variant_delays(count: int, step: int, takeover_frame: int) -> list[int]:
    if count < 1 or step < 1:
        raise ValueError("count and delay-step must be positive")
    delays = [index * step for index in range(count)]
    if delays[-1] >= takeover_frame:
        raise ValueError("largest delay must be smaller than takeover-frame")
    return delays


def generate(args) -> Path:
    base_state = common.resolve_state_path(args.base_state)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    delays = variant_delays(args.count, args.delay_step, args.takeover_frame)
    # Fixed runtime-state trick (same as baseline_eval batches in bad89b7): the
    # Lua's fixed LOAD always loads baseline_runtime.state, and we copy the
    # desired source state there before each LOAD. This avoids LOAD_PATH, which
    # mGBA 0.10.5 rejects on macOS ("receive: unsupported").
    runtime_state = common.TMP_DIR / "baseline_runtime.state"
    runtime_state.parent.mkdir(parents=True, exist_ok=True)
    reader = common.open_bridge(
        state_path=runtime_state, port=args.port, auto_load_lua=args.auto_load_lua,
    )
    rows = []
    try:
        if args.capture_current_base:
            captured = Path(args.capture_current_base).resolve()
            captured.parent.mkdir(parents=True, exist_ok=True)
            reader.save_state_path(captured)
            time.sleep(0.1)
            base_state = captured
        for index, delay in enumerate(delays, start=1):
            path = output_dir / f"start_delay_{delay:03d}.state"
            # Resume: a complete derived state already exists on disk. Re-read
            # its telemetry via the fixed LOAD instead of regenerating it, so a
            # crashed run can be continued without losing prior work.
            resume = path.exists() and path.stat().st_size > 1000
            final = None
            for attempt in range(3):
                try:
                    if resume:
                        shutil.copy2(path, runtime_state)
                        reader.load_state()
                        time.sleep(0.15)
                        final = reader.read()
                    else:
                        shutil.copy2(base_state, runtime_state)
                        common.load_start_state(reader)
                        state = reader.read()
                        frame = int(state["frame"])
                        if delay:
                            _, state = reader.step_keys(
                                0, delay, start_frame=frame, continuous=False,
                            )
                            frame = int(state["frame"])
                        accelerate_frames = args.takeover_frame - delay
                        _, state = reader.step_keys(
                            1, accelerate_frames, start_frame=frame, continuous=False,
                        )
                        reader.save_state_path(path)
                        time.sleep(0.05)
                        final = reader.read()
                    break
                except (ConnectionResetError, ConnectionError, OSError,
                        RuntimeError, TimeoutError) as error:
                    print(
                        f"state {index} (delay {delay}) attempt {attempt + 1}/3 "
                        f"failed: {error}; reconnecting to re-listening Lua",
                        flush=True,
                    )
                    try:
                        reader.close()
                    except Exception:
                        pass
                    reader = common.open_bridge(
                        state_path=runtime_state, port=args.port,
                        auto_load_lua=args.auto_load_lua,
                    )
                    time.sleep(0.3)
                    # A partial file from an interrupted SAVE must not be
                    # treated as a resume candidate on the next attempt.
                    resume = path.exists() and path.stat().st_size > 1000
            if final is None:
                raise RuntimeError(
                    f"Could not produce state for delay {delay} after 3 attempts"
                )
            accelerate_frames = args.takeover_frame - delay
            rows.append({
                "condition_id": f"start_delay_{delay:03d}",
                "state_path": str(path.resolve()),
                "sha256": evaluation.sha256_file(path),
                "parent_state_sha256": evaluation.sha256_file(base_state),
                "parent_group": "standard_state_controlled_derivatives_v1",
                "independence": "controlled_derivative_not_independent_random_race",
                "release_delay_frames": delay,
                "scripted_acceleration_frames": accelerate_frames,
                "takeover_target_frames": args.takeover_frame,
                "telemetry": common.telemetry_snapshot(final),
                "split": (
                    "training_candidate" if index <= 12
                    else "tuning" if index <= 16 else "sealed_test"
                ),
            })
    finally:
        reader.close()
    payload = {
        "schema": "baseline_eval_state_manifest_v1",
        "base_state": str(base_state.resolve()),
        "base_state_sha256": evaluation.sha256_file(base_state),
        "condition_count": len(rows),
        "conditions": rows,
    }
    return evaluation.write_json(args.manifest, payload)


def main() -> int:
    path = generate(build_parser().parse_args())
    print(f"Evaluation state manifest: {path}", flush=True)
    return 0

