import json
import math
import sys
from pathlib import Path

sys.path.insert(0, "/Users/anthony/Projects/University/Mario-EPFL/audio-output-aggregation-worktree")

from decision_aggregation import (
    AggregationConfig,
    DecisionAggregator,
    LEFT,
    RIGHT,
    STRAIGHT,
    UNCERTAIN,
    evaluate_log,
    load_log,
)

BASE = Path("/Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/stage8/b4_evaluation")
NORMAL = {
    "r1": BASE / "normal/candidate/b4_normal_candidate_r1_normal_standing_grid_a1/events.jsonl",
    "r2": BASE / "normal/candidate/b4_normal_candidate_r2_normal_standing_grid_a1/events.jsonl",
    "r3": BASE / "normal/candidate/b4_normal_candidate_r3_normal_standing_grid_a1/events.jsonl",
    "r4": BASE / "normal/candidate/b4_normal_candidate_r4_normal_standing_grid_a1/events.jsonl",
    "r5": BASE / "normal/candidate/b4_normal_candidate_r5_normal_standing_grid_a1/events.jsonl",
}
RECOVERY = {
    "left": BASE / "recovery/candidate/b4_recovery_candidate_tune_left_a_24_f3600_repeat_01/events.jsonl",
    "release": BASE / "recovery/candidate/b4_recovery_candidate_tune_release_18_f1200_repeat_01/events.jsonl",
    "right": BASE / "recovery/candidate/b4_recovery_candidate_tune_right_a_24_f6600_repeat_01/events.jsonl",
}
SCREEN = [NORMAL["r1"], NORMAL["r2"], RECOVERY["release"]]
VALIDATE_NORMAL = [NORMAL["r3"], NORMAL["r4"], NORMAL["r5"]]
VALIDATE_RECOVERY = [RECOVERY["left"], RECOVERY["right"]]


def safe_mean(values):
    values = [float(v) for v in values if v is not None]
    return round(sum(values) / len(values), 4) if values else None


def mean_metrics(reports):
    def m(section, key):
        return safe_mean([r[section][key] for r in reports])
    return {
        "intent_switch_rate_hz": m("temporal_performance", "intent_update_rate_hz"),
        "raw_switch_rate_hz": m("temporal_performance", "raw_switch_rate_hz"),
        "uncertain_time_share": m("temporal_performance", "uncertain_time_share"),
        "lateral_agreement": m("information_preservation", "lateral_agreement"),
        "direction_retention_left": safe_mean([
            r["information_preservation"]["direction_time_retention"]["LEFT"] for r in reports
        ]),
        "direction_retention_right": safe_mean([
            r["information_preservation"]["direction_time_retention"]["RIGHT"] for r in reports
        ]),
        "response_p50": safe_mean([
            r["temporal_performance"]["sustained_direction_response_latency_seconds"]["p50"]
            for r in reports
        ]),
        "response_p95": safe_mean([
            r["temporal_performance"]["sustained_direction_response_latency_seconds"]["p95"]
            for r in reports
        ]),
        "intent_segment_p50": safe_mean([
            r["temporal_performance"]["intent_segment_duration_seconds"]["p50"]
            for r in reports
        ]),
        "intent_segment_p95": safe_mean([
            r["temporal_performance"]["intent_segment_duration_seconds"]["p95"]
            for r in reports
        ]),
        "aggregation_p95_ms": safe_mean([
            r["temporal_performance"]["aggregation_latency_ms"]["p95"]
            for r in reports
        ]),
        "raw_decision_count": m("information_preservation", "raw_decision_count"),
        "raw_action_segment_count": m("information_preservation", "raw_action_segment_count"),
        "intent_segment_count": m("information_preservation", "intent_segment_count"),
        "request_rate_reduction": m("speech_readiness_estimated", "estimated_request_rate_reduction"),
        "raw_potential_speech_requests": m("speech_readiness_estimated", "raw_potential_speech_requests"),
        "aggregated_potential_speech_requests": m("speech_readiness_estimated", "aggregated_potential_speech_requests"),
        "short_intent_share": m("speech_readiness_estimated", "intent_segments_shorter_than_phrase_share"),
        "short_direction_segments_preserved": sum(
            r["information_preservation"]["short_direction_segments_preserved"] for r in reports
        ),
        "short_direction_segments_total": sum(
            r["information_preservation"]["short_direction_segments"] for r in reports
        ),
    }


def evaluate_many(paths, algorithm, config):
    return [evaluate_log(path, algorithm, config) for path in paths]


def row(label, algorithm, config, reports):
    return {
        "label": label,
        "algorithm": algorithm,
        "window": config.window_seconds,
        "dominance": config.dominance_threshold,
        "continuity": config.continuity_threshold,
        "transition": config.transition_threshold,
        "recency": config.recency_weight,
        "metrics": mean_metrics(reports),
    }


