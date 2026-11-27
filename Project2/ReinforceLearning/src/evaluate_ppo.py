"""Evaluate a trained PPO policy with deterministic action selection."""

import argparse
from collections import Counter
from datetime import datetime
import json
import time

import torch

import config
from enviroment import MarioKartEnvironment
from fixed_mgba_env import FixedMGBAMarioKartEnv
from observation import clear_temp_screenshots
from ppo_agent import PPOAgent, PPOSettings, resolve_device
from retro_env import RetroMarioKartEnv


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=3000)
    parser.add_argument("--device", default=config.PPO_TRAINING["device"])
    parser.add_argument("--backend", choices=("fixedmgba", "retro", "mgba"),
                        default="fixedmgba",
                        help="Fixed-frame mGBA/Retro backend or legacy mGBA")
    parser.add_argument("--log-interval", type=int, default=1)
    parser.add_argument("--keep-temp-images", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    device = resolve_device(args.device)
    checkpoint = torch.load(args.checkpoint, map_location="cpu")
    checkpoint_settings = checkpoint.get("settings", {})
    settings = PPOSettings(
        features_dim=int(checkpoint_settings.get(
            "features_dim", config.PPO_TRAINING["features_dim"]
        )),
    )
    if args.backend == "retro":
        env = RetroMarioKartEnv()
    elif args.backend == "fixedmgba":
        env = FixedMGBAMarioKartEnv()
    else:
        env = MarioKartEnvironment()
    agent = PPOAgent(
        n_actions=env.action_count,
        settings=settings,
        device=device,
    )
    try:
        checkpoint = agent.load_policy(args.checkpoint)
    except (OSError, RuntimeError, ValueError) as error:
        env.close()
        print(f"Could not load PPO checkpoint: {error}", flush=True)
        return 1

    extra = checkpoint.get("extra", {})
    if extra.get("action_combinations") is not None and tuple(
            extra["action_combinations"]) != tuple(env.RACE_ACTIONS):
        print("PPO checkpoint action combinations do not match environment.",
              flush=True)
        env.close()
        return 1
    if extra.get("action_durations") is not None and tuple(
            extra["action_durations"]) != tuple(env.ACTION_DURATIONS):
        print("PPO checkpoint action durations do not match environment.",
              flush=True)
        env.close()
        return 1
    formulas = extra.get("action_duration_formulas")
    expected_formulas = {
        name: list(formula)
        for name, formula in env.ACTION_DURATION_FORMULAS.items()
    }
    if formulas is not None and dict(formulas) != expected_formulas:
        print("PPO checkpoint duration formulas do not match environment.",
              flush=True)
        env.close()
        return 1

    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = config.LOG_DIR / f"ppo_evaluate_{stamp}.jsonl"
    print(f"PPO evaluation log: {log_path}", flush=True)

    def write_event(event):
        event = dict(event)
        event["wall_time"] = time.time()
        with log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(event, ensure_ascii=False) + "\n")

    write_event({
        "type": "start",
        "checkpoint": str(args.checkpoint),
        "checkpoint_step": checkpoint.get("steps_done"),
        "n_actions": env.action_count,
        "device": str(device),
    })

    try:
        for episode in range(args.episodes):
            observation = env.reset()
            total_reward = 0.0
            action_counts = Counter()
            max_cp = 0
            terminated = truncated = False
            info = {}
            for step in range(args.max_steps):
                allowed = env.available_action_indices()
                forced_action = (
                    env.FORCED_FIRST_ACTION_INDEX
                    if env.first_action_pending else None
                )
                action, log_prob, value, _ = agent.act(
                    observation,
                    allowed_actions=allowed,
                    forced_action=forced_action,
                    deterministic=True,
                )
                observation, reward, terminated, truncated, info = env.step(action)
                total_reward += float(reward)
                state = info.get("telemetry", {})
                actual_action = int(info["action_index"])
                action_counts[info["action"]] += 1
                max_cp = max(max_cp, int(state.get("cp", 0) or 0))
                if step % args.log_interval == 0:
                    write_event({
                        "type": "step",
                        "episode": episode,
                        "step": step + 1,
                        "action": info["action"],
                        "action_index": actual_action,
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
                        "duration": info.get("duration"),
                        "duration_level": info.get("duration_level"),
                        "reward": float(reward),
                        "total_reward": total_reward,
                        "value": value,
                        "log_prob": log_prob,
                        "speed": state.get("speed"),
                        "lap": state.get("lap"),
                        "cp": state.get("cp"),
                        "place": state.get("place"),
                        "coins": state.get("coins"),
                        "hit": state.get("hit"),
                        "boosting": state.get("boosting"),
                        "isGoingBackwards": state.get("isGoingBackwards"),
                        "done": bool(terminated or truncated),
                        "reason": info.get("reason"),
                    })
                    print(
                        f"episode={episode} step={step + 1} "
                        f"action={info['action']} duration={info.get('duration')} "
                        f"reward={reward:.3f} total={total_reward:.3f} "
                        f"speed={state.get('speed')} lap={state.get('lap')} "
                        f"cp={state.get('cp')} done={terminated or truncated}",
                        flush=True,
                    )
                if terminated or truncated:
                    break

            reason = info.get("reason")
            if not terminated and not truncated:
                reason = "max_steps"
            write_event({
                "type": "episode",
                "episode": episode,
                "reward": total_reward,
                "steps": step + 1,
                "terminated": bool(terminated),
                "truncated": bool(truncated),
                "reason": reason,
                "lap": info.get("telemetry", {}).get("lap"),
                "cp": info.get("telemetry", {}).get("cp"),
                "max_cp": max_cp,
                "place": info.get("telemetry", {}).get("place"),
                "action_counts": dict(action_counts),
            })
            print(
                f"episode={episode} reward={total_reward:.3f} steps={step + 1} "
                f"terminated={terminated} truncated={truncated} "
                f"max_cp={max_cp} actions={dict(action_counts)}",
                flush=True,
            )
    except KeyboardInterrupt:
        print("\nPPO evaluation interrupted.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nPPO evaluation failed: {error}", flush=True)
        return 1
    finally:
        env.close()
        if not args.keep_temp_images:
            removed = clear_temp_screenshots()
            print(f"Removed {len(removed)} temporary screenshot file(s).",
                  flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
