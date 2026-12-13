"""Replay the normal/recover state machine over recorded demonstrations."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, model, state_head  # noqa: E402
from state_train import extract_run_features  # noqa: E402
from src.state_machine import RecoveryStateMachine  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--v8", default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--state-head",
                        default=str(common.CHECKPOINT_DIR / "state_head_v2.pt"))
    parser.add_argument("--output", default=None)
    parser.add_argument("--enter-prob", type=float, default=0.8)
    parser.add_argument("--exit-prob", type=float, default=0.05)
    parser.add_argument("--enter-frames", type=int, default=3)
    parser.add_argument("--exit-seconds", type=float, default=0.5)
    parser.add_argument("--min-seconds", type=float, default=0.5)
    parser.add_argument("--startup-grace", type=float, default=2.0)
    parser.add_argument("--device", default="auto")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    v8, _, _ = model.load_checkpoint(args.v8, device=device)
    head, payload = state_head.load_state_head(args.state_head, device=device)
    enter_prob = (
        args.enter_prob if args.enter_prob is not None
        else float(payload["threshold"])
    )
    paths = sorted(Path(args.data_dir).glob("run_*.npz"))
    paths += sorted(Path(args.data_dir).glob("recovery_*.npz"))
    report = {
        "enter_prob": enter_prob,
        "exit_prob": args.exit_prob,
        "enter_frames": args.enter_frames,
        "exit_seconds": args.exit_seconds,
        "min_seconds": args.min_seconds,
        "startup_grace": args.startup_grace,
        "runs": {},
    }
    for path in paths:
        features = extract_run_features(v8, path, device, 256)
        with torch.no_grad():
            probs = torch.softmax(
                head(torch.from_numpy(features).float().to(device)), dim=1
            )[:, 1].cpu().numpy()
        machine = RecoveryStateMachine(
            enter_prob, args.exit_prob, args.enter_frames,
            args.exit_seconds, args.min_seconds,
        )
        active = []
        transitions = []
        for index, probability in enumerate(probs):
            allow_enter = (
                (not path.stem.startswith("run_"))
                or index / 15.0 >= args.startup_grace
            )
            is_active, transition = machine.update(
                float(probability), index / 15.0, allow_enter=allow_enter
            )
            active.append(is_active)
            if transition:
                transitions.append({
                    "index": index,
                    "time": index / 15.0,
                    "transition": transition,
                    "probability": float(probability),
                })
        report["runs"][path.stem] = {
            "samples": int(len(probs)),
            "label": "recover" if path.stem.startswith("recovery") else "normal",
            "mean_probability": float(probs.mean()),
            "max_probability": float(probs.max()),
            "active_frames": int(np.sum(active)),
            "active_fraction": float(np.mean(active)),
            "enters": int(machine.enters),
            "exits": int(machine.exits),
            "transitions": transitions[:20],
        }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
