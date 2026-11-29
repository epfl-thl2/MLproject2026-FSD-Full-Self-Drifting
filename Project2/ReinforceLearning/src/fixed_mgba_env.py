"""Fixed-frame environment using the existing mGBA Lua bridge.

The Lua bridge accepts a key mask and a frame count, runs the emulator for
that many frames, then returns. This avoids SendInput and wall-clock sleeps.
"""

import time

import numpy as np

import config
from observation import (
    ObservationReader,
    max_frames,
    write_lua_bridge,
)
from reward import (
    RewardCalculator,
    decode_signed_speed,
    repeat_steering_penalty,
)


RACE_ACTIONS = (
    "accelerate",
    "turn_left",
    "turn_right",
    "reverse_left_turn",
    "reverse_right_turn",
    "disabled",
)
ACTION_BUTTONS = {
    "accelerate": ("a",),
    "turn_left": ("a", "left"),
    "turn_right": ("a", "right"),
    "reverse_left_turn": ("down", "b", "right"),
    "reverse_right_turn": ("down", "b", "left"),
    "disabled": (),
}
KEY_BITS = {
    "a": 0,
    "b": 1,
    "select": 2,
    "start": 3,
    "right": 4,
    "left": 5,
    "up": 6,
    "down": 7,
    "r": 8,
    "l": 9,
}


