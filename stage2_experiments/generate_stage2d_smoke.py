"""Stage 2D A4 smoke evaluation on the fixed screening logs only.

Run:
    python3 stage2_experiments/generate_stage2d_smoke.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from decision_aggregation import (  # noqa: E402
    A4Config,
    AggregationConfig,
    DecisionAggregator,
    LEFT,
    RIGHT,
    StatefulDecisionAggregator,
    load_log,
)

OUT = ROOT / "stage2d_results"
TIMELINES = OUT / "smoke_timelines"
BASE = Path("/Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/stage8/b4_evaluation")
SCREENING = {
    "normal_r1": BASE / "normal/candidate/b4_normal_candidate_r1_normal_standing_grid_a1/events.jsonl",
    "normal_r2": BASE / "normal/candidate/b4_normal_candidate_r2_normal_standing_grid_a1/events.jsonl",
    "recovery_release": BASE / "recovery/candidate/b4_recovery_candidate_tune_release_18_f1200_repeat_01/events.jsonl",
}
A3_CONFIG = AggregationConfig(
    window_seconds=0.50,
    dominance_threshold=0.50,
    continuity_threshold=0.22,
    transition_threshold=0.10,
    recency_weight="uniform",
    conflict_ratio=0.50,
    input_timeout_seconds=1.00,
)
A4_CONFIG = A4Config()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build(name: str, path: Path):
    decisions = load_log(path)
    a3 = DecisionAggregator("A3", A3_CONFIG)
    a3_results = [a3.update(item["mask"], item["timestamp"]) for item in decisions]
    a4 = StatefulDecisionAggregator(A4_CONFIG)
    a4_results = [a4.update(item["mask"], item["timestamp"]) for item in decisions]
    rows = []
    for index, (decision, a3_result, a4_result) in enumerate(
        zip(decisions, a3_results, a4_results)
    ):
        rows.append({
            "index": index,
            "time": round(decision["timestamp"], 6),
            "raw_action": decision["action"],
            "raw_mask": decision["mask"],
            "a3_intent": a3_result["selected_intent"],
            "a3_reason": a3_result["selection_reason"],
            "a4_state": a4_result["confirmed_state"],
            "a4_candidate": a4_result["candidate_state"],
            "a4_evidence": a4_result["evidence_status"],
            "a4_reason": a4_result["transition_reason"],
            "a4_transition": a4_result["state_transition"],
            "a4_state_duration": a4_result["state_duration"],
            "a4_uncertainty_duration": a4_result["uncertainty_duration"],
            "a4_reminder_eligibility": a4_result["reminder_eligibility"],
        })
    return rows


def find_reason(rows, reason: str, before: int = 6, after: int = 10):
    for index, row in enumerate(rows):
        if row["a4_reason"] == reason:
            return rows[max(0, index - before):index + after + 1]
    return []


def find_conflict(rows, before: int = 2, after: int = 14):
    for index in range(len(rows) - 12):
        window = rows[index:index + 12]
        actions = [row["raw_action"] for row in window]
        switches = sum(
            1 for a, b in zip(actions, actions[1:])
            if {a, b} == {LEFT, RIGHT}
        )
        span = window[-1]["time"] - window[0]["time"]
        if switches >= 5 and span <= 1.5:
            return rows[max(0, index - before):index + after]
    return []


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    TIMELINES.mkdir(parents=True, exist_ok=True)
    all_rows = {}
    summary = {
        "notice": "Smoke evaluation only. A4 is not claimed better than A3; no validation log was used for tuning.",
        "screening_logs": {},
        "a3_config": A3_CONFIG.__dict__,
        "a4_config": A4_CONFIG.__dict__,
        "algorithm_sha256": sha256(ROOT / "decision_aggregation.py"),
        "cases": {},
    }
    for name, path in SCREENING.items():
        rows = build(name, path)
        all_rows[name] = rows
        reasons = Counter(row["a4_reason"] for row in rows)
        transitions = Counter(row["a4_transition"] for row in rows)
        summary["screening_logs"][name] = {
            "path": str(path),
            "sha256": sha256(path),
            "decisions": len(rows),
            "a4_transition_reasons": dict(reasons),
            "a4_state_transitions": dict(transitions),
            "a4_uncertain_share": round(
                sum(1 for row in rows if row["a4_state"] == "UNCERTAIN") / len(rows), 4
            ),
        }

    case_specs = {
        "intermittent_turn": ("state_entry", None),
        "turn_start": ("state_entry", None),
        "turn_end": ("exit_to_straight", None),
        "direction_reversal": ("explicit_direction_reversal", None),
        "long_conflict": (None, "conflict"),
        "uncertainty_timeout": ("uncertainty_timeout", None),
    }
    for case_name, (reason, special) in case_specs.items():
        selected = []
        selected_log = None
        for log_name, rows in all_rows.items():
            if special == "conflict":
                window = find_conflict(rows)
            else:
                window = find_reason(rows, reason)
            if window:
                selected = window
                selected_log = log_name
                break
        summary["cases"][case_name] = {
            "log": selected_log,
            "case_found": bool(selected),
            "rows": selected,
        }
        (TIMELINES / f"{case_name}.jsonl").write_text(
            "\n".join(json.dumps(row, ensure_ascii=False) for row in selected) + "\n",
            encoding="utf-8",
        )

    failures = []
    for log_name, rows in all_rows.items():
        long_uncertain = [
            row for row in rows
            if row["a4_state"] == "UNCERTAIN" and row["a4_uncertainty_duration"] > 1.5
        ]
        if long_uncertain:
            failures.append({
                "log": log_name,
                "type": "long_uncertain_state",
                "first": long_uncertain[0],
                "count": len(long_uncertain),
            })
    summary["visible_failure_cases"] = failures

    (OUT / "smoke.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "smoke": str(OUT / "smoke.json"),
        "timelines": str(TIMELINES),
        "cases_found": [name for name, value in summary["cases"].items() if value["case_found"]],
        "failure_cases": len(failures),
    }, indent=2))


if __name__ == "__main__":
    main()
