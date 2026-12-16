"""Drive Mario Kart from a trained single-frame behavior-cloning model."""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from . import common, dataset, model, steering


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Load a behavior-cloning checkpoint and let it drive."
    )
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--state", default=None,
                        help="mGBA start state to load before driving")
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--max-decisions", type=int, default=4000)
    parser.add_argument("--max-seconds", type=float, default=300.0)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--no-wait", action="store_true")
    parser.add_argument("--no-reset", action="store_true",
                        help="Do not load the start state; drive from the current frame")
    parser.add_argument("--frame-every", type=int, default=15,
                        help="Save one BMP every N decisions; 0 disables images")
    parser.add_argument("--progress-every", type=int, default=15)
    parser.add_argument("--log-dir", default=None,
                        help="Directory for the JSONL log and preview frames")
    parser.add_argument(
        "--max-steer-seconds", type=float, default=0.3,
        help="Cap one continuous same-direction steering burst (0 disables)",
    )
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def _finished(state: dict) -> bool:
    lap = state.get("lap")
    # The prestart snapshot uses the sentinel lap=2005.  Only a real,
    # in-range lap counter equal to TOTAL_LAPS means the race finished.
    if isinstance(lap, int) and 0 <= lap <= common.rl_config.TOTAL_LAPS:
        if lap == common.rl_config.TOTAL_LAPS:
            return True
    race_state = state.get("race_state")
    return (
        isinstance(race_state, int)
        and race_state in common.rl_config.FINISH_RACE_STATES
        and isinstance(lap, int)
        and 0 <= lap <= common.rl_config.TOTAL_LAPS
    )


