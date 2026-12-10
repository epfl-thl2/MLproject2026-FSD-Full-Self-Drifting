"""Post-training orchestration: Champion -> isolated Candidate, no automatic promotion."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from . import common, select
from src import trainer


PROFILES_PATH = common.CONFIG_DIR / "training_profiles_v1.json"
PROVENANCE_PATH = common.CONFIG_DIR / "track_provenance_v1.json"


def load_profiles(path: str | Path = PROFILES_PATH) -> dict[str, Any]:
    payload = common.read_json(path)
    payload["_profiles_sha256"] = common.sha256_file(path)
    return payload


def load_provenance(path: str | Path = PROVENANCE_PATH) -> dict[str, Any]:
    payload = common.read_json(path)
    payload["_provenance_sha256"] = common.sha256_file(path)
    return payload


def _model_registry(runtime: dict[str, Any]) -> Path:
    return Path(runtime["state_root"]) / "model_registry.jsonl"


def _current_champion_entry(runtime: dict[str, Any]) -> dict[str, Any] | None:
    registry = _model_registry(runtime)
    latest = common.latest_by_key(registry, "model_id")
    for row in latest.values():
        if row.get("role") == "Champion" and row.get("status") == "active":
            return row
    return None


def ensure_champion_registry(profiles: dict[str, Any],
                             runtime: dict[str, Any]) -> dict[str, Any]:
    """Return the *current* Champion; initialise from config only if none exists."""
    current = _current_champion_entry(runtime)
    if current is not None:
        path = Path(current["checkpoint"])
        if not path.exists():
            raise ValueError(f"Champion checkpoint missing: {path}")
        actual_sha = common.sha256_file(path)
        if actual_sha != current["sha256"]:
            raise ValueError(f"Champion SHA mismatch in registry: {path}")
        return {
            "model_id": current["model_id"],
            "checkpoint": str(path),
            "sha256": actual_sha,
        }

    champion = profiles["champion"]
    path = common.resolve_path(champion["checkpoint"])
    actual_sha = common.sha256_file(path)
    if actual_sha != champion["sha256"]:
        raise ValueError(f"Champion SHA mismatch: {path}")
    common.append_jsonl_unique(_model_registry(runtime), [{
        "entry_id": common.sha256_payload(["Champion", champion["model_id"], actual_sha]),
        "model_id": champion["model_id"],
        "role": "Champion",
        "checkpoint": str(path),
        "sha256": actual_sha,
        "dataset_version": None,
        "parent_model_id": None,
        "status": "active",
        "created_at": common.now_iso(),
    }])
    return {
        "model_id": champion["model_id"],
        "checkpoint": str(path),
        "sha256": actual_sha,
    }


def resolve_parent(profiles: dict[str, Any], runtime: dict[str, Any],
                   parent_id: str | None) -> dict[str, Any]:
    champion = ensure_champion_registry(profiles, runtime)
    if not parent_id or parent_id == "Champion":
        return champion
    latest = common.latest_by_key(_model_registry(runtime), "model_id")
    row = latest.get(parent_id)
    if row is not None and row.get("status") in ("trained", "active", "Champion"):
        path = Path(row["checkpoint"])
        if not path.exists():
            raise ValueError(f"Parent checkpoint missing: {path}")
        return {
            "model_id": parent_id,
            "checkpoint": str(path),
            "sha256": common.sha256_file(path),
        }
    if parent_id == champion["model_id"]:
        return champion
    raise ValueError(f"Unknown or ineligible parent model: {parent_id}")


def mark_evaluated(runtime: dict[str, Any], model_id: str,
                   report_path: str | Path, decision: str) -> dict[str, Any]:
    """Record that a trained Candidate has a complete evaluation report."""
    report = Path(report_path)
    if not report.exists():
        raise FileNotFoundError(report)
    latest = common.latest_by_key(_model_registry(runtime), "model_id")
    candidate = latest.get(model_id)
    if candidate is None or candidate.get("role") != "Candidate":
        raise ValueError(f"Not a registered Candidate: {model_id}")
    if candidate.get("status") == "evaluated":
        return candidate
    if candidate.get("status") != "trained":
        raise ValueError(f"Candidate is not trained: {model_id}")
    entry = dict(candidate)
    entry.pop("entry_id", None)
    entry["entry_id"] = common.sha256_payload([
        model_id, "evaluated", common.sha256_file(report), common.now_iso()
    ])
    entry.update({
        "status": "evaluated",
        "evaluation_decision": decision,
        "evaluation_report": str(report.resolve()),
        "evaluation_report_sha256": common.sha256_file(report),
        "created_at": common.now_iso(),
    })
    common.append_jsonl_unique(_model_registry(runtime), [entry])
    return entry


def record_promotion(runtime: dict[str, Any], model_id: str,
                     approved: bool = False) -> dict[str, Any]:
    """Append an explicitly approved Champion handover; never overwrite files."""
    if not approved:
        raise ValueError("Promotion requires explicit human confirmation")
    registry = _model_registry(runtime)
    latest = common.latest_by_key(registry, "model_id")
    candidate = latest.get(model_id)
    if candidate is None or candidate.get("role") != "Candidate":
        raise ValueError(f"Not a registered Candidate: {model_id}")
    if candidate.get("status") != "evaluated":
        raise ValueError(f"Candidate has not completed evaluation: {model_id}")
    report = candidate.get("evaluation_report")
    if not report or not Path(report).exists():
        raise ValueError(f"Candidate evaluation report missing: {model_id}")
    recommendation = common.read_json(report).get("recommendation") or common.read_json(report)
    if recommendation.get("decision") != "promote":
        raise ValueError(
            f"Candidate recommendation is {recommendation.get('decision')!r}, not promote"
        )
    checkpoint = Path(candidate["checkpoint"])
    if not checkpoint.exists():
        raise ValueError(f"Candidate checkpoint missing: {checkpoint}")
    sha = common.sha256_file(checkpoint)
    previous = _current_champion_entry(runtime)
    entries = []
    if previous is not None:
        entries.append({
            "entry_id": common.sha256_payload([
                "Archived", previous["model_id"], previous.get("sha256"), common.now_iso()
            ]),
            "model_id": previous["model_id"],
            "role": "Archived",
            "status": "archived",
            "checkpoint": previous["checkpoint"],
            "sha256": previous.get("sha256"),
            "created_at": common.now_iso(),
        })
    entries.append({
        "entry_id": common.sha256_payload(["Champion", model_id, sha, common.now_iso()]),
        "model_id": model_id,
        "role": "Champion",
        "status": "active",
        "checkpoint": str(checkpoint),
        "sha256": sha,
        "parent_model_id": candidate.get("parent_model_id"),
        "candidate_manifest": candidate.get("manifest"),
        "promoted_from": previous.get("model_id") if previous else None,
        "created_at": common.now_iso(),
    })
    common.append_jsonl_unique(registry, entries)
    return {
        "old_champion": previous.get("model_id") if previous else None,
        "new_champion": model_id,
        "checkpoint": str(checkpoint),
        "sha256": sha,
    }


def record_rollback(runtime: dict[str, Any], model_id: str,
                    approved: bool = False) -> dict[str, Any]:
    """Restore a prior Archived model as Champion without touching its file."""
    if not approved:
        raise ValueError("Rollback requires explicit human confirmation")
    current = _current_champion_entry(runtime)
    if current is not None and current["model_id"] == model_id:
        raise ValueError(f"Model is already Champion: {model_id}")
    latest = common.latest_by_key(_model_registry(runtime), "model_id")
    target = latest.get(model_id)
    if target is None or target.get("role") != "Archived":
        raise ValueError(f"Not an archived model: {model_id}")
    checkpoint = Path(target["checkpoint"])
    if not checkpoint.exists():
        raise ValueError(f"Archived checkpoint missing: {checkpoint}")
    sha = common.sha256_file(checkpoint)
    if target.get("sha256") and sha != target["sha256"]:
        raise ValueError(f"Archived checkpoint SHA mismatch: {checkpoint}")
    entries: list[dict[str, Any]] = []
    if current is not None:
        entries.append({
            "entry_id": common.sha256_payload([
                "Archived", current["model_id"], current.get("sha256"), common.now_iso()
            ]),
            "model_id": current["model_id"],
            "role": "Archived",
            "status": "archived",
            "checkpoint": current["checkpoint"],
            "sha256": current.get("sha256"),
            "created_at": common.now_iso(),
        })
    entries.append({
        "entry_id": common.sha256_payload([
            "RestoredChampion", model_id, sha, common.now_iso()
        ]),
        "model_id": model_id,
        "role": "Champion",
        "status": "active",
        "checkpoint": str(checkpoint),
        "sha256": sha,
        "rollback_from": current.get("model_id") if current else None,
        "created_at": common.now_iso(),
    })
    common.append_jsonl_unique(_model_registry(runtime), entries)
    return {
        "restored_champion": model_id,
        "previous_champion": current.get("model_id") if current else None,
        "checkpoint": str(checkpoint),
        "sha256": sha,
    }


def parse_replay_tracks(values: list[str] | None) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for value in values or []:
        if "=" not in value:
            raise ValueError(f"Invalid --replay-track {value!r}; use NPZ_PATH=TRACK")
        path, track = value.rsplit("=", 1)
        overrides[str(Path(path).resolve())] = track
    return overrides


def parse_repeat_sources(values: list[str] | None) -> dict[str, int]:
    repeats: dict[str, int] = {}
    for value in values or []:
        if "=" not in value:
            raise ValueError(f"Invalid --repeat-source {value!r}; use NPZ_PATH=COUNT")
        path, raw_count = value.rsplit("=", 1)
        try:
            count = int(raw_count)
        except ValueError as error:
            raise ValueError(f"Invalid --repeat-source count: {raw_count!r}") from error
        if count < 1:
            raise ValueError(f"--repeat-source count must be >= 1: {raw_count!r}")
        repeats[str(common.resolve_path(path).resolve())] = count
    return repeats


def source_category_counts(path: str | Path) -> dict[str, int]:
    with np.load(path, allow_pickle=False) as data:
        key = "categories" if "categories" in data.files else (
            "data_sources" if "data_sources" in data.files else None
        )
        if key is None:
            return {}
        values = [str(value) for value in np.asarray(data[key]).reshape(-1).tolist()]
    return dict(Counter(values))


def npz_metadata(path: str | Path, declared_track: str | None = None,
                 provenance: dict[str, Any] | None = None) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    sha = common.sha256_file(path)
    with np.load(path, allow_pickle=False) as data:
        frames = int(data["frames"].shape[0]) if "frames" in data else 0
        run_ids = (
            [str(value) for value in np.asarray(data["run_ids"]).reshape(-1).tolist()]
            if "run_ids" in data else []
        )
        tracks = (
            [str(value) for value in np.asarray(data["tracks"]).reshape(-1).tolist()]
            if "tracks" in data else []
        )
    source = "unlabeled"
    certification = None
    if tracks:
        source = "npz_tracks"
    elif declared_track:
        tracks = [declared_track] * frames
        source = "operator_declared"
    elif provenance is not None and sha in provenance.get("certified_npz", {}):
        certification = provenance["certified_npz"][sha]
        tracks = [certification["track"]] * frames
        source = "certified_prior_audit"
    return {
        "path": str(path.resolve()),
        "sha256": sha,
        "samples": frames,
        "run_ids": sorted(set(run_ids)),
        "tracks": sorted(set(tracks)),
        "track_provenance": source,
        "certification": certification,
        "source_categories": source_category_counts(path),
    }


def filter_npz_to_tracks(source: dict[str, Any], tracks: list[str],
                         destination_dir: Path) -> dict[str, Any]:
    """Materialise only rows whose NPZ track label is in the explicit scope."""
    path = Path(source["path"])
    wanted = set(tracks)
    with np.load(path, allow_pickle=False) as data:
        if "tracks" in data:
            labels = np.asarray(data["tracks"])
        else:
            labels = np.asarray([source["tracks"][0]] * source["samples"])
        indices = np.flatnonzero(np.isin(labels, list(wanted)))
        if indices.size == 0:
            raise ValueError(f"No samples in {path} belong to tracks {sorted(wanted)}")
        destination_dir.mkdir(parents=True, exist_ok=True)
        nonce = common.sha256_payload(str(path.resolve()))[:8]
        target = destination_dir / f"{path.stem}_{nonce}_filtered.npz"
        payload = {}
        for key in data.files:
            array = np.asarray(data[key])
            payload[key] = array[indices] if array.ndim > 0 and array.shape[0] == source["samples"] else array
        payload["tracks"] = labels[indices]
    np.savez(target, **payload)
    metadata = npz_metadata(target)
    metadata["filtered_from"] = source["path"]
    metadata["track_provenance"] = source["track_provenance"]
    metadata["certification"] = source.get("certification")
    return metadata


def _column(data, name: str, count: int, default: str) -> list[str]:
    if name not in data.files:
        return [default] * count
    values = [str(value) for value in np.asarray(data[name]).reshape(-1).tolist()]
    if len(values) == 1 and count != 1:
        values = values * count
    if len(values) < count:
        values.extend([default] * (count - len(values)))
    return values[:count]


def sample_identity(path: str | Path) -> list[str]:
    """Identity used for cross-source deduplication; never hashes raw frames."""
    path = Path(path)
    with np.load(path, allow_pickle=False) as data:
        count = int(data["frames"].shape[0]) if "frames" in data else 0
        for name in ("sample_keys", "screenshot_sha256"):
            if name in data.files:
                values = _column(data, name, count, "")
                if any(values):
                    return values
        sessions = _column(data, "session_ids", count, "")
        parents = _column(data, "parent_race_ids", count, "")
        runs = _column(data, "run_id", count, "")
        legacy_runs = _column(data, "legacy_run_ids", count, "")
        frames = (
            [int(value) for value in np.asarray(data["frame_numbers"]).reshape(-1).tolist()]
            if "frame_numbers" in data.files else list(range(count))
        )
        if len(frames) != count:
            frames = list(range(count))
    keys: list[str] = []
    for index in range(count):
        origin = [
            sessions[index], parents[index] or runs[index], frames[index],
            legacy_runs[index],
        ]
        if not any(origin[:2]) and not legacy_runs[index]:
            keys.append(common.sha256_payload([str(path.resolve()), index]))
        else:
            keys.append(common.sha256_payload(origin))
    return keys


def content_identity(path: str | Path) -> list[str]:
    """Content identity for samples rebuilt by different dataset scripts.

    The key combines exact observation bytes, the executed action and the
    source frame number. It intentionally excludes builder-specific labels so
    that the same original demonstration is recognised across NPZ files.
    """
    path = Path(path)
    with np.load(path, allow_pickle=False) as data:
        frames = data["frames"]
        count = int(frames.shape[0])
        masks = _column(data, "masks", count, "")
        numbers = _column(data, "frame_numbers", count, "")
    keys: list[str] = []
    for index in range(count):
        observation_sha = common.sha256_bytes(
            np.ascontiguousarray(frames[index]).tobytes()
        )
        keys.append(common.sha256_payload([
            "observation_action_frame", observation_sha,
            masks[index], numbers[index],
        ]))
    return keys


def dedupe_files(files: list[dict[str, Any]], destination_dir: Path,
                 label: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Deduplicate across NPZ sources, preserving first occurrence order.

    A sample is considered duplicate when either its builder-visible identity
    or its observation/action/frame content identity has already been kept.
    """
    seen_explicit: set[str] = set()
    seen_content: set[str] = set()
    kept: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    destination_dir.mkdir(parents=True, exist_ok=True)
    for index, item in enumerate(files):
        explicit_keys = sample_identity(item["path"])
        content_keys = content_identity(item["path"])
        keep_mask: list[bool] = []
        explicit_hits = content_hits = 0
        for explicit, content in zip(explicit_keys, content_keys):
            explicit_seen = explicit in seen_explicit
            content_seen = content in seen_content
            explicit_hits += int(explicit_seen)
            content_hits += int(content_seen)
            duplicate = explicit_seen or content_seen
            keep_mask.append(not duplicate)
            if not duplicate:
                seen_explicit.add(explicit)
                seen_content.add(content)
        duplicates = len(keep_mask) - sum(keep_mask)
        metadata = dict(item)
        if duplicates:
            target = destination_dir / f"{label}_{index:02d}_{Path(item['path']).stem}_dedup.npz"
            with np.load(item["path"], allow_pickle=False) as data:
                payload = {}
                for key in data.files:
                    array = np.asarray(data[key])
                    payload[key] = (
                        array[keep_mask]
                        if array.ndim > 0 and array.shape[0] == len(keep_mask)
                        else array
                    )
            if "tracks" not in payload and item.get("tracks"):
                labels = np.asarray([item["tracks"][0]] * len(keep_mask))
                payload["tracks"] = labels[keep_mask]
            np.savez(target, **payload)
            filtered = npz_metadata(target)
            filtered["deduped_from"] = item["path"]
            filtered["certification"] = item.get("certification")
            metadata = filtered
            removed.append({
                "source": item["path"], "removed": duplicates,
                "explicit_identity_hits": explicit_hits,
                "content_identity_hits": content_hits,
                "output": str(target),
            })
        metadata["_keys"] = [
            key
            for index, keep in enumerate(keep_mask) if keep
            for key in (explicit_keys[index], content_keys[index])
        ]
        metadata["duplicate_count"] = duplicates
        kept.append(metadata)
    return kept, {
        "removed_total": sum(row["removed"] for row in removed),
        "explicit_identity_hits": sum(row["explicit_identity_hits"] for row in removed),
        "content_identity_hits": sum(row["content_identity_hits"] for row in removed),
        "rule": "builder_identity_or_exact_observation_action_frame",
        "files": removed,
    }


