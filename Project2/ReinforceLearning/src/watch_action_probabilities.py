"""Show live action probabilities from the newest PPO training log."""

import argparse
import json
import time
from pathlib import Path

import config


def newest_training_log():
    logs = sorted(
        config.LOG_DIR.glob("ppo_train_*.jsonl"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not logs:
        raise FileNotFoundError("No PPO training log found.")
    return logs[0]


def probability_event(line):
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        return None
    if event.get("type") != "step" or "action_probabilities" not in event:
        return None
    return event


def print_event(event):
    behavior = " ".join(
        f"{label}={value:.4f}"
        for label, value in event["action_probabilities"].items()
    )
    model = " ".join(
        f"{label}={value:.4f}"
        for label, value in event.get(
            "model_action_probabilities", {}
        ).items()
    )
    print(
        f"step={event['step']} selected={event['action']} "
        f"model=[{model}] behavior=[{behavior}]",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--log",
        type=Path,
        default=None,
        help="PPO JSONL log; defaults to the newest ppo_train_*.jsonl",
    )
    parser.add_argument("--interval", type=float, default=0.5)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    path = args.log or newest_training_log()
    print(f"Watching: {path}", flush=True)
    with path.open("rb") as log:
        current = None
        for raw in log:
            event = probability_event(raw.decode("utf-8", errors="replace"))
            if event is not None:
                current = event
        if current is not None:
            print_event(current)
        if args.once:
            return 0
        while True:
            raw = log.readline()
            if not raw:
                time.sleep(max(0.05, args.interval))
                continue
            event = probability_event(raw.decode("utf-8", errors="replace"))
            if event is not None:
                print_event(event)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped probability monitor.", flush=True)
