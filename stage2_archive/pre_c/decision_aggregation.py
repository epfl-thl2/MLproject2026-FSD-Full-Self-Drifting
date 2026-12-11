"""Stage 2A rule-based decision aggregation for driving intent.

Single-file, low-dependency implementation. It does not import PyTorch, mGBA,
or system TTS. Raw CNN decisions are preserved; aggregation only derives a
human-facing driving intent from a causal time-based sliding window.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable

STRAIGHT = "STRAIGHT"
LEFT = "LEFT"
RIGHT = "RIGHT"
UNCERTAIN = "UNCERTAIN"
UNKNOWN = "UNKNOWN"

INTENTS = (STRAIGHT, LEFT, RIGHT, UNCERTAIN)
RAW_ACTIONS = (STRAIGHT, LEFT, RIGHT, UNKNOWN)

MASK_TO_ACTION = {
    1: STRAIGHT,
    33: LEFT,
    17: RIGHT,
}

RECENCY_MODES = ("uniform", "linear", "exponential")
ALGORITHMS = ("A0", "A1", "A2", "A3")


@dataclass(frozen=True)
class AggregationConfig:
    window_seconds: float = 0.50
    dominance_threshold: float = 0.60
    continuity_threshold: float = 0.30
    transition_threshold: float = 0.15
    recency_weight: str = "uniform"
    recency_tau: float | None = None
    conflict_ratio: float = 0.50
    estimated_phrase_seconds: float = 1.30

    def __post_init__(self) -> None:
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        if not 0 < self.dominance_threshold <= 1:
            raise ValueError("dominance_threshold must be in (0, 1]")
        if self.continuity_threshold < 0 or self.transition_threshold < 0:
            raise ValueError("continuity and transition thresholds must be non-negative")
        if self.recency_weight not in RECENCY_MODES:
            raise ValueError(f"Unknown recency_weight: {self.recency_weight}")
        if self.recency_tau is not None and self.recency_tau <= 0:
            raise ValueError("recency_tau must be positive")
        if not 0 <= self.conflict_ratio <= 1:
            raise ValueError("conflict_ratio must be in [0, 1]")
        if self.estimated_phrase_seconds <= 0:
            raise ValueError("estimated_phrase_seconds must be positive")


def action_from_mask(mask) -> str:
    try:
        value = int(mask)
    except (TypeError, ValueError):
        return UNKNOWN
    return MASK_TO_ACTION.get(value, UNKNOWN)


def intent_from_action(action: str) -> str:
    if action in (STRAIGHT, LEFT, RIGHT):
        return action
    return UNCERTAIN


def _percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return ordered[index]


def _stats(values: list[float]) -> dict:
    return {
        "p50": _percentile(values, 0.50),
        "p95": _percentile(values, 0.95),
        "max": max(values) if values else None,
    }


def _empty_distribution() -> dict[str, dict]:
    return {action: {"seconds": 0.0, "share": 0.0} for action in RAW_ACTIONS}


def _state_transition(previous: str, selected: str, latest_action: str) -> str:
    if previous == selected:
        return "STABLE"
    if selected == UNCERTAIN:
        return "TO_UNCERTAIN"
    if previous == UNCERTAIN:
        return f"ENTER_{selected}"
    if {previous, selected} == {LEFT, RIGHT}:
        return f"{previous}_TO_{selected}"
    if previous in (LEFT, RIGHT) and selected == STRAIGHT:
        return "EXIT_TURN"
    if previous == STRAIGHT and selected in (LEFT, RIGHT):
        return "ENTER_TURN"
    if latest_action == UNKNOWN:
        return "UNKNOWN_ACTION"
    return f"{previous}_TO_{selected}"


class DecisionAggregator:
    """Causal time-window aggregator that maps raw actions to driving intent."""

    def __init__(self, algorithm: str = "A1", config: AggregationConfig | None = None,
                 **overrides):
        if algorithm not in ALGORITHMS:
            raise ValueError(f"Unknown aggregation algorithm: {algorithm}")
        self.algorithm = algorithm
        self.config = replace(config or AggregationConfig(), **overrides) if overrides else (
            config or AggregationConfig()
        )
        self.raw_decisions: list[dict] = []
        self.window: list[dict] = []
        self.previous_intent = UNCERTAIN

    def reset(self) -> None:
        self.raw_decisions.clear()
        self.window.clear()
        self.previous_intent = UNCERTAIN

    def update(self, action_mask, timestamp: float) -> dict:
        now = float(timestamp)
        if not math.isfinite(now):
            raise ValueError("timestamp must be finite")
        if self.raw_decisions and now < self.raw_decisions[-1]["timestamp"]:
            raise ValueError("timestamps must be monotonically non-decreasing")

        decision = {
            "timestamp": now,
            "mask": action_mask,
            "action": action_from_mask(action_mask),
        }
        self.raw_decisions.append(decision)
        self.window.append(decision)
        return self._result(now)

    def snapshot(self, timestamp: float | None = None) -> dict:
        """Re-evaluate the window without adding a decision (no future data)."""
        if timestamp is None:
            timestamp = self.raw_decisions[-1]["timestamp"] if self.raw_decisions else 0.0
        now = float(timestamp)
        if not math.isfinite(now):
            raise ValueError("timestamp must be finite")
        if self.raw_decisions and now < self.raw_decisions[-1]["timestamp"]:
            raise ValueError("snapshot timestamp precedes the newest decision")
        return self._result(now)

    def _prune(self, now: float) -> None:
        cutoff = now - self.config.window_seconds
        while self.window and self.window[0]["timestamp"] < cutoff:
            self.window.pop(0)

    def _recency_weight(self, age: float) -> float:
        mode = self.config.recency_weight
        if mode == "uniform":
            return 1.0
        if mode == "linear":
            return 1.0 + max(0.0, 1.0 - age / self.config.window_seconds)
        tau = self.config.recency_tau or (self.config.window_seconds / 2.0)
        return math.exp(-max(0.0, age) / tau)

    def _features(self, now: float) -> dict:
        self._prune(now)
        decisions = self.window
        count = len(decisions)
        counts = {action: 0 for action in RAW_ACTIONS}
        seconds = {action: 0.0 for action in RAW_ACTIONS}
        weighted_seconds = {action: 0.0 for action in RAW_ACTIONS}

        for index, decision in enumerate(decisions):
            action = decision["action"]
            counts[action] += 1
            end = decisions[index + 1]["timestamp"] if index + 1 < count else now
            duration = max(0.0, end - decision["timestamp"])
            seconds[action] += duration
            weighted_seconds[action] += duration * self._recency_weight(
                max(0.0, now - decision["timestamp"])
            )

        total_seconds = sum(seconds.values())
        total_weighted = sum(weighted_seconds.values())

        def distribution(values: dict[str, float], total: float) -> dict[str, dict]:
            result = _empty_distribution()
            for action in RAW_ACTIONS:
                result[action]["seconds"] = round(values[action], 6)
                result[action]["share"] = round(values[action] / total, 6) if total > 0 else 0.0
            return result

        switches = 0
        left_right_switches = 0
        for earlier, later in zip(decisions, decisions[1:]):
            if earlier["action"] != later["action"]:
                switches += 1
            if {earlier["action"], later["action"]} == {LEFT, RIGHT}:
                left_right_switches += 1

        runs: list[dict] = []
        for decision in decisions:
            if runs and runs[-1]["action"] == decision["action"]:
                runs[-1]["end"] = decision["timestamp"]
            else:
                runs.append({
                    "action": decision["action"],
                    "start": decision["timestamp"],
                    "end": decision["timestamp"],
                })
        if runs:
            runs[-1]["end"] = now
        for run in runs:
            run["duration"] = max(0.0, run["end"] - run["start"])

        latest_action = decisions[-1]["action"] if decisions else UNKNOWN
        current_streak = runs[-1]["duration"] if runs else 0.0
        longest_streak = max((run["duration"] for run in runs), default=0.0)
        left_seconds = seconds[LEFT]
        right_seconds = seconds[RIGHT]
        conflict_ratio = (
            min(left_seconds, right_seconds) / max(left_seconds, right_seconds)
            if max(left_seconds, right_seconds) > 0 else 0.0
        )

        return {
            "observed_window_seconds": round(max(0.0, now - decisions[0]["timestamp"]), 6)
            if decisions else 0.0,
            "decision_count": count,
            "action_counts": {action: counts[action] for action in RAW_ACTIONS},
            "action_count_share": {
                action: round(counts[action] / count, 6) if count else 0.0
                for action in RAW_ACTIONS
            },
            "action_distribution": distribution(seconds, total_seconds),
            "recency_weighted_distribution": distribution(weighted_seconds, total_weighted),
            "latest_action": latest_action,
            "current_streak_seconds": round(current_streak, 6),
            "longest_streak_seconds": round(longest_streak, 6),
            "action_switch_count": switches,
            "left_right_direct_switches": left_right_switches,
            "left_right_time_conflict_ratio": round(conflict_ratio, 6),
            "runs": runs,
        }

    def _dominant(self, distribution: dict[str, dict], threshold: float):
        known = [action for action in (STRAIGHT, LEFT, RIGHT)]
        action, payload = max(
            ((action, distribution[action]) for action in known),
            key=lambda item: item[1]["share"],
        )
        if payload["share"] >= threshold and payload["seconds"] > 0:
            return action, payload["share"]
        return None, payload["share"]

    def _select(self, features: dict) -> tuple[str, str]:
        if self.algorithm == "A0":
            latest = intent_from_action(features["latest_action"])
            return latest, "raw_latest_decision"

        if self.algorithm == "A1":
            action, share = self._dominant(
                features["action_distribution"], self.config.dominance_threshold
            )
            if action is None:
                return UNCERTAIN, f"no_time_dominant_action_above_{self.config.dominance_threshold}"
            return action, f"time_weighted_majority_{share:.3f}"

        if self.algorithm == "A2":
            action, share = self._dominant(
                features["recency_weighted_distribution"],
                self.config.dominance_threshold,
            )
            if action is None:
                return UNCERTAIN, f"no_recency_dominant_action_above_{self.config.dominance_threshold}"
            return action, f"recency_weighted_majority_{share:.3f}"

        return self._select_a3(features)

    def _select_a3(self, features: dict) -> tuple[str, str]:
        latest = features["latest_action"]
        latest_intent = intent_from_action(latest)
        if latest_intent == UNCERTAIN:
            return UNCERTAIN, "latest_action_unsupported"

        time_share = features["action_distribution"]
        current_streak = features["current_streak_seconds"]
        conflict = (
            features["left_right_time_conflict_ratio"] >= self.config.conflict_ratio
            and features["left_right_direct_switches"] > 0
        )

        if latest_intent in (LEFT, RIGHT) and current_streak >= self.config.continuity_threshold:
            return latest_intent, "latest_sustained_direction"

        if (
            latest_intent == STRAIGHT
            and current_streak >= self.config.continuity_threshold
            and time_share[STRAIGHT]["share"] >= self.config.dominance_threshold * 0.5
        ):
            return STRAIGHT, "latest_sustained_straight"

        dominant, share = self._dominant(time_share, self.config.dominance_threshold)
        if dominant is not None and not conflict:
            if latest_intent == dominant or current_streak < self.config.transition_threshold:
                return dominant, f"dominant_action_{share:.3f}"

        weak = self.config.dominance_threshold * 0.5
        if (
            latest_intent in (LEFT, RIGHT)
            and current_streak >= self.config.transition_threshold
            and time_share[latest_intent]["share"] >= weak
        ):
            return latest_intent, "direction_transition"

        if (
            latest_intent == STRAIGHT
            and current_streak >= self.config.transition_threshold
            and time_share[STRAIGHT]["share"] >= weak
        ):
            return STRAIGHT, "end_turn_to_straight"

        return UNCERTAIN, "no_clear_driving_intent"

    def _result(self, now: float) -> dict:
        features = self._features(now)
        selected, reason = self._select(features)
        transition = _state_transition(
            self.previous_intent, selected, features["latest_action"]
        )
        result = {
            "timestamp": now,
            "algorithm": self.algorithm,
            "window_seconds": self.config.window_seconds,
            "observed_window_seconds": features["observed_window_seconds"],
            "decision_count": features["decision_count"],
            "action_distribution": features["action_distribution"],
            "action_count_distribution": {
                "counts": features["action_counts"],
                "share": features["action_count_share"],
            },
            "time_weighted_distribution": features["action_distribution"],
            "recency_weighted_distribution": features["recency_weighted_distribution"],
            "latest_action": features["latest_action"],
            "current_streak_seconds": features["current_streak_seconds"],
            "longest_streak_seconds": features["longest_streak_seconds"],
            "action_switch_count": features["action_switch_count"],
            "left_right_direct_switches": features["left_right_direct_switches"],
            "left_right_time_conflict_ratio": features["left_right_time_conflict_ratio"],
            "selected_intent": selected,
            "selection_reason": reason,
            "previous_intent": self.previous_intent,
            "state_transition": transition,
        }
        self.previous_intent = selected
        return result


def load_log(path: str | Path) -> list[dict]:
    """Read a control_step JSONL log using monotonic wall_time."""
    decisions: list[dict] = []
    previous_time = None
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("type") != "control_step":
                continue
            raw_mask = row.get("predicted_mask")
            if raw_mask is None:
                raw_mask = row.get("executed_mask")
            try:
                timestamp = float(row["wall_time"])
            except (KeyError, TypeError, ValueError):
                continue
            if not math.isfinite(timestamp):
                continue
            if previous_time is not None and timestamp <= previous_time:
                timestamp = previous_time + 1e-6
            decisions.append({
                "timestamp": timestamp,
                "mask": raw_mask,
                "action": action_from_mask(raw_mask),
                "confidence": row.get("confidence"),
                "frame": row.get("frame"),
                "frame_start": row.get("frame_start"),
                "frame_end": row.get("frame_end"),
                "step_frames": row.get("step_frames"),
                "lap": row.get("lap"),
                "cp": row.get("cp"),
                "place": row.get("place"),
                "time": row.get("time"),
                "terrainType": row.get("terrainType"),
                "isGoingBackwards": row.get("isGoingBackwards"),
                "race_state": row.get("race_state"),
            })
            previous_time = timestamp
    return decisions


def _segments(items: list[dict], key: str, end_time: float) -> list[dict]:
    segments: list[dict] = []
    for item in items:
        value = item[key]
        if segments and segments[-1]["value"] == value:
            segments[-1]["end"] = item["timestamp"]
            segments[-1]["count"] += 1
        else:
            segments.append({
                "value": value,
                "start": item["timestamp"],
                "end": item["timestamp"],
                "count": 1,
            })
    for segment in segments:
        segment["duration"] = max(0.0, segment["end"] - segment["start"])
    if segments:
        segments[-1]["end"] = end_time
        segments[-1]["duration"] = max(0.0, end_time - segments[-1]["start"])
    return segments


def evaluate_log(path: str | Path, algorithm: str,
                 config: AggregationConfig | None = None) -> dict:
    """Evaluate one causal aggregation run over one control_step log."""
    decisions = load_log(path)
    if not decisions:
        raise ValueError(f"No control_step decisions found in {path}")

    aggregator = DecisionAggregator(algorithm=algorithm, config=config)
    results: list[dict] = []
    latencies_ms: list[float] = []
    for decision in decisions:
        started = time.perf_counter()
        result = aggregator.update(decision["mask"], decision["timestamp"])
        latencies_ms.append((time.perf_counter() - started) * 1000.0)
        results.append(result)

    start_time = decisions[0]["timestamp"]
    end_time = decisions[-1]["timestamp"]
    duration = max(1e-9, end_time - start_time)

    raw_segments = _segments(decisions, "action", end_time)
    timeline = [
        {"timestamp": d["timestamp"], "value": r["selected_intent"]}
        for d, r in zip(decisions, results)
    ]
    intent_segments = _segments(timeline, "value", end_time)

    raw_direction_time = {LEFT: 0.0, RIGHT: 0.0}
    matched_direction_time = {LEFT: 0.0, RIGHT: 0.0}
    for index in range(len(decisions) - 1):
        interval = decisions[index + 1]["timestamp"] - decisions[index]["timestamp"]
        raw_action = decisions[index]["action"]
        intent = results[index]["selected_intent"]
        if raw_action in raw_direction_time:
            raw_direction_time[raw_action] += interval
            if intent == raw_action:
                matched_direction_time[raw_action] += interval

    retention = {
        action: (
            matched_direction_time[action] / raw_direction_time[action]
            if raw_direction_time[action] > 0 else None
        )
        for action in (LEFT, RIGHT)
    }
    agreement_total = sum(raw_direction_time.values())
    lateral_agreement = (
        sum(matched_direction_time.values()) / agreement_total
        if agreement_total > 0 else None
    )

    short_threshold = (config or AggregationConfig()).continuity_threshold
    short_segments = [s for s in raw_segments if s["value"] in (LEFT, RIGHT)
                      and s["duration"] < short_threshold]
    preserved_short = []
    omitted = []
    for segment in raw_segments:
        if segment["value"] not in (LEFT, RIGHT):
            continue
        matching = [
            result["selected_intent"] for decision, result in zip(decisions, results)
            if segment["start"] <= decision["timestamp"] <= segment["end"]
            and result["selected_intent"] == segment["value"]
        ]
        if not matching:
            omitted.append({
                "action": segment["value"],
                "duration": round(segment["duration"], 6),
                "start": round(segment["start"], 6),
            })
        elif segment["duration"] < short_threshold:
            preserved_short.append(round(segment["duration"], 6))

    sustained_min = max(short_threshold, 0.50)
    response_latencies: list[float] = []
    for segment in raw_segments:
        if segment["value"] not in (LEFT, RIGHT) or segment["duration"] < sustained_min:
            continue
        found = None
        for decision, result in zip(decisions, results):
            if decision["timestamp"] < segment["start"]:
                continue
            if decision["timestamp"] > segment["end"]:
                break
            if result["selected_intent"] == segment["value"]:
                found = decision["timestamp"] - segment["start"]
                break
        if found is not None:
            response_latencies.append(found)

    uncertain_time = 0.0
    longest_uncertain = 0.0
    current_uncertain = 0.0
    for index in range(len(decisions) - 1):
        interval = decisions[index + 1]["timestamp"] - decisions[index]["timestamp"]
        if results[index]["selected_intent"] == UNCERTAIN:
            uncertain_time += interval
            current_uncertain += interval
            longest_uncertain = max(longest_uncertain, current_uncertain)
        else:
            current_uncertain = 0.0

    raw_switch_count = sum(
        1 for a, b in zip(decisions, decisions[1:]) if a["action"] != b["action"]
    )
    intent_switch_count = sum(
        1 for a, b in zip(intent_segments, intent_segments[1:])
        if a["value"] != b["value"]
    )
    segment_durations_seconds = [segment["duration"] for segment in intent_segments]
    phrase_seconds = (config or AggregationConfig()).estimated_phrase_seconds
    stale_segments = [d for d in segment_durations_seconds if d < phrase_seconds]

    return {
        "log": str(Path(path).resolve()),
        "algorithm": algorithm,
        "config": {
            "window_seconds": (config or AggregationConfig()).window_seconds,
            "dominance_threshold": (config or AggregationConfig()).dominance_threshold,
            "continuity_threshold": (config or AggregationConfig()).continuity_threshold,
            "transition_threshold": (config or AggregationConfig()).transition_threshold,
            "recency_weight": (config or AggregationConfig()).recency_weight,
            "conflict_ratio": (config or AggregationConfig()).conflict_ratio,
            "estimated_phrase_seconds": phrase_seconds,
        },
        "simulation_notice": "Speech-readiness values are simulated estimates, not playback measurements.",
        "information_preservation": {
            "raw_decision_count": len(decisions),
            "raw_action_segment_count": len(raw_segments),
            "intent_segment_count": len(intent_segments),
            "direction_time_seconds": {k: round(v, 3) for k, v in raw_direction_time.items()},
            "direction_time_retention": {
                k: round(v, 4) if v is not None else None for k, v in retention.items()
            },
            "lateral_agreement": round(lateral_agreement, 4)
            if lateral_agreement is not None else None,
            "short_direction_segments": len(short_segments),
            "short_direction_segments_preserved": len(preserved_short),
            "short_direction_preserved_duration_seconds": [
                round(value, 3) for value in preserved_short
            ],
            "omitted_direction_segments": omitted,
        },
        "temporal_performance": {
            "wall_duration_seconds": round(duration, 3),
            "raw_decision_rate_hz": round(len(decisions) / duration, 3),
            "raw_switch_rate_hz": round(raw_switch_count / duration, 3),
            "intent_update_rate_hz": round(intent_switch_count / duration, 3),
            "intent_switch_count": intent_switch_count,
            "intent_segment_duration_seconds": {
                "p50": _stats(segment_durations_seconds)["p50"],
                "p95": _stats(segment_durations_seconds)["p95"],
            },
            "sustained_direction_response_latency_seconds": _stats(response_latencies),
            "uncertain_time_share": round(uncertain_time / duration, 4),
            "longest_uncertain_seconds": round(longest_uncertain, 3),
            "aggregation_latency_ms": _stats(latencies_ms),
        },
        "speech_readiness_estimated": {
            "raw_potential_speech_requests": raw_switch_count,
            "aggregated_potential_speech_requests": intent_switch_count,
            "raw_request_rate_hz": round(raw_switch_count / duration, 3),
            "aggregated_request_rate_hz": round(intent_switch_count / duration, 3),
            "estimated_phrase_seconds": phrase_seconds,
            "intent_segments_shorter_than_phrase": len(stale_segments),
            "intent_segments_shorter_than_phrase_share": round(
                len(stale_segments) / len(intent_segments), 4
            ) if intent_segments else None,
            "estimated_request_rate_reduction": round(
                (raw_switch_count - intent_switch_count) / raw_switch_count, 4
            ) if raw_switch_count else None,
        },
        "intent_distribution_seconds": {
            action: round(
                sum(
                    decisions[i + 1]["timestamp"] - decisions[i]["timestamp"]
                    for i in range(len(decisions) - 1)
                    if results[i]["selected_intent"] == action
                ), 3
            )
            for action in INTENTS
        },
    }


def _feed(aggregator: DecisionAggregator, sequence: Iterable[tuple[int, float]]) -> dict:
    result = None
    for mask, timestamp in sequence:
        result = aggregator.update(mask, timestamp)
    assert result is not None
    return result


def run_self_tests() -> list[str]:
    passed: list[str] = []
    cfg = AggregationConfig(
        window_seconds=0.50,
        dominance_threshold=0.60,
        continuity_threshold=0.20,
        transition_threshold=0.10,
        recency_weight="uniform",
    )

    for algorithm in ("A1", "A3"):
        agg = DecisionAggregator(algorithm, cfg)
        result = _feed(agg, [(1, i * 0.05) for i in range(12)])
        assert result["selected_intent"] == STRAIGHT, (algorithm, result)
    passed.append("continuous_straight")

    for mask, intent in ((33, LEFT), (17, RIGHT)):
        for algorithm in ("A1", "A3"):
            agg = DecisionAggregator(algorithm, cfg)
            result = _feed(agg, [(mask, i * 0.05) for i in range(12)])
            assert result["selected_intent"] == intent, (algorithm, result)
    passed.append("continuous_left_right")

    for turn_mask, intent in ((33, LEFT), (17, RIGHT)):
        agg = DecisionAggregator("A3", cfg)
        sequence = [(1, i * 0.05) for i in range(8)]
        sequence += [(turn_mask, 0.40 + i * 0.05) for i in range(6)]
        result = _feed(agg, sequence)
        assert result["selected_intent"] == intent, result
    passed.append("straight_to_turn")

    for turn_mask in (33, 17):
        agg = DecisionAggregator("A3", cfg)
        sequence = [(turn_mask, i * 0.05) for i in range(8)]
        sequence += [(1, 0.40 + i * 0.05) for i in range(6)]
        result = _feed(agg, sequence)
        assert result["selected_intent"] == STRAIGHT, result
    passed.append("turn_to_straight")

    for first, second in ((33, 17), (17, 33)):
        agg = DecisionAggregator("A3", cfg)
        sequence = [(first, i * 0.05) for i in range(8)]
        sequence += [(second, 0.40 + i * 0.05) for i in range(6)]
        result = _feed(agg, sequence)
        assert result["selected_intent"] in (LEFT, RIGHT), result
    passed.append("left_right_transitions")

    agg = DecisionAggregator("A3", cfg)
    sequence = [(33, 0.00), (1, 0.05), (17, 0.10), (1, 0.15),
                (33, 0.20), (1, 0.25), (17, 0.30), (1, 0.35)]
    result = _feed(agg, sequence)
    assert result["selected_intent"] in INTENTS
    assert result["decision_count"] >= 1
    passed.append("intermittent_direction")

    agg = DecisionAggregator("A3", cfg)
    sequence = [(33, i * 0.02) if i % 2 == 0 else (17, i * 0.02) for i in range(30)]
    result = _feed(agg, sequence)
    assert result["selected_intent"] == UNCERTAIN, result
    assert result["left_right_direct_switches"] > 0
    passed.append("frequent_left_right_conflict")

    agg = DecisionAggregator("A1", cfg)
    sequence = [(1, 0.00), (33, 0.05), (17, 0.10)]
    result = _feed(agg, sequence)
    assert result["selected_intent"] == UNCERTAIN, result
    passed.append("no_dominant_intent")

    agg = DecisionAggregator("A1", cfg)
    agg.update(1, 0.0)
    agg.update(33, 0.01)
    result = agg.update(33, 0.41)
    shares = result["time_weighted_distribution"]
    assert shares[LEFT]["seconds"] > shares[STRAIGHT]["seconds"], result
    passed.append("irregular_time_intervals")

    agg = DecisionAggregator("A1", cfg)
    agg.update(1, 0.0)
    agg.update(33, 0.4)
    result = agg.update(17, 0.91)
    assert result["decision_count"] == 1, result
    assert result["latest_action"] == RIGHT, result
    passed.append("window_boundary")

    empty = DecisionAggregator("A3", cfg).snapshot(0.0)
    assert empty["selected_intent"] == UNCERTAIN and empty["decision_count"] == 0
    passed.append("empty_window")

    invalid = DecisionAggregator("A0", cfg).update(999, 0.0)
    assert invalid["selected_intent"] == UNCERTAIN
    passed.append("invalid_action")

    agg = DecisionAggregator("A1", cfg)
    agg.update(1, 1.0)
    try:
        agg.update(33, 0.9)
    except ValueError:
        passed.append("out_of_order_rejected")
    else:
        raise AssertionError("out-of-order timestamp was accepted")

    agg = DecisionAggregator("A1", cfg)
    agg.update(1, 0.0)
    stale = agg.snapshot(10.0)
    assert stale["decision_count"] == 0 and stale["selected_intent"] == UNCERTAIN
    passed.append("long_gap")

    agg = DecisionAggregator("A1", cfg)
    first = agg.update(1, 0.2)
    first_result = dict(first)
    agg.update(33, 0.3)
    assert first_result["decision_count"] == 1
    assert first_result["selected_intent"] == UNCERTAIN
    assert first["selected_intent"] == UNCERTAIN
    passed.append("no_future_decision_use")

    return passed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--evaluate-log", type=Path)
    parser.add_argument("--algorithm", choices=ALGORITHMS, default="A1")
    parser.add_argument("--window", type=float, default=0.50)
    parser.add_argument("--dominance", type=float, default=0.60)
    parser.add_argument("--continuity", type=float, default=0.30)
    parser.add_argument("--transition", type=float, default=0.15)
    parser.add_argument("--recency", choices=RECENCY_MODES, default="uniform")
    parser.add_argument("--recency-tau", type=float, default=None)
    parser.add_argument("--conflict-ratio", type=float, default=0.50)
    parser.add_argument("--phrase-seconds", type=float, default=1.30)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.self_test:
        passed = run_self_tests()
        print("SELF_TEST_PASS " + " ".join(passed))
        return 0
    if args.evaluate_log is not None:
        config = AggregationConfig(
            window_seconds=args.window,
            dominance_threshold=args.dominance,
            continuity_threshold=args.continuity,
            transition_threshold=args.transition,
            recency_weight=args.recency,
            recency_tau=args.recency_tau,
            conflict_ratio=args.conflict_ratio,
            estimated_phrase_seconds=args.phrase_seconds,
        )
        report = evaluate_log(args.evaluate_log, args.algorithm, config)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
