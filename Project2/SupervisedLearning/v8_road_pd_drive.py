"""Autonomous V8 / road-PD / fused driving test.

Modes:
  v8      V8 current action only (baseline)
  pd      RGB road PD only, with V8 fallback when the road is lost
  fusion  V8 action score + road-PD continuous u (right positive)

This is a separate write-control experiment. It is not the read-only P1 entry.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

SUPERVISED_DIR = Path(__file__).resolve().parent
ROAD_REPO = Path(
    r"E:\exchange-epfl\Machine_Learning\Project2\external\prediction-road-pd\Project2"
)
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))
if str(ROAD_REPO) not in sys.path:
    sys.path.insert(0, str(ROAD_REPO))

from src import common, driver, model, state_head, steering  # noqa: E402
import observation  # noqa: E402
from prediction.src import road_follow  # noqa: E402

LEVEL = 1 << common.KEY_BITS["a"]
LEFT = LEVEL | (1 << common.KEY_BITS["left"])
RIGHT = LEVEL | (1 << common.KEY_BITS["right"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=("v8", "pd", "fusion"), default="fusion",
    )
    parser.add_argument(
        "--v8", default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"),
    )
    parser.add_argument(
        "--state-head", default=None,
        help="Optional normal/recover state head checkpoint",
    )
    parser.add_argument("--recover-enter-prob", type=float, default=0.8,
                        help="Override state-head entry threshold")
    parser.add_argument("--recover-exit-prob", type=float, default=0.05)
    parser.add_argument("--recover-enter-frames", type=int, default=3)
    parser.add_argument("--recover-exit-seconds", type=float, default=0.5)
    parser.add_argument("--recover-min-seconds", type=float, default=0.5)
    parser.add_argument("--recover-startup-grace", type=float, default=2.0,
                        help="Do not enter recover during the first N seconds")
    parser.add_argument("--recover-max-seconds", type=float, default=1.0,
                        help="Force exit recover after this duration")
    parser.add_argument("--recover-cooldown", type=float, default=0.5,
                        help="Minimum quiet time after a recover exit")
    parser.add_argument(
        "--pd-config",
        default=str(ROAD_REPO / "prediction/examples/road_race_controller.json"),
    )
    parser.add_argument(
        "--pd-widths",
        default=str(ROAD_REPO / "prediction/examples/road_follow_widths.json"),
    )
    parser.add_argument("--state", default=None)
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--w-v8", type=float, default=0.25)
    parser.add_argument("--w-pd", type=float, default=0.75)
    parser.add_argument("--threshold", type=float, default=0.15)
    parser.add_argument("--pd-scale", type=float, default=1.0,
                        help="Scale road-PD steering gains; 1.0 keeps the branch config")
    parser.add_argument("--pd-normalize-dt", dest="pd_normalize_dt",
                        action="store_true", default=True,
                        help="Scale k_d by 4/frame_delta instead of resetting every step")
    parser.add_argument("--no-pd-normalize-dt", dest="pd_normalize_dt",
                        action="store_false")
    parser.add_argument("--pd-use-terrain", dest="pd_use_terrain",
                        action="store_true", default=True,
                        help="Pass terrainType to RoadFollower for grass recovery")
    parser.add_argument("--no-pd-use-terrain", dest="pd_use_terrain",
                        action="store_false")
    parser.add_argument("--fusion-recovery", dest="fusion_recovery",
                        action="store_true", default=False,
                        help="Use the PD recovery mask directly on grass/wrong-way")
    parser.add_argument("--no-fusion-recovery", dest="fusion_recovery",
                        action="store_false")
    parser.add_argument("--wrongway-v8", dest="wrongway_v8",
                        action="store_true", default=False,
                        help="Use V8 directly while isGoingBackwards is nonzero")
    parser.add_argument("--no-wrongway-v8", dest="wrongway_v8",
                        action="store_false")
    parser.add_argument("--pd-min-confidence", type=float, default=0.5)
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


def predict(network, frame: np.ndarray, class_masks: list[int], device):
    tensor = torch.from_numpy(frame).to(
        device=device, dtype=torch.float32
    ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
    with torch.inference_mode():
        features = network.features(tensor).squeeze(0)
        probs = torch.softmax(
            network.classifier(features.unsqueeze(0)), dim=1
        ).squeeze(0).cpu().numpy()
    index = int(np.argmax(probs))
    return index, int(class_masks[index]), probs, features


def choose_mask(command: float, threshold: float) -> int:
    if command > threshold:
        return RIGHT
    if command < -threshold:
        return LEFT
    return LEVEL


class RecoveryStateMachine:
    def __init__(self, enter_prob: float, exit_prob: float,
                 enter_frames: int, exit_seconds: float,
                 min_seconds: float, max_seconds: float = 1.0,
                 cooldown_seconds: float = 0.5):
        self.enter_prob = float(enter_prob)
        self.exit_prob = float(exit_prob)
        self.enter_frames = max(1, int(enter_frames))
        self.exit_seconds = float(exit_seconds)
        self.min_seconds = float(min_seconds)
        self.max_seconds = float(max_seconds)
        self.cooldown_seconds = float(cooldown_seconds)
        self.active = False
        self.enter_count = 0
        self.active_since = 0.0
        self.exit_since = None
        self.cooldown_until = 0.0
        self.enters = 0
        self.exits = 0

    def update(self, probability: float, now: float,
               allow_enter: bool = True):
        transition = None
        if not self.active:
            if not allow_enter or now < self.cooldown_until:
                self.enter_count = 0
                return False, None
            if probability >= self.enter_prob:
                self.enter_count += 1
            else:
                self.enter_count = 0
            if self.enter_count >= self.enter_frames:
                self.active = True
                self.active_since = now
                self.exit_since = None
                self.enter_count = 0
                self.enters += 1
                transition = "enter"
        else:
            duration = now - self.active_since
            if duration >= self.max_seconds:
                self.active = False
                self.exit_since = None
                self.cooldown_until = now + self.cooldown_seconds
                self.exits += 1
                transition = "timeout"
            elif probability < self.exit_prob:
                if self.exit_since is None:
                    self.exit_since = now
                elif (
                    now - self.exit_since >= self.exit_seconds
                    and duration >= self.min_seconds
                ):
                    self.active = False
                    self.exit_since = None
                    self.cooldown_until = now + self.cooldown_seconds
                    self.exits += 1
                    transition = "exit"
            else:
                self.exit_since = None
        return self.active, transition


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    v8_net, v8_masks, _ = model.load_checkpoint(args.v8, device)
    v8_masks = [int(mask) for mask in v8_masks]
    if v8_masks != [1, 17, 33]:
        print(f"Unexpected V8 classes: {v8_masks}", flush=True)
        return 2
    left_index = v8_masks.index(LEFT)
    right_index = v8_masks.index(RIGHT)
    state_model = None
    state_payload = None
    state_machine = None
    if args.state_head:
        state_model, state_payload = state_head.load_state_head(
            args.state_head, device=device
        )
        enter_prob = (
            args.recover_enter_prob
            if args.recover_enter_prob is not None
            else float(state_payload["threshold"])
        )
        state_machine = RecoveryStateMachine(
            enter_prob=enter_prob,
            exit_prob=args.recover_exit_prob,
            enter_frames=args.recover_enter_frames,
            exit_seconds=args.recover_exit_seconds,
            min_seconds=args.recover_min_seconds,
            max_seconds=args.recover_max_seconds,
            cooldown_seconds=args.recover_cooldown,
        )
        print(
            f"state_head={Path(args.state_head).resolve()} "
            f"enter_prob={enter_prob:.3f} exit_prob={args.recover_exit_prob} "
            f"enter_frames={args.recover_enter_frames}",
            flush=True,
        )

    pd_config = json.loads(Path(args.pd_config).read_text(encoding="utf-8"))
    pd_widths = json.loads(Path(args.pd_widths).read_text(encoding="utf-8"))
    base_pd_config = road_follow.RoadFollowConfig(**pd_config)
    scaled_pd_config = replace(
        base_pd_config,
        k_lat=base_pd_config.k_lat * args.pd_scale,
        k_look=base_pd_config.k_look * args.pd_scale,
        k_head=base_pd_config.k_head * args.pd_scale,
        k_d=base_pd_config.k_d * args.pd_scale,
    )
    follower = road_follow.RoadFollower(
        scaled_pd_config,
        pd_widths.get("half_widths"),
    )

    state_path = common.resolve_state_path(args.state)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = (
        Path(args.log_dir) if args.log_dir
        else common.LOG_DIR / f"v8_road_pd_{args.mode}_{stamp}"
    )
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "decisions.jsonl"
    limiter = steering.SteeringLimiter.from_class_masks(
        v8_masks, args.max_steer_seconds
    )

    print(f"mode={args.mode} v8={Path(args.v8).resolve()}", flush=True)
    print(f"pd_config={Path(args.pd_config).resolve()}", flush=True)
    print(f"w_v8={args.w_v8} w_pd={args.w_pd} "
          f"threshold={args.threshold} pd_scale={args.pd_scale}", flush=True)
    print(f"state={state_path}", flush=True)
    print(f"log={log_path}", flush=True)

    reader = common.open_bridge(state_path=state_path, port=args.port)
    action_counts: Counter = Counter()
    source_counts: Counter = Counter()
    total_decisions = 0
    max_lap = -1
    max_cp = 0
    finished = False
    pd_last_frame = None
    pd_reset_count = 0
    state_prev_features = None
    state_active_decisions = 0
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
            "mode": args.mode,
            "v8": str(Path(args.v8).resolve()),
            "pd_config": str(Path(args.pd_config).resolve()),
            "w_v8": args.w_v8,
            "w_pd": args.w_pd,
            "threshold": args.threshold,
        })

        while total_decisions < args.max_decisions:
            if time.monotonic() >= deadline:
                print("Max seconds reached.", flush=True)
                break
            if common._key_down("q"):
                print("Q pressed; stopping.", flush=True)
                break

            rgb = reader.capture_rgb()
            state_before = reader.read()
            frame_now = int(state_before.get("frame", -1))
            if tuple(rgb.shape) != (160, 240, 3):
                raise RuntimeError(f"Unexpected RGB shape {rgb.shape}")
            gray = observation.rgb_to_gray(rgb)
            v8_index, v8_mask, probs, v8_features = predict(
                v8_net, gray, v8_masks, device
            )
            s_v8 = float(probs[right_index] - probs[left_index])
            recover_prob = None
            state_active = False
            state_transition = None
            if state_model is not None:
                previous = (
                    state_prev_features
                    if state_prev_features is not None
                    else v8_features
                )
                with torch.inference_mode():
                    logits = state_model(
                        torch.cat([v8_features, previous]).unsqueeze(0)
                    )
                    recover_prob = float(
                        torch.softmax(logits, dim=1)[0, 1].item()
                    )
                state_prev_features = v8_features
                state_now = time.monotonic()
                state_active, state_transition = state_machine.update(
                    recover_prob, state_now,
                    allow_enter=(
                        state_now - start >= args.recover_startup_grace
                    ),
                )
                if state_active:
                    state_active_decisions += 1

            pd_row = None
            pd_frame_delta = None
            pd_reset = False
            pd_effective_kd = scaled_pd_config.k_d
            follower.config = scaled_pd_config
            if pd_last_frame is not None:
                pd_frame_delta = frame_now - pd_last_frame
                if pd_frame_delta <= 0 or pd_frame_delta > 8:
                    follower.filtered = None
                    follower.previous_error = None
                    follower.lost = 0
                    pd_reset = True
                    pd_reset_count += 1
                elif pd_frame_delta != 4:
                    if args.pd_normalize_dt:
                        pd_effective_kd = (
                            scaled_pd_config.k_d * 4.0 / pd_frame_delta
                        )
                        follower.config = replace(
                            scaled_pd_config, k_d=pd_effective_kd,
                        )
                    else:
                        follower.filtered = None
                        follower.previous_error = None
                        follower.lost = 0
                        pd_reset = True
                        pd_reset_count += 1
            pd_state = (
                {"terrainType": int(state_before.get("terrainType", 0) or 0)}
                if args.pd_use_terrain else {}
            )
            pd_row = follower.update(rgb, pd_state)
            pd_last_frame = frame_now
            pd_fresh = bool(pd_row.get("fresh"))
            pd_conf = float(pd_row.get("confidence", 0.0))
            pd_u = float(pd_row.get("u", 0.0))
            pd_usable = pd_fresh and pd_conf >= args.pd_min_confidence

            recovery_now = False
            if args.mode == "v8":
                mask = v8_mask
                source = "v8"
            elif args.mode == "pd":
                if pd_usable or pd_row.get("mode") == "held":
                    mask = int(pd_row.get("mask", LEVEL))
                    source = "pd"
                else:
                    mask = v8_mask
                    source = "v8_fallback"
            else:
                terrain = int(state_before.get("terrainType", 0) or 0)
                wrong_way = int(
                    state_before.get("isGoingBackwards", 0) or 0
                ) != 0
                if state_active:
                    command = s_v8
                    mask = v8_mask
                    source = "state_recover_v8"
                elif args.wrongway_v8 and wrong_way:
                    command = s_v8
                    mask = v8_mask
                    source = "v8_wrongway"
                else:
                    recovery_now = bool(
                        args.fusion_recovery
                        and (
                            pd_usable
                            or pd_row.get("mode") == "held"
                        )
                        and (
                            pd_row.get("recovery")
                            or wrong_way
                            or terrain == 4
                        )
                    )
                    if recovery_now:
                        command = pd_u
                        mask = int(pd_row.get("mask", LEVEL))
                        source = "pd_recovery"
                    elif pd_usable:
                        command = args.w_v8 * s_v8 + args.w_pd * pd_u
                        mask = choose_mask(command, args.threshold)
                        source = "fusion"
                    else:
                        command = s_v8
                        mask = v8_mask
                        source = "v8_fallback"

            executed_mask, steer_override = limiter.apply(mask, frame_now)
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
                "mode": args.mode,
                "source": source,
                "recover_prob": recover_prob,
                "state_active": state_active,
                "state_transition": state_transition,
                "state_enter_count": (
                    state_machine.enter_count if state_machine else None
                ),
                "v8_mask": v8_mask,
                "v8_score": s_v8,
                "pd_u": pd_u,
                "pd_fresh": pd_fresh,
                "pd_mode": pd_row.get("mode"),
                "pd_confidence": pd_conf,
                "pd_mask": int(pd_row.get("mask", LEVEL)),
                "pd_usable": pd_usable,
                "pd_terrain": pd_state.get("terrainType"),
                "pd_recovery": bool(pd_row.get("recovery")),
                "fusion_recovery": recovery_now,
                "pd_frame_delta": pd_frame_delta,
                "pd_reset": pd_reset,
                "pd_scale": args.pd_scale,
                "pd_effective_kd": pd_effective_kd,
                "pd_normalize_dt": args.pd_normalize_dt,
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
                filename = (
                    f"decision_{total_decisions:05d}_"
                    f"frame_{frame_now}_{source}_"
                    f"{executed_label.replace('+', '_')}.bmp"
                )
                common.observation.save_bmp(log_dir / filename, rgb)
            if args.progress_every and total_decisions % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                print(
                    f"decision={total_decisions} rate={total_decisions / elapsed:.1f}/s "
                    f"source={source} v8={common.mask_label(v8_mask)} "
                    f"pd_u={pd_u:+.3f} exec={executed_label} "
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
            "mode": args.mode,
            "decisions": total_decisions,
            "finished": finished,
            "max_lap": max_lap,
            "max_cp": max_cp,
            "seconds": time.monotonic() - start,
            "action_counts": dict(action_counts),
            "source_counts": dict(source_counts),
            "pd_reset_count": pd_reset_count,
            "state_head": (
                str(Path(args.state_head).resolve()) if args.state_head else None
            ),
            "state_enters": state_machine.enters if state_machine else 0,
            "state_exits": state_machine.exits if state_machine else 0,
            "state_active_decisions": state_active_decisions,
            "recover_enter_prob": (
                state_machine.enter_prob if state_machine else None
            ),
            "recover_exit_prob": (
                state_machine.exit_prob if state_machine else None
            ),
            "recover_startup_grace": args.recover_startup_grace,
            "recover_max_seconds": args.recover_max_seconds,
            "recover_cooldown": args.recover_cooldown,
            "pd_scale": args.pd_scale,
            "pd_normalize_dt": args.pd_normalize_dt,
            "pd_use_terrain": args.pd_use_terrain,
            "fusion_recovery": args.fusion_recovery,
            "wrongway_v8": args.wrongway_v8,
            "w_v8": args.w_v8,
            "w_pd": args.w_pd,
            "threshold": args.threshold,
            "max_steer_seconds": args.max_steer_seconds,
            "v8": str(Path(args.v8).resolve()),
            "pd_config": str(Path(args.pd_config).resolve()),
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
