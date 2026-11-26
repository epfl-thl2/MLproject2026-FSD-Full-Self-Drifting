"""Time Trial reward components and episode bookkeeping.

Inspired by Reference/script_time_trial.lua and new-progress rewards in
https://github.com/dgriff777/SuperMarioRL/blob/main/environment.py
Unlike Reference, time penalties use frame differences, not time % 50 == 0.
All game-specific flags remain provisional until manually checked in test2.py.
"""

import config
from observation import race_progress


def progress_reward(progress, best_progress):
    """Reward only previously unreached progress, not crossing back and forth."""
    if progress is None or best_progress is None:
        return 0.0
    return config.REWARD_WEIGHTS["progress"] * max(0, progress - best_progress)


def lap_reward(lap, best_lap):
    """Count completed laps once using the game's zero-based lap counter."""
    if not 0 <= lap <= config.TOTAL_LAPS:
        return 0.0
    return config.REWARD_WEIGHTS["lap"] * max(0, lap - best_lap)


def finish_reward(finished):
    return config.REWARD_WEIGHTS["finish"] if finished else 0.0


def wall_penalty(previous, current):
    """Use a rising collision flag, excluding Reference's boost condition."""
    hit = (previous["hit"] != 1 and current["hit"] == 1
           and current["boosting"] == 0 and current["speed"] < config.WALL_SPEED_THRESHOLD)
    return config.REWARD_WEIGHTS["wall"] if hit else 0.0


def is_safe_terrain(state):
    if state["boosting"] == 80 and state["speed"] > 700:
        return True
    safe = config.SAFE_TERRAINS + config.EXTRA_SAFE_TERRAINS.get(state["courseType"], ())
    return state["terrainType"] in safe


def terrain_penalty(state, seconds):
    return 0.0 if is_safe_terrain(state) else config.REWARD_WEIGHTS["terrain"] * seconds


def backwards_penalty(state, seconds):
    backwards = state["isGoingBackwards"] > config.BACKWARDS_THRESHOLD
    return config.REWARD_WEIGHTS["backwards"] * seconds if backwards else 0.0


def time_penalty(seconds):
    return config.REWARD_WEIGHTS["time"] * seconds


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
        self.best_progress = None
        self.best_lap = 0
        self.racing_seconds = 0.0
        self.stuck_seconds = 0.0
        self.seen_active = False
        self.ended = False
        if state is not None:
            self._baseline(state)

    def _baseline(self, state):
        self.previous = state
        if state["race_state"] in config.ACTIVE_RACE_STATES and state["time"] > 0:
            self.best_progress = race_progress(state)
            if 0 <= state["lap"] <= config.TOTAL_LAPS:
                self.best_lap = state["lap"]
            self.seen_active = True

    def update(self, state):
        components = {name: 0.0 for name in config.REWARD_WEIGHTS}
        info = {"components": components, "reason": None,
                "provisional": not config.TELEMETRY_VERIFIED,
                "progress_available": race_progress(state) is not None}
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
            if finished:
                components["lap"] = lap_reward(state["lap"], self.best_lap)
                if 0 <= state["lap"] <= config.TOTAL_LAPS:
                    self.best_lap = max(self.best_lap, state["lap"])
            components["finish"] = finish_reward(finished)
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
        components["progress"] = progress_reward(progress, self.best_progress)
        if progress is not None:
            self.best_progress = progress if self.best_progress is None else max(self.best_progress, progress)
        components["lap"] = lap_reward(state["lap"], self.best_lap)
        if 0 <= state["lap"] <= config.TOTAL_LAPS:
            self.best_lap = max(self.best_lap, state["lap"])
        components["wall"] = wall_penalty(previous, state)
        components["terrain"] = terrain_penalty(state, seconds)
        components["backwards"] = backwards_penalty(state, seconds)
        components["time"] = time_penalty(seconds)

        if state["speed"] < config.STUCK_SPEED_THRESHOLD and components["progress"] == 0:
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
