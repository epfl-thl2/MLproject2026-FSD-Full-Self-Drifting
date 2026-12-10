"""Data selection orchestration: classify, deduplicate and version samples."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from . import common
from src import common as sl_common
from src import passive_recorder


TELEMETRY_FIELDS = (
    "speed", "lap", "cp", "time", "race_state", "place",
    "isGoingBackwards", "terrainType",
)


def _decode_row(row: dict[str, Any]) -> dict[str, Any]:
    telemetry = dict(row.get("telemetry") or {})
    out: dict[str, Any] = {
        "frame": int(row.get("frame", -1)),
        "keys": int(row.get("keys", 0) or 0),
        "track": telemetry.get("track"),
        "courseType": telemetry.get("courseType"),
    }
    for name in TELEMETRY_FIELDS:
        out[name] = passive_recorder.decode_telemetry(name, telemetry.get(name))
    return out


def _progress(state: dict[str, Any], span: int | None) -> int | None:
    lap, cp = state.get("lap"), state.get("cp")
    if not isinstance(lap, int) or not isinstance(cp, int):
        return None
    if lap == passive_recorder.PRESTART_LAP:
        lap = 0
    if lap < 0 or cp < 0:
        return None
    if not span:
        return None
    return lap * int(span) + cp


def _track_rule(rules: dict[str, Any], name: str) -> dict[str, Any]:
    return dict(rules.get("track_registry", {}).get(name, {}))


def _recovery_evidence(start_frame: int, row_by_frame: dict[int, dict[str, Any]],
                       start_state: dict[str, Any], track: dict[str, Any],
                       rules: dict[str, Any], span: int | None) -> tuple[bool, list[str]]:
    rule = _track_rule(rules, track["track_name"])
    window = int(rule.get("recovery_window_frames", 480))
    stable_required = int(rule.get("stable_recovery_frames", 120))
    progress_units = int(rule.get("recovery_progress_units", 1))
    start_progress = _progress(start_state, span)
    if start_progress is None:
        return False, ["missing progress basis for recovery evidence"]
    drivable = set(rule.get("drivable_terrain", []))
    forward = set(rule.get("forward_values", []))
    speed_threshold = int(rule.get("low_speed_threshold", 100))
    stable = 0
    for frame in range(start_frame + 1, start_frame + window + 1):
        row = row_by_frame.get(frame)
        if row is None:
            break
        state = _decode_row(row)
        progress = _progress(state, span)
        ok = (
            state.get("terrainType") in drivable
            and state.get("isGoingBackwards") in forward
            and isinstance(state.get("speed"), int)
            and state["speed"] >= speed_threshold
            and progress is not None
            and progress >= start_progress + progress_units
        )
        stable = stable + 1 if ok else 0
        if stable >= stable_required:
            return True, [
                f"stable forward recovery for {stable} frames",
                "control source = human passive recording",
            ]
    return False, ["no verified post-abnormal forward recovery window"]


def classify_sample(anchor: dict[str, Any], row_by_frame: dict[int, dict[str, Any]],
                    screenshot_dir: Path, track: dict[str, Any],
                    rules: dict[str, Any], data_source: str) -> dict[str, Any]:
    """Classify one decision anchor into Racing / Recovery / Invalid / Uncertain."""
    frame = int(anchor["frame"])
    reasons: list[str] = []
    interval = int(rules.get("decision_interval_frames", 4))
    window = [row_by_frame.get(frame + offset) for offset in range(interval)]
    if any(row is None for row in window):
        return {"category": "Invalid", "reasons": ["incomplete action window"]}
    keys = [int(row.get("keys", 0) or 0) for row in window]
    if len(set(keys)) != 1:
        return {"category": "Invalid", "reasons": ["mixed action window"]}
    mask = passive_recorder.compatible_action(keys[0])
    if mask not in {int(value) for value in rules.get("action_masks", [1, 17, 33])}:
        return {"category": "Invalid", "reasons": ["unsupported action"]}
    screenshot = screenshot_dir / f"frame_{frame}.png"
    if not screenshot.exists():
        return {"category": "Invalid", "reasons": ["missing screenshot"]}
    try:
        with Image.open(screenshot) as image:
            image.verify()
    except Exception:
        return {"category": "Invalid", "reasons": ["unreadable screenshot"]}

    state = _decode_row(anchor)
    if any(state.get(name) is None for name in TELEMETRY_FIELDS):
        return {"category": "Uncertain", "reasons": ["incomplete telemetry"]}
    if not track.get("training_eligible"):
        return {
            "category": "Uncertain",
            "reasons": [
                f"track status {track.get('track_status')}",
                f"calibration {track.get('calibration_status')}",
            ],
        }

    rule = _track_rule(rules, track["track_name"])
    drivable = set(rule.get("drivable_terrain", []))
    forward = set(rule.get("forward_values", []))
    abnormal = set(rule.get("abnormal_terrain", []))
    wrong_way = set(rule.get("wrong_way_values", []))
    speed_threshold = int(rule.get("low_speed_threshold", 100))
    active_states = set(passive_recorder.ACTIVE_RACE_STATES)
    span = track.get("checkpoint_span")

    normal = (
        state.get("terrainType") in drivable
        and state.get("isGoingBackwards") in forward
        and state["speed"] >= speed_threshold
        and state.get("race_state") in active_states
    )
    if normal:
        reasons.append("stable normal driving evidence")
        return {"category": "Racing", "reasons": reasons}

    abnormal_state = (
        state.get("terrainType") in abnormal
        or state.get("isGoingBackwards") in wrong_way
        or state["speed"] < speed_threshold
    )
    if abnormal_state and data_source == "human_passive_recording":
        ok, evidence = _recovery_evidence(
            frame, row_by_frame, state, track, rules, span
        )
        reasons.extend(evidence)
        if ok:
            return {"category": "Recovery", "reasons": reasons}
        return {"category": "Uncertain", "reasons": reasons}
    return {"category": "Uncertain", "reasons": ["insufficient driving quality evidence"]}


def _sealed_keys(rules: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    for item in rules.get("sealed_manifests", []):
        path = common.resolve_path(item)
        if not path.exists():
            continue
        payload = common.read_json(path)
        for file_info in payload.get("files", {}).values():
            for key in file_info.get("parent_race_keys", []):
                keys.add(str(key))
        for key in payload.get("integrity", {}).get("validation_parent_races", []):
            keys.add(str(key))
    return keys


def _split_for_race(session_dir: Path, race_id: str, rules: dict[str, Any],
                    sealed: set[str], track: dict[str, Any]) -> str:
    tail = "/".join([session_dir.parent.name, session_dir.name, race_id])
    if any(sealed_key.endswith(tail) or tail.endswith(sealed_key) for sealed_key in sealed):
        return "validation"
    if not track.get("training_eligible"):
        return str(
            rules.get("split_policy", {}).get("uncalibrated_default", "unassigned")
        )
    return str(
        rules.get("split_policy", {}).get("confirmed_verified_default", "train")
    )


def _race_admission(summary: dict[str, Any], rules: dict[str, Any]) -> tuple[str, list[str]]:
    """Decide whether a race attempt may contribute training samples at all."""
    policy = rules.get("race_admission", {})
    reason = summary.get("termination_reason")
    if reason in policy.get("invalid_termination_reasons", []):
        return "invalid", [f"race termination {reason}"]
    if reason in policy.get("uncertain_termination_reasons", []):
        return "uncertain", [f"race termination {reason}"]
    if policy.get("require_started", True) and not summary.get("started", False):
        return "invalid", ["race was never confirmed started"]
    return "eligible", []


def _processing_fingerprint(race: dict[str, Any], rules: dict[str, Any],
                            data_source: str) -> str:
    return common.sha256_payload({
        "rules_sha256": rules.get("_rules_sha256"),
        "raw_sha256": race.get("raw_sha256"),
        "track": {
            key: race.get(key) for key in (
                "track_name", "track_id", "checkpoint_span",
                "track_status", "calibration_status",
            )
        },
        "admission": {
            key: race.get(key) for key in ("termination_reason", "started")
        },
        "data_source": data_source,
    })


def process_session(session_dir: str | Path, rules: dict[str, Any],
                    runtime: dict[str, Any],
                    track_overrides: dict[str, str] | None = None) -> dict[str, Any]:
    """Classify every race in an indexed passive session and update the pool."""
    from . import collect

    session_dir = Path(session_dir)
    index_path = session_dir / "session_index.json"
    index = common.read_json(index_path) if index_path.exists() else collect.write_session_index(
        session_dir, rules, track_overrides
    )
    state_dir = Path(runtime["state_root"])
    state_dir.mkdir(parents=True, exist_ok=True)
    registry_path = state_dir / "dataset_registry.jsonl"
    selection_state_path = state_dir / "selection_state.jsonl"
    processed = common.latest_by_key(selection_state_path, "race_key")
    sealed = _sealed_keys(rules)
    interval = int(rules.get("decision_interval_frames", 4))
    screenshot_dir = session_dir / "screenshots"
    data_source = str(index.get("data_source", "human_passive_recording"))
    category_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    processed_races = 0
    skipped_races = 0
    total_samples = 0

    for race in index.get("races", []):
        race_id = str(race["race_id"])
        race_dir = Path(race["race_dir"])
        race_key = "/".join([session_dir.parent.name, session_dir.name, race_id])
        fingerprint = _processing_fingerprint(race, rules, data_source)
        summary_path = race_dir / "selection_summary.json"
        prior = processed.get(race_key)
        if (prior and prior.get("fingerprint") == fingerprint
                and summary_path.exists()):
            skipped_races += 1
            for name, count in prior.get("categories", {}).items():
                category_counts[name] += int(count)
            for name, count in prior.get("splits", {}).items():
                split_counts[name] += int(count)
            total_samples += int(prior.get("samples", 0))
            continue

        race_rows = passive_recorder.load_frame_rows(race_dir / "frames.jsonl")
        global_path = session_dir / "frames.jsonl"
        global_rows = (
            passive_recorder.load_frame_rows(global_path)
            if global_path.exists() else []
        )
        race_summary = common.read_json(race_dir / "summary.json") if (
            race_dir / "summary.json").exists() else {}
        start_frame = race_summary.get("frame_start")
        end_frame = race_summary.get("frame_end")
        rows = race_rows
        if global_rows and isinstance(start_frame, int) and isinstance(end_frame, int):
            scoped = [
                row for row in global_rows
                if start_frame <= int(row["frame"]) <= end_frame
            ]
            if len(scoped) > len(race_rows):
                rows = scoped
        row_by_frame = {int(row["frame"]): row for row in rows if "frame" in row}
        admission, admission_reasons = _race_admission(race_summary, rules)
        split = (
            "unassigned" if admission != "eligible"
            else _split_for_race(session_dir, race_id, rules, sealed, race)
        )
        entries: list[dict[str, Any]] = []
        local_counts: Counter[str] = Counter()
        for row in rows:
            frame = int(row["frame"])
            if frame % interval != 0:
                continue
            if admission == "invalid":
                result = {"category": "Invalid", "reasons": list(admission_reasons)}
            elif admission == "uncertain":
                result = {"category": "Uncertain", "reasons": list(admission_reasons)}
            else:
                result = classify_sample(
                    row, row_by_frame, screenshot_dir, race, rules, data_source
                )
            screenshot = screenshot_dir / f"frame_{frame}.png"
            screenshot_sha = common.sha256_file(screenshot) if screenshot.exists() else None
            sample_key = common.sha256_payload([
                "automation", session_dir.parent.name, session_dir.name,
                race_id, frame, screenshot_sha,
            ])
            state = _decode_row(row)
            entry = {
                "entry_id": common.sha256_payload([sample_key, fingerprint]),
                "sample_key": sample_key,
                "record_type": "sample",
                "session_id": session_dir.name,
                "collection_id": session_dir.parent.name,
                "race_id": race_id,
                "race_key": race_key,
                "frame": frame,
                "frame_end": frame + interval - 1,
                "screenshot_sha256": screenshot_sha,
                "category": result["category"],
                "reasons": result["reasons"],
                "split": split,
                "track_name": race.get("track_name"),
                "track_id": race.get("track_id"),
                "track_status": race.get("track_status"),
                "calibration_status": race.get("calibration_status"),
                "training_eligible": bool(race.get("training_eligible")) and split == "train",
                "rule_version": rules.get("rule_version"),
                "dataset_fingerprint": fingerprint,
                "mask": passive_recorder.compatible_action(int(row.get("keys", 0) or 0)),
                "telemetry": {
                    name: state.get(name) for name in TELEMETRY_FIELDS
                },
            }
            entries.append(entry)
            local_counts[result["category"]] += 1

        (race_dir / "selection.jsonl").write_text(
            "".join(json_line(entry) for entry in entries), encoding="utf-8"
        )
        summary = {
            "schema": "automation_selection_summary_v1",
            "race_key": race_key,
            "fingerprint": fingerprint,
            "rule_version": rules.get("rule_version"),
            "rules_sha256": rules.get("_rules_sha256"),
            "track": {key: race.get(key) for key in (
                "track_name", "track_id", "checkpoint_span", "track_status",
                "calibration_status", "training_eligible",
            )},
            "admission": admission,
            "admission_reasons": admission_reasons,
            "split": split,
            "samples": len(entries),
            "categories": dict(local_counts),
            "created_at": common.now_iso(),
        }
        common.write_json_atomic(summary_path, summary)
        common.append_jsonl_unique(registry_path, entries)
        common.append_jsonl_unique(selection_state_path, [{
            "entry_id": common.sha256_payload([race_key, fingerprint]),
            "race_key": race_key,
            "fingerprint": fingerprint,
            "status": "completed",
            "selection_summary": str(summary_path),
            "samples": len(entries),
            "categories": dict(local_counts),
            "splits": {split: len(entries)},
            "created_at": common.now_iso(),
        }])
        category_counts.update(local_counts)
        split_counts[split] += len(entries)
        total_samples += len(entries)
        processed_races += 1

    latest = common.latest_by_key(registry_path, "sample_key")
    pool_keys = sorted(
        key for key, row in latest.items()
        if row.get("category") in ("Racing", "Recovery")
        and row.get("split") in ("train", "validation", "test")
    )
    dataset_version = common.sha256_payload({
        "rule_version": rules.get("rule_version"),
        "rules_sha256": rules.get("_rules_sha256"),
        "sample_keys": pool_keys,
    })
    dataset_state = {
        "schema": "automation_dataset_state_v1",
        "dataset_version": dataset_version,
        "rule_version": rules.get("rule_version"),
        "rules_sha256": rules.get("_rules_sha256"),
        "pool_samples": len(pool_keys),
        "categories": dict(Counter(
            latest[key].get("category") for key in pool_keys
        )),
        "splits": dict(Counter(
            latest[key].get("split") for key in pool_keys
        )),
        "tracks": dict(Counter(
            latest[key].get("track_name") for key in pool_keys
        )),
        "last_session": str(session_dir),
        "updated_at": common.now_iso(),
    }
    common.write_json_atomic(state_dir / "dataset_state.json", dataset_state)
    return {
        "summary": {
            "schema": "automation_selection_result_v1",
            "session_dir": str(session_dir),
            "processed_races": processed_races,
            "skipped_races": skipped_races,
            "samples": total_samples,
            "categories": dict(category_counts),
            "splits": dict(split_counts),
            "dataset_version": dataset_version,
            "dataset_state": str(state_dir / "dataset_state.json"),
            "registry": str(registry_path),
        },
        "dataset_version": dataset_version,
    }


def json_line(entry: dict[str, Any]) -> str:
    import json
    return json.dumps(entry, ensure_ascii=False, sort_keys=False) + "\n"


def _observation(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    return sl_common.observation.resize_nearest(
        sl_common.observation.rgb_to_gray(rgb), sl_common.FRAME_SIZE
    ).astype(np.uint8)


def _slug(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_") or "unknown"


def materialize_pool(dataset_version: str | None = None,
                     output_root: str | Path | None = None,
                     runtime: dict[str, Any] | None = None) -> dict[str, Any]:
    """Write NPZ files for a dataset version on demand; the registry is the pool."""
    runtime = runtime or common.load_runtime()
    state_dir = Path(runtime["state_root"])
    root = Path(output_root or runtime["pool_root"])
    state = common.read_json(state_dir / "dataset_state.json")
    version = dataset_version or state["dataset_version"]
    if dataset_version and dataset_version != state["dataset_version"]:
        raise ValueError("Only the current dataset version can be materialized in v1")
    latest = common.latest_by_key(state_dir / "dataset_registry.jsonl", "sample_key")
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in latest.values():
        if row.get("category") not in ("Racing", "Recovery"):
            continue
        if row.get("split") not in ("train", "validation", "test"):
            continue
        key = (
            str(row.get("track_name") or "Unknown Track"),
            str(row["category"]),
            str(row["split"]),
        )
        groups.setdefault(key, []).append(row)
    written: list[dict[str, Any]] = []
    for (track, category, split), rows in groups.items():
        rows.sort(key=lambda row: (row["race_key"], row["frame"]))
        frames = []
        valid_rows = []
        for row in rows:
            session_dir = Path(runtime["raw_root"]) / row["collection_id"] / row["session_id"]
            screenshot = session_dir / "screenshots" / f"frame_{row['frame']}.png"
            if not screenshot.exists():
                continue
            frames.append(_observation(screenshot))
            valid_rows.append(row)
        if not frames:
            continue
        target_dir = root / version / _slug(track) / category
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{split}.npz"
        payload = {
            "frames": np.stack(frames).astype(np.uint8),
            "masks": np.asarray([row["mask"] for row in valid_rows], dtype=np.int64),
            "run_ids": np.asarray([row["race_key"] for row in valid_rows]),
            "sample_keys": np.asarray([row["sample_key"] for row in valid_rows]),
            "session_ids": np.asarray([row["session_id"] for row in valid_rows]),
            "race_ids": np.asarray([row["race_id"] for row in valid_rows]),
            "frame_numbers": np.asarray([row["frame"] for row in valid_rows], dtype=np.int64),
            "frame_ends": np.asarray([row["frame_end"] for row in valid_rows], dtype=np.int64),
            "tracks": np.asarray([row["track_name"] for row in valid_rows]),
            "categories": np.asarray([row["category"] for row in valid_rows]),
            "splits": np.asarray([row["split"] for row in valid_rows]),
            "screenshot_sha256": np.asarray(
                [row["screenshot_sha256"] or "" for row in valid_rows]
            ),
            "rule_version": np.asarray(rules_version(state)),
            "dataset_version": np.asarray(version),
            "decision_frames": np.asarray(4, dtype=np.int64),
            "observation_shape": np.asarray(sl_common.OBSERVATION_SHAPE),
        }
        for name in TELEMETRY_FIELDS:
            payload[name] = np.asarray(
                [row["telemetry"].get(name) for row in valid_rows], dtype=np.int64
            )
        temporary = target.with_name(target.stem + ".tmp.npz")
        np.savez(temporary, **payload)
        temporary.replace(target)
        written.append({
            "path": str(target),
            "track": track,
            "category": category,
            "split": split,
            "samples": len(valid_rows),
            "frames_shape": list(payload["frames"].shape),
        })
    return {
        "schema": "automation_pool_materialization_v1",
        "dataset_version": version,
        "files": written,
    }


def rules_version(state: dict[str, Any]) -> str:
    return str(state.get("rule_version", "unknown"))
