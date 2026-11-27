"""Time Trial reward components and episode bookkeeping.

Inspired by Reference/script_time_trial.lua and new-progress rewards in
https://github.com/dgriff777/SuperMarioRL/blob/main/environment.py
Unlike Reference, time penalties use frame differences, not time % 50 == 0.
All game-specific flags remain provisional until manually checked in test2.py.
"""

import math

import config
from observation import checkpoint_span, race_progress


def progress_reward(progress, best_progress):
    """Reward only previously unreached progress, not crossing back and forth."""
    if progress is None or best_progress is None:
        return 0.0
    return config.REWARD_WEIGHTS["progress"] * max(0, progress - best_progress)


def backtrack_penalty(previous_progress, current_progress):
    """Penalize only the checkpoint progress lost at this transition."""
    if previous_progress is None or current_progress is None:
        return 0.0
    return config.REWARD_WEIGHTS["backtrack"] * max(
        0, previous_progress - current_progress
    )


def lap_reward(lap, best_lap):
    """Reward each newly completed lap with a progressively larger bonus."""
    if not 0 <= lap <= config.TOTAL_LAPS:
        return 0.0
    return sum(
        config.REWARD_WEIGHTS["lap"] + config.LAP_REWARD_INCREMENT * completed
        for completed in range(max(0, best_lap) + 1, lap + 1)
    )


def coin_reward(previous, current):
    """Reward only positive coin increases to avoid double-penalising hits."""
    increase = max(0, current.get("coins", 0) - previous.get("coins", 0))
    return config.REWARD_WEIGHTS["coin"] * increase


def finish_reward(finished):
    return config.REWARD_WEIGHTS["finish"] if finished else 0.0


def timer_crossed(previous_time, current_time, interval):
    """Return whether a game timer crossed a periodic reward boundary."""
    return (
        current_time > previous_time
        and current_time // interval != previous_time // interval
    )


def reference_checkpoint_value(state):
    """Reproduce the checkpoint scale used by the Reference Lua scripts."""
    span = checkpoint_span(state)
    if span is None or span <= 0:
        return 0.0
    return float(math.floor(
        config.REFERENCE_REWARD["checkpoint_numerator"]
        / ((span / 4.0) * 3.0)
    ))


def reference_checkpoint_reward(state, progress, best_progress):
    if progress is None:
        return 0.0
    if best_progress is not None and progress <= best_progress:
        return 0.0
    value = reference_checkpoint_value(state)
    if state["race_state"] == 115:
        return value
    return value * max(0.0, 1.4 - state["place"] / 10.0)


def reference_wall_event(previous, current):
    """Match Reference's conditional wall-hit event."""
    return (
        previous["hit"] != 1
        and current["hit"] == 1
        and current["boosting"] == 0
        and decode_signed_speed(current["speed"]) < config.REFERENCE_REWARD[
            "wall_speed_max"
        ]
    )


def wall_penalty(previous, current):
    """Penalize every rising collision edge, regardless of speed or boost."""
    hit = previous["hit"] != 1 and current["hit"] == 1
    return config.REWARD_WEIGHTS["wall"] if hit else 0.0


def is_safe_terrain(state):
    if state["boosting"] == 80 and decode_signed_speed(state["speed"]) > 700:
        return True
    safe = config.SAFE_TERRAINS + config.EXTRA_SAFE_TERRAINS.get(state["courseType"], ())
    return state["terrainType"] in safe


def terrain_penalty(state, seconds):
    return 0.0 if is_safe_terrain(state) else config.REWARD_WEIGHTS["terrain"] * seconds


def backwards_penalty(state, seconds):
    """Penalize wrong-way flag or negative signed speed."""
    return (
        config.REWARD_WEIGHTS["backwards"] * seconds
        if not is_direction_forward(state) else 0.0
    )


def time_penalty(seconds):
    return config.REWARD_WEIGHTS["time"] * seconds


def speed_reward(state, seconds):
    """Reward high speed only for heading flag 8; penalize all other speeds."""
    signed_speed = decode_signed_speed(state["speed"])
    normalized = min(2.0, abs(signed_speed) / config.SPEED_SCALE)
    good_heading = (
        state["isGoingBackwards"] == config.SPEED_REWARD_HEADING
        and signed_speed >= config.SPEED_REWARD_MIN
    )
    if good_heading:
        return config.REWARD_WEIGHTS["speed"] * normalized * seconds
    return -config.SPEED_NON_HEADING_PENALTY * normalized * seconds


def decode_signed_speed(raw_speed):
    """Decode reverse speed stored as a two's-complement 16-bit value."""
    return raw_speed - 65536 if raw_speed >= 32768 else raw_speed


def is_direction_forward(state):
    """Return whether the kart is moving in the course direction."""
    return (
        state["isGoingBackwards"] <= config.BACKWARDS_THRESHOLD
        and decode_signed_speed(state["speed"]) >= 0
    )


