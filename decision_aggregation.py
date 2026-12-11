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
    input_timeout_seconds: float = 1.00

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
        if self.input_timeout_seconds <= 0:
            raise ValueError("input_timeout_seconds must be positive")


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
        return self._result(now, commit=True)

    def snapshot(self, timestamp: float | None = None) -> dict:
        """Re-evaluate the window without adding a decision (no future data)."""
        if timestamp is None:
            timestamp = self.raw_decisions[-1]["timestamp"] if self.raw_decisions else 0.0
        now = float(timestamp)
        if not math.isfinite(now):
            raise ValueError("timestamp must be finite")
        if self.raw_decisions and now < self.raw_decisions[-1]["timestamp"]:
            raise ValueError("snapshot timestamp precedes the newest decision")
        return self._result(now, commit=False)

    def _window_for(self, now: float, mutate: bool) -> list[dict]:
        cutoff = now - self.config.window_seconds
        if not self.window:
            return []
        if now - self.window[-1]["timestamp"] > self.config.input_timeout_seconds:
            if mutate:
                self.window.clear()
            return []
        keep_from = len(self.window) - 1
        for index, decision in enumerate(self.window):
            if decision["timestamp"] >= cutoff:
                keep_from = max(0, index - 1)
                break
        selected = [dict(decision) for decision in self.window[keep_from:]]
        if selected and selected[0]["timestamp"] < cutoff:
            selected[0]["timestamp"] = cutoff
        if mutate:
            self.window = selected
        return selected

    def _recency_weight(self, age: float) -> float:
        mode = self.config.recency_weight
        if mode == "uniform":
            return 1.0
        if mode == "linear":
            return 1.0 + max(0.0, 1.0 - age / self.config.window_seconds)
        tau = self.config.recency_tau or (self.config.window_seconds / 2.0)
        return math.exp(-max(0.0, age) / tau)

    def _features(self, now: float, mutate: bool = False) -> dict:
        decisions = self._window_for(now, mutate)
        count = len(decisions)
        input_timeout = bool(
            self.window and now - self.window[-1]["timestamp"] > self.config.input_timeout_seconds
        )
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
            "evidence_status": (
                "INPUT_TIMEOUT" if input_timeout
                else "EMPTY" if not decisions else "VALID"
            ),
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
        if features["evidence_status"] != "VALID":
            return UNCERTAIN, features["evidence_status"].lower()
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

    def _result(self, now: float, commit: bool = True) -> dict:
        features = self._features(now, mutate=commit)
        selected, reason = self._select(features)
        transition = _state_transition(
            self.previous_intent, selected, features["latest_action"]
        )
        result = {
            "timestamp": now,
            "algorithm": self.algorithm,
            "window_seconds": self.config.window_seconds,
            "evidence_status": features["evidence_status"],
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
        if commit:
            self.previous_intent = selected
        return result


@dataclass(frozen=True)
class A4Config:
    """Provisional engineering defaults; not the result of formal parameter search."""

    window_seconds: float = 0.50
    entry_threshold: float = 0.55
    entry_evidence_recency: float = 0.35
    persistence_threshold: float = 0.35
    exit_threshold: float = 0.45
    exit_continuity: float = 0.30
    reversal_window: float = 0.25
    reversal_threshold: float = 0.50
    reversal_confirmation: int = 2
    conflict_ratio: float = 0.50
    uncertainty_timeout: float = 0.80
    input_timeout: float = 1.00

    def __post_init__(self) -> None:
        positive = (
            self.window_seconds, self.entry_evidence_recency,
            self.reversal_window, self.input_timeout,
        )
        if any(value <= 0 for value in positive):
            raise ValueError("time windows and input timeout must be positive")
        if not 0 <= self.entry_threshold <= 1 or not 0 <= self.persistence_threshold <= 1:
            raise ValueError("entry/persistence thresholds must be in [0, 1]")
        if not 0 <= self.exit_threshold <= 1 or not 0 <= self.reversal_threshold <= 1:
            raise ValueError("exit/reversal thresholds must be in [0, 1]")
        if not 0 <= self.conflict_ratio <= 1:
            raise ValueError("conflict_ratio must be in [0, 1]")
        if self.entry_threshold <= self.persistence_threshold:
            raise ValueError("entry_threshold must be higher than persistence_threshold")
        if self.reversal_window > self.window_seconds:
            raise ValueError("reversal_window must not exceed window_seconds")
        if self.entry_evidence_recency > self.window_seconds:
            raise ValueError("entry_evidence_recency must not exceed window_seconds")
        if self.reversal_confirmation < 1:
            raise ValueError("reversal_confirmation must be at least 1")


class StatefulDecisionAggregator:
    """A4: rule-based confirmed-state aggregation with uncertainty handling."""

    def __init__(self, config: A4Config | None = None, initial_state: str = STRAIGHT):
        if initial_state not in (STRAIGHT, LEFT, RIGHT, UNCERTAIN):
            raise ValueError(f"Unsupported initial state: {initial_state}")
        self.config = config or A4Config()
        self.initial_state = initial_state
        self.reset()

    def reset(self) -> None:
        self.raw_decisions: list[dict] = []
        self.window: list[dict] = []
        self.confirmed_state = self.initial_state
        self.candidate_state: str | None = None
        self.evidence_status = "INITIALIZING"
        self.state_since: float | None = None
        self.uncertainty_started_at: float | None = None
        self.last_input_time: float | None = None

    def _prune(self, now: float) -> None:
        cutoff = now - self.config.window_seconds
        if not self.window:
            return
        keep_from = len(self.window) - 1
        for index, decision in enumerate(self.window):
            if decision["timestamp"] >= cutoff:
                keep_from = max(0, index - 1)
                break
        selected = [dict(item) for item in self.window[keep_from:]]
        if selected and selected[0]["timestamp"] < cutoff:
            selected[0]["timestamp"] = cutoff
        self.window = selected

    def _recent(self, now: float, duration: float) -> tuple[dict, dict, dict]:
        cutoff = now - duration
        seconds = {action: 0.0 for action in RAW_ACTIONS}
        counts = {action: 0 for action in RAW_ACTIONS}
        for index, decision in enumerate(self.window):
            start = max(decision["timestamp"], cutoff)
            end = (
                self.window[index + 1]["timestamp"]
                if index + 1 < len(self.window) else now
            )
            end = min(end, now)
            if end > start:
                seconds[decision["action"]] += end - start
            if decision["timestamp"] >= cutoff:
                counts[decision["action"]] += 1
        total = sum(seconds.values())
        shares = {
            action: round(seconds[action] / total, 6) if total > 0 else 0.0
            for action in RAW_ACTIONS
        }
        seconds = {action: round(value, 6) for action, value in seconds.items()}
        return seconds, shares, counts

    def _current_run(self, now: float) -> tuple[str | None, float]:
        if not self.window:
            return None, 0.0
        latest = self.window[-1]["action"]
        start = self.window[-1]["timestamp"]
        for decision in reversed(self.window[:-1]):
            if decision["action"] != latest:
                break
            start = decision["timestamp"]
        return latest, max(0.0, now - start)

    def snapshot(self, timestamp: float | None = None) -> dict:
        if timestamp is None:
            timestamp = self.last_input_time if self.last_input_time is not None else 0.0
        now = float(timestamp)
        if self.last_input_time is not None and now < self.last_input_time:
            raise ValueError("snapshot timestamp precedes newest decision")
        seconds, shares, counts = self._recent(now, self.config.window_seconds)
        latest_action, streak = self._current_run(now)
        timeout = (
            self.last_input_time is not None
            and now - self.last_input_time > self.config.input_timeout
        )
        return {
            "timestamp": now,
            "algorithm": "A4",
            "raw_action": latest_action or UNKNOWN,
            "previous_state": self.confirmed_state,
            "confirmed_state": self.confirmed_state,
            "candidate_state": self.candidate_state,
            "evidence_status": "INPUT_TIMEOUT" if timeout else self.evidence_status,
            "window_statistics": {
                "seconds": seconds,
                "shares": shares,
                "counts": counts,
                "current_action_streak_seconds": round(streak, 6),
            },
            "transition_reason": "SNAPSHOT",
            "state_transition": "SNAPSHOT",
            "state_duration": round(now - self.state_since, 6) if self.state_since else 0.0,
            "uncertainty_duration": (
                round(now - self.uncertainty_started_at, 6)
                if self.uncertainty_started_at else 0.0
            ),
            "reminder_eligibility": False,
            "selected_intent": self.confirmed_state,
            "previous_intent": self.confirmed_state,
        }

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
        previous_input_time = self.last_input_time
        self.raw_decisions.append(decision)
        self.window.append(decision)
        self.last_input_time = now
        self._prune(now)

        seconds, shares, counts = self._recent(now, self.config.window_seconds)
        entry_seconds, entry_shares, entry_counts = self._recent(
            now, self.config.entry_evidence_recency
        )
        rev_seconds, rev_shares, rev_counts = self._recent(
            now, self.config.reversal_window
        )
        latest_action, streak = self._current_run(now)
        previous = self.confirmed_state
        candidate: str | None = None
        reason = ""
        evidence_status = "CONFIRMED"

        if (
            previous_input_time is not None
            and now - previous_input_time > self.config.input_timeout
        ):
            new_state = UNCERTAIN
            evidence_status = "INPUT_TIMEOUT"
            reason = "input_timeout"
        else:
            # Priority 2: explicit direction reversal.
            if previous in (LEFT, RIGHT):
                opposite = RIGHT if previous == LEFT else LEFT
                directional = rev_shares[LEFT] + rev_shares[RIGHT]
                sufficient = (
                    rev_shares[opposite] >= self.config.reversal_threshold
                    and rev_counts[opposite] >= self.config.reversal_confirmation
                    and rev_shares[opposite] > rev_shares[previous]
                    and (
                        directional == 0
                        or rev_shares[opposite] / directional >= self.config.conflict_ratio
                    )
                )
                if sufficient:
                    new_state = opposite
                    reason = "explicit_direction_reversal"
                    candidate = None
                else:
                    new_state = None
            else:
                new_state = None

            # Priority 3: normal entry or exit.
            if new_state is None and previous == STRAIGHT:
                directional = entry_shares[LEFT] + entry_shares[RIGHT]
                for direction in (LEFT, RIGHT):
                    other = RIGHT if direction == LEFT else LEFT
                    if (
                        entry_shares[direction] >= self.config.entry_threshold
                        and entry_counts[direction] >= 2
                        and entry_shares[direction] >= entry_shares[other]
                        and (
                            directional == 0
                            or entry_shares[direction] / directional >= self.config.conflict_ratio
                        )
                    ):
                        new_state = direction
                        reason = "state_entry"
                        break

            if new_state is None and previous == STRAIGHT:
                new_state = STRAIGHT
                reason = "state_persisted"

            if new_state is None and previous in (LEFT, RIGHT):
                opposite = RIGHT if previous == LEFT else LEFT
                if (
                    shares[STRAIGHT] >= self.config.exit_threshold
                    and streak >= self.config.exit_continuity
                    and shares[previous] < self.config.persistence_threshold
                ):
                    new_state = STRAIGHT
                    reason = "exit_to_straight"
                elif shares[previous] >= self.config.persistence_threshold and (
                    shares[previous] >= shares[opposite]
                ):
                    new_state = previous
                    reason = "state_persisted"
                else:
                    new_state = previous
                    evidence_status = "UNCERTAIN_HOLD"
                    reason = "insufficient_state_evidence"
                    candidate = LEFT if entry_shares[LEFT] >= entry_shares[RIGHT] else RIGHT

            # Priority 3b: recover from UNCERTAIN.
            if new_state is None and previous == UNCERTAIN:
                best_direction = LEFT if entry_shares[LEFT] >= entry_shares[RIGHT] else RIGHT
                if (
                    entry_shares[best_direction] >= self.config.entry_threshold
                    and entry_counts[best_direction] >= 2
                ):
                    new_state = best_direction
                    reason = "recover_to_direction"
                elif shares[STRAIGHT] >= self.config.persistence_threshold:
                    new_state = STRAIGHT
                    reason = "recover_to_straight"
                else:
                    new_state = UNCERTAIN
                    evidence_status = "UNCERTAIN"
                    reason = "uncertainty_continues"

            if new_state in (STRAIGHT, LEFT, RIGHT) and evidence_status == "CONFIRMED":
                self.uncertainty_started_at = None
            elif evidence_status in ("UNCERTAIN", "UNCERTAIN_HOLD"):
                if self.uncertainty_started_at is None:
                    self.uncertainty_started_at = now
                if now - self.uncertainty_started_at > self.config.uncertainty_timeout:
                    new_state = UNCERTAIN
                    candidate = None
                    evidence_status = "UNCERTAIN"
                    reason = "uncertainty_timeout"

        if self.state_since is None or new_state != previous:
            self.state_since = now
        self.confirmed_state = new_state
        self.candidate_state = candidate
        self.evidence_status = evidence_status
        state_duration = max(0.0, now - self.state_since)
        uncertainty_duration = (
            max(0.0, now - self.uncertainty_started_at)
            if self.uncertainty_started_at else 0.0
        )
        transition = _state_transition(previous, new_state, latest_action or UNKNOWN)
        return {
            "timestamp": now,
            "algorithm": "A4",
            "raw_action": decision["action"],
            "previous_state": previous,
            "confirmed_state": new_state,
            "candidate_state": candidate,
            "evidence_status": evidence_status,
            "window_statistics": {
                "seconds": seconds,
                "shares": shares,
                "counts": counts,
                "entry_shares": entry_shares,
                "entry_counts": entry_counts,
                "reversal_shares": rev_shares,
                "reversal_counts": rev_counts,
                "current_action_streak_seconds": round(streak, 6),
            },
            "transition_reason": reason,
            "state_transition": transition,
            "state_duration": round(state_duration, 6),
            "uncertainty_duration": round(uncertainty_duration, 6),
            "reminder_eligibility": (
                new_state in (LEFT, RIGHT)
                and evidence_status == "CONFIRMED"
                and self.uncertainty_started_at is None
            ),
            "selected_intent": new_state,
            "previous_intent": previous,
        }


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
    """Sample-and-hold segments: state starts at its first sample and ends at the next state."""
    segments: list[dict] = []
    for item in items:
        value = item[key]
        if segments and segments[-1]["value"] == value:
            segments[-1]["count"] += 1
        else:
            segments.append({
                "value": value,
                "start": item["timestamp"],
                "end": None,
                "count": 1,
            })
    for index, segment in enumerate(segments):
        segment["end"] = (
            segments[index + 1]["start"]
            if index + 1 < len(segments)
            else end_time
        )
        segment["duration"] = max(0.0, segment["end"] - segment["start"])
    return segments


DURATION_BINS = (
    ("0.00-0.10s", 0.0, 0.10),
    ("0.10-0.25s", 0.10, 0.25),
    ("0.25-0.50s", 0.25, 0.50),
    ("0.50-1.00s", 0.50, 1.00),
    (">=1.00s", 1.00, float("inf")),
)


def _duration_bin(duration: float) -> str:
    for label, lower, upper in DURATION_BINS:
        if lower <= duration < upper:
            return label
    return DURATION_BINS[-1][0]


def _direction_segment_analysis(raw_segments: list[dict], decisions: list[dict],
                                results: list[dict], end_time: float,
                                intent_segments: list[dict]) -> dict:
    """Classify raw LEFT/RIGHT segments using one fixed, algorithm-independent denominator."""
    categories = ("full", "recognized_at_onset", "delayed_recognized",
                  "merged_same_direction", "omitted", "opposite")
    bins = {
        label: {
            "segments": 0,
            "duration_seconds": 0.0
        }
        for label, _, _ in DURATION_BINS
    }
    by_category = {
        category: {"count": 0, "duration_seconds": 0.0} for category in categories
    }
    details: list[dict] = []
    at_least_once = 0
    full_retention = 0

    for segment in raw_segments:
        action = segment["value"]
        if action not in (LEFT, RIGHT):
            continue
        matched_seconds = 0.0
        recognized_times: list[float] = []
        opposite = False
        for index, decision in enumerate(decisions):
            interval_start = decision["timestamp"]
            interval_end = (
                decisions[index + 1]["timestamp"]
                if index + 1 < len(decisions) else end_time
            )
            left = max(interval_start, segment["start"])
            right = min(interval_end, segment["end"])
            if right > left and results[index]["selected_intent"] == action:
                matched_seconds += right - left
            if segment["start"] <= interval_start <= segment["end"]:
                intent = results[index]["selected_intent"]
                if intent == action:
                    recognized_times.append(interval_start)
                opposite_action = RIGHT if action == LEFT else LEFT
                if intent == opposite_action:
                    opposite = True

        overlap_ratio = (
            matched_seconds / segment["duration"] if segment["duration"] > 0 else 0.0
        )
        if overlap_ratio >= 0.999:
            category = "full"
        elif opposite:
            category = "opposite"
        elif recognized_times:
            category = (
                "recognized_at_onset"
                if recognized_times[0] <= segment["start"] + 1e-9
                else "delayed_recognized"
            )
        else:
            covering = [
                item for item in intent_segments
                if item["start"] <= segment["start"] < item["end"]
                and item["value"] == action
            ]
            category = "merged_same_direction" if covering else "omitted"

        bin_label = _duration_bin(segment["duration"])
        bins[bin_label]["segments"] += 1
        bins[bin_label]["duration_seconds"] += segment["duration"]
        by_category[category]["count"] += 1
        by_category[category]["duration_seconds"] += segment["duration"]
        if recognized_times:
            at_least_once += 1
        if category == "full":
            full_retention += 1
        details.append({
            "action": action,
            "start": round(segment["start"], 6),
            "duration": round(segment["duration"], 6),
            "bin": bin_label,
            "category": category,
            "overlap_ratio": round(overlap_ratio, 4),
            "recognized_at_least_once": bool(recognized_times),
        })

    for value in bins.values():
        value["duration_seconds"] = round(value["duration_seconds"], 4)
    for value in by_category.values():
        value["duration_seconds"] = round(value["duration_seconds"], 4)
    return {
        "fixed_bins": bins,
        "by_category": by_category,
        "at_least_once_count": at_least_once,
        "full_retention_count": full_retention,
        "definition": (
            "Denominator is the complete raw LEFT/RIGHT segment set from the input log. "
            "at_least_once means matching intent appears at any decision inside the segment; "
            "full_retention means time overlap ratio >= 0.999."
        ),
        "details": details,
    }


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

    direction_analysis = _direction_segment_analysis(
        raw_segments, decisions, results, end_time, intent_segments
    )

    sustained_min = 0.50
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
    uncertain_reasons: dict[str, float] = {}
    for index in range(len(decisions) - 1):
        interval = decisions[index + 1]["timestamp"] - decisions[index]["timestamp"]
        if results[index]["selected_intent"] == UNCERTAIN:
            reason = str(results[index]["selection_reason"])
            uncertain_reasons[reason] = uncertain_reasons.get(reason, 0.0) + interval
            uncertain_time += interval
            current_uncertain += interval
            longest_uncertain = max(longest_uncertain, current_uncertain)
        else:
            current_uncertain = 0.0
    uncertain_reasons = {key: round(value, 4) for key, value in uncertain_reasons.items()}

    direction_intent_segments = [
        segment for segment in intent_segments if segment["value"] in (LEFT, RIGHT)
    ]
    uncertain_segments = [
        segment for segment in intent_segments if segment["value"] == UNCERTAIN
    ]
    effective_direction_switches = sum(
        1 for a, b in zip(direction_intent_segments, direction_intent_segments[1:])
        if a["value"] != b["value"]
    )
    split_same_direction = 0
    last_direction: str | None = None
    saw_uncertain = False
    for segment in intent_segments:
        if segment["value"] == UNCERTAIN:
            saw_uncertain = True
        elif segment["value"] in (LEFT, RIGHT):
            if saw_uncertain and last_direction == segment["value"]:
                split_same_direction += 1
            last_direction = segment["value"]
            saw_uncertain = False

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
            "input_timeout_seconds": (config or AggregationConfig()).input_timeout_seconds,
        },
        "metric_definitions": {
            "percentile": "nearest-rank: sorted values, index=round((n-1)*p), zero-based",
            "segment_duration": "state start at first sample; end at next state or evaluation end_time",
            "direction_segment_denominator": "complete raw LEFT/RIGHT segment set from input log",
        },
        "simulation_notice": "Speech-readiness values are simulated estimates, not playback measurements.",
        "information_preservation": {
            "raw_decision_count": len(decisions),
            "raw_action_segment_count": len(raw_segments),
            "raw_action_segment_duration_seconds": _stats(
                [segment["duration"] for segment in raw_segments]
            ),
            "intent_segment_count": len(intent_segments),
            "direction_intent_segment_count": len(direction_intent_segments),
            "direction_intent_segment_duration_seconds": _stats(
                [segment["duration"] for segment in direction_intent_segments]
            ),
            "uncertain_segment_count": len(uncertain_segments),
            "uncertain_segment_duration_seconds": _stats(
                [segment["duration"] for segment in uncertain_segments]
            ),
            "effective_direction_switches": effective_direction_switches,
            "same_direction_segments_split_by_uncertain": split_same_direction,
            "direction_time_seconds": {k: round(v, 3) for k, v in raw_direction_time.items()},
            "direction_time_retention": {
                k: round(v, 4) if v is not None else None for k, v in retention.items()
            },
            "lateral_agreement": round(lateral_agreement, 4)
            if lateral_agreement is not None else None,
            "direction_segment_analysis": direction_analysis,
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
            "uncertain_reason_seconds": uncertain_reasons,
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
    assert result["decision_count"] == 2, result
    assert result["latest_action"] == RIGHT, result
    assert result["action_distribution"][LEFT]["seconds"] == 0.5, result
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

    long_gap_agg = DecisionAggregator("A1", AggregationConfig(window_seconds=0.50))
    long_gap_agg.update(1, 0.0)
    result = long_gap_agg.update(33, 1.0)
    assert result["action_distribution"][STRAIGHT]["seconds"] == 0.5
    assert result["action_distribution"][LEFT]["seconds"] == 0.0
    assert result["latest_action"] == LEFT
    passed.append("interval_longer_than_window")

    boundary_agg = DecisionAggregator("A1", AggregationConfig(window_seconds=0.50))
    boundary_agg.update(1, 0.40)
    boundary_agg.update(33, 0.50)
    result = boundary_agg.update(17, 1.00)
    assert result["decision_count"] == 3
    assert result["latest_action"] == RIGHT
    assert result["action_distribution"][STRAIGHT]["seconds"] == 0.0
    assert result["action_distribution"][LEFT]["seconds"] == 0.5
    passed.append("decision_exactly_at_cutoff")

    timeout_agg = DecisionAggregator("A1", AggregationConfig(
        window_seconds=0.50, input_timeout_seconds=1.00
    ))
    timeout_agg.update(1, 0.0)
    timed_out = timeout_agg.snapshot(2.0)
    assert timed_out["evidence_status"] == "INPUT_TIMEOUT"
    assert timed_out["decision_count"] == 0
    assert len(timeout_agg.window) == 1
    passed.append("input_timeout_separate_from_uncertainty")

    snapshot_agg = DecisionAggregator("A1", AggregationConfig(window_seconds=0.50))
    first = snapshot_agg.update(1, 0.0)
    snapshot_agg.update(33, 0.40)
    before_window = len(snapshot_agg.window)
    before_previous = snapshot_agg.previous_intent
    snapshot_agg.snapshot(1.10)
    assert len(snapshot_agg.window) == before_window
    assert snapshot_agg.previous_intent == before_previous
    assert first["selected_intent"] == UNCERTAIN
    passed.append("snapshot_is_read_only")

    duplicate_agg = DecisionAggregator("A1", cfg)
    duplicate_agg.update(1, 0.30)
    result = duplicate_agg.update(33, 0.30)
    assert result["decision_count"] >= 1
    passed.append("duplicate_timestamp_handled")

    segment_items = [
        {"timestamp": 0.0, "value": STRAIGHT},
        {"timestamp": 0.1, "value": STRAIGHT},
        {"timestamp": 0.4, "value": LEFT},
    ]
    segments = _segments(segment_items, "value", 0.9)
    assert segments[0]["duration"] == 0.4
    assert segments[1]["duration"] == 0.5
    single = _segments([{"timestamp": 0.2, "value": LEFT}], "value", 0.7)
    assert abs(single[0]["duration"] - 0.5) < 1e-9
    passed.append("segment_duration_sample_and_hold")

    assert _duration_bin(0.05) == "0.00-0.10s"
    assert _duration_bin(0.10) == "0.10-0.25s"
    assert _duration_bin(1.5) == ">=1.00s"
    passed.append("fixed_duration_bins")

    return passed


def _feed_a4(aggregator: StatefulDecisionAggregator, masks: list[int],
             start: float = 0.0, step: float = 0.1) -> list[dict]:
    results = []
    for index, mask in enumerate(masks):
        results.append(aggregator.update(mask, start + index * step))
    return results


def run_a4_self_tests() -> list[str]:
    passed: list[str] = []

    initial = StatefulDecisionAggregator()
    snap = initial.snapshot(0.0)
    assert snap["confirmed_state"] == STRAIGHT
    assert snap["evidence_status"] == "INITIALIZING"
    passed.append("a4_initialization")

    straight = StatefulDecisionAggregator()
    result = _feed_a4(straight, [1] * 8)[-1]
    assert result["confirmed_state"] == STRAIGHT
    assert result["transition_reason"] == "state_persisted"
    passed.append("a4_continuous_straight")

    entry = StatefulDecisionAggregator()
    _feed_a4(entry, [1] * 5)
    results = _feed_a4(entry, [33] * 4, start=0.5)
    result = results[-1]
    assert result["confirmed_state"] == LEFT
    assert any(item["transition_reason"] == "state_entry" for item in results)
    assert any(item["state_transition"] == "ENTER_TURN" for item in results)
    passed.append("a4_straight_to_left")

    right_entry = StatefulDecisionAggregator()
    _feed_a4(right_entry, [1] * 5)
    results = _feed_a4(right_entry, [17] * 4, start=0.5)
    result = results[-1]
    assert result["confirmed_state"] == RIGHT
    assert any(item["transition_reason"] == "state_entry" for item in results)
    passed.append("a4_straight_to_right")

    exit_left = StatefulDecisionAggregator()
    _feed_a4(exit_left, [1] * 5)
    _feed_a4(exit_left, [33] * 4, start=0.5)
    results = _feed_a4(exit_left, [1] * 5, start=0.9)
    result = results[-1]
    assert result["confirmed_state"] == STRAIGHT
    assert any(item["transition_reason"] == "exit_to_straight" for item in results)
    passed.append("a4_left_to_straight")

    exit_right = StatefulDecisionAggregator()
    _feed_a4(exit_right, [1] * 5)
    _feed_a4(exit_right, [17] * 4, start=0.5)
    results = _feed_a4(exit_right, [1] * 5, start=0.9)
    result = results[-1]
    assert result["confirmed_state"] == STRAIGHT
    assert any(item["transition_reason"] == "exit_to_straight" for item in results)
    passed.append("a4_right_to_straight")

    reverse = StatefulDecisionAggregator()
    _feed_a4(reverse, [1] * 5)
    _feed_a4(reverse, [33] * 4, start=0.5)
    results = _feed_a4(reverse, [17] * 3, start=0.9)
    result = results[-1]
    assert result["confirmed_state"] == RIGHT
    assert any(item["transition_reason"] == "explicit_direction_reversal" for item in results)
    passed.append("a4_left_to_right")

    reverse_back = StatefulDecisionAggregator()
    _feed_a4(reverse_back, [1] * 5)
    _feed_a4(reverse_back, [17] * 4, start=0.5)
    results = _feed_a4(reverse_back, [33] * 3, start=0.9)
    result = results[-1]
    assert result["confirmed_state"] == LEFT
    assert any(item["transition_reason"] == "explicit_direction_reversal" for item in results)
    passed.append("a4_right_to_left")

    single_reverse = StatefulDecisionAggregator()
    _feed_a4(single_reverse, [1] * 5)
    _feed_a4(single_reverse, [33] * 4, start=0.5)
    result = single_reverse.update(17, 0.9)
    assert result["confirmed_state"] == LEFT
    assert result["transition_reason"] != "explicit_direction_reversal"
    passed.append("a4_single_reverse_not_confirmed")

    intermittent_cfg = A4Config(entry_threshold=0.45)
    intermittent = StatefulDecisionAggregator(intermittent_cfg)
    result = _feed_a4(intermittent, [33, 1, 33, 1, 33])[-1]
    assert result["confirmed_state"] == LEFT
    passed.append("a4_intermittent_entry")

    short_straight = StatefulDecisionAggregator()
    _feed_a4(short_straight, [1] * 5)
    _feed_a4(short_straight, [33] * 4, start=0.5)
    result = short_straight.update(1, 0.9)
    assert result["confirmed_state"] == LEFT
    passed.append("a4_short_straight_does_not_exit")

    uncertain = StatefulDecisionAggregator()
    _feed_a4(uncertain, [1] * 5)
    _feed_a4(uncertain, [33] * 4, start=0.5)
    results = _feed_a4(uncertain, [999] * 20, start=0.9)
    result = results[-1]
    assert result["confirmed_state"] == UNCERTAIN
    assert any(item["transition_reason"] == "uncertainty_timeout" for item in results)
    passed.append("a4_uncertainty_timeout")

    recover = StatefulDecisionAggregator()
    _feed_a4(recover, [1] * 5)
    _feed_a4(recover, [33] * 4, start=0.5)
    _feed_a4(recover, [999] * 20, start=0.9)
    result = _feed_a4(recover, [1] * 5, start=3.0)[-1]
    assert result["confirmed_state"] == STRAIGHT
    assert result["transition_reason"] in ("recover_to_straight", "state_persisted")
    passed.append("a4_recover_from_uncertain")

    timeout = StatefulDecisionAggregator()
    timeout.update(1, 0.0)
    snap = timeout.snapshot(1.5)
    assert snap["evidence_status"] == "INPUT_TIMEOUT"
    result = timeout.update(33, 1.5)
    assert result["confirmed_state"] == UNCERTAIN
    assert result["transition_reason"] == "input_timeout"
    passed.append("a4_input_timeout")

    snapshot_state = StatefulDecisionAggregator()
    _feed_a4(snapshot_state, [1] * 5)
    before_state = snapshot_state.confirmed_state
    before_timer = snapshot_state.uncertainty_started_at
    before_window = len(snapshot_state.window)
    snapshot_state.snapshot(2.0)
    assert snapshot_state.confirmed_state == before_state
    assert snapshot_state.uncertainty_started_at == before_timer
    assert len(snapshot_state.window) == before_window
    passed.append("a4_snapshot_read_only")

    same_a = StatefulDecisionAggregator(initial_state=STRAIGHT)
    same_b = StatefulDecisionAggregator(initial_state=LEFT)
    results_a = _feed_a4(same_a, [1] * 5)
    results_b = _feed_a4(same_b, [1] * 5)
    result_a = results_a[-1]
    result_b = results_b[-1]
    assert result_a["confirmed_state"] == STRAIGHT
    assert result_b["confirmed_state"] == STRAIGHT
    reasons_a = {item["transition_reason"] for item in results_a}
    reasons_b = {item["transition_reason"] for item in results_b}
    assert reasons_a != reasons_b
    passed.append("a4_state_dependent_decision")

    irregular = StatefulDecisionAggregator()
    irregular.update(1, 0.0)
    irregular.update(33, 0.05)
    result = irregular.update(17, 0.40)
    assert result["confirmed_state"] in INTENTS
    assert result["window_statistics"]["current_action_streak_seconds"] >= 0
    passed.append("a4_irregular_intervals")

    boundary = StatefulDecisionAggregator()
    boundary.update(1, 0.0)
    boundary.update(1, 0.30)
    result = boundary.update(33, 0.30)
    assert result["confirmed_state"] in INTENTS
    passed.append("a4_duplicate_timestamp")

    ordered = StatefulDecisionAggregator()
    ordered.update(1, 1.0)
    try:
        ordered.update(33, 0.9)
    except ValueError:
        passed.append("a4_out_of_order_rejected")
    else:
        raise AssertionError("A4 accepted out-of-order timestamp")

    future = StatefulDecisionAggregator()
    first = future.update(1, 0.2)
    first_snapshot = dict(first)
    future.update(33, 0.3)
    assert first_snapshot["confirmed_state"] == STRAIGHT
    assert first["confirmed_state"] == STRAIGHT
    passed.append("a4_no_future_decision_use")

    return passed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--a4-self-test", action="store_true")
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
    parser.add_argument("--input-timeout", type=float, default=1.00)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.self_test:
        passed = run_self_tests()
        print("SELF_TEST_PASS " + " ".join(passed))
        return 0
    if args.a4_self_test:
        passed = run_a4_self_tests()
        print("A4_SELF_TEST_PASS " + " ".join(passed))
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
            input_timeout_seconds=args.input_timeout,
        )
        report = evaluate_log(args.evaluate_log, args.algorithm, config)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