def drive(args) -> int:
    device = resolve_device(args.device)
    network, class_masks, payload = model.load_checkpoint(args.checkpoint, device)
    if payload.get("task") == "future_action":
        print(
            "Refusing to drive with a future-action look-ahead checkpoint. "
            "Use a current-action controller such as bc_model_v8.pt.",
            flush=True,
        )
        return 1
    class_labels = payload.get("class_labels") or [
        common.mask_label(mask) for mask in class_masks
    ]
    decision_frames = int(payload.get("decision_frames", common.DECISION_FRAMES))
    if decision_frames != common.DECISION_FRAMES:
        print(
            f"Warning: checkpoint decision_frames={decision_frames}, "
            f"project default={common.DECISION_FRAMES}. Using the checkpoint value.",
            flush=True,
        )
    observation_shape = tuple(payload.get("observation_shape",
                                          common.OBSERVATION_SHAPE))
    if observation_shape != common.OBSERVATION_SHAPE:
        print(
            f"Checkpoint observation shape {observation_shape} does not match "
            f"the recorder {common.OBSERVATION_SHAPE}.",
            flush=True,
        )
        return 1

    state_path = common.resolve_state_path(args.state)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = (
        Path(args.log_dir) if args.log_dir
        else common.LOG_DIR / f"drive_{stamp}"
    )
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "decisions.jsonl"
    limiter = steering.SteeringLimiter.from_class_masks(
        class_masks, args.max_steer_seconds
    )
    print(f"Checkpoint: {args.checkpoint}", flush=True)
    print(f"Classes ({len(class_masks)}): {class_labels}", flush=True)
    print(f"Decision interval: {decision_frames} frames", flush=True)
    if args.max_steer_seconds and args.max_steer_seconds > 0:
        if limiter.enabled:
            print(
                f"Steering cap: {args.max_steer_seconds:.2f}s "
                f"({limiter.max_frames} frames); disabled while wrong-way",
                flush=True,
            )
        else:
            print(
                "Steering cap requested but the checkpoint has no A class; "
                "cap disabled.",
                flush=True,
            )
    print(f"Log: {log_path}", flush=True)

    reader = common.open_bridge(state_path=state_path, port=args.port)
    action_counts = Counter()
    total_decisions = 0
    max_lap = -1
    max_cp = 0
    first_steer = None
    first_recenter = None
    cp4_reached = None
    saw_steer = False
    finished = False
    start = time.monotonic()
    deadline = start + args.max_seconds
    log_file = log_path.open("a", encoding="utf-8", buffering=1)

    def write_event(event: dict) -> None:
        event = dict(event)
        event["wall_time"] = time.time()
        log_file.write(json.dumps(event, ensure_ascii=False) + "\n")

    try:
        if not args.no_wait:
            input("Press Enter here, then keep the mGBA window focused: ")
        common.automatic.focus_mgba()
        if not args.no_reset:
            state = common.load_start_state(reader)
            print(f"Loaded start state: {state_path}", flush=True)
        else:
            state = reader.read()
            print("Driving from the current game frame (no state load).", flush=True)
        print("Driving. Press Q to stop.", flush=True)
        write_event({
            "type": "start",
            "checkpoint": str(args.checkpoint),
            "decision_frames": decision_frames,
            "max_steer_seconds": args.max_steer_seconds,
            "classes": [
                {"mask": int(mask), "label": label}
                for mask, label in zip(class_masks, class_labels)
            ],
        })
        while total_decisions < args.max_decisions:
            if time.monotonic() >= deadline:
                print("Max seconds reached.", flush=True)
                break
            if common._key_down("q"):
                print("Q pressed; stopping.", flush=True)
                break
            observation = common.capture_observation(reader)
            state_before = reader.read()
            tensor = torch.from_numpy(observation).to(
                device=device, dtype=torch.float32
            ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
            with torch.no_grad():
                logits = network(tensor)
                probabilities = torch.softmax(logits, dim=1).squeeze(0)
                confidence, index = torch.max(probabilities, dim=0)
            index = int(index.item())
            mask = int(class_masks[index])
            frame_now = int(state_before.get("frame", -1))
            executed_mask, steer_override = limiter.apply(mask, frame_now)
            executed_index = class_masks.index(int(executed_mask))
            executed_label = class_labels[executed_index]
            frame_start, state_after = reader.step_keys(
                executed_mask, decision_frames, start_frame=frame_now
            )
            total_decisions += 1
            action_counts[executed_label] += 1

            lap = state_after.get("lap")
            cp = state_after.get("cp")
            if isinstance(lap, int) and 0 <= lap <= common.rl_config.TOTAL_LAPS:
                max_lap = max(max_lap, int(lap))
            if isinstance(cp, int):
                max_cp = max(max_cp, int(cp))
                if cp4_reached is None and cp >= 4:
                    cp4_reached = {
                        "decision": total_decisions,
                        "frame": int(frame_start),
                    }
            category = dataset.category_of(executed_mask)
            if category in ("left", "right"):
                saw_steer = True
                if first_steer is None:
                    first_steer = {
                        "decision": total_decisions,
                        "frame": int(frame_start),
                        "label": executed_label,
                    }
            elif category == "recenter" and saw_steer and first_recenter is None:
                first_recenter = {
                    "decision": total_decisions,
                    "frame": int(frame_start),
                    "label": executed_label,
                }

            event = {
                "type": "decision",
                "decision": total_decisions,
                "frame_start": int(frame_start),
                "frame_end": int(state_after.get("frame", frame_start)),
                "observation_frame": int(state_before.get("frame", -1)),
                "class_index": index,
                "predicted_mask": mask,
                "predicted_label": class_labels[index],
                "executed_mask": int(executed_mask),
                "executed_label": executed_label,
                "steer_override": bool(steer_override),
                "confidence": float(confidence.item()),
                "speed": state_after.get("speed"),
                "lap": lap,
                "cp": cp,
                "place": state_after.get("place"),
                "time": state_after.get("time"),
                "isGoingBackwards": state_after.get("isGoingBackwards"),
                "race_state": state_after.get("race_state"),
                "terrainType": state_after.get("terrainType"),
            }
            write_event(event)

            if args.frame_every and total_decisions % args.frame_every == 0:
                rgb = np.repeat(observation[:, :, None], 3, axis=2)
                filename = (
                    f"decision_{total_decisions:05d}_"
                    f"frame_{int(state_before.get('frame', -1))}_"
                    f"{executed_label.replace('+', '_')}"
                    f"{'_cap' if steer_override else ''}.bmp"
                )
                common.observation.save_bmp(log_dir / filename, rgb)
            if args.progress_every and total_decisions % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                print(
                    f"decision={total_decisions} "
                    f"rate={total_decisions / elapsed:.1f}/s "
                    f"label={executed_label}"
                    f"{' (capped from ' + class_labels[index] + ')' if steer_override else ''} "
                    f"p={float(confidence.item()):.3f} "
                    f"speed={state_after.get('speed')} "
                    f"lap={lap} cp={cp} time={state_after.get('time')}",
                    flush=True,
                )
            if _finished(state_after):
                finished = True
                print("Race finished.", flush=True)
                break
    except KeyboardInterrupt:
        print("\nDriving interrupted.", flush=True)
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        print(f"\nDriving stopped by error: {error}", flush=True)
    finally:
        reader.close()
        summary = {
            "type": "summary",
            "decisions": total_decisions,
            "finished": finished,
            "max_lap": max_lap,
            "max_cp": max_cp,
            "seconds": time.monotonic() - start,
            "action_counts": dict(action_counts),
            "first_steer": first_steer,
            "first_recenter_after_steer": first_recenter,
            "cp4_reached": cp4_reached,
            "max_steer_seconds": args.max_steer_seconds,
            "checkpoint": str(args.checkpoint),
        }
        write_event(summary)
        log_file.close()
        common.write_json(log_dir / "summary.json", summary)
        print(
            f"Decisions={total_decisions} finished={finished} "
            f"max_lap={max_lap} max_cp={max_cp} "
            f"first_steer={first_steer} recenter={first_recenter} "
            f"cp4={cp4_reached} "
            f"actions={dict(action_counts)}",
            flush=True,
        )
        print(f"Drive log directory: {log_dir}", flush=True)
    return 0


def main() -> int:
    return drive(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
