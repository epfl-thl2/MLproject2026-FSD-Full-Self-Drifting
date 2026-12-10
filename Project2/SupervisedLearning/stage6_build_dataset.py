"""Stage 6.1: derive supervised NPZ files from Stage 5.6 audited sources.

The script only reads Stage 5.4 raw sessions and Stage 4 split assets.  Outputs
are written to a separate Stage 6 directory, never into demonstrations/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

SUPERVISED = Path(__file__).resolve().parent
sys.path.insert(0, str(SUPERVISED))
sys.path.insert(0, str(SUPERVISED.parent / "ReinforceLearning" / "src"))

from src import common, dataset  # noqa: E402
from src.passive_recorder import compatible_action  # noqa: E402


STAGE5_6 = SUPERVISED / "stage5_6"
STAGE5_4 = SUPERVISED / "stage5_4"
STAGE4 = SUPERVISED / "stage4"
SOURCE_ROOTS = {
    "formal": STAGE5_4 / "formal_output" / "formal_human_racing_v1"
    / "session_20261207_151036",
    "validation": STAGE5_4 / "validation_output" / "recorder_validation_v2"
    / "session_20261207_153526",
}
CLASS_MASKS = (1, 17, 33)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def decode_field(name: str, raw: Any) -> int:
    if isinstance(raw, int):
        return int(raw)
    _address, dtype = common.rl_config.MEMORY_FIELDS[name]
    return int(common.observation.decode_value(bytes.fromhex(str(raw)), dtype))


def action_counts(values: np.ndarray) -> dict[str, int]:
    counter = Counter(int(value) for value in values)
    return {str(mask): int(counter.get(mask, 0)) for mask in CLASS_MASKS}


def lap_context(stats: dict[str, Any], frame: int) -> tuple[int | None, str | None]:
    for lap in stats["laps"]:
        start, end = lap["range"]
        if start <= frame <= end:
            return int(lap["lap_index"]), str(lap["kind"])
    return None, None


def derive_racing(candidate: dict[str, Any], root: Path, output: Path,
                  split: str) -> dict[str, Any]:
    expected = int(candidate["strict_compatible_samples"])
    expected_actions = dict(candidate["strict_actions"])
    start_frame, end_frame = (int(value) for value in candidate["source_range"])
    global_path = root / "frames.jsonl"
    screenshots = root / "screenshots"
    rows = load_jsonl(global_path)
    by_frame = {
        int(row["frame"]): row for row in rows
        if isinstance(row.get("keys"), int)
    }
    anchors = [
        frame for frame in sorted(by_frame)
        if start_frame <= frame <= end_frame and frame % 4 == 0
    ]
    if len(anchors) != int(candidate["driving_windows"]):
        raise ValueError(
            f"{split}: expected {candidate['driving_windows']} anchors, got {len(anchors)}"
        )

    images: list[np.ndarray] = []
    masks: list[int] = []
    frame_numbers: list[int] = []
    frame_ends: list[int] = []
    screenshot_hashes: list[str] = []
    telemetry: dict[str, list[int]] = {
        name: [] for name in ("speed", "lap", "cp", "time", "race_state",
                              "isGoingBackwards", "terrainType")
    }
    lap_indices: list[int] = []
    lap_kinds: list[str] = []
    segments: list[int] = []

    for frame in anchors:
        if frame + 3 > end_frame:
            continue
        keys = [int(by_frame[frame + offset]["keys"]) for offset in range(4)
                if frame + offset in by_frame]
        if len(keys) != 4 or len(set(keys)) != 1:
            continue
        mask = compatible_action(keys[0])
        if mask not in CLASS_MASKS:
            continue
        shot = screenshots / f"frame_{frame}.png"
        if not shot.exists():
            raise FileNotFoundError(shot)
        with __import__("PIL.Image", fromlist=["Image"]).open(shot) as image:
            rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
        gray = common.observation.resize_nearest(
            common.observation.rgb_to_gray(rgb), common.FRAME_SIZE
        )
        if gray.shape != common.OBSERVATION_SHAPE:
            raise ValueError(f"Unexpected observation shape {gray.shape} in {shot}")
        images.append(gray)
        masks.append(int(mask))
        frame_numbers.append(frame)
        frame_ends.append(frame + 3)
        screenshot_hashes.append(sha256(shot))
        row_telemetry = by_frame[frame].get("telemetry") or {}
        for name in telemetry:
            telemetry[name].append(decode_field(name, row_telemetry.get(name)))
        lap_index, lap_kind = lap_context(candidate, frame)
        if lap_index is None or lap_kind is None:
            raise ValueError(f"Frame {frame} has no lap context in Stage 5.6 stats")
        lap_indices.append(lap_index)
        lap_kinds.append(lap_kind)
        segments.append(int(telemetry["cp"][-1] // 4))

    frames_array = np.stack(images).astype(np.uint8)
    mask_array = np.asarray(masks, dtype=np.int64)
    if len(mask_array) != expected:
        raise ValueError(f"{split}: expected {expected} strict samples, got {len(mask_array)}")
    if action_counts(mask_array) != expected_actions:
        raise ValueError(
            f"{split}: action mismatch {action_counts(mask_array)} != {expected_actions}"
        )
    if np.unique(frame_numbers).size != len(frame_numbers):
        raise ValueError(f"{split}: duplicate frame anchors")

    payload = {
        "frames": frames_array,
        "masks": mask_array,
        "supervisable": np.ones(len(mask_array), dtype=np.bool_),
        "teacher_mask": np.ones(len(mask_array), dtype=np.bool_),
        "frame_numbers": np.asarray(frame_numbers, dtype=np.int64),
        "frame_ends": np.asarray(frame_ends, dtype=np.int64),
        "run_id": np.asarray(f"{split}_racing", dtype=str),
        "decision_frames": np.asarray(4, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "class_masks": np.asarray(CLASS_MASKS, dtype=np.int64),
        "collection_ids": np.asarray(
            [candidate["collection_id"]] * len(mask_array), dtype=str
        ),
        "session_ids": np.asarray(
            [candidate["session_id"]] * len(mask_array), dtype=str
        ),
        "parent_race_ids": np.asarray(
            [candidate["parent_race_id"]] * len(mask_array), dtype=str
        ),
        "data_sources": np.asarray(["racing_demonstration"] * len(mask_array), dtype=str),
        "splits": np.asarray([split] * len(mask_array), dtype=str),
        "tracks": np.asarray([candidate["track"]] * len(mask_array), dtype=str),
        "checkpoint_spans": np.asarray(
            [candidate["checkpoint_span"]] * len(mask_array), dtype=np.int64
        ),
        "lap_indices": np.asarray(lap_indices, dtype=np.int64),
        "lap_kinds": np.asarray(lap_kinds, dtype=str),
        "segments": np.asarray(segments, dtype=np.int64),
        "selection_statuses": np.asarray(
            [candidate["selection_status"]] * len(mask_array), dtype=str
        ),
        "screenshot_sha256": np.asarray(screenshot_hashes, dtype=str),
        "source_global_sha256": np.asarray(sha256(global_path), dtype=str),
    }
    for name, values in telemetry.items():
        payload[name] = np.asarray(values, dtype=np.int64)
    payload["cps"] = np.asarray(telemetry["cp"], dtype=np.int64)
    payload["times"] = np.asarray(telemetry["time"], dtype=np.int64)
    payload["laps"] = np.asarray(telemetry["lap"], dtype=np.int64)
    payload["speeds"] = np.asarray(telemetry["speed"], dtype=np.int64)
    payload["race_states"] = np.asarray(telemetry["race_state"], dtype=np.int64)

    temporary = output.with_name(output.name + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **payload)
    temporary.replace(output)

    return {
        "path": str(output.relative_to(SUPERVISED)),
        "samples": len(mask_array),
        "actions": action_counts(mask_array),
        "frames_sha256": sha256(output),
        "source_global_sha256": payload["source_global_sha256"].item(),
        "parent_race_ids": sorted(set(str(value) for value in payload["parent_race_ids"])),
        "parent_race_keys": sorted(set(
            f"{candidate['collection_id']}/{candidate['session_id']}/{value}"
            for value in payload["parent_race_ids"]
        )),
        "frame_range": [min(frame_numbers), max(frame_numbers)],
        "lap_counts": dict(Counter(lap_kinds)),
    }


def derive_legacy(output: Path) -> dict[str, Any]:
    split_payload = json.loads((STAGE4 / "split_manifest.json").read_text(encoding="utf-8"))
    episodes = split_payload.get("episodes", split_payload)
    train = [row for row in episodes if row.get("split") == "train"]
    paths = [(SUPERVISED / row["path"]).resolve() for row in train]
    if len(paths) != 22:
        raise ValueError(f"Expected 22 Stage 4 train runs, got {len(paths)}")
    dataset.assert_no_sealed_in_training(paths)

    frames: list[np.ndarray] = []
    masks: list[int] = []
    frame_numbers: list[int] = []
    run_ids: list[str] = []
    parent_race_ids: list[str] = []
    sources: list[str] = []
    for path in paths:
        run = dataset.load_run(path)
        count = len(run.masks)
        frames.append(run.frames)
        masks.extend(int(value) for value in run.masks)
        frame_numbers.extend(int(value) for value in run.frame_numbers)
        run_ids.extend([run.run_id] * count)
        row = next(item for item in train if (SUPERVISED / item["path"]).resolve() == path)
        parent_race_ids.extend([str(row.get("parent_race_id", ""))] * count)
        sources.extend([str(row.get("source", ""))] * count)

    frames_array = np.concatenate(frames).astype(np.uint8)
    mask_array = np.asarray(masks, dtype=np.int64)
    if len(mask_array) != 1947:
        raise ValueError(f"Expected 1947 legacy train samples, got {len(mask_array)}")
    if action_counts(mask_array) != {"1": 920, "17": 430, "33": 597}:
        raise ValueError(f"Legacy action mismatch: {action_counts(mask_array)}")
    payload = {
        "frames": frames_array,
        "masks": mask_array,
        "supervisable": np.ones(len(mask_array), dtype=np.bool_),
        "teacher_mask": np.ones(len(mask_array), dtype=np.bool_),
        "frame_numbers": np.asarray(frame_numbers, dtype=np.int64),
        "run_id": np.asarray("stage4_legacy_train_1947", dtype=str),
        "decision_frames": np.asarray(4, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "class_masks": np.asarray(CLASS_MASKS, dtype=np.int64),
        "legacy_run_ids": np.asarray(run_ids, dtype=str),
        "parent_race_ids": np.asarray(parent_race_ids, dtype=str),
        "data_sources": np.asarray(sources, dtype=str),
        "splits": np.asarray(["train"] * len(mask_array), dtype=str),
        "source_npz_sha256": np.asarray([sha256(path) for path in paths], dtype=str),
        "source_npz_paths": np.asarray([str(path) for path in paths], dtype=str),
    }
    temporary = output.with_name(output.name + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **payload)
    temporary.replace(output)
    return {
        "path": str(output.relative_to(SUPERVISED)),
        "samples": len(mask_array),
        "actions": action_counts(mask_array),
        "frames_sha256": sha256(output),
        "runs": len(paths),
        "by_source": dict(Counter(sources)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Stage 6.1 supervised NPZ files")
    parser.add_argument("--output-dir", default=str(SUPERVISED / "stage6" / "data"))
    args = parser.parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    stats = json.loads((STAGE5_6 / "CANDIDATE_DATA_STATS.json").read_text(encoding="utf-8"))

    before = {
        str(path): sha256(path)
        for root in SOURCE_ROOTS.values() for path in root.rglob("*")
        if path.is_file() and path.suffix in {".json", ".jsonl", ".png", ".lua"}
    }
    train = derive_racing(
        stats["training_candidate"], SOURCE_ROOTS["formal"],
        output_dir / "racing_train_1749.npz", "train",
    )
    validation = derive_racing(
        stats["held_out_validation_candidate"], SOURCE_ROOTS["validation"],
        output_dir / "racing_validation_975.npz", "validation",
    )
    legacy = derive_legacy(output_dir / "legacy_train_1947.npz")
    after = {
        str(path): sha256(path)
        for root in SOURCE_ROOTS.values() for path in root.rglob("*")
        if path.is_file() and path.suffix in {".json", ".jsonl", ".png", ".lua"}
    }
    if before != after:
        raise RuntimeError("Raw Stage 5.4 source files changed during dataset build")

    pool_actions = {
        str(mask): int(
            train["actions"].get(str(mask), 0) + legacy["actions"].get(str(mask), 0)
        )
        for mask in CLASS_MASKS
    }
    manifest = {
        "schema": "stage6_dataset_manifest_v1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "decision_interval_frames": 4,
        "observation_shape": list(common.OBSERVATION_SHAPE),
        "class_masks": list(CLASS_MASKS),
        "source_stats": str(STAGE5_6 / "CANDIDATE_DATA_STATS.json"),
        "files": {
            "racing_train": train, "racing_validation": validation,
            "legacy_train": legacy,
        },
        "recommended_training_pool": {
            "legacy_samples": legacy["samples"],
            "racing_samples": train["samples"],
            "total_samples": legacy["samples"] + train["samples"],
            "actions": pool_actions,
            "sampling_note": "Sampling weights are training-run configuration; "
                             "this manifest contains only source pairs.",
        },
        "integrity": {
            "raw_files_unchanged": before == after,
            "raw_file_count": len(before),
            "racing_parent_race_overlap": sorted(
                set(train["parent_race_keys"]) & set(validation["parent_race_keys"])
            ),
            "racing_train_split": "train",
            "racing_validation_split": "validation",
            "stage4_val_test_reused_for_training": False,
            "sealed_cases_in_training": False,
        },
    }
    target = output_dir / "dataset_manifest.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "manifest": str(target), "train": train["samples"],
        "validation": validation["samples"], "legacy": legacy["samples"],
        "raw_files_unchanged": before == after,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
