"""Stage 3 baseline triage and recovery-dataset quality reporting."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from . import common, evaluation, stage2_manifest


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _nearest_control(rows: list[dict[str, Any]], frame: int) -> dict[str, Any]:
    controls = [row for row in rows if row.get("type") == "control_step"]
    if not controls:
        return {}
    return min(controls, key=lambda row: abs(int(row.get("frame_end", -1)) - int(frame)))


def analyze_baseline_case(
    case: evaluation.PerturbationCase,
    run_dir: Path,
    post_window_frames: int = 240,
) -> dict[str, Any]:
    summary = _read_json(run_dir / "summary.json")
    rows = _read_jsonl(run_dir / "events.jsonl")
    perturbation_start = next(
        (row for row in rows if row.get("type") == "perturbation_start"), {}
    )
    control_return = next(
        (row for row in rows if row.get("type") == "control_return"), {}
    )
    return_frame = int(control_return.get("frame", -1))
    return_state = _nearest_control(rows, return_frame)
    post = [
        row for row in rows
        if row.get("type") == "control_step"
        and return_frame <= int(row.get("frame_end", -1)) <= return_frame + post_window_frames
    ]
    wrong_way_steps = sum(
        isinstance(row.get("isGoingBackwards"), int)
        and int(row["isGoingBackwards"]) > 15
        for row in post
    )
    low_speed_steps = sum(
        isinstance(row.get("speed"), int) and int(row["speed"]) < 200
        for row in post
    )
    offroad_steps = sum(row.get("terrainType") == 4 for row in post)
    recovery = summary.get("recovery") or {}
    status = recovery.get("status") or "unscored"
    priority_score = (
        (100 if status == "failed" else 30 if status == "unscored" else 0)
        + 2 * wrong_way_steps
        + low_speed_steps
        + offroad_steps
    )
    return {
        "case_id": case.case_id,
        "split": case.split,
        "description": case.description,
        "action_mask": case.action_mask,
        "action_label": common.mask_label(case.action_mask),
        "duration_frames": case.duration_frames,
        "trigger_after_frames": case.trigger_after_frames,
        "baseline_run": summary.get("run_id"),
        "baseline_recovery_status": status,
        "baseline_recovery_frames": recovery.get("recovery_frames"),
        "official_finish": bool(summary.get("official_finish")),
        "game_time_seconds": summary.get("official_game_time_seconds"),
        "release_frame": return_frame,
        "release_state": {
            name: return_state.get(name)
            for name in ("lap", "cp", "speed", "isGoingBackwards", "terrainType")
        },
        "post_window_frames": post_window_frames,
        "post_window_steps": len(post),
        "wrong_way_steps": wrong_way_steps,
        "low_speed_steps": low_speed_steps,
        "offroad_steps": offroad_steps,
        "priority_score": priority_score,
        "perturbation_screenshot": perturbation_start.get("screenshot"),
        "return_screenshot": control_return.get("screenshot"),
    }


def prepare_pilot(
    case_file: str | Path,
    baseline_root: str | Path,
    output_dir: str | Path,
    state_path: str | Path,
    parent_race_id: str,
    pilot_size: int = 3,
) -> dict[str, Any]:
    """Rank only training-candidate cases and freeze a small diverse pilot."""
    case_file = Path(case_file)
    baseline_root = Path(baseline_root)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    cases = evaluation.load_cases(case_file)
    evidence: list[dict[str, Any]] = []
    case_by_id = {case.case_id: case for case in cases}
    for case in cases:
        matches = list(baseline_root.glob(
            f"stage1_4_C_perturbed_full_{case.case_id}_repeat_01"
        ))
        if matches:
            evidence.append(analyze_baseline_case(case, matches[0]))

    candidates = [row for row in evidence if row["split"] == "training_candidate"]
    candidates.sort(key=lambda row: (-int(row["priority_score"]), row["case_id"]))

    # Prefer distinct perturbation families before adding a second case from the
    # same family.  This keeps the pilot small while covering release/left/right.
    def family(mask: int) -> str:
        if int(mask) == 0:
            return "release"
        if int(mask) & (1 << common.KEY_BITS["left"]):
            return "left"
        if int(mask) & (1 << common.KEY_BITS["right"]):
            return "right"
        return "other"

    selected: list[dict[str, Any]] = []
    used: set[str] = set()
    for row in candidates:
        group = family(int(row["action_mask"]))
        if group not in used:
            selected.append(row)
            used.add(group)
        if len(selected) == pilot_size:
            break
    if len(selected) < pilot_size:
        for row in candidates:
            if row not in selected:
                selected.append(row)
            if len(selected) == pilot_size:
                break

    manifest_cases = []
    for index, row in enumerate(selected, 1):
        case = case_by_id[row["case_id"]]
        manifest_cases.append({
            "order": index,
            **case.__dict__,
            "state_path": str(Path(state_path)),
            "parent_race_id": parent_race_id,
            "baseline_evidence": row,
        })

    payload = {
        "schema": "stage3_recovery_pilot_v1",
        "created_at": datetime.now().isoformat(),
        "source_case_file": str(case_file),
        "source_baseline_root": str(baseline_root),
        "selection_policy": (
            "failed training_candidate cases ranked by wrong-way, low-speed and "
            "off-road evidence; distinct release/left/right families first"
        ),
        "sealed_cases_excluded": True,
        "tuning_cases_excluded": True,
        "cases": manifest_cases,
        "all_training_candidate_evidence": candidates,
    }
    (output_dir / "pilot_manifest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        "# Stage 3 Recovery Pilot Plan", "",
        f"- Pilot cases: {len(manifest_cases)}",
        "- Selection: training candidates only; tuning and sealed-test excluded",
        "- Teacher labels: A / A+Left / A+Right only", "",
        "| Order | Case | Baseline | Release state | Evidence |",
        "|---:|---|---|---|---|",
    ]
    for row in manifest_cases:
        ev = row["baseline_evidence"]
        state = ev["release_state"]
        lines.append(
            f"| {row['order']} | `{row['case_id']}` ({ev['action_label']}, "
            f"{row['duration_frames']}f) | {ev['baseline_recovery_status']} | "
            f"lap={state.get('lap')}, cp={state.get('cp')}, speed={state.get('speed')}, "
            f"terrain={state.get('terrainType')} | wrong={ev['wrong_way_steps']}, "
            f"low-speed={ev['low_speed_steps']}, off-road={ev['offroad_steps']} |"
        )
    (output_dir / "pilot_plan.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload


def quality_report(paths: list[str | Path]) -> dict[str, Any]:
    """Validate Stage 3 NPZ files and aggregate trainable-label coverage."""
    rows = []
    action_counts: Counter[int] = Counter()
    source_counts: Counter[str] = Counter()
    for value in paths:
        path = Path(value)
        manifest_path = path.with_suffix(".manifest.json")
        manifest = _read_json(manifest_path) if manifest_path.exists() else None
        validation = stage2_manifest.validate_npz(path, manifest)
        with np.load(path, allow_pickle=False) as data:
            supervisable = np.asarray(data["supervisable"], dtype=np.bool_)
            masks = np.asarray(data["masks"], dtype=np.int64)
            sources = [str(value) for value in data["sources"]]
            valid_masks = masks[supervisable]
            action_counts.update(int(mask) for mask in valid_masks)
            source_counts.update(sources)
            sample_count = len(masks)
            valid_count = int(supervisable.sum())
            conflict_count = sample_count - valid_count
            duplicate_frames = sample_count - len(np.unique(data["frame_numbers"]))
        rows.append({
            "path": str(path),
            "run_id": None if manifest is None else manifest.get("run_id"),
            "case_id": None if manifest is None else manifest.get("case_id"),
            "case_split": None if manifest is None else manifest.get("case_split"),
            "valid": validation.valid,
            "errors": validation.errors,
            "warnings": validation.warnings,
            "teacher_samples": sample_count,
            "supervisable_samples": valid_count,
            "conflict_samples": conflict_count,
            "valid_fraction": valid_count / sample_count if sample_count else 0.0,
            "duplicate_frame_numbers": duplicate_frames,
            "recovery": None if manifest is None else manifest.get("recovery"),
        })
    return {
        "schema": "stage3_recovery_quality_v1",
        "created_at": datetime.now().isoformat(),
        "files": rows,
        "valid_files": sum(row["valid"] for row in rows),
        "total_files": len(rows),
        "total_teacher_samples": sum(row["teacher_samples"] for row in rows),
        "total_supervisable_samples": sum(row["supervisable_samples"] for row in rows),
        "action_counts": {
            common.mask_label(mask): count for mask, count in sorted(action_counts.items())
        },
        "source_counts": dict(source_counts),
        "covered_cases": sorted({row["case_id"] for row in rows if row["case_id"]}),
    }

