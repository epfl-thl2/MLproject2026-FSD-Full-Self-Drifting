"""Train the future-action classifier and the two post-training variants.

Examples (from the project root):
    python SupervisedLearning/future_train.py --mode first
    python SupervisedLearning/future_train.py --mode normal --init <first.pt>
    python SupervisedLearning/future_train.py --mode hard --init <first.pt>
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, model  # noqa: E402
from src import future_action as fa  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs",
                        default=str(SUPERVISED_DIR / "future_action" / "data"
                                    / "pairs_k63.npz"))
    parser.add_argument("--manifest",
                        default=str(SUPERVISED_DIR / "future_action" / "data"
                                    / "manifest.json"))
    parser.add_argument("--v8",
                        default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--output-dir",
                        default=str(SUPERVISED_DIR / "future_action"
                                    / "checkpoints"))
    parser.add_argument("--log-dir",
                        default=str(SUPERVISED_DIR / "future_action" / "log"))
    parser.add_argument("--mode", choices=("first", "normal", "hard"),
                        default="first")
    parser.add_argument("--init", default=None,
                        help="First-round checkpoint for post-training modes")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--learning-rate", type=float, default=None)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--hard-fraction", type=float, default=0.25)
    parser.add_argument("--max-event-repeat", type=int, default=3)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-steps", type=int, default=None,
                        help="Debug: cap updates per epoch")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def load_runs(data_dir: Path) -> dict[str, fa.RunData]:
    runs = {}
    for run_ids in fa.EXPECTED_RUNS.values():
        for run_id in run_ids:
            path = data_dir / f"{run_id}.npz"
            runs[run_id] = fa.load_run_data(path)
    return runs


def manifest_summary(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return {
        "path": str(path.resolve()),
        "sha256": payload.get("manifest_sha256"),
        "k": payload.get("k"),
        "v8_sha256": payload.get("v8_sha256"),
        "pairs_sha256": payload.get("pairs_sha256"),
        "train_target_mode": payload.get("train_target_mode"),
    }


def fetch_batch(runs: dict[str, fa.RunData], pairs: list[fa.Pair],
                global_indices: list[int], device) -> tuple[torch.Tensor,
                                                             torch.Tensor]:
    frames = np.stack([
        runs[pairs[index].run_id].frames[pairs[index].i]
        for index in global_indices
    ])
    labels = np.asarray(
        [fa.TARGET_INDEX[pairs[index].target_mask] for index in global_indices],
        dtype=np.int64,
    )
    tensor = torch.from_numpy(frames).to(device=device, dtype=torch.float32)
    tensor = tensor.div_(255.0).unsqueeze_(1)
    return tensor, torch.from_numpy(labels).to(device=device)


def build_network(device, init_payload=None):
    network = model.BehaviorCloningCNN(
        n_classes=len(fa.TARGET_MASKS),
        input_shape=common.OBSERVATION_SHAPE,
        features_dim=512,
        dropout=0.05,
    ).to(device)
    if init_payload is not None:
        old_masks = [int(mask) for mask in init_payload["class_masks"]]
        if old_masks != list(fa.TARGET_MASKS):
            raise ValueError(
                f"Initial checkpoint classes {old_masks} != {list(fa.TARGET_MASKS)}"
            )
        network.load_state_dict(init_payload["model_state"])
    return network


def check_label_alignment(runs, pairs, indices, seed=2026, count=20) -> dict:
    rng = np.random.default_rng(seed)
    chosen = rng.choice(len(indices), size=min(count, len(indices)),
                        replace=False)
    rows = []
    for position in chosen:
        index = indices[int(position)]
        pair = pairs[index]
        source = runs[pair.run_id]
        rows.append({
            "run_id": pair.run_id,
            "i": pair.i,
            "j": pair.j,
            "frame_delta": int(pair.frame_j - pair.frame_i),
            "label_matches_npz": int(source.masks[pair.j]) == pair.target_mask,
            "input_is_i_frame": bool(np.array_equal(
                source.frames[pair.i],
                runs[pair.run_id].frames[pair.i],
            )),
        })
    return {
        "checked": len(rows),
        "all_deltas_equal_k": all(
            row["frame_delta"] == pairs[indices[0]].k for row in rows
        ),
        "all_labels_match": all(row["label_matches_npz"] for row in rows),
        "rows": rows,
    }


def hard_schedule(pool: list[dict], needed: int, seed: int,
                  max_repeat: int) -> tuple[list[int], dict]:
    groups: dict[str, list[int]] = {}
    for row in pool:
        groups.setdefault(row["event_id"], []).append(int(row["pair_index"]))
    rng = np.random.default_rng(seed)
    schedule: list[int] = []
    event_ids = sorted(groups)
    repeats = 0
    while len(schedule) < needed and repeats < max_repeat and event_ids:
        rng.shuffle(event_ids)
        for event_id in event_ids:
            values = groups[event_id]
            if values and len(schedule) < needed:
                schedule.append(values.pop(int(rng.integers(len(values)))))
        repeats += 1
    filled = 0
    if len(schedule) < needed:
        all_values = [int(row["pair_index"]) for row in pool]
        while len(schedule) < needed:
            schedule.append(int(rng.choice(all_values)))
            filled += 1
    rng.shuffle(schedule)
    return schedule, {
        "events": len(groups),
        "needed": needed,
        "scheduled": len(schedule),
        "replacement_fill": filled,
        "max_repeat": max_repeat,
    }


def train(args) -> int:
    mode = args.mode
    epochs = args.epochs if args.epochs is not None else (
        10 if mode == "first" else 5
    )
    learning_rate = args.learning_rate if args.learning_rate is not None else (
        1e-4 if mode == "first" else 2e-5
    )
    if epochs <= 0:
        print("--epochs must be positive", flush=True)
        return 1
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = resolve_device(args.device)

    pairs_path = Path(args.pairs)
    manifest_path = Path(args.manifest)
    manifest = manifest_summary(manifest_path)
    runs = load_runs(Path(args.data_dir))
    pairs = fa.load_pairs(pairs_path)
    train_indices = [i for i, pair in enumerate(pairs) if pair.split == "train"]
    val_indices = [i for i, pair in enumerate(pairs) if pair.split == "val"]
    if not train_indices or not val_indices:
        print("Train or validation pairs are empty.", flush=True)
        return 1
    k = int(pairs[0].k)
    if any(pair.k != k for pair in pairs):
        raise ValueError("Pair file contains more than one k")

    label_check = check_label_alignment(
        runs, pairs, train_indices, seed=args.seed
    )
    if not (label_check["all_deltas_equal_k"]
            and label_check["all_labels_match"]):
        raise RuntimeError(f"Label alignment failed: {label_check}")

    init_payload = None
    init_path = None
    if mode == "first":
        init_path = Path(args.v8)
        init_payload = torch.load(init_path, map_location="cpu")
        if init_payload.get("format") != "supervised_behavior_cloning_v1":
            raise ValueError("V8 checkpoint has an unexpected format")
    else:
        if not args.init:
            print("--init is required for post-training modes", flush=True)
            return 1
        init_path = Path(args.init)
        init_payload = torch.load(init_path, map_location="cpu")
        if init_payload.get("task") != "future_action":
            raise ValueError("--init must be a future-action checkpoint")

    network = build_network(device, init_payload)
    if mode == "first":
        probe_indices = train_indices[:8]
        probe_frames, _ = fetch_batch(runs, pairs, probe_indices, device)
        network.eval()
        with torch.no_grad():
            clone_logits = network(probe_frames).cpu()
        network.train()
        v8_network, v8_masks, _ = model.load_checkpoint(init_path, device)
        if [int(mask) for mask in v8_masks] != list(fa.TARGET_MASKS):
            raise ValueError("V8 class table does not match target actions")
        with torch.no_grad():
            v8_logits = v8_network(probe_frames).cpu()
        max_diff = float((clone_logits - v8_logits).abs().max().item())
        if max_diff > 1e-5:
            raise RuntimeError(f"V8 clone mismatch: max logit diff {max_diff}")
        init_check = {
            "v8_clone_max_logit_diff": max_diff,
            "probe_samples": len(probe_indices),
        }
    else:
        init_check = {
            "init_checkpoint": str(init_path.resolve()),
            "init_sha256": fa.sha256_file(init_path),
        }

    train_weights = fa.class_weights([pairs[index] for index in train_indices])
    criterion = nn.CrossEntropyLoss(weight=train_weights.to(device))
    optimizer = torch.optim.Adam(
        network.parameters(), lr=learning_rate,
        weight_decay=args.weight_decay,
    )

    hard_pool = []
    hard_summary = None
    hard_prediction = None
    if mode == "hard":
        network.eval()
        hard_prediction, _ = fa.predict_dataset(
            network, runs, pairs, train_indices, device
        )
        hard_pool, hard_summary = fa.build_hard_pool(
            pairs, runs, train_indices, hard_prediction
        )
        if not hard_pool:
            print("No hard events found; aborting hard mode.", flush=True)
            return 1

    batch_size = int(args.batch_size)
    if batch_size < 2:
        print("--batch-size must be at least 2", flush=True)
        return 1
    hard_count = int(round(batch_size * args.hard_fraction)) if mode == "hard" else 0
    hard_count = min(batch_size - 1, max(0, hard_count))
    normal_count = batch_size - hard_count
    steps_per_epoch = math.ceil(len(train_indices) / batch_size)
    if args.max_steps:
        steps_per_epoch = min(steps_per_epoch, int(args.max_steps))

    stamp = fa.utc_stamp()
    output_dir = Path(args.output_dir)
    log_dir = Path(args.log_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    output_name = {
        "first": f"future_action_k{k}.pt",
        "normal": f"future_action_k{k}_normal.pt",
        "hard": f"future_action_k{k}_hard.pt",
    }[mode]
    output_path = output_dir / output_name
    log_path = log_dir / f"future_train_{mode}_{stamp}.json"

    history = []
    best_state = None
    best_score = -1.0
    best_metrics = None
    smoke = {}
    start_training = time.monotonic()

    for epoch in range(1, epochs + 1):
        network.train()
        rng = np.random.default_rng(args.seed + epoch)
        order = rng.permutation(len(train_indices)).tolist()
        hard_epoch, hard_epoch_info = ([], None)
        if mode == "hard":
            hard_epoch, hard_epoch_info = hard_schedule(
                hard_pool, steps_per_epoch * hard_count,
                args.seed + 1000 + epoch, args.max_event_repeat,
            )
        hard_cursor = 0
        total_loss = 0.0
        total = 0
        correct = 0
        epoch_start = time.monotonic()
        grad_norm = None
        for step in range(steps_per_epoch):
            if mode == "hard":
                normal_positions = [
                    order[(step * normal_count + offset) % len(order)]
                    for offset in range(normal_count)
                ]
                normal_indices = [train_indices[position]
                                  for position in normal_positions]
                hard_indices = hard_epoch[hard_cursor:hard_cursor + hard_count]
                hard_cursor += hard_count
                global_indices = normal_indices + hard_indices
            else:
                start = step * batch_size
                positions = order[start:start + batch_size]
                global_indices = [train_indices[position] for position in positions]
            frames, labels = fetch_batch(runs, pairs, global_indices, device)
            logits = network(frames)
            loss = criterion(logits, labels)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            if step == 0 and epoch == 1:
                grad_norm = float(torch.sqrt(sum(
                    parameter.grad.detach().pow(2).sum()
                    for parameter in network.parameters()
                    if parameter.grad is not None
                )).item())
                smoke = {
                    "first_batch_gradient_norm": grad_norm,
                    "first_batch_size": len(global_indices),
                    "first_batch_labels": labels.detach().cpu().tolist(),
                }
                if not math.isfinite(grad_norm) or grad_norm <= 0:
                    raise RuntimeError("First batch produced no usable gradient")
            nn.utils.clip_grad_norm_(network.parameters(), 5.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu()) * len(labels)
            correct += int((logits.argmax(dim=1) == labels).sum().item())
            total += len(labels)
        train_loss = total_loss / max(1, total)
        train_accuracy = correct / max(1, total)
        val_predictions, val_probabilities = fa.predict_dataset(
            network, runs, pairs, val_indices, device
        )
        val_true = np.asarray(
            [fa.TARGET_INDEX[pairs[index].target_mask] for index in val_indices],
            dtype=np.int64,
        )
        val_metrics = fa.classification_metrics(val_true, val_predictions)
        score = val_metrics["macro_f1"] or 0.0
        history.append({
            "epoch": epoch,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "val": val_metrics,
            "selection_score": score,
            "seconds": time.monotonic() - epoch_start,
            "steps": steps_per_epoch,
            "hard_schedule": hard_epoch_info,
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
        recalls = {
            row["label"]: row["recall"]
            for row in val_metrics["per_class"]
        }
        print(
            f"epoch {epoch:2d}/{epochs} loss={train_loss:.4f} "
            f"acc={train_accuracy:.3f} val_macro_f1={score:.4f} "
            f"left={recalls.get('Left+A')} right={recalls.get('Right+A')} "
            f"straight_fp={val_metrics['straight_false_positive_rate']} "
            f"({time.monotonic() - epoch_start:.1f}s)",
            flush=True,
        )

    if best_state is None:
        print("No checkpoint produced.", flush=True)
        return 1
    network.load_state_dict(best_state)
    network.to(device)

    training_config = {
        "mode": mode,
        "epochs": epochs,
        "steps_per_epoch": steps_per_epoch,
        "total_updates": int(steps_per_epoch * epochs),
        "batch_size": batch_size,
        "hard_fraction": args.hard_fraction if mode == "hard" else 0.0,
        "hard_batch": hard_count,
        "normal_batch": normal_count,
        "max_event_repeat": args.max_event_repeat if mode == "hard" else None,
        "learning_rate": learning_rate,
        "weight_decay": args.weight_decay,
        "features_dim": 512,
        "dropout": 0.05,
        "seed": args.seed,
        "device": str(device),
        "class_weights": train_weights.tolist(),
        "k": k,
        "k_seconds": k / common.FPS,
        "horizon_text": f"~{k / common.FPS:.2f} s ahead",
        "target_masks": list(fa.TARGET_MASKS),
        "preprocessing": "uint8_div_255 once; single grayscale frame",
        "init_checkpoint": str(init_path.resolve()),
        "init_sha256": fa.sha256_file(init_path),
        "pairs_file": str(pairs_path.resolve()),
        "pairs_sha256": fa.sha256_file(pairs_path),
        "data_manifest": str(manifest_path.resolve()),
        "data_manifest_sha256": manifest["sha256"],
        "v8_checkpoint": str(Path(args.v8).resolve()),
        "v8_sha256": fa.sha256_file(args.v8),
        "split": {
            "train": fa.EXPECTED_RUNS["train"],
            "val": fa.EXPECTED_RUNS["val"],
            "test": fa.EXPECTED_RUNS["test"],
        },
        "label_check": {
            key: value for key, value in label_check.items() if key != "rows"
        },
        "hard_pool_summary": hard_summary,
        "hard_pool_size": len(hard_pool),
    }
    extra = {
        "task": "future_action",
        "model_role": mode,
        "horizon": int(k),
        "horizon_frames": int(k),
        "horizon_seconds": k / common.FPS,
        "horizon_text": f"~{k / common.FPS:.2f} s ahead",
        "prediction_semantics": (
            "human key held at the target frame; for spoken look-ahead only, "
            "not an immediate simulator control command"
        ),
        "v8_checkpoint": str(Path(args.v8).resolve()),
        "v8_sha256": fa.sha256_file(args.v8),
        "data_manifest": str(manifest_path.resolve()),
        "data_manifest_sha256": manifest["sha256"],
        "pairs_file": str(pairs_path.resolve()),
        "pairs_sha256": fa.sha256_file(pairs_path),
        "preprocessing": "uint8_div_255",
    }
    payload = fa.build_future_checkpoint(
        network,
        fa.TARGET_MASKS,
        training_config,
        {"best": best_metrics, "history": history},
        training_config["split"],
        extra,
    )
    saved = model.save_checkpoint(output_path, payload)
    saved_sha = fa.sha256_file(saved)
    if mode == "hard":
        fa.write_csv(
            log_dir / f"hard_pool_{stamp}.csv",
            [
                {
                    **row,
                    "run_id": pairs[row["pair_index"]].run_id,
                    "frame_i": pairs[row["pair_index"]].frame_i,
                    "frame_j": pairs[row["pair_index"]].frame_j,
                    "target_label": fa.TARGET_LABELS[row["target_index"]],
                    "predicted_label": (
                        None if row["predicted_index"] is None
                        else fa.TARGET_LABELS[row["predicted_index"]]
                    ),
                }
                for row in hard_pool
            ],
        )

    loaded_network, loaded_masks, _ = model.load_checkpoint(saved, device)
    probe_frames, _ = fetch_batch(runs, pairs, train_indices[:8], device)
    with torch.no_grad():
        before = network(probe_frames).cpu()
        after = loaded_network(probe_frames).cpu()
    reload_diff = float((before - after).abs().max().item())
    if reload_diff > 1e-5:
        raise RuntimeError(f"Checkpoint reload mismatch: {reload_diff}")

    report = {
        "created_at": stamp,
        "checkpoint": str(saved.resolve()),
        "checkpoint_sha256": saved_sha,
        "mode": mode,
        "k": k,
        "k_seconds": k / common.FPS,
        "device": str(device),
        "manifest": manifest,
        "init_check": init_check,
        "smoke": smoke,
        "reload_max_logit_diff": reload_diff,
        "class_weights": train_weights.tolist(),
        "hard_pool_summary": hard_summary,
        "best": best_metrics,
        "history": history,
        "seconds": time.monotonic() - start_training,
        "training": training_config,
    }
    fa.write_json(log_path, report)
    print(f"Saved checkpoint: {saved} sha256={saved_sha}")
    print(f"Best epoch={best_metrics['epoch']} "
          f"val_macro_f1={best_metrics['selection_score']:.4f}")
    print(f"Training log: {log_path}")
    return 0


def main() -> int:
    return train(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
