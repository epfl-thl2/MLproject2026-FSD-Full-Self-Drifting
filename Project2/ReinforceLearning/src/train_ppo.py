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
import curriculum
from enviroment import MarioKartEnvironment
from fixed_mgba_env import FixedMGBAMarioKartEnv
from observation import clear_temp_screenshots
from ppo_agent import (
    PPO_CHECKPOINT_VERSION,
    PPOAgent,
    PPOSettings,
    resolve_device,
)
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
    parser.add_argument("--target-cp", type=int,
                        default=config.CURRICULUM_TARGET_CP,
                        help="End episode successfully when lap 0 reaches this cp")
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


def policy_reset_required(args, checkpoint=None):
    """Return whether the actor must be reset to the configured action prior.

    A behavior-cloning hand-off already carries a learned action head. The old
    check reset it whenever ``--resume`` was absent, which silently discarded
    the teacher before the first gradient step.
    """
    if getattr(args, "bc_init", None):
        return False
    if not getattr(args, "resume", None):
        return True
    if checkpoint is None:
        return True
    return bool(
        checkpoint.get("checkpoint_version", 0) < PPO_CHECKPOINT_VERSION
        or checkpoint.get("history_input_upgraded", False)
    )


def restore_curriculum(extra, default_floor):
    """Compatibility wrapper around :func:`curriculum.restore`."""
    return curriculum.restore(extra, default_target=default_floor)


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
        env = RetroMarioKartEnv(target_cp=args.target_cp)
    elif args.backend == "fixedmgba":
        env = FixedMGBAMarioKartEnv(target_cp=args.target_cp)
    else:
        env = MarioKartEnvironment(target_cp=args.target_cp)
    duration_count = len(env.ACTION_DURATIONS)
    allowed_action_indices = set(env.racing_action_indices())
    action_prior = [0.0] * env.action_count
    for combination, action in enumerate(env.RACE_ACTIONS):
        if action not in config.ENABLED_ACTIONS:
            continue
        group_weight = config.EXPLORATION_ACTION_WEIGHTS.get(action, 0.0)
        group_indices = [
            combination * duration_count + offset
            for offset in range(duration_count)
            if combination * duration_count + offset in allowed_action_indices
        ]
        if not group_indices:
            continue
        for action_index in group_indices:
            action_prior[action_index] = group_weight / len(group_indices)
    prior_total = sum(action_prior)
    behavior_action_prior = [
        weight / prior_total for weight in action_prior
    ]
    valid_prior_actions = sum(
        weight > 0 for weight in behavior_action_prior
    )
    uniform_prior = 1.0 / valid_prior_actions
    # The prior is applied before the first rollout, which uses the start of
    # the annealing schedule, so de-mix with that value.
    mix = config.POLICY_EXPLORATION_MIX_START
    action_prior = [
        max(0.0, (weight - mix * uniform_prior) / (1.0 - mix))
        if weight > 0 else 0.0
        for weight in behavior_action_prior
    ]
    policy_prior_total = sum(action_prior)
    action_prior = [
        weight / policy_prior_total for weight in action_prior
    ]
    # Label by action name only. The executed duration is context dependent
    # (0.2 s after a turn, 0.8 s otherwise), so baking a duration into the
    # probability log would mislabel every post-turn throttle.
    action_labels = {}
    for action_index in range(env.action_count):
        action_labels[action_index] = env.RACE_ACTIONS[
            action_index // duration_count
        ]
    agent = PPOAgent(
        n_actions=env.action_count,
        settings=settings,
        device=args.device,
        action_prior=action_prior,
    )
    checkpoint = None
    checkpoint_extra = {
        "action_durations": list(env.ACTION_DURATIONS),
        "action_duration_formulas": {
            name: list(formula)
            for name, formula in env.ACTION_DURATION_FORMULAS.items()
        },
        "action_duration_multipliers": dict(env.ACTION_DURATION_MULTIPLIERS),
        "fixed_action_durations": dict(config.FIXED_ACTION_DURATIONS),
        "action_combinations": list(env.RACE_ACTIONS),
        "action_prior": list(action_prior),
        "action_history_size": agent.network.action_history_size,
        "action_duration_rule_version": config.ACTION_DURATION_RULE_VERSION,
        "post_turn_accel_seconds": config.POST_TURN_ACCEL_SECONDS,
        "observation_feature_dim": config.OBSERVATION_FEATURE_DIM,
        "observation_feature_names": list(config.OBSERVATION_FEATURE_NAMES),
        "target_cp": args.target_cp,
        "behavior_action_prior": list(behavior_action_prior),
        "policy_exploration_mix": config.POLICY_EXPLORATION_MIX,
        "exploration_mix_start": config.POLICY_EXPLORATION_MIX_START,
        "exploration_mix_end": config.POLICY_EXPLORATION_MIX_END,
        "exploration_mix_anneal_steps": config.POLICY_EXPLORATION_ANNEAL_STEPS,
        "max_action_probability": config.MAX_ACTION_PROBABILITY,
        "min_action_probability": config.MIN_ACTION_PROBABILITY,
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

    def validate_action_metadata(checkpoint, label):
        extra = checkpoint.get("extra", {})
        checkpoint_version = checkpoint.get("checkpoint_version", 0)
        old_fixed = extra.get("fixed_action_durations")
        if (
            old_fixed is not None
            and dict(old_fixed) != dict(config.FIXED_ACTION_DURATIONS)
        ):
            raise ValueError(
                f"{label} fixed action durations do not match environment."
            )
        # The duration rule now depends on the previous executed action, so a
        # checkpoint trained under the old rule cannot be resumed as current.
        old_rule = extra.get("action_duration_rule_version")
        if (
            checkpoint_version >= PPO_CHECKPOINT_VERSION
            and old_rule is not None
            and int(old_rule) != config.ACTION_DURATION_RULE_VERSION
        ):
            raise ValueError(
                f"{label} was trained with action-duration rule "
                f"{int(old_rule)}; this run uses rule "
                f"{config.ACTION_DURATION_RULE_VERSION} "
                f"(post-turn accelerate {config.POST_TURN_ACCEL_SECONDS}s). "
                "Start a new run or keep the old one as a labelled baseline."
            )
        # The scalar observation vector changes the first linear layer's input
        # width, so a checkpoint trained without it cannot be resumed.
        old_features = extra.get("observation_feature_dim")
        if (
            checkpoint_version >= PPO_CHECKPOINT_VERSION
            and old_features is not None
            and int(old_features) != config.OBSERVATION_FEATURE_DIM
        ):
            raise ValueError(
                f"{label} was trained with {int(old_features)} scalar "
                f"observation inputs; this run uses "
                f"{config.OBSERVATION_FEATURE_DIM}. Start a new run."
            )
        old_mix = extra.get("policy_exploration_mix")
        if checkpoint_version >= 14 and old_mix is not None and float(
                old_mix) != config.POLICY_EXPLORATION_MIX:
            print(
                f"Note: {label} was trained with exploration mix "
                f"{float(old_mix):.3f}; this run uses "
                f"{config.POLICY_EXPLORATION_MIX_START:.3f} -> "
                f"{config.POLICY_EXPLORATION_MIX_END:.3f}.",
                flush=True,
            )
    if args.resume:
        try:
            checkpoint = agent.load(args.resume)
            validate_action_metadata(checkpoint, "PPO checkpoint")
        except (OSError, RuntimeError, ValueError) as error:
            env.close()
            print(f"Could not resume PPO checkpoint: {error}", flush=True)
            return 1
        print(f"Resumed PPO from {args.resume} at step {agent.steps_done}",
              flush=True)
        if checkpoint.get("history_input_upgraded"):
            print(
                "Upgraded legacy checkpoint with previous-action inputs; "
                "new history weights start at zero.",
                flush=True,
            )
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
        if (checkpoint.get("checkpoint_version", 0)
                >= PPO_CHECKPOINT_VERSION
                and old_formulas is not None
                and dict(old_formulas) != expected_formulas):
            env.close()
            print("PPO checkpoint duration formulas do not match environment.",
                  flush=True)
            return 1
    elif args.bc_init:
        try:
            checkpoint = agent.load(args.bc_init, load_optimizer=False)
            validate_action_metadata(checkpoint, "BC checkpoint")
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
        if (checkpoint.get("checkpoint_version", 0)
                >= PPO_CHECKPOINT_VERSION
                and old_formulas is not None
                and dict(old_formulas) != expected_formulas):
            env.close()
            print("BC checkpoint duration formulas do not match environment.",
                  flush=True)
            return 1
        print(f"Initialized PPO actor from behavior cloning: {args.bc_init}",
              flush=True)
        if checkpoint.get("history_input_upgraded"):
            print(
                "Upgraded BC checkpoint with previous-action inputs; "
                "new history weights start at zero.",
                flush=True,
            )

    if policy_reset_required(args, checkpoint):
        agent.apply_action_prior(action_prior)
        print(
            "Initialized actor probabilities to "
            f"{dict(config.EXPLORATION_ACTION_WEIGHTS)}",
            flush=True,
        )
    elif args.bc_init:
        print(
            "Kept the behavior-cloning action head; the configured action "
            "prior was not applied.",
            flush=True,
        )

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
        "action_history_size": agent.network.action_history_size,
        "action_prior": list(action_prior),
        "target_cp": args.target_cp,
    })

    episode = 0
    episode_reward = 0.0
    episode_steps = 0
    episode_components = {}
    episode_max_progress = None
    action_counts = Counter()
    last_metrics_time = time.monotonic()
    last_metrics_step = agent.steps_done
    last_checkpoint_step = agent.steps_done
    curriculum_state = curriculum.initial_state(int(args.target_cp))

    def sync_curriculum_extra():
        """Copy the live curriculum state into the checkpoint metadata."""
        checkpoint_extra.update(curriculum.to_extra(curriculum_state))

    def save_checkpoint(path):
        sync_curriculum_extra()
        agent.save(path, extra=checkpoint_extra)

    if args.resume and checkpoint:
        # The curriculum belongs to the checkpoint, not the command line.
        curriculum_state = curriculum.restore(
            checkpoint.get("extra", {}), int(args.target_cp)
        )
    curriculum.apply_to_env(curriculum_state, env)
    print(
        f"Curriculum phase={curriculum_state['phase']} "
        f"target={curriculum_state['target']} "
        f"floor={curriculum_state['floor']} "
        f"successes={curriculum_state['successes']} "
        f"failures={curriculum_state['failures']}",
        flush=True,
    )
    stop_requested = False
    episode_free_decisions = 0
    episode_free_accel_top = 0
    episode_reached_cp4 = False
    episode_first_cp4_step = None

    def finish_episode(reason=None):
        nonlocal episode, episode_reward, episode_steps
        nonlocal episode_components, episode_max_progress, action_counts
        nonlocal episode_free_decisions, episode_free_accel_top
        nonlocal episode_reached_cp4, episode_first_cp4_step
        accel_top_ratio = (
            episode_free_accel_top / episode_free_decisions
            if episode_free_decisions else None
        )
        write_event({
            "type": "episode",
            "episode": episode,
            "step": agent.steps_done,
            "reward": episode_reward,
            "steps": episode_steps,
            "reason": reason,
            "components": dict(episode_components),
            "max_progress": episode_max_progress,
            "action_counts": dict(action_counts),
            # Choices that were neither forced nor single-option, and how often
            # the model's own top action there was a plain accelerate. This is
            # the number that exposes a policy that only ever accelerates.
            "free_decisions": episode_free_decisions,
            "free_accel_top": episode_free_accel_top,
            "free_accel_top_ratio": accel_top_ratio,
            "reached_cp4": episode_reached_cp4,
            "first_cp4_step": episode_first_cp4_step,
        })
        print(
            f"PPO episode={episode} reward={episode_reward:.3f} "
            f"steps={episode_steps} reason={reason} "
            f"free_accel_top={episode_free_accel_top}/"
            f"{episode_free_decisions}",
            flush=True,
        )
        episode += 1
        episode_reward = 0.0
        episode_steps = 0
        episode_components = {}
        episode_max_progress = None
        action_counts = Counter()
        episode_free_decisions = 0
        episode_free_accel_top = 0
        episode_reached_cp4 = False
        episode_first_cp4_step = None

    try:
        observation = env.reset()
        features = env.last_features
        agent.reset_history()
        while agent.steps_done < args.timesteps:
            # Freeze the exploration mixture for the whole rollout so sampling
            # and the following update use identical probabilities.
            agent.set_exploration_mix(config.exploration_mix(agent.steps_done))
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
                    features=features,
                )
                next_observation, reward, terminated, truncated, info = (
                    env.step(action)
                )
                next_features = info["features"]
                actual_action = int(info["action_index"])
                if actual_action != action:
                    raise RuntimeError(
                        "Environment executed a different action than the "
                        f"policy selected: selected={action}, actual={actual_action}"
                    )
                # A true termination has no future value. A time or stuck limit
                # is an external cut and still bootstraps from the last frame.
                # An externally detected reset is not a continuation either.
                bootstrap = not terminated
                if truncated and info.get("reason") == (
                        "external_reset_or_track_change"):
                    bootstrap = False
                next_value = (
                    agent.value(next_observation, next_features)
                    if bootstrap else 0.0
                )
                agent.store(
                    observation,
                    actual_action,
                    log_prob,
                    value,
                    float(reward) * args.reward_scale,
                    not bootstrap,
                    next_value,
                    action_mask,
                    episode_end=bool(terminated or truncated),
                    features=features,
                )
                episode_reward += float(reward)
                episode_steps += 1
                action_counts[info["action"]] += 1
                for name, component in info.get("components", {}).items():
                    episode_components[name] = (
                        episode_components.get(name, 0.0) + float(component)
                    )

                state = info.get("telemetry", {})
                progress = info.get("progress")
                if progress is not None:
                    episode_max_progress = (
                        progress if episode_max_progress is None
                        else max(episode_max_progress, progress)
                    )
                    if (
                        progress >= config.CURRICULUM_TARGET_CP
                        and not episode_reached_cp4
                    ):
                        episode_reached_cp4 = True
                        episode_first_cp4_step = agent.steps_done
                now = time.monotonic()
                elapsed = max(1e-9, now - last_metrics_time)
                loop_hz = (
                    (agent.steps_done - last_metrics_step) / elapsed
                    if elapsed >= 0.01 else None
                )
                if agent.steps_done % args.log_interval == 0:
                    allowed_indices = np.flatnonzero(action_mask)
                    model_top_index = int(
                        allowed_indices[
                            int(np.argmax(
                                agent.last_model_probabilities[allowed_indices]
                            ))
                        ]
                    )
                    model_top_action = action_labels[model_top_index]
                    forced = bool(info.get("forced_action", False))
                    # A decision is "free" when it was not forced and more than
                    # one action was legal. Only those can show a real choice.
                    free_decision = (not forced) and len(allowed_indices) > 1
                    if free_decision:
                        episode_free_decisions += 1
                        if model_top_action == "accelerate":
                            episode_free_accel_top += 1
                    model_probabilities = {
                        action_labels[action_index]: round(
                            float(agent.last_model_probabilities[action_index]),
                            6,
                        )
                        for action_index in allowed_indices
                    }
                    behavior_probabilities = {
                        action_labels[action_index]: round(
                            float(agent.last_action_probabilities[action_index]),
                            6,
                        )
                        for action_index in allowed_indices
                    }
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
                        # Raw heading flag and the consecutive wrong-way count.
                        # Logged from info so the value the reward actually saw is
                        # the one recorded, not a re-read of telemetry.
                        "isGoingBackwards": info.get("isGoingBackwards"),
                        "backwards_streak": info.get("backwards_streak"),
                        "race_state": state.get("race_state"),
                        "fallback_truncation": info.get(
                            "fallback_truncation", False
                        ),
                        # Every reward component, including on a terminal step,
                        # so the sum can be checked against ``reward``.
                        "components": dict(info.get("components", {})),
                        "legal_actions": [int(i) for i in allowed_indices],
                        "free_decision": free_decision,
                        "model_top_action": model_top_action,
                        "no_progress_seconds": info.get(
                            "no_progress_seconds"
                        ),
                        "duration": info.get("duration"),
                        "requested_frames": info.get("requested_frames"),
                        "frames_executed": info.get("frames_executed"),
                        "previous_action": info.get("previous_action"),
                        "duration_level": info.get("duration_level"),
                        "reward": float(reward),
                        "episode_return": episode_reward,
                        "value": value,
                        "log_prob": log_prob,
                        "model_action_probabilities": model_probabilities,
                        "action_probabilities": behavior_probabilities,
                        "policy_exploration_mix": agent.exploration_mix,
                        "speed": state.get("speed"),
                        "clean_step": info.get("clean_step"),
                        "lap": state.get("lap"),
                        "cp": state.get("cp"),
                        "progress": progress,
                        "frame_start": info.get("frame_start"),
                        "frame_end": info.get("frame_end"),
                        "curriculum_reward": info.get(
                            "curriculum_reward", 0.0
                        ),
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
                    finished_max_progress = episode_max_progress
                    reason = info.get("reason")
                    target_reached = bool(info.get("target_reached"))
                    finish_episode(reason)
                    if config.CURRICULUM_AUTO_ADVANCE:
                        success = curriculum.is_success(
                            curriculum_state,
                            terminated,
                            truncated,
                            reason,
                            target_reached,
                        )
                        curriculum_state, event = curriculum.record(
                            curriculum_state, success
                        )
                        curriculum.apply_to_env(curriculum_state, env)
                        write_event({
                            "type": "curriculum",
                            "step": agent.steps_done,
                            "episode_success": success,
                            "reason": reason,
                            "max_progress": finished_max_progress,
                            "event": event,
                            "phase": curriculum_state["phase"],
                            "target": curriculum_state["target"],
                            "successes": curriculum_state["successes"],
                            "failures": curriculum_state["failures"],
                        })
                        print(
                            f"Curriculum phase={curriculum_state['phase']} "
                            f"target={curriculum_state['target']} "
                            f"success={success} event={event['type']}",
                            flush=True,
                        )
                        if event["type"] in (
                            "advance", "rollback", "full_race_streak"
                        ):
                            latest_path = save_dir / "ppo_latest.pt"
                            save_checkpoint(latest_path)
                            print(
                                f"Curriculum {event['type']}; "
                                f"updated {latest_path}",
                                flush=True,
                            )
                    if args.episodes and episode >= args.episodes:
                        stop_requested = True
                        break
                    observation = env.reset()
                    features = env.last_features
                    agent.reset_history()
                else:
                    observation = next_observation
                    features = next_features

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

            if (
                agent.steps_done - last_checkpoint_step
                >= args.checkpoint_interval
            ):
                checkpoint_path = save_dir / "ppo_latest.pt"
                save_checkpoint(checkpoint_path)
                last_checkpoint_step = agent.steps_done
                print(f"Saved PPO checkpoint: {checkpoint_path}", flush=True)
            if stop_requested:
                # --episodes was reached mid-rollout: the buffer above was just
                # optimised, so stopping here loses no gradient step.
                print(
                    "PPO episode limit reached after a completed update.",
                    flush=True,
                )
                break
    except KeyboardInterrupt:
        print("\nPPO training interrupted.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nPPO training failed: {error}", flush=True)
        return 1
    finally:
        if agent.steps_done:
            checkpoint_path = save_dir / "ppo_latest.pt"
            save_checkpoint(checkpoint_path)
            print(f"Final PPO checkpoint: {checkpoint_path}", flush=True)
        env.close()
        if not args.keep_temp_images:
            removed = clear_temp_screenshots()
            print(f"Removed {len(removed)} temporary screenshot file(s).",
                  flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
