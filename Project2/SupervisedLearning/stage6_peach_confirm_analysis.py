#!/usr/bin/env python3
"""Analyze the expanded confirmatory Combined vs Peach Racing V paired evaluation.

The frozen first-abnormal rules and the normal-phase origin rule are imported
from ``stage6_peach_closed_loop_analysis`` so that the expanded round and the
first round stay metric-compatible.  Nothing here re-defines an anomaly rule,
re-runs a closed-loop episode or re-scores an existing outcome.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from statistics import mean, median

from stage6_peach_closed_loop_analysis import (
    event_bouts,
    first_abnormal,
    progress,
    rate,
    stable_normal_origin,
)


ROOT = Path(__file__).resolve().parent
FIRST = ROOT / "stage6/evaluation/peach_racing_closed_loop"
CONFIRM = ROOT / "stage6/evaluation/peach_racing_closed_loop_confirm"
OUT = ROOT / "stage6/evaluation/peach_racing_closed_loop_confirm_analysis.json"

# Only Combined and Peach Racing V take part in the expanded pairing.  Peach
# Racing C keeps its first-round result and is not expanded.
MODELS = {"combined": "Combined", "peach_v": "Peach Racing V"}


def _steer_runs(labels: list[str]) -> list[int]:
    """Lengths of maximal consecutive steering runs (A-only breaks a run)."""
    runs: list[int] = []
    current = 0
    for label in labels:
        if label == "A":
            if current:
                runs.append(current)
            current = 0
        else:
            current += 1
    if current:
        runs.append(current)
    return runs


def _normal_phase_profile(steps: list[dict]) -> dict:
    """Straight / recenter / burst profile of a normal-phase slice."""
    if not steps:
        return {
            "decisions": 0,
            "predicted_counts": {},
            "straight_ratio": None,
            "left_ratio": None,
            "right_ratio": None,
            "recenter_ratio": None,
            "mean_steer_run": None,
            "max_steer_run": None,
            "mean_speed": None,
            "median_speed": None,
            "progress_span": 0,
            "elapsed_game_seconds": 0,
            "progress_per_second": None,
            "predicted_switch_rate": None,
            "predicted_direct_lr_rate": None,
        }
    labels = [s["predicted_label"] for s in steps]
    counts = Counter(labels)
    total = len(labels)
    steer_positions = [i for i, s in enumerate(steps) if s["predicted_label"] != "A"]
    recenter = sum(
        1 for i in steer_positions if i + 1 < total and steps[i + 1]["predicted_label"] == "A"
    )
    runs = _steer_runs(labels)
    speeds = [s["speed"] for s in steps]
    elapsed = (steps[-1]["time"] - steps[0]["time"]) / 100
    span = max(progress(s) for s in steps) - progress(steps[0])
    switch, direct = rate([s["predicted_mask"] for s in steps])
    return {
        "decisions": total,
        "predicted_counts": dict(counts),
        "straight_ratio": counts.get("A", 0) / total,
        "left_ratio": counts.get("Left+A", 0) / total,
        "right_ratio": counts.get("Right+A", 0) / total,
        "recenter_ratio": (recenter / len(steer_positions)) if steer_positions else None,
        "mean_steer_run": (mean(runs) if runs else None),
        "max_steer_run": (max(runs) if runs else None),
        "mean_speed": mean(speeds),
        "median_speed": median(speeds),
        "progress_span": span,
        "elapsed_game_seconds": elapsed,
        "progress_per_second": (span / elapsed) if elapsed > 0 else None,
        "predicted_switch_rate": switch,
        "predicted_direct_lr_rate": direct,
    }


def _lap_times(steps: list[dict]) -> list[dict]:
    """Race-clock time of each lap transition observed after the takeover."""
    rows: list[dict] = []
    previous_lap = steps[0]["lap"] if steps else 0
    for step in steps:
        lap = int(step["lap"])
        if lap > previous_lap:
            rows.append({
                "lap_completed": previous_lap,
                "next_lap": lap,
                "race_clock_raw": step["time"],
                "race_clock_seconds": step["time"] / 100,
            })
            previous_lap = lap
    return rows


def analyze_run(run_dir: Path) -> dict:
    events = [json.loads(x) for x in (run_dir / "events.jsonl").read_text().splitlines()]
    validation = next(x for x in events if x["type"] == "start_state_validation")
    start = next(x for x in events if x["type"] == "run_start")
    steps = [x for x in events if x["type"] == "control_step"]
    summary = json.loads((run_dir / "summary.json").read_text())

    start_frame = start["state"]["frame"]
    start_raw = int(start["state"]["time"])

    primary = first_abnormal(steps, start_frame)
    origin = stable_normal_origin(steps, start_frame)
    secondary = first_abnormal(steps, start_frame, origin) if origin is not None else None
    end = secondary["index"] if secondary else len(steps)
    normal_steps = steps[origin:end] if origin is not None else []

    predicted = [s["predicted_mask"] for s in steps]
    executed = [s["executed_mask"] for s in steps]
    psw, plr = rate(predicted)
    esw, elr = rate(executed)

    official_raw = summary.get("official_game_time_raw")
    laps = _lap_times(steps)

    return {
        "run_id": summary["run_id"],
        "condition": run_dir.name.rsplit("normal_", 1)[-1],
        "start_validation": validation["status"],
        "start_validation_mismatches": validation.get("mismatches", []),
        "initial_state": start["state"],
        "termination": summary["end_reason"],
        "official_game_time_raw": official_raw,
        "official_game_time_seconds": summary.get("official_game_time_seconds"),
        "elapsed_game_seconds": (
            (official_raw - start_raw) / 100 if official_raw is not None else None
        ),
        "wall_seconds": summary.get("wall_seconds"),
        "decisions": len(steps),
        "budget": summary.get("budget"),
        "place_display_candidate": (
            summary.get("official_finish", {}).get("place_display_candidate")
            if summary.get("official_finish") else None
        ),
        "lap3_crossed": bool(summary.get("lap3_crossing")),
        "lap_transitions": laps,
        "primary_frozen_first_abnormal": primary,
        "post_stabilization_exploratory": {
            "origin_index": origin,
            "origin_game_time_raw": steps[origin]["time"] if origin is not None else None,
            "first_abnormal": secondary,
            "normal_phase": _normal_phase_profile(normal_steps),
        },
        "whole_run": {
            "predicted_action_counts": dict(Counter(s["predicted_label"] for s in steps)),
            "executed_action_counts": dict(Counter(s["executed_label"] for s in steps)),
            "predicted_switch_rate": psw,
            "predicted_direct_lr_rate": plr,
            "executed_switch_rate": esw,
            "executed_direct_lr_rate": elr,
            "steering_limiter_overrides": sum(bool(s["steer_override"]) for s in steps),
            **event_bouts(steps),
        },
    }


def collect(base: Path, slug: str) -> list[dict]:
    root = base / slug
    if not root.exists():
        return []
    dirs = sorted(p for p in root.iterdir() if p.is_dir() and "normal_start" in p.name)
    return [analyze_run(p) for p in dirs]


def _agg(runs: list[dict]) -> dict:
    def mean_of(getter, only=None):
        values = [
            getter(r) for r in runs
            if getter(r) is not None and (only is None or only(r))
        ]
        return mean(values) if values else None

    normal = [r["post_stabilization_exploratory"]["normal_phase"] for r in runs]
    return {
        "valid_starts": sum(r["start_validation"] == "passed" for r in runs),
        "official_finishes": sum(r["termination"] == "official_finish_candidate" for r in runs),
        "mean_elapsed_game_seconds": mean_of(lambda r: r["elapsed_game_seconds"]),
        "median_elapsed_game_seconds": median(
            [r["elapsed_game_seconds"] for r in runs if r["elapsed_game_seconds"] is not None]
        ) if any(r["elapsed_game_seconds"] is not None for r in runs) else None,
        "mean_official_game_time_seconds": mean_of(lambda r: r["official_game_time_seconds"]),
        "mean_decisions": mean_of(lambda r: r["decisions"]),
        "mean_predicted_switch_rate": mean_of(
            lambda r: r["whole_run"]["predicted_switch_rate"]),
        "mean_predicted_direct_lr_rate": mean_of(
            lambda r: r["whole_run"]["predicted_direct_lr_rate"]),
        "mean_executed_switch_rate": mean_of(
            lambda r: r["whole_run"]["executed_switch_rate"]),
        "mean_executed_direct_lr_rate": mean_of(
            lambda r: r["whole_run"]["executed_direct_lr_rate"]),
        "mean_off_course_bouts": mean_of(lambda r: r["whole_run"]["off_course_bouts"]),
        "mean_wrong_way_bouts": mean_of(lambda r: r["whole_run"]["wrong_way_bouts"]),
        "mean_steer_overrides": mean_of(
            lambda r: r["whole_run"]["steering_limiter_overrides"]),
        "mean_normal_straight_ratio": mean_of(
            lambda r: r["post_stabilization_exploratory"]["normal_phase"]["straight_ratio"]),
        "mean_normal_left_ratio": mean_of(
            lambda r: r["post_stabilization_exploratory"]["normal_phase"]["left_ratio"]),
        "mean_normal_right_ratio": mean_of(
            lambda r: r["post_stabilization_exploratory"]["normal_phase"]["right_ratio"]),
        "mean_normal_recenter_ratio": mean_of(
            lambda r: r["post_stabilization_exploratory"]["normal_phase"]["recenter_ratio"]),
        "mean_normal_speed": mean_of(
            lambda r: r["post_stabilization_exploratory"]["normal_phase"]["mean_speed"]),
        "mean_normal_progress_per_second": mean_of(
            lambda r: r["post_stabilization_exploratory"]["normal_phase"]["progress_per_second"]),
        "runs_without_post_stabilization_anomaly": sum(
            r["post_stabilization_exploratory"]["first_abnormal"] is None for r in runs),
    }


def main() -> None:
    result = {
        "schema": "stage6_peach_closed_loop_confirm_analysis_v1",
        "frozen_rules_reused_from": "stage6_peach_closed_loop_analysis.py",
        "rounds": {},
        "models": {},
    }

    for round_name, base in (("first_round", FIRST), ("confirm_round", CONFIRM)):
        per_round: dict[str, dict] = {}
        for slug, label in MODELS.items():
            runs = collect(base, slug)
            if runs:
                per_round[label] = {"runs": runs, "aggregate": _agg(runs)}
        result["rounds"][round_name] = per_round

    # Merged view: the three first-round starts plus the three confirm starts.
    merged: dict[str, dict] = {}
    for slug, label in MODELS.items():
        runs = []
        for base in (FIRST, CONFIRM):
            runs.extend(collect(base, slug))
        if runs:
            merged[label] = {"runs": runs, "aggregate": _agg(runs)}
    result["models"] = merged

    # Per-start paired deltas (Peach Racing V minus Combined).
    paired: dict[str, dict] = {}
    for round_name in ("first_round", "confirm_round"):
        block = result["rounds"][round_name]
        if "Combined" not in block or "Peach Racing V" not in block:
            continue
        combined = {r["condition"]: r for r in block["Combined"]["runs"]}
        peach = {r["condition"]: r for r in block["Peach Racing V"]["runs"]}
        rows = []
        for condition in sorted(set(combined) | set(peach)):
            c = combined.get(condition)
            p = peach.get(condition)
            if not c or not p:
                continue
            cn = c["post_stabilization_exploratory"]["normal_phase"]
            pn = p["post_stabilization_exploratory"]["normal_phase"]
            rows.append({
                "condition": condition,
                "combined_elapsed_game_seconds": c["elapsed_game_seconds"],
                "peach_v_elapsed_game_seconds": p["elapsed_game_seconds"],
                "elapsed_delta_seconds": (
                    p["elapsed_game_seconds"] - c["elapsed_game_seconds"]
                    if c["elapsed_game_seconds"] is not None
                    and p["elapsed_game_seconds"] is not None else None
                ),
                "combined_official_game_time_seconds": c["official_game_time_seconds"],
                "peach_v_official_game_time_seconds": p["official_game_time_seconds"],
                "combined_decisions": c["decisions"],
                "peach_v_decisions": p["decisions"],
                "combined_normal_straight_ratio": cn["straight_ratio"],
                "peach_v_normal_straight_ratio": pn["straight_ratio"],
                "combined_normal_speed": cn["mean_speed"],
                "peach_v_normal_speed": pn["mean_speed"],
                "combined_normal_progress_per_second": cn["progress_per_second"],
                "peach_v_normal_progress_per_second": pn["progress_per_second"],
                "combined_normal_switch_rate": cn["predicted_switch_rate"],
                "peach_v_normal_switch_rate": pn["predicted_switch_rate"],
                "combined_normal_direct_lr_rate": cn["predicted_direct_lr_rate"],
                "peach_v_normal_direct_lr_rate": pn["predicted_direct_lr_rate"],
                "combined_off_course_bouts": c["whole_run"]["off_course_bouts"],
                "peach_v_off_course_bouts": p["whole_run"]["off_course_bouts"],
                "combined_wrong_way_bouts": c["whole_run"]["wrong_way_bouts"],
                "peach_v_wrong_way_bouts": p["whole_run"]["wrong_way_bouts"],
                "combined_termination": c["termination"],
                "peach_v_termination": p["termination"],
            })
        paired[round_name] = rows
    result["paired_per_start"] = paired

    result["method_note"] = (
        "Primary first-abnormal rules are the frozen ones from the first round and are "
        "reported verbatim, including the startup transient they always trigger. "
        "Post-stabilization fields start only after eight consecutive normal decisions "
        "following the 180-frame grace period; a run with no such anomaly keeps "
        "first_abnormal = null instead of recording 0. Elapsed game seconds are measured "
        "relative to the loaded state, while official game time is the absolute race clock."
    )

    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(OUT)
    for label, data in result["models"].items():
        print(label, json.dumps(data["aggregate"], sort_keys=True))


if __name__ == "__main__":
    main()
