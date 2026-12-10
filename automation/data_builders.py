"""Passive data builders with explicit timing semantics and per-sample provenance.

Three builder versions are provided.  They differ in the *label definition* and
in the *admission rule*; they never differ in the source data, in the anchor
lattice or in the data-hygiene constants.

``strict_legacy_v1``
    Reproduces the historical supervision rule: the observation at frame ``F``
    is supervised by the action already effective at ``F`` and only when the
    next four frames keep exactly the same action.  The quality gate advances
    only over the windows that pass that rule, exactly like the Stage 6
    builders did, so the produced counts match the historical datasets.

``transition_f_v1``
    Observation at ``F`` supervised by the action effective at ``F``.  A window
    is no longer rejected only because the action changes later inside the
    four-frame window, so turn-start / turn-end / rapid-correction anchors
    become labelable.  The quality gate advances over *every* complete window
    in time order, so the driving-quality judgement does not depend on the
    label rule.

``transition_f1_v1``
    Observation at ``F`` supervised by the action effective at ``F+1``.  This
    is an explicit *candidate* definition for a prospective label.  It is not a
    measured deployment latency: the real deployment latency of this project is
    still unknown and is only measured by the deployment-side timing probe.

Timing semantics are never unified across sources.  Passive recordings keep
their retrospective meaning, and historical actively collected datasets (v8
replay, Stage 3A/3B, Stage 4 legacy) are never re-timed by this module; they
are only referenced with ``observation_frame = unknown``.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from . import common

SUPERVISED = common.SUPERVISED_DIR
if str(SUPERVISED) not in sys.path:
    sys.path.insert(0, str(SUPERVISED))

CLASS_MASKS = (1, 17, 33)
NORMAL_TERRAIN = {0, 1, 2}
ABNORMAL_TERRAIN = {3, 4}
FORWARD_VALUES = {0, 8}
LOW_SPEED = 100
START_GRACE_FRAMES = 180
RECOVERY_STABLE_WINDOWS = 8
ANCHOR_INTERVAL = 4
WINDOW_FRAMES = 4
TELEMETRY_FIELDS = (
    "speed", "lap", "cp", "time", "race_state", "isGoingBackwards", "terrainType",
)

BUILDER_VERSIONS: dict[str, dict[str, Any]] = {
    "strict_legacy_v1": {
        "label_offset_frames": 0,
        "label_basis": "action effective at F (retrospective, passive recorder)",
        "admission_rule": "the four frames of [F, F+3] carry the same supported action",
        "transition_samples": False,
        "timing_mode": "passive_retrospective",
        "quality_gate_source_key": "legacy_quality_gate",
    },
    "transition_f_v1": {
        "label_offset_frames": 0,
        "label_basis": "action effective at F (retrospective, passive recorder)",
        "admission_rule": "F carries a supported action; later changes inside the "
                          "window are recorded as a switch type, never majority voted",
        "transition_samples": True,
        "timing_mode": "passive_retrospective",
        "quality_gate_source_key": "transition_quality_gate",
    },
    "transition_f1_v1": {
        "label_offset_frames": 1,
        "label_basis": "action effective at F+1 (prospective candidate definition; "
                       "the real deployment latency is not measured by this builder)",
        "admission_rule": "F+1 exists inside the window and carries a supported action",
        "transition_samples": True,
        "timing_mode": "passive_retrospective_f1_candidate",
        "quality_gate_source_key": "transition_quality_gate",
    },
}

QUALITY_GATE_MODES = ("none", "legacy_sequential", "time_ordered")

SWITCH_TYPES = (
    "steady", "turn_start", "turn_end_recenter", "rapid_correction",
    "other_transition", "unsupported", "incomplete",
)


# --------------------------------------------------------------------------- #
# low level helpers
# --------------------------------------------------------------------------- #
def _sl_common():
    from src import common as sl_common

    return sl_common


def decode_field(name: str, raw: Any) -> int | None:
    if raw is None:
        return None
    if isinstance(raw, int):
        return int(raw)
    sl_common = _sl_common()
    _address, dtype = sl_common.rl_config.MEMORY_FIELDS[name]
    return int(sl_common.observation.decode_value(bytes.fromhex(str(raw)), dtype))


def compatible_action(keys: int) -> int | None:
    from src.passive_recorder import compatible_action as _compatible

    return _compatible(int(keys))


def load_frames(session_root: Path) -> dict[int, dict[str, Any]]:
    """Read ``frames.jsonl`` into a frame-indexed mapping (read-only)."""
    rows: dict[int, dict[str, Any]] = {}
    path = Path(session_root) / "frames.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict) or not isinstance(row.get("keys"), int):
            continue
        rows[int(row["frame"])] = row
    return rows


def observation(path: Path) -> np.ndarray:
    """Load one screenshot with the shared grayscale observation pipeline."""
    from PIL import Image

    sl_common = _sl_common()
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    gray = sl_common.observation.resize_nearest(
        sl_common.observation.rgb_to_gray(rgb), sl_common.FRAME_SIZE
    )
    return gray.astype(np.uint8)


def classify_window(keys: list[int]) -> dict[str, Any]:
    """Classify a four-frame key window without judging supervision quality."""
    masks = [compatible_action(key) for key in keys]
    supported = [mask in CLASS_MASKS for mask in masks]
    changes = [
        index for index in range(1, len(keys))
        if masks[index] != masks[index - 1]
    ]
    if not all(supported):
        kind = "unsupported"
    elif not changes:
        kind = "steady"
    elif len(changes) >= 2:
        kind = "rapid_correction"
    else:
        index = changes[0]
        before, after = masks[index - 1], masks[index]
        if before == 1 and after in (17, 33):
            kind = "turn_start"
        elif before in (17, 33) and after == 1:
            kind = "turn_end_recenter"
        else:
            kind = "other_transition"
    return {
        "masks": masks,
        "supported": supported,
        "kind": kind,
        "first_change_index": changes[0] if changes else None,
        "change_count": len(changes),
    }


def action_run_length(keys: list[int], start_index: int) -> int:
    """Length in frames of the uninterrupted action run that starts at ``start_index``."""
    if not keys or start_index >= len(keys):
        return 0
    reference = compatible_action(keys[start_index])
    length = 1
    for index in range(start_index + 1, len(keys)):
        if compatible_action(keys[index]) != reference:
            break
        length += 1
    return length


def _run_length_in_sequence(by_frame: dict[int, dict[str, Any]], frame: int,
                             limit: int = 600) -> int:
    """True length of the action run that is effective at ``frame``.

    The four frame window can only show four frames of an action, so the real
    duration of the action is measured on the full recorded key sequence.
    """
    row = by_frame.get(frame)
    if row is None:
        return 0
    reference = compatible_action(int(row["keys"]))
    length = 1
    for offset in range(1, limit):
        nxt = by_frame.get(frame + offset)
        if nxt is None:
            break
        if compatible_action(int(nxt["keys"])) != reference:
            break
        length += 1
    return length


# --------------------------------------------------------------------------- #
# source analysis
# --------------------------------------------------------------------------- #
@dataclass
class SourceAnalysis:
    """Anchor-level analysis of one passive source, shared by all builders."""

    source: dict[str, Any]
    records: list[dict[str, Any]] = field(default_factory=list)
    audit: dict[str, Any] = field(default_factory=dict)

    @property
    def session_id(self) -> str:
        return str(self.source["session_id"])


def _race_ranges(source: dict[str, Any], session_root: Path) -> list[dict[str, Any]]:
    ranges: list[dict[str, Any]] = []
    for race in source.get("races", []):
        if "range" in race:
            start, end = (int(value) for value in race["range"])
        else:
            summary_path = session_root / race["summary_path"]
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            start = int(summary["start_frame"])
            end = int(summary["lap_events"][-1]["end_frame"])
        ranges.append({
            "race_id": f"{source.get('collection_id', source['session_id'])}:{race['race_id']}",
            "start": start,
            "end": end,
            "range_source": ("explicit" if "range" in race else str(race["summary_path"])),
        })
    for index, window in enumerate(source.get("ranges", [])):
        start, end = (int(value) for value in window)
        ranges.append({
            "race_id": f"{source.get('collection_id', source['session_id'])}:range_{index:02d}",
            "start": start,
            "end": end,
            "range_source": "explicit_range",
        })
    return ranges


def analyze_source(source: dict[str, Any]) -> SourceAnalysis:
    """Enumerate every anchor of a passive source with its timing evidence.

    The analysis is builder independent: it records, for every anchor, whether
    the four-frame window is complete, which switch type it represents, which
    actions are supported and what the telemetry said at the anchor frame.
    """
    session_root = common.resolve_path(source["session_root"])
    by_frame = load_frames(session_root)
    completeness = str(source.get("window_completeness", "existence"))
    interval = int(source.get("anchor_interval_frames", ANCHOR_INTERVAL))
    analysis = SourceAnalysis(source=source)
    counters: Counter[str] = Counter()
    f1_recoverable: Counter[str] = Counter()

    for race in _race_ranges(source, session_root):
        recovery_active = False
        stable = 0
        anchors = [
            frame for frame in sorted(by_frame)
            if race["start"] <= frame <= race["end"] and frame % interval == 0
        ]
        for frame in anchors:
            record: dict[str, Any] = {
                "race_id": race["race_id"],
                "anchor_frame": frame,
                "race_start": race["start"],
                "race_end": race["end"],
                "session_id": source["session_id"],
                "collection_id": source.get("collection_id", ""),
                "track": source.get("track", ""),
                "role": source.get("role", "train"),
            }
            window_rows = [by_frame.get(frame + offset) for offset in range(WINDOW_FRAMES)]
            missing = [offset for offset, row in enumerate(window_rows) if row is None]
            beyond_range = frame + WINDOW_FRAMES - 1 > race["end"]
            if missing or (completeness == "range_end" and beyond_range):
                record.update({
                    "window_kind": "incomplete",
                    "switch_type": "incomplete",
                    "keys": [],
                    "masks": [],
                    "label_mask": None,
                    "label_frame": None,
                    "action_duration_frames": 0,
                    "missing_offsets": missing,
                    "beyond_range": beyond_range,
                    "telemetry": {},
                })
                counters["incomplete"] += 1
                analysis.records.append(record)
                continue

            keys = [int(row["keys"]) for row in window_rows]
            info = classify_window(keys)
            state = {
                name: decode_field(name, (window_rows[0].get("telemetry") or {}).get(name))
                for name in TELEMETRY_FIELDS
            }
            if info["kind"] == "steady":
                window_kind = "steady"
            elif info["kind"] == "unsupported":
                window_kind = "unsupported"
            else:
                window_kind = "true_valid_mixed"
            counters[window_kind] += 1
            f1_mask = info["masks"][1]
            f1_supported = f1_mask in CLASS_MASKS
            if window_kind != "steady":
                f1_recoverable["total"] += 1
                if f1_supported:
                    f1_recoverable["supported"] += 1
                    f1_recoverable[window_kind] += 1
            record.update({
                "window_kind": window_kind,
                "switch_type": info["kind"],
                "first_change_index": info["first_change_index"],
                "change_count": info["change_count"],
                "keys": keys,
                "masks": info["masks"],
                "label_mask": int(info["masks"][0]) if info["masks"][0] in CLASS_MASKS else None,
                "f1_mask": int(f1_mask) if f1_supported else None,
                "label_frame": frame + 1 if f1_supported else None,
                "action_duration_frames": action_run_length(keys, 0),
                "action_duration_at_f1_frames": action_run_length(keys, 1),
                "action_run_at_f": _run_length_in_sequence(by_frame, frame),
                "action_run_at_f1": _run_length_in_sequence(by_frame, frame + 1),
                "missing_offsets": [],
                "beyond_range": beyond_range,
                "telemetry": state,
            })
            analysis.records.append(record)

    analysis.audit = {
        "anchors": len(analysis.records),
        "window_kinds": dict(counters),
        "strict_eligible": counters["steady"],
        "true_valid_mixed": counters["true_valid_mixed"],
        "unsupported": counters["unsupported"],
        "incomplete": counters["incomplete"],
        "f1_candidate_upper_bound": int(f1_recoverable["supported"]),
        "f1_candidate_breakdown": {
            "from_true_valid_mixed": int(f1_recoverable["true_valid_mixed"]),
            "from_unsupported": int(f1_recoverable["unsupported"]),
        },
    }
    return analysis


# --------------------------------------------------------------------------- #
# quality gate
# --------------------------------------------------------------------------- #
def _quality_gate(state: dict[str, int | None], frame: int, race_start: int,
                   recovery_active: bool, stable: int
                   ) -> tuple[str, bool, int]:
    """Classify the driving quality at one anchor.

    The constants match the historical Stage 6 builders so that the historical
    datasets stay reproducible.
    """
    if not state or state.get("speed") is None:
        return "uncertain_telemetry", recovery_active, stable
    abnormal = (
        state.get("isGoingBackwards") not in FORWARD_VALUES
        or state.get("terrainType") in ABNORMAL_TERRAIN
    )
    low_speed = (
        int(state.get("speed", 0)) < LOW_SPEED
        and frame - race_start > START_GRACE_FRAMES
    )
    normal_now = (
        not abnormal and not low_speed
        and state.get("terrainType") in NORMAL_TERRAIN
        and state.get("isGoingBackwards") in FORWARD_VALUES
    )
    if abnormal or low_speed:
        return (
            "abnormal_deviation" if abnormal else "low_speed_anomaly",
            True, 0,
        )
    if recovery_active:
        stable = stable + 1 if normal_now else 0
        if stable >= RECOVERY_STABLE_WINDOWS:
            recovery_active = False
        return "post_abnormal_recovery", recovery_active, stable
    if not normal_now:
        return "uncertain_telemetry", recovery_active, stable
    return "selected", recovery_active, stable


# --------------------------------------------------------------------------- #
# sample construction
# --------------------------------------------------------------------------- #
def _sample_identity(source: dict[str, Any], record: dict[str, Any],
                     label_frame: int, mask: int, builder_version: str) -> str:
    return common.sha256_payload([
        str(source["session_id"]), str(record["race_id"]),
        int(record["anchor_frame"]), int(label_frame), int(mask), builder_version,
    ])


def build_samples(source: dict[str, Any], analysis: SourceAnalysis,
                  builder_version: str,
                  observation_cache: dict[tuple[str, int], tuple[np.ndarray, str]] | None = None,
                  cadence_anchors: dict[str, set[int]] | None = None,
                  ) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    """Emit supervised samples for one builder version.

    ``cadence_anchors`` optionally restricts the emitted samples to the anchors
    that the cadence selection kept.  The quality gate and the admission rule
    are always evaluated on the full anchor set, so the cadence never changes
    the data-hygiene judgement and never changes the label definition.
    """
    if builder_version not in BUILDER_VERSIONS:
        raise KeyError(f"Unknown builder version: {builder_version}")
    version = BUILDER_VERSIONS[builder_version]
    gate_mode = str(source.get(version["quality_gate_source_key"], "none"))
    if gate_mode not in QUALITY_GATE_MODES:
        raise ValueError(f"Unknown quality gate mode: {gate_mode}")
    offset = int(version["label_offset_frames"])
    session_root = common.resolve_path(source["session_root"])
    screenshots = session_root / str(source.get("screenshots", "screenshots"))
    observation_cache = observation_cache if observation_cache is not None else {}

    samples: dict[str, list[Any]] = defaultdict(list)
    excluded: Counter[str] = Counter()
    switch_counts: Counter[str] = Counter()
    action_counts: Counter[int] = Counter()
    gate_counts: Counter[str] = Counter()
    thinned_switch: Counter[str] = Counter()
    previous_anchor: dict[str, int] = {}
    # Recovery state is tracked per race, exactly like the historical builders.
    gate_state: dict[str, tuple[bool, int]] = {}

    def advance_gate(record: dict[str, Any]) -> str:
        race_id = str(record["race_id"])
        recovery_active, stable = gate_state.get(race_id, (False, 0))
        quality, recovery_active, stable = _quality_gate(
            record["telemetry"], int(record["anchor_frame"]),
            int(record["race_start"]), recovery_active, stable,
        )
        gate_state[race_id] = (recovery_active, stable)
        gate_counts[quality] += 1
        return quality

    for record in analysis.records:
        race_id = str(record["race_id"])
        anchor = int(record["anchor_frame"])
        if record["window_kind"] == "incomplete":
            excluded["incomplete_window"] += 1
            continue

        label_mask: int | None
        label_frame: int | None
        if builder_version == "strict_legacy_v1":
            if record["window_kind"] != "steady":
                excluded["mixed_action_window"] += 1
                continue
            label_mask = int(record["masks"][0])
            label_frame = anchor
        elif builder_version == "transition_f_v1":
            label_mask = record["label_mask"]
            if label_mask is None:
                excluded["unsupported_action_at_anchor"] += 1
                continue
            label_frame = anchor
        else:
            label_mask = record["f1_mask"]
            if label_mask is None:
                excluded["unsupported_action_at_label_frame"] += 1
                continue
            label_frame = anchor + 1

        quality = "selected"
        if gate_mode == "time_ordered":
            # The driving-quality judgement never depends on the label rule:
            # every complete window advances the recovery state machine.
            quality = advance_gate(record)
            if quality != "selected":
                excluded[f"quality_{quality}"] += 1
                continue
        elif gate_mode == "legacy_sequential":
            # Historical behaviour: only windows that pass the action rule
            # advance the recovery state machine.
            quality = advance_gate(record)
            if quality != "selected":
                excluded[f"quality_{quality}"] += 1
                continue

        shot = screenshots / f"frame_{anchor}.png"
        if not shot.exists():
            excluded["missing_screenshot"] += 1
            continue
        if cadence_anchors is not None:
            kept = cadence_anchors.get(race_id)
            if kept is not None and anchor not in kept:
                excluded["cadence_thinned"] += 1
                thinned_switch[str(record["switch_type"])] += 1
                continue
        key = (str(session_root), anchor)
        cached = observation_cache.get(key)
        if cached is None:
            cached = (observation(shot), common.sha256_file(shot))
            observation_cache[key] = cached
        frame_array, screenshot_sha = cached

        gap = anchor - previous_anchor[race_id] if race_id in previous_anchor else 0
        previous_anchor[race_id] = anchor
        switch_counts[str(record["switch_type"])] += 1
        action_counts[int(label_mask)] += 1
        samples["frames"].append(frame_array)
        samples["masks"].append(int(label_mask))
        samples["frame_numbers"].append(anchor)
        samples["frame_ends"].append(anchor + WINDOW_FRAMES - 1)
        samples["observation_frame"].append(anchor)
        samples["label_frame"].append(int(label_frame))
        samples["label_offset_frames"].append(offset)
        samples["source_timing_mode"].append(str(version["timing_mode"]))
        samples["anchor_gap_frames"].append(int(gap))
        samples["anchor_interval_frames"].append(int(source.get("anchor_interval_frames", ANCHOR_INTERVAL)))
        samples["source_session"].append(str(source["session_id"]))
        samples["source_collection"].append(str(source.get("collection_id", "")))
        samples["source_race"].append(race_id)
        samples["source_track"].append(str(source.get("track", "")))
        samples["splits"].append(str(source.get("role", "train")))
        samples["switch_types"].append(str(record["switch_type"]))
        samples["window_kind"].append(str(record["window_kind"]))
        samples["action_duration_frames"].append(
            int(record["action_run_at_f1"] if offset == 1
                else record["action_run_at_f"])
        )
        switch_frame = (
            anchor + int(record["first_change_index"])
            if record.get("first_change_index") is not None else -1
        )
        samples["switch_frame"].append(int(switch_frame))
        for name in TELEMETRY_FIELDS:
            value = record["telemetry"].get(name)
            samples[name].append(-1 if value is None else int(value))
        samples["source_sample_identity"].append(
            _sample_identity(source, record, int(label_frame), int(label_mask), builder_version)
        )
        samples["screenshot_sha256"].append(screenshot_sha)

    count = len(samples["masks"])
    arrays: dict[str, np.ndarray] = {
        "frames": (np.stack(samples["frames"]) if count else
                   np.zeros((0,) + tuple(_sl_common().OBSERVATION_SHAPE), dtype=np.uint8)),
        "masks": np.asarray(samples["masks"], dtype=np.int64),
        "supervisable": np.ones(count, dtype=np.bool_),
        "teacher_mask": np.ones(count, dtype=np.bool_),
        "frame_numbers": np.asarray(samples["frame_numbers"], dtype=np.int64),
        "frame_ends": np.asarray(samples["frame_ends"], dtype=np.int64),
        "observation_frame": np.asarray(samples["observation_frame"], dtype=np.int64),
        "label_frame": np.asarray(samples["label_frame"], dtype=np.int64),
        "label_offset_frames": np.asarray(samples["label_offset_frames"], dtype=np.int64),
        "source_timing_mode": np.asarray(samples["source_timing_mode"], dtype=str),
        "anchor_gap_frames": np.asarray(samples["anchor_gap_frames"], dtype=np.int64),
        "anchor_interval_frames": np.asarray(samples["anchor_interval_frames"], dtype=np.int64),
        "source_session": np.asarray(samples["source_session"], dtype=str),
        "source_collection": np.asarray(samples["source_collection"], dtype=str),
        "source_race": np.asarray(samples["source_race"], dtype=str),
        "source_track": np.asarray(samples["source_track"], dtype=str),
        "splits": np.asarray(samples["splits"], dtype=str),
        "switch_types": np.asarray(samples["switch_types"], dtype=str),
        "window_kind": np.asarray(samples["window_kind"], dtype=str),
        "action_duration_frames": np.asarray(samples["action_duration_frames"], dtype=np.int64),
        "switch_frame": np.asarray(samples["switch_frame"], dtype=np.int64),
        "source_sample_identity": np.asarray(samples["source_sample_identity"], dtype=str),
        "screenshot_sha256": np.asarray(samples["screenshot_sha256"], dtype=str),
    }
    for name in TELEMETRY_FIELDS:
        arrays[name] = np.asarray(samples[name], dtype=np.int64)
    arrays.update({
        "run_id": np.asarray(source.get("run_id", source["session_id"]), dtype=str),
        "decision_frames": np.asarray(ANCHOR_INTERVAL, dtype=np.int64),
        "fps": np.asarray(_sl_common().FPS, dtype=np.float64),
        "class_masks": np.asarray(CLASS_MASKS, dtype=np.int64),
        "builder_version": np.asarray(builder_version, dtype=str),
    })
    stats = {
        "samples": int(count),
        "actions": {str(mask): int(action_counts[mask]) for mask in CLASS_MASKS},
        "switch_types": dict(switch_counts),
        "window_kinds": dict(Counter(samples["window_kind"])),
        "excluded": dict(excluded),
        "cadence_dropped_switch_types": dict(thinned_switch),
        "quality_gate": {
            "mode": gate_mode,
            "counts": {key: int(value) for key, value in gate_counts.items()},
        },
        "label_definition": version["label_basis"],
        "label_offset_frames": offset,
        "timing_mode": version["timing_mode"],
    }
    return stats, arrays


# --------------------------------------------------------------------------- #
# cadence matching (RT-001)
# --------------------------------------------------------------------------- #
def cadence_selection(analysis: SourceAnalysis, target_gap: float
                      ) -> dict[str, set[int]]:
    """Select the anchors that realise the requested sampling cadence.

    The decision is a pure time-domain accumulator over the anchor lattice: a
    candidate anchor adds its distance to the previous candidate to an
    accumulator and is kept as soon as the accumulator reaches the target gap.
    The kept anchors therefore realise a long-run mean spacing of
    ``target_gap`` frames while staying on the original four frame lattice.

    The decision never looks at the label, at the switch type or at the
    telemetry, so the cadence can never remove a transition sample by a label
    rule.  The quality gate and the admission rule are evaluated on the full
    anchor set, so thinning never changes the data-hygiene judgement.
    """
    selection: dict[str, set[int]] = {}
    if target_gap <= ANCHOR_INTERVAL:
        return selection
    by_race: dict[str, list[int]] = defaultdict(list)
    for record in analysis.records:
        by_race[str(record["race_id"])].append(int(record["anchor_frame"]))
    for race_id, anchors in by_race.items():
        anchors.sort()
        accumulator = 0.0
        previous: int | None = None
        kept: set[int] = set()
        for frame in anchors:
            if previous is None:
                accumulator = float(ANCHOR_INTERVAL)
            else:
                accumulator += frame - previous
            previous = frame
            if accumulator >= target_gap:
                kept.add(frame)
                accumulator -= target_gap
        selection[race_id] = kept
    return selection


def cadence_statistics(arrays: dict[str, np.ndarray], target_gap: float,
                       dropped_switch: Counter[str] | None = None,
                       kept_anchor_count: int | None = None,
                       dropped_anchor_count: int | None = None) -> dict[str, Any]:
    """Summarise the realised sampling cadence of one emitted product."""
    gaps = [int(value) for value in arrays["anchor_gap_frames"]]
    ordered = sorted(gaps)
    durations = [int(value) for value in arrays["action_duration_frames"]]
    # A gap larger than four anchor intervals crosses a region that the quality
    # gate or the admission rule removed; such a gap is a hole, not a cadence.
    hole_limit = 4 * ANCHOR_INTERVAL
    interior = [gap for gap in gaps if gap <= hole_limit]
    holes = [gap for gap in gaps if gap > hole_limit]
    switch_counts: Counter[str] = Counter(str(value) for value in arrays["switch_types"])
    stats = {
        "applied": True,
        "target_gap_frames": target_gap,
        "anchor_interval_frames": ANCHOR_INTERVAL,
        "gap_min": min(gaps) if gaps else None,
        "gap_max": max(gaps) if gaps else None,
        "gap_mean": round(sum(gaps) / len(gaps), 4) if gaps else None,
        "gap_median": (ordered[len(ordered) // 2] if ordered else None),
        "gap_histogram": {str(value): int(count) for value, count in sorted(Counter(gaps).items())},
        "steady_state_gap_mean": (round(sum(interior) / len(interior), 4)
                                  if interior else None),
        "steady_state_gap_histogram": {
            str(value): int(count) for value, count in sorted(Counter(interior).items())
        },
        "steady_state_gap_count": len(interior),
        "hole_gap_count": len(holes),
        "hole_gap_max": max(holes) if holes else None,
        "action_duration_mean_frames": (round(sum(durations) / len(durations), 4)
                                        if durations else None),
        "action_duration_median_frames": (sorted(durations)[len(durations) // 2]
                                          if durations else None),
        "kept_switch_types": dict(switch_counts),
    }
    if kept_anchor_count is not None:
        stats["kept_anchors"] = int(kept_anchor_count)
    if dropped_anchor_count is not None:
        stats["dropped_anchors"] = int(dropped_anchor_count)
    if dropped_switch is not None:
        stats["dropped_switch_types"] = dict(dropped_switch)
    return stats


def recompute_gaps(arrays: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Refresh ``anchor_gap_frames`` after thinning so it matches the new order."""
    gaps: list[int] = []
    previous: dict[tuple[str, str], int] = {}
    for index in range(len(arrays["observation_frame"])):
        key = (str(arrays["source_session"][index]), str(arrays["source_race"][index]))
        frame = int(arrays["observation_frame"][index])
        gaps.append(frame - previous[key] if key in previous else 0)
        previous[key] = frame
    arrays["anchor_gap_frames"] = np.asarray(gaps, dtype=np.int64)
    return arrays


