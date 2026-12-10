"""Train a single-frame CNN to imitate the recorded key combinations."""

from __future__ import annotations

import argparse
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

from . import common, dataset, model

CATEGORY_NAMES = ("left", "right", "recenter", "release")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Train the supervised Mario Kart controller."
    )
    parser.add_argument("--data", nargs="*", default=None,
                        help="Run files/directories. Default: demonstrations/*.npz")
    parser.add_argument("--stage3-data", nargs="*", default=None,
                        help="Stage 3 human-correction collection roots. Discovered "
                             "success/*.npz runs are appended to the training split")
    parser.add_argument("--output", default=str(common.CHECKPOINT_DIR / "bc_model.pt"))
    parser.add_argument(
        "--epochs", type=int, default=None,
        help="Default: 30 from scratch, 15 with --resume",
    )
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument(
        "--learning-rate", type=float, default=None,
        help="Default: 1e-3 from scratch, 2e-4 with --resume",
    )
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--features-dim", type=int, default=512)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument(
        "--resume", default=None,
        help="Fine-tune from this existing checkpoint instead of scratch",
    )
    parser.add_argument(
        "--freeze-features", action="store_true",
        help="With --resume, keep the convolutional trunk frozen",
    )
    parser.add_argument("--device", default="auto")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--val-runs", type=int, default=2)
    parser.add_argument("--test-runs", type=int, default=2)
    parser.add_argument("--train-run-ids", nargs="*", default=None)
    parser.add_argument("--val-run-ids", nargs="*", default=None)
    parser.add_argument("--test-run-ids", nargs="*", default=None)
    parser.add_argument("--no-balanced", action="store_true",
                        help="Disable inverse-frequency class weighting")
    parser.add_argument(
        "--drop-release", action="store_true",
        help="Remove the Release class; Release frames are relabeled as A",
    )
    parser.add_argument(
        "--require-accelerate", action="store_true",
        help="Add A to labels with no brake/reverse/item button (removes "
             "pure-direction and Release coasting while preserving reverse)",
    )
    parser.add_argument("--no-test", action="store_true",
                        help="Skip the final held-out test report")
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--max-samples-per-run", type=int, default=None,
                        help="Debug option: truncate each run after N samples")
    parser.add_argument(
        "--correction-repeat", type=int, default=1,
        help="Repeat targeted correction/recovery runs N times in training",
    )
    parser.add_argument(
        "--keep-epoch-checkpoints", action="store_true",
        help="Persist every epoch checkpoint next to the output for later re-scoring",
    )
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


class FrameDataset(Dataset):
    """Sequence of (frame, true mask, class index) from whole runs."""

    def __init__(self, runs: list[dataset.Run], class_to_index: dict[int, int]):
        self.runs = runs
        self.class_to_index = class_to_index
        self.index: list[tuple[int, int]] = []
        for run_index, run in enumerate(runs):
            limit = len(run.masks)
            if limit <= 0:
                continue
            for local in range(limit):
                self.index.append((run_index, local))

    def __len__(self) -> int:
        return len(self.index)

    def __getitem__(self, index: int):
        run_index, local = self.index[index]
        run = self.runs[run_index]
        frame = torch.from_numpy(np.ascontiguousarray(run.frames[local]))
        frame = frame.to(dtype=torch.float32).div_(255.0).unsqueeze_(0)
        true_mask = int(run.masks[local])
        class_index = self.class_to_index.get(true_mask, -1)
        return frame, true_mask, class_index


def _run_summary(runs: list[dataset.Run]) -> list[dict]:
    rows = []
    for run in runs:
        counts = Counter(int(mask) for mask in run.masks)
        rows.append({
            "run_id": run.run_id,
            "path": str(run.path),
            "samples": int(len(run.masks)),
            "labels": {
                common.mask_label(mask): count
                for mask, count in sorted(counts.items(), key=lambda item: -item[1])
            },
            "extrema": run.extrema,
        })
    return rows


