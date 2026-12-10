#!/usr/bin/env python3
"""Analysis for the normal-start Racing evaluation.

The frozen anomaly rules live in ``stage6_peach_closed_loop_analysis`` and are
reused unchanged.  The single deliberate change is the *progress basis*:

``progress()`` used the raw ``lap`` field.  On a standing start the game reports
the prestart sentinel ``lap == 2005`` for roughly the first 20 decisions, so
``max_progress`` froze at ``2005 * 8 = 16040`` and the frozen ``progress_stall``
rule fired at a fixed decision index no matter how well the kart drove.  Here
the sentinel is normalised to lap 0.  The sentinel keeps its meaning - it still
says "lap not yet established" - it just may not be used as a progress value.

The module also adds the two things the normal-start protocol needs:

* ``start_state_fitness`` - a start is only usable when the loaded telemetry
  suits the *purpose* of the condition (standing grid / rolling start / local
  segment), on top of the harness' file-load validation.
* ``launch_phase`` - the standing launch is reported separately, so the
  standing and the low speed that belong to a normal start are never scored as
  abnormal driving.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean, median

import stage6_peach_closed_loop_analysis as frozen
from stage6_peach_closed_loop_analysis import event_bouts, first_abnormal, rate


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "stage6/evaluation/normal_start_analysis.json"

PRESTART_SENTINEL_LAP = 2005
DRIVABLE_TERRAIN = (0, 1, 2)
VALID_RACE_STATES = (81, 113, 115, 117)


def normalised_progress(step: dict) -> int:
    """Checkpoint progress with the prestart sentinel mapped to lap 0."""
    lap = int(step["lap"])
    if lap == PRESTART_SENTINEL_LAP:
        lap = 0
    return max(0, lap) * 8 + max(0, int(step["cp"])) // 4


# Single implementation of the frozen rules; only the progress basis changes.
frozen.progress = normalised_progress


def start_state_fitness(state: dict, start_class: str) -> dict:
    """Check that the loaded state suits the purpose of the condition.

    The harness' ``start_state_validation`` already proves that the loaded file
    is the declared file.  This function answers the different question: is the
    driving state inside this file appropriate for the experiment?
    """
    terrain = state.get("terrainType")
    speed = state.get("speed")
    cp = state.get("cp")
    lap = state.get("lap")
    backwards = state.get("isGoingBackwards")
    race_state = state.get("race_state")

    failures: list[str] = []
    if terrain not in DRIVABLE_TERRAIN:
        failures.append(f"terrainType {terrain} is not drivable")
    if backwards not in (0, 8):
        failures.append(f"isGoingBackwards {backwards} is a backwards state")
    if race_state not in VALID_RACE_STATES:
        failures.append(f"race_state {race_state} is not a race snapshot")

    if start_class == "standing_grid":
        if speed != 0:
            failures.append(f"speed {speed} is not a standing start")
        if cp != 0:
            failures.append(f"cp {cp} is not the start grid")
        if lap not in (0, PRESTART_SENTINEL_LAP):
            failures.append(f"lap {lap} is neither lap 0 nor the prestart sentinel")
    elif start_class == "rolling_start":
        if not speed or speed <= 0:
            failures.append(f"speed {speed} is not a rolling start")
        if cp != 0:
            failures.append(f"cp {cp} is not lap 1 cp 0")
    elif start_class == "local_segment":
        if not cp:
            failures.append("cp 0 is not a local segment")
    else:
        failures.append(f"unknown start class {start_class}")

    return {
        "start_class": start_class,
        "ok": not failures,
        "failures": failures,
        "checked": {
            "terrainType": terrain,
            "speed": speed,
            "cp": cp,
            "lap": lap,
            "lap_is_prestart_sentinel": lap == PRESTART_SENTINEL_LAP,
            "isGoingBackwards": backwards,
            "race_state": race_state,
        },
    }


def launch_phase(steps: list) -> dict:
    """The standing launch, reported separately from normal driving."""
    speed_at = None
    cp_at = None
    for index, step in enumerate(steps):
        if speed_at is None and step["speed"] >= 100:
            speed_at = index
        if cp_at is None and int(step["cp"]) >= 1:
            cp_at = index
        if speed_at is not None and cp_at is not None:
            break
    end = None
    for candidate in (speed_at, cp_at):
        if candidate is not None:
            end = candidate if end is None else min(end, candidate)
    window = steps[:end + 1] if end is not None else steps
    return {
        "decision_to_speed_100": (speed_at + 1) if speed_at is not None else None,
        "decision_to_cp_1": (cp_at + 1) if cp_at is not None else None,
        "launch_decisions": (end + 1) if end is not None else None,
        "launch_game_seconds": (
            (steps[end]["time"] - steps[0]["time"]) / 100 if end is not None else None
        ),
        "stationary_decisions": sum(1 for s in window if s["speed"] < 100),
        "launch_max_speed": max((s["speed"] for s in window), default=None),
        "launch_terrain_values": sorted({s["terrainType"] for s in window}),
        "launch_off_course_steps": sum(1 for s in window if s["terrainType"] in (3, 4)),
        "launch_wrong_way_steps": sum(
            1 for s in window if s["isGoingBackwards"] in (16, 24)),
    }


def _steer_runs(labels: list) -> list:
    runs: list = []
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


def normal_phase_profile(steps: list) -> dict:
    if not steps:
        return {
            "decisions": 0, "predicted_counts": {}, "straight_ratio": None,
            "left_ratio": None, "right_ratio": None, "recenter_ratio": None,
            "mean_steer_run": None, "max_steer_run": None, "mean_speed": None,
            "median_speed": None, "progress_span": 0, "elapsed_game_seconds": 0,
            "progress_per_second": None, "predicted_switch_rate": None,
            "predicted_direct_lr_rate": None, "off_course_steps": 0,
            "wrong_way_steps": 0,
        }
    labels = [s["predicted_label"] for s in steps]
    counts = Counter(labels)
    total = len(labels)
    steer_positions = [i for i, s in enumerate(steps) if s["predicted_label"] != "A"]
    recenter = sum(
        1 for i in steer_positions
        if i + 1 < total and steps[i + 1]["predicted_label"] == "A"
    )
    runs = _steer_runs(labels)
    speeds = [s["speed"] for s in steps]
    elapsed = (steps[-1]["time"] - steps[0]["time"]) / 100
    span = max(normalised_progress(s) for s in steps) - normalised_progress(steps[0])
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
        "off_course_steps": sum(1 for s in steps if s["terrainType"] in (3, 4)),
        "wrong_way_steps": sum(1 for s in steps if s["isGoingBackwards"] in (16, 24)),
    }


def _lap_transitions(steps: list, start_raw: int) -> list:
    """Lap transitions with legacy-free per-lap durations.

    The raw race clock keeps the time that had already elapsed when the save
    was captured, so an absolute clock value is not comparable between two
    different start states.  Each lap duration is therefore measured from the
    previous transition (or from the takeover for the first lap), which removes
    the leftover completely.
    """
    rows: list = []
    previous_lap = 0
    previous_raw = start_raw
    for step in steps:
        lap = int(step["lap"])
        if lap == PRESTART_SENTINEL_LAP:
            lap = 0
        if lap > previous_lap:
            rows.append({
                "lap_completed": previous_lap,
                "next_lap": lap,
                "race_clock_raw": step["time"],
                "race_clock_seconds": step["time"] / 100,
                "lap_duration_seconds": (step["time"] - previous_raw) / 100,
                "since_takeover_seconds": (step["time"] - start_raw) / 100,
            })
            previous_lap = lap
            previous_raw = step["time"]
    return rows


def _frame_accounting(steps: list, start_raw: int, official_raw) -> dict:
    """Executed emulator frames versus the nominal decision interval.

    Three different quantities are reported and must not be mixed up:

    * ``nominal_decision_frames`` - the 4 frames the policy is allowed to hold
      an action for, and the only part the policy actually controls.
    * ``executed_frames_per_decision_mean`` - the frames the evaluator really
      held the key for; the fixed-frame STEP occasionally overshoots by a frame.
    * ``emulator_frames_per_decision_cycle`` - the game frames that actually
      elapse per decision, which additionally contain screenshot capture,
      inference and IPC overhead between two decisions.
    """
    nominal = 4
    executed: list = []
    if steps and "frame_end" in steps[0] and "frame_start" in steps[0]:
        executed = [
            int(step["frame_end"]) - int(step["frame_start"]) for step in steps
        ]
    elif steps and "step_frames" in steps[0]:
        executed = [int(step["step_frames"]) for step in steps]
    histogram = Counter(executed)
    cycle = None
    if official_raw is not None and steps:
        cycle = ((official_raw - start_raw) / 100 * 59.7275) / len(steps)
    return {
        "nominal_decision_frames": nominal,
        "decisions": len(steps),
        "executed_frame_histogram": {str(k): v for k, v in sorted(histogram.items())},
        "executed_frames_total": sum(executed),
        "executed_frames_per_decision_mean": (
            mean(executed) if executed else None),
        "decisions_with_deviation": sum(1 for value in executed if value != nominal),
        "emulator_frames_per_decision_cycle": cycle,
    }


def _lap_profiles(steps: list, start_raw: int) -> list:
    """Per-lap driving profile: duration, incidents and action behaviour.

    Lap durations alone hide whether a lap was clean or lost to one incident,
    so every lap is also characterised by how many decisions were spent off
    course, driving backwards, and how stable the steering was.
    """
    buckets: dict = {}
    order: list = []
    for step in steps:
        lap = int(step["lap"])
        if lap == PRESTART_SENTINEL_LAP:
            lap = 0
        if lap not in buckets:
            buckets[lap] = []
            order.append(lap)
        buckets[lap].append(step)

    rows = []
    for lap in order:
        group = buckets[lap]
        off = sum(1 for s in group if s["terrainType"] in (3, 4))
        back = sum(1 for s in group if s["isGoingBackwards"] in (16, 24))
        labels = [s["predicted_label"] for s in group]
        switch, direct = rate([s["predicted_mask"] for s in group])
        rows.append({
            "lap": lap,
            "decisions": len(group),
            "duration_seconds": (group[-1]["time"] - group[0]["time"]) / 100,
            "off_course_steps": off,
            "off_course_ratio": off / len(group),
            "wrong_way_steps": back,
            "wrong_way_ratio": back / len(group),
            "clean": off == 0 and back == 0,
            "mean_speed": mean(s["speed"] for s in group),
            "switch_rate": switch,
            "direct_lr_rate": direct,
            "straight_ratio": labels.count("A") / len(labels),
            "left_ratio": labels.count("Left+A") / len(labels),
            "right_ratio": labels.count("Right+A") / len(labels),
        })
    return rows


def analyze_run(run_dir: Path, start_class: str, source_label: str = "round1_fresh") -> dict:
    events = [json.loads(x) for x in (run_dir / "events.jsonl").read_text().splitlines()]
    validation = next(
        (x for x in events if x["type"] == "start_state_validation"), None)
    start = next(x for x in events if x["type"] == "run_start")
    steps = [x for x in events if x["type"] == "control_step"]
    summary = json.loads((run_dir / "summary.json").read_text())
    manifest_path = run_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    start_frame = start["state"]["frame"]
    start_raw = int(start["state"]["time"])
    fitness = start_state_fitness(start["state"], start_class)
    load_status = "passed" if validation is None else validation["status"]
    load_mismatches = [] if validation is None else validation.get("mismatches", [])

    primary = first_abnormal(steps, start_frame)
    origin = frozen.stable_normal_origin(steps, start_frame)
    secondary = first_abnormal(steps, start_frame, origin) if origin is not None else None
    end = secondary["index"] if secondary else len(steps)
    normal_steps = steps[origin:end] if origin is not None else []

    psw, plr = rate([s["predicted_mask"] for s in steps])
    esw, elr = rate([s["executed_mask"] for s in steps])

    official_raw = summary.get("official_game_time_raw")

    start_state_sha = (manifest.get("start_state") or {}).get("sha256") or ""
    condition = START_STATE_CONDITIONS.get(
        start_state_sha[:16], run_dir.name.rsplit("normal_", 1)[-1])

    return {
        "run_id": summary["run_id"],
        "run_dir": str(run_dir.relative_to(ROOT)),
        "measurement_source": source_label,
        "condition": condition,
        "start_class": start_class,
        "start_state_sha256": (manifest.get("start_state") or {}).get("sha256"),
        "checkpoint_sha256": (manifest.get("checkpoint") or {}).get("sha256"),
        "perturbation_case": summary.get("case_id"),
        "start_validity": {
            "file_load_validation": load_status,
            "file_load_mismatches": load_mismatches,
            "driving_state_fitness": fitness,
            "both_checks_passed": load_status == "passed" and fitness["ok"],
        },
        "initial_state": start["state"],
        "launch_phase": launch_phase(steps),
        "first_anomaly": primary,
        "post_stabilization_exploratory": {
            "origin_index": origin,
            "first_abnormal": secondary,
            "normal_phase": normal_phase_profile(normal_steps),
        },
        "termination": summary["end_reason"],
        "official_game_time_raw": official_raw,
        "official_game_time_seconds": summary.get("official_game_time_seconds"),
        "elapsed_game_seconds": (
            (official_raw - start_raw) / 100 if official_raw is not None else None
        ),
        "save_leftover_clock_seconds": start_raw / 100,
        "clock_note": (
            "official_game_time_seconds is the absolute race clock and therefore "
            "still contains the time that had already elapsed when the save was "
            "captured. Compare elapsed_game_seconds and the per-lap durations "
            "between start states, never the absolute official time."
        ),
        "frame_accounting": _frame_accounting(steps, start_raw, official_raw),
        "wall_seconds": summary.get("wall_seconds"),
        "decisions": len(steps),
        "budget": summary.get("budget"),
        "place_display_candidate": (
            summary.get("official_finish", {}).get("place_display_candidate")
            if summary.get("official_finish") else None
        ),
        "lap3_crossed": bool(summary.get("lap3_crossing")),
        "lap_transitions": _lap_transitions(steps, start_raw),
        "lap_profiles": _lap_profiles(steps, start_raw),
        "whole_run": {
            "predicted_action_counts": dict(Counter(s["predicted_label"] for s in steps)),
            "executed_action_counts": dict(Counter(s["executed_label"] for s in steps)),
            "predicted_switch_rate": psw,
            "predicted_direct_lr_rate": plr,
            "executed_switch_rate": esw,
            "executed_direct_lr_rate": elr,
            "steering_limiter_overrides": sum(bool(s["steer_override"]) for s in steps),
            "off_course_steps": sum(1 for s in steps if s["terrainType"] in (3, 4)),
            "wrong_way_steps": sum(1 for s in steps if s["isGoingBackwards"] in (16, 24)),
            "off_course_ratio": (
                sum(1 for s in steps if s["terrainType"] in (3, 4)) / len(steps)
                if steps else None),
            "wrong_way_ratio": (
                sum(1 for s in steps if s["isGoingBackwards"] in (16, 24)) / len(steps)
                if steps else None),
            "clean_laps": sum(1 for lap in _lap_profiles(steps, start_raw) if lap["clean"]),
            **event_bouts(steps),
        },
    }


MODELS = {
    "combined": "Combined",
    "peach_v": "Peach Racing V",
    "peach_c": "Peach Racing C",
}

# Start state -> condition name.  The condition is identified by the save file,
# not by the run directory name, so that historical baselines are classified
# correctly.
START_STATE_CONDITIONS = {
    "06a39f5c736902ea": "standing_grid_a1",
    "19abd3006b07af26": "standing_grid_a2",
}

# Both real start-line saves belong to the same driving scenario: a standing
# kart on the Peach Circuit start/finish straight, lap 0, cp 0, speed 0.  They
# differ only in the leftover race clock and the race_state register, so they
# are measurements of one scenario, not two distinct conditions.
SCENARIO = "standing_grid_peach_start_line"

# Historical baselines that already satisfy the round-1 conditions and must be
# reused instead of re-run.  The combined baseline starts from mgba_start.ss0,
# carries no perturbation case and uses the same checkpoint.
HISTORICAL_BASELINES = {
    "combined": [
        ("stage6/evaluation/closed_loop/combined/tuning/"
         "stage6_combined_tuning_normal_repeat_01",
         "historical_baseline_mgba_start_ss0"),
    ],
}


def _run_dirs(root: Path) -> list:
    """Every finished run directory below ``root`` (recursively)."""
    if not root.exists():
        return []
    found = []
    for path in root.rglob("*"):
        if not path.is_dir() or "normal_" not in path.name:
            continue
        if (path / "events.jsonl").exists() and (path / "summary.json").exists():
            found.append(path)
    return sorted(found)


def _model_of(run_dir: Path):
    """Infer the model slug from the run directory name."""
    name = run_dir.name
    for slug in MODELS:
        if re.search(rf"(^|_){re.escape(slug)}(_|$)", name):
            return slug
    return None


def build_sources() -> dict:
    """Every measurement available for each model, with its provenance."""
    base = ROOT / "stage6/evaluation/normal_start_closed_loop"
    sources: dict = {slug: [] for slug in MODELS}
    for path in _run_dirs(base):
        slug = _model_of(path)
        if slug is None:
            continue
        sources[slug].append((path, "round1_fresh"))
    for slug, entries in HISTORICAL_BASELINES.items():
        for relative, label in entries:
            path = ROOT / relative
            if (path / "events.jsonl").exists() and (path / "summary.json").exists():
                sources[slug].append((path, label))
    return sources


def _mean(values):
    values = [v for v in values if v is not None]
    return mean(values) if values else None


def _spread(values) -> dict:
    values = [v for v in values if v is not None]
    if not values:
        return {"n": 0, "mean": None, "median": None, "min": None, "max": None,
                "range": None}
    return {
        "n": len(values),
        "mean": mean(values),
        "median": median(values),
        "min": min(values),
        "max": max(values),
        "range": max(values) - min(values),
    }


def _aggregate(runs: list) -> dict:
    """Distribution statistics over a set of measurements of one scenario."""
    profiles = [
        r["post_stabilization_exploratory"]["normal_phase"] for r in runs
    ]
    return {
        "runs": len(runs),
        "valid_starts": sum(r["start_validity"]["both_checks_passed"] for r in runs),
        "official_finishes": sum(
            r["termination"] == "official_finish_candidate" for r in runs),
        "elapsed_game_seconds": _spread(
            [r["elapsed_game_seconds"] for r in runs]),
        "lap1_duration_seconds": _spread(
            [r["lap_transitions"][0]["lap_duration_seconds"]
             for r in runs if r["lap_transitions"]]),
        "lap2_duration_seconds": _spread(
            [r["lap_transitions"][1]["lap_duration_seconds"]
             for r in runs if len(r["lap_transitions"]) > 1]),
        "lap3_duration_seconds": _spread(
            [r["lap_transitions"][2]["lap_duration_seconds"]
             for r in runs if len(r["lap_transitions"]) > 2]),
        "decisions": _spread([r["decisions"] for r in runs]),
        "launch_decisions": _spread(
            [r["launch_phase"]["launch_decisions"] for r in runs]),
        "first_anomaly_decision": _spread(
            [r["first_anomaly"]["index"] for r in runs if r["first_anomaly"]]),
        "first_anomaly_kind_counts": dict(Counter(
            (r["first_anomaly"] or {}).get("kind") for r in runs)),
        "runs_without_any_anomaly": sum(r["first_anomaly"] is None for r in runs),
        "pre_anomaly_progress_span": _spread([p["progress_span"] for p in profiles]),
        "pre_anomaly_mean_speed": _spread([p["mean_speed"] for p in profiles]),
        "pre_anomaly_switch_rate": _spread(
            [p["predicted_switch_rate"] for p in profiles]),
        "pre_anomaly_direct_lr_rate": _spread(
            [p["predicted_direct_lr_rate"] for p in profiles]),
        "pre_anomaly_straight_ratio": _spread([p["straight_ratio"] for p in profiles]),
        "off_course_bouts": _spread([r["whole_run"]["off_course_bouts"] for r in runs]),
        "wrong_way_bouts": _spread([r["whole_run"]["wrong_way_bouts"] for r in runs]),
        "off_course_ratio": _spread([r["whole_run"]["off_course_ratio"] for r in runs]),
        "wrong_way_ratio": _spread([r["whole_run"]["wrong_way_ratio"] for r in runs]),
        "clean_laps": _spread([r["whole_run"]["clean_laps"] for r in runs]),
        "whole_run_switch_rate": _spread(
            [r["whole_run"]["predicted_switch_rate"] for r in runs]),
        "whole_run_direct_lr_rate": _spread(
            [r["whole_run"]["predicted_direct_lr_rate"] for r in runs]),
        "mean_decisions_with_frame_deviation": _mean(
            [r["frame_accounting"]["decisions_with_deviation"] for r in runs]),
        "mean_executed_frames_per_decision": _mean(
            [r["frame_accounting"]["executed_frames_per_decision_mean"] for r in runs]),
    }


def main() -> None:
    sources = build_sources()
    models = MODELS

    runs_by_model = {
        slug: [analyze_run(path, "standing_grid", label) for path, label in rows]
        for slug, rows in sources.items()
    }

    payload = {
        "schema": "stage6_normal_start_analysis_v2",
        "protocol": "stage6/evaluation/normal_start_protocol.json",
        "progress_basis": "lap 2005 (prestart sentinel) normalised to lap 0",
        "buckets": ["standing_grid", "rolling_start", "local_segment"],
        "scenario_note": (
            "standing_grid_a1 (mgba_start.ss0) and standing_grid_a2 "
            "(mgba_countdown_native_v2.state) are two saves of the SAME driving "
            "scenario: a standing kart on the Peach Circuit start/finish "
            "straight.  They are therefore treated as repeated measurements of "
            "one scenario, not as two independent conditions."
        ),
        "models": {},
        "paired_per_start": [],
    }

    for slug, label in models.items():
        runs = runs_by_model[slug]
        for index, run in enumerate(runs, start=1):
            run["replicate_index"] = index
        payload["models"][label] = {
            "runs": runs,
            "aggregate": _aggregate(runs),
        }

    payload["by_condition"] = {}
    for condition in sorted({r["condition"] for runs in runs_by_model.values() for r in runs}):
        block = {}
        for slug, label in models.items():
            subset = [r for r in runs_by_model[slug] if r["condition"] == condition]
            block[label] = _aggregate(subset) if subset else None
        payload["by_condition"][condition] = block

    measurements = []
    for slug, label in models.items():
        for run in runs_by_model[slug]:
            profile = run["post_stabilization_exploratory"]["normal_phase"]
            anomaly = run["first_anomaly"]
            measurements.append({
                "model": label,
                "replicate_index": run["replicate_index"],
                "measurement_source": run["measurement_source"],
                "condition": run["condition"],
                "run_dir": run["run_dir"],
                "valid_start": run["start_validity"]["both_checks_passed"],
                "termination": run["termination"],
                "elapsed_game_seconds": run["elapsed_game_seconds"],
                "official_game_time_seconds": run["official_game_time_seconds"],
                "save_leftover_clock_seconds": run["save_leftover_clock_seconds"],
                "lap_durations_seconds": [
                    item["lap_duration_seconds"] for item in run["lap_transitions"]
                ],
                "decisions": run["decisions"],
                "executed_frames_per_decision_mean": run["frame_accounting"][
                    "executed_frames_per_decision_mean"],
                "decisions_with_frame_deviation": run["frame_accounting"][
                    "decisions_with_deviation"],
                "launch_decisions": run["launch_phase"]["launch_decisions"],
                "first_anomaly_kind": (anomaly or {}).get("kind"),
                "first_anomaly_decision": (anomaly or {}).get("decision"),
                "first_anomaly_progress": (anomaly or {}).get("progress"),
                "pre_anomaly_decisions": (anomaly["index"] if anomaly else None),
                "pre_anomaly_progress_span": profile["progress_span"],
                "pre_anomaly_progress_per_second": profile["progress_per_second"],
                "pre_anomaly_mean_speed": profile["mean_speed"],
                "pre_anomaly_switch_rate": profile["predicted_switch_rate"],
                "pre_anomaly_direct_lr_rate": profile["predicted_direct_lr_rate"],
                "pre_anomaly_straight_ratio": profile["straight_ratio"],
                "pre_anomaly_off_course_steps": profile["off_course_steps"],
                "pre_anomaly_wrong_way_steps": profile["wrong_way_steps"],
                "off_course_bouts": run["whole_run"]["off_course_bouts"],
                "wrong_way_bouts": run["whole_run"]["wrong_way_bouts"],
                "off_course_ratio": run["whole_run"]["off_course_ratio"],
                "wrong_way_ratio": run["whole_run"]["wrong_way_ratio"],
                "clean_laps": run["whole_run"]["clean_laps"],
                "lap_profiles": run["lap_profiles"],
                "whole_run_switch_rate": run["whole_run"]["predicted_switch_rate"],
                "whole_run_direct_lr_rate": run["whole_run"]["predicted_direct_lr_rate"],
                "place_display_candidate": run["place_display_candidate"],
            })
    payload["measurements"] = measurements

    conditions = sorted({r["condition"] for runs in runs_by_model.values() for r in runs})
    for condition in conditions:
        row = {"condition": condition, "start_class": "standing_grid"}
        for slug in models:
            match = [r for r in runs_by_model[slug] if r["condition"] == condition]
            if not match:
                row[slug] = None
                continue
            run = match[0]
            profile = run["post_stabilization_exploratory"]["normal_phase"]
            anomaly = run["first_anomaly"]
            row[slug] = {
                "valid_start": run["start_validity"]["both_checks_passed"],
                "termination": run["termination"],
                "elapsed_game_seconds": run["elapsed_game_seconds"],
                "official_game_time_seconds": run["official_game_time_seconds"],
                "save_leftover_clock_seconds": run["save_leftover_clock_seconds"],
                "lap_durations_seconds": [
                    item["lap_duration_seconds"] for item in run["lap_transitions"]
                ],
                "decisions": run["decisions"],
                "executed_frames_per_decision_mean": run["frame_accounting"][
                    "executed_frames_per_decision_mean"],
                "decisions_with_frame_deviation": run["frame_accounting"][
                    "decisions_with_deviation"],
                "launch_decisions": run["launch_phase"]["launch_decisions"],
                "launch_stationary_decisions": run["launch_phase"]["stationary_decisions"],
                "first_anomaly_kind": (anomaly or {}).get("kind"),
                "first_anomaly_decision": (anomaly or {}).get("decision"),
                "first_anomaly_game_time_raw": (anomaly or {}).get("game_time_raw"),
                "first_anomaly_progress": (anomaly or {}).get("progress"),
                "pre_anomaly_decisions": (
                    anomaly["index"] if anomaly else None),
                "pre_anomaly_progress_span": profile["progress_span"],
                "pre_anomaly_progress_per_second": profile["progress_per_second"],
                "pre_anomaly_mean_speed": profile["mean_speed"],
                "pre_anomaly_switch_rate": profile["predicted_switch_rate"],
                "pre_anomaly_direct_lr_rate": profile["predicted_direct_lr_rate"],
                "pre_anomaly_straight_ratio": profile["straight_ratio"],
                "pre_anomaly_off_course_steps": profile["off_course_steps"],
                "pre_anomaly_wrong_way_steps": profile["wrong_way_steps"],
                "off_course_bouts": run["whole_run"]["off_course_bouts"],
                "wrong_way_bouts": run["whole_run"]["wrong_way_bouts"],
                "whole_run_switch_rate": run["whole_run"]["predicted_switch_rate"],
                "whole_run_direct_lr_rate": run["whole_run"]["predicted_direct_lr_rate"],
                "place_display_candidate": run["place_display_candidate"],
            }
        payload["paired_per_start"].append(row)

    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(OUT)
    for label, data in payload["models"].items():
        print(label, json.dumps(data["aggregate"], sort_keys=True))


if __name__ == "__main__":
    main()
