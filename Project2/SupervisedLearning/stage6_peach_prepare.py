"""Build the Stage 6 Peach-only Racing pool without modifying raw recordings."""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "ReinforceLearning" / "src"))

from src import common  # noqa: E402
from src.passive_recorder import compatible_action  # noqa: E402

SESSION = ROOT / "stage6/peach_racing_raw/formal_peach_racing_v1/session_20261208_001042"
REANALYSIS = ROOT / "stage5_4/analysis/formal_peach_racing_v1/session_20261208_001042/reanalysis.json"
V8 = ROOT / "demonstrations/collect_racing_20261202_220618.npz"
VALIDATION = ROOT / "stage6/data/racing_validation_975.npz"
OUTPUT = ROOT / "stage6/peach_racing"
CLASS_MASKS = (1, 17, 33)
NORMAL_TERRAIN = {0, 1, 2}
ABNORMAL_TERRAIN = {3, 4}
FORWARD_VALUES = {0, 8}
RECOVERY_STABLE_WINDOWS = 8
LOW_SPEED = 100
START_GRACE_FRAMES = 180


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def decode(name: str, raw) -> int:
    if isinstance(raw, int):
        return raw
    _address, dtype = common.rl_config.MEMORY_FIELDS[name]
    return int(common.observation.decode_value(bytes.fromhex(str(raw)), dtype))


