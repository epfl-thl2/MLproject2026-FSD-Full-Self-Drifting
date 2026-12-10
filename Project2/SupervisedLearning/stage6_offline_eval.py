"""Stage 6.3: comparable offline evaluation of Combined and Stage 6 candidates."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader

SUPERVISED = Path(__file__).resolve().parent
import sys  # noqa: E402
sys.path.insert(0, str(SUPERVISED))

from src import common, dataset, model, trainer  # noqa: E402

CHECKPOINTS = {
    "Combined": SUPERVISED / "checkpoints" / "bc_stage4_combined.pt",
    "Human Racing-only": SUPERVISED / "stage6" / "checkpoints" / "bc_stage6_racing_only.pt",
    "Human Racing-Mixed": SUPERVISED / "stage6" / "checkpoints" / "bc_stage6_racing_mixed.pt",
    "Human Racing-Joint": SUPERVISED / "stage6" / "checkpoints" / "bc_stage6_racing_joint.pt",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_ids(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text().splitlines() if line.strip()]


def build_splits() -> dict[str, list[Any]]:
    manifest = json.loads((SUPERVISED / "stage4" / "split_manifest.json").read_text())
    episodes = manifest.get("episodes", manifest)
    by_id = {str(row["run_id"]): row for row in episodes}
    splits: dict[str, list[Any]] = {}
    for name, filename in (
        ("stage4_validation", "val_run_ids.txt"),
        ("stage4_test", "test_run_ids.txt"),
    ):
        rows = []
        for run_id in load_ids(SUPERVISED / "stage4" / filename):
            row = by_id.get(run_id)
            if row is None:
                raise KeyError(f"Missing Stage 4 run {run_id}")
            rows.append(dataset.load_run(SUPERVISED / row["path"]))
        splits[name] = rows
    splits["racing_validation"] = [
        dataset.load_run(SUPERVISED / "stage6" / "data" / "racing_validation_975.npz")
    ]
    return splits


def evaluate_runs(network, class_masks: list[int], runs: list[Any],
                  device: torch.device) -> dict[str, Any]:
    dataset_frame = trainer.FrameDataset(runs, {mask: i for i, mask in enumerate(class_masks)})
    loader = DataLoader(dataset_frame, batch_size=128, shuffle=False, num_workers=0)
    network.eval()
    true_rows: list[int] = []
    pred_rows: list[int] = []
    with torch.no_grad():
        for frames, true_masks, class_indices in loader:
            frames = frames.to(device=device, dtype=torch.float32)
            logits = network(frames)
            predictions = logits.argmax(dim=1).cpu().numpy()
            pred_rows.extend(int(class_masks[int(index)]) for index in predictions)
            true_rows.extend(int(mask) for mask in true_masks.tolist())
    true = np.asarray(true_rows, dtype=np.int64)
    predicted = np.asarray(pred_rows, dtype=np.int64)
    metrics = trainer.compute_metrics(true, predicted, class_masks)
    per_action = []
    for row in metrics["per_class"]:
        support = int(row["support"])
        predicted_count = int(row["predicted"])
        correct = int(row["correct"])
        precision = None if predicted_count == 0 else correct / predicted_count
        recall = None if support == 0 else correct / support
        f1 = None if precision is None or recall is None or precision + recall == 0 else (
            2 * precision * recall / (precision + recall)
        )
        per_action.append({
            "mask": row["mask"], "label": row["label"], "support": support,
            "predicted": predicted_count, "correct": correct,
            "precision": precision, "recall": recall, "f1": f1,
        })
    confusion = [
        [int(np.sum((true == row) & (predicted == column))) for column in class_masks]
        for row in class_masks
    ]
    return {
        "samples": int(len(true)),
        "accuracy": metrics["accuracy"],
        "macro_recall": metrics["macro_recall"],
        "per_action": per_action,
        "confusion_matrix": confusion,
        "confusion_labels": [common.mask_label(mask) for mask in class_masks],
        "true_label_counts": metrics["true_label_counts"],
        "predicted_label_counts": metrics["predicted_label_counts"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(
        SUPERVISED / "stage6" / "evaluation" / "offline_comparison.json"
    ))
    args = parser.parse_args()
    splits = build_splits()
    report: dict[str, Any] = {
        "schema": "stage6_offline_comparison_v1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "data_usage": "offline_evaluation_not_training",
        "models": {},
    }
    device = torch.device("cpu")
    for name, path in CHECKPOINTS.items():
        network, class_masks, payload = model.load_checkpoint(path, device=device)
        report["models"][name] = {
            "checkpoint": str(path.relative_to(SUPERVISED)),
            "checkpoint_sha256": sha256(path),
            "class_masks": class_masks,
            "initialized_from": payload.get("training", {}).get("resumed_from"),
            "splits": {
                split_name: evaluate_runs(network, class_masks, runs, device)
                for split_name, runs in splits.items()
            },
        }
        print(f"evaluated {name}", flush=True)
    target = Path(args.output).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"report: {target}", flush=True)


if __name__ == "__main__":
    main()
