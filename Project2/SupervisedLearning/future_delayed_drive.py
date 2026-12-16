"""Drive with the future-action model delayed by its native horizon.

The predictor sees frame t and predicts the human action at t+k.  We queue each
prediction and execute it when the emulator reaches its target frame, so a
prediction made at t is applied at t+k.  V8 supplies actions while the queue is
still filling (warmup) and if no delayed prediction is due (fallback).

This is an experiment, not the intended look-ahead interface.  It tests whether
a delayed open-loop predictor can complete a race.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, driver, model, steering  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--predictor",
        default=str(SUPERVISED_DIR / "future_action" / "checkpoints"
                    / "future_action_k63.pt"),
    )
    parser.add_argument(
        "--v8", default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"),
    )
    parser.add_argument("--state", default=None)
    parser.add_argument("--source", choices=("predictor", "v8"),
                        default="predictor",
                        help="Which model's action is queued for delayed execution")
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument(
        "--delay-frames", type=int, default=0,
        help="0 uses the predictor's training horizon k",
    )
    parser.add_argument("--max-decisions", type=int, default=4000)
    parser.add_argument("--max-seconds", type=float, default=600.0)
    parser.add_argument("--max-steer-seconds", type=float, default=0.3)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--no-wait", action="store_true")
    parser.add_argument("--no-reset", action="store_true")
    parser.add_argument("--frame-every", type=int, default=15)
    parser.add_argument("--progress-every", type=int, default=15)
    parser.add_argument("--log-dir", default=None)
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def predict(network, observation: np.ndarray, class_masks: list[int],
            device) -> tuple[int, int, float]:
    tensor = torch.from_numpy(observation).to(
        device=device, dtype=torch.float32
    ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
    with torch.inference_mode():
        probabilities = torch.softmax(network(tensor), dim=1).squeeze(0)
        confidence, index = torch.max(probabilities, dim=0)
    index = int(index.item())
    return index, int(class_masks[index]), float(confidence.item())


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    v8_net, v8_masks, _ = model.load_checkpoint(args.v8, device)
    if [int(mask) for mask in v8_masks] != [1, 17, 33]:
        print(f"Unexpected V8 classes: {v8_masks}", flush=True)
        return 2

    predictor_net = None
    predictor_payload = None
    native_k = 0
    if args.source == "predictor":
        predictor_net, predictor_masks, predictor_payload = (
            model.load_checkpoint(args.predictor, device)
        )
        if predictor_payload.get("task") != "future_action":
            print("--predictor must be a future-action checkpoint", flush=True)
            return 2
        if [int(mask) for mask in predictor_masks] != [1, 17, 33]:
            print(f"Unexpected predictor classes: {predictor_masks}", flush=True)
            return 2
        native_k = int(
            predictor_payload.get("horizon_frames",
                                  predictor_payload.get("horizon", 0)) or 0
        )
    delay_frames = int(
        args.delay_frames or (native_k if args.source == "predictor" else 63)
    )
    if delay_frames <= 0:
        print("--delay-frames must be positive", flush=True)
        return 2

    state_path = common.resolve_state_path(args.state)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = (
        Path(args.log_dir) if args.log_dir
        else common.LOG_DIR / f"future_delayed_drive_{stamp}"
    )
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "decisions.jsonl"
    limiter = steering.SteeringLimiter.from_class_masks(
        v8_masks, args.max_steer_seconds
    )

    print(f"queued_source={args.source}", flush=True)
    if predictor_net is not None:
        print(f"predictor={Path(args.predictor).resolve()}", flush=True)
    print(f"v8={Path(args.v8).resolve()}", flush=True)
    print(f"native_k={native_k} delay_frames={delay_frames} "
          f"({delay_frames / common.FPS:.3f}s)", flush=True)
    print(f"state={state_path}", flush=True)
    print(f"log={log_path}", flush=True)

    reader = common.open_bridge(state_path=state_path, port=args.port)
    queue: deque[tuple[int, int, float, int]] = deque()
    action_counts: Counter = Counter()
    source_counts: Counter = Counter()
    total_decisions = 0
    max_lap = -1
    max_cp = 0
    finished = False
    start = time.monotonic()
    deadline = start + args.max_seconds
    log_file = log_path.open("w", encoding="utf-8", buffering=1)

    def write_event(event: dict) -> None:
        event = dict(event)
        event["wall_time"] = time.time()
        log_file.write(json.dumps(event, ensure_ascii=False) + "\n")
        log_file.flush()

    try:
        if not args.no_wait:
            input("Press Enter here, then keep the mGBA window focused: ")
        common.automatic.focus_mgba()
        if not args.no_reset:
            state = common.load_start_state(reader)
            print(f"Loaded start state: {state_path}", flush=True)
        else:
            state = reader.read()
            print("Driving from the current frame (no state load).", flush=True)
        print("Driving. Press Q to stop.", flush=True)
        write_event({
            "type": "start",
            "predictor": str(Path(args.predictor).resolve()),
            "v8": str(Path(args.v8).resolve()),
            "queued_source": args.source,
            "native_k": native_k,
            "delay_frames": delay_frames,
            "max_steer_seconds": args.max_steer_seconds,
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
            frame_now = int(state_before.get("frame", -1))
            v8_index, v8_mask, v8_conf = predict(
                v8_net, observation, v8_masks, device
            )
            if predictor_net is not None:
                predictor_index, predictor_mask, predictor_conf = predict(
                    predictor_net, observation, predictor_masks, device
                )
            else:
                predictor_index, predictor_mask, predictor_conf = (
                    None, None, None
                )

            target_frame = frame_now + delay_frames
            queued_mask = (
                predictor_mask if args.source == "predictor" else v8_mask
            )
            queued_confidence = (
                predictor_conf if args.source == "predictor" else v8_conf
            )
            queue.append((
                target_frame, queued_mask, queued_confidence, frame_now
            ))

            due = []
            while queue and queue[0][0] <= frame_now:
                due.append(queue.popleft())
            if due:
                target, mask, confidence, source_frame = due[-1]
                source = (
                    "delayed_predictor"
                    if args.source == "predictor"
                    else "delayed_v8"
                )
            else:
                target = target_frame
                mask = v8_mask
                confidence = v8_conf
                source_frame = frame_now
                source = (
                    "v8_warmup"
                    if total_decisions * common.DECISION_FRAMES < delay_frames
                    else "v8_fallback"
                )

            executed_mask, steer_override = limiter.apply(mask, frame_now)
            executed_index = v8_masks.index(int(executed_mask))
            executed_label = common.mask_label(executed_mask)
            frame_start, state_after = reader.step_keys(
                executed_mask, common.DECISION_FRAMES, start_frame=frame_now
            )
            total_decisions += 1
            action_counts[executed_label] += 1
            source_counts[source] += 1

            lap = state_after.get("lap")
            cp = state_after.get("cp")
            if isinstance(lap, int) and 0 <= lap <= common.rl_config.TOTAL_LAPS:
                max_lap = max(max_lap, int(lap))
            if isinstance(cp, int):
                max_cp = max(max_cp, int(cp))

            event = {
                "type": "decision",
                "decision": total_decisions,
                "frame_start": int(frame_start),
                "frame_end": int(state_after.get("frame", frame_start)),
                "observation_frame": frame_now,
                "source": source,
                "predictor_class_index": predictor_index,
                "predictor_mask": predictor_mask,
                "predictor_confidence": predictor_conf,
                "predictor_source_frame": source_frame,
                "predictor_target_frame": target_frame,
                "v8_class_index": v8_index,
                "v8_mask": v8_mask,
                "v8_confidence": v8_conf,
                "executed_mask": int(executed_mask),
                "executed_label": executed_label,
                "steer_override": bool(steer_override),
                "queue_size": len(queue),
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
                    f"frame_{frame_now}_{source}_"
                    f"{executed_label.replace('+', '_')}.bmp"
                )
                common.observation.save_bmp(log_dir / filename, rgb)
            if args.progress_every and total_decisions % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                predictor_label = (
                    common.mask_label(predictor_mask)
                    if predictor_mask is not None else None
                )
                print(
                    f"decision={total_decisions} rate={total_decisions / elapsed:.1f}/s "
                    f"source={source} predictor={predictor_label} "
                    f"v8={common.mask_label(v8_mask)} exec={executed_label} "
                    f"queue={len(queue)} speed={state_after.get('speed')} "
                    f"lap={lap} cp={cp} time={state_after.get('time')}",
                    flush=True,
                )
            if driver._finished(state_after):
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
            "source_counts": dict(source_counts),
            "delay_frames": delay_frames,
            "native_k": native_k,
            "queued_source": args.source,
            "max_steer_seconds": args.max_steer_seconds,
            "predictor": str(Path(args.predictor).resolve()),
            "v8": str(Path(args.v8).resolve()),
        }
        write_event(summary)
        log_file.close()
        common.write_json(log_dir / "summary.json", summary)
        print(
            f"Decisions={total_decisions} finished={finished} "
            f"max_lap={max_lap} max_cp={max_cp} "
            f"sources={dict(source_counts)} actions={dict(action_counts)}",
            flush=True,
        )
        print(f"Log directory: {log_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