def _class_weights(train_masks: np.ndarray, class_masks: list[int]):
    counts = np.zeros(len(class_masks), dtype=np.float64)
    index = {mask: i for i, mask in enumerate(class_masks)}
    for mask in train_masks:
        position = index.get(int(mask))
        if position is not None:
            counts[position] += 1.0
    weights = np.divide(
        1.0, counts,
        out=np.zeros_like(counts),
        where=counts > 0,
    )
    if not np.any(weights > 0):
        return None
    weights /= weights[weights > 0].mean()
    return torch.as_tensor(weights, dtype=torch.float32)


def _category_confusion(true_masks: np.ndarray,
                        predicted_masks: np.ndarray):
    result = {}
    for category in CATEGORY_NAMES:
        support = int(np.sum(true_masks == category))
        correct = int(np.sum(
            (true_masks == category) & (predicted_masks == category)
        ))
        result[category] = {
            "support": support,
            "correct": correct,
            "recall": None if support == 0 else correct / support,
        }
    return result


def compute_metrics(true_masks: np.ndarray, predicted_masks: np.ndarray,
                    class_masks: list[int], loss: float | None = None) -> dict:
    true_masks = np.asarray(true_masks, dtype=np.int64)
    predicted_masks = np.asarray(predicted_masks, dtype=np.int64)
    total = int(len(true_masks))
    if total == 0:
        return {"samples": 0}
    exact = predicted_masks == true_masks
    class_index = {mask: i for i, mask in enumerate(class_masks)}
    predictions = np.asarray(
        [class_index.get(int(mask), -1) for mask in predicted_masks],
        dtype=np.int64,
    )
    labels = np.asarray(
        [class_index.get(int(mask), -1) for mask in true_masks],
        dtype=np.int64,
    )
    coverage = float(np.mean(labels >= 0))

    per_class = []
    recalls = []
    for position, mask in enumerate(class_masks):
        support = int(np.sum(labels == position))
        predicted = int(np.sum(predictions == position))
        correct = int(np.sum((labels == position) & (predictions == position)))
        if support:
            recall = correct / support
            recalls.append(recall)
        else:
            recall = None
        per_class.append({
            "mask": int(mask),
            "label": common.mask_label(mask),
            "category": dataset.category_of(mask),
            "support": support,
            "predicted": predicted,
            "correct": correct,
            "recall": recall,
        })

    true_categories = np.asarray(
        [dataset.category_of(int(mask)) for mask in true_masks], dtype=object
    )
    predicted_categories = np.asarray(
        [dataset.category_of(int(mask)) for mask in predicted_masks], dtype=object
    )
    categories = _category_confusion(true_categories, predicted_categories)

    # The plan's baseline: always accelerate (A).
    always_a = 1 << common.KEY_BITS["a"]
    baseline_predictions = np.full(total, always_a, dtype=np.int64)
    baseline_correct = int(np.sum(baseline_predictions == true_masks))
    baseline_categories = _category_confusion(
        true_categories,
        np.asarray([dataset.category_of(int(mask))
                    for mask in baseline_predictions], dtype=object),
    )

    return {
        "samples": total,
        "loss": None if loss is None else float(loss),
        "accuracy": float(exact.mean()),
        "train_class_coverage": coverage,
        "macro_recall": float(np.mean(recalls)) if recalls else None,
        "per_class": per_class,
        "categories": categories,
        "always_a_baseline": {
            "accuracy": baseline_correct / total,
            "categories": baseline_categories,
        },
        "true_label_counts": {
            common.mask_label(mask): int(count)
            for mask, count in Counter(int(m) for m in true_masks).most_common()
        },
        "predicted_label_counts": {
            common.mask_label(mask): int(count)
            for mask, count in Counter(int(m) for m in predicted_masks).most_common()
        },
    }


