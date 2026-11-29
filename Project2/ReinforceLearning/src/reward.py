"""Time Trial reward components and episode bookkeeping.

Inspired by Reference/script_time_trial.lua and new-progress rewards in
https://github.com/dgriff777/SuperMarioRL/blob/main/environment.py
Unlike Reference, time penalties use frame differences, not time % 50 == 0.
All game-specific flags remain provisional until manually checked in test2.py.
"""

import math
from numbers import Integral

import config
from observation import RaceProgressTracker, checkpoint_span, race_progress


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


def steering_direction(action):
    """Map an action name/index to left/right, or None for non-steering."""
    if action is None:
        return None
    if isinstance(action, Integral):
        combination = int(action) // len(config.ACTION_DURATIONS)
        if combination in (1, 4):
            return "left"
        if combination in (2, 5):
            return "right"
        return None
    name = str(action)
    if "left" in name:
        return "left"
    if "right" in name:
        return "right"
    return None


def repeat_steering_penalty(previous_direction, previous_streak, action):
    """Penalize the third and later decisions in one steering streak."""
    direction = steering_direction(action)
    if direction is None:
        streak = 0
    elif direction == previous_direction:
        streak = int(previous_streak) + 1
    else:
        streak = 1
    repeated = direction is not None and streak > 2
    penalty = (
        config.REWARD_WEIGHTS["repeat_action"] if repeated else 0.0
    )
    return penalty, repeated, direction, streak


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
    """Reward positive forward speed; backward handling is a separate penalty."""
    signed_speed = decode_signed_speed(state["speed"])
    if (
        not is_direction_forward(state)
        or signed_speed < config.SPEED_REWARD_MIN
    ):
        return 0.0
    normalized = min(
        2.0, signed_speed / config.SPEED_SCALE
    )
    return config.REWARD_WEIGHTS["speed"] * normalized * seconds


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
        self.progress_tracker = RaceProgressTracker()
        self.reset()

    def reset(self, state=None):
        self.progress_tracker.reset()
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
        self.saw_prestart = False
        self.pending_start = False
        self.start_reward_granted = False
        self.backwards_streak = 0
        self.ended = False
        if state is not None:
            self._baseline(state)

    def _baseline(self, state):
        """Set the progress baseline from the first valid racing reading.

        A pre-start snapshot reports a nonsense lap number, so it must not be
        treated as an active race. Otherwise the later ``lap=0, cp=0`` reading
        is scored as if a whole gate had just been passed, which is the source
        of the >100 rewards observed at zero progress.
        """
        self.previous = state
        progress = self.progress_tracker.update(state)
        if progress is None:
            self.saw_prestart = True
            return
        self.previous_progress = progress
        self.best_progress = progress
        if 0 <= state["lap"] <= config.TOTAL_LAPS:
            self.best_lap = int(state["lap"])
        self.seen_active = True
        self.pending_start = (
            self.saw_prestart
            and not self.start_reward_granted
            and state["lap"] == 0
            and state["cp"] == 0
        )

    def _consume_start_reward(self, forward, amount=None):
        """Pay the one-off start bonus once a pre-start baseline turns active."""
        if self.start_reward_granted or not self.pending_start or not forward:
            return 0.0
        self.start_reward_granted = True
        self.pending_start = False
        if amount is None:
            return config.REWARD_WEIGHTS["start"]
        return float(amount)

    def features(self, state):
        """Scalar observation vector for the current snapshot."""
        from observation import observation_features
        return observation_features(
            state,
            progress=self.progress_tracker.progress,
            no_progress_seconds=self.no_progress_seconds,
        )

    def update(self, state, action=None):
        if getattr(config, "REWARD_MODE", "custom") == "reference":
            return self._update_reference(state, action=action)
        components = {name: 0.0 for name in config.REWARD_WEIGHTS}
        info = {"components": components, "reason": None,
                "provisional": not config.TELEMETRY_VERIFIED,
                "progress_available": race_progress(state) is not None,
                "direction_forward": is_direction_forward(state),
                "no_progress_seconds": self.no_progress_seconds}
        if self.ended:
            info["reason"] = "episode_ended_call_reset"
            # Keep reporting the final progress so a repeated terminal read is
            # harmless but still describable in the log.
            info["progress"] = self.progress_tracker.progress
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
            # The finish frame carries a real (lap, cp) reading, so it must
            # advance the tracker. Without this the last recorded progress is
            # the previous gate (86) instead of the finish line (87).
            progress = self.progress_tracker.update(state)
            info["progress"] = progress
            if finished and forward:
                # lap_reward only pays laps above best_lap, so a lap already
                # credited by an in-race lap=3 reading is not paid twice.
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
        progress = self.progress_tracker.update(state)
        info["progress"] = progress
        if not self.seen_active:
            if progress is None:
                info["reason"] = "not_racing_or_timer_stopped"
                return 0.0, False, False, info
            self._baseline(state)
            info["reason"] = "race_started"
            return 0.0, False, False, info

        seconds = frame_delta / config.FPS
        self.racing_seconds += seconds
        forward = is_direction_forward(state)
        new_progress = (
            progress is not None and forward
            and (self.best_progress is None or progress > self.best_progress)
        )
        components["start"] = self._consume_start_reward(forward)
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

    def _update_reference(self, state, action=None):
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
            info["progress"] = self.progress_tracker.progress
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
            # The terminal frame still carries (lap, cp); update the ordered
            # tracker here so the reported progress reaches the finish line.
            progress = self.progress_tracker.update(state)
            info["progress"] = progress
            if finished:
                # Finishing is the actual task. The reference checkpoint credit
                # stops once the gates are gone, so the terminal event needs an
                # explicit bonus or the policy is never paid for crossing three
                # laps. Reference mode used to return 0.0 here.
                #
                # Only laps not yet credited are paid: an in-race lap=3 reading
                # already awarded the third lap, and paying it again would
                # double the 800.
                remaining = max(0, config.TOTAL_LAPS - self.best_lap)
                components["lap"] = (
                    config.REFERENCE_REWARD["lap"] * remaining
                )
                self.best_lap = config.TOTAL_LAPS
                components["finish"] = config.REFERENCE_REWARD["finish"]
            self.ended = True
            info["reason"] = "finish" if finished else "abort"
            return (
                sum(components.values()) + config.REWARD_STEP_OFFSET,
                True,
                False,
                info,
            )

        active = (
            state["race_state"] in config.ACTIVE_RACE_STATES
            and state["time"] > 0
        )
        if not active or state["time"] == previous["time"]:
            info["reason"] = "not_racing_or_timer_stopped"
            return 0.0, False, False, info

        # Wrong-way detection runs before the progress tracker has a baseline.
        # A pre-start reading reports a nonsense lap (2005), so if the baseline
        # step ran first, a car that is already facing the wrong way on the grid
        # would be reported as "race_started" and get one free decision before
        # the check could fire.
        #
        # Only the heading flag counts here. ``is_direction_forward`` also
        # requires a non-negative speed, which would kill the reverse-turn
        # actions themselves: those are brake+steer (down+B+left/right), so
        # they deliberately move the car backwards while it still faces the
        # course. Reversing is a legal recovery move, not a wrong-way turn.
        heading = state.get("isGoingBackwards")
        info["isGoingBackwards"] = heading
        wrong_way = (
            heading is not None
            and heading > config.BACKWARDS_THRESHOLD
        )
        self.backwards_streak = (
            self.backwards_streak + 1 if wrong_way else 0
        )
        info["backwards_streak"] = self.backwards_streak
        if (
            config.TERMINATE_ON_BACKWARDS
            and self.backwards_streak >= config.BACKWARDS_TERMINATION_GRACE
        ):
            components["backwards"] = config.BACKWARDS_TERMINATION_PENALTY
            self.ended = True
            info["reason"] = "backwards_terminated"
            return (
                sum(components.values()) + config.REWARD_STEP_OFFSET,
                True,
                False,
                info,
            )

        progress = self.progress_tracker.update(state)
        info["progress"] = progress
        if not self.seen_active:
            if progress is None:
                # Racing is live and the timer is moving, but the lap counter
                # still holds the pre-start value. Name this explicitly so a log
                # line showing lap=2005 explains what the program is waiting
                # for, instead of looking like a general "not racing" state.
                info["reason"] = "waiting_for_start_line"
                return 0.0, False, False, info
            self._baseline(state)
            info["reason"] = "race_started"
            return 0.0, False, False, info

        seconds = frame_delta / config.FPS
        self.racing_seconds += seconds
        # Crossing the start line is real progress and the only achievable goal
        # before the first gate, so it is paid in this branch too. It was only
        # wired into the custom branch, which left reference mode with no usable
        # gradient at all until cp=4.
        components["start"] = self._consume_start_reward(
            is_direction_forward(state),
            amount=config.REFERENCE_REWARD["start"],
        )
        if components["start"]:
            self.no_progress_seconds = 0.0
        # Gate credit keys off the best progress, so driving back over a gate
        # cannot collect it twice. The ordered tracker supplies the lap count.
        components["progress"] = reference_checkpoint_reward(
            state, progress, self.best_progress
        )
        advanced = (
            progress is not None
            and (self.best_progress is None or progress > self.best_progress)
        )
        if advanced:
            self.best_progress = progress
        if progress is not None:
            self.previous_progress = progress
        tracker_lap = self.progress_tracker.lap
        if tracker_lap is not None and tracker_lap > self.best_lap:
            laps = tracker_lap - self.best_lap
            components["lap"] = config.REFERENCE_REWARD["lap"] * laps
            self.best_lap = tracker_lap

        ref = config.REFERENCE_REWARD
        # The reverse-turn actions used to be exempt from this penalty, which
        # made holding one of them a way to avoid -20 while reversing forever.
        # Reversing is still a legal move, but it now pays like everything else.
        if (timer_crossed(previous["time"], state["time"],
                          ref["backwards_interval"])
                and (
                    state["isGoingBackwards"]
                    > config.BACKWARDS_THRESHOLD
                    or decode_signed_speed(state["speed"]) < 0
                )):
            components["backwards"] = ref["backwards"]
        if action in config.REVERSE_TURN_ACTIONS:
            info["reversing_action"] = True
        if (timer_crossed(previous["time"], state["time"],
                          ref["terrain_interval"])
                and not is_safe_terrain(state)):
            components["terrain"] = ref["terrain"]
        if (timer_crossed(previous["time"], state["time"],
                          ref["time_interval"])
                and state["race_state"] in config.ACTIVE_RACE_STATES):
            # This used to be gated on race_state == 115, which is Time Trial.
            # The current task runs Race mode (113), so the term never fired at
            # all. Active states cover both, keeping the value tiny.
            components["time"] = (
                ref["time_fast"]
                if decode_signed_speed(state["speed"]) > 1080
                else ref["time"]
            )
        if reference_wall_event(previous, state):
            self.wall_hits += 1
            components["wall"] = ref["wall"]
        # The positive form of the old penalties. A step that hits nothing and
        # stays on the road earns it; a step that does not simply goes without.
        # Both branches pay the survival offset, so no step is ever negative and
        # a messy lap still scores, just less than a clean one.
        clean_step = (
            not wrong_way
            and components["wall"] == 0.0
            and components["terrain"] == 0.0
            and decode_signed_speed(state["speed"]) >= 0
        )
        components["clean_step"] = (
            ref["clean_step"] if clean_step else 0.0
        )
        info["clean_step"] = bool(clean_step)
        components["speed"] = speed_reward(state, seconds)
        self.wall_timer += frame_delta
        if self.wall_timer > ref["wall_reset_frames"]:
            self.wall_timer = 0.0
            self.wall_hits = 0
        if self.wall_hits >= ref["wall_hits_to_stop"]:
            info["reason"] = "too_many_wall_hits"
            self.ended = True
            return (
                sum(components.values()) + config.REWARD_STEP_OFFSET,
                False,
                True,
                info,
            )

        truncated = state["time"] > ref["max_game_time"]
        if truncated:
            info["reason"] = "time_limit"
            self.ended = True
        # A long stretch with no new highest gate ends the episode. Without this
        # a car can sit on the grass at cp=0 indefinitely: with every steady
        # state bonus off, it earns nothing, but it also never finishes, so the
        # rollout is spent on a wasted episode.
        if advanced:
            self.no_progress_seconds = 0.0
        else:
            self.no_progress_seconds += seconds
        info["no_progress_seconds"] = self.no_progress_seconds
        if (
            not truncated
            and self.no_progress_seconds >= ref["no_progress_seconds"]
        ):
            truncated = True
            self.ended = True
            info["reason"] = "no_progress_timeout"
        info["racing_seconds"] = self.racing_seconds
        return (
            sum(components.values()) + config.REWARD_STEP_OFFSET,
            False,
            truncated,
            info,
        )
