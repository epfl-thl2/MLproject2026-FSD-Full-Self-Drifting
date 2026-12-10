"""Offline comparison for the Peach Racing V/C candidates."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

import stage6_offline_eval as base
from src import model

ROOT = Path(__file__).resolve().parent
CHECKPOINTS = {
    "Combined": ROOT / "checkpoints/bc_stage4_combined.pt",
    "Peach Racing V": ROOT / "stage6/checkpoints/bc_stage6_peach_racing_v.pt",
    "Peach Racing C": ROOT / "stage6/checkpoints/bc_stage6_peach_racing_c.pt",
}


def predicted_sequence(network, class_masks: list[int], runs, device) -> tuple[list[int], list[int]]:
    predicted: list[int] = []
    boundaries: list[int] = []
    network.eval()
    with torch.inference_mode():
        for run in runs:
            boundaries.append(len(predicted))
            for start in range(0, len(run.frames), 128):
                batch = torch.from_numpy(run.frames[start:start + 128]).to(
                    device=device, dtype=torch.float32
                ).div_(255.0).unsqueeze_(1)
                indices = network(batch).argmax(dim=1).cpu().tolist()
                predicted.extend(int(class_masks[index]) for index in indices)
    return predicted, boundaries


def switch_metrics(predicted: list[int], boundaries: list[int]) -> dict:
    starts = set(boundaries)
    eligible = [(a, b) for index, (a, b) in enumerate(zip(predicted, predicted[1:]), start=1)
                if index not in starts]
    switches = sum(a != b for a, b in eligible)
    left_right = sum({a, b} == {17, 33} for a, b in eligible)
    return {
        "transitions": len(eligible),
        "switches": switches,
        "switch_rate": switches / len(eligible) if eligible else None,
        "direct_left_right_switches": left_right,
        "direct_left_right_rate": left_right / len(eligible) if eligible else None,
    }


def main() -> None:
    splits = base.build_splits()
    device = torch.device("cpu")
    report = {
        "schema": "stage6_peach_racing_offline_v1",
        "created_at": datetime.now().astimezone().isoformat(),
        "selection_split": "racing_validation",
        "stage4_validation_and_test": "auxiliary_regression_only_not_for_selection",
        "models": {},
    }
    for name, checkpoint in CHECKPOINTS.items():
        network, class_masks, payload = model.load_checkpoint(checkpoint, device=device)
        model_rows = {
            "checkpoint": str(checkpoint.relative_to(ROOT)),
            "checkpoint_sha256": base.sha256(checkpoint),
            "initialized_from": payload.get("training", {}).get("resumed_from"),
            "splits": {},
        }
        for split_name, runs in splits.items():
            metrics = base.evaluate_runs(network, class_masks, runs, device)
            predicted, boundaries = predicted_sequence(network, class_masks, runs, device)
            metrics["predicted_sequence"] = switch_metrics(predicted, boundaries)
            model_rows["splits"][split_name] = metrics
        report["models"][name] = model_rows
        print("evaluated", name, flush=True)
    target = ROOT / "stage6/evaluation/peach_racing_offline.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("report:", target)


if __name__ == "__main__":
    main()