class FixedMGBAMarioKartEnv:
    """Fixed-frame mGBA environment without keyboard injection."""

    RACE_ACTIONS = RACE_ACTIONS
    ACTION_DURATIONS = config.ACTION_DURATIONS
    ACTION_DURATION_FORMULAS = config.ACTION_DURATION_FORMULAS
    ACTION_DURATION_MULTIPLIERS = config.ACTION_DURATION_MULTIPLIERS
    FORCED_FIRST_ACTION_INDEX = (
        config.FIXED_ACTION_DURATION_LEVELS["accelerate"] - 1
    )

    def __init__(self, host=config.HOST, port=config.PORT,
                 connect_timeout=config.CONNECT_TIMEOUT, target_cp=None):
        self.target_cp = target_cp
        self.target_progress = target_cp
        self.reader = ObservationReader(host=host, port=port)
        self.reader.start()
        lua_path = write_lua_bridge(port=self.reader.port)
        print(f"Listening on {self.reader.host}:{self.reader.port}",
              flush=True)
        print("Load this script in mGBA:", lua_path, flush=True)
        self.reader.wait_for_mgba(timeout=connect_timeout)
        self.reward = None
        self._last_frame = None
        self._last_steering_direction = None
        self._steering_streak = 0
        self._backwards_decisions = 0
        self._episode_steps = 0
        self._last_executed_action = None
        self.last_state = None
        self.last_info = None
        self.last_features = np.zeros(
            config.OBSERVATION_FEATURE_DIM, dtype=np.float32
        )

    @property
    def action_count(self):
        return len(RACE_ACTIONS) * len(config.ACTION_DURATIONS)

    @property
    def observation_shape(self):
        return config.OBSERVATION_SHAPE

    @property
    def first_action_pending(self):
        return self._episode_steps == 0

    def is_prestart(self):
        if self.last_state is None:
            return False
        lap = self.last_state.get("lap")
        return lap is not None and not 0 <= lap <= config.TOTAL_LAPS

    def available_action_indices(self):
        if self.first_action_pending:
            return (self.FORCED_FIRST_ACTION_INDEX,)
        return self.racing_action_indices()

    def racing_action_indices(self):
        """Return all enabled actions independently of temporary masks."""
        combinations = range(len(RACE_ACTIONS))
        duration_count = len(config.ACTION_DURATIONS)
        fixed_offset = config.FIXED_STEERING_DURATION_LEVEL - 1
        allowed = []
        for combination in combinations:
            action = RACE_ACTIONS[combination]
            if action not in config.ENABLED_ACTIONS:
                continue
            if action in config.FIXED_ACTION_DURATION_LEVELS:
                offsets = (
                    config.FIXED_ACTION_DURATION_LEVELS[action] - 1,
                )
            elif action in config.STEERING_ACTIONS:
                offsets = (fixed_offset,)
            else:
                offsets = range(duration_count)
            allowed.extend(
                combination * duration_count + offset for offset in offsets
            )
        return tuple(allowed)

    def _decode_action(self, action_index, previous_action=None):
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        duration_count = len(config.ACTION_DURATIONS)
        action = RACE_ACTIONS[int(action_index) // duration_count]
        level = config.ACTION_DURATIONS[int(action_index) % duration_count]
        # Duration depends on what was actually executed last, not on what the
        # policy asked for, so the caller passes the environment's own history.
        duration = config.resolve_action_duration(action, previous_action)
        return action, duration, level

    decode_action = _decode_action

    def duration_level(self, action_index):
        return self._decode_action(action_index)[2]

    @staticmethod
    def _key_mask(action):
        mask = 0
        for button in ACTION_BUTTONS[action]:
            mask |= 1 << KEY_BITS[button]
        return mask

    def reset(self):
        self.reader.load_state()
        state = self.reader.read()
        self.reward = RewardCalculator()
        self.reward.reset(state)
        self._last_frame = self.reader.capture_gray()
        self._last_steering_direction = None
        self._steering_streak = 0
        self._backwards_decisions = 0
        self._episode_steps = 0
        # A new episode has no predecessor, so its first throttle is 0.8 s.
        self._last_executed_action = None
        self.last_state = state
        self.last_info = None
        self.last_features = self.reward.features(state)
        return self._last_frame

    def step(self, action_index):
        if self._last_frame is None or self.reward is None:
            raise RuntimeError("Call reset() before step()")
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        requested = int(action_index)
        forced = self.first_action_pending
        executed = self.FORCED_FIRST_ACTION_INDEX if forced else requested
        if executed not in self.available_action_indices():
            raise ValueError(
                f"Action {executed} is disabled during prestart; "
                f"allowed={self.available_action_indices()}"
            )
        action, duration, level = self._decode_action(
            executed, self._last_executed_action
        )
        frames = config.action_frames(duration)
        state_before = self.reader.read()
        frame_start = int(state_before["frame"])
        self.reader.step_input(
            self._key_mask(action),
            frames,
            start_frame=frame_start,
        )
        state = self.reader.read()
        frame_end = int(state["frame"])
        reward, terminated, truncated, info = self.reward.update(
            state, action=action
        )
        direction_forward = info.get(
            "direction_forward",
            state["isGoingBackwards"] <= config.BACKWARDS_THRESHOLD
            and decode_signed_speed(state["speed"]) >= 0,
        )
        self._backwards_decisions = (
            0 if direction_forward else self._backwards_decisions + 1
        )
        launch_failed = (
            forced
            and (
                decode_signed_speed(state["speed"])
                < config.LAUNCH_MIN_SPEED
                or not direction_forward
            )
        )
        backwards_failed = (
            self._backwards_decisions >= config.MAX_BACKWARDS_DECISIONS
        )
        if not terminated and (launch_failed or backwards_failed):
            truncated = True
            info = dict(info)
            info["reason"] = (
                "launch_failed" if launch_failed
                else "backwards_decision_budget"
            )
            # This is the fixed-frame safety net on consecutive backwards
            # decisions, not the wrong-way rule. Recorded separately so it can
            # never be mistaken for reward-level ``backwards_terminated``.
            info["fallback_truncation"] = True
        # Progress must come from the same ordered tracker the reward used, so
        # curriculum promotion, reward and logs cannot disagree about which
        # checkpoints were actually reached.
        progress = self.reward.progress_tracker.progress
        target_reached = (
            self.target_progress is not None
            and progress is not None
            and progress >= self.target_progress
        )
        if not terminated and not truncated and target_reached:
            reward += config.CURRICULUM_TARGET_REWARD
            terminated = True
            info = dict(info)
            info["reason"] = "target_cp_reached"
            info["curriculum_reward"] = config.CURRICULUM_TARGET_REWARD
            # The stage goal must also appear as a component. Otherwise the
            # logged reward (which includes it) no longer equals the sum of the
            # components, and the terminal step looks like it paid nothing.
            components_with_target = dict(info.get("components", {}))
            components_with_target["curriculum"] = (
                config.CURRICULUM_TARGET_REWARD
            )
            info["components"] = components_with_target
        repeat_penalty, repeated, steering_direction, steering_streak = (
            repeat_steering_penalty(
                self._last_steering_direction,
                self._steering_streak,
                action,
            )
        )
        reward = float(reward) + repeat_penalty
        current_frame = self.reader.capture_gray()
        observation = max_frames(self._last_frame, current_frame)
        self._last_frame = current_frame
        self._episode_steps += 1
        self._last_steering_direction = steering_direction
        self._steering_streak = steering_streak
        self.last_state = state
        info = dict(info)
        components = dict(info.get("components", {}))
        components["repeat_action"] = repeat_penalty
        info.update({
            "telemetry": state,
            "components": components,
            "action": action,
            "duration": duration,
            "duration_level": level,
            "action_index": executed,
            "requested_action_index": requested,
            "forced_action": forced,
            "prestart": self.is_prestart(),
            "prestart_action_mask": self.is_prestart(),
            "repeat_action": repeated,
            "steering_direction": steering_direction,
            "steering_streak": steering_streak,
            "launch_failed": launch_failed,
            "fallback_truncation": bool(info.get("fallback_truncation")),
            "backwards_decisions": self._backwards_decisions,
            "target_cp": self.target_cp,
            "target_progress": self.target_progress,
            "target_reached": target_reached,
            "progress": progress,
            "lap": state.get("lap"),
            "cp": state.get("cp"),
            # Emulator frame span this decision actually covered. The reward
            # telemetry and the returned frame belong to the same boundary.
            "frame_start": frame_start,
            "frame_end": frame_end,
            "frames_executed": frame_end - frame_start,
            "requested_frames": frames,
            "previous_action": self._last_executed_action,
            # Scalars for the observation that accompanies this frame. The CNN
            # alone cannot see speed or course position.
            "features": self.reward.features(state),
            "curriculum_reward": float(info.get("curriculum_reward", 0.0)),
        })
        # Only after the action really ran does it become history.
        self._last_executed_action = action
        self.last_features = info["features"]
        self.last_info = info
        return observation, float(reward), bool(terminated), bool(truncated), info

    def advance_target(self, increment=config.CURRICULUM_CP_INCREMENT):
        if self.target_progress is None:
            self.target_progress = increment
        else:
            self.target_progress += int(increment)
        self.target_cp = self.target_progress
        return self.target_progress

    def close(self):
        self.reader.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
