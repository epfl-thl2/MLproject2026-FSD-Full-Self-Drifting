"""Data, event and metric helpers for the future-action prediction task."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

from . import common

TARGET_MASKS = (1, 17, 33)
TARGET_INDEX = {mask: index for index, mask in enumerate(TARGET_MASKS)}
TARGET_LABELS = tuple(common.mask_label(mask) for mask in TARGET_MASKS)
LEFT_INDEX = TARGET_INDEX[33]
RIGHT_INDEX = TARGET_INDEX[17]
STRAIGHT_INDEX = TARGET_INDEX[1]
MAX_SEGMENT_GAP = 12
EXPECTED_RUNS = {
    "train": [f"run_{index:02d}" for index in range(1, 9)],
    "val": [f"run_{index:02d}" for index in range(9, 11)],
    "test": [f"run_{index:02d}" for index in range(11, 13)],
}
EXPECTED_PATHS = {
    run_id: common.DEMONSTRATION_DIR / f"{run_id}.npz"
    for run_ids in EXPECTED_RUNS.values()
    for run_id in run_ids
}


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_json(payload) -> str:
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def split_of(run_id: str) -> str:
    for split, run_ids in EXPECTED_RUNS.items():
        if run_id in run_ids:
            return split
    raise ValueError(f"Run {run_id!r} is not in the frozen split")


@dataclass
class RunData:
    run_id: str
    split: str
    path: Path
    frames: np.ndarray
    masks: np.ndarray
    frame_numbers: np.ndarray
    frame_ends: np.ndarray | None
    race_states: np.ndarray | None
    segments: list[tuple[int, int]] = field(default_factory=list)

    def segment_offsets(self) -> np.ndarray:
        offsets = np.zeros(len(self.masks), dtype=np.int64)
        for segment_id, (start, end) in enumerate(self.segments):
            offsets[start:end] = segment_id
        return offsets


def _load_array(data, name, dtype):
    if name not in data:
        return None
    return np.asarray(data[name], dtype=dtype)


def load_run_data(path: str | Path) -> RunData:
    path = Path(path)
    with np.load(path, allow_pickle=False) as data:
        run_id = str(np.asarray(data["run_id"]).item())
        frames = _load_array(data, "frames", np.uint8)
        masks = _load_array(data, "masks", np.int64)
        frame_numbers = _load_array(data, "frame_numbers", np.int64)
        frame_ends = _load_array(data, "frame_ends", np.int64)
        race_states = _load_array(data, "race_states", np.int64)
    if frames is None or masks is None or frame_numbers is None:
        raise ValueError(f"{path} lacks frames/masks/frame_numbers")
    if frames.ndim != 3 or frames.shape[0] != masks.shape[0]:
        raise ValueError(f"{path} has inconsistent arrays")
    if frames.shape[1:] != common.OBSERVATION_SHAPE:
        raise ValueError(f"{path} has frame shape {frames.shape[1:]}")
    if len(frame_numbers) != len(masks):
        raise ValueError(f"{path} has inconsistent frame numbers")
    masks = np.bitwise_and(masks, common.DRIVING_MASK).astype(np.int64)
    run = RunData(
        run_id=run_id,
        split=split_of(run_id),
        path=path,
        frames=frames,
        masks=masks,
        frame_numbers=frame_numbers,
        frame_ends=frame_ends,
        race_states=race_states,
    )
    run.segments = segment_bounds(run)
    return run


def segment_bounds(run: RunData) -> list[tuple[int, int]]:
    bounds: list[tuple[int, int]] = []
    start = 0
    for index in range(1, len(run.masks)):
        gap = int(run.frame_numbers[index] - run.frame_numbers[index - 1])
        reset = gap <= 0 or gap > MAX_SEGMENT_GAP
        if run.race_states is not None:
            reset = reset or (
                int(run.race_states[index]) != int(run.race_states[index - 1])
            )
        if reset:
            bounds.append((start, index))
            start = index
    if start < len(run.masks):
        bounds.append((start, len(run.masks)))
    return bounds


def continuous_checks(run: RunData) -> dict:
    gaps = np.diff(run.frame_numbers)
    return {
        "run_id": run.run_id,
        "samples": int(len(run.masks)),
        "segments": len(run.segments),
        "segment_sizes": [int(end - start) for start, end in run.segments],
        "nonpositive_gaps": int(np.sum(gaps <= 0)),
        "gaps_gt_max": int(np.sum(gaps > MAX_SEGMENT_GAP)),
        "max_gap": int(gaps.max()) if len(gaps) else 0,
        "frame_range": [int(run.frame_numbers[0]), int(run.frame_numbers[-1])],
    }


@dataclass(frozen=True)
class Pair:
    split: str
    run_id: str
    segment_id: int
    i: int
    j: int
    frame_i: int
    frame_j: int
    k: int
    current_mask: int
    target_mask: int

    def as_row(self) -> dict:
        return {
            "split": self.split,
            "run_id": self.run_id,
            "segment": self.segment_id,
            "i": self.i,
            "j": self.j,
            "frame_i": self.frame_i,
            "frame_j": self.frame_j,
            "k": self.k,
            "current_mask": self.current_mask,
            "current_label": common.mask_label(self.current_mask),
            "target_mask": self.target_mask,
            "target_label": common.mask_label(self.target_mask),
            "target_index": TARGET_INDEX[self.target_mask],
        }


def build_pairs_for_run(run: RunData, k: int) -> tuple[list[Pair], dict]:
    offsets = run.segment_offsets()
    pairs: list[Pair] = []
    excluded = {"target_not_three": 0, "missing_target": 0, "cross_segment": 0}
    for start, end in run.segments:
        position = {
            int(run.frame_numbers[index]): index
            for index in range(start, end)
        }
        for i in range(start, end):
            target_frame = int(run.frame_numbers[i]) + int(k)
            j = position.get(target_frame)
            if j is None or j <= i:
                excluded["missing_target"] += 1
                continue
            if offsets[i] != offsets[j]:
                excluded["cross_segment"] += 1
                continue
            target_mask = int(run.masks[j])
            if target_mask not in TARGET_INDEX:
                excluded["target_not_three"] += 1
                continue
            pairs.append(Pair(
                split=run.split,
                run_id=run.run_id,
                segment_id=int(offsets[i]),
                i=i,
                j=j,
                frame_i=int(run.frame_numbers[i]),
                frame_j=int(run.frame_numbers[j]),
                k=int(k),
                current_mask=int(run.masks[i]),
                target_mask=target_mask,
            ))
    return pairs, excluded


def scan_k(runs: list[RunData], candidates=range(54, 67)) -> dict:
    rows = []
    train_runs = [run for run in runs if run.split == "train"]
    for k in candidates:
        total = 0
        counts = {mask: 0 for mask in TARGET_MASKS}
        current_counts: dict[tuple[int, int], int] = {}
        covered = 0
        for run in train_runs:
            pairs, _ = build_pairs_for_run(run, k)
            if pairs:
                covered += 1
            total += len(pairs)
            for pair in pairs:
                counts[pair.target_mask] += 1
                key = (pair.current_mask, pair.target_mask)
                current_counts[key] = current_counts.get(key, 0) + 1
        rows.append({
            "k": int(k),
            "seconds": k / common.FPS,
            "pairs": int(total),
            "target_counts": {
                common.mask_label(mask): int(counts[mask])
                for mask in TARGET_MASKS
            },
            "covered_train_runs": int(covered),
            "current_a_to_left": int(current_counts.get((1, 33), 0)),
            "current_a_to_right": int(current_counts.get((1, 17), 0)),
        })
    valid = [
        row for row in rows
        if all(row["target_counts"][common.mask_label(mask)] > 0
               for mask in TARGET_MASKS)
    ]
    if not valid:
        raise ValueError("No k has samples in all three future actions")
    chosen = sorted(
        valid,
        key=lambda row: (-row["pairs"], abs(row["k"] - 60), row["k"]),
    )[0]
    return {
        "candidates": rows,
        "chosen_k": chosen["k"],
        "chosen_seconds": chosen["seconds"],
        "selection_rule": (
            "all three future actions present; most valid train pairs; "
            "tie -> closest to 60; tie -> smaller k"
        ),
    }


class PairDataset(Dataset):
    def __init__(self, runs: dict[str, RunData], pairs: list[Pair],
                 indices: list[int] | None = None):
        self.runs = runs
        self.pairs = pairs
        self.indices = list(range(len(pairs))) if indices is None else list(indices)

    def __len__(self) -> int:
        return len(self.indices)

    def fetch(self, positions: list[int]) -> tuple[torch.Tensor, torch.Tensor, list[int]]:
        global_indices = [self.indices[position] for position in positions]
        frames = np.stack([
            self.runs[self.pairs[index].run_id].frames[self.pairs[index].i]
            for index in global_indices
        ])
        labels = np.asarray(
            [TARGET_INDEX[self.pairs[index].target_mask] for index in global_indices],
            dtype=np.int64,
        )
        tensor = torch.from_numpy(frames).to(dtype=torch.float32).div_(255.0)
        return tensor.unsqueeze_(1), torch.from_numpy(labels), global_indices

    def __getitem__(self, position: int):
        frame, label, indices = self.fetch([position])
        return frame[0], label[0], indices[0]


def target_counts(pairs: list[Pair]) -> dict[int, int]:
    counts = {mask: 0 for mask in TARGET_MASKS}
    for pair in pairs:
        counts[pair.target_mask] += 1
    return counts


def class_weights(pairs: list[Pair]) -> torch.Tensor:
    counts = np.asarray(
        [target_counts(pairs)[mask] for mask in TARGET_MASKS], dtype=np.float64
    )
    weights = np.divide(
        1.0, counts, out=np.zeros_like(counts), where=counts > 0
    )
    if not np.any(weights > 0):
        raise ValueError("Training pairs have no target actions")
    weights /= weights[weights > 0].mean()
    return torch.as_tensor(weights, dtype=torch.float32)


def macro_f1(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    scores = []
    for index in range(len(TARGET_MASKS)):
        true_positive = int(np.sum((y_true == index) & (y_pred == index)))
        false_positive = int(np.sum((y_true != index) & (y_pred == index)))
        false_negative = int(np.sum((y_true == index) & (y_pred != index)))
        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive else 0.0
        )
        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative else 0.0
        )
        scores.append(
            2.0 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
    return float(np.mean(scores))


def classification_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=np.int64)
    y_pred = np.asarray(y_pred, dtype=np.int64)
    total = int(len(y_true))
    confusion = np.zeros((3, 3), dtype=np.int64)
    for truth, prediction in zip(y_true, y_pred):
        confusion[int(truth), int(prediction)] += 1
    per_class = []
    for index, (mask, label) in enumerate(zip(TARGET_MASKS, TARGET_LABELS)):
        support = int(np.sum(y_true == index))
        predicted = int(np.sum(y_pred == index))
        correct = int(np.sum((y_true == index) & (y_pred == index)))
        per_class.append({
            "mask": int(mask),
            "label": label,
            "support": support,
            "predicted": predicted,
            "correct": correct,
            "recall": None if support == 0 else correct / support,
            "precision": None if predicted == 0 else correct / predicted,
        })
    straight_support = int(np.sum(y_true == STRAIGHT_INDEX))
    straight_false = int(np.sum(
        (y_true == STRAIGHT_INDEX)
        & ((y_pred == LEFT_INDEX) | (y_pred == RIGHT_INDEX))
    ))
    return {
        "samples": total,
        "accuracy": float(np.mean(y_true == y_pred)) if total else None,
        "macro_f1": macro_f1(y_true, y_pred) if total else None,
        "confusion_matrix": confusion.tolist(),
        "per_class": per_class,
        "straight_false_positive_rate": (
            None if straight_support == 0
            else straight_false / straight_support
        ),
        "straight_false_positive_count": straight_false,
        "straight_support": straight_support,
        "predicted_counts": {
            TARGET_LABELS[index]: int(np.sum(y_pred == index))
            for index in range(3)
        },
    }


def predict_dataset(network, runs, pairs: list[Pair], indices: list[int],
                    device, batch_size: int = 128) -> tuple[np.ndarray, np.ndarray]:
    dataset = PairDataset(runs, pairs, indices)
    predictions: list[np.ndarray] = []
    probabilities: list[np.ndarray] = []
    network.eval()
    with torch.no_grad():
        for start in range(0, len(dataset), batch_size):
            positions = list(range(start, min(start + batch_size, len(dataset))))
            frames, labels, _ = dataset.fetch(positions)
            frames = frames.to(device)
            logits = network(frames)
            probs = torch.softmax(logits, dim=1).cpu().numpy()
            probability_rows = probs
            predictions.append(probability_rows.argmax(axis=1))
            probabilities.append(probability_rows)
    if not predictions:
        return np.asarray([], dtype=np.int64), np.asarray([[]], dtype=np.float32)
    return (
        np.concatenate(predictions).astype(np.int64),
        np.concatenate(probabilities).astype(np.float32),
    )


@dataclass
class TurnEvent:
    run_id: str
    direction: str
    direction_index: int
    start: int
    end: int
    frame_start: int

    @property
    def event_id(self) -> str:
        return f"{self.run_id}:turn:{self.frame_start}:{self.direction}"


def extract_turn_events(run: RunData) -> list[TurnEvent]:
    events: list[TurnEvent] = []
    masks = run.masks
    index = 1
    while index < len(masks):
        previous = int(masks[index - 1])
        current = int(masks[index])
        if previous == 1 and current in (17, 33):
            direction_index = TARGET_INDEX[current]
            end = index + 1
            while end < len(masks) and int(masks[end]) == current:
                end += 1
            events.append(TurnEvent(
                run_id=run.run_id,
                direction=TARGET_LABELS[direction_index],
                direction_index=direction_index,
                start=index,
                end=end,
                frame_start=int(run.frame_numbers[index]),
            ))
            index = end
        else:
            index += 1
    return events


def score_events(pairs: list[Pair], runs: dict[str, RunData],
                 predictions: np.ndarray,
                 indices: list[int] | None = None) -> dict:
    if indices is None:
        indices = list(range(len(pairs)))
    prediction_by_index = {
        index: int(predictions[position])
        for position, index in enumerate(indices)
    }
    pair_lookup: dict[str, list[int]] = {}
    for index in indices:
        pair_lookup.setdefault(pairs[index].run_id, []).append(index)
    records = []
    hits = {TARGET_LABELS[LEFT_INDEX]: 0, TARGET_LABELS[RIGHT_INDEX]: 0}
    scored = {TARGET_LABELS[LEFT_INDEX]: 0, TARGET_LABELS[RIGHT_INDEX]: 0}
    uncovered = {TARGET_LABELS[LEFT_INDEX]: 0, TARGET_LABELS[RIGHT_INDEX]: 0}
    total_events = {TARGET_LABELS[LEFT_INDEX]: 0, TARGET_LABELS[RIGHT_INDEX]: 0}
    leads: dict[str, list[float]] = {
        TARGET_LABELS[LEFT_INDEX]: [], TARGET_LABELS[RIGHT_INDEX]: [],
    }
    for run_id, run in runs.items():
        if run.split == "test" and run_id not in pair_lookup:
            pass
        for event in extract_turn_events(run):
            if run_id not in pair_lookup:
                continue
            total_events[event.direction] += 1
            candidates = [
                index for index in pair_lookup[run_id]
                if event.start <= pairs[index].j < event.end
                and pairs[index].current_mask == 1
                and pairs[index].target_mask in (17, 33)
            ]
            if not candidates:
                uncovered[event.direction] += 1
                records.append({
                    "event_id": event.event_id,
                    "run_id": run_id,
                    "direction": event.direction,
                    "switch_frame": event.frame_start,
                    "anchor": None,
                    "prediction": None,
                    "hit": None,
                    "lead_seconds": None,
                    "status": "uncovered",
                })
                continue
            anchor = min(
                candidates,
                key=lambda index: (
                    pairs[index].j - event.start,
                    pairs[index].i,
                ),
            )
            pair = pairs[anchor]
            prediction = prediction_by_index[anchor]
            hit = prediction == event.direction_index
            scored[event.direction] += 1
            if hit:
                hits[event.direction] += 1
                lead = (event.frame_start - pair.frame_i) / common.FPS
                leads[event.direction].append(float(lead))
            records.append({
                "event_id": event.event_id,
                "run_id": run_id,
                "direction": event.direction,
                "switch_frame": event.frame_start,
                "anchor": {
                    "i": pair.i,
                    "j": pair.j,
                    "frame_i": pair.frame_i,
                    "frame_j": pair.frame_j,
                },
                "prediction": TARGET_LABELS[prediction],
                "prediction_index": prediction,
                "hit": bool(hit),
                "lead_seconds": (
                    (event.frame_start - pair.frame_i) / common.FPS
                ),
                "status": "hit" if hit else "miss",
            })
    summary = {}
    for direction in (TARGET_LABELS[LEFT_INDEX], TARGET_LABELS[RIGHT_INDEX]):
        values = leads[direction]
        summary[direction] = {
            "events": total_events[direction],
            "scored": scored[direction],
            "hits": hits[direction],
            "uncovered": uncovered[direction],
            "hit_rate": (
                None if scored[direction] == 0
                else hits[direction] / scored[direction]
            ),
            "lead_seconds_median": float(np.median(values)) if values else None,
            "lead_seconds_min": float(np.min(values)) if values else None,
            "lead_seconds_max": float(np.max(values)) if values else None,
        }
    return {"summary": summary, "records": records}


def event_anchor_map(pairs: list[Pair], runs: dict[str, RunData],
                     indices: list[int]) -> dict[str, dict]:
    pair_lookup: dict[str, list[int]] = {}
    for index in indices:
        pair_lookup.setdefault(pairs[index].run_id, []).append(index)
    result = {}
    for run_id, run in runs.items():
        if run_id not in pair_lookup:
            continue
        for event in extract_turn_events(run):
            candidates = [
                index for index in pair_lookup[run_id]
                if event.start <= pairs[index].j < event.end
                and pairs[index].current_mask == 1
                and pairs[index].target_mask in (17, 33)
            ]
            if not candidates:
                continue
            anchor = min(
                candidates,
                key=lambda index: (
                    pairs[index].j - event.start,
                    pairs[index].i,
                ),
            )
            result[event.event_id] = {
                "event": event,
                "anchor_index": int(anchor),
                "candidates": candidates,
            }
    return result


def build_hard_pool(pairs: list[Pair], runs: dict[str, RunData],
                    train_indices: list[int],
                    predictions: np.ndarray) -> tuple[list[dict], dict]:
    prediction_by_index = {
        index: int(predictions[position])
        for position, index in enumerate(train_indices)
    }
    anchors = event_anchor_map(pairs, runs, train_indices)
    hard: dict[int, dict] = {}

    def add(index: int, event_id: str, kind: str) -> None:
        if index not in hard:
            hard[index] = {
                "pair_index": int(index),
                "event_id": event_id,
                "kind": kind,
                "target_index": int(TARGET_INDEX[pairs[index].target_mask]),
                "predicted_index": prediction_by_index.get(index),
            }

    counts = {
        "missed_turn_events": 0,
        "flipped_turn_events": 0,
        "correct_key_events": 0,
        "direction_flip_pairs": 0,
        "straight_false_positive_pairs": 0,
    }
    for event_id, info in anchors.items():
        event = info["event"]
        anchor_index = info["anchor_index"]
        predicted = prediction_by_index.get(anchor_index)
        if predicted == event.direction_index:
            counts["correct_key_events"] += 1
            add(anchor_index, event_id, "key_correct_turn")
        elif predicted == STRAIGHT_INDEX:
            counts["missed_turn_events"] += 1
            for index in info["candidates"][:4]:
                add(index, event_id, "hard_missed_turn")
        else:
            counts["flipped_turn_events"] += 1
            for index in info["candidates"][:4]:
                add(index, event_id, "hard_flipped_turn")

    for index in train_indices:
        pair = pairs[index]
        predicted = prediction_by_index[index]
        target = TARGET_INDEX[pair.target_mask]
        if target in (LEFT_INDEX, RIGHT_INDEX) and predicted in (
            LEFT_INDEX, RIGHT_INDEX
        ) and predicted != target:
            counts["direction_flip_pairs"] += 1
            add(index, f"{pair.run_id}:flip:{pair.frame_i}", "hard_flip_pair")
        if target == STRAIGHT_INDEX and predicted in (LEFT_INDEX, RIGHT_INDEX):
            counts["straight_false_positive_pairs"] += 1
            bucket = pair.frame_i // 180
            add(
                index,
                f"{pair.run_id}:fp:{bucket}:{TARGET_LABELS[predicted]}",
                "hard_straight_false_positive",
            )

    pool = list(hard.values())
    kinds = {}
    for row in pool:
        kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
    summary = {
        "counts": counts,
        "pool_size": len(pool),
        "pool_kinds": kinds,
        "events_in_pool": len({row["event_id"] for row in pool}),
        "runs_in_pool": len({pairs[row["pair_index"]].run_id for row in pool}),
    }
    return pool, summary


def transition_summary(y_true: np.ndarray, pred_a: np.ndarray,
                       pred_b: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=np.int64)
    pred_a = np.asarray(pred_a, dtype=np.int64)
    pred_b = np.asarray(pred_b, dtype=np.int64)
    correct_a = pred_a == y_true
    correct_b = pred_b == y_true
    left_right_flip = (
        ((pred_a == LEFT_INDEX) & (pred_b == RIGHT_INDEX))
        | ((pred_a == RIGHT_INDEX) & (pred_b == LEFT_INDEX))
    )
    categories = {
        "both_correct": int(np.sum(correct_a & correct_b)),
        "wrong_to_correct": int(np.sum(~correct_a & correct_b)),
        "correct_to_wrong": int(np.sum(correct_a & ~correct_b)),
        "left_right_flip": int(np.sum(left_right_flip)),
        "both_wrong_other": int(np.sum(~correct_a & ~correct_b & ~left_right_flip)),
    }
    per_true = {}
    for index, label in enumerate(TARGET_LABELS):
        mask = y_true == index
        per_true[label] = {
            "support": int(np.sum(mask)),
            "both_correct": int(np.sum(mask & correct_a & correct_b)),
            "wrong_to_correct": int(np.sum(mask & ~correct_a & correct_b)),
            "correct_to_wrong": int(np.sum(mask & correct_a & ~correct_b)),
            "left_right_flip": int(np.sum(mask & left_right_flip)),
        }
    return {"overall": categories, "per_true_class": per_true}


def write_csv(path: str | Path, rows: list[dict], fieldnames=None) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames,
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_json(path: str | Path, payload) -> Path:
    return common.write_json(path, payload)


def save_pairs(path: str | Path, pairs: list[Pair]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {
        "split": np.asarray([pair.split for pair in pairs]),
        "run_id": np.asarray([pair.run_id for pair in pairs]),
        "segment_id": np.asarray([pair.segment_id for pair in pairs], dtype=np.int64),
        "i": np.asarray([pair.i for pair in pairs], dtype=np.int64),
        "j": np.asarray([pair.j for pair in pairs], dtype=np.int64),
        "frame_i": np.asarray([pair.frame_i for pair in pairs], dtype=np.int64),
        "frame_j": np.asarray([pair.frame_j for pair in pairs], dtype=np.int64),
        "k": np.asarray([pair.k for pair in pairs], dtype=np.int64),
        "current_mask": np.asarray([pair.current_mask for pair in pairs], dtype=np.int64),
        "target_mask": np.asarray([pair.target_mask for pair in pairs], dtype=np.int64),
    }
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    temporary.replace(path)
    return path


def load_pairs(path: str | Path) -> list[Pair]:
    path = Path(path)
    with np.load(path, allow_pickle=False) as data:
        rows = zip(
            data["split"].tolist(),
            data["run_id"].tolist(),
            data["segment_id"].tolist(),
            data["i"].tolist(),
            data["j"].tolist(),
            data["frame_i"].tolist(),
            data["frame_j"].tolist(),
            data["k"].tolist(),
            data["current_mask"].tolist(),
            data["target_mask"].tolist(),
        )
        return [
            Pair(
                split=str(split),
                run_id=str(run_id),
                segment_id=int(segment),
                i=int(i),
                j=int(j),
                frame_i=int(frame_i),
                frame_j=int(frame_j),
                k=int(k),
                current_mask=int(current_mask),
                target_mask=int(target_mask),
            )
            for (split, run_id, segment, i, j, frame_i, frame_j, k,
                 current_mask, target_mask) in rows
        ]


def build_future_checkpoint(network, class_masks, training: dict, metrics: dict,
                            split: dict, extra: dict) -> dict:
    payload = {
        "format": "supervised_behavior_cloning_v1",
        "task": "future_action",
        "model_state": {
            key: value.detach().cpu()
            for key, value in network.state_dict().items()
        },
        "class_masks": [int(mask) for mask in class_masks],
        "class_labels": [common.mask_label(mask) for mask in class_masks],
        "observation_shape": list(common.OBSERVATION_SHAPE),
        "frame_size": list(common.FRAME_SIZE),
        "decision_frames": int(common.DECISION_FRAMES),
        "fps": float(common.FPS),
        "normalization": "uint8_div_255",
        "button_bits": dict(common.KEY_BITS),
        "driving_buttons": list(common.DRIVING_BUTTONS),
        "training": training,
        "metrics": metrics,
        "split": split,
    }
    payload.update(extra)
    return payload


def utc_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def seconds_text(k: int) -> str:
    return f"{k / common.FPS:.3f} s"


def finite_or_none(value):
    if value is None:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return value
