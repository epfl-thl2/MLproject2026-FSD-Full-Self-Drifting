"""Train a DQN agent on the mGBA Mario Kart environment.

Start mGBA, enter a race, run this script, then load state_reader.lua when the
listening message appears.

    python train.py --timesteps 1000 --checkpoint-interval 500
    python train.py --resume ... --timesteps 2000
"""

import argparse
import json
import random
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

import config
import curriculum
from agent import DQN_CHECKPOINT_VERSION, DQNAgent, DQNSettings
from enviroment import MarioKartEnvironment
from fixed_mgba_env import FixedMGBAMarioKartEnv
from observation import clear_temp_screenshots
from retro_env import RetroMarioKartEnv


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timesteps", type=int,
                        default=config.TRAINING["total_timesteps"],
                        help="Cumulative target: 1000, 2000, 3000, ...")
    parser.add_argument("--episodes", type=int, default=0,
                        help="Stop after this many episodes; 0 means no limit")
    parser.add_argument("--device", default=config.TRAINING["device"])
    parser.add_argument("--backend", choices=("fixedmgba", "retro", "mgba"),
                        default="fixedmgba")
    parser.add_argument("--target-cp", type=int, default=None,
                        help="Initial target; resume restores checkpoint target")
    parser.add_argument("--resume", default=None)
    parser.add_argument("--save-dir", default=str(config.CHECKPOINT_DIR))
    parser.add_argument("--log-interval", type=int,
                        default=config.TRAINING["log_interval"])
    parser.add_argument("--checkpoint-interval", type=int,
                        default=config.TRAINING["checkpoint_interval"])
    parser.add_argument("--learning-rate", type=float,
                        default=config.TRAINING["learning_rate"])
    parser.add_argument("--gamma", type=float,
                        default=config.TRAINING["gamma"])
    parser.add_argument("--batch-size", type=int,
                        default=config.TRAINING["batch_size"])
    parser.add_argument("--buffer-size", type=int,
                        default=config.TRAINING["buffer_size"])
    parser.add_argument("--learning-starts", type=int,
                        default=config.TRAINING["learning_starts"])
    parser.add_argument("--train-freq", type=int,
                        default=config.TRAINING["train_freq"])
    parser.add_argument("--target-update", type=int,
                        default=config.TRAINING["target_update_interval"])
    parser.add_argument("--exploration-fraction", type=float,
                        default=config.TRAINING["exploration_fraction"])
    parser.add_argument("--epsilon-final", type=float,
                        default=config.TRAINING["exploration_final_eps"])
    parser.add_argument("--epsilon-start", type=float, default=None,
                        help="Defaults to 1.0 fresh or 0.6 on resume")
    parser.add_argument("--features-dim", type=int,
                        default=config.TRAINING["features_dim"])
    parser.add_argument("--keep-temp-images", action="store_true",
                        help="Keep intermediate mGBA PNG screenshots")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.timesteps < 1000 or args.timesteps % 1000 != 0:
        print(
            "Warning: training uses cumulative 1000-step milestones: "
            "1000, 2000, 3000, ...",
            flush=True,
        )
    random.seed(config.TRAINING["seed"])
    np.random.seed(config.TRAINING["seed"])
    torch.manual_seed(config.TRAINING["seed"])
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(config.TRAINING["seed"])

    save_dir = Path(args.save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = config.LOG_DIR / f"train_{stamp}.jsonl"

    epsilon_start = (
        args.epsilon_start
        if args.epsilon_start is not None
        else (
            config.TRAINING["epsilon_start_resume"]
            if args.resume else config.TRAINING["epsilon_start_first"]
        )
    )
    settings = DQNSettings(
        learning_rate=args.learning_rate,
        gamma=args.gamma,
        batch_size=args.batch_size,
        buffer_size=args.buffer_size,
        learning_starts=args.learning_starts,
        train_freq=args.train_freq,
        target_update_interval=args.target_update,
        exploration_fraction=args.exploration_fraction,
        exploration_final_eps=args.epsilon_final,
        epsilon_start=epsilon_start,
        features_dim=args.features_dim,
        total_timesteps=args.timesteps,
    )
    initial_target = (
        config.CURRICULUM_TARGET_CP
        if args.target_cp is None else args.target_cp
    )
    if args.backend == "retro":
        env = RetroMarioKartEnv(target_cp=initial_target)
    elif args.backend == "fixedmgba":
        env = FixedMGBAMarioKartEnv(target_cp=initial_target)
    else:
        env = MarioKartEnvironment(target_cp=initial_target)
    agent = DQNAgent(
        n_actions=env.action_count,
        settings=settings,
        device=args.device,
    )
    best_episode_reward = float("-inf")
    reward_config = {
        "logic_version": 4,
        "mode": config.REWARD_MODE,
        "reference_reward": dict(config.REFERENCE_REWARD),
        "signed_speed": True,
        "wall_any_speed": True,
        "direction_gated_progress": True,
        "prestart_action_mask": getattr(
            env, "prestart_action_mask", True
        ),
        "target_cp": initial_target,
        "action_history_size": agent.online.action_history_size,
        "weights": dict(config.REWARD_WEIGHTS),
        "speed_non_heading_penalty": config.SPEED_NON_HEADING_PENALTY,
        "backwards_threshold": config.BACKWARDS_THRESHOLD,
    }
    if args.resume:
        try:
            resumed = agent.load(args.resume)
        except RuntimeError as error:
            env.close()
            print(f"Could not resume checkpoint: {error}", flush=True)
            return 1
        best_episode_reward = float(
            resumed.get("extra", {}).get("best_episode_reward", float("-inf"))
        )
        resumed_reward_config = resumed.get("extra", {}).get("reward_config")
        if resumed_reward_config != reward_config:
            best_episode_reward = float("-inf")
            print(
                "Reward configuration changed; best episode metric was reset.",
                flush=True,
            )
        resumed_durations = resumed.get("extra", {}).get("action_durations")
        if resumed_durations is None:
            env.close()
            print(
                "Checkpoint has no action-duration metadata; "
                "train a new checkpoint with the current action space.",
                flush=True,
            )
            return 1
        if tuple(resumed_durations) != tuple(env.ACTION_DURATIONS):
            env.close()
            print(
                f"Checkpoint action durations {resumed_durations} do not match "
                f"environment durations {env.ACTION_DURATIONS}.",
                flush=True,
            )
            return 1
        resumed_formulas = resumed.get("extra", {}).get(
            "action_duration_formulas"
        )
        expected_formulas = {
            name: list(formula)
            for name, formula in env.ACTION_DURATION_FORMULAS.items()
        }
        if (resumed_formulas is not None
                and dict(resumed_formulas) != expected_formulas):
            env.close()
            print(
                "Checkpoint duration formulas do not match the environment.",
                flush=True,
            )
            return 1
        resumed_multipliers = resumed.get("extra", {}).get(
            "action_duration_multipliers"
        )
        if (resumed_multipliers is None
                or dict(resumed_multipliers) != dict(env.ACTION_DURATION_MULTIPLIERS)):
            env.close()
            print(
                "Checkpoint duration multipliers do not match the environment.",
                flush=True,
            )
            return 1
        resumed_combinations = resumed.get("extra", {}).get(
            "action_combinations"
        )
        if (resumed_combinations is None
                or tuple(resumed_combinations) != tuple(env.RACE_ACTIONS)):
            env.close()
            print(
                "Checkpoint action combinations do not match the environment.",
                flush=True,
            )
            return 1
        resumed_fixed = resumed.get("extra", {}).get(
            "fixed_action_durations"
        )
        if (
            resumed_fixed is not None
            and dict(resumed_fixed) != dict(config.FIXED_ACTION_DURATIONS)
        ):
            env.close()
            print(
                "Checkpoint fixed action durations do not match the environment.",
                flush=True,
            )
            return 1
        checkpoint_version = int(
            resumed.get("checkpoint_version", 0)
        )
        if (
            checkpoint_version >= DQN_CHECKPOINT_VERSION
            and int(resumed.get("action_history_size", -1))
            != agent.online.action_history_size
        ):
            env.close()
            print(
                "Checkpoint action-history size does not match the environment.",
                flush=True,
            )
            return 1
        print(f"Resumed from {args.resume} at step {agent.steps_done}", flush=True)
        print("Replay buffer starts empty on resume; it will refill from new transitions.",
              flush=True)
        remaining = max(1, args.timesteps - agent.steps_done)
        agent.reset_epsilon(epsilon_start, remaining)
        resumed_target = resumed.get("extra", {}).get("target_progress")
        if resumed_target is not None:
            env.target_progress = int(resumed_target)
            env.target_cp = int(resumed_target)
            print(
                f"Restored curriculum target: {resumed_target}",
                flush=True,
            )
    print(f"Target total timesteps: {args.timesteps}", flush=True)
    print(
        f"Epsilon: start={agent.epsilon_start:.2f}, "
        f"final={settings.exploration_final_eps:.2f}, "
        f"horizon={agent.epsilon_horizon} steps",
        flush=True,
    )

    def write_event(event):
        event = dict(event)
        event["wall_time"] = time.time()
        with log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(event, ensure_ascii=False) + "\n")

    write_event({
        "type": "start",
        "args": vars(args),
        "device": str(agent.device),
        "n_actions": env.action_count,
    })
    print(f"Training log: {log_path}", flush=True)
    print(f"Device: {agent.device}", flush=True)
    print(f"Actions: {env.action_count}", flush=True)

    duration_count = len(env.ACTION_DURATIONS)

    def exploration_action_weights():
        allowed = set(env.racing_action_indices())
        weights = {}
        for combination, action in enumerate(env.RACE_ACTIONS):
            if action not in config.ENABLED_ACTIONS:
                continue
            group_indices = [
                combination * duration_count + offset
                for offset in range(duration_count)
                if combination * duration_count + offset in allowed
            ]
            if not group_indices:
                continue
            weight = config.EXPLORATION_ACTION_WEIGHTS[action]
            for action_index in group_indices:
                weights[action_index] = weight / len(group_indices)
        total = sum(weights.values())
        return {
            action: weight / total
            for action, weight in weights.items()
        }

    action_weights = exploration_action_weights()

    def checkpoint_extra(episode_index, reward):
        extra = {
            "episode": episode_index,
            "episode_reward": reward,
            "best_episode_reward": best_episode_reward,
            "timesteps": args.timesteps,
            "action_durations": list(env.ACTION_DURATIONS),
            "fixed_action_durations": dict(config.FIXED_ACTION_DURATIONS),
            "action_duration_formulas": {
                name: list(formula)
                for name, formula in env.ACTION_DURATION_FORMULAS.items()
            },
            "action_duration_multipliers": dict(
                env.ACTION_DURATION_MULTIPLIERS
            ),
            "action_combinations": list(env.RACE_ACTIONS),
            "action_duration_rule_version": (
                config.ACTION_DURATION_RULE_VERSION
            ),
            "post_turn_accel_seconds": config.POST_TURN_ACCEL_SECONDS,
            "reward_config": reward_config,
        }
        extra.update(curriculum.to_extra(curriculum_state))
        return extra

    episode = 0
    episode_reward = 0.0
    episode_steps = 0
    episode_component_totals = {}
    episode_max_progress = None
    curriculum_state = curriculum.initial_state()
    if args.resume:
        # The DQN checkpoint must restore the phase and streaks, not only the
        # numeric target, or a full-race run would resume mid-curriculum.
        curriculum_state = curriculum.restore(
            resumed.get("extra", {}), config.CURRICULUM_TARGET_CP
        )
    curriculum.apply_to_env(curriculum_state, env)
    print(
        f"DQN curriculum phase={curriculum_state['phase']} "
        f"target={curriculum_state['target']} "
        f"floor={curriculum_state['floor']} "
        f"successes={curriculum_state['successes']} "
        f"failures={curriculum_state['failures']}",
        flush=True,
    )
    last_loss = None
    updates_done = 0
    last_metrics_time = None
    last_metrics_step = agent.steps_done
    try:
        observation = env.reset()
        agent.reset_history()
        last_metrics_time = time.monotonic()
        while agent.steps_done < args.timesteps:
            step = agent.steps_done
            action = agent.select_action(
                observation,
                allowed_actions=env.available_action_indices(),
                action_weights=action_weights,
            )
            decision_history = agent.last_action_history.copy()
            next_observation, reward, terminated, truncated, info = env.step(action)
            done = bool(terminated or truncated)
            # Replay stores "do not bootstrap". That is not the same as "episode
            # ended": a time or stuck limit still has a usable future value,
            # while a real termination or an external reset does not.
            bootstrap = not terminated
            if truncated and info.get("reason") == (
                    "external_reset_or_track_change"):
                bootstrap = False
            executed_action = int(info["action_index"])
            if executed_action != action:
                raise RuntimeError(
                    "Environment executed a different action than DQN "
                    f"selected: selected={action}, actual={executed_action}"
                )
            agent.commit_action(executed_action)
            next_action_mask = agent.decision_mask(
                env.available_action_indices()
            )
            next_action_history = agent.last_action_history.copy()
            agent.observe(
                observation,
                decision_history,
                executed_action,
                reward,
                next_observation,
                next_action_history,
                next_action_mask,
                not bootstrap,
            )
            loss = agent.train_step()
            if loss is not None:
                last_loss = loss
                updates_done += 1

            episode_reward += float(reward)
            episode_steps += 1
            for name, value in info.get("components", {}).items():
                episode_component_totals[name] = (
                    episode_component_totals.get(name, 0.0) + float(value)
                )
            state = info.get("telemetry", {})
            progress = info.get("progress")
            if progress is not None:
                episode_max_progress = (
                    progress if episode_max_progress is None
                    else max(episode_max_progress, progress)
                )
            if step % args.log_interval == 0:
                now = time.monotonic()
                elapsed = max(1e-9, now - last_metrics_time)
                loop_hz = (
                    (agent.steps_done - last_metrics_step) / elapsed
                    if elapsed >= 0.01 else None
                )
                loop_hz_text = f"{loop_hz:.2f}" if loop_hz is not None else "warming_up"
                last_metrics_time = now
                last_metrics_step = agent.steps_done
                write_event({
                    "type": "step",
                    "step": agent.steps_done,
                    "episode": episode,
                    "action": info["action"],
                    "action_index": info["action_index"],
                    "requested_action_index": info.get("requested_action_index"),
                    "forced_action": info.get("forced_action", False),
                    "prestart": info.get("prestart"),
                    "prestart_action_mask": info.get("prestart_action_mask"),
                    "direction_forward": info.get("direction_forward"),
                    "no_progress_seconds": info.get("no_progress_seconds"),
                    "duration": info["duration"],
                    "duration_level": info.get("duration_level"),
                    "reward": float(reward),
                    "episode_return": episode_reward,
                    "episode_components": dict(episode_component_totals),
                    "epsilon": agent.epsilon(),
                    "loss": last_loss,
                    "grad_updates": updates_done,
                    "replay_size": agent.replay.size,
                    "speed": state.get("speed"),
                    "lap": state.get("lap"),
                    "cp": state.get("cp"),
                    "place": state.get("place"),
                    "coins": state.get("coins"),
                    "hit": state.get("hit"),
                    "boosting": state.get("boosting"),
                    "loop_hz": loop_hz,
                    "done": done,
                    "reason": info.get("reason"),
                })
                print(
                    f"step={agent.steps_done} episode={episode} "
                    f"action={info['action']} duration={info['duration']} "
                    f"reward={reward:.3f} epsilon={agent.epsilon():.3f} "
                    f"return={episode_reward:.3f} "
                    f"loss={last_loss} speed={state.get('speed')} "
                    f"lap={state.get('lap')} cp={state.get('cp')} "
                    f"loop_hz={loop_hz_text} done={done} "
                    f"reason={info.get('reason')}",
                    flush=True,
                )

            if done:
                finished_max_progress = episode_max_progress
                target_reached = bool(info.get("target_reached"))
                write_event({
                    "type": "episode",
                    "step": agent.steps_done,
                    "episode": episode,
                    "reward": episode_reward,
                    "steps": episode_steps,
                    "components": dict(episode_component_totals),
                    "max_progress": finished_max_progress,
                    "target_reached": target_reached,
                    "terminated": bool(terminated),
                    "truncated": bool(truncated),
                    "reason": info.get("reason"),
                    "lap": state.get("lap"),
                    "cp": state.get("cp"),
                    "place": state.get("place"),
                    "coins": state.get("coins"),
                })
                print(
                    f"episode={episode} reward={episode_reward:.3f} "
                    f"steps={episode_steps} terminated={terminated} "
                    f"truncated={truncated} "
                    f"max_progress={finished_max_progress}",
                    flush=True,
                )
                if config.CURRICULUM_AUTO_ADVANCE:
                    success = curriculum.is_success(
                        curriculum_state,
                        terminated,
                        truncated,
                        info.get("reason"),
                        target_reached,
                    )
                    curriculum_state, event = curriculum.record(
                        curriculum_state, success
                    )
                    curriculum.apply_to_env(curriculum_state, env)
                    write_event({
                        "type": "curriculum",
                        "step": agent.steps_done,
                        "episode": episode,
                        "episode_success": success,
                        "reason": info.get("reason"),
                        "max_progress": finished_max_progress,
                        "event": event,
                        "phase": curriculum_state["phase"],
                        "target": curriculum_state["target"],
                        "successes": curriculum_state["successes"],
                        "failures": curriculum_state["failures"],
                    })
                    print(
                        f"DQN curriculum phase={curriculum_state['phase']} "
                        f"target={curriculum_state['target']} "
                        f"success={success} event={event['type']}",
                        flush=True,
                    )
                    if event["type"] in (
                        "advance", "rollback", "full_race_streak"
                    ):
                        # Samples recorded under the old stage treat reaching
                        # the previous gate as terminal.
                        agent.replay.clear()
                        agent.save(
                            save_dir / "dqn_latest.pt",
                            extra=checkpoint_extra(episode, episode_reward),
                        )
                if episode_reward > best_episode_reward:
                    best_episode_reward = episode_reward
                    best_path = save_dir / "dqn_best.pt"
                    agent.save(
                        best_path,
                        extra=checkpoint_extra(episode, episode_reward),
                    )
                    print(f"Saved best checkpoint: {best_path}", flush=True)
                episode += 1
                if args.episodes and episode >= args.episodes:
                    break
                episode_reward = 0.0
                episode_steps = 0
                episode_component_totals = {}
                episode_max_progress = None
                observation = env.reset()
                agent.reset_history()
            else:
                observation = next_observation

            if step and step % args.checkpoint_interval == 0:
                checkpoint = save_dir / "dqn_latest.pt"
                agent.save(
                    checkpoint,
                    extra=checkpoint_extra(episode, episode_reward),
                )
                print(f"Saved checkpoint: {checkpoint}", flush=True)
    except KeyboardInterrupt:
        print("\nTraining interrupted.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nTraining failed: {error}", flush=True)
        return 1
    finally:
        if agent.steps_done:
            checkpoint = save_dir / "dqn_latest.pt"
            agent.save(
                checkpoint,
                extra=checkpoint_extra(episode, episode_reward),
            )
            print(f"Final checkpoint: {checkpoint}", flush=True)
        env.close()
        if not args.keep_temp_images:
            removed = clear_temp_screenshots()
            print(f"Removed {len(removed)} temporary screenshot file(s).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
