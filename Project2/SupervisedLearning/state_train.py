"""Train a small normal/recover state head on frozen V8 features.

The head never sees telemetry at inference.  It uses the current and previous
frame's frozen V8 feature vectors; recovery labels come from the dedicated
recovery_*.npz demonstrations, normal labels from run_*.npz.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch.utils.data import DataLoader, TensorDataset

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, model  # noqa: E402
from src import state_head  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--v8", default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--output",
                        default=str(common.CHECKPOINT_DIR / "state_head_v2.pt"))
    parser.add_argument("--metrics",
                        default=str(common.LOG_DIR / "state_head_v2.json"))
    parser.add_argument("--epochs", type=int, default=120)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--hidden", type=int, default=256)
    parser.add_argument("--dropout", type=float, default=0.2)
    parser.add_argument("--patience", type=int, default=25)
    parser.add_argument("--recover-speed", type=float, default=250.0,
                        help="Telemetry speed at or below this marks recover")
    parser.add_argument("--recover-window", type=int, default=4,
                        help="Frames before/after a low-speed event to mark recover")
    parser.add_argument("--normal-start-seconds", type=float, default=1.0,
                        help="Ignore normal-run start frames for recover labels")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--device", default="auto")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def split_runs(data_dir: Path):
    normal = sorted(data_dir.glob("run_*.npz"))
    recovery = sorted(data_dir.glob("recovery_*.npz"))
    if len(normal) < 5:
        raise FileNotFoundError("Need at least five normal run_*.npz files")
    if len(recovery) < 3:
        raise FileNotFoundError("Need at least three recovery_*.npz files")
    return {
        "train_normal": normal[:-4],
        "val_normal": normal[-4:-2],
        "test_normal": normal[-2:],
        "train_recovery": recovery[:-2],
        "val_recovery": recovery[-2:-1],
        "test_recovery": recovery[-1:],
    }


def extract_run_features(v8, path: Path, device, batch_size: int):
    with np.load(path, allow_pickle=False) as data:
        frames = np.asarray(data["frames"], dtype=np.uint8)
    features = []
    with torch.no_grad():
        for start in range(0, len(frames), batch_size):
            batch = torch.from_numpy(frames[start:start + batch_size])
            batch = batch.to(device=device, dtype=torch.float32).div_(255.0)
            if batch.ndim == 3:
                batch = batch.unsqueeze(1)
            features.append(v8.features(batch).cpu())
    current = torch.cat(features, dim=0)
    previous = torch.cat([current[:1], current[:-1]], dim=0)
    return torch.cat([current, previous], dim=1).to(torch.float16).numpy()


def recover_targets(path: Path, recover_speed: float, window: int,
                    normal_start_seconds: float):
    with np.load(path, allow_pickle=False) as data:
        speeds = np.asarray(data["speeds"], dtype=np.float32)
        timestamps = np.asarray(data["timestamps"], dtype=np.float32)
    core = speeds <= recover_speed
    if not path.stem.startswith("recovery"):
        core &= timestamps >= normal_start_seconds
    targets = core.astype(np.int64)
    radius = max(0, int(window))
    for index in np.flatnonzero(core):
        targets[max(0, index - radius):index + radius + 1] = 1
    return targets


def load_split(split, v8, device, batch_size: int, recover_speed: float,
               window: int, normal_start_seconds: float):
    runs = {}
    for group, paths in split.items():
        for path in paths:
            feature = extract_run_features(v8, path, device, batch_size)
            targets = recover_targets(
                path, recover_speed, window, normal_start_seconds
            )
            if len(targets) != len(feature):
                raise ValueError(f"Label/feature mismatch for {path}")
            runs[path.stem] = {
                "path": str(path.resolve()),
                "is_recovery_run": path.stem.startswith("recovery"),
                "features": feature,
                "targets": targets,
            }
    return runs


def stack_runs(runs, names):
    features = np.concatenate([runs[name]["features"] for name in names])
    targets = np.concatenate([runs[name]["targets"] for name in names])
    run_ids = np.concatenate([
        np.full(len(runs[name]["features"]), name)
        for name in names
    ]).astype(str)
    return features, targets, run_ids


def tensor_pair(features, targets):
    return (
        torch.from_numpy(features).to(torch.float32),
        torch.from_numpy(targets).to(torch.long),
    )


def predict(model, features, device, batch_size=2048):
    model.eval()
    output = []
    with torch.no_grad():
        for start in range(0, len(features), batch_size):
            batch = features[start:start + batch_size].to(device)
            logits = model(batch)
            output.append(torch.softmax(logits, dim=1)[:, 1].cpu())
    return torch.cat(output).numpy()


def metrics_at(probs, targets, threshold):
    pred = (probs >= threshold).astype(np.int64)
    tn, fp, fn, tp = confusion_matrix(targets, pred, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold),
        "precision": float(precision_score(targets, pred, zero_division=0)),
        "recall": float(recall_score(targets, pred, zero_division=0)),
        "f1": float(f1_score(targets, pred, zero_division=0)),
        "false_positive_rate": float(fp / max(1, fp + tn)),
        "true_positive_rate": float(tp / max(1, tp + fn)),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def choose_threshold(probs, targets):
    best = None
    for threshold in np.linspace(0.05, 0.95, 91):
        current = metrics_at(probs, targets, threshold)
        if best is None or current["f1"] > best["f1"]:
            best = current
    return best


def evaluate(model, features, targets, run_ids, device, threshold=None):
    probs = predict(model, features, device)
    if threshold is None:
        threshold = choose_threshold(probs, targets)["threshold"]
    result = {
        "auroc": float(roc_auc_score(targets, probs)),
        "average_precision": float(average_precision_score(targets, probs)),
        "at_threshold": metrics_at(probs, targets, threshold),
        "runs": {},
    }
    for run_id in sorted(set(run_ids.tolist())):
        mask = run_ids == run_id
        if len(np.unique(targets[mask])) < 2:
            result["runs"][run_id] = {
                "samples": int(mask.sum()),
                "mean_probability": float(probs[mask].mean()),
                "positive_fraction": float(targets[mask].double().mean()),
            }
        else:
            result["runs"][run_id] = {
                "samples": int(mask.sum()),
                **metrics_at(probs[mask], targets[mask], threshold),
            }
    return result, probs


def main() -> int:
    args = build_parser().parse_args()
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = resolve_device(args.device)
    data_dir = Path(args.data_dir)
    split = split_runs(data_dir)
    print(json.dumps({key: [p.stem for p in value]
                      for key, value in split.items()}, indent=2), flush=True)

    v8, class_masks, _ = model.load_checkpoint(args.v8, device=device)
    v8.eval()
    for parameter in v8.parameters():
        parameter.requires_grad_(False)
    runs = load_split(
        split, v8, device, args.batch_size,
        args.recover_speed, args.recover_window,
        args.normal_start_seconds,
    )

    train_names = [p.stem for p in split["train_normal"] + split["train_recovery"]]
    val_names = [p.stem for p in split["val_normal"] + split["val_recovery"]]
    test_names = [p.stem for p in split["test_normal"] + split["test_recovery"]]
    train_x, train_y, _ = stack_runs(runs, train_names)
    val_x, val_y, val_ids = stack_runs(runs, val_names)
    test_x, test_y, test_ids = stack_runs(runs, test_names)
    train_x, train_y = tensor_pair(train_x, train_y)
    val_x, val_y = tensor_pair(val_x, val_y)
    test_x, test_y = tensor_pair(test_x, test_y)
    positive = int(train_y.sum())
    negative = int(len(train_y) - positive)
    pos_weight = min(50.0, negative / max(1, positive))
    print(
        f"train={len(train_y)} val={len(val_y)} test={len(test_y)} "
        f"positive={positive} negative={negative} pos_weight={pos_weight:.2f}",
        flush=True,
    )

    network = state_head.StateHead(
        input_dim=train_x.shape[1],
        hidden=args.hidden,
        dropout=args.dropout,
    ).to(device)
    loader = DataLoader(
        TensorDataset(train_x, train_y),
        batch_size=args.batch_size,
        shuffle=True,
    )
    criterion = nn.CrossEntropyLoss(
        weight=torch.tensor([1.0, pos_weight], device=device)
    )
    optimizer = torch.optim.AdamW(
        network.parameters(), lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    best_ap = -1.0
    best_state = None
    best_epoch = 0
    stale = 0
    for epoch in range(1, args.epochs + 1):
        network.train()
        total_loss = 0.0
        for features, targets in loader:
            features = features.to(device)
            targets = targets.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(network(features), targets)
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item()) * len(targets)
        val_probs = predict(network, val_x, device)
        val_ap = average_precision_score(val_y.numpy(), val_probs)
        if val_ap > best_ap:
            best_ap = val_ap
            best_epoch = epoch
            best_state = {key: value.detach().cpu()
                          for key, value in network.state_dict().items()}
            stale = 0
        else:
            stale += 1
        if epoch == 1 or epoch % 10 == 0 or stale == 0:
            print(
                f"epoch={epoch} loss={total_loss / len(train_y):.4f} "
                f"val_ap={val_ap:.4f} best_ap={best_ap:.4f}",
                flush=True,
            )
        if stale >= args.patience:
            break
    if best_state is None:
        raise RuntimeError("Training produced no validation checkpoint")
    network.load_state_dict(best_state)
    network.to(device)
    val_result, _ = evaluate(network, val_x, val_y, val_ids, device)
    threshold = val_result["at_threshold"]["threshold"]
    test_result, _ = evaluate(network, test_x, test_y, test_ids, device,
                              threshold=threshold)
    payload = {
        "format": state_head.STATE_FORMAT,
        "model_state": best_state,
        "input_dim": int(train_x.shape[1]),
        "feature_dim": int(state_head.FEATURE_DIM),
        "input_mode": "v8_features_current_plus_previous",
        "hidden": int(args.hidden),
        "dropout": float(args.dropout),
        "threshold": float(threshold),
        "v8_checkpoint": str(Path(args.v8).resolve()),
        "v8_sha256": sha256(Path(args.v8)),
        "v8_class_masks": [int(mask) for mask in class_masks],
        "label_definition": (
            f"recover=speed<={args.recover_speed} (+/-{args.recover_window} "
            f"frames); normal-run starts before {args.normal_start_seconds}s excluded"
        ),
        "split": {key: [p.stem for p in value] for key, value in split.items()},
        "training": {
            "epochs": int(best_epoch),
            "batch_size": int(args.batch_size),
            "learning_rate": float(args.learning_rate),
            "weight_decay": float(args.weight_decay),
            "pos_weight": float(pos_weight),
            "seed": int(args.seed),
            "device": str(device),
        },
        "metrics": {
            "train_samples": int(len(train_y)),
            "val": val_result,
            "test": test_result,
        },
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, output)
    metrics_path = Path(args.metrics)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(
        json.dumps(payload["metrics"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.resolve()),
        "metrics": str(metrics_path.resolve()),
        "best_epoch": best_epoch,
        "threshold": threshold,
        "val": val_result,
        "test": test_result,
    }, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
