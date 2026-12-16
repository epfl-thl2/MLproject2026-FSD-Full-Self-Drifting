"""Check the archived Stage 4 model or replay its supervised split with original data."""

import argparse
import hashlib
from pathlib import Path

import torch

from src import dataset, model, trainer

HERE = Path(__file__).resolve().parent
V8 = HERE.parents[1] / "SupervisedLearning/checkpoints/bc_model_v8.pt"
COMBINED = HERE / "checkpoints/bc_stage4_combined.pt"
REPLAY = HERE / "artifacts/bc_stage4_replay.pt"
# Episode counts in the checkpoint and pre-oversampling pair counts in FINAL_REPORT.md.
COUNTS = {"train": (22, 1947), "val": (8, 458), "test": (4, 315)}


def check_model(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Unexpected weights: {path}")
    network, masks, payload = model.load_checkpoint(path, "cpu")
    with torch.inference_mode():
        logits = network(torch.zeros(1, 1, 160, 240))
    if masks != [1, 17, 33] or logits.shape != (1, 3) or not torch.isfinite(logits).all():
        raise SystemExit(f"Unexpected action table or output: {path}")
    print(f"{path.name}: SHA-256 OK, finite logits for masks {masks}")
    return payload


def inspect_split(payload):
    split = payload["split"]
    rows = []
    for group, (episodes, _) in COUNTS.items():
        ids = split[group]
        if len(ids) != episodes:
            raise SystemExit(f"Unexpected {group} episode count")
        for run_id, name in zip(ids, split[group + "_paths"], strict=True):
            rows.append((group, run_id, name))
    if len({row[1] for row in rows}) != len(rows):
        raise SystemExit("Repeated run ID in the recorded split")
    if [row[2] for row in rows] != payload["training"]["data"]:
        raise SystemExit("Data order differs from the stored split")
    return rows


def retrain(payload, rows):
    paths = [HERE / name for _, _, name in rows]
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise SystemExit(
            f"Missing {len(missing)} Stage 4 recordings. First: {missing[0]}\n"
            "Use --list-runs for the exact paths. The main V8 ZIP is a different dataset."
        )
    if REPLAY.exists() or REPLAY.with_name(REPLAY.stem + "_latest.pt").exists():
        raise SystemExit(f"Archive the previous replay first: {REPLAY.parent}")
    counts = dict.fromkeys(COUNTS, 0)
    for group, run_id, name in rows:
        run = dataset.load_run(HERE / name)
        if run.run_id != run_id or not set(run.masks.tolist()) <= {1, 17, 33}:
            raise SystemExit(f"Unexpected run ID or mask in {name}")
        counts[group] += len(run.masks)
    if any(counts[k] != n for k, (_, n) in COUNTS.items()):
        raise SystemExit(f"Unexpected pair counts after filtering: {counts}")
    config = payload["training"]
    args = ["--data", *map(str, paths), "--resume", str(V8), "--output", str(REPLAY)]
    for key in ("epochs", "batch_size", "learning_rate", "weight_decay", "dropout",
                "features_dim", "correction_repeat", "seed", "device"):
        args.extend(["--" + key.replace("_", "-"), str(config[key])])
    for group in COUNTS:
        args.extend([f"--{group}-run-ids", *payload["split"][group]])
    # Defaults in this trainer match Combined: balanced loss, all weights trainable.
    REPLAY.parent.mkdir(parents=True, exist_ok=True)
    return trainer.train(trainer.build_parser().parse_args(args))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list-runs", action="store_true", help="Show split, ID and relative NPZ path")
    parser.add_argument("--retrain", action="store_true", help="Requires the original 34 recordings")
    args = parser.parse_args()
    check_model(V8, "ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d")
    payload = check_model(COMBINED, "20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2")
    rows = inspect_split(payload)
    best = payload["metrics"]["best"]
    print(f"Recorded epoch {best['epoch']}, validation macro recall {best['val']['macro_recall']:.4f}")
    print(f"{len(rows)} recorded run IDs (22 train, 8 validation, 4 test)")
    if args.list_runs:
        for row in rows:
            print(*row, sep="\t")
    if args.retrain:
        return retrain(payload, rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
