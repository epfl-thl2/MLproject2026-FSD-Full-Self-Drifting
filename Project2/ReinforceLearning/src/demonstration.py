"""Teacher demonstration recorder and behavior-cloning pretrainer.

Record mode reads your physical keyboard input while you drive in mGBA. It
does not inject actions. Train mode fits the PPO actor to the recorded frames
and actions, producing a checkpoint that train_ppo.py can load with --resume.

Typical use:

    python demonstration.py record --output ../demonstrations/teacher.npz
    python demonstration.py train --data ../demonstrations/teacher.npz \
        --output ../checkpoints/ppo_bc/bc_initial.pt
    python train_ppo.py --bc-init ../checkpoints/ppo_bc/bc_initial.pt
"""

import argparse
from collections import Counter
import ctypes
from pathlib import Path
import time

import numpy as np
import torch
from torch import nn

import automatic
import config
from enviroment import MarioKartEnvironment
from observation import max_frames
from ppo_agent import PPOActorCritic, PPOSettings, resolve_device


def _key_down(key):
    """Read the physical Windows key state without sending input."""
    vk = automatic.KEYS.get(key, key)
    if isinstance(vk, str):
        vk = ord(vk.upper())
    return bool(ctypes.windll.user32.GetAsyncKeyState(int(vk)) & 0x8000)


def classify_teacher_action():
    """Return the current action combination, or None for non-driving keys."""
    a = _key_down("a")
    b = _key_down("b")
    r = _key_down("r")
    left = _key_down("left")
    right = _key_down("right")
    down = _key_down("down")
    if a and r and left:
        return "drift_left"
    if a and r and right:
        return "drift_right"
    if down and b:
        return "reverse"
    if a and left:
        return "turn_left"
    if a and right:
        return "turn_right"
    if a:
        return "accelerate"
    return None


def duration_level(action, held_seconds):
    """Choose the closest legal 1/2/3 duration level for the action."""
    base, step = config.ACTION_DURATION_FORMULAS[action]
    candidates = [
        (abs((base + level * step) - held_seconds), level)
        for level in config.ACTION_DURATIONS
    ]
    return min(candidates)[1]


def action_index(env, action, level):
    """Map an action name and duration level to the flat policy index."""
    duration_count = len(env.ACTION_DURATIONS)
    return env.RACE_ACTIONS.index(action) * duration_count + (level - 1)


def record(args):
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    env = MarioKartEnvironment(
        force_first_action=False,
        prestart_action_mask=False,
    )
    observations = []
    actions = []
    levels = []
    timestamps = []
    speeds = []
    laps = []
    cps = []
    times = []

    print("Teacher controls:")
    print("  X = accelerate, Left/Right = steer, S = drift, Z = brake/reverse")
    print("  Use X+Left/Right for normal turns.")
    print("  Use X+S+Left/Right for drift.")
    print("  Use Down+Z for reverse.")
    print("  Press Q to stop recording.")
    input("Press Enter in this terminal, then drive in the mGBA window: ")

    current_action = None
    action_started = None
    try:
        env.reset()
        automatic.focus_mgba()
        last_frame = env._last_frame
        print("Recording. Keep mGBA focused while demonstrating.", flush=True)
        start = time.monotonic()
        deadline = start + args.seconds
        while time.monotonic() < deadline:
            if _key_down("q"):
                print("Q pressed; stopping.", flush=True)
                break
            now = time.monotonic()
            current_frame = env.reader.capture_gray()
            frame = max_frames(last_frame, current_frame)
            last_frame = current_frame
            action = classify_teacher_action()
            if action is None:
                current_action = None
                action_started = None
            else:
                if action != current_action:
                    current_action = action
                    action_started = now
                state = env.reader.read()
                held = max(0.0, now - action_started)
                level = duration_level(action, held)
                observations.append(frame.copy())
                actions.append(action_index(env, action, level))
                levels.append(level)
                timestamps.append(now - start)
                speeds.append(int(state["speed"]))
                laps.append(int(state["lap"]))
                cps.append(int(state["cp"]))
                times.append(int(state["time"]))
            time.sleep(max(0.01, 1.0 / args.hz))
    except KeyboardInterrupt:
        print("\nRecording interrupted.", flush=True)
    finally:
        env.close()

    if not observations:
        print("No demonstration samples were recorded.", flush=True)
        return 1
    np.savez_compressed(
        output,
        observations=np.stack(observations).astype(np.uint8),
        actions=np.asarray(actions, dtype=np.int64),
        # Store the names too: flat indices alone are ambiguous when the action
        # table changes between recorder versions.
        action_names=np.asarray([
            MarioKartEnvironment.RACE_ACTIONS[
                index // len(config.ACTION_DURATIONS)
            ]
            for index in actions
        ]),
        duration_levels=np.asarray(levels, dtype=np.int64),
        timestamps=np.asarray(timestamps, dtype=np.float32),
        speeds=np.asarray(speeds, dtype=np.int32),
        laps=np.asarray(laps, dtype=np.int32),
        cps=np.asarray(cps, dtype=np.int32),
        times=np.asarray(times, dtype=np.int32),
    )
    print(f"Saved {len(actions)} demonstration samples: {output}", flush=True)
    counts = {name: 0 for name in MarioKartEnvironment.RACE_ACTIONS}
    for index in actions:
        name = MarioKartEnvironment.RACE_ACTIONS[
            index // len(config.ACTION_DURATIONS)
        ]
        counts[name] += 1
    print(f"Action counts: {counts}", flush=True)
    return 0


