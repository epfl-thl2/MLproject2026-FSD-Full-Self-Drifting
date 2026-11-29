"""Interactive DAgger data collection for the Mario Kart student.

The student drives from a loaded PPO/BC checkpoint. While it is driving, the
teacher can press the normal mGBA keys to take over the next decision. Every
decision is recorded with a teacher_mask; only teacher-corrected samples are
used by ``demonstration.py train`` for the next BC iteration.
"""

import argparse
from datetime import datetime
from pathlib import Path
import threading
import time

import numpy as np
import torch

from demonstration import (
    _key_down,
    action_index,
    classify_teacher_action,
    duration_level,
)
from enviroment import MarioKartEnvironment
from ppo_agent import PPOAgent, PPOSettings, resolve_device


class TeacherMonitor:
    """Poll teacher keys continuously, including during student actions."""

    def __init__(self, poll_seconds=0.02, release_grace=0.12):
        self.poll_seconds = poll_seconds
        self.release_grace = release_grace
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.active_combo = None
        self.started_at = None
        self.last_seen = None
        self.pending_combo = None
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=1.0)

    def _run(self):
        while not self.stop_event.is_set():
            now = time.monotonic()
            combo = classify_teacher_action()
            with self.lock:
                if combo is not None:
                    if self.active_combo != combo:
                        self.started_at = now
                        self.pending_combo = combo
                    self.active_combo = combo
                    self.last_seen = now
                elif (self.active_combo is not None
                      and self.last_seen is not None
                      and now - self.last_seen >= self.release_grace):
                    self.active_combo = None
                    self.started_at = None
            time.sleep(self.poll_seconds)

    def take(self):
        """Return a pending/active teacher action and its approximate hold time."""
        with self.lock:
            combo = self.active_combo or self.pending_combo
            held = (
                max(0.0, time.monotonic() - self.started_at)
                if combo is not None and self.started_at is not None
                else 0.0
            )
            self.pending_combo = None
            return combo, held

    def teacher_active(self):
        """Return True while the teacher is pressing or has a pending input."""
        with self.lock:
            return self.active_combo is not None or self.pending_combo is not None


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output", default=None)
    parser.add_argument("--seconds", type=float, default=300.0)
    parser.add_argument("--device", default="cuda")
    return parser.parse_args()


def main():
    args = parse_args()
    output = (
        args.output
        or "E:\\exchange-epfl\\Machine_Learning\\Project2\\ReinforceLearning\\"
        "demonstrations\\dagger_corrections_"
        f"{datetime.now():%Y%m%d_%H%M%S}.npz"
    )
    device = resolve_device(args.device)
    checkpoint = torch.load(args.checkpoint, map_location="cpu")
    checkpoint_settings = checkpoint.get("settings", {})
    settings = PPOSettings(
        features_dim=int(
            checkpoint_settings.get("features_dim", 512)
        )
    )
    env = MarioKartEnvironment()
    agent = PPOAgent(
        n_actions=env.action_count,
        settings=settings,
        device=device,
    )
    try:
        agent.load_policy(args.checkpoint)
    except (OSError, RuntimeError, ValueError) as error:
        env.close()
        print(f"Could not load student checkpoint: {error}", flush=True)
        return 1

    print("DAgger: student drives; teacher keys take over for the next decision.")
    print("  X, X+Left/Right, X+S+Left/Right, Down+Z are teacher actions.")
    print("  Q stops and saves the correction dataset.")
    input("Press Enter in this terminal, then watch the student in mGBA: ")

    observations = []
    actions = []
    student_actions = []
    teacher_mask = []
    timestamps = []
    monitor = TeacherMonitor()
    monitor.start()
    start = time.monotonic()
    deadline = start + args.seconds
    try:
        observation = env.reset()
        agent.reset_history()
        while time.monotonic() < deadline:
            if _key_down("q"):
                print("Q pressed; stopping.", flush=True)
                break
            allowed = env.available_action_indices()
            teacher_allowed_mask = agent.history_allowed_mask(allowed)
            student_action = agent.act(
                observation,
                allowed_actions=allowed,
                deterministic=True,
            )[0]
            teacher_action, teacher_held = monitor.take()
            teacher_override = False
            action = student_action
            if teacher_action is not None:
                level = duration_level(
                    teacher_action,
                    teacher_held,
                )
                teacher_index = action_index(env, teacher_action, level)
                if teacher_index in allowed and teacher_allowed_mask[teacher_index]:
                    action = teacher_index
                    teacher_override = True

            next_observation, reward, terminated, truncated, info = env.step(
                action,
                interrupt=(
                    None if teacher_override else monitor.teacher_active
                ),
            )
            actual_action = int(info["action_index"])
            forced = bool(info.get("forced_action", False))
            agent.commit_action(actual_action)
            observations.append(observation.copy())
            actions.append(actual_action)
            student_actions.append(int(student_action))
            teacher_mask.append(teacher_override and not forced)
            timestamps.append(time.monotonic() - start)
            print(
                f"step={len(actions)} action={info['action']} "
                f"level={info.get('duration_level')} "
                f"teacher={teacher_mask[-1]} speed={info['telemetry']['speed']} "
                f"lap={info['telemetry']['lap']} cp={info['telemetry']['cp']}",
                flush=True,
            )

            if terminated or truncated:
                observation = env.reset()
                agent.reset_history()
            else:
                observation = next_observation
    except KeyboardInterrupt:
        print("\nDAgger interrupted.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nDAgger failed: {error}", flush=True)
        return 1
    finally:
        if monitor.thread.is_alive():
            monitor.stop()
        env.close()

    if not actions:
        print("No DAgger samples recorded.", flush=True)
        return 1
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        output_path,
        observations=np.stack(observations).astype(np.uint8),
        actions=np.asarray(actions, dtype=np.int64),
        student_actions=np.asarray(student_actions, dtype=np.int64),
        teacher_mask=np.asarray(teacher_mask, dtype=np.bool_),
        timestamps=np.asarray(timestamps, dtype=np.float32),
    )
    corrected = int(np.asarray(teacher_mask, dtype=np.bool_).sum())
    print(
        f"Saved DAgger data: {output_path} "
        f"({len(actions)} samples, {corrected} teacher corrections)",
        flush=True,
    )
    if corrected == 0:
        print(
            "No teacher corrections were recorded; the file cannot add recovery labels.",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