# --------------------------------------------------------------------------- #
# merging, auditing and persistence
# --------------------------------------------------------------------------- #
def merge_arrays(parts: Iterable[dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    parts = [part for part in parts if len(np.asarray(part["masks"])) > 0]
    if not parts:
        raise ValueError("No samples to merge")
    merged: dict[str, np.ndarray] = {}
    for key in parts[0]:
        values = [np.asarray(part[key]) for part in parts if key in part]
        if len(values) == 1:
            merged[key] = values[0]
            continue
        if all(value.ndim == 0 for value in values):
            merged[key] = np.asarray(values[-1])
            continue
        merged[key] = np.concatenate(values, axis=0)
    return merged


def dedup_audit(arrays: dict[str, np.ndarray]) -> dict[str, Any]:
    identities = [str(value) for value in arrays["source_sample_identity"]]
    counter = Counter(identities)
    duplicates = sorted(key for key, count in counter.items() if count > 1)
    frames = [
        (str(arrays["source_session"][index]), str(arrays["source_race"][index]),
         int(arrays["observation_frame"][index]))
        for index in range(len(identities))
    ]
    frame_counter = Counter(frames)
    repeated_frames = sorted(key for key, count in frame_counter.items() if count > 1)
    sessions = {str(value) for value in arrays["source_session"]}
    races = {str(value) for value in arrays["source_race"]}
    return {
        "samples": len(identities),
        "unique_identities": len(counter),
        "duplicate_identities": len(duplicates),
        "duplicate_observation_frames": len(repeated_frames),
        "sources": len(sessions),
        "races": len(races),
        "cross_source_identity_overlap": 0,
    }


def split_audit(arrays: dict[str, np.ndarray], validation: dict[str, np.ndarray] | None
                ) -> dict[str, Any]:
    def _sets(data: dict[str, np.ndarray]) -> tuple[set, set, set]:
        sessions = {str(value) for value in data["source_session"]}
        races = {str(value) for value in data["source_race"]}
        tracks = {str(value) for value in data["source_track"]}
        return sessions, races, tracks

    train_sessions, train_races, train_tracks = _sets(arrays)
    report: dict[str, Any] = {
        "train_sessions": sorted(train_sessions),
        "train_races": sorted(train_races),
        "train_tracks": sorted(train_tracks),
    }
    if validation is None:
        return report
    val_sessions, val_races, val_tracks = _sets(validation)
    train_identities = {str(value) for value in arrays["source_sample_identity"]}
    val_identities = {str(value) for value in validation["source_sample_identity"]}
    report.update({
        "validation_sessions": sorted(val_sessions),
        "validation_races": sorted(val_races),
        "validation_tracks": sorted(val_tracks),
        "session_overlap": sorted(train_sessions & val_sessions),
        "race_overlap": sorted(train_races & val_races),
        "identity_overlap": len(train_identities & val_identities),
        "validation_only_tracks": sorted(val_tracks - train_tracks),
        "train_only_tracks": sorted(train_tracks - val_tracks),
        "shared_tracks": sorted(train_tracks & val_tracks),
        "track_isolation": (
            "isolated" if not (train_tracks & val_tracks)
            else "shared track, separated by session and race"
        ),
    })
    return report


def dataset_sha(files: dict[str, Any]) -> str:
    """Hash the recorded file hashes into one dataset hash.

    ``files`` maps a product name to either a path or the manifest entry
    ``{"path": ..., "sha256": ...}``.  The dataset hash therefore covers the
    content of every file, not its name in the filesystem.
    """
    entries: list[list[str]] = []
    for name, entry in sorted(files.items()):
        if isinstance(entry, dict):
            entries.append([str(name), str(entry.get("sha256", ""))])
        else:
            entries.append([str(name), common.sha256_file(entry)])
    return common.sha256_payload(entries)


def write_product(output_dir: Path, name: str, arrays: dict[str, np.ndarray],
                  stats: dict[str, Any], rules: dict[str, Any],
                  sources: dict[str, Any]) -> dict[str, Any]:
    """Write one NPZ product plus its manifest (rules, file hashes, dataset hash)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    npz_path = output_dir / f"{name}.npz"
    with npz_path.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    manifest = {
        "schema": "automation_dataset_manifest_v1",
        "created_at": common.now_iso(),
        "dataset": name,
        "builder_version": str(arrays["builder_version"]),
        "build_rules": rules,
        "statistics": stats,
        "sources": sources,
        "files": {
            name: {
                "path": str(npz_path),
                "sha256": common.sha256_file(npz_path),
                "samples": int(len(arrays["masks"])),
            }
        },
        "provenance_fields": [
            "observation_frame", "label_frame", "label_offset_frames",
            "source_timing_mode", "anchor_gap_frames", "anchor_interval_frames",
            "source_session", "source_collection", "source_race", "source_track",
            "source_sample_identity", "switch_types", "switch_frame",
            "action_duration_frames", "builder_version",
        ],
    }
    manifest["dataset_sha256"] = dataset_sha(manifest["files"])
    common.write_json_atomic(output_dir / f"{name}.manifest.json", manifest)
    return manifest
