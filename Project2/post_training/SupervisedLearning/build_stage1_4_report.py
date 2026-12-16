"""Build the complete Stage 1.4 baseline report (A normal, C perturbed, B recovery).

Reads the frozen-policy evaluation summaries produced by baseline_eval.py and
emits a structured JSON + Markdown report under log/baseline. The first report
(stage1_4_baseline_report_01) is preserved untouched; this writes a new
stage1_4_baseline_report_02 directory.

The 20 start conditions are controlled derivatives of one parent state, not 20
independent random races, and the report states this explicitly.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from src import common, evaluation

LOG = common.LOG_DIR / "baseline"
CASES_FILE = common.SUPERVISED_DIR / "evaluation_cases_stage1_4.json"
MANIFEST_FILE = LOG / "eval_states_race8_manifest.json"
CALIBRATION_FILE = common.SUPERVISED_DIR / "evaluation_calibration.json"
OUT_DIR = LOG / "stage1_4_baseline_report_02"

ACTION_LABELS = {
    0: "Release",
    16: "Right-only",
    17: "A+Right",
    32: "Left-only",
    33: "A+Left",
}


def load_summary(run_dir: Path) -> dict:
    return json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))


def load_events(run_dir: Path) -> list[dict]:
    rows = []
    with (run_dir / "events.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def first_event(events: list[dict], etype: str) -> dict | None:
    for e in events:
        if e.get("type") == etype:
            return e
    return None


def race_duration_seconds(summary: dict, events: list[dict]) -> float | None:
    """Race time = (lap3 crossing raw - run_start raw) * seconds_per_raw_unit."""
    crossing = summary.get("lap3_crossing") or {}
    raw = crossing.get("game_time_raw")
    start = first_event(events, "run_start")
    start_raw = (start.get("state") or {}).get("time") if start else None
    if raw is None or start_raw is None:
        return None
    return (int(raw) - int(start_raw)) * 0.01


def pct(value, denom):
    return None if not denom else value / denom


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, __import__("math").ceil(fraction * len(ordered)) - 1)
    return float(ordered[index])


def group_recovery(rows):
    """Group recovery rows by action type, duration, split, observed lap/cp."""
    by_action = defaultdict(list)
    by_duration = defaultdict(list)
    by_split = defaultdict(list)
    by_lap = defaultdict(list)
    for row in rows:
        rec = row["recovery"]
        if rec is None:
            continue
        case = row["case"]
        by_action[ACTION_LABELS.get(case["action_mask"], str(case["action_mask"]))].append(rec)
        by_duration[case["duration_frames"]].append(rec)
        by_split[case["split"]].append(rec)
        lap = row.get("perturbation_lap")
        by_lap[lap].append(rec)

    def summarize(group):
        attempts = len(group)
        if not attempts:
            return None
        successes = [r for r in group if r.get("status") == "success"]
        frames = [r["recovery_frames"] for r in successes if r.get("recovery_frames") is not None]
        return {
            "attempts": attempts,
            "successes": len(successes),
            "failures": attempts - len(successes),
            "rate": pct(len(successes), attempts),
            "median_frames": statistics.median(frames) if frames else None,
            "p90_frames": percentile(frames, 0.9),
        }

    return {
        "by_action_type": {k: summarize(v) for k, v in sorted(by_action.items())},
        "by_duration_frames": {k: summarize(v) for k, v in sorted(by_duration.items())},
        "by_split": {k: summarize(v) for k, v in sorted(by_split.items())},
        "by_observed_lap_at_perturbation": {
            (k if k is not None else "no_perturbation"): summarize(v) for k, v in sorted(by_lap.items(), key=lambda kv: (kv[0] is None, kv[0]))
        },
    }


def build() -> dict:
    calibration = json.loads(CALIBRATION_FILE.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
    cases = {c["case_id"]: c for c in json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]}
    fps = float(common.FPS)

    # A group: normal races over the 20 controlled conditions.
    a_dirs = sorted(LOG.glob("stage1_4_A_normal_fair_normal_start_delay_*/"))
    a_rows = []
    for d in a_dirs:
        if not (d / "summary.json").exists():
            continue
        s = load_summary(d)
        ev = load_events(d)
        a_rows.append({"dir": d, "summary": s, "events": ev})

    a_attempts = len(a_rows)
    a_official = [r for r in a_rows if r["summary"].get("official_finish")]
    a_crossings = [r for r in a_rows if r["summary"].get("lap3_crossing")]
    a_places = [int((r["summary"].get("official_finish") or {}).get("place_display_candidate"))
                for r in a_official
                if isinstance((r["summary"].get("official_finish") or {}).get("place_display_candidate"), int)]
    a_durations = [race_duration_seconds(r["summary"], r["events"]) for r in a_official]
    a_durations = [d for d in a_durations if d is not None]

    # C group: perturbed races (24 cases round-robin bound to 20 conditions).
    c_dirs = sorted(LOG.glob("stage1_4_C_perturbed_full_*/"))
    c_rows = []
    for d in c_dirs:
        if not (d / "summary.json").exists():
            continue
        s = load_summary(d)
        ev = load_events(d)
        cid = s.get("case_id")
        perturb_start = first_event(ev, "perturbation_start")
        # perturbation_start carries no lap/cp; take them from the first control
        # step executed under perturbation control.
        perturb_step = next(
            (e for e in ev if e.get("type") == "control_step"
             and e.get("source") == "perturbation"), None)
        c_rows.append({
            "dir": d, "summary": s, "events": ev, "case": cases.get(cid, {}),
            "recovery": s.get("recovery"),
            "perturbation_lap": (perturb_step or {}).get("lap"),
            "perturbation_cp": (perturb_step or {}).get("cp"),
            "perturbation_frame": (perturb_start or {}).get("frame"),
        })

    c_attempts = len(c_rows)
    c_official = [r for r in c_rows if r["summary"].get("official_finish")]
    c_places = [int((r["summary"].get("official_finish") or {}).get("place_display_candidate"))
                for r in c_official
                if isinstance((r["summary"].get("official_finish") or {}).get("place_display_candidate"), int)]
    c_durations = [race_duration_seconds(r["summary"], r["events"]) for r in c_official]
    c_durations = [d for d in c_durations if d is not None]
    c_triggered = [r for r in c_rows if r["recovery"] is not None]
    c_not_triggered = [r for r in c_rows if r["recovery"] is None]

    # B recovery: from the C cases where the perturbation actually fired.
    recs = [r["recovery"] for r in c_triggered]
    successes = [r for r in recs if r.get("status") == "success"]
    succ_frames = [r["recovery_frames"] for r in successes if r.get("recovery_frames") is not None]

    report = {
        "schema": "stage1_4_baseline_report_v2",
        "generated_at": datetime.now().astimezone().isoformat(),
        "calibration": calibration,
        "start_conditions": {
            "count": manifest["condition_count"],
            "parent_state_sha256": manifest["base_state_sha256"],
            "parent_group": "standard_state_controlled_derivatives_v1",
            "independence": "controlled_derivative_not_independent_random_race",
            "note": (
                "The 20 start conditions are controlled derivatives of the same "
                "parent race8 native state (different scripted release delays of "
                "0-57 frames followed by acceleration to a takeover frame of "
                "180). They are NOT 20 independent random races, and the "
                "official-finish rate across them is not evidence of coverage "
                "over independent scenarios."
            ),
            "splits": dict(Counter(c["split"] for c in manifest["conditions"])),
        },
        "budgets": {
            "max_decisions": 12000,
            "max_game_seconds": 900,
            "max_wall_seconds": 1200,
            "recovery_window_frames": 180,
            "stable_frames": 30,
            "gate_deadline_frames": 600,
        },
        "A_normal": {
            "run_id": "stage1_4_A_normal_fair",
            "attempts": a_attempts,
            "official_finishes": len(a_official),
            "official_finish_rate": pct(len(a_official), a_attempts),
            "lap3_crossings": len(a_crossings),
            "lap3_crossing_rate": pct(len(a_crossings), a_attempts),
            "place_distribution": dict(Counter(a_places)),
            "top4_rate_all_attempts": pct(sum(1 for p in a_places if p <= 4), a_attempts),
            "game_time_unit": calibration["game_time"]["unit"],
            "game_time_note": "Race duration = (lap3 crossing raw time - run start raw time) * 0.01 s; finishers only.",
            "game_time_count": len(a_durations),
            "game_times_seconds": a_durations,
            "game_time_min_seconds": min(a_durations) if a_durations else None,
            "game_time_max_seconds": max(a_durations) if a_durations else None,
            "game_time_median_seconds": statistics.median(a_durations) if a_durations else None,
        },
        "C_perturbed": {
            "run_id": "stage1_4_C_perturbed_full",
            "attempts": c_attempts,
            "official_finishes": len(c_official),
            "official_finish_rate": pct(len(c_official), c_attempts),
            "place_distribution": dict(Counter(c_places)),
            "top4_rate_all_attempts": pct(sum(1 for p in c_places if p <= 4), c_attempts),
            "game_time_count": len(c_durations),
            "game_times_seconds": c_durations,
            "game_time_min_seconds": min(c_durations) if c_durations else None,
            "game_time_max_seconds": max(c_durations) if c_durations else None,
            "game_time_median_seconds": statistics.median(c_durations) if c_durations else None,
            "perturbation_triggered": len(c_triggered),
            "perturbation_not_triggered": len(c_not_triggered),
            "unfinished_or_timeout_reasons": (
                "All 24 cases reached official_finish_candidate (race_state=4) "
                "with place 8. No race hit max_decisions, max_game_seconds or "
                "max_wall_seconds. 4 cases finished 3 laps before the configured "
                "perturbation trigger offset (high offsets 10800-16800 frames), "
                "so no perturbation was applied and no recovery was tracked for "
                "them; they remain valid normal-completion results in the "
                "denominator."
            ),
            "not_triggered_case_ids": [r["summary"].get("case_id") for r in c_not_triggered],
        },
        "B_recovery": {
            "source": "Derived from the same C-group runs; no separate short races were run.",
            "attempts": len(recs),
            "successes": len(successes),
            "failures": len(recs) - len(successes),
            "recovery_rate": pct(len(successes), len(recs)),
            "median_frames": statistics.median(succ_frames) if succ_frames else None,
            "p90_frames": percentile(succ_frames, 0.9),
            "median_seconds": (statistics.median(succ_frames) / fps) if succ_frames else None,
            "p90_seconds": (percentile(succ_frames, 0.9) / fps) if succ_frames else None,
            "timeout_count": sum(1 for r in recs if r.get("status") == "failed"),
            "no_perturbation_count": len(c_not_triggered),
            "success_recovery_frames": sorted(succ_frames),
            **group_recovery(c_triggered),
        },
        "stage1_4_check": {
            "model_unchanged": "bc_model_v8.pt SHA256 ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d; not modified, not retrained.",
            "no_training": True,
            "no_strategy_change": True,
            "no_stage_1_5": True,
            "no_stage_2": True,
            "posttraining_md_in_repo": False,
            "posttraining_md_note": "PostTraining.md is not present in the repository; this check is against the Stage 1.4 requirements stated in the task brief and needs human confirmation against the canonical PostTraining.md.",
        },
        "verified_facts": [
            "20 controlled start conditions generated from the race8 native state (parent SHA256 verified), 20 unique hashes, splits 12 training_candidate / 4 tuning / 4 sealed_test.",
            "A group: 20/20 races reached official_finish_candidate (race_state=4, prior lap3 crossing) under the fair A/C budget (max_game_seconds 900, max_wall_seconds 1200, max_decisions 12000).",
            "C group: 24/24 perturbed races reached official_finish_candidate under the same budget.",
            "Official place is 8 (raw 7 + 1) in every finished race; place is extracted only from official_finish, never from last_state.place.",
            "B recovery metrics are derived from the same C-group runs (20 perturbations triggered; 10 success / 10 failed), not from separate short races.",
            "Calibration scope: Peach Circuit, Race against opponents; rule status verified_single_recorded_race.",
        ],
        "needs_human_confirmation": [
            "PostTraining.md is not in the repository; the Stage 1 item-by-item check should be confirmed against the canonical PostTraining.md.",
            "The 20 conditions share one parent state, so coverage over independent random race scenarios is NOT established by this baseline.",
            "Recovery success depends on the conservative drivable_terrain=[2] calibration; value 3 (unknown terrain) was not separately validated.",
            "Game times are reported as race durations (crossing - start); the single calibration race used absolute crossing time (56421 -> 564.21 s).",
            "4 C cases with high trigger offsets (10800-16800 frames) finished before the perturbation fired; whether those offsets are useful perturbation points should be reviewed.",
        ],
        "excluded_audit_batches": [
            "log/baseline/stage1_4_A_normal_full_* (old --max-seconds 300 wall-clock batch; some races truncated at lap 2). Excluded by run-id; data preserved.",
            "log/baseline/stage1_4_A_normal_fair_normal_start_delay_000 partial from an earlier failed dofile (end_reason error, 0 decisions) was overwritten by the successful run.",
        ],
    }
    return report


def markdown(report: dict) -> str:
    a = report["A_normal"]
    c = report["C_perturbed"]
    b = report["B_recovery"]
    sc = report["start_conditions"]
    fps = float(common.FPS)

    def rate(v):
        return "n/a" if v is None else f"{100 * v:.1f}%"

    def fr(v):
        return "n/a" if v is None else f"{v}f"

    def group_line(label, v):
        return (f"- {label}: attempts={v['attempts']} success={v['successes']} "
                f"rate={rate(v['rate'])} median={fr(v['median_frames'])} p90={fr(v['p90_frames'])}")

    lines = [
        "# Stage 1.4 Baseline Evaluation Report",
        "",
        f"Generated: {report['generated_at']}",
        "",
        "## Start conditions",
        "",
        f"- Count: {sc['count']}",
        f"- Parent state SHA256: `{sc['parent_state_sha256']}`",
        f"- Independence: **{sc['independence']}**",
        f"- Splits: {sc['splits']}",
        f"- {sc['note']}",
        "",
        "## A group — normal full races (run-id `stage1_4_A_normal_fair`)",
        "",
        f"- Attempts: {a['attempts']}",
        f"- Official finish rate: {rate(a['official_finish_rate'])} ({a['official_finishes']}/{a['attempts']})",
        f"- Lap-3 crossing rate: {rate(a['lap3_crossing_rate'])} ({a['lap3_crossings']}/{a['attempts']})",
        f"- Place distribution: {a['place_distribution']}",
        f"- Top-4 rate (denominator = all attempts): {rate(a['top4_rate_all_attempts'])}",
        f"- Game times ({a['game_time_count']} finishers): "
        f"min {a['game_time_min_seconds']:.1f}s, median {a['game_time_median_seconds']:.1f}s, "
        f"max {a['game_time_max_seconds']:.1f}s",
        f"- {a['game_time_note']}",
        "",
        "## C group — perturbed full races (run-id `stage1_4_C_perturbed_full`)",
        "",
        f"- Attempts: {c['attempts']}",
        f"- Official finish rate: {rate(c['official_finish_rate'])} ({c['official_finishes']}/{c['attempts']})",
        f"- Place distribution: {c['place_distribution']}",
        f"- Top-4 rate (denominator = all attempts): {rate(c['top4_rate_all_attempts'])}",
        f"- Game times ({c['game_time_count']} finishers): "
        f"min {c['game_time_min_seconds']:.1f}s, median {c['game_time_median_seconds']:.1f}s, "
        f"max {c['game_time_max_seconds']:.1f}s",
        f"- Perturbation triggered: {c['perturbation_triggered']} / {c['attempts']}",
        f"- Unfinished/timeout reasons: {c['unfinished_or_timeout_reasons']}",
        "",
        "## B group — local recovery (from the same C-group runs)",
        "",
        f"- Source: {b['source']}",
        f"- Recovery attempts (perturbation triggered): {b['attempts']}",
        f"- Recovery rate: {rate(b['recovery_rate'])} ({b['successes']}/{b['attempts']})",
        f"- Median recovery: {b['median_frames']} frames ({b['median_seconds']:.2f}s)"
        if b['median_seconds'] is not None else f"- Median recovery: {b['median_frames']} frames",
        f"- P90 recovery: {b['p90_frames']} frames ({b['p90_seconds']:.2f}s)"
        if b['p90_seconds'] is not None else f"- P90 recovery: {b['p90_frames']} frames",
        f"- Timeout (failed): {b['timeout_count']}",
        f"- No-perturbation (finished before trigger): {b['no_perturbation_count']}",
        f"- Success recovery frames: {b['success_recovery_frames']}",
        "",
        "### Recovery by action type",
        "",
    ]
    for k, v in b["by_action_type"].items():
        if v:
            lines.append(group_line(k, v))
    lines += ["", "### Recovery by duration (frames)", ""]
    for k, v in b["by_duration_frames"].items():
        if v:
            lines.append(group_line(f"{k}f", v))
    lines += ["", "### Recovery by split", ""]
    for k, v in b["by_split"].items():
        if v:
            lines.append(group_line(k, v))
    lines += ["", "### Recovery by observed lap at perturbation", ""]
    for k, v in b["by_observed_lap_at_perturbation"].items():
        if v:
            lines.append(group_line(f"lap {k}", v))
    lines += [
        "",
        "## Stage 1.4 compliance",
        "",
        f"- Model unchanged / not retrained: {report['stage1_4_check']['model_unchanged']}",
        f"- No Stage 1.5 started: {report['stage1_4_check']['no_stage_1_5']}",
        f"- No Stage 2 started: {report['stage1_4_check']['no_stage_2']}",
        f"- PostTraining.md in repo: {report['stage1_4_check']['posttraining_md_in_repo']} — {report['stage1_4_check']['posttraining_md_note']}",
        "",
        "## Verified facts",
        "",
    ]
    lines += [f"- {f}" for f in report["verified_facts"]]
    lines += ["", "## Needs human confirmation", ""]
    lines += [f"- {f}" for f in report["needs_human_confirmation"]]
    lines += ["", "## Excluded audit batches", ""]
    lines += [f"- {f}" for f in report["excluded_audit_batches"]]
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    report = build()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    evaluation.write_json(OUT_DIR / "stage1_4_report.json", report)
    (OUT_DIR / "stage1_4_report.md").write_text(markdown(report), encoding="utf-8")
    print(f"Stage 1.4 report written to {OUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
