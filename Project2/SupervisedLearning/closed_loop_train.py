"""Train a closed-loop V8-distilled delayed predictor.

Input: current BMP frame. Label: V8 predicted_mask near frame_i + k.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, model  # noqa: E402
from src import future_action as fa  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",
                        default=str(SUPERVISED_DIR / "closed_loop" / "data"
                                    / "closed_loop_pairs_k63.npz"))
    parser.add_argument("--manifest",
                        default=str(SUPERVISED_DIR / "closed_loop" / "data"
                                    / "manifest.json"))
    parser.add_argument("--v8",
                        default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--output",
                        default=str(SUPERVISED_DIR / "closed_loop"
                                    / "checkpoints" / "closed_loop_k63.pt"))
    parser.add_argument("--log-dir",
                        default=str(SUPERVISED_DIR / "closed_loop" / "log"))
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--from-scratch", action="store_true")
    parser.add_argument("--no-balanced", action="store_true",
                        help="Disable inverse-frequency class weights")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


class ClosedLoopDataset(Dataset):
    def __init__(self, frames: np.ndarray, labels: np.ndarray):
        self.frames = frames
        self.labels = labels
        self.index = {mask: i for i, mask in enumerate(fa.TARGET_MASKS)}

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, index: int):
        frame = torch.from_numpy(
            np.ascontiguousarray(self.frames[index])
        ).to(dtype=torch.float32).div_(255.0).unsqueeze_(0)
        label = self.index[int(self.labels[index])]
        return frame, torch.tensor(label, dtype=torch.long)


def evaluate(loader, network, device) -> dict:
    network.eval()
    truths = []
    predictions = []
    total_loss = 0.0
    total = 0
    criterion = nn.CrossEntropyLoss(reduction="sum")
    with torch.no_grad():
        for frames, labels in loader:
            frames = frames.to(device)
            labels = labels.to(device)
            logits = network(frames)
            total_loss += float(criterion(logits, labels).item())
            total += len(labels)
            truths.extend(labels.cpu().tolist())
            predictions.extend(logits.argmax(dim=1).cpu().tolist())
    metrics = fa.classification_metrics(
        np.asarray(truths, dtype=np.int64),
        np.asarray(predictions, dtype=np.int64),
    )
    metrics["loss"] = total_loss / max(1, total)
    return metrics


def main() -> int:
    args = build_parser().parse_args()
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = resolve_device(args.device)
    with Path(args.data).open("rb") as handle:
        data = np.load(handle, allow_pickle=False)
        frames = np.asarray(data["frames"], dtype=np.uint8)
        labels = np.asarray(data["labels"], dtype=np.int64)
        split = np.asarray(data["split"]).astype(str)
    with Path(args.manifest).open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    train_mask = split == "train"
    val_mask = split == "val"
    test_mask = split == "test"
    if not train_mask.any() or not val_mask.any():
        raise ValueError("Train or validation split is empty")
    train_labels = labels[train_mask]
    counts = np.asarray(
        [np.sum(train_labels == mask) for mask in fa.TARGET_MASKS],
        dtype=np.float64,
    )
    if args.no_balanced:
        weights = np.ones_like(counts)
    else:
        weights = np.divide(1.0, counts, out=np.zeros_like(counts),
                            where=counts > 0)
        weights /= weights[weights > 0].mean()
    class_weights = torch.as_tensor(weights, dtype=torch.float32, device=device)

    train_dataset = ClosedLoopDataset(frames[train_mask], labels[train_mask])
    val_dataset = ClosedLoopDataset(frames[val_mask], labels[val_mask])
    test_dataset = ClosedLoopDataset(frames[test_mask], labels[test_mask])
    train_loader = DataLoader(
        train_dataset, batch_size=args.batch_size, shuffle=True, num_workers=0
    )
    val_loader = DataLoader(
        val_dataset, batch_size=args.batch_size, shuffle=False, num_workers=0
    )
    test_loader = DataLoader(
        test_dataset, batch_size=args.batch_size, shuffle=False, num_workers=0
    )

    network = model.BehaviorCloningCNN(
        n_classes=3,
        input_shape=common.OBSERVATION_SHAPE,
        features_dim=512,
        dropout=args.dropout,
    ).to(device)
    init_path = None
    if not args.from_scratch:
        init_path = Path(args.v8)
        init_payload = torch.load(init_path, map_location="cpu")
        if [int(mask) for mask in init_payload["class_masks"]] != list(fa.TARGET_MASKS):
            raise ValueError("V8 class table mismatch")
        network.load_state_dict(init_payload["model_state"])
    optimizer = torch.optim.Adam(
        network.parameters(), lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path(args.output)
    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"closed_loop_train_{stamp}.json"

    history = []
    best_state = None
    best_score = -1.0
    best_metrics = None
    best_epoch = 0
    start = time.monotonic()
    for epoch in range(1, args.epochs + 1):
        network.train()
        total_loss = 0.0
        total = 0
        correct = 0
        epoch_start = time.monotonic()
        for batch_frames, batch_labels in train_loader:
            batch_frames = batch_frames.to(device)
            batch_labels = batch_labels.to(device)
            logits = network(batch_frames)
            loss = criterion(logits, batch_labels)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(network.parameters(), 5.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu()) * len(batch_labels)
            correct += int((logits.argmax(dim=1) == batch_labels).sum().item())
            total += len(batch_labels)
        train_loss = total_loss / max(1, total)
        train_accuracy = correct / max(1, total)
        val_metrics = evaluate(val_loader, network, device)
        score = val_metrics["macro_f1"] or 0.0
        history.append({
            "epoch": epoch,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "val": val_metrics,
            "selection_score": score,
            "seconds": time.monotonic() - epoch_start,
        })
        if score > best_score:
            best_score = score
            best_epoch = epoch
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in network.state_dict().items()
            }
            best_metrics = val_metrics
        print(
            f"epoch {epoch:2d}/{args.epochs} loss={train_loss:.4f} "
            f"acc={train_accuracy:.3f} val_macro_f1={score:.4f} "
            f"({time.monotonic() - epoch_start:.1f}s)",
            flush=True,
        )

    if best_state is None:
        print("No checkpoint produced.", flush=True)
        return 1
    network.load_state_dict(best_state)
    network.to(device)
    test_metrics = evaluate(test_loader, network, device)

    training = {
        "mode": "closed_loop_v8_distillation",
        "epochs": args.epochs,
        "best_epoch": best_epoch,
        "batch_size": args.batch_size,
        "learning_rate": args.learning_rate,
        "weight_decay": args.weight_decay,
        "dropout": args.dropout,
        "balanced": not args.no_balanced,
        "seed": args.seed,
        "device": str(device),
        "class_weights": weights.tolist(),
        "k": int(manifest["k"]),
        "k_seconds": int(manifest["k"]) / common.FPS,
        "init_checkpoint": str(init_path.resolve()) if init_path else None,
        "init_sha256": fa.sha256_file(init_path) if init_path else None,
        "data_file": str(Path(args.data).resolve()),
        "data_sha256": fa.sha256_file(args.data),
        "manifest": str(Path(args.manifest).resolve()),
        "manifest_sha256": manifest.get("pair_sha256"),
        "train_pairs": int(train_mask.sum()),
        "val_pairs": int(val_mask.sum()),
        "test_pairs": int(test_mask.sum()),
        "splits": manifest.get("splits"),
    }
    payload = model.build_checkpoint(
        network, fa.TARGET_MASKS, training,
        {"best": {"epoch": best_epoch, "val": best_metrics},
         "test": test_metrics, "history": history},
        {"train": [
            d["drive"] for d in manifest.get("drives", [])
            if d["drive"] not in (manifest.get("val_drive"),
                                  manifest.get("test_drive"))
        ],
         "val": [manifest.get("val_drive")],
         "test": [manifest.get("test_drive")]},
    )
    payload.update({
        "task": "future_action",
        "model_role": "closed_loop_v8_distilled",
        "horizon": int(manifest["k"]),
        "horizon_frames": int(manifest["k"]),
        "horizon_seconds": int(manifest["k"]) / common.FPS,
        "horizon_text": f"~{int(manifest['k']) / common.FPS:.2f} s ahead",
        "training_source": "closed_loop_v8_drive_logs",
        "data_manifest": str(Path(args.manifest).resolve()),
        "data_manifest_sha256": manifest.get("pair_sha256"),
        "semantics": (
            "V8-distilled delayed action classifier; label is V8 predicted_mask "
            "near source_frame + k"
        ),
    })
    saved = model.save_checkpoint(output, payload)
    test_summary = {
        "created_at": stamp,
        "checkpoint": str(saved.resolve()),
        "checkpoint_sha256": fa.sha256_file(saved),
        "best_epoch": best_epoch,
        "best_val": best_metrics,
        "test": test_metrics,
        "history": history,
        "training": training,
        "seconds": time.monotonic() - start,
    }
    fa.write_json(log_path, test_summary)
    print(f"Saved checkpoint: {saved} sha256={test_summary['checkpoint_sha256']}")
    print(f"Best epoch={best_epoch} val_macro_f1={best_score:.4f}")
    print(f"Test macro_f1={test_metrics['macro_f1']:.4f} "
          f"left={test_metrics['per_class'][fa.LEFT_INDEX]['recall']} "
          f"right={test_metrics['per_class'][fa.RIGHT_INDEX]['recall']} "
          f"straight_fp={test_metrics['straight_false_positive_rate']}")
    print(f"Log: {log_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
