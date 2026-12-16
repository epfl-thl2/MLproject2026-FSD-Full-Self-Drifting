"""One-shot independent evaluation of the frozen future-action models.

Run after all checkpoints are frozen:
    python SupervisedLearning/future_eval.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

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
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--v8",
                        default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--first",
                        default=str(SUPERVISED_DIR / "future_action"
                                    / "checkpoints" / "future_action_k63.pt"))
    parser.add_argument("--normal",
                        default=str(SUPERVISED_DIR / "future_action"
                                    / "checkpoints"
                                    / "future_action_k63_normal.pt"))
    parser.add_argument("--hard",
                        default=str(SUPERVISED_DIR / "future_action"
                                    / "checkpoints"
                                    / "future_action_k63_hard.pt"))
    parser.add_argument("--output-dir",
                        default=str(SUPERVISED_DIR / "future_action" / "eval"))
    parser.add_argument("--device", default="auto")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def load_runs(data_dir: Path) -> dict[str, fa.RunData]:
    return {
        run_id: fa.load_run_data(data_dir / f"{run_id}.npz")
        for run_ids in fa.EXPECTED_RUNS.values()
        for run_id in run_ids
    }


def load_future_model(path: Path, device):
    network, masks, payload = model.load_checkpoint(path, device)
    if payload.get("task") != "future_action":
        raise ValueError(f"{path} is not a future-action checkpoint")
    if [int(mask) for mask in masks] != list(fa.TARGET_MASKS):
        raise ValueError(f"{path} has unexpected classes {masks}")
    return network, payload


def draw_panel(path: Path, run: fa.RunData, pair: fa.Pair,
               predictions: dict[str, int], y_true: int,
               comparison: str) -> None:
    image = np.repeat(run.frames[pair.i][:, :, None], 3, axis=2)
    image = Image.fromarray(image).resize((480, 320), Image.NEAREST)
    canvas = Image.new("RGB", (480, 470), (0, 0, 0))
    canvas.paste(image, (0, 0))
    draw = ImageDraw.Draw(canvas)
    lines = [
        f"{comparison}  run={pair.run_id}  k={pair.k}",
        f"input frame={pair.frame_i}  target frame={pair.frame_j} "
        f"({pair.frame_j / common.FPS:.2f}s)",
        f"true future={fa.TARGET_LABELS[y_true]}  current={common.mask_label(pair.current_mask)}",
        f"V8(current)={fa.TARGET_LABELS[predictions['v8']]}  "
        f"first={fa.TARGET_LABELS[predictions['first']]}",
        f"normal={fa.TARGET_LABELS[predictions['normal']]}  "
        f"hard={fa.TARGET_LABELS[predictions['hard']]}",
        "prediction is the human key at the target frame; not a live command",
    ]
    for offset, line in enumerate(lines):
        draw.text((6, 326 + offset * 22), line, fill=(255, 255, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with Path(args.manifest).open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    pairs = fa.load_pairs(args.pairs)
    runs = load_runs(Path(args.data_dir))
    test_indices = [i for i, pair in enumerate(pairs) if pair.split == "test"]
    if not test_indices:
        raise ValueError("No test pairs")
    y_true = np.asarray(
        [fa.TARGET_INDEX[pairs[index].target_mask] for index in test_indices],
        dtype=np.int64,
    )
    majority_index = fa.TARGET_INDEX[int(manifest["train_target_mode"])]

    metrics = {}
    predictions = {}
    probabilities = {}
    event_results = {}
    event_records = []
    model_paths = {"first": Path(args.first), "normal": Path(args.normal),
                   "hard": Path(args.hard)}
    networks = {}
    payloads = {}
    for name, path in model_paths.items():
        networks[name], payloads[name] = load_future_model(path, device)
    v8_network, v8_masks, v8_payload = model.load_checkpoint(args.v8, device)
    if [int(mask) for mask in v8_masks] != list(fa.TARGET_MASKS):
        raise ValueError("V8 class table does not match the three future actions")

    predictions["majority"] = np.full(len(test_indices), majority_index,
                                      dtype=np.int64)
    probabilities["majority"] = np.full(
        (len(test_indices), 3), np.nan, dtype=np.float32
    )
    predictions["v8"], probabilities["v8"] = fa.predict_dataset(
        v8_network, runs, pairs, test_indices, device
    )
    for name in ("first", "normal", "hard"):
        predictions[name], probabilities[name] = fa.predict_dataset(
            networks[name], runs, pairs, test_indices, device
        )

    for name in ("majority", "v8", "first", "normal", "hard"):
        metrics[name] = fa.classification_metrics(y_true, predictions[name])
        score = fa.score_events(pairs, runs, predictions[name], test_indices)
        event_results[name] = score["summary"]
        for record in score["records"]:
            event_records.append({"model": name, **record})

    transitions = {
        "first_vs_v8": fa.transition_summary(
            y_true, predictions["v8"], predictions["first"]
        ),
        "normal_vs_first": fa.transition_summary(
            y_true, predictions["first"], predictions["normal"]
        ),
        "hard_vs_first": fa.transition_summary(
            y_true, predictions["first"], predictions["hard"]
        ),
        "hard_vs_normal": fa.transition_summary(
            y_true, predictions["normal"], predictions["hard"]
        ),
    }

    per_run_rows = []
    per_sample_rows = []
    for position, index in enumerate(test_indices):
        pair = pairs[index]
        row = {
            **pair.as_row(),
            "sample_position": position,
        }
        for name in ("majority", "v8", "first", "normal", "hard"):
            row[f"{name}_pred"] = fa.TARGET_LABELS[predictions[name][position]]
            row[f"{name}_index"] = int(predictions[name][position])
        for class_index, label in enumerate(fa.TARGET_LABELS):
            for name in ("v8", "first", "normal", "hard"):
                row[f"{name}_p_{label}"] = float(
                    probabilities[name][position, class_index]
                )
        per_sample_rows.append(row)

    test_run_ids = fa.EXPECTED_RUNS["test"]
    for run_id in test_run_ids:
        run_positions = [
            position for position, index in enumerate(test_indices)
            if pairs[index].run_id == run_id
        ]
        if not run_positions:
            continue
        run_true = y_true[run_positions]
        for name in ("majority", "v8", "first", "normal", "hard"):
            run_predictions = predictions[name][run_positions]
            run_metrics = fa.classification_metrics(run_true, run_predictions)
            run_events = fa.score_events(
                pairs, {run_id: runs[run_id]}, run_predictions,
                [test_indices[position] for position in run_positions],
            )
            per_run_rows.append({
                "model": name,
                "run_id": run_id,
                "samples": run_metrics["samples"],
                "macro_f1": run_metrics["macro_f1"],
                "accuracy": run_metrics["accuracy"],
                "left_recall": run_metrics["per_class"][fa.LEFT_INDEX]["recall"],
                "right_recall": run_metrics["per_class"][fa.RIGHT_INDEX]["recall"],
                "straight_false_positive_rate":
                    run_metrics["straight_false_positive_rate"],
                "left_event_hits":
                    run_events["summary"][fa.TARGET_LABELS[fa.LEFT_INDEX]]["hits"],
                "left_event_scored":
                    run_events["summary"][fa.TARGET_LABELS[fa.LEFT_INDEX]]["scored"],
                "right_event_hits":
                    run_events["summary"][fa.TARGET_LABELS[fa.RIGHT_INDEX]]["hits"],
                "right_event_scored":
                    run_events["summary"][fa.TARGET_LABELS[fa.RIGHT_INDEX]]["scored"],
            })

    fa.write_csv(output_dir / "per_sample.csv", per_sample_rows)
    fa.write_csv(output_dir / "per_run.csv", per_run_rows)
    fa.write_csv(output_dir / "events.csv", event_records)

    panels = {}
    panel_dir = output_dir / "panels"
    first_pred = predictions["first"]
    hard_pred = predictions["hard"]
    success_candidates = [
        position for position in range(len(test_indices))
        if first_pred[position] != y_true[position]
        and hard_pred[position] == y_true[position]
    ]
    failure_candidates = [
        position for position in range(len(test_indices))
        if first_pred[position] == y_true[position]
        and hard_pred[position] != y_true[position]
    ]
    comparison = "first -> hard"
    if not success_candidates or not failure_candidates:
        comparison = "V8 -> first"
        success_candidates = [
            position for position in range(len(test_indices))
            if predictions["v8"][position] != y_true[position]
            and first_pred[position] == y_true[position]
        ]
        failure_candidates = [
            position for position in range(len(test_indices))
            if predictions["v8"][position] == y_true[position]
            and first_pred[position] != y_true[position]
        ]
    for kind, candidates in (("success", success_candidates),
                             ("failure", failure_candidates)):
        if not candidates:
            panels[kind] = None
            continue
        position = min(
            candidates,
            key=lambda value: abs(pairs[test_indices[value]].frame_i - 23000),
        )
        index = test_indices[position]
        pair = pairs[index]
        panel_predictions = {
            name: int(predictions[name][position])
            for name in ("v8", "first", "normal", "hard")
        }
        filename = (
            f"{kind}_{pair.run_id}_i{pair.i}_j{pair.j}_"
            f"true{fa.TARGET_LABELS[y_true[position]]}.bmp"
        )
        path = panel_dir / filename
        draw_panel(
            path, runs[pair.run_id], pair, panel_predictions,
            int(y_true[position]), comparison,
        )
        panels[kind] = {
            "path": str(path.resolve()),
            "comparison": comparison,
            "run_id": pair.run_id,
            "i": pair.i,
            "j": pair.j,
            "frame_i": pair.frame_i,
            "frame_j": pair.frame_j,
            "true": fa.TARGET_LABELS[y_true[position]],
            "predictions": {
                name: fa.TARGET_LABELS[predictions[name][position]]
                for name in ("v8", "first", "normal", "hard")
            },
        }
    fa.write_json(output_dir / "panels.json", panels)

    model_hashes = {
        "v8": fa.sha256_file(args.v8),
        "first": fa.sha256_file(args.first),
        "normal": fa.sha256_file(args.normal),
        "hard": fa.sha256_file(args.hard),
    }
    summary = {
        "created_at": fa.utc_stamp(),
        "view_note": (
            "One-shot final test evaluation after all checkpoints were frozen; "
            "test results were not used to select k or tune post-training."
        ),
        "k": int(pairs[0].k),
        "k_seconds": pairs[0].k / common.FPS,
        "test_runs": test_run_ids,
        "test_pairs": len(test_indices),
        "majority_mask": int(manifest["train_target_mode"]),
        "manifest": str(Path(args.manifest).resolve()),
        "manifest_sha256": manifest.get("manifest_sha256"),
        "pairs_file": str(Path(args.pairs).resolve()),
        "pairs_sha256": fa.sha256_file(args.pairs),
        "model_hashes": model_hashes,
        "metrics": metrics,
        "events": event_results,
        "transitions": transitions,
        "per_run_csv": str((output_dir / "per_run.csv").resolve()),
        "per_sample_csv": str((output_dir / "per_sample.csv").resolve()),
        "events_csv": str((output_dir / "events.csv").resolve()),
        "panels": panels,
    }
    fa.write_json(output_dir / "summary.json", summary)

    print(f"test pairs={len(test_indices)} k={pairs[0].k} "
          f"({pairs[0].k / common.FPS:.3f}s)")
    for name in ("majority", "v8", "first", "normal", "hard"):
        info = metrics[name]
        events = event_results[name]
        print(
            f"{name:9s} macro_f1={info['macro_f1']:.4f} "
            f"left_recall={info['per_class'][fa.LEFT_INDEX]['recall']} "
            f"right_recall={info['per_class'][fa.RIGHT_INDEX]['recall']} "
            f"straight_fp={info['straight_false_positive_rate']} "
            f"left_events={events[fa.TARGET_LABELS[fa.LEFT_INDEX]]['hits']}/"
            f"{events[fa.TARGET_LABELS[fa.LEFT_INDEX]]['scored']} "
            f"right_events={events[fa.TARGET_LABELS[fa.RIGHT_INDEX]]['hits']}/"
            f"{events[fa.TARGET_LABELS[fa.RIGHT_INDEX]]['scored']}"
        )
    print(f"summary: {output_dir / 'summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
