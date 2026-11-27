"""Train a PPO policy on the mGBA Mario Kart environment.

PPO is on-policy: each run collects a short rollout, computes GAE, performs
several clipped-objective epochs, then discards the rollout. Use cumulative
1000-step milestones (1000, 2000, 3000, ...) like the DQN workflow.
"""

import argparse
from collections import Counter
from datetime import datetime
import json
import random
import time
from pathlib import Path

import numpy as np
import torch

import config
from enviroment import MarioKartEnvironment
from fixed_mgba_env import FixedMGBAMarioKartEnv
from observation import clear_temp_screenshots
from ppo_agent import PPOAgent, PPOSettings, resolve_device
from retro_env import RetroMarioKartEnv


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timesteps", type=int,
                        default=config.PPO_TRAINING["total_timesteps"],
                        help="Cumulative target: 1000, 2000, 3000, ...")
    parser.add_argument("--episodes", type=int, default=0,
                        help="Stop after this many episodes; 0 means no limit")
    parser.add_argument("--device", default=config.PPO_TRAINING["device"])
    parser.add_argument("--backend", choices=("fixedmgba", "retro", "mgba"),
                        default="fixedmgba",
                        help="Fixed-frame mGBA/Retro backend or legacy mGBA")
    checkpoint_group = parser.add_mutually_exclusive_group()
    checkpoint_group.add_argument("--resume", default=None)
    checkpoint_group.add_argument("--bc-init", default=None,
                                  help="Initialize actor from a behavior-cloning checkpoint")
    parser.add_argument("--save-dir",
                        default=str(config.PPO_CHECKPOINT_DIR))
    parser.add_argument("--rollout-steps", type=int,
                        default=config.PPO_TRAINING["rollout_steps"])
    parser.add_argument("--epochs", type=int,
                        default=config.PPO_TRAINING["epochs"])
    parser.add_argument("--batch-size", type=int,
                        default=config.PPO_TRAINING["batch_size"])
    parser.add_argument("--learning-rate", type=float,
                        default=config.PPO_TRAINING["learning_rate"])
    parser.add_argument("--gamma", type=float,
                        default=config.PPO_TRAINING["gamma"])
    parser.add_argument("--gae-lambda", type=float,
                        default=config.PPO_TRAINING["gae_lambda"])
    parser.add_argument("--clip-ratio", type=float,
                        default=config.PPO_TRAINING["clip_ratio"])
    parser.add_argument("--value-coef", type=float,
                        default=config.PPO_TRAINING["value_coef"])
    parser.add_argument("--entropy-coef", type=float,
                        default=config.PPO_TRAINING["entropy_coef"])
    parser.add_argument("--reward-scale", type=float,
                        default=config.PPO_TRAINING["reward_scale"])
    parser.add_argument("--max-grad-norm", type=float,
                        default=config.PPO_TRAINING["max_grad_norm"])
    parser.add_argument("--features-dim", type=int,
                        default=config.PPO_TRAINING["features_dim"])
    parser.add_argument("--log-interval", type=int,
                        default=config.PPO_TRAINING["log_interval"])
    parser.add_argument("--checkpoint-interval", type=int,
                        default=config.PPO_TRAINING["checkpoint_interval"])
    parser.add_argument("--keep-temp-images", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.timesteps < 1000 or args.timesteps % 1000 != 0:
        print(
            "Warning: PPO uses cumulative 1000-step milestones: "
            "1000, 2000, 3000, ...",
            flush=True,
        )

    random.seed(config.PPO_TRAINING["seed"])
    np.random.seed(config.PPO_TRAINING["seed"])
    torch.manual_seed(config.PPO_TRAINING["seed"])
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(config.PPO_TRAINING["seed"])

    save_dir = Path(args.save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = config.LOG_DIR / f"ppo_train_{stamp}.jsonl"

    settings = PPOSettings(
        learning_rate=args.learning_rate,
        gamma=args.gamma,
        gae_lambda=args.gae_lambda,
        clip_ratio=args.clip_ratio,
        value_coef=args.value_coef,
        entropy_coef=args.entropy_coef,
        reward_scale=args.reward_scale,
        epochs=args.epochs,
        batch_size=args.batch_size,
        rollout_steps=args.rollout_steps,
        max_grad_norm=args.max_grad_norm,
        features_dim=args.features_dim,
        total_timesteps=args.timesteps,
    )
    if args.backend == "retro":
        env = RetroMarioKartEnv()
    elif args.backend == "fixedmgba":
        env = FixedMGBAMarioKartEnv()
    else:
        env = MarioKartEnvironment()
    duration_count = len(env.ACTION_DURATIONS)
    prior = []
    for action in env.RACE_ACTIONS:
        group_weight = config.EXPLORATION_ACTION_WEIGHTS.get(action, 0.0)
        prior.extend([group_weight / duration_count] * duration_count)
    prior_total = sum(prior)
    action_prior = [weight / prior_total for weight in prior]
    agent = PPOAgent(
        n_actions=env.action_count,
        settings=settings,
        device=args.device,
        action_prior=action_prior,
    )
    checkpoint_extra = {
        "action_durations": list(env.ACTION_DURATIONS),
        "action_duration_formulas": {
            name: list(formula)
            for name, formula in env.ACTION_DURATION_FORMULAS.items()
        },
        "action_duration_multipliers": dict(env.ACTION_DURATION_MULTIPLIERS),
        "action_combinations": list(env.RACE_ACTIONS),
        "reward_config": {
            "logic_version": 4,
            "mode": config.REWARD_MODE,
            "reference_reward": dict(config.REFERENCE_REWARD),
            "signed_speed": True,
            "direction_gated_progress": True,
            "backwards_threshold": config.BACKWARDS_THRESHOLD,
            "weights": dict(config.REWARD_WEIGHTS),
        },
    }
    if args.resume:
        try:
            checkpoint = agent.load(args.resume)
        except (OSError, RuntimeError, ValueError) as error:
            env.close()
            print(f"Could not resume PPO checkpoint: {error}", flush=True)
            return 1
        print(f"Resumed PPO from {args.resume} at step {agent.steps_done}",
              flush=True)
        # Keep the checkpoint action metadata as a compatibility record when
        # available; it must still match the current environment.
        old_extra = checkpoint.get("extra", {})
        old_durations = old_extra.get("action_durations")
        if old_durations is not None and tuple(old_durations) != tuple(
                env.ACTION_DURATIONS):
            env.close()
            print("PPO checkpoint action durations do not match environment.",
                  flush=True)
            return 1
        old_formulas = old_extra.get("action_duration_formulas")
        expected_formulas = {
            name: list(formula)
            for name, formula in env.ACTION_DURATION_FORMULAS.items()
        }
        if (old_formulas is not None
                and dict(old_formulas) != expected_formulas):
            env.close()
            print("PPO checkpoint duration formulas do not match environment.",
                  flush=True)
            return 1
    elif args.bc_init:
        try:
            checkpoint = agent.load(args.bc_init, load_optimizer=False)
        except (OSError, RuntimeError, ValueError) as error:
            env.close()
            print(f"Could not initialize PPO from BC checkpoint: {error}",
                  flush=True)
            return 1
        old_extra = checkpoint.get("extra", {})
        old_durations = old_extra.get("action_durations")
        if old_durations is not None and tuple(old_durations) != tuple(
                env.ACTION_DURATIONS):
            env.close()
            print("BC checkpoint action durations do not match environment.",
                  flush=True)
            return 1
        old_formulas = old_extra.get("action_duration_formulas")
        expected_formulas = {
            name: list(formula)
            for name, formula in env.ACTION_DURATION_FORMULAS.items()
        }
        if (old_formulas is not None
                and dict(old_formulas) != expected_formulas):
            env.close()
            print("BC checkpoint duration formulas do not match environment.",
                  flush=True)
            return 1
        print(f"Initialized PPO actor from behavior cloning: {args.bc_init}",
              flush=True)

    print(f"PPO target total timesteps: {args.timesteps}", flush=True)
    print(
        f"PPO rollout={args.rollout_steps}, epochs={args.epochs}, "
        f"batch={args.batch_size}, device={resolve_device(args.device)}",
        flush=True,
    )
    print(f"PPO training log: {log_path}", flush=True)

    def write_event(event):
        event = dict(event)
        event["wall_time"] = time.time()
        with log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(event, ensure_ascii=False) + "\n")

    write_event({
        "type": "start",
        "args": vars(args),
        "device": str(resolve_device(args.device)),
        "n_actions": env.action_count,
        "observation_shape": list(agent.observation_shape),
    })

    episode = 0
    episode_reward = 0.0
    episode_steps = 0
    episode_components = {}
    action_counts = Counter()
    last_metrics_time = time.monotonic()
    last_metrics_step = agent.steps_done
    observation = env.reset()
    stop_requested = False

    def finish_episode(reason=None):
        nonlocal episode, episode_reward, episode_steps
        nonlocal episode_components, action_counts
        write_event({
            "type": "episode",
            "episode": episode,
            "step": agent.steps_done,
            "reward": episode_reward,
            "steps": episode_steps,
            "reason": reason,
            "components": dict(episode_components),
            "action_counts": dict(action_counts),
        })
        print(
            f"PPO episode={episode} reward={episode_reward:.3f} "
            f"steps={episode_steps} reason={reason}",
            flush=True,
        )
        episode += 1
        episode_reward = 0.0
        episode_steps = 0
        episode_components = {}
        action_counts = Counter()

    try:
        while agent.steps_done < args.timesteps:
            rollout_count = min(
                args.rollout_steps,
                args.timesteps - agent.steps_done,
            )
            for _ in range(rollout_count):
                allowed = env.available_action_indices()
                forced_action = (
                    env.FORCED_FIRST_ACTION_INDEX
                    if env.first_action_pending else None
                )
                action, log_prob, value, action_mask = agent.act(
                    observation,
                    allowed_actions=allowed,
                    forced_action=forced_action,
                )
                next_observation, reward, terminated, truncated, info = (
                    env.step(action)
                )
                actual_action = int(info["action_index"])
                # The environment may replace the first action with its
                # permanent accelerate launch. Keep the stored action aligned
                # with what was actually executed.
                if actual_action != action:
                    _, log_prob, value, action_mask = agent.act(
                        observation,
                        allowed_actions=allowed,
                        forced_action=actual_action,
                    )
                next_value = 0.0 if terminated else agent.value(next_observation)
                agent.store(
                    observation,
                    actual_action,
                    log_prob,
                    value,
                    float(reward) * args.reward_scale,
                    terminated,
                    next_value,
                    action_mask,
                )
                episode_reward += float(reward)
                episode_steps += 1
                action_counts[info["action"]] += 1
                for name, component in info.get("components", {}).items():
                    episode_components[name] = (
                        episode_components.get(name, 0.0) + float(component)
                    )

                state = info.get("telemetry", {})
                now = time.monotonic()
                elapsed = max(1e-9, now - last_metrics_time)
                loop_hz = (
                    (agent.steps_done - last_metrics_step) / elapsed
                    if elapsed >= 0.01 else None
                )
                if agent.steps_done % args.log_interval == 0:
                    write_event({
                        "type": "step",
                        "step": agent.steps_done,
                        "episode": episode,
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
                        "episode_return": episode_reward,
                        "value": value,
                        "log_prob": log_prob,
                        "speed": state.get("speed"),
                        "lap": state.get("lap"),
                        "cp": state.get("cp"),
                        "place": state.get("place"),
                        "hit": state.get("hit"),
                        "boosting": state.get("boosting"),
                        "loop_hz": loop_hz,
                        "done": bool(terminated or truncated),
                        "reason": info.get("reason"),
                    })
                    loop_text = "warming_up" if loop_hz is None else f"{loop_hz:.2f}"
                    print(
                        f"PPO step={agent.steps_done} episode={episode} "
                        f"action={info['action']} reward={reward:.3f} "
                        f"return={episode_reward:.3f} speed={state.get('speed')} "
                        f"lap={state.get('lap')} cp={state.get('cp')} "
                        f"loop_hz={loop_text}",
                        flush=True,
                    )
                last_metrics_time = now
                last_metrics_step = agent.steps_done

                if terminated or truncated:
                    finish_episode(info.get("reason"))
                    if args.episodes and episode >= args.episodes:
                        stop_requested = True
                        break
                    observation = env.reset()
                else:
                    observation = next_observation

            if stop_requested:
                break
            if len(agent.buffer) == 0:
                break
            agent.finish_rollout()
            update_metrics = agent.update()
            write_event({
                "type": "update",
                "step": agent.steps_done,
                "metrics": update_metrics,
            })
            print(
                f"PPO update step={agent.steps_done} "
                f"policy_loss={update_metrics.get('policy_loss', 0):.4f} "
                f"value_loss={update_metrics.get('value_loss', 0):.4f} "
                f"entropy={update_metrics.get('entropy', 0):.4f}",
                flush=True,
            )

            if (agent.steps_done % args.checkpoint_interval == 0):
                checkpoint_path = save_dir / "ppo_latest.pt"
                agent.save(checkpoint_path, extra=checkpoint_extra)
                print(f"Saved PPO checkpoint: {checkpoint_path}", flush=True)
    except KeyboardInterrupt:
        print("\nPPO training interrupted.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nPPO training failed: {error}", flush=True)
        return 1
    finally:
        if agent.steps_done:
            checkpoint_path = save_dir / "ppo_latest.pt"
            agent.save(checkpoint_path, extra=checkpoint_extra)
            print(f"Final PPO checkpoint: {checkpoint_path}", flush=True)
        env.close()
        if not args.keep_temp_images:
            removed = clear_temp_screenshots()
            print(f"Removed {len(removed)} temporary screenshot file(s).",
                  flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
