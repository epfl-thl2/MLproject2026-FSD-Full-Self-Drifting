"""Paired (current frame, held action, future frame) dataset for the predictor.

One file = one sample: the same anchor's ``image_t`` and the ``t + HORIZON``
frame captured while the recorded key mask was held.  Splits are done over whole
source runs (never over frames) so a start frame and its future frame can never
leak across train/validation/test.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

from . import common, dataset, predictor


def discover_pair_files(paths) -> list[Path]:
    if paths is None:
        candidates = [common.DEMONSTRATION_DIR / "pairs"]
    elif isinstance(paths, (str, Path)):
        candidates = [paths]
    else:
        candidates = list(paths)
    found: list[Path] = []
    for candidate in candidates:
        path = Path(candidate)
        if path.is_dir():
            found.extend(sorted(path.glob("*.npz")))
        elif path.is_file():
            found.append(path)
        else:
            raise FileNotFoundError(f"Pair path not found: {path}")
    unique = {str(path.resolve()): path for path in found}
    return [unique[key] for key in sorted(unique)]


def _scalar(value, default=None):
    if value is None:
        return default
    array = np.asarray(value)
    if array.ndim == 0 or array.size == 1:
        item = array.reshape(-1)[0]
        return item.decode() if isinstance(item, bytes) else item
    return default


def load_pair(path) -> dict:
    path = Path(path)
    with np.load(path, allow_pickle=False) as data:
        image_t = np.asarray(data["image_t"], dtype=np.uint8)
        image_target = np.asarray(data["image_target"], dtype=np.uint8)
        mask = int(data["mask"])
        frame_t = int(data["frame_t"]) if "frame_t" in data else -1
        frame_target = int(data["frame_target"]) if "frame_target" in data else -1
        held_updates = int(data["held_updates"]) if "held_updates" in data else -1
        run_id = _scalar(data["run_id"] if "run_id" in data else None, path.stem)
        anchor_id = _scalar(data["anchor_id"] if "anchor_id" in data else None,
                            path.stem)
        branch_id = _scalar(data["branch_id"] if "branch_id" in data else None, "")
        generation = int(data["generation"]) if "generation" in data else -1
        segment = _scalar(data["segment"] if "segment" in data else None, "")
    if image_t.shape != common.OBSERVATION_SHAPE:
        raise ValueError(
            f"{path} image_t shape {image_t.shape} != {common.OBSERVATION_SHAPE}"
        )
    if image_target.shape != common.OBSERVATION_SHAPE:
        raise ValueError(
            f"{path} image_target shape {image_target.shape} != "
            f"{common.OBSERVATION_SHAPE}"
        )
    return {
        "path": path,
        "image_t": image_t,
        "image_target": image_target,
        "mask": mask,
        "frame_t": frame_t,
        "frame_target": frame_target,
        "held_updates": held_updates,
        "run_id": str(run_id),
        "anchor_id": str(anchor_id),
        "branch_id": str(branch_id),
        "generation": generation,
        "segment": str(segment),
    }


def load_pairs(paths) -> list[dict]:
    return [load_pair(path) for path in discover_pair_files(paths)]


def split_pairs(paths, val_runs: int = 2, test_runs: int = 2):
    """Split pair files by whole run id (sorted; last runs are test/val)."""
    files = discover_pair_files(paths)
    by_run: dict[str, list[Path]] = {}
    for path in files:
        run_id = _run_id(path)
        by_run.setdefault(run_id, []).append(path)
    ordered = sorted(by_run)
    if val_runs + test_runs >= len(ordered):
        raise ValueError(
            f"Need at least one training run: {len(ordered)} run(s), "
            f"val={val_runs}, test={test_runs}"
        )
    test_ids = ordered[-test_runs:] if test_runs else []
    remaining = ordered[:len(ordered) - len(test_ids)]
    val_ids = remaining[-val_runs:] if val_runs else []
    train_ids = remaining[:len(remaining) - len(val_ids)]
    return {
        "train": _flatten(by_run, train_ids),
        "val": _flatten(by_run, val_ids),
        "test": _flatten(by_run, test_ids),
        "train_ids": train_ids,
        "val_ids": val_ids,
        "test_ids": test_ids,
    }


def _run_id(path: Path) -> str:
    return load_pair(path)["run_id"]


def _flatten(by_run, run_ids) -> list[Path]:
    return [path for run_id in run_ids for path in by_run[run_id]]


class FramePairDataset(Dataset):
    def __init__(self, paths):
        self.samples = [load_pair(path) for path in paths]
        if not self.samples:
            raise ValueError("FramePairDataset needs at least one pair")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int):
        sample = self.samples[index]
        image_t = torch.from_numpy(
            np.ascontiguousarray(sample["image_t"])
        ).to(dtype=torch.float32).div_(255.0).unsqueeze_(0)
        image_target = torch.from_numpy(
            np.ascontiguousarray(sample["image_target"])
        ).to(dtype=torch.float32).div_(255.0).unsqueeze_(0)
        action = torch.from_numpy(
            np.ascontiguousarray(predictor.encode_mask(sample["mask"]))
        )
        return image_t, action, image_target

    def run_ids(self) -> list[str]:
        return [sample["run_id"] for sample in self.samples]


def split_future_runs(paths, val_runs: int = 2, test_runs: int = 2):
    """Whole-run split for frame-only future pairs."""
    split = dataset.split_runs(paths, val_runs=val_runs, test_runs=test_runs)
    runs = {
        name: [dataset.load_run(path) for path in split[name]]
        for name in ("train", "val", "test")
    }
    return runs, split


class FrameFutureDataset(Dataset):
    """Frame-only (I_t -> I_t+k) pairs built from recorded runs.

    No mask/action condition: for each start frame it picks the nearest later
    frame whose spacing is within ``tolerance`` of ``horizon``.
    """

    def __init__(self, runs, horizon: int, tolerance: int = 2,
                 stride: int = 4):
        self.runs = runs
        self.samples = []
        for run_index, run in enumerate(runs):
            frame_numbers = run.frame_numbers.astype(np.int64)
            count = len(frame_numbers)
            for start in range(0, count, max(1, stride)):
                target = int(frame_numbers[start]) + int(horizon)
                j0 = int(np.searchsorted(
                    frame_numbers, target - tolerance, side="left"
                ))
                best = None
                for candidate in (j0, j0 + 1, j0 + 2):
                    if start < candidate < count:
                        error = abs(int(frame_numbers[candidate]) - target)
                        if best is None or error < best[1]:
                            best = (candidate, error)
                if best is not None and best[1] <= tolerance:
                    self.samples.append((
                        run_index, start, best[0],
                        int(frame_numbers[best[0]]) - int(frame_numbers[start]),
                    ))
        if not self.samples:
            raise ValueError("No frame-only pairs for this split/horizon")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int):
        run_index, start, target, _delta = self.samples[index]
        run = self.runs[run_index]
        image_t = torch.from_numpy(
            np.ascontiguousarray(run.frames[start])
        ).to(dtype=torch.float32).div_(255.0).unsqueeze_(0)
        image_target = torch.from_numpy(
            np.ascontiguousarray(run.frames[target])
        ).to(dtype=torch.float32).div_(255.0).unsqueeze_(0)
        return image_t, image_target

    def deltas(self):
        return [sample[3] for sample in self.samples]