def low_speed_penalty(state, seconds):
    """Apply a small squared penalty below the minimum useful speed."""
    speed = abs(decode_signed_speed(state["speed"]))
    deficit = max(0.0, config.LOW_SPEED_TARGET - speed) / config.LOW_SPEED_TARGET
    return config.REWARD_WEIGHTS["low_speed"] * deficit ** 2 * seconds


def stuck_penalty(stuck):
    return config.REWARD_WEIGHTS["stuck"] if stuck else 0.0


class RewardCalculator:
    """reset(start_state), then update(state) -> reward, terminated, truncated, info.

    Call reset after TRY AGAIN or loading a start state. Finish/abort are task
    terminations; time/stuck limits and externally detected resets truncate.
    This diagnostic calculator does not establish that telemetry is correct.
    """

    def __init__(self):
        self.reset()

    def reset(self, state=None):
        self.previous = None
        self.previous_progress = None
        self.best_progress = None
        self.best_lap = 0
        self.racing_seconds = 0.0
        self.stuck_seconds = 0.0
        self.no_progress_seconds = 0.0
        self.wall_hits = 0
        self.wall_timer = 0.0
        self.seen_active = False
        self.start_reward_granted = False
        self.ended = False
        if state is not None:
            self._baseline(state)

    def _baseline(self, state):
        self.previous = state
        if state["race_state"] in config.ACTIVE_RACE_STATES and state["time"] > 0:
            self.previous_progress = race_progress(state)
            forward = is_direction_forward(state)
            if forward:
                self.best_progress = self.previous_progress
            if forward and 0 <= state["lap"] <= config.TOTAL_LAPS:
                self.best_lap = state["lap"]
            self.seen_active = True
            self.start_reward_granted = (
                forward and state["lap"] == 0 and state["cp"] == 0
            )

    def update(self, state):
        if getattr(config, "REWARD_MODE", "custom") == "reference":
            return self._update_reference(state)
        components = {name: 0.0 for name in config.REWARD_WEIGHTS}
        info = {"components": components, "reason": None,
                "provisional": not config.TELEMETRY_VERIFIED,
                "progress_available": race_progress(state) is not None,
                "direction_forward": is_direction_forward(state),
                "no_progress_seconds": self.no_progress_seconds}
        if self.ended:
            info["reason"] = "episode_ended_call_reset"
            return 0.0, False, True, info
        if self.previous is None:
            self._baseline(state)
            info["reason"] = "baseline"
            return 0.0, False, False, info

        previous = self.previous
        frame_delta = state["frame"] - previous["frame"]
        reset_detected = (state["generation"] != previous["generation"]
                          or frame_delta < 0 or state["track"] != previous["track"]
                          or state["time"] < previous["time"])
        if reset_detected:
            self.ended = True
            info["reason"] = "external_reset_or_track_change"
            return 0.0, False, True, info
        if frame_delta == 0:
            info["reason"] = "same_frame"
            return 0.0, False, False, info
        self.previous = state

        finished = (
            self.seen_active
            and state["lap"] == config.TOTAL_LAPS
            and state["race_state"] in config.FINISH_RACE_STATES
        )
        aborted = self.seen_active and state["race_state"] in config.ABORT_RACE_STATES
        if finished or aborted:
            forward = is_direction_forward(state)
            if finished and forward:
                components["lap"] = lap_reward(state["lap"], self.best_lap)
                if 0 <= state["lap"] <= config.TOTAL_LAPS:
                    self.best_lap = max(self.best_lap, state["lap"])
            components["finish"] = finish_reward(finished and forward)
            self.ended = True
            info["reason"] = "finish" if finished else "abort"
            return sum(components.values()), True, False, info

        active = state["race_state"] in config.ACTIVE_RACE_STATES and state["time"] > 0
        if not active or state["time"] == previous["time"]:
            info["reason"] = "not_racing_or_timer_stopped"
            return 0.0, False, False, info
        if not self.seen_active:
            self._baseline(state)
            info["reason"] = "race_started"
            return 0.0, False, False, info

        seconds = frame_delta / config.FPS
        self.racing_seconds += seconds
        progress = race_progress(state)
        forward = is_direction_forward(state)
        new_progress = (
            progress is not None and forward
            and (self.best_progress is None or progress > self.best_progress)
        )
        if (not self.start_reward_granted and forward
                and state["lap"] == 0 and state["cp"] == 0):
            components["start"] = config.REWARD_WEIGHTS["start"]
            self.start_reward_granted = True
        if forward:
            components["progress"] = progress_reward(progress, self.best_progress)
        if progress is not None and forward:
            self.best_progress = progress if self.best_progress is None else max(self.best_progress, progress)
        components["backtrack"] = backtrack_penalty(
            self.previous_progress, progress
        )
        if progress is not None:
            self.previous_progress = progress
        if forward:
            components["lap"] = lap_reward(state["lap"], self.best_lap)
        if forward and 0 <= state["lap"] <= config.TOTAL_LAPS:
            self.best_lap = max(self.best_lap, state["lap"])
        components["coin"] = coin_reward(previous, state)
        components["wall"] = wall_penalty(previous, state)
        components["terrain"] = terrain_penalty(state, seconds)
        components["backwards"] = backwards_penalty(state, seconds)
        components["time"] = time_penalty(seconds)
        components["low_speed"] = low_speed_penalty(state, seconds)
        components["speed"] = speed_reward(state, seconds)

        if new_progress:
            self.no_progress_seconds = 0.0
        elif progress is not None:
            self.no_progress_seconds += seconds
        if self.no_progress_seconds >= config.NO_PROGRESS_SECONDS:
            components["no_progress"] = config.REWARD_WEIGHTS["no_progress"]
            self.no_progress_seconds = 0.0
        info["no_progress_seconds"] = self.no_progress_seconds

        if (abs(decode_signed_speed(state["speed"])) < config.STUCK_SPEED_THRESHOLD
                and components["progress"] == 0):
            self.stuck_seconds += seconds
        else:
            self.stuck_seconds = 0.0
        stuck = self.stuck_seconds >= config.STUCK_SECONDS
        timeout = self.racing_seconds >= config.MAX_EPISODE_SECONDS
        components["stuck"] = stuck_penalty(stuck)
        truncated = stuck or timeout
        if truncated:
            self.ended = True
            info["reason"] = "stuck" if stuck else "time_limit"
        info["racing_seconds"] = self.racing_seconds
        return sum(components.values()), False, truncated, info

    def _update_reference(self, state):
        """Reference-style event reward driven by the in-game timer."""
        components = {name: 0.0 for name in config.REWARD_WEIGHTS}
        info = {
            "components": components,
            "reason": None,
            "provisional": not config.TELEMETRY_VERIFIED,
            "progress_available": race_progress(state) is not None,
            "direction_forward": is_direction_forward(state),
            "no_progress_seconds": 0.0,
            "reward_mode": "reference",
        }
        if self.ended:
            info["reason"] = "episode_ended_call_reset"
            return 0.0, False, True, info
        if self.previous is None:
            self._baseline(state)
            info["reason"] = "baseline"
            return 0.0, False, False, info

        previous = self.previous
        frame_delta = state["frame"] - previous["frame"]
        reset_detected = (
            state["generation"] != previous["generation"]
            or frame_delta < 0
            or state["track"] != previous["track"]
            or state["time"] < previous["time"]
        )
        if reset_detected:
            self.ended = True
            info["reason"] = "external_reset_or_track_change"
            return 0.0, False, True, info
        if frame_delta == 0:
            info["reason"] = "same_frame"
            return 0.0, False, False, info
        self.previous = state

        finished = (
            self.seen_active
            and state["lap"] == config.TOTAL_LAPS
            and state["race_state"] in config.FINISH_RACE_STATES
        )
        aborted = self.seen_active and state["race_state"] in config.ABORT_RACE_STATES
        if finished or aborted:
            self.ended = True
            info["reason"] = "finish" if finished else "abort"
            return 0.0, True, False, info

        active = (
            state["race_state"] in config.ACTIVE_RACE_STATES
            and state["time"] > 0
        )
        if not active or state["time"] == previous["time"]:
            info["reason"] = "not_racing_or_timer_stopped"
            return 0.0, False, False, info
        if not self.seen_active:
            self._baseline(state)
            info["reason"] = "race_started"
            return 0.0, False, False, info

        seconds = frame_delta / config.FPS
        self.racing_seconds += seconds
        progress = race_progress(state)
        components["progress"] = reference_checkpoint_reward(
            state, progress, self.best_progress
        )
        if progress is not None and (
                self.best_progress is None or progress > self.best_progress):
            self.best_progress = progress

        ref = config.REFERENCE_REWARD
        if (timer_crossed(previous["time"], state["time"],
                          ref["backwards_interval"])
                and state["isGoingBackwards"] > 15):
            components["backwards"] = ref["backwards"]
        if (timer_crossed(previous["time"], state["time"],
                          ref["terrain_interval"])
                and not is_safe_terrain(state)):
            components["terrain"] = ref["terrain"]
        if (timer_crossed(previous["time"], state["time"],
                          ref["time_interval"])
                and state["race_state"] == 115):
            components["time"] = (
                ref["time_fast"]
                if decode_signed_speed(state["speed"]) > 1080
                else ref["time"]
            )
        if reference_wall_event(previous, state):
            self.wall_hits += 1
            components["wall"] = ref["wall"]
        self.wall_timer += frame_delta
        if self.wall_timer > ref["wall_reset_frames"]:
            self.wall_timer = 0.0
            self.wall_hits = 0
        if self.wall_hits >= ref["wall_hits_to_stop"]:
            info["reason"] = "too_many_wall_hits"
            self.ended = True
            return sum(components.values()), False, True, info

        truncated = state["time"] > ref["max_game_time"]
        if truncated:
            info["reason"] = "time_limit"
            self.ended = True
        info["racing_seconds"] = self.racing_seconds
        return sum(components.values()), False, truncated, info
