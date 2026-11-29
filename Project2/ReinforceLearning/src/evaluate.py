"""Evaluate a trained DQN policy without exploration or learning."""

import argparse
import json
import time
from collections import Counter
from datetime import datetime

import torch

import config
from agent import DQNAgent, DQNSettings, resolve_device
from enviroment import MarioKartEnvironment
from fixed_mgba_env import FixedMGBAMarioKartEnv
from observation import clear_temp_screenshots
from retro_env import RetroMarioKartEnv


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=3000)
    parser.add_argument("--backend", choices=("fixedmgba", "retro", "mgba"),
                        default="fixedmgba")
    parser.add_argument("--target-cp", type=int,
                        default=config.CURRICULUM_TARGET_CP)
    parser.add_argument("--full-race", action="store_true",
                        help="Disable the curriculum early stop and evaluate "
                             "the whole three-lap race")
    parser.add_argument("--log-interval", type=int, default=1)
    parser.add_argument("--device", default=config.TRAINING["device"])
    parser.add_argument("--keep-temp-images", action="store_true",
                        help="Keep intermediate mGBA PNG screenshots")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.full_race:
        args.target_cp = None
    device = resolve_device(args.device)
    checkpoint_file = torch.load(args.checkpoint, map_location="cpu")
    checkpoint_settings = checkpoint_file.get("settings", {})
    settings = DQNSettings(
        features_dim=int(checkpoint_settings.get(
            "features_dim", config.TRAINING["features_dim"]
        )),
        buffer_size=1,
    )
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = config.LOG_DIR / f"evaluate_{stamp}.jsonl"
    if args.backend == "retro":
        env = RetroMarioKartEnv(target_cp=args.target_cp)
    elif args.backend == "fixedmgba":
        env = FixedMGBAMarioKartEnv(target_cp=args.target_cp)
    else:
        env = MarioKartEnvironment(target_cp=args.target_cp)
    agent = DQNAgent(
        n_actions=env.action_count,
        settings=settings,
        device=device,
    )
    try:
        checkpoint = agent.load(args.checkpoint, load_optimizer=False)
    except (OSError, RuntimeError, ValueError) as error:
        env.close()
        print(f"Could not load DQN checkpoint: {error}", flush=True)
        return 1
    checkpoint_actions = int(checkpoint.get("n_actions", -1))
    if checkpoint_actions != env.action_count:
        print(
            f"Checkpoint action space mismatch: checkpoint has {checkpoint_actions}, "
            f"environment has {env.action_count}. Retrain with the current action space.",
            flush=True,
        )
        env.close()
        return 1
    checkpoint_durations = checkpoint.get("extra", {}).get("action_durations")
    if checkpoint_durations is None:
        print(
            "Checkpoint has no action-duration metadata; "
            "it is not compatible with the current action space.",
            flush=True,
        )
        env.close()
        return 1
    if tuple(checkpoint_durations) != tuple(env.ACTION_DURATIONS):
        print(
            f"Checkpoint action durations {checkpoint_durations} do not match "
            f"environment durations {env.ACTION_DURATIONS}.",
            flush=True,
        )
        env.close()
        return 1
    checkpoint_formulas = checkpoint.get("extra", {}).get(
        "action_duration_formulas"
    )
    expected_formulas = {
        name: list(formula)
        for name, formula in env.ACTION_DURATION_FORMULAS.items()
    }
    if (checkpoint_formulas is not None
            and dict(checkpoint_formulas) != expected_formulas):
        print("Checkpoint duration formulas do not match the environment.",
              flush=True)
        env.close()
        return 1
    checkpoint_multipliers = checkpoint.get("extra", {}).get(
        "action_duration_multipliers"
    )
    if (checkpoint_multipliers is None
            or dict(checkpoint_multipliers) != dict(env.ACTION_DURATION_MULTIPLIERS)):
        print(
            "Checkpoint duration multipliers do not match the environment.",
            flush=True,
        )
        env.close()
        return 1
    checkpoint_combinations = checkpoint.get("extra", {}).get(
        "action_combinations"
    )
    if (checkpoint_combinations is None
            or tuple(checkpoint_combinations) != tuple(env.RACE_ACTIONS)):
        print(
            "Checkpoint action combinations do not match the environment.",
            flush=True,
        )
        env.close()
        return 1
    checkpoint_fixed = checkpoint.get("extra", {}).get(
        "fixed_action_durations"
    )
    if (
        checkpoint_fixed is not None
        and dict(checkpoint_fixed) != dict(config.FIXED_ACTION_DURATIONS)
    ):
        print("Checkpoint fixed actions do not match the environment.",
              flush=True)
        env.close()
        return 1
    if int(checkpoint.get("action_history_size", -1)) != (
            agent.online.action_history_size):
        print("Checkpoint action-history size does not match the environment.",
              flush=True)
        env.close()
        return 1

    print(f"Evaluation log: {log_path}", flush=True)
    print(f"Checkpoint actions: {checkpoint_actions}; environment actions: {env.action_count}",
          flush=True)
    try:
        with log_path.open("a", encoding="utf-8", buffering=1) as log:
            def write_event(event):
                event = dict(event)
                event["wall_time"] = time.time()
                log.write(json.dumps(event, ensure_ascii=False) + "\n")

            write_event({
                "type": "start",
                "checkpoint": str(args.checkpoint),
                "checkpoint_step": checkpoint.get("steps_done"),
                "n_actions": env.action_count,
                "device": str(device),
            })
            for episode in range(args.episodes):
                observation = env.reset()
                agent.reset_history()
                total_reward = 0.0
                steps = 0
                terminated = truncated = False
                info = {}
                action_counts = Counter()
                duration_counts = Counter()
                duration_level_counts = Counter()
                max_cp = 0
                max_lap = -1
                max_progress = None
                last_metrics_time = time.monotonic()
                last_metrics_step = 0
                for step in range(args.max_steps):
                    action = agent.select_action(
                        observation,
                        greedy=True,
                        allowed_actions=env.available_action_indices(),
                    )
                    observation, reward, terminated, truncated, info = env.step(action)
                    actual_action = int(info["action_index"])
                    if actual_action != action:
                        raise RuntimeError(
                            "Environment executed a different action than DQN "
                            f"selected: selected={action}, actual={actual_action}"
                        )
                    agent.commit_action(actual_action)
                    total_reward += float(reward)
                    steps += 1
                    state = info.get("telemetry", {})
                    action_counts[info["action"]] += 1
                    duration_counts[info["duration"]] += 1
                    duration_level_counts[info.get("duration_level")] += 1
                    max_cp = max(max_cp, int(state.get("cp", 0)))
                    lap = state.get("lap")
                    if isinstance(lap, int) and 0 <= lap <= config.TOTAL_LAPS:
                        max_lap = max(max_lap, lap)
                    step_progress = info.get("progress")
                    if step_progress is not None:
                        max_progress = (
                            step_progress if max_progress is None
                            else max(max_progress, step_progress)
                        )
                    now = time.monotonic()
                    elapsed = max(1e-9, now - last_metrics_time)
                    loop_hz = (
                        (steps - last_metrics_step) / elapsed
                        if elapsed >= 0.01 else None
                    )
                    loop_hz_text = f"{loop_hz:.2f}" if loop_hz is not None else "warming_up"
                    last_metrics_time = now
                    last_metrics_step = steps
                    if step % args.log_interval == 0:
                        write_event({
                            "type": "step",
                            "episode": episode,
                            "step": steps,
                            "action_index": info["action_index"],
                            "requested_action_index": info.get(
                                "requested_action_index"
                            ),
                            "forced_action": info.get("forced_action", False),
                            "prestart": info.get("prestart"),
                            "prestart_action_mask": info.get(
                                "prestart_action_mask"
                            ),
                            "direction_forward": info.get("direction_forward"),
                            "no_progress_seconds": info.get(
                                "no_progress_seconds"
                            ),
                            "action": info["action"],
                            "duration": info["duration"],
                            "duration_level": info.get("duration_level"),
                            "reward": float(reward),
                            "total_reward": total_reward,
                            "loop_hz": loop_hz,
                            "speed": state.get("speed"),
                            "lap": state.get("lap"),
                            "cp": state.get("cp"),
                            "progress": info.get("progress"),
                            "place": state.get("place"),
                            "coins": state.get("coins"),
                            "hit": state.get("hit"),
                            "boosting": state.get("boosting"),
                            "isGoingBackwards": state.get("isGoingBackwards"),
                            "done": bool(terminated or truncated),
                            "reason": info.get("reason"),
                        })
                        print(
                            f"episode={episode} step={steps} "
                            f"action={info['action']} duration={info['duration']} "
                            f"reward={reward:.3f} total={total_reward:.3f} "
                            f"speed={state.get('speed')} lap={state.get('lap')} "
                            f"cp={state.get('cp')} loop_hz={loop_hz_text} "
                            f"done={terminated or truncated}",
                            flush=True,
                        )
                    if terminated or truncated:
                        break

                reason = info.get("reason")
                if not terminated and not truncated:
                    reason = "max_steps"
                event = {
                    "type": "episode",
                    "episode": episode,
                    "reward": total_reward,
                    "steps": steps,
                    "terminated": bool(terminated),
                    "truncated": bool(truncated),
                    "reason": reason,
                    "lap": info.get("telemetry", {}).get("lap"),
                    "cp": info.get("telemetry", {}).get("cp"),
                    "max_cp": max_cp,
                    "max_lap": max_lap,
                    "max_progress": max_progress,
                    "finished": bool(info.get("reason") == "finish"),
                    "game_time": info.get("telemetry", {}).get("time"),
                    "full_race": bool(args.full_race),
                    "place": info.get("telemetry", {}).get("place"),
                    "action_counts": dict(action_counts),
                    "duration_counts": dict(duration_counts),
                    "duration_level_counts": dict(duration_level_counts),
                }
                write_event(event)
                print(
                    f"episode={episode} reward={total_reward:.3f} steps={steps} "
                    f"terminated={terminated} truncated={truncated} "
                    f"reason={reason} max_lap={max_lap} "
                    f"max_progress={max_progress} max_cp={max_cp} "
                    f"finished={info.get('reason') == 'finish'} "
                    f"actions={dict(action_counts)}",
                    flush=True,
                )
    except KeyboardInterrupt:
        print("\nEvaluation interrupted.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nEvaluation failed: {error}", flush=True)
        return 1
    finally:
        env.close()
        if not args.keep_temp_images:
            removed = clear_temp_screenshots()
            print(f"Removed {len(removed)} temporary screenshot file(s).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
