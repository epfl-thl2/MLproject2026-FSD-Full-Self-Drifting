"""Train the one-second future-frame predictor with a per-pixel L1 loss."""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from src import common, predictor
from src.predict_dataset import FramePairDataset, discover_pair_files, split_pairs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", nargs="*", default=None,
                        help="Pair files/directories. Default: demonstrations/pairs")
    parser.add_argument("--output",
                        default=str(common.CHECKPOINT_DIR / "frame_predictor.pt"))
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-5)
    parser.add_argument("--base", type=int, default=32)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--val-runs", type=int, default=2)
    parser.add_argument("--test-runs", type=int, default=2)
    parser.add_argument("--edge-weight", type=float, default=0.2,
                        help="Weight for the gradient/edge L1 term")
    parser.add_argument("--no-test", action="store_true")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def _mae(prediction: torch.Tensor, target: torch.Tensor) -> float:
    return float((prediction - target).abs().mean().item()) * 255.0


def _edge_loss(prediction: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    pdx = prediction[..., :, 1:] - prediction[..., :, :-1]
    pdy = prediction[..., 1:, :] - prediction[..., :-1, :]
    tdx = target[..., :, 1:] - target[..., :, :-1]
    tdy = target[..., 1:, :] - target[..., :-1, :]
    return (pdx - tdx).abs().mean() + (pdy - tdy).abs().mean()


def evaluate(loader, network, device) -> dict:
    network.eval()
    model_mae = 0.0
    copy_mae = 0.0
    total = 0
    with torch.no_grad():
        for image_t, action, image_target in loader:
            image_t = image_t.to(device)
            action = action.to(device)
            image_target = image_target.to(device)
            prediction = network(image_t, action)
            model_mae += _mae(prediction, image_target) * len(image_t)
            copy_mae += _mae(image_t, image_target) * len(image_t)
            total += len(image_t)
    if total == 0:
        return {"samples": 0}
    return {
        "samples": total,
        "model_mae_255": model_mae / total,
        "copy_mae_255": copy_mae / total,
    }


def train(args) -> int:
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = resolve_device(args.device)

    try:
        split = split_pairs(args.data, val_runs=args.val_runs,
                            test_runs=args.test_runs)
    except (FileNotFoundError, ValueError) as error:
        print(f"Dataset split failed: {error}", flush=True)
        return 1

    train_dataset = FramePairDataset(split["train"])
    val_dataset = FramePairDataset(split["val"]) if split["val"] else None
    test_dataset = FramePairDataset(split["test"]) if split["test"] else None

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size,
                              shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size,
                            shuffle=False, num_workers=0) if val_dataset else None
    test_loader = DataLoader(test_dataset, batch_size=args.batch_size,
                             shuffle=False, num_workers=0) if test_dataset else None

    print(f"Split: train={len(train_dataset)} val={len(val_dataset) if val_dataset else 0} "
          f"test={len(test_dataset) if test_dataset else 0}", flush=True)
    print(f"Horizon: {predictor.HORIZON} frames (~{predictor.HORIZON / common.FPS:.3f} s)",
          flush=True)

    network = predictor.FramePredictor(base=args.base).to(device)
    optimizer = torch.optim.Adam(
        network.parameters(), lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    criterion = nn.L1Loss()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path(args.output)
    log_path = common.LOG_DIR / f"predict_train_{stamp}.json"
    best_state = None
    best_mae = float("inf")
    best_metrics = None
    history = []
    training_config = {
        "epochs": args.epochs, "batch_size": args.batch_size,
        "learning_rate": args.learning_rate, "weight_decay": args.weight_decay,
        "base": args.base, "seed": args.seed, "device": str(device),
        "edge_weight": args.edge_weight,
        "horizon": predictor.HORIZON,
        "data": [str(path) for path in discover_pair_files(args.data)],
    }

    for epoch in range(1, args.epochs + 1):
        network.train()
        start_time = time.monotonic()
        total_loss = 0.0
        total = 0
        for image_t, action, image_target in train_loader:
            image_t = image_t.to(device)
            action = action.to(device)
            image_target = image_target.to(device)
            prediction = network(image_t, action)
            loss = criterion(prediction, image_target)
            if args.edge_weight:
                loss = loss + args.edge_weight * _edge_loss(
                    prediction, image_target
                )
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(network.parameters(), 5.0)
            optimizer.step()
            total_loss += float(loss.item()) * len(image_t)
            total += len(image_t)
        train_loss = total_loss / max(1, total)

        val_metrics = evaluate(val_loader, network, device) if val_loader else None
        score = (
            val_metrics["model_mae_255"]
            if val_metrics and val_metrics.get("samples")
            else train_loss * 255.0
        )
        history.append({
            "epoch": epoch,
            "train_l1_255": train_loss * 255.0,
            "val": val_metrics,
            "seconds": time.monotonic() - start_time,
        })
        if score < best_mae:
            best_mae = score
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in network.state_dict().items()
            }
            best_metrics = {
                "epoch": epoch,
                "val_l1_255": val_metrics,
                "train_l1_255": train_loss * 255.0,
            }
        val_text = (
            f"val_mae={val_metrics['model_mae_255']:.3f} "
            f"copy_mae={val_metrics['copy_mae_255']:.3f}"
            if val_metrics else "val=skipped"
        )
        print(f"epoch {epoch:3d}/{args.epochs} l1={train_loss * 255.0:.3f} "
              f"{val_text}", flush=True)

    if best_state is None:
        print("Training produced no checkpoint.", flush=True)
        return 1

    network.load_state_dict(best_state)
    network.to(device)
    checkpoint = predictor.build_checkpoint(
        network, training_config,
        {"best": best_metrics, "history": history},
        {"train": split["train_ids"], "val": split["val_ids"],
         "test": split["test_ids"]},
    )
    saved = predictor.save_checkpoint(output, checkpoint)
    print(f"Saved best checkpoint: {saved}", flush=True)

    report = {
        "created_at": stamp, "checkpoint": str(saved),
        "training": training_config,
        "best": best_metrics, "history": history,
    }
    if test_loader is not None and not args.no_test:
        test_metrics = evaluate(test_loader, network, device)
        report["test"] = test_metrics
        print(f"Held-out test: model_mae={test_metrics['model_mae_255']:.3f} "
              f"copy_mae={test_metrics['copy_mae_255']:.3f}", flush=True)
    common.write_json(log_path, report)
    print(f"Training report: {log_path}", flush=True)
    return 0


def main() -> int:
    return train(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