def evaluate(loader: DataLoader, network: nn.Module, class_masks: list[int],
             device: torch.device) -> dict:
    network.eval()
    all_true: list[int] = []
    all_pred: list[int] = []
    total_loss = 0.0
    loss_count = 0
    with torch.no_grad():
        for frames, true_masks, class_indices in loader:
            frames = frames.to(device=device, dtype=torch.float32)
            logits = network(frames)
            valid = class_indices >= 0
            if valid.any():
                loss = nn.functional.cross_entropy(
                    logits[valid.to(device)],
                    class_indices[valid].to(device=device, dtype=torch.long),
                    reduction="sum",
                )
                total_loss += float(loss.detach().cpu())
                loss_count += int(valid.sum().item())
            predictions = logits.argmax(dim=1).cpu().numpy()
            predicted_masks = [class_masks[int(index)] for index in predictions]
            all_pred.extend(predicted_masks)
            all_true.extend(int(mask) for mask in true_masks.tolist())
    mean_loss = total_loss / loss_count if loss_count else None
    return compute_metrics(
        np.asarray(all_true, dtype=np.int64),
        np.asarray(all_pred, dtype=np.int64),
        class_masks,
        loss=mean_loss,
    )


def _format_metrics(prefix: str, metrics: dict) -> str:
    categories = metrics.get("categories", {})
    parts = [f"{prefix}_loss={metrics.get('loss')}",
             f"{prefix}_acc={metrics.get('accuracy', 0):.3f}"]
    if metrics.get("macro_recall") is not None:
        parts.append(f"{prefix}_macro_recall={metrics['macro_recall']:.3f}")
    for category in CATEGORY_NAMES:
        info = categories.get(category, {})
        recall = info.get("recall")
        if recall is not None:
            parts.append(f"{prefix}_{category}={recall:.3f}")
    return " ".join(parts)


def _print_report(name: str, metrics: dict) -> None:
    print(f"\n{name}: samples={metrics.get('samples')} "
          f"accuracy={metrics.get('accuracy', 0):.4f} "
          f"macro_recall={metrics.get('macro_recall')} "
          f"coverage={metrics.get('train_class_coverage')}", flush=True)
    for row in metrics.get("per_class", []):
        if row["support"]:
            print(
                f"  {row['label']:<22} support={row['support']:<6} "
                f"predicted={row['predicted']:<6} "
                f"recall={row['recall']:.3f}",
                flush=True,
            )
    categories = metrics.get("categories", {})
    for category in CATEGORY_NAMES:
        info = categories.get(category, {})
        if info.get("recall") is not None:
            print(
                f"  category {category:<9} support={info['support']:<6} "
                f"recall={info['recall']:.3f}",
                flush=True,
            )
    baseline = metrics.get("always_a_baseline", {})
    if baseline:
        print(f"  always-A baseline accuracy={baseline.get('accuracy', 0):.4f}",
              flush=True)
        for category in CATEGORY_NAMES:
            info = baseline.get("categories", {}).get(category, {})
            if info.get("recall") is not None:
                print(
                    f"    baseline {category:<9} recall={info['recall']:.3f}",
                    flush=True,
                )


