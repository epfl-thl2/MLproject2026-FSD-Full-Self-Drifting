"""Train a frame-only future-frame predictor (no action input).

Input: one grayscale frame ``I_t``.  Output: one predicted frame at ``t + k``
emulator frames.  ``k`` is chosen from the data (see ``--horizon-frames``).
Uses the residual predictor and L1 + gradient loss.
"""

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
from src.predict_dataset import FrameFutureDataset, split_future_runs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", nargs="*", default=None,
                        help="Run files/directories. Default: demonstrations/*.npz")
    parser.add_argument("--output",
                        default=str(common.CHECKPOINT_DIR / "frame_predictor_k.pt"))
    parser.add_argument("--horizon-frames", type=int, default=64,
                        help="k: target is the frame k updates later")
    parser.add_argument("--pair-tolerance", type=int, default=2)
    parser.add_argument("--pair-stride", type=int, default=4,
                        help="Take every Nth recorded frame as a start")
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-5)
    parser.add_argument("--edge-weight", type=float, default=0.2)
    parser.add_argument("--base", type=int, default=24)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--val-runs", type=int, default=2)
    parser.add_argument("--test-runs", type=int, default=2)
    parser.add_argument("--no-test", action="store_true")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def _mae(prediction, target) -> float:
    return float((prediction - target).abs().mean().item()) * 255.0


def _edge_loss(prediction, target):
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
        for image_t, image_target in loader:
            image_t = image_t.to(device)
            image_target = image_target.to(device)
            prediction = network(image_t, None)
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

    runs, split = split_future_runs(
        args.data, val_runs=args.val_runs, test_runs=args.test_runs
    )
    train_dataset = FrameFutureDataset(
        runs["train"], args.horizon_frames,
        tolerance=args.pair_tolerance, stride=args.pair_stride,
    )
    val_dataset = (
        FrameFutureDataset(runs["val"], args.horizon_frames,
                           tolerance=args.pair_tolerance,
                           stride=args.pair_stride)
        if runs["val"] else None
    )
    test_dataset = (
        FrameFutureDataset(runs["test"], args.horizon_frames,
                           tolerance=args.pair_tolerance,
                           stride=args.pair_stride)
        if runs["test"] else None
    )

    def loader(dataset, shuffle):
        return DataLoader(dataset, batch_size=args.batch_size,
                          shuffle=shuffle, num_workers=0) if dataset else None

    train_loader = loader(train_dataset, True)
    val_loader = loader(val_dataset, False)
    test_loader = loader(test_dataset, False)

    deltas = train_dataset.deltas()
    print(f"k={args.horizon_frames} frames (~{args.horizon_frames / common.FPS:.3f} s) "
          f"tolerance={args.pair_tolerance} stride={args.pair_stride}", flush=True)
    print(f"pairs: train={len(train_dataset)} "
          f"val={len(val_dataset) if val_dataset else 0} "
          f"test={len(test_dataset) if test_dataset else 0} "
          f"delta_mean={np.mean(deltas):.2f}", flush=True)
    print(f"device={device}", flush=True)

    network = predictor.FramePredictor(
        conditional=False, base=args.base
    ).to(device)
    optimizer = torch.optim.Adam(
        network.parameters(), lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    criterion = nn.L1Loss()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path(args.output)
    log_path = common.LOG_DIR / f"predict_train_frames_{stamp}.json"
    best_state = None
    best_mae = float("inf")
    best_metrics = None
    history = []
    training_config = {
        "epochs": args.epochs, "batch_size": args.batch_size,
        "learning_rate": args.learning_rate,
        "weight_decay": args.weight_decay,
        "edge_weight": args.edge_weight, "base": args.base,
        "seed": args.seed, "device": str(device),
        "horizon_frames": args.horizon_frames,
        "pair_tolerance": args.pair_tolerance,
        "pair_stride": args.pair_stride,
        "conditional": False,
        "data": [str(path) for path in common.__dict__.get(
            "_unused", []
        )],
    }

    for epoch in range(1, args.epochs + 1):
        network.train()
        start_time = time.monotonic()
        total_loss = 0.0
        total = 0
        for image_t, image_target in train_loader:
            image_t = image_t.to(device)
            image_target = image_target.to(device)
            prediction = network(image_t, None)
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
            if val_metrics and val_metrics.get("samples") else train_loss * 255
        )
        history.append({"epoch": epoch, "train_l1_255": train_loss * 255,
                        "val": val_metrics,
                        "seconds": time.monotonic() - start_time})
        if score < best_mae:
            best_mae = score
            best_state = {k: v.detach().cpu().clone()
                          for k, v in network.state_dict().items()}
            best_metrics = {"epoch": epoch, "val": val_metrics,
                            "train_l1_255": train_loss * 255}
        if val_metrics:
            print(f"epoch {epoch:2d}/{args.epochs} l1={train_loss*255:.3f} "
                  f"val_mae={val_metrics['model_mae_255']:.3f} "
                  f"copy_mae={val_metrics['copy_mae_255']:.3f}", flush=True)
        else:
            print(f"epoch {epoch:2d}/{args.epochs} l1={train_loss*255:.3f}",
                  flush=True)

    if best_state is None:
        print("No checkpoint produced.", flush=True)
        return 1

    network.load_state_dict(best_state)
    network.to(device)
    checkpoint = predictor.build_checkpoint(
        network, training_config,
        {"best": best_metrics, "history": history},
        {"train": [run.run_id for run in runs["train"]],
         "val": [run.run_id for run in runs["val"]],
         "test": [run.run_id for run in runs["test"]]},
        horizon=args.horizon_frames,
    )
    saved = predictor.save_checkpoint(output, checkpoint)
    print(f"Saved checkpoint: {saved}", flush=True)

    report = {"created_at": stamp, "checkpoint": str(saved),
              "training": training_config, "best": best_metrics,
              "history": history}
    if test_loader is not None and not args.no_test:
        test_metrics = evaluate(test_loader, network, device)
        report["test"] = test_metrics
        print(f"test: model_mae={test_metrics['model_mae_255']:.3f} "
              f"copy_mae={test_metrics['copy_mae_255']:.3f}", flush=True)
    common.write_json(log_path, report)
    print(f"Report: {log_path}", flush=True)
    return 0


def main() -> int:
    return train(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
