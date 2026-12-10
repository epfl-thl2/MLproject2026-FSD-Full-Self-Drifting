"""Real-time two-state policy selector for the dual-policy prototype.

These rules are deliberately independent of the frozen anomaly-reporting rules
(``stage6_peach_closed_loop_analysis.py``) and of ``RecoveryTracker`` in
``src/evaluation.py``.  They are real-time control rules, frozen in
``stage6/evaluation/cases/dual_policy_config_v1.json``.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable

POLICY_RACING = "racing"
POLICY_RECOVERY = "recovery"

PRESTART_SENTINEL_LAP = 2005
CP_PER_PROGRESS_UNIT = 4
PROGRESS_UNITS_PER_LAP = 8

REASON_INITIAL = "initial"
REASON_E1 = "E1_off_course"
REASON_E2 = "E2_wrong_way"
REASON_E3 = "E3_low_speed"
REASON_E4 = "E4_no_progress"
REASON_EXIT = "exit_stable"
REASON_STALLED = "recovery_stalled"

TELEMETRY_KEYS = (
    "speed", "lap", "cp", "place", "time",
    "isGoingBackwards", "race_state", "terrainType", "frame",
)


def normalised_progress(state: dict[str, Any]) -> int | None:
    """Checkpoint progress with the prestart sentinel mapped to lap 0.

    One unit is four checkpoints.  A missing/non-integer lap or checkpoint means
    progress cannot be trusted and must not drive either entry or exit rules.
    """
    lap = state.get("lap")
    cp = state.get("cp")
    if not isinstance(lap, int) or isinstance(lap, bool):
        return None
    if not isinstance(cp, int) or isinstance(cp, bool):
        return None
    if lap == PRESTART_SENTINEL_LAP or lap < 0 or lap > 3:
        lap = 0
    return lap * PROGRESS_UNITS_PER_LAP + max(0, cp) // CP_PER_PROGRESS_UNIT


def _as_int_tuple(value: Any, name: str) -> tuple[int, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Iterable):
        raise ValueError(f"{name} must be an iterable of integers")
    result = tuple(int(item) for item in value)
    if not result:
        raise ValueError(f"{name} must not be empty")
    return result


def _as_positive_int(value: Any, name: str) -> int:
    result = int(value)
    if result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


@dataclass(frozen=True)
class PolicySelectorConfig:
    """Frozen v1 real-time thresholds; loaded from the v1 JSON config."""

    off_course_terrain: tuple[int, ...] = (3, 4)
    drivable_terrain: tuple[int, ...] = (0, 1, 2)
    wrong_way_values: tuple[int, ...] = (16, 24)
    forward_values: tuple[int, ...] = (0, 8)

    e1_consecutive_decisions: int = 3
    e2_consecutive_decisions: int = 2
    e3_speed_threshold: int = 100
    e3_consecutive_decisions: int = 6
    e4_speed_threshold: int = 300
    e4_consecutive_decisions: int = 90

    start_grace_frames: int = 180
    exit_consecutive_decisions: int = 12
    exit_min_speed: int = 100
    min_dwell_decisions: int = 8
    progress_gain_units: int = 1
    max_rollback_units: int = 2
    stalled_decisions: int = 120

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PolicySelectorConfig":
        values = dict(payload)
        for name in (
            "off_course_terrain", "drivable_terrain",
            "wrong_way_values", "forward_values",
        ):
            if name in values:
                values[name] = _as_int_tuple(values[name], name)
        for name in (
            "e1_consecutive_decisions", "e2_consecutive_decisions",
            "e3_speed_threshold", "e3_consecutive_decisions",
            "e4_speed_threshold", "e4_consecutive_decisions",
            "start_grace_frames", "exit_consecutive_decisions",
            "exit_min_speed", "min_dwell_decisions", "progress_gain_units",
            "max_rollback_units", "stalled_decisions",
        ):
            if name in values:
                values[name] = _as_positive_int(values[name], name)
        config = cls(**values)
        overlap = set(config.off_course_terrain) & set(config.drivable_terrain)
        if overlap:
            raise ValueError(f"terrain rules overlap: {sorted(overlap)}")
        overlap = set(config.wrong_way_values) & set(config.forward_values)
        if overlap:
            raise ValueError(f"direction rules overlap: {sorted(overlap)}")
        if config.stalled_decisions <= config.min_dwell_decisions:
            raise ValueError("stalled_decisions must exceed min_dwell_decisions")
        return config

    def to_dict(self) -> dict[str, Any]:
        return {
            "off_course_terrain": list(self.off_course_terrain),
            "drivable_terrain": list(self.drivable_terrain),
            "wrong_way_values": list(self.wrong_way_values),
            "forward_values": list(self.forward_values),
            "e1_consecutive_decisions": self.e1_consecutive_decisions,
            "e2_consecutive_decisions": self.e2_consecutive_decisions,
            "e3_speed_threshold": self.e3_speed_threshold,
            "e3_consecutive_decisions": self.e3_consecutive_decisions,
            "e4_speed_threshold": self.e4_speed_threshold,
            "e4_consecutive_decisions": self.e4_consecutive_decisions,
            "start_grace_frames": self.start_grace_frames,
            "exit_consecutive_decisions": self.exit_consecutive_decisions,
            "exit_min_speed": self.exit_min_speed,
            "min_dwell_decisions": self.min_dwell_decisions,
            "progress_gain_units": self.progress_gain_units,
            "max_rollback_units": self.max_rollback_units,
            "stalled_decisions": self.stalled_decisions,
        }


def _telemetry(state: dict[str, Any]) -> dict[str, Any]:
    row: dict[str, Any] = {}
    for key in TELEMETRY_KEYS:
        row[key] = state.get(key)
    return row


@dataclass
class PolicySelector:
    """Stateful, per-decision selector.  One call yields one policy choice."""

    config: PolicySelectorConfig
    start_frame: int
    active_policy: str = POLICY_RACING
    reason: str = REASON_INITIAL

    decisions: int = 0
    racing_decisions: int = 0
    recovery_decisions: int = 0
    racing_frames: int = 0
    recovery_frames: int = 0
    switches: int = 0
    stalled_events: int = 0
    switch_reasons: Counter[str] = field(default_factory=Counter)

    _e1: int = 0
    _e2: int = 0
    _e3: int = 0
    _e4: int = 0
    _e4_best: int | None = None
    _exit_streak: int = 0
    _dwell: int = 0
    _entry_progress: int | None = None
    _min_progress: int | None = None
    _stalled_emitted: bool = False
    _last_frame: int | None = None

    @staticmethod
    def _speed(state: dict[str, Any]) -> float | None:
        value = state.get("speed")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
        return None

    def _event(self, event_type: str, reason: str, from_policy: str,
               to_policy: str, state: dict[str, Any], progress: int | None,
               consecutive: int, dwell: int) -> dict[str, Any]:
        return {
            "type": event_type,
            "frame": int(state.get("frame", -1)),
            "game_time_raw": state.get("time"),
            "from_policy": from_policy,
            "to_policy": to_policy,
            "reason": reason,
            "state": _telemetry(state),
            "normalized_progress": progress,
            "consecutive_decisions": int(consecutive),
            "dwell_decisions": int(dwell),
        }

    def _enter_recovery(self, reason: str, consecutive: int,
                        state: dict[str, Any], progress: int | None,
                        events: list[dict[str, Any]]) -> None:
        events.append(self._event(
            "policy_switch", reason, POLICY_RACING, POLICY_RECOVERY,
            state, progress, consecutive, 0,
        ))
        self.active_policy = POLICY_RECOVERY
        self.reason = reason
        self.switches += 1
        self.switch_reasons[reason] += 1
        self._entry_progress = progress
        self._min_progress = progress
        self._e4_best = progress
        self._e1 = self._e2 = self._e3 = self._e4 = 0
        self._exit_streak = 0
        self._dwell = 0
        self._stalled_emitted = False

    def _enter_racing(self, state: dict[str, Any], progress: int | None,
                      events: list[dict[str, Any]]) -> None:
        events.append(self._event(
            "policy_switch", REASON_EXIT, POLICY_RECOVERY, POLICY_RACING,
            state, progress, self.config.exit_consecutive_decisions, self._dwell,
        ))
        self.active_policy = POLICY_RACING
        self.reason = REASON_EXIT
        self.switches += 1
        self.switch_reasons[REASON_EXIT] += 1
        self._entry_progress = None
        self._min_progress = None
        self._e4_best = progress
        self._e1 = self._e2 = self._e3 = self._e4 = 0
        self._exit_streak = 0
        self._dwell = 0
        self._stalled_emitted = False

    def choose(self, state: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
        """Choose the policy for the current decision; return (policy, events).

        ``events`` contains zero or one ``policy_switch`` and may additionally
        contain one ``recovery_stalled`` diagnostic.  The selector never emits
        key/control events; the caller executes exactly one chosen model.
        """
        frame = int(state.get("frame", -1))
        progress = normalised_progress(state)
        speed = self._speed(state)
        terrain = state.get("terrainType")
        backwards = state.get("isGoingBackwards")
        events: list[dict[str, Any]] = []

        delta_frames = 0 if self._last_frame is None else max(0, frame - self._last_frame)
        self._last_frame = frame
        self.decisions += 1

        grace = frame - self.start_frame < self.config.start_grace_frames

        if self.active_policy == POLICY_RACING:
            self._e1 = self._e1 + 1 if terrain in self.config.off_course_terrain else 0
            self._e2 = self._e2 + 1 if backwards in self.config.wrong_way_values else 0
            if (not grace and speed is not None
                    and speed < self.config.e3_speed_threshold):
                self._e3 += 1
            else:
                self._e3 = 0
            if progress is not None:
                stalled_speed = (
                    not grace and speed is not None
                    and speed < self.config.e4_speed_threshold
                )
                if self._e4_best is None:
                    self._e4_best = progress
                    self._e4 = 1 if stalled_speed else 0
                elif progress > self._e4_best:
                    self._e4_best = progress
                    self._e4 = 0
                elif stalled_speed:
                    self._e4 += 1
                else:
                    self._e4 = 0

            trigger: tuple[str, int] | None = None
            if self._e1 >= self.config.e1_consecutive_decisions:
                trigger = (REASON_E1, self._e1)
            elif self._e2 >= self.config.e2_consecutive_decisions:
                trigger = (REASON_E2, self._e2)
            elif self._e3 >= self.config.e3_consecutive_decisions:
                trigger = (REASON_E3, self._e3)
            elif self._e4 >= self.config.e4_consecutive_decisions:
                trigger = (REASON_E4, self._e4)
            if trigger is not None:
                self._enter_recovery(trigger[0], trigger[1], state, progress, events)
        else:
            self._dwell += 1
            if progress is not None:
                if self._min_progress is None or progress < self._min_progress:
                    self._min_progress = progress
            gain_ok = (
                progress is not None
                and self._min_progress is not None
                and progress - self._min_progress >= self.config.progress_gain_units
            )
            rollback_ok = (
                self._entry_progress is None
                or (
                    progress is not None
                    and progress >= self._entry_progress - self.config.max_rollback_units
                )
            )
            stable = (
                terrain in self.config.drivable_terrain
                and backwards in self.config.forward_values
                and speed is not None
                and speed >= self.config.exit_min_speed
                and self._dwell >= self.config.min_dwell_decisions
                and gain_ok
                and rollback_ok
            )
            self._exit_streak = self._exit_streak + 1 if stable else 0
            if self._exit_streak >= self.config.exit_consecutive_decisions:
                self._enter_racing(state, progress, events)
            elif (self._dwell >= self.config.stalled_decisions
                  and not gain_ok and not self._stalled_emitted):
                self._stalled_emitted = True
                self.stalled_events += 1
                events.append(self._event(
                    "recovery_stalled", REASON_STALLED,
                    POLICY_RECOVERY, POLICY_RECOVERY,
                    state, progress, self._exit_streak, self._dwell,
                ))

        if self.active_policy == POLICY_RACING:
            self.racing_decisions += 1
            self.racing_frames += delta_frames
        else:
            self.recovery_decisions += 1
            self.recovery_frames += delta_frames
        return self.active_policy, events

    def summary(self, fps: float) -> dict[str, Any]:
        frames = self.racing_frames + self.recovery_frames
        return {
            "enabled": True,
            "initial_policy": POLICY_RACING,
            "final_policy": self.active_policy,
            "final_reason": self.reason,
            "switches": self.switches,
            "switch_reasons": dict(self.switch_reasons),
            "racing_decisions": self.racing_decisions,
            "recovery_decisions": self.recovery_decisions,
            "racing_seconds": self.racing_frames / float(fps),
            "recovery_seconds": self.recovery_frames / float(fps),
            "stalled_events": self.stalled_events,
            "selector_frames": frames,
            "frames_per_decision": frames / self.decisions if self.decisions else None,
        }
