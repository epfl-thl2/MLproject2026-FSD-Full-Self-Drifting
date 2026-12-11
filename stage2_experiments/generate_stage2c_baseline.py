"""Generate corrected Stage 2C A0-A3 baseline reports and data manifest.

Run with:
    python3 stage2_experiments/generate_stage2c_baseline.py
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from decision_aggregation import (  # noqa: E402
    AggregationConfig,
    evaluate_log,
    load_log,
)

OUT = ROOT / "stage2c_results"
CHECKPOINT = ROOT / "Project2/SupervisedLearning/checkpoints/bc_model_v8.pt"
BASE = Path("/Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/stage8/b4_evaluation")

LOGS = {
    "normal_r1": (BASE / "normal/candidate/b4_normal_candidate_r1_normal_standing_grid_a1/events.jsonl", "normal", "screening"),
    "normal_r2": (BASE / "normal/candidate/b4_normal_candidate_r2_normal_standing_grid_a1/events.jsonl", "normal", "screening"),
    "recovery_release": (BASE / "recovery/candidate/b4_recovery_candidate_tune_release_18_f1200_repeat_01/events.jsonl", "recovery", "screening"),
    "normal_r3": (BASE / "normal/candidate/b4_normal_candidate_r3_normal_standing_grid_a1/events.jsonl", "normal", "historical_validation"),
    "normal_r4": (BASE / "normal/candidate/b4_normal_candidate_r4_normal_standing_grid_a1/events.jsonl", "normal", "historical_validation"),
    "normal_r5": (BASE / "normal/candidate/b4_normal_candidate_r5_normal_standing_grid_a1/events.jsonl", "normal", "historical_validation"),
    "recovery_left": (BASE / "recovery/candidate/b4_recovery_candidate_tune_left_a_24_f3600_repeat_01/events.jsonl", "recovery", "historical_validation"),
    "recovery_right": (BASE / "recovery/candidate/b4_recovery_candidate_tune_right_a_24_f6600_repeat_01/events.jsonl", "recovery", "historical_validation"),
}

CONFIGS = []
for algorithm in ("A0", "A1", "A2", "A3"):
    for dominance in ((0.50, 0.60) if algorithm != "A0" else (0.60,)):
        CONFIGS.append({
            "name": f"{algorithm}_d{int(dominance * 100):03d}",
            "algorithm": algorithm,
            "dominance_threshold": dominance,
        })

COMMON = {
    "window_seconds": 0.50,
    "continuity_threshold": 0.22,
    "transition_threshold": 0.10,
    "recency_weight": "uniform",
    "recency_tau": None,
    "conflict_ratio": 0.50,
    "estimated_phrase_seconds": 1.30,
    "input_timeout_seconds": 1.00,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def row_quality(path: Path) -> dict:
    control_steps = 0
    missing_mask = 0
    missing_time = 0
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("type") != "control_step":
                continue
            control_steps += 1
            if row.get("predicted_mask") is None and row.get("executed_mask") is None:
                missing_mask += 1
            raw_time = row.get("wall_time")
            try:
                valid_time = math.isfinite(float(raw_time))
            except (TypeError, ValueError):
                valid_time = False
            if not valid_time:
                missing_time += 1
    return {
        "control_step_rows": control_steps,
        "missing_or_invalid_mask_rows": missing_mask,
        "missing_or_invalid_wall_time_rows": missing_time,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    decisions_by_log = {name: load_log(path) for name, (path, _, _) in LOGS.items()}
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_commit": "545e4d849dc3446b4034df2b5fc79a9696734209",
        "algorithm_version": {
            "file": "decision_aggregation.py",
            "sha256": sha256(ROOT / "decision_aggregation.py"),
        },
        "checkpoint": {
            "path": str(CHECKPOINT),
            "sha256": sha256(CHECKPOINT),
            "class_masks": [1, 17, 33],
            "identity_note": "Existing V8 checkpoint; class masks previously verified against model.load_checkpoint.",
        },
        "validation_status": (
            "Normal r3-r5 and Recovery left/right are historical validation: they were viewed "
            "and analysed in Stage 2A. They are not an untouched independent test set."
        ),
        "metric_formulas": {
            "percentile": "nearest-rank on sorted values, zero-based index=round((n-1)*p)",
            "segment_duration": "state start at first sample; end at next state or fixed evaluation end_time",
            "direction_segment_denominator": "all raw LEFT/RIGHT segments from the input log, independent of algorithm config",
            "request_reduction_micro": "1 - sum(intent_switches)/sum(raw_switches) over logs",
            "request_reduction_macro": "mean of per-log (raw-intent)/raw",
            "request_reduction_per_log": "(raw_switches - intent_switches)/raw_switches",
        },
        "common_config": COMMON,
        "configs": CONFIGS,
        "logs": {},
    }
    for name, (path, scenario, role) in LOGS.items():
        decisions = decisions_by_log[name]
        quality = row_quality(path)
        manifest["logs"][name] = {
            "path": str(path),
            "sha256": sha256(path),
            "scenario": scenario,
            "role": role,
            "wall_time_start": decisions[0]["timestamp"],
            "wall_time_end": decisions[-1]["timestamp"],
            "decision_count": len(decisions),
            **quality,
        }

    reports = {}
    for name in LOGS:
        reports[name] = {}
        for config in CONFIGS:
            cfg = AggregationConfig(
                dominance_threshold=config["dominance_threshold"], **COMMON
            )
            reports[name][config["name"]] = evaluate_log(
                LOGS[name][0], config["algorithm"], cfg
            )

    reduction = {}
    for name in LOGS:
        reduction[name] = {}
        for config in CONFIGS:
            report = reports[name][config["name"]]
            raw = report["temporal_performance"]["raw_switch_rate_hz"]
            intent = report["temporal_performance"]["intent_update_rate_hz"]
            raw_count = report["speech_readiness_estimated"]["raw_potential_speech_requests"]
            intent_count = report["speech_readiness_estimated"]["aggregated_potential_speech_requests"]
            reduction[name][config["name"]] = {
                "raw_switches": raw_count,
                "intent_switches": intent_count,
                "per_log": report["speech_readiness_estimated"]["estimated_request_rate_reduction"],
                "raw_rate_hz": raw,
                "intent_rate_hz": intent,
            }

    grouped_reduction = {}
    for role in ("screening", "historical_validation"):
        names = [name for name, (_, _, item_role) in LOGS.items() if item_role == role]
        grouped_reduction[role] = {}
        for config in CONFIGS:
            config_name = config["name"]
            raw_total = sum(reduction[name][config_name]["raw_switches"] for name in names)
            intent_total = sum(reduction[name][config_name]["intent_switches"] for name in names)
            per_log_values = [reduction[name][config_name]["per_log"] for name in names]
            grouped_reduction[role][config_name] = {
                "micro": round(1 - intent_total / raw_total, 4) if raw_total else None,
                "macro": round(sum(per_log_values) / len(per_log_values), 4) if per_log_values else None,
                "per_log": {name: reduction[name][config_name]["per_log"] for name in names},
            }

    (OUT / "data_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "baseline_reports.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "request_reduction.json").write_text(
        json.dumps(grouped_reduction, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "manifest": str(OUT / "data_manifest.json"),
        "reports": str(OUT / "baseline_reports.json"),
        "request_reduction": str(OUT / "request_reduction.json"),
        "algorithm_sha256": manifest["algorithm_version"]["sha256"],
        "checkpoint_sha256": manifest["checkpoint"]["sha256"],
    }, indent=2))


if __name__ == "__main__":
    main()
