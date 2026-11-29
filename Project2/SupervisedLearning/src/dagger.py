"""DAgger-style correction collection for the supervised controller.

The student drives normally.  While the takeover key is held, the teacher's
real keyboard driving mask is executed instead and saved as a corrected sample.
Hold the takeover key for the whole correction, including a deliberate "release
everything" correction.
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from . import common, model, steering


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Let the student drive and record teacher corrections."
    )
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output", default=None,
                        help="Output .npz. Default: demonstrations/dagger_<timestamp>.npz")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--state", default=None)
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--max-decisions", type=int, default=4000)
    parser.add_argument("--max-seconds", type=float, default=600.0)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--no-wait", action="store_true")
    parser.add_argument("--no-reset", action="store_true")
    parser.add_argument(
        "--takeover-key", default="t",
        help="Optional modifier key for --require-takeover-key",
    )
    parser.add_argument(
        "--require-takeover-key", action="store_true",
        help="Require the takeover key plus driving keys (default: any driving key)",
    )
    parser.add_argument("--keep-student", action="store_true",
                        help="Also save student-controlled samples with teacher_mask=False")
    parser.add_argument("--progress-every", type=int, default=25)
    parser.add_argument(
        "--max-steer-seconds", type=float, default=0.3,
        help="Cap the student's continuous same-direction steering (0 disables)",
    )
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def collect(args) -> int:
    device = resolve_device(args.device)
    network, class_masks, payload = model.load_checkpoint(args.checkpoint, device)
    class_labels = payload.get("class_labels") or [
        common.mask_label(mask) for mask in class_masks
    ]
    decision_frames = int(payload.get("decision_frames", common.DECISION_FRAMES))
    state_path = common.resolve_state_path(args.state)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = args.run_id or f"dagger_{stamp}"
    output = (
        Path(args.output)
        if args.output
        else common.DEMONSTRATION_DIR / f"{run_id}.npz"
    )
    output.parent.mkdir(parents=True, exist_ok=True)

    limiter = steering.SteeringLimiter.from_class_masks(
        class_masks, args.max_steer_seconds
    )
    print(f"Student classes: {class_labels}", flush=True)
    if args.max_steer_seconds and args.max_steer_seconds > 0:
        if limiter.enabled:
            print(
                f"Student steering cap: {args.max_steer_seconds:.2f}s "
                f"({limiter.max_frames} frames)",
                flush=True,
            )
        else:
            print(
                "Steering cap requested but the checkpoint has no A class; "
                "cap disabled.",
                flush=True,
            )
    if args.require_takeover_key:
        print(
            f"Hold '{args.takeover_key.upper()}' + driving keys to correct. "
            "Release the takeover key to hand control back to the student.",
            flush=True,
        )
    else:
        print(
            "Press any driving key (X / arrows / Down+Z) to take over; "
            "release all driving keys to hand control back to the student.",
            flush=True,
        )
    reader = common.open_bridge(state_path=state_path, port=args.port)
    frames: list[np.ndarray] = []
    masks: list[int] = []
    teacher_flags: list[bool] = []
    predicted_masks: list[int] = []
    frame_numbers: list[int] = []
    frame_ends: list[int] = []
    timestamps: list[float] = []
    rows: dict[str, list] = {name: [] for name in common.TELEMETRY_FIELDS}
    corrections = 0
    decisions = 0
    was_teacher = False
    start = time.monotonic()
    deadline = start + args.max_seconds
    try:
        if not args.no_wait:
            input("Press Enter here, then keep the mGBA window focused: ")
        common.automatic.focus_mgba()
        if not args.no_reset:
            state = common.load_start_state(reader)
            print(f"Loaded start state: {state_path}", flush=True)
        else:
            state = reader.read()
        print("Student driving. Press Q to stop and save.", flush=True)
        while decisions < args.max_decisions and time.monotonic() < deadline:
            if common._key_down("q"):
                print("Q pressed; stopping.", flush=True)
                break
            observation = common.capture_observation(reader)
            state_before = reader.read()
            tensor = torch.from_numpy(observation).to(
                device=device, dtype=torch.float32
            ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
            with torch.no_grad():
                predicted_index = int(network(tensor).argmax(dim=1).item())
            predicted_mask = int(class_masks[predicted_index])
            teacher_mask = common.read_driving_mask()
            teacher_active = teacher_mask != 0
            if args.require_takeover_key:
                teacher_active = (
                    teacher_active and common._key_down(args.takeover_key)
                )
            frame_now = int(state_before.get("frame", -1))
            if teacher_active:
                executed_mask = teacher_mask
                teacher_flag = True
                corrections += 1
                limiter.reset()
            else:
                executed_mask, steer_override = limiter.apply(
                    predicted_mask, frame_now
                )
                teacher_flag = False
            frame_start, state_after = reader.step_keys(
                executed_mask, decision_frames,
                start_frame=frame_now,
            )
            decisions += 1
            if teacher_active and not was_teacher:
                print(
                    f"teacher takeover at decision {decisions} "
                    f"frame {frame_start}: {common.mask_label(teacher_mask)}",
                    flush=True,
                )
            elif was_teacher and not teacher_active:
                print(f"student resumed at decision {decisions}", flush=True)
            was_teacher = teacher_active
            if teacher_flag or args.keep_student:
                frames.append(observation)
                masks.append(int(executed_mask))
                teacher_flags.append(bool(teacher_flag))
                predicted_masks.append(predicted_mask)
                frame_numbers.append(int(frame_start))
                frame_ends.append(int(state_after.get("frame", frame_start)))
                timestamps.append(time.monotonic() - start)
                for name in common.TELEMETRY_FIELDS:
                    rows[name].append(state_after.get(name))
            if args.progress_every and decisions % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                control = "TEACHER" if teacher_active else "student"
                print(
                    f"decision={decisions} rate={decisions / elapsed:.1f}/s "
                    f"control={control} predicted={common.mask_label(predicted_mask)} "
                    f"executed={common.mask_label(executed_mask)} "
                    f"corrections={corrections} "
                    f"speed={state_after.get('speed')} "
                    f"lap={state_after.get('lap')} cp={state_after.get('cp')}",
                    flush=True,
                )
            lap = state_after.get("lap")
            if (
                isinstance(lap, int)
                and 0 <= lap <= common.rl_config.TOTAL_LAPS
                and lap == common.rl_config.TOTAL_LAPS
            ):
                print("Race finished.", flush=True)
                break
    except KeyboardInterrupt:
        print("\nCorrection collection interrupted.", flush=True)
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        print(f"\nCorrection collection stopped by error: {error}", flush=True)
    finally:
        reader.close()

    if not frames:
        print("No correction samples were recorded; nothing saved.", flush=True)
        return 1
    payload = {
        "frames": np.stack(frames).astype(np.uint8),
        "masks": np.asarray(masks, dtype=np.int64),
        "teacher_mask": np.asarray(teacher_flags, dtype=np.bool_),
        "predicted_masks": np.asarray(predicted_masks, dtype=np.int64),
        "frame_numbers": np.asarray(frame_numbers, dtype=np.int64),
        "frame_ends": np.asarray(frame_ends, dtype=np.int64),
        "timestamps": np.asarray(timestamps, dtype=np.float64),
        "run_id": np.asarray(run_id),
        "decision_frames": np.asarray(decision_frames, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "created_at": np.asarray(datetime.now().isoformat()),
    }
    for name in common.TELEMETRY_FIELDS:
        payload[name] = np.asarray(rows[name])
        payload[f"{name}_after"] = np.asarray(rows[name])
    payload["speeds"] = np.asarray(rows["speed"])
    payload["laps"] = np.asarray(rows["lap"])
    payload["cps"] = np.asarray(rows["cp"])
    payload["times"] = np.asarray(rows["time"])
    payload["race_states"] = np.asarray(rows["race_state"])
    temporary = output.with_name(output.name + ".tmp")
    # np.savez_compressed appends ".npz" when given a path without that
    # suffix, so pass a file handle to keep the temporary name predictable.
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **payload)
    temporary.replace(output)
    print(
        f"Saved {len(masks)} sample(s) ({corrections} teacher correction(s)) "
        f"to {output}",
        flush=True,
    )
    print(f"Correction labels: {common.format_masks(masks)}", flush=True)
    return 0


def main() -> int:
    return collect(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