def find_conflict_case(path):
    decisions = load_log(path)
    aggregator = DecisionAggregator("A3", AggregationConfig(
        window_seconds=0.50,
        dominance_threshold=0.60,
        continuity_threshold=0.22,
        transition_threshold=0.10,
    ))
    results = [aggregator.update(d["mask"], d["timestamp"]) for d in decisions]
    best = None
    for index in range(len(decisions) - 12):
        subset = decisions[index:index + 12]
        actions = [d["action"] for d in subset]
        switches = sum(1 for a, b in zip(actions, actions[1:]) if a != b)
        opposite = sum(
            1 for a, b in zip(actions, actions[1:])
            if {a, b} == {LEFT, RIGHT}
        )
        span = subset[-1]["timestamp"] - subset[0]["timestamp"]
        if span <= 1.5 and opposite >= 5:
            score = (opposite, switches, -span)
            if best is None or score > best[0]:
                best = (score, index)
    if best is None:
        return None
    index = best[1]
    return {
        "log": str(path),
        "start_index": index,
        "raw": [
            {
                "time": round(d["timestamp"] - decisions[index]["timestamp"], 3),
                "mask": int(d["mask"]) if d["mask"] is not None else None,
                "action": d["action"],
            }
            for d in decisions[index:index + 12]
        ],
        "aggregated_A3": [
            {
                "time": round(d["timestamp"] - decisions[index]["timestamp"], 3),
                "intent": r["selected_intent"],
                "reason": r["selection_reason"],
            }
            for d, r in zip(decisions[index:index + 12], results[index:index + 12])
        ],
    }


def main():
    output = {
        "screening_logs": [str(p) for p in SCREEN],
        "validation_normal_logs": [str(p) for p in VALIDATE_NORMAL],
        "validation_recovery_logs": [str(p) for p in VALIDATE_RECOVERY],
    }

    base = AggregationConfig()
    output["A0_baseline_screening"] = mean_metrics(evaluate_many(SCREEN, "A0", base))
    output["A0_baseline_validation_normal"] = mean_metrics(evaluate_many(VALIDATE_NORMAL, "A0", base))
    output["A0_baseline_validation_recovery"] = mean_metrics(evaluate_many(VALIDATE_RECOVERY, "A0", base))

    stage1 = []
    for window in (0.25, 0.50, 0.75, 1.00, 1.50):
        cfg = AggregationConfig(window_seconds=window)
        for algorithm in ("A1", "A3"):
            reports = evaluate_many(SCREEN, algorithm, cfg)
            stage1.append(row(f"w{window}", algorithm, cfg, reports))
    output["stage1_window_screening"] = stage1

    stage2 = []
    for dominance in (0.50, 0.60, 0.70, 0.80):
        cfg = AggregationConfig(window_seconds=0.50, dominance_threshold=dominance)
        for algorithm in ("A1", "A3"):
            reports = evaluate_many(SCREEN, algorithm, cfg)
            stage2.append(row(f"d{dominance}", algorithm, cfg, reports))
    output["stage2_dominance_screening"] = stage2

    stage3 = []
    for recency in ("uniform", "linear", "exponential"):
        cfg = AggregationConfig(
            window_seconds=0.50,
            dominance_threshold=0.60,
            recency_weight=recency,
            recency_tau=0.25,
        )
        reports = evaluate_many(SCREEN, "A2", cfg)
        stage3.append(row(recency, "A2", cfg, reports))
    output["stage3_recency_screening"] = stage3

    stage4 = []
    for continuity in (0.10, 0.22, 0.42):
        cfg = AggregationConfig(
            window_seconds=0.50,
            dominance_threshold=0.60,
            continuity_threshold=continuity,
            transition_threshold=0.10,
        )
        reports = evaluate_many(SCREEN, "A3", cfg)
        stage4.append(row(f"c{continuity}", "A3", cfg, reports))
    for transition in (0.05, 0.20):
        cfg = AggregationConfig(
            window_seconds=0.50,
            dominance_threshold=0.60,
            continuity_threshold=0.22,
            transition_threshold=transition,
        )
        reports = evaluate_many(SCREEN, "A3", cfg)
        stage4.append(row(f"t{transition}", "A3", cfg, reports))
    output["stage4_continuity_transition_screening"] = stage4

    selected = {
        "A1": AggregationConfig(window_seconds=0.50, dominance_threshold=0.60),
        "A2": AggregationConfig(
            window_seconds=0.50,
            dominance_threshold=0.60,
            recency_weight="linear",
            recency_tau=0.25,
        ),
        "A3": AggregationConfig(
            window_seconds=0.50,
            dominance_threshold=0.60,
            continuity_threshold=0.22,
            transition_threshold=0.10,
            conflict_ratio=0.50,
        ),
    }
    output["selected_configs"] = {
        k: {
            "window_seconds": v.window_seconds,
            "dominance_threshold": v.dominance_threshold,
            "continuity_threshold": v.continuity_threshold,
            "transition_threshold": v.transition_threshold,
            "recency_weight": v.recency_weight,
            "recency_tau": v.recency_tau,
            "conflict_ratio": v.conflict_ratio,
        }
        for k, v in selected.items()
    }
    output["validation_normal"] = {}
    output["validation_recovery"] = {}
    for algorithm, cfg in selected.items():
        output["validation_normal"][algorithm] = mean_metrics(
            evaluate_many(VALIDATE_NORMAL, algorithm, cfg)
        )
        output["validation_recovery"][algorithm] = mean_metrics(
            evaluate_many(VALIDATE_RECOVERY, algorithm, cfg)
        )

    output["conflict_case"] = find_conflict_case(RECOVERY["release"])
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