def public_file(item: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in item.items() if key != "_keys"}


def identity_overlap(left: list[dict[str, Any]], right: list[dict[str, Any]]) -> set[str]:
    left_keys = {key for item in left for key in item.get("_keys", [])}
    right_keys = {key for item in right for key in item.get("_keys", [])}
    return left_keys & right_keys


def repeat_files(files: list[dict[str, Any]], repeats: dict[str, int],
                 destination_dir: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Materialise explicitly requested repeats after deduplication."""
    extras: list[dict[str, Any]] = []
    applied: list[dict[str, Any]] = []
    if not repeats:
        return extras, {"applied": applied}
    destination_dir.mkdir(parents=True, exist_ok=True)
    for item in files:
        count = repeats.get(item["path"], 1)
        if count <= 1:
            continue
        keys = item.get("_keys") or sample_identity(item["path"])
        extra_copies = count - 1
        with np.load(item["path"], allow_pickle=False) as data:
            indices = np.tile(np.arange(item["samples"]), extra_copies)
            payload = {}
            for key in data.files:
                array = np.asarray(data[key])
                payload[key] = (
                    array[indices]
                    if array.ndim > 0 and array.shape[0] == item["samples"]
                    else array
                )
        target = destination_dir / f"{Path(item['path']).stem}_repeat_x{count}.npz"
        np.savez(target, **payload)
        metadata = npz_metadata(target)
        metadata["repeated_from"] = item["path"]
        metadata["repeat_count"] = count
        metadata["certification"] = item.get("certification")
        metadata["_keys"] = [
            f"{key}#repeat{index}"
            for index in range(extra_copies) for key in keys
        ]
        extras.append(metadata)
        applied.append({
            "source": item["path"], "count": count, "output": str(target),
            "samples": item["samples"] * extra_copies,
        })
    return extras, {"applied": applied}


def resolve_sources(args, runtime: dict[str, Any],
                    profiles: dict[str, Any],
                    candidate_dir: Path) -> dict[str, Any]:
    profile = profiles["profiles"][args.profile]
    tracks = list(args.track or [])
    if not tracks:
        raise ValueError("Explicit --track is required; map isolation is never inferred")
    overrides = parse_replay_tracks(getattr(args, "replay_track", []))
    repeats = parse_repeat_sources(getattr(args, "repeat_source", []))
    provenance = load_provenance()
    data_dir = candidate_dir / "data"

    def scoped(metadata: dict[str, Any]) -> dict[str, Any]:
        if metadata["track_provenance"] == "unlabeled":
            raise ValueError(
                f"Replay/validation NPZ has no track provenance: {metadata['path']}. "
                "Declare it with --replay-track NPZ_PATH=TRACK or regenerate it."
            )
        if set(metadata["tracks"]).issubset(set(tracks)):
            return metadata
        return filter_npz_to_tracks(metadata, tracks, data_dir)

    state: dict[str, Any] | None = None
    pool_files: list[dict[str, Any]] = []
    if args.pool_version:
        state_path = Path(runtime["state_root"]) / "dataset_state.json"
        if not state_path.exists():
            raise ValueError("No dataset state; run Play & Collect first")
        state = common.read_json(state_path)
        if state["dataset_version"] != args.pool_version:
            raise ValueError(
                f"Only current dataset version {state['dataset_version']} is supported"
            )
        controlled = [
            track for track in tracks
            if track in (state.get("tracks") or {})
        ]
        if not controlled:
            raise ValueError(f"No pool samples for selected tracks: {tracks}")
        materialized = select.materialize_pool(
            args.pool_version,
            output_root=data_dir / "pool",
            runtime=runtime,
        )
        if not materialized["files"]:
            raise ValueError("Dataset version materialised no usable pool files")
        pool_files = [
            scoped(npz_metadata(item["path"], provenance=provenance))
            for item in materialized["files"]
        ]

    replay_paths = list(args.replay or [])
    if not getattr(args, "no_default_replay", False):
        for value in profile.get("default_replay", []):
            path = str(common.resolve_path(value))
            if path not in replay_paths:
                replay_paths.append(path)
    replay_files = [
        scoped(npz_metadata(
            value,
            overrides.get(str(Path(value).resolve())),
            provenance,
        ))
        for value in replay_paths
    ]
    val_files = [
        scoped(npz_metadata(
            value,
            overrides.get(str(Path(value).resolve())),
            provenance,
        ))
        for value in (args.val_data or [])
    ]
    test_files = [
        scoped(npz_metadata(
            value,
            overrides.get(str(Path(value).resolve())),
            provenance,
        ))
        for value in (args.test_data or [])
    ]
    if not val_files:
        val_files = [item for item in pool_files if item["path"].endswith("/validation.npz")]
    if not val_files:
        raise ValueError("Independent validation data is required")
    for item in val_files + test_files:
        item["_keys"] = sample_identity(item["path"])

    pool_train = [item for item in pool_files if item["path"].endswith("/train.npz")]
    if not pool_train and not replay_files:
        raise ValueError("No training data selected")
    dedupe_input = pool_train + sorted(
        replay_files, key=lambda item: (-item["samples"], item["path"])
    )
    deduped, dedupe_report = dedupe_files(dedupe_input, data_dir / "dedupe", "train")
    deduped = [item for item in deduped if item["samples"] > 0]
    repeated, repeat_report = repeat_files(deduped, repeats, data_dir / "repeats")
    train_files = deduped + repeated
    for item in train_files:
        item.setdefault("_keys", sample_identity(item["path"]))

    path_overlap = (
        {item["path"] for item in val_files}
        & {item["path"] for item in train_files}
    )
    if path_overlap:
        raise ValueError(f"Validation files also present in training data: {path_overlap}")
    train_val_overlap = identity_overlap(train_files, val_files)
    if train_val_overlap:
        raise ValueError(
            "Validation samples also present in training data: "
            f"{len(train_val_overlap)} duplicate identities"
        )
    train_test_overlap = identity_overlap(train_files, test_files)
    if train_test_overlap:
        raise ValueError(
            "Test samples also present in training data: "
            f"{len(train_test_overlap)} duplicate identities"
        )

    def track_counts(items: list[dict[str, Any]]) -> dict[str, int]:
        counts: Counter[str] = Counter()
        for item in items:
            for track in item["tracks"]:
                counts[track] += int(item["samples"])
        return dict(counts)

    def category_counts(items: list[dict[str, Any]]) -> dict[str, int]:
        counts: Counter[str] = Counter()
        for item in items:
            for name, count in (item.get("source_categories") or {}).items():
                counts[str(name)] += int(count)
        return dict(counts)

    certified_replay = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "samples": item["samples"],
            "track": (item.get("certification") or {}).get("track"),
            "status": (item.get("certification") or {}).get("status"),
            "preserve_categories": (item.get("certification") or {}).get(
                "preserve_categories", []
            ),
            "source_categories": item.get("source_categories", {}),
        }
        for item in train_files if item.get("certification")
    ]

    def derived_files(item: dict[str, Any]) -> dict[str, Any]:
        return {
            key: item[key]
            for key in ("filtered_from", "deduped_from", "repeated_from")
            if key in item
        } | {"path": item["path"]}

    composition = {
        "selected_tracks": tracks,
        "pool_dataset_version": args.pool_version,
        "pool_categories": (state or {}).get("categories", {}),
        "pool_train_samples": sum(item["samples"] for item in pool_train),
        "replay_files": len(replay_files),
        "replay_files_after_dedupe": len([
            item for item in deduped
            if item["path"] in {replay["path"] for replay in replay_files}
            or item.get("deduped_from") in {
                replay["path"] for replay in replay_files
            }
        ]),
        "replay_source_categories": category_counts(replay_files),
        "train_source_categories": category_counts(train_files),
        "certified_replay": certified_replay,
        "dedupe": dedupe_report,
        "repeated_sampling": repeat_report,
        "train_samples": sum(item["samples"] for item in train_files),
        "train_track_counts": track_counts(train_files),
        "validation_samples": sum(item["samples"] for item in val_files),
        "validation_track_counts": track_counts(val_files),
        "test_samples": sum(item["samples"] for item in test_files),
        "test_track_counts": track_counts(test_files),
        "derived_files": [
            derived_files(item)
            for item in train_files + val_files + test_files
            if any(key in item for key in (
                "filtered_from", "deduped_from", "repeated_from"
            ))
        ],
    }
    return {
        "profile": args.profile,
        "profile_sha256": profiles["_profiles_sha256"],
        "composition": composition,
        "train_files": [public_file(item) for item in train_files],
        "val_files": [public_file(item) for item in val_files],
        "test_files": [public_file(item) for item in test_files],
    }


def common_slug(value: str) -> str:
    import re
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_") or "unknown"


def build_trainer_args(parent: dict[str, Any], candidate_dir: Path,
                       sources: dict[str, Any], profile: dict[str, Any]) -> argparse.Namespace:
    data_files = (
        sources["train_files"] + sources["val_files"] + sources["test_files"]
    )
    argv = [
        "--data", *[item["path"] for item in data_files],
        "--output", str(candidate_dir / "model.pt"),
        "--resume", str(parent["checkpoint"]),
        "--epochs", str(profile["epochs"]),
        "--learning-rate", str(profile["learning_rate"]),
        "--batch-size", str(profile["batch_size"]),
        "--weight-decay", str(profile["weight_decay"]),
        "--features-dim", str(profile["features_dim"]),
        "--dropout", str(profile["dropout"]),
        "--device", str(profile["device"]),
        "--seed", str(profile["seed"]),
        "--val-runs", str(len(sources["val_files"])),
        "--test-runs", str(len(sources["test_files"])),
    ]
    val_ids = [run_id for item in sources["val_files"] for run_id in item["run_ids"]]
    test_ids = [run_id for item in sources["test_files"] for run_id in item["run_ids"]]
    if val_ids:
        argv.extend(["--val-run-ids", *val_ids])
    if test_ids:
        argv.extend(["--test-run-ids", *test_ids])
    if profile.get("freeze_features"):
        argv.append("--freeze-features")
    if not profile.get("balanced", True):
        argv.append("--no-balanced")
    if profile.get("correction_repeat"):
        argv.extend(["--correction-repeat", str(profile["correction_repeat"])])
    if profile.get("keep_epoch_checkpoints"):
        argv.append("--keep-epoch-checkpoints")
    return trainer.build_parser().parse_args(argv)


def run(args, runtime: dict[str, Any] | None = None) -> dict[str, Any]:
    runtime = runtime or common.load_runtime(args.runtime)
    profiles = load_profiles(args.profiles)
    if args.profile not in profiles["profiles"]:
        raise ValueError(f"Unknown training profile: {args.profile}")
    parent = resolve_parent(profiles, runtime, args.parent)
    profile = profiles["profiles"][args.profile]
    candidate_dir = Path(runtime["state_root"]).parent / "models" / "candidates" / args.model_id
    output = candidate_dir / "model.pt"
    manifest_path = candidate_dir / "manifest.json"
    plan_path = candidate_dir / "plan.json"
    if candidate_dir.exists():
        prior_plan = common.read_json(plan_path) if plan_path.exists() else {}
        reusable = (
            prior_plan.get("status") == "planned"
            and not manifest_path.exists()
            and not output.exists()
        )
        if not reusable:
            raise FileExistsError(
                f"Candidate already exists; refusing to overwrite: {candidate_dir}"
            )
    candidate_dir.mkdir(parents=True, exist_ok=True)
    sources = resolve_sources(args, runtime, profiles, candidate_dir)
    if output.resolve() == Path(parent["checkpoint"]).resolve():
        raise ValueError("Candidate output would overwrite the parent checkpoint")
    plan = {
        "schema": "automation_training_plan_v1",
        "model_id": args.model_id,
        "status": "dry_run" if args.dry_run else "planned",
        "parent": parent,
        "dataset_version": args.pool_version or "historical_manual",
        "sources": sources,
        "training_params": {
            key: profile[key] for key in profile
            if key not in ("note", "requires_explicit_tracks", "default_disabled")
        },
        "output": str(output),
        "created_at": common.now_iso(),
    }
    common.write_json_atomic(candidate_dir / "plan.json", plan)

    registry_entry = {
        "entry_id": common.sha256_payload([args.model_id, plan["status"], parent["sha256"]]),
        "model_id": args.model_id,
        "role": "Candidate",
        "status": plan["status"],
        "checkpoint": str(output),
        "parent_model_id": parent["model_id"],
        "parent_sha256": parent["sha256"],
        "dataset_version": plan["dataset_version"],
        "composition": sources["composition"],
        "profile": args.profile,
        "seed": profile["seed"],
        "created_at": common.now_iso(),
    }
    common.append_jsonl_unique(_model_registry(runtime), [registry_entry])
    if args.dry_run:
        return {
            "schema": "automation_posttrain_result_v1",
            "dry_run": True,
            "candidate_dir": str(candidate_dir),
            "plan": str(candidate_dir / "plan.json"),
            "model_id": args.model_id,
            "parent": parent,
            "composition": sources["composition"],
        }

    trainer_args = build_trainer_args(parent, candidate_dir, sources, profile)
    status = trainer.train(trainer_args)
    if status != 0 or not output.exists():
        raise RuntimeError(f"Training failed or checkpoint missing: {output}")
    candidate_sha = common.sha256_file(output)
    logs = sorted(candidate_dir.glob("train_log_*.json"))
    manifest = {
        "schema": "automation_candidate_manifest_v1",
        "model_id": args.model_id,
        "parent_model_id": parent["model_id"],
        "parent_sha256": parent["sha256"],
        "dataset_version": plan["dataset_version"],
        "composition": sources["composition"],
        "training_params": plan["training_params"],
        "seed": profile["seed"],
        "train_log": str(logs[-1]) if logs else None,
        "best_checkpoint": str(output),
        "candidate_model_sha256": candidate_sha,
        "status": "trained",
        "created_at": common.now_iso(),
    }
    common.write_json_atomic(candidate_dir / "manifest.json", manifest)
    common.append_jsonl_unique(_model_registry(runtime), [{
        "entry_id": common.sha256_payload([args.model_id, "trained", candidate_sha]),
        "model_id": args.model_id,
        "role": "Candidate",
        "status": "trained",
        "checkpoint": str(output),
        "sha256": candidate_sha,
        "parent_model_id": parent["model_id"],
        "parent_sha256": parent["sha256"],
        "dataset_version": plan["dataset_version"],
        "composition": sources["composition"],
        "manifest": str(candidate_dir / "manifest.json"),
        "created_at": common.now_iso(),
    }])
    return {
        "schema": "automation_posttrain_result_v1",
        "dry_run": False,
        "candidate_dir": str(candidate_dir),
        "manifest": str(candidate_dir / "manifest.json"),
        "model_id": args.model_id,
        "candidate_model_sha256": candidate_sha,
    }
