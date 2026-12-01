"""Pure baseline-evaluation state machines and report generation.

This module intentionally has no torch or mGBA dependency.  The live runner
feeds telemetry into these classes; unit tests can therefore validate finish,
perturbation and recovery semantics without an emulator.
"""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_ready(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, dict):
        return {str(key): json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_ready(item) for item in value]
    return value


def write_json(path: str | Path, payload: Any) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(json_ready(payload), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(path)
    return path


@dataclass(frozen=True)
class FinishConfig:
    total_laps: int = 3
    official_race_states: tuple[int, ...] = (4,)
    settlement_timeout_frames: int = 600
    rule_status: str = "pending_calibration"


@dataclass
class FinishTracker:
    config: FinishConfig = field(default_factory=FinishConfig)
    crossing: dict[str, Any] | None = None
    official: dict[str, Any] | None = None
    timed_out: dict[str, Any] | None = None

    def update(self, state: dict[str, Any]) -> list[dict[str, Any]]:
        frame = int(state.get("frame", -1))
        lap = state.get("lap")
        events: list[dict[str, Any]] = []
        if (
            self.crossing is None
            and isinstance(lap, int)
            and lap == self.config.total_laps
        ):
            self.crossing = self._result("lap3_crossing", state)
            events.append(dict(self.crossing))

        race_state = state.get("race_state")
        if (
            self.crossing is not None
            and self.official is None
            and self.timed_out is None
            and isinstance(race_state, int)
            and race_state in self.config.official_race_states
        ):
            self.official = self._result("official_finish_candidate", state)
            self.official["rule_status"] = self.config.rule_status
            events.append(dict(self.official))

        if (
            self.crossing is not None
            and self.official is None
            and self.timed_out is None
            and frame - int(self.crossing["frame"])
            >= self.config.settlement_timeout_frames
        ):
            self.timed_out = self._result("settlement_timeout", state)
            events.append(dict(self.timed_out))
        return events

    @staticmethod
    def _result(event_type: str, state: dict[str, Any]) -> dict[str, Any]:
        place = state.get("place")
        return {
            "type": event_type,
            "frame": int(state.get("frame", -1)),
            "lap": state.get("lap"),
            "cp": state.get("cp"),
            "place_raw": place,
            "place_display_candidate": (
                int(place) + 1 if isinstance(place, int) else None
            ),
            "game_time_raw": state.get("time"),
            "race_state": state.get("race_state"),
        }

    @property
    def done(self) -> bool:
        return self.official is not None or self.timed_out is not None


@dataclass(frozen=True)
class PerturbationCase:
    case_id: str
    action_mask: int
    duration_frames: int
    trigger_after_frames: int
    recovery_window_frames: int = 180
    stable_frames: int = 30
    gate_deadline_frames: int = 600
    drivable_terrain: tuple[int, ...] | None = None
    description: str = ""
    split: str = "baseline"
    state_path: str | None = None

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PerturbationCase":
        values = dict(payload)
        terrain = values.get("drivable_terrain")
        values["drivable_terrain"] = (
            None if terrain is None else tuple(int(value) for value in terrain)
        )
        case = cls(**values)
        if not case.case_id:
            raise ValueError("case_id must not be empty")
        if case.duration_frames < 1 or case.trigger_after_frames < 0:
            raise ValueError("duration_frames must be positive and trigger non-negative")
        return case


@dataclass(frozen=True)
class EvaluationEpisode:
    """One deterministic episode in a baseline batch."""

    episode_id: str
    case: PerturbationCase | None
    repeat_index: int
    state_path: str | None = None
    condition_id: str | None = None


def build_episode_plan(cases: list[PerturbationCase], repeats: int = 1,
                       include_normal: bool = True) -> list[EvaluationEpisode]:
    """Return a stable normal-then-perturbation execution plan."""
    if repeats < 1:
        raise ValueError("repeats must be positive")
    plan: list[EvaluationEpisode] = []
    for repeat_index in range(1, repeats + 1):
        suffix = f"repeat_{repeat_index:02d}"
        if include_normal:
            plan.append(EvaluationEpisode(
                episode_id=f"normal_{suffix}", case=None,
                repeat_index=repeat_index,
            ))
        for case in cases:
            plan.append(EvaluationEpisode(
                episode_id=f"{case.case_id}_{suffix}", case=case,
                repeat_index=repeat_index,
            ))
    return plan


def load_state_conditions(path: str | Path) -> list[dict[str, Any]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = payload.get("conditions", [])
    if not rows:
        raise ValueError("State manifest has no conditions")
    ids = [row.get("condition_id") for row in rows]
    if any(not value for value in ids) or len(ids) != len(set(ids)):
        raise ValueError("State conditions require unique non-empty IDs")
    return rows


def build_state_episode_plan(conditions: list[dict[str, Any]]) -> list[EvaluationEpisode]:
    return [
        EvaluationEpisode(
            episode_id=f"normal_{row['condition_id']}", case=None,
            repeat_index=1, state_path=row["state_path"],
            condition_id=row["condition_id"],
        )
        for row in conditions
    ]


@dataclass
class PerturbationScheduler:
    case: PerturbationCase
    start_frame: int
    perturbation_start_frame: int | None = None
    control_return_frame: int | None = None

    @property
    def trigger_frame(self) -> int:
        return self.start_frame + self.case.trigger_after_frames

    def choose(self, frame: int, student_mask: int,
               normal_step_frames: int) -> tuple[str, int, int, list[dict[str, Any]]]:
        frame = int(frame)
        events: list[dict[str, Any]] = []
        if frame < self.trigger_frame:
            frames = min(normal_step_frames, self.trigger_frame - frame)
            return "model", int(student_mask), frames, events
        if self.perturbation_start_frame is None:
            self.perturbation_start_frame = frame
            events.append({
                "type": "perturbation_start",
                "case_id": self.case.case_id,
                "frame": frame,
                "requested_mask": self.case.action_mask,
                "requested_duration_frames": self.case.duration_frames,
            })
        perturbation_end = (
            self.perturbation_start_frame + self.case.duration_frames
        )
        if frame < perturbation_end:
            frames = min(normal_step_frames, perturbation_end - frame)
            return (
                "perturbation", self.case.action_mask, frames, events
            )
        if self.control_return_frame is None:
            self.control_return_frame = perturbation_end
            events.append({
                "type": "control_return",
                "case_id": self.case.case_id,
                "frame": perturbation_end,
                "observed_frame": frame,
                "actual_duration_frames": self.case.duration_frames,
            })
        return "model", int(student_mask), normal_step_frames, events


@dataclass
class RecoveryTracker:
    case: PerturbationCase
    release_frame: int
    release_lap: int | None
    release_cp: int | None
    stable_accumulated_frames: int = 0
    stable_frame: int | None = None
    gate_frame: int | None = None
    recovered_frame: int | None = None
    timeout_frame: int | None = None

    def update(self, state: dict[str, Any], elapsed_frames: int,
               official_finish: bool = False) -> list[dict[str, Any]]:
        frame = int(state.get("frame", -1))
        events: list[dict[str, Any]] = []
        if self.done:
            return events

        if self.case.drivable_terrain is not None and self.stable_frame is None:
            terrain_ok = state.get("terrainType") in self.case.drivable_terrain
            backwards = state.get("isGoingBackwards")
            forward = isinstance(backwards, int) and backwards <= 15
            if terrain_ok and forward:
                self.stable_accumulated_frames += max(0, int(elapsed_frames))
                if self.stable_accumulated_frames >= self.case.stable_frames:
                    self.stable_frame = frame
                    events.append({"type": "stable_recovery", "frame": frame})
            else:
                self.stable_accumulated_frames = 0

        if self.gate_frame is None and (
            official_finish or self._passed_next_gate(state)
        ):
            self.gate_frame = frame
            events.append({"type": "post_release_gate", "frame": frame})

        if self.stable_frame is not None and self.gate_frame is not None:
            self.recovered_frame = max(self.stable_frame, self.gate_frame)
            events.append({
                "type": "recovery_success",
                "frame": self.recovered_frame,
                "recovery_frames": self.recovered_frame - self.release_frame,
            })
        elif (
            self.stable_frame is None
            and frame - self.release_frame >= self.case.recovery_window_frames
        ) or (
            self.stable_frame is not None
            and self.gate_frame is None
            and frame - self.release_frame >= self.case.gate_deadline_frames
        ):
            self.timeout_frame = frame
            events.append({
                "type": "recovery_timeout",
                "frame": frame,
                "reason": (
                    "terrain_calibration_missing"
                    if self.case.drivable_terrain is None
                    else (
                        "stability_window_exceeded"
                        if self.stable_frame is None
                        else "gate_deadline_exceeded"
                    )
                ),
            })
        return events

    def _passed_next_gate(self, state: dict[str, Any]) -> bool:
        lap, cp = state.get("lap"), state.get("cp")
        if not isinstance(lap, int) or not isinstance(cp, int):
            return False
        if self.release_lap is None or self.release_cp is None:
            return False
        if lap > self.release_lap:
            return True
        return lap == self.release_lap and cp != self.release_cp

    @property
    def done(self) -> bool:
        return self.recovered_frame is not None or self.timeout_frame is not None

    def result(self) -> dict[str, Any]:
        if self.case.drivable_terrain is None:
            status = "pending_calibration"
        elif self.recovered_frame is not None:
            status = "success"
        elif self.timeout_frame is not None:
            status = "failed"
        else:
            status = "incomplete"
        return {
            "status": status,
            "release_frame": self.release_frame,
            "stable_frame": self.stable_frame,
            "gate_frame": self.gate_frame,
            "recovered_frame": self.recovered_frame,
            "timeout_frame": self.timeout_frame,
            "recovery_frames": (
                None if self.recovered_frame is None
                else self.recovered_frame - self.release_frame
            ),
        }


def load_cases(path: str | Path) -> list[PerturbationCase]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = payload.get("cases", payload) if isinstance(payload, dict) else payload
    cases = [PerturbationCase.from_dict(row) for row in rows]
    ids = [case.case_id for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate perturbation case_id")
    return cases


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(fraction * len(ordered)) - 1)
    return float(ordered[index])


def apply_calibration(summary: dict[str, Any],
                      calibration: dict[str, Any]) -> dict[str, Any]:
    """Enrich an immutable historical summary with current verified rules."""
    row = dict(summary)
    if not row.get("official_finish"):
        return row
    crossing = row.get("lap3_crossing") or {}
    raw_time = row.get("official_game_time_raw")
    if raw_time is None:
        raw_time = crossing.get("game_time_raw")
    seconds_per_unit = float(calibration["game_time"]["seconds_per_raw_unit"])
    row["official_rule_status"] = calibration["official_finish"]["status"]
    row["official_game_time_raw"] = raw_time
    row["official_game_time_seconds"] = (
        None if raw_time is None else float(raw_time) * seconds_per_unit
    )
    row["game_time_unit"] = calibration["game_time"]["unit"]
    return row


def build_report(summaries: Iterable[dict[str, Any]], fps: float) -> dict[str, Any]:
    runs = list(summaries)
    attempts = len(runs)
    normal_runs = [row for row in runs if not row.get("case_id")]
    perturbation_runs = [row for row in runs if row.get("case_id")]
    normal_attempts = len(normal_runs)
    crossings = [row for row in normal_runs if row.get("lap3_crossing")]
    official = [row for row in normal_runs if row.get("official_finish")]
    perturbation_official = [
        row for row in perturbation_runs if row.get("official_finish")
    ]
    recovery_rows = [
        row["recovery"] for row in runs
        if isinstance(row.get("recovery"), dict)
    ]
    scoreable = [row for row in recovery_rows if row.get("status") != "pending_calibration"]
    successes = [row for row in scoreable if row.get("status") == "success"]
    recovery_frames = [
        float(row["recovery_frames"]) for row in successes
        if row.get("recovery_frames") is not None
    ]
    places = [row["official_finish"].get("place_display_candidate") for row in official]
    places = [int(value) for value in places if isinstance(value, int)]
    return {
        "schema": "baseline_evaluation_report_v1",
        "attempts": attempts,
        "normal_attempts": normal_attempts,
        "perturbation_attempts": len(perturbation_runs),
        "lap3_crossings": len(crossings),
        "lap3_crossing_rate": (
            len(crossings) / normal_attempts if normal_attempts else None
        ),
        "official_finish_candidates": len(official),
        "official_finish_rate": (
            len(official) / normal_attempts if normal_attempts else None
        ),
        "perturbation_official_finishes": len(perturbation_official),
        "perturbation_official_finish_rate": (
            len(perturbation_official) / len(perturbation_runs)
            if perturbation_runs else None
        ),
        "official_rule_status": (
            official[0].get("official_rule_status", "pending_calibration")
            if official else "pending_calibration"
        ),
        "place_display_candidates": places,
        "top4_candidate_rate_all_attempts": (
            sum(place <= 4 for place in places) / normal_attempts
            if normal_attempts else None
        ),
        "game_times_raw": [row.get("official_game_time_raw") for row in official],
        "game_times_seconds": [
            row.get("official_game_time_seconds") for row in official
        ],
        "game_time_unit": (
            official[0].get("game_time_unit", "pending_calibration")
            if official else "pending_calibration"
        ),
        "recovery": {
            "attempts": len(recovery_rows),
            "scoreable_attempts": len(scoreable),
            "pending_calibration": len(recovery_rows) - len(scoreable),
            "successes": len(successes),
            "rate": len(successes) / len(scoreable) if scoreable else None,
            "median_frames": (
                statistics.median(recovery_frames) if recovery_frames else None
            ),
            "p90_frames": percentile(recovery_frames, 0.9),
            "median_seconds": (
                statistics.median(recovery_frames) / fps
                if recovery_frames else None
            ),
            "p90_seconds": (
                percentile(recovery_frames, 0.9) / fps
                if recovery_frames else None
            ),
        },
    }


def markdown_report(report: dict[str, Any]) -> str:
    recovery = report["recovery"]
    def pct(value):
        return "待校准/无样本" if value is None else f"{100 * value:.1f}%"
    return "\n".join([
        "# Baseline Evaluation Report",
        "",
        f"- 尝试数：{report['attempts']}",
        f"- 正常驾驶局：{report['normal_attempts']}",
        f"- 扰动局：{report['perturbation_attempts']}",
        f"- 第三圈冲线率：{pct(report['lap3_crossing_rate'])}",
        f"- 正式结算候选率：{pct(report['official_finish_rate'])}",
        f"- 正式结束规则：{report['official_rule_status']}",
        f"- 扰动案例：{recovery['attempts']}",
        f"- 可计分扰动：{recovery['scoreable_attempts']}",
        f"- 恢复率：{pct(recovery['rate'])}",
        f"- 恢复耗时中位数（帧）：{recovery['median_frames']}",
        f"- 恢复耗时 P90（帧）：{recovery['p90_frames']}",
        f"- 游戏计时单位：{report['game_time_unit']}",
        f"- 正式游戏用时（秒）：{report['game_times_seconds']}",
        "",
    ])