def train(args):
    data_paths = (
        [Path(path) for path in args.data]
        if isinstance(args.data, (list, tuple))
        else [Path(args.data)]
    )
    missing = [str(path) for path in data_paths if not path.exists()]
    if missing:
        print("Missing demonstration file(s):", flush=True)
        for path in missing:
            print(f"  {path}", flush=True)
        print("Record the missing files or remove them from --data.", flush=True)
        return 1
    datasets = [np.load(path) for path in data_paths]
    observation_parts = []
    action_parts = []
    previous_action_parts = []
    for data in datasets:
        data_observations = data["observations"].astype(np.uint8)
        data_actions = data["actions"].astype(np.int64)
        data_previous_actions = np.zeros_like(data_actions)
        if len(data_actions) > 1:
            data_previous_actions[1:] = data_actions[:-1]
        if "teacher_mask" in data:
            mask = data["teacher_mask"].astype(np.bool_)
            data_observations = data_observations[mask]
            data_actions = data_actions[mask]
            data_previous_actions = data_previous_actions[mask]
        if len(data_actions):
            observation_parts.append(data_observations)
            action_parts.append(data_actions)
            previous_action_parts.append(data_previous_actions)
    if not action_parts:
        print(
            "No teacher-corrected samples found; DAgger files with all "
            "teacher_mask=False cannot train a teacher baseline.",
            flush=True,
        )
        return 1
    observations = np.concatenate(
        observation_parts
    )
    actions = np.concatenate(
        action_parts
    )
    previous_actions = np.concatenate(
        previous_action_parts
    )
    if len(actions) == 0:
        print("Demonstration file contains no actions.", flush=True)
        return 1

    # Older recorders could emit labels such as ``reverse`` or ``drift_left``
    # that no longer exist, encoded as a flat index into a different table.
    # Indices outside the current table cannot be mapped back to a driving
    # action, so count them and drop only those samples.
    duration_count = len(config.ACTION_DURATIONS)
    n_actions = len(MarioKartEnvironment.RACE_ACTIONS) * duration_count
    mappable = (actions >= 0) & (actions < n_actions)
    unmappable = int((~mappable).sum())
    if unmappable:
        print(
            f"Dropped {unmappable} demonstration sample(s) whose action index "
            f"is outside the current {n_actions}-action table; re-record the "
            "behavior they represent.",
            flush=True,
        )
        observations = observations[mappable]
        actions = actions[mappable]
        previous_actions = previous_actions[mappable]
    if len(actions) == 0:
        print(
            "No demonstration sample maps to the current action table.",
            flush=True,
        )
        return 1
    counts = Counter(
        MarioKartEnvironment.RACE_ACTIONS[int(index) // duration_count]
        for index in actions
    )
    print(f"Usable demonstration actions: {dict(counts)}", flush=True)

    device = resolve_device(args.device)
    settings = PPOSettings(features_dim=args.features_dim)
    network = PPOActorCritic(
        n_actions=len(MarioKartEnvironment.RACE_ACTIONS)
        * len(config.ACTION_DURATIONS),
        input_shape=config.OBSERVATION_SHAPE,
        features_dim=settings.features_dim,
    ).to(device)
    optimizer = torch.optim.Adam(network.parameters(), lr=args.learning_rate)
    tensor_actions = torch.as_tensor(actions, device=device, dtype=torch.long)
    duration_count = len(config.ACTION_DURATIONS)
    combination_labels = torch.as_tensor(
        actions // duration_count, device=device, dtype=torch.long
    )
    duration_labels = torch.as_tensor(
        actions % duration_count, device=device, dtype=torch.long
    )
    combination_weights = None
    duration_weights = None
    if not getattr(args, "no_balanced", False):
        combination_counts = np.bincount(
            actions // duration_count, minlength=len(MarioKartEnvironment.RACE_ACTIONS)
        ).astype(np.float32)
        duration_counts = np.bincount(
            actions % duration_count, minlength=duration_count
        ).astype(np.float32)
        combination_weights = np.divide(
            1.0, combination_counts,
            out=np.zeros_like(combination_counts),
            where=combination_counts > 0,
        )
        duration_weights = np.divide(
            1.0, duration_counts,
            out=np.zeros_like(duration_counts),
            where=duration_counts > 0,
        )
        combination_weights /= combination_weights.mean()
        duration_weights /= duration_weights.mean()
        combination_weights = torch.as_tensor(
            combination_weights, device=device, dtype=torch.float32
        )
        duration_weights = torch.as_tensor(
            duration_weights, device=device, dtype=torch.float32
        )
    indices = np.arange(len(actions))
    print(
        f"Behavior cloning: {len(actions)} samples, "
        f"{args.epochs} epochs, device={device}",
        flush=True,
    )
    for epoch in range(args.epochs):
        np.random.shuffle(indices)
        total_loss = 0.0
        correct = 0
        combination_correct = 0
        duration_correct = 0
        total = 0
        for start in range(0, len(indices), args.batch_size):
            batch_indices = indices[start:start + args.batch_size]
            batch_obs = torch.as_tensor(
                observations[batch_indices], device=device, dtype=torch.float32
            ).div_(255.0).unsqueeze_(1)
            batch_history = nn.functional.one_hot(
                torch.as_tensor(
                    previous_actions[batch_indices],
                    device=device,
                    dtype=torch.long,
                ),
                num_classes=network.n_actions,
            ).to(dtype=torch.float32)
            batch_actions = tensor_actions[batch_indices]
            combination_logits, duration_logits, _ = network.separate_logits(
                batch_obs, batch_history
            )
            batch_combinations = combination_labels[batch_indices]
            batch_durations = duration_labels[batch_indices]
            loss = (
                nn.functional.cross_entropy(
                    combination_logits,
                    batch_combinations,
                    weight=combination_weights,
                )
                + nn.functional.cross_entropy(
                    duration_logits,
                    batch_durations,
                    weight=duration_weights,
                )
            )
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(network.parameters(), 1.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu()) * len(batch_indices)
            predicted_combinations = combination_logits.argmax(dim=1)
            predicted_durations = duration_logits.argmax(dim=1)
            predicted_actions = (
                predicted_combinations * duration_count + predicted_durations
            )
            correct += int((predicted_actions == batch_actions).sum().item())
            combination_correct += int(
                (predicted_combinations == batch_combinations).sum().item()
            )
            duration_correct += int(
                (predicted_durations == batch_durations).sum().item()
            )
            total += len(batch_indices)
        print(
            f"epoch={epoch + 1} loss={total_loss / total:.4f} "
            f"action_accuracy={correct / total:.3f} "
            f"combination_accuracy={combination_correct / total:.3f} "
            f"duration_accuracy={duration_correct / total:.3f}",
            flush=True,
        )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "algorithm": "PPO_BEHAVIOR_CLONING",
        "network": network.state_dict(),
        "steps_done": 0,
        "n_actions": network.n_actions,
        "n_combinations": network.n_combinations,
        "n_durations": network.n_durations,
        "action_history_size": network.action_history_size,
        "factorized_actor": True,
        "observation_shape": config.OBSERVATION_SHAPE,
        "settings": vars(settings),
        "extra": {
            "source": [str(path) for path in data_paths],
            "demonstration_samples": len(actions),
            "action_durations": list(config.ACTION_DURATIONS),
            "action_duration_formulas": {
                name: list(formula)
                for name, formula in config.ACTION_DURATION_FORMULAS.items()
            },
            "action_duration_multipliers": dict(config.ACTION_DURATION_MULTIPLIERS),
            "action_combinations": list(MarioKartEnvironment.RACE_ACTIONS),
        },
    }
    temporary = output.with_name(output.name + ".tmp")
    torch.save(checkpoint, temporary)
    temporary.replace(output)
    print(f"Saved behavior-cloning initialization: {output}", flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    recorder = subparsers.add_parser("record")
    recorder.add_argument(
        "--output",
        default="E:\\exchange-epfl\\Machine_Learning\\Project2\\ReinforceLearning\\demonstrations\\teacher.npz",
    )
    recorder.add_argument("--hz", type=float, default=10.0)
    recorder.add_argument("--seconds", type=float, default=120.0)
    recorder.set_defaults(func=record)

    actor = subparsers.add_parser("train")
    actor.add_argument(
        "--data",
        nargs="+",
        default=["E:\\exchange-epfl\\Machine_Learning\\Project2\\ReinforceLearning\\demonstrations\\teacher.npz"],
    )
    actor.add_argument(
        "--output",
        default="E:\\exchange-epfl\\Machine_Learning\\Project2\\ReinforceLearning\\checkpoints\\ppo_bc\\bc_initial.pt",
    )
    actor.add_argument("--epochs", type=int, default=20)
    actor.add_argument("--batch-size", type=int, default=32)
    actor.add_argument("--learning-rate", type=float, default=1e-3)
    actor.add_argument("--no-balanced", action="store_true",
                       help="Disable inverse-frequency class weighting")
    actor.add_argument("--features-dim", type=int, default=config.PPO_TRAINING["features_dim"])
    actor.add_argument("--device", default=config.PPO_TRAINING["device"])
    actor.set_defaults(func=train)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
