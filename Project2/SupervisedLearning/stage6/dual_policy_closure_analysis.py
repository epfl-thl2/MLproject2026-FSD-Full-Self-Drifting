#!/usr/bin/env python3
"""Analyse the dual-policy closed loop against the frozen A1 baselines.

Frozen anomaly rules are reused from stage6_normal_start_analysis, which only
normalises the lap-2005 prestart sentinel.  Realtime Selector events are added
as a separate block; they are never used to re-score the frozen rules.
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import stage6_normal_start_analysis as base  # noqa: E402

OUT = ROOT / "stage6/evaluation/dual_policy_closed_loop_analysis.json"
NORMAL_START = ROOT / "stage6/evaluation/normal_start_analysis.json"
DUAL_ROOT = ROOT / "stage6/evaluation/dual_policy_closed_loop/dual"


def bout_lengths(steps: list[dict], predicate) -> list[int]:
    rows: list[int] = []
    current = 0
    for step in steps:
        if predicate(step):
            current += 1
        elif current:
            rows.append(current)
            current = 0
    if current:
        rows.append(current)
    return rows


def describe(values: list[int]) -> dict:
    if not values:
        return {"count": 0, "median": None, "max": None, "total": 0}
    return {
        "count": len(values),
        "median": statistics.median(values),
        "max": max(values),
        "total": sum(values),
    }


def selector_block(run_dir: Path) -> dict:
    events = [json.loads(row) for row in
              (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    steps = [event for event in events if event["type"] == "control_step"]
    switches: list[dict] = []
    stalls: list[dict] = []
    current_decision = None
    for event in events:
        if event["type"] == "control_step":
            current_decision = int(event["decision"])
        elif event["type"] == "policy_switch":
            switches.append(dict(event, decision_index=current_decision))
        elif event["type"] == "recovery_stalled":
            stalls.append(event)
    bouts: list[dict] = []
    entry = None
    for event in switches:
        if event["to_policy"] == "recovery" and entry is None:
            entry = event
        elif (event["to_policy"] == "racing" and entry is not None):
            bouts.append({
                "entry_decision": entry["decision_index"],
                "exit_decision": event["decision_index"],
                "entry_reason": entry["reason"],
                "duration_decisions": (
                    None if None in (entry["decision_index"], event["decision_index"])
                    else event["decision_index"] - entry["decision_index"] + 1
                ),
                "duration_frames": int(event["frame"]) - int(entry["frame"]),
            })
            entry = None
    gaps = [
        int(right["frame"]) - int(left["frame"])
        for left, right in zip(switches, switches[1:])
    ]
    short_gaps = [gap for gap in gaps if gap < 120]
    return {
        "final_policy": summary["policy"]["final_policy"],
        "final_reason": summary["policy"]["final_reason"],
        "switches": len(switches),
        "switch_reasons": dict(Counter(event["reason"] for event in switches)),
        "recovery_entries": sum(
            1 for event in switches if event["to_policy"] == "recovery"
        ),
        "recovery_exits": sum(
            1 for event in switches if event["to_policy"] == "racing"
        ),
        "recovery_success_rate": (
            len(bouts) / sum(1 for event in switches
                             if event["to_policy"] == "recovery")
            if any(event["to_policy"] == "recovery" for event in switches) else None
        ),
        "recovery_bouts": bouts,
        "recovery_duration_decisions": [
            bout["duration_decisions"] for bout in bouts
            if bout["duration_decisions"] is not None
        ],
        "open_recovery_at_end": entry is not None,
        "stalled_events": len(stalls),
        "switches_per_1000_decisions": (
            1000.0 * len(switches) / len(steps) if steps else None
        ),
        "switch_frame_gaps": gaps,
        "short_gap_switches_under_2s": len(short_gaps),
        "latency": {
            "load_seconds": summary["policy"]["load_seconds"],
            "mean_inference_ms": summary["policy"]["mean_inference_ms"],
            "mean_decision_cycle_ms": summary["policy"]["mean_decision_cycle_ms"],
            "max_decision_cycle_ms": summary["policy"]["max_decision_cycle_ms"],
            "frames_per_decision": summary["policy"]["frames_per_decision"],
        },
    }


def anomaly_block(run_dir: Path, analysis: dict) -> dict:
    events = [json.loads(row) for row in
              (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    steps = [event for event in events if event["type"] == "control_step"]
    start_frame = analysis["initial_state"]["frame"]
    off = bout_lengths(steps, lambda step: step["terrainType"] in (3, 4))
    wrong = bout_lengths(steps, lambda step: step["isGoingBackwards"] in (16, 24))
    low = bout_lengths(
        steps,
        lambda step: (step["frame"] >= start_frame + 180 and step["speed"] < 100),
    )
    progress_values = [base.normalised_progress(step) for step in steps]
    no_gain = []
    current = 0
    for index in range(1, len(progress_values)):
        if progress_values[index] <= max(progress_values[:index]):
            current += 1
        else:
            if current:
                no_gain.append(current)
            current = 0
    if current:
        no_gain.append(current)
    return {
        "off_course_bouts": describe(off),
        "wrong_way_bouts": describe(wrong),
        "low_speed_bouts": describe(low),
        "progress_stall_windows_150plus": sum(1 for row in no_gain if row >= 150),
        "first_anomaly": analysis["first_anomaly"],
        "pre_anomaly_decisions": (
            analysis["first_anomaly"]["index"]
            if analysis["first_anomaly"] else len(steps)
        ),
        "off_course_ratio": analysis["whole_run"]["off_course_ratio"],
        "wrong_way_ratio": analysis["whole_run"]["wrong_way_ratio"],
    }


def compact(analysis: dict) -> dict:
    normal = analysis["post_stabilization_exploratory"]["normal_phase"]
    whole = analysis["whole_run"]
    accounting = analysis["frame_accounting"]
    return {
        "run_id": analysis["run_id"],
        "run_dir": analysis["run_dir"],
        "condition": analysis["condition"],
        "valid_start": analysis["start_validity"]["both_checks_passed"],
        "termination": analysis["termination"],
        "elapsed_game_seconds": analysis["elapsed_game_seconds"],
        "decisions": analysis["decisions"],
        "lap_transitions": analysis["lap_transitions"],
        "normal_phase": normal,
        "whole_run": {
            "predicted_switch_rate": whole["predicted_switch_rate"],
            "predicted_direct_lr_rate": whole["predicted_direct_lr_rate"],
            "executed_switch_rate": whole["executed_switch_rate"],
            "executed_direct_lr_rate": whole["executed_direct_lr_rate"],
            "steering_limiter_overrides": whole["steering_limiter_overrides"],
            "off_course_ratio": whole["off_course_ratio"],
            "wrong_way_ratio": whole["wrong_way_ratio"],
        },
        "frame_accounting": accounting,
    }


def median_or_none(values: list) -> float | None:
    usable = [value for value in values if value is not None]
    return statistics.median(usable) if usable else None


def aggregate(rows: list[dict]) -> dict:
    return {
        "n": len(rows),
        "valid_starts": sum(row["valid_start"] for row in rows),
        "official_finishes": sum(
            1 for row in rows if row["termination"] == "official_finish_candidate"
        ),
        "elapsed_game_seconds_median": median_or_none(
            [row["elapsed_game_seconds"] for row in rows]
        ),
        "elapsed_game_seconds_range": (
            [min(row["elapsed_game_seconds"] for row in rows
                 if row["elapsed_game_seconds"] is not None),
             max(row["elapsed_game_seconds"] for row in rows
                 if row["elapsed_game_seconds"] is not None)]
            if any(row["elapsed_game_seconds"] is not None for row in rows) else None
        ),
        "decisions_median": median_or_none([row["decisions"] for row in rows]),
        "predicted_switch_rate_median": median_or_none(
            [row["whole_run"]["predicted_switch_rate"] for row in rows]
        ),
        "executed_switch_rate_median": median_or_none(
            [row["whole_run"]["executed_switch_rate"] for row in rows]
        ),
        "steering_overrides_median": median_or_none(
            [row["whole_run"]["steering_limiter_overrides"] for row in rows]
        ),
        "off_course_ratio_median": median_or_none(
            [row["whole_run"]["off_course_ratio"] for row in rows]
        ),
        "wrong_way_ratio_median": median_or_none(
            [row["whole_run"]["wrong_way_ratio"] for row in rows]
        ),
        "pre_anomaly_decisions_median": median_or_none(
            [row["anomaly"]["pre_anomaly_decisions"] for row in rows]
        ),
        "normal_phase_decisions_median": median_or_none(
            [row["normal_phase"]["decisions"] for row in rows]
        ),
        "normal_phase_switch_rate_median": median_or_none(
            [row["normal_phase"]["predicted_switch_rate"] for row in rows]
        ),
        "normal_phase_straight_ratio_median": median_or_none(
            [row["normal_phase"]["straight_ratio"] for row in rows]
        ),
        "off_course_bout_duration_median": median_or_none(
            [row["anomaly"]["off_course_bouts"]["median"] for row in rows]
        ),
        "wrong_way_bout_duration_median": median_or_none(
            [row["anomaly"]["wrong_way_bouts"]["median"] for row in rows]
        ),
        "selector_switches_median": median_or_none(
            [row["selector"]["switches"] for row in rows
             if row["selector"] is not None]
        ),
        "recovery_success_rate_median": median_or_none(
            [row["selector"]["recovery_success_rate"] for row in rows
             if row["selector"] is not None]
        ),
        "recovery_duration_decisions_median": median_or_none(
            [median_or_none(row["selector"]["recovery_duration_decisions"])
             for row in rows if row["selector"] is not None]
        ),
        "mean_inference_ms_median": median_or_none(
            [row["selector"]["latency"]["mean_inference_ms"] for row in rows
             if row["selector"] is not None]
        ),
        "mean_decision_cycle_ms_median": median_or_none(
            [row["selector"]["latency"]["mean_decision_cycle_ms"] for row in rows
             if row["selector"] is not None]
        ),
        "frames_per_decision_median": median_or_none(
            [row["selector"]["latency"]["frames_per_decision"] for row in rows
             if row["selector"] is not None]
        ),
    }


def main() -> int:
    dual_dirs = sorted(
        path.parent for path in DUAL_ROOT.rglob("events.jsonl")
        if "smoke" not in path.parts
    )
    if len(dual_dirs) != 3:
        raise ValueError(f"Expected 3 dual runs, found {len(dual_dirs)}")
    dual_rows = []
    for run_dir in dual_dirs:
        analysis = base.analyze_run(run_dir, "standing_grid", "dual_policy_closed_loop")
        row = compact(analysis)
        row["anomaly"] = anomaly_block(run_dir, analysis)
        row["selector"] = selector_block(run_dir)
        dual_rows.append(row)

    previous = json.loads(NORMAL_START.read_text(encoding="utf-8"))
    baseline_rows = []
    for measurement in previous["measurements"]:
        if measurement["condition"] != "standing_grid_a1":
            continue
        analysis = base.analyze_run(
            ROOT / measurement["run_dir"], "standing_grid",
            measurement["measurement_source"],
        )
        row = compact(analysis)
        row["model"] = measurement["model"]
        row["anomaly"] = anomaly_block(ROOT / measurement["run_dir"], analysis)
        row["selector"] = None
        baseline_rows.append(row)

    by_model: dict[str, list[dict]] = {}
    for row in baseline_rows:
        by_model.setdefault(row["model"], []).append(row)
    by_model["Dual Policy"] = dual_rows

    payload = {
        "schema": "dual_policy_closed_loop_analysis_v1",
        "protocol": "stage6/evaluation/DUAL_POLICY_DESIGN.md",
        "selector_config": "stage6/evaluation/cases/dual_policy_config_v1.json",
        "progress_basis": "lap 2005 (prestart sentinel) normalised to lap 0",
        "comparison_note": (
            "Only A1 standing-grid measurements are compared. Baselines are reused "
            "unchanged from normal_start_analysis.json; only Dual Policy x3 is new."
        ),
        "runs": {name: rows for name, rows in by_model.items()},
        "aggregates": {name: aggregate(rows) for name, rows in by_model.items()},
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    for name, stats in payload["aggregates"].items():
        print(name, json.dumps({
            key: stats[key] for key in (
                "n", "official_finishes", "elapsed_game_seconds_median",
                "pre_anomaly_decisions_median", "off_course_bout_duration_median",
                "wrong_way_bout_duration_median", "selector_switches_median",
                "recovery_success_rate_median", "mean_inference_ms_median",
            )
        }, ensure_ascii=False))
    print(f"Analysis: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