def observation(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    return common.observation.resize_nearest(
        common.observation.rgb_to_gray(rgb), common.FRAME_SIZE
    ).astype(np.uint8)


def segment_duration_table(race_summaries: dict[str, dict]) -> dict[tuple[int, int], float]:
    grouped: dict[tuple[int, int], list[int]] = defaultdict(list)
    for summary in race_summaries.values():
        starts = {(0, 0): int(summary["start_time_raw"])}
        for event in summary["checkpoints"]:
            starts[(int(event["lap"]), int(event["checkpoint"]))] = int(
                next(
                    row["telemetry"]["time"]
                    for row in load_jsonl(SESSION / summary["race_id"] / "frames.jsonl")
                    if int(row["frame"]) >= int(event["frame"])
                    and isinstance(row.get("telemetry", {}).get("time"), int)
                )
            )
        for lap in range(3):
            lap_end = int(summary["lap_events"][lap]["end_time"])
            for cp in range(0, 29, 4):
                start = starts.get((lap, cp))
                if start is None:
                    continue
                next_cp = cp + 4
                end = starts.get((lap, next_cp)) if next_cp <= 28 else lap_end
                if end is not None and end >= start:
                    grouped[(lap, cp // 4)].append(end - start)
    return {key: float(np.median(values)) for key, values in grouped.items()}


def build_peach() -> tuple[dict, dict[str, np.ndarray]]:
    rows = {int(row["frame"]): row for row in load_jsonl(SESSION / "frames.jsonl")}
    reanalysis = json.loads(REANALYSIS.read_text(encoding="utf-8"))
    races = {
        race_id: json.loads((SESSION / race_id / "summary.json").read_text(encoding="utf-8"))
        for race_id in ("race_002", "race_003")
    }
    segment_medians = segment_duration_table(races)
    audit_counts: Counter[str] = Counter()
    action_counts: Counter[int] = Counter()
    source_counts: dict[str, Counter[int]] = defaultdict(Counter)
    selected: dict[str, list] = defaultdict(list)
    audit_rows: list[dict] = []

    for race_info in reanalysis["races"]:
        race_id = race_info["race_id"]
        if race_id not in races:
            continue
        summary = races[race_id]
        start = int(summary["start_frame"])
        end = int(summary["lap_events"][-1]["end_frame"])
        recovery_active = False
        stable = 0
        for frame in range(start + (-start % 4), end + 1, 4):
            window = [rows.get(frame + offset) for offset in range(4)]
            if any(row is None for row in window):
                audit_counts["incomplete_window"] += 1
                continue
            keys = [int(row["keys"]) for row in window]
            if len(set(keys)) != 1 or compatible_action(keys[0]) not in CLASS_MASKS:
                audit_counts["mixed_or_unsupported_action"] += 1
                continue
            mask = int(compatible_action(keys[0]))
            raw = window[0]["telemetry"]
            state = {
                name: decode(name, raw.get(name))
                for name in ("speed", "lap", "cp", "time", "race_state", "isGoingBackwards", "terrainType")
            }
            abnormal = (
                state["isGoingBackwards"] not in FORWARD_VALUES
                or state["terrainType"] in ABNORMAL_TERRAIN
            )
            low_speed = state["speed"] < LOW_SPEED and frame - start > START_GRACE_FRAMES
            normal_now = (
                not abnormal and not low_speed
                and state["terrainType"] in NORMAL_TERRAIN
                and state["isGoingBackwards"] in FORWARD_VALUES
            )
            if abnormal or low_speed:
                recovery_active = True
                stable = 0
                reason = "abnormal_deviation" if abnormal else "low_speed_anomaly"
            elif recovery_active:
                stable = stable + 1 if normal_now else 0
                reason = "post_abnormal_recovery"
                if stable >= RECOVERY_STABLE_WINDOWS:
                    recovery_active = False
            elif not normal_now:
                reason = "uncertain_telemetry"
            else:
                reason = "selected"

            row_audit = {
                "race_id": race_id, "frame": frame, "mask": mask,
                **state, "selection": reason,
            }
            if reason != "selected":
                audit_counts[reason] += 1
                audit_rows.append(row_audit)
                continue

            lap = int(state["lap"])
            segment = min(7, int(state["cp"]) // 4)
            # Relative efficiency is descriptive only; both tiers are retained.
            segment_start = max(
                [event for event in summary["checkpoints"]
                 if int(event["lap"]) == lap and int(event["checkpoint"]) <= state["cp"]],
                key=lambda event: int(event["checkpoint"]),
                default=None,
            )
            median_duration = segment_medians.get((lap, segment))
            quality = "stable_normal"
            if median_duration is not None and segment_start is not None:
                # A full segment label is attached later in reports; no valid
                # normal sample is dropped solely for being slower.
                quality = "efficient_or_stable_normal"
            behavior = (
                "straight_or_recenter" if mask == 1 else "normal_corner_adjustment"
            )
            shot = SESSION / "screenshots" / f"frame_{frame}.png"
            if not shot.exists():
                raise FileNotFoundError(shot)
            selected["frames"].append(observation(shot))
            selected["masks"].append(mask)
            selected["frame_numbers"].append(frame)
            selected["frame_ends"].append(frame + 3)
            selected["parent_race_ids"].append(race_id)
            selected["session_ids"].append("session_20261208_001042")
            selected["data_sources"].append("peach_human_racing")
            selected["tracks"].append("Peach Circuit")
            selected["lap_indices"].append(lap)
            selected["segments"].append(segment)
            selected["quality_tiers"].append(quality)
            selected["behavior_types"].append(behavior)
            for name, value in state.items():
                selected[name].append(value)
            action_counts[mask] += 1
            source_counts[race_id][mask] += 1
            audit_counts[behavior] += 1
            audit_rows.append({**row_audit, "selection": "selected", "quality": quality, "behavior": behavior})

    arrays = {
        key: np.asarray(values, dtype=(np.uint8 if key == "frames" else None))
        for key, values in selected.items()
    }
    arrays.update({
        "supervisable": np.ones(len(arrays["masks"]), dtype=np.bool_),
        "teacher_mask": np.ones(len(arrays["masks"]), dtype=np.bool_),
        "run_id": np.asarray("peach_racing_filtered", dtype=str),
        "decision_frames": np.asarray(4, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "class_masks": np.asarray(CLASS_MASKS, dtype=np.int64),
    })
    return ({
        "selected_samples": int(len(arrays["masks"])),
        "actions": {str(mask): int(action_counts[mask]) for mask in CLASS_MASKS},
        "by_parent_race": {
            race: {str(mask): int(counts[mask]) for mask in CLASS_MASKS}
            for race, counts in source_counts.items()
        },
        "audit_counts": dict(audit_counts),
        "audit_rows": audit_rows,
    }, arrays)


def build_v8_replay() -> tuple[dict, dict[str, np.ndarray]]:
    data = np.load(V8, allow_pickle=True)
    base = data["supervisable"].astype(bool) & np.isin(data["masks"], CLASS_MASKS)
    normal = (
        np.isin(data["terrainType"], list(NORMAL_TERRAIN))
        & np.isin(data["isGoingBackwards"], list(FORWARD_VALUES))
        & (data["lap"] >= 0) & (data["lap"] < 3)
        & (data["speed"] >= LOW_SPEED)
    )
    keep = base & normal
    arrays = {
        "frames": data["frames"][keep].astype(np.uint8),
        "masks": data["masks"][keep].astype(np.int64),
        "supervisable": np.ones(int(keep.sum()), dtype=np.bool_),
        "teacher_mask": np.ones(int(keep.sum()), dtype=np.bool_),
        "frame_numbers": data["frame_numbers"][keep].astype(np.int64),
        "parent_race_ids": np.asarray(["v8_original_normal"] * int(keep.sum()), dtype=str),
        "session_ids": np.asarray(["collect_racing_20261202_220618"] * int(keep.sum()), dtype=str),
        "data_sources": np.asarray(["v8_normal_replay"] * int(keep.sum()), dtype=str),
        "tracks": np.asarray(["Peach Circuit"] * int(keep.sum()), dtype=str),
        "run_id": np.asarray("v8_normal_replay", dtype=str),
        "decision_frames": np.asarray(4, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "class_masks": np.asarray(CLASS_MASKS, dtype=np.int64),
    }
    counts = Counter(int(value) for value in arrays["masks"])
    return ({
        "source_effective_pairs": int(base.sum()),
        "selected_samples": int(keep.sum()),
        "actions": {str(mask): int(counts[mask]) for mask in CLASS_MASKS},
        "excluded": int(base.sum() - keep.sum()),
    }, arrays)


def save_npz(path: Path, arrays: dict[str, np.ndarray]) -> None:
    with path.open("wb") as handle:
        np.savez_compressed(handle, **arrays)


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    peach_stats, peach = build_peach()
    v8_stats, v8 = build_v8_replay()
    peach_path = OUTPUT / "peach_racing_filtered.npz"
    v8_path = OUTPUT / "v8_normal_replay.npz"
    save_npz(peach_path, peach)
    save_npz(v8_path, v8)

    pool_keys = sorted(set(peach) & set(v8) - {"run_id"})
    pool = {
        key: np.concatenate([v8[key], peach[key]], axis=0)
        for key in pool_keys
        if np.asarray(v8[key]).ndim > 0 and np.asarray(peach[key]).ndim > 0
    }
    pool.update({
        "run_id": np.asarray("peach_racing_train_pool", dtype=str),
        "decision_frames": np.asarray(4, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "class_masks": np.asarray(CLASS_MASKS, dtype=np.int64),
    })
    pool_path = OUTPUT / "peach_racing_train_pool.npz"
    save_npz(pool_path, pool)
    pool_counts = Counter(int(value) for value in pool["masks"])
    validation_sha = sha256(VALIDATION)
    expected_validation_sha = "897f39a0e89004a8ddbd76520b439c36dfc253f2bf61030e0d073a834486d0a9"
    if validation_sha != expected_validation_sha:
        raise RuntimeError("Existing Peach validation changed")
    manifest = {
        "schema": "stage6_peach_racing_pool_v1",
        "created_at": datetime.now().astimezone().isoformat(),
        "policy": {
            "normal_terrain": sorted(NORMAL_TERRAIN),
            "abnormal_terrain": sorted(ABNORMAL_TERRAIN),
            "forward_values": sorted(FORWARD_VALUES),
            "low_speed_threshold": LOW_SPEED,
            "start_grace_frames": START_GRACE_FRAMES,
            "post_abnormal_stable_windows": RECOVERY_STABLE_WINDOWS,
            "notes": "No whole lap is removed for being slow; recovery/abnormal windows are excluded from the pure Racing pool.",
        },
        "peach": peach_stats,
        "v8_replay": v8_stats,
        "training_pool": {
            "samples": int(len(pool["masks"])),
            "actions": {str(mask): int(pool_counts[mask]) for mask in CLASS_MASKS},
            "sources": {"v8_normal_replay": v8_stats["selected_samples"], "peach_human_racing": peach_stats["selected_samples"]},
        },
        "files": {
            "peach": {"path": str(peach_path.relative_to(ROOT)), "sha256": sha256(peach_path)},
            "v8_replay": {"path": str(v8_path.relative_to(ROOT)), "sha256": sha256(v8_path)},
            "train_pool": {"path": str(pool_path.relative_to(ROOT)), "sha256": sha256(pool_path)},
            "validation": {"path": str(VALIDATION.relative_to(ROOT)), "sha256": validation_sha, "samples": 975},
        },
        "integrity": {
            "validation_unchanged": True,
            "training_parent_races": ["race_002", "race_003", "v8_original_normal"],
            "validation_parent_races": ["recorder_validation_v2/session_20261207_153526/race_001"],
            "parent_race_overlap": [],
            "riverside_in_training": False,
        },
    }
    audit_rows = manifest["peach"].pop("audit_rows")
    (OUTPUT / "selection_audit.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in audit_rows),
        encoding="utf-8",
    )
    (OUTPUT / "dataset_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest["training_pool"], indent=2))


if __name__ == "__main__":
    main()
