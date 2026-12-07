"""Run-based dataset loading and splitting for behavior cloning.

Adjacent frames are extremely similar.  Splitting them randomly would leak
near-duplicates into the test set and make offline accuracy meaningless, so all
splits are made over whole recording runs.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import common


@dataclass
class Run:
    path: Path
    run_id: str
    frames: np.ndarray
    masks: np.ndarray
    frame_numbers: np.ndarray
    extrema: dict


def _as_scalar(value, default=None):
    if value is None:
        return default
    array = np.asarray(value)
    if array.ndim == 0:
        item = array.item()
        return item.decode() if isinstance(item, bytes) else item
    if array.size == 1:
        item = array.reshape(-1)[0]
        return item.decode() if isinstance(item, bytes) else item
    return default


NON_TRAINING_OUTCOMES = {"archive", "failure"}
NON_TRAINING_DIRS = {"archive", "archives", "failure", "failures"}


def _manifest_outcome(path: Path) -> str | None:
    """Read the Stage 3 outcome marker from the sidecar manifest, if present."""
    manifest = path.with_suffix(".manifest.json")
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    outcome = payload.get("outcome")
    return str(outcome).lower() if outcome is not None else None


def is_training_run(path: str | Path) -> bool:
    """False for archived / failed runs, regardless of their directory.

    Stage 3 N failures and protective-termination archives are kept for
    analysis only.  A collection root passed to the ordinary ``--data`` entry
    must not silently pull those files into training.
    """
    path = Path(path)
    if any(part.lower() in NON_TRAINING_DIRS for part in path.parts):
        return False
    return _manifest_outcome(path) not in NON_TRAINING_OUTCOMES


def discover_runs(paths) -> list[Path]:
    """Expand files and directories into a sorted list of .npz runs."""
    if paths is None:
        candidates = [common.DEMONSTRATION_DIR]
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
            raise FileNotFoundError(f"Demonstration path not found: {path}")
    # Preserve deterministic order, drop duplicates, and never hand archived
    # or failed Stage 3 runs to any training entry point.
    unique = {str(path.resolve()): path for path in found if is_training_run(path)}
    return [unique[key] for key in sorted(unique)]


def discover_stage3_runs(collection_roots=None) -> list[Path]:
    """Discover Stage 3 human-correction success NPZs for Stage 4 fine-tuning.

    Only ``success`` directories are scanned (recursively).  A single-file
    argument is accepted only when its manifest marks ``outcome=success``;
    archived / failed files and arbitrary root-level NPZs are excluded.
    ``load_run`` then applies the ``supervisable`` filter and the
    Observation–Action alignment / action-space checks.
    """
    if collection_roots is None:
        roots: list = [common.DEMONSTRATION_DIR]
    elif isinstance(collection_roots, (str, Path)):
        roots = [collection_roots]
    else:
        roots = list(collection_roots)

    found: list[Path] = []
    for root in roots:
        root = Path(root)
        if root.is_file():
            if root.suffix == ".npz" and _manifest_outcome(root) == "success":
                found.append(root)
            continue
        if not root.is_dir():
            raise FileNotFoundError(f"Stage 3 collection root not found: {root}")
        for success_dir in sorted(root.rglob("success")):
            if success_dir.is_dir():
                found.extend(sorted(
                    path for path in success_dir.glob("*.npz")
                    if is_training_run(path)
                ))

    # Deterministic order and duplicate-free (by resolved path).
    unique = {str(path.resolve()): path for path in found if is_training_run(path)}
    return [unique[key] for key in sorted(unique)]


def load_run(path: str | Path) -> Run:
    path = Path(path)
    with np.load(path, allow_pickle=False) as data:
        if "frames" not in data or "masks" not in data:
            raise ValueError(
                f"{path} is not a supervised run: expected 'frames' and 'masks'. "
                "Old ReinforceLearning teacher files store flat action indices "
                "and cannot be used directly."
            )
        frames = np.asarray(data["frames"], dtype=np.uint8)
        masks = np.asarray(data["masks"], dtype=np.int64)
        if "frame_numbers" in data:
            frame_numbers = np.asarray(data["frame_numbers"], dtype=np.int64)
        elif "frame_starts" in data:
            frame_numbers = np.asarray(data["frame_starts"], dtype=np.int64)
        else:
            frame_numbers = np.arange(len(masks), dtype=np.int64)
        run_id = _as_scalar(data["run_id"] if "run_id" in data else None, path.stem)
        # Stage 2 collect.py files carry a ``supervisable`` bool array that is
        # True only for teacher steps whose mask is in the V8 action table and
        # was not rewritten by the steering limiter.  When present, it is the
        # authoritative filter for V8 supervision labels.  Old DAgger files
        # only have ``teacher_mask`` — fall back to it for backward
        # compatibility so existing training pipelines are unchanged.
        if "supervisable" in data:
            label_filter = np.asarray(data["supervisable"], dtype=np.bool_)
        elif "teacher_mask" in data:
            label_filter = np.asarray(data["teacher_mask"], dtype=np.bool_)
        else:
            label_filter = None
        if label_filter is not None:
            if len(label_filter) != len(masks):
                raise ValueError(
                    f"{path} filter array length {len(label_filter)} does not match "
                    f"{len(masks)} samples"
                )
            frames = frames[label_filter]
            masks = masks[label_filter]
            frame_numbers = frame_numbers[label_filter]
        if np.any(masks < 0):
            raise ValueError(f"{path} contains negative key masks")
        # Only driving bits are part of the supervised action table.  This also
        # keeps labels unique if an external file accidentally stored a menu
        # or Select bit alongside a driving key.
        masks = np.bitwise_and(masks, common.DRIVING_MASK).astype(np.int64)
        extrema = {}
        for name in ("speeds", "laps", "cps", "times", "race_states"):
            if name in data:
                values = np.asarray(data[name])
                if label_filter is not None and values.shape[:1] == label_filter.shape:
                    values = values[label_filter]
                if values.size:
                    extrema[name] = {
                        "min": int(np.min(values)),
                        "max": int(np.max(values)),
                    }
    if frames.ndim != 3 or frames.shape[0] != masks.shape[0]:
        raise ValueError(
            f"{path} has inconsistent frames {frames.shape} and masks {masks.shape}"
        )
    if frames.shape[1:] != common.OBSERVATION_SHAPE:
        raise ValueError(
            f"{path} frame shape {frames.shape[1:]} does not match "
            f"{common.OBSERVATION_SHAPE}"
        )
    return Run(
        path=path,
        run_id=str(run_id),
        frames=frames,
        masks=masks,
        frame_numbers=frame_numbers,
        extrema=extrema,
    )


def is_correction_run(run_id: str) -> bool:
    """Whether a run is a targeted recovery/DAgger/Stage 2 correction run."""
    lowered = str(run_id).lower()
    return (
        lowered.startswith("dagger")
        or lowered.startswith("collect")
        or lowered.startswith("recovery")
        or "correction" in lowered
        or "recovery" in lowered
    )


def _load_case_id_from_npz(path: str | Path) -> str | None:
    """Read the case_id stored inside an NPZ, if any."""
    try:
        with np.load(Path(path), allow_pickle=False) as data:
            if "case_ids" in data.files:
                ids = data["case_ids"]
                if ids.size > 0:
                    return str(ids[0])
    except Exception:
        pass
    return None


def assert_no_sealed_in_training(paths) -> None:
    """Raise if any NPZ in the list belongs to a sealed-test case.

    Sealed-test cases must never enter the training split.  This check
    inspects both the run_id and the ``case_ids`` array stored inside each
    NPZ manifest.
    """
    for path in discover_runs(paths):
        run_id = load_run_id(path)
        case_id = _load_case_id_from_npz(path)
        for identifier in (run_id, case_id):
            if identifier and "sealed" in str(identifier).lower():
                raise ValueError(
                    f"Sealed-test case '{identifier}' found in {path}. "
                    "Sealed-test data must never enter the training split."
                )


def split_runs(
    paths,
    val_runs: int = 2,
    test_runs: int = 2,
    train_run_ids=None,
    val_run_ids=None,
    test_run_ids=None,
) -> dict[str, list[Path]]:
    """Split whole runs into train/val/test.

    By default the sorted last two normal runs become test, the previous two
    become validation and the rest are training.  DAgger/correction runs
    (run ids beginning with ``dagger`` or containing ``correction``) always go
    to training so validation and test keep the natural driving distribution.
    Explicit run ids override this.  The order is deterministic so the same
    twelve recordings always produce the same split and the reported test score
    is not selected by chance.
    """
    paths = discover_runs(paths)
    if not paths:
        raise FileNotFoundError(
            "No .npz demonstration runs found. Record at least three runs with "
            "record.py before training."
        )
    by_id = {load_run_id(path): path for path in paths}
    if len(by_id) != len(paths):
        raise ValueError("Duplicate run ids found across demonstration files")

    def resolve_explicit(values):
        if not values:
            return []
        missing = [value for value in values if value not in by_id]
        if missing:
            raise ValueError(
                f"Unknown run id(s): {missing}. Available: {sorted(by_id)}"
            )
        return [by_id[value] for value in values]

    explicit_train = resolve_explicit(train_run_ids)
    explicit_val = resolve_explicit(val_run_ids)
    explicit_test = resolve_explicit(test_run_ids)
    ordered_ids = sorted(by_id)
    ordered_paths = [by_id[run_id] for run_id in ordered_ids]

    if explicit_val or explicit_test:
        test = explicit_test
        val = explicit_val
        reserved = {str(path.resolve()) for path in test + val}
        train = explicit_train or [
            path for path in ordered_paths
            if str(path.resolve()) not in reserved
        ]
    else:
        if val_runs < 0 or test_runs < 0:
            raise ValueError("val_runs and test_runs must be non-negative")

        correction_paths = [
            path for run_id, path in zip(ordered_ids, ordered_paths)
            if is_correction_run(run_id)
        ]
        normal_paths = [
            path for run_id, path in zip(ordered_ids, ordered_paths)
            if not is_correction_run(run_id)
        ]
        if (
            correction_paths
            and val_runs + test_runs < len(normal_paths)
            and len(normal_paths) > val_runs + test_runs
        ):
            test = normal_paths[-test_runs:] if test_runs else []
            remaining = normal_paths[:len(normal_paths) - len(test)]
            val = remaining[-val_runs:] if val_runs else []
            train = remaining[:len(remaining) - len(val)] + correction_paths
        else:
            if val_runs + test_runs >= len(paths):
                raise ValueError(
                    f"Need at least one training run: {len(paths)} run(s) found, "
                    f"but {val_runs} validation + {test_runs} test were requested. "
                    "Record more runs or pass --val-runs/--test-runs explicitly."
                )
            test = ordered_paths[-test_runs:] if test_runs else []
            remaining = ordered_paths[:len(ordered_paths) - len(test)]
            val = remaining[-val_runs:] if val_runs else []
            train = remaining[:len(remaining) - len(val)]

    overlap = (
        {str(path.resolve()) for path in train}
        & {str(path.resolve()) for path in val + test}
    )
    if overlap:
        raise ValueError(f"Runs appear in more than one split: {sorted(overlap)}")
    if not train:
        raise ValueError("Training split is empty")
    # Sealed-test protection: no sealed case may enter the training split.
    assert_no_sealed_in_training(train)
    return {"train": train, "val": val, "test": test}


def load_run_id(path: str | Path) -> str:
    path = Path(path)
    if path.suffix == ".npz":
        with np.load(path, allow_pickle=False) as data:
            if "run_id" in data:
                value = _as_scalar(data["run_id"], path.stem)
                if value:
                    return str(value)
    return path.stem


def category_of(mask: int) -> str:
    """Coarse category used by the required left/right/recenter/release report."""
    mask = int(mask)
    left = bool(mask & (1 << common.KEY_BITS["left"]))
    right = bool(mask & (1 << common.KEY_BITS["right"]))
    if mask == 0:
        return "release"
    if left and not right:
        return "left"
    if right and not left:
        return "right"
    if mask == (1 << common.KEY_BITS["a"]):
        return "recenter"
    return "other"


def class_table(masks: np.ndarray) -> list[int]:
    """Return the legal label set: every mask that occurred in training."""
    return [int(value) for value in np.unique(np.asarray(masks, dtype=np.int64))]