def train(args) -> int:
    epochs = args.epochs if args.epochs is not None else (
        15 if args.resume else 30
    )
    learning_rate = args.learning_rate if args.learning_rate is not None else (
        2e-4 if args.resume else 1e-3
    )
    if epochs <= 0:
        print("--epochs must be positive", flush=True)
        return 1
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = resolve_device(args.device)

    resume_payload = None
    features_dim = args.features_dim
    dropout = args.dropout
    if args.resume:
        resume_path = Path(args.resume)
        if not resume_path.exists():
            print(f"Resume checkpoint not found: {resume_path}", flush=True)
            return 1
        try:
            resume_payload = torch.load(resume_path, map_location="cpu")
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Could not load resume checkpoint: {error}", flush=True)
            return 1
        if resume_payload.get("format") != "supervised_behavior_cloning_v1":
            print(
                f"{resume_path} is not a supervised behavior-cloning checkpoint.",
                flush=True,
            )
            return 1
        old_training = resume_payload.get("training", {})
        old_features = int(old_training.get("features_dim", args.features_dim))
        old_dropout = float(old_training.get("dropout", args.dropout))
        if args.features_dim != old_features:
            print(
                f"Using checkpoint features_dim={old_features} "
                f"(requested {args.features_dim}).",
                flush=True,
            )
        if abs(args.dropout - old_dropout) > 1e-12:
            print(
                f"Using checkpoint dropout={old_dropout} "
                f"(requested {args.dropout}).",
                flush=True,
            )
        features_dim = old_features
        dropout = old_dropout

    try:
        split_paths = dataset.split_runs(
            args.data,
            val_runs=args.val_runs,
            test_runs=args.test_runs,
            train_run_ids=args.train_run_ids,
            val_run_ids=args.val_run_ids,
            test_run_ids=args.test_run_ids,
        )
    except (FileNotFoundError, ValueError) as error:
        print(f"Dataset split failed: {error}", flush=True)
        return 1

    if args.stage3_data:
        stage3_paths = dataset.discover_stage3_runs(args.stage3_data)
        existing = {
            str(path.resolve())
            for path in split_paths["train"] + split_paths["val"] + split_paths["test"]
        }
        added = [path for path in stage3_paths if str(path.resolve()) not in existing]
        split_paths["train"] = split_paths["train"] + added
        if added:
            print(f"Added {len(added)} Stage 3 correction run(s) to the training split.",
                  flush=True)
        else:
            print("No new Stage 3 correction runs to add.", flush=True)
        # split_runs() checked sealed cases only on the pre-Stage-3 split.
        # Re-check the final training list so a sealed Stage 3 case cannot
        # bypass the protection through --stage3-data.
        dataset.assert_no_sealed_in_training(split_paths["train"])

    def load_split(name: str) -> list[dataset.Run]:
        loaded = [dataset.load_run(path) for path in split_paths[name]]
        kept = [run for run in loaded if len(run.masks)]
        dropped = [run.run_id for run in loaded if not len(run.masks)]
        if dropped:
            print(
                f"Skipped {name} run(s) with no teacher-corrected samples: {dropped}",
                flush=True,
            )
        return kept

    train_runs = load_split("train")
    val_runs = load_split("val")
    test_runs = load_split("test")

    if args.drop_release or args.require_accelerate:
        accelerate = 1 << common.KEY_BITS["a"]
        protected = (
            (1 << common.KEY_BITS["b"])
            | (1 << common.KEY_BITS["down"])
            | (1 << common.KEY_BITS["l"])
        )
        all_runs = train_runs + val_runs + test_runs
        changed = 0
        for run in all_runs:
            original = run.masks.copy()
            if args.require_accelerate:
                # Brake/reverse/item commands must keep their exact meaning.
                # Everything else must include throttle, including Release.
                needs_accelerate = (run.masks & protected) == 0
                run.masks = np.where(
                    needs_accelerate, run.masks | accelerate, run.masks
                )
            elif args.drop_release:
                run.masks = np.where(run.masks == 0, accelerate, run.masks)
            changed += int(np.sum(run.masks != original))
        print(
            f"Label policy: drop_release={args.drop_release} "
            f"require_accelerate={args.require_accelerate}; "
            f"relabeled {changed} sample(s).",
            flush=True,
        )

    if args.max_samples_per_run:
        limit = int(args.max_samples_per_run)
        for run in train_runs + val_runs + test_runs:
            run.frames = run.frames[:limit]
            run.masks = run.masks[:limit]
            run.frame_numbers = run.frame_numbers[:limit]
    if not train_runs:
        print("Training split is empty.", flush=True)
        return 1

    train_masks = np.concatenate([run.masks for run in train_runs])
    class_masks = dataset.class_table(train_masks)
    if len(class_masks) < 2:
        print(
            "Training data contains fewer than two key combinations; record "
            "more varied driving before training.",
            flush=True,
        )
        return 1
    class_to_index = {mask: index for index, mask in enumerate(class_masks)}

    split_info = {
        "train": [run.run_id for run in train_runs],
        "val": [run.run_id for run in val_runs],
        "test": [run.run_id for run in test_runs],
        "train_paths": [str(run.path) for run in train_runs],
        "val_paths": [str(run.path) for run in val_runs],
        "test_paths": [str(run.path) for run in test_runs],
        "policy": "whole-run split; never random frames",
    }
    print("Split:", flush=True)
    print(f"  train: {split_info['train']}", flush=True)
    print(f"  val:   {split_info['val']}", flush=True)
    print(f"  test:  {split_info['test']}", flush=True)
    print(f"Training labels ({len(class_masks)}): "
          f"{[common.mask_label(mask) for mask in class_masks]}", flush=True)
    print(f"Training samples: {len(train_masks)}, device={device}", flush=True)

    dataset_train_runs = list(train_runs)
    correction_repeat = max(1, int(args.correction_repeat))
    if correction_repeat > 1:
        correction_runs = [
            run for run in train_runs
            if dataset.is_correction_run(run.run_id)
        ]
        if correction_runs:
            dataset_train_runs.extend(correction_runs * (correction_repeat - 1))
            print(
                f"Oversampling {len(correction_runs)} correction run(s) "
                f"x{correction_repeat} for training.",
                flush=True,
            )

    train_dataset = FrameDataset(dataset_train_runs, class_to_index)
    val_dataset = FrameDataset(val_runs, class_to_index)
    test_dataset = FrameDataset(test_runs, class_to_index)
    train_loader = DataLoader(
        train_dataset, batch_size=args.batch_size, shuffle=True,
        num_workers=args.num_workers, drop_last=False,
    )
    val_loader = DataLoader(
        val_dataset, batch_size=args.batch_size, shuffle=False,
        num_workers=args.num_workers,
    ) if len(val_dataset) else None
    test_loader = DataLoader(
        test_dataset, batch_size=args.batch_size, shuffle=False,
        num_workers=args.num_workers,
    ) if len(test_dataset) else None
    if val_loader is None:
        print(
            "Warning: no validation runs; using training accuracy to select "
            "the checkpoint.",
            flush=True,
        )

    network = model.BehaviorCloningCNN(
        n_classes=len(class_masks),
        input_shape=common.OBSERVATION_SHAPE,
        features_dim=features_dim,
        dropout=dropout,
    ).to(device)
    if resume_payload is not None:
        init_info = model.load_weights_for_finetune(
            network, resume_payload, class_masks
        )
        old_labels = [
            common.mask_label(int(mask))
            for mask in resume_payload.get("class_masks", [])
        ]
        added = [common.mask_label(mask) for mask in init_info["added_masks"]]
        removed = [common.mask_label(mask) for mask in init_info["removed_masks"]]
        print(
            f"Fine-tuning from {args.resume}; old classes={old_labels}",
            flush=True,
        )
        if added:
            print(
                f"Expanded classifier head with new classes: {added} "
                "(old class rows preserved).",
                flush=True,
            )
        if removed:
            print(
                f"Classes absent from the new data were dropped: {removed}",
                flush=True,
            )
    if args.resume and args.freeze_features:
        for parameter in network.features.parameters():
            parameter.requires_grad = False
        print("Convolutional trunk frozen.", flush=True)
    optimizer = torch.optim.Adam(
        [p for p in network.parameters() if p.requires_grad],
        lr=learning_rate,
        weight_decay=args.weight_decay,
    )
    class_weights = None
    if not args.no_balanced:
        class_weights = _class_weights(train_masks, class_masks)
        if class_weights is not None:
            class_weights = class_weights.to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path(args.output)
    log_path = common.LOG_DIR / f"train_{stamp}.json"
    latest_path = output.with_name(output.stem + "_latest" + output.suffix)
    best_state = None
    best_score = -1.0
    best_metrics = None
    history = []
    training_config = {
        "epochs": epochs,
        "batch_size": args.batch_size,
        "learning_rate": learning_rate,
        "weight_decay": args.weight_decay,
        "features_dim": features_dim,
        "dropout": dropout,
        "balanced": not args.no_balanced,
        "drop_release": bool(args.drop_release),
        "require_accelerate": bool(args.require_accelerate),
        "correction_repeat": max(1, int(args.correction_repeat)),
        "resumed_from": str(args.resume) if args.resume else None,
        "freeze_features": bool(args.resume and args.freeze_features),
        "seed": args.seed,
        "device": str(device),
        "data": [str(path) for path in split_paths["train"] +
                 split_paths["val"] + split_paths["test"]],
    }

    for epoch in range(1, epochs + 1):
        network.train()
        start_time = time.monotonic()
        total_loss = 0.0
        total = 0
        correct = 0
        for frames, _true_masks, class_indices in train_loader:
            frames = frames.to(device=device, dtype=torch.float32)
            labels = class_indices.to(device=device, dtype=torch.long)
            if int((labels < 0).sum().item()):
                raise RuntimeError(
                    "A training sample has a label absent from the class table"
                )
            logits = network(frames)
            loss = criterion(logits, labels)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(network.parameters(), 5.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu()) * len(labels)
            correct += int((logits.argmax(dim=1) == labels).sum().item())
            total += len(labels)
        train_loss = total_loss / max(1, total)
        train_accuracy = correct / max(1, total)
        elapsed = time.monotonic() - start_time

        val_metrics = None
        if val_loader is not None:
            val_metrics = evaluate(val_loader, network, class_masks, device)
            score = (
                val_metrics["macro_recall"]
                if val_metrics.get("macro_recall") is not None
                else val_metrics["accuracy"]
            )
        else:
            score = train_accuracy
        history.append({
            "epoch": epoch,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "val": val_metrics,
            "selection_score": score,
            "seconds": elapsed,
        })
        if score > best_score:
            best_score = score
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in network.state_dict().items()
            }
            best_metrics = {
                "epoch": epoch,
                "selection_score": score,
                "train_loss": train_loss,
                "train_accuracy": train_accuracy,
                "val": val_metrics,
            }
        val_text = _format_metrics("val", val_metrics) if val_metrics else "val=skipped"
        print(
            f"epoch {epoch:3d}/{epochs} loss={train_loss:.4f} "
            f"acc={train_accuracy:.3f} {val_text} "
            f"({elapsed:.1f}s)",
            flush=True,
        )
        if args.keep_epoch_checkpoints:
            epoch_path = output.with_name(
                f"{output.stem}_epoch{epoch:02d}{output.suffix}"
            )
            epoch_checkpoint = model.build_checkpoint(
                network,
                class_masks,
                training_config,
                {"best": best_metrics, "history": history},
                split_info,
            )
            epoch_checkpoint["model_state"] = {
                key: value.detach().cpu()
                for key, value in network.state_dict().items()
            }
            model.save_checkpoint(epoch_path, epoch_checkpoint)
            print(f"Saved epoch checkpoint: {epoch_path}", flush=True)

    if best_state is None:
        print("Training produced no checkpoint.", flush=True)
        return 1

    network.load_state_dict(best_state)
    network.to(device)
    checkpoint = model.build_checkpoint(
        network,
        class_masks,
        training_config,
        {"best": best_metrics, "history": history},
        split_info,
    )
    # Store CPU state so the checkpoint is device-independent.
    checkpoint["model_state"] = {
        key: value.detach().cpu()
        for key, value in network.state_dict().items()
    }
    saved = model.save_checkpoint(output, checkpoint)
    model.save_checkpoint(latest_path, checkpoint)
    print(f"\nSaved best checkpoint: {saved}", flush=True)
    print(f"Saved latest checkpoint: {latest_path}", flush=True)

    report = {
        "created_at": stamp,
        "checkpoint": str(saved),
        "latest_checkpoint": str(latest_path),
        "split": split_info,
        "run_summaries": {
            "train": _run_summary(train_runs),
            "val": _run_summary(val_runs),
            "test": _run_summary(test_runs),
        },
        "classes": [
            {"mask": int(mask), "label": common.mask_label(mask)}
            for mask in class_masks
        ],
        "training": training_config,
        "best": best_metrics,
        "history": history,
    }

    if test_loader is not None and not args.no_test:
        test_metrics = evaluate(test_loader, network, class_masks, device)
        report["test"] = test_metrics
        _print_report("Held-out test (whole runs)", test_metrics)
    elif not args.no_test:
        print("Warning: no test runs; held-out evaluation skipped.", flush=True)

    common.write_json(log_path, report)
    print(f"Training report: {log_path}", flush=True)
    return 0


def main() -> int:
    return train(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
