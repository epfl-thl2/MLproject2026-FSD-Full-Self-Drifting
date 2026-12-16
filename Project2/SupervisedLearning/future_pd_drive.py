"""PD-style closed-loop control using a future-action predictor and V8 feedback.

At each frame:
    s_future = P_future(left) - P_future(right)
    s_v8     = P_v8(left) - P_v8(right)
    error    = s_future - s_v8
    command  = s_v8 + Kp * error + Kd * (error - previous_error)

The command is mapped to Left+A / Right+A / A. V8 is the feedback/current
controller; the predictor supplies the future reference. This is PD on the
discrete action-score signal, not a physical lateral-position PD, because the
current telemetry has no lateral position or heading error.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, driver, model, steering  # noqa: E402

LEVEL = 1 << common.KEY_BITS["a"]
LEFT = LEVEL | (1 << common.KEY_BITS["left"])
RIGHT = LEVEL | (1 << common.KEY_BITS["right"])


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
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--kp", type=float, default=1.0)
    parser.add_argument("--kd", type=float, default=0.25)
    parser.add_argument("--threshold", type=float, default=0.15)
    parser.add_argument("--ema", type=float, default=0.5,
                        help="EMA on action scores; 1 disables smoothing")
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


def predict_probs(network, observation: np.ndarray, device) -> np.ndarray:
    tensor = torch.from_numpy(observation).to(
        device=device, dtype=torch.float32
    ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
    with torch.inference_mode():
        probabilities = torch.softmax(network(tensor), dim=1).squeeze(0)
    return probabilities.cpu().numpy()


def score(probabilities: np.ndarray, class_masks: list[int]) -> float:
    left = class_masks.index(LEFT)
    right = class_masks.index(RIGHT)
    return float(probabilities[left] - probabilities[right])


def choose_mask(command: float, threshold: float) -> int:
    if command > threshold:
        return LEFT
    if command < -threshold:
        return RIGHT
    return LEVEL


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    predictor_net, predictor_masks, predictor_payload = model.load_checkpoint(
        args.predictor, device
    )
    if predictor_payload.get("task") != "future_action":
        print("--predictor must be a future-action checkpoint", flush=True)
        return 2
    predictor_masks = [int(mask) for mask in predictor_masks]
    if predictor_masks != [1, 17, 33]:
        print(f"Unexpected predictor classes: {predictor_masks}", flush=True)
        return 2
    v8_net, v8_masks, _ = model.load_checkpoint(args.v8, device)
    v8_masks = [int(mask) for mask in v8_masks]
    if v8_masks != predictor_masks:
        print("Predictor and V8 class tables differ.", flush=True)
        return 2

    state_path = common.resolve_state_path(args.state)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = (
        Path(args.log_dir) if args.log_dir
        else common.LOG_DIR / f"future_pd_drive_{stamp}"
    )
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "decisions.jsonl"
    limiter = steering.SteeringLimiter.from_class_masks(
        v8_masks, args.max_steer_seconds
    )

    print(f"predictor={Path(args.predictor).resolve()}", flush=True)
    print(f"v8={Path(args.v8).resolve()}", flush=True)
    print(f"kp={args.kp} kd={args.kd} threshold={args.threshold} "
          f"ema={args.ema}", flush=True)
    print(f"state={state_path}", flush=True)
    print(f"log={log_path}", flush=True)

    reader = common.open_bridge(state_path=state_path, port=args.port)
    action_counts: Counter = Counter()
    total_decisions = 0
    max_lap = -1
    max_cp = 0
    finished = False
    previous_error = 0.0
    future_score = 0.0
    v8_score = 0.0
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
            "kp": args.kp,
            "kd": args.kd,
            "threshold": args.threshold,
            "ema": args.ema,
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
            future_probs = predict_probs(predictor_net, observation, device)
            v8_probs = predict_probs(v8_net, observation, device)

            raw_future_score = score(future_probs, predictor_masks)
            raw_v8_score = score(v8_probs, v8_masks)
            future_score = (
                args.ema * raw_future_score
                + (1.0 - args.ema) * future_score
            )
            v8_score = (
                args.ema * raw_v8_score
                + (1.0 - args.ema) * v8_score
            )
            error = future_score - v8_score
            derivative = error - previous_error
            command = v8_score + args.kp * error + args.kd * derivative
            mask = choose_mask(command, args.threshold)
            previous_error = error

            executed_mask, steer_override = limiter.apply(mask, frame_now)
            executed_label = common.mask_label(executed_mask)
            frame_start, state_after = reader.step_keys(
                executed_mask, common.DECISION_FRAMES, start_frame=frame_now
            )
            total_decisions += 1
            action_counts[executed_label] += 1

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
                "future_score": future_score,
                "v8_score": v8_score,
                "error": error,
                "derivative": derivative,
                "command": command,
                "future_mask": predictor_masks[
                    int(np.argmax(future_probs))
                ],
                "v8_mask": v8_masks[int(np.argmax(v8_probs))],
                "executed_mask": int(executed_mask),
                "executed_label": executed_label,
                "steer_override": bool(steer_override),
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
                    f"frame_{frame_now}_{executed_label.replace('+', '_')}.bmp"
                )
                common.observation.save_bmp(log_dir / filename, rgb)
            if args.progress_every and total_decisions % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                print(
                    f"decision={total_decisions} rate={total_decisions / elapsed:.1f}/s "
                    f"future={common.mask_label(event['future_mask'])} "
                    f"v8={common.mask_label(event['v8_mask'])} "
                    f"u={command:+.3f} exec={executed_label} "
                    f"speed={state_after.get('speed')} lap={lap} cp={cp} "
                    f"time={state_after.get('time')}",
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
            "kp": args.kp,
            "kd": args.kd,
            "threshold": args.threshold,
            "ema": args.ema,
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
            f"actions={dict(action_counts)}",
            flush=True,
        )
        print(f"Log directory: {log_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
