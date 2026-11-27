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


RACE_ACTIONS = (
    "accelerate",
    "turn_left",
    "turn_right",
    "reverse",
    "drift_left",
    "drift_right",
)
ACTION_BUTTONS = {
    "accelerate": ("a",),
    "turn_left": ("a", "left"),
    "turn_right": ("a", "right"),
    "reverse": ("down", "b"),
    "drift_left": ("a", "r", "left"),
    "drift_right": ("a", "r", "right"),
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
    FORCED_FIRST_ACTION_INDEX = 0

    def __init__(self, host=config.HOST, port=config.PORT,
                 connect_timeout=config.CONNECT_TIMEOUT):
        self.reader = ObservationReader(host=host, port=port)
        self.reader.start()
        lua_path = write_lua_bridge(port=self.reader.port)
        print(f"Listening on {self.reader.host}:{self.reader.port}",
              flush=True)
        print("Load this script in mGBA:", lua_path, flush=True)
        self.reader.wait_for_mgba(timeout=connect_timeout)
        self.reward = None
        self._last_frame = None
        self._episode_steps = 0
        self.last_state = None
        self.last_info = None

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
        if not self.is_prestart():
            return tuple(range(self.action_count))
        duration_count = len(config.ACTION_DURATIONS)
        return tuple(range(3 * duration_count))

    def _decode_action(self, action_index):
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        duration_count = len(config.ACTION_DURATIONS)
        action = RACE_ACTIONS[int(action_index) // duration_count]
        level = config.ACTION_DURATIONS[int(action_index) % duration_count]
        base, step = config.ACTION_DURATION_FORMULAS[action]
        return action, base + level * step, level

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
        from reward import RewardCalculator

        self.reader.load_state()
        state = self.reader.read()
        self.reward = RewardCalculator()
        self.reward.reset(state)
        self._last_frame = self.reader.capture_gray()
        self._episode_steps = 0
        self.last_state = state
        self.last_info = None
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
        action, duration, level = self._decode_action(executed)
        frames = max(1, round(duration * config.FPS))
        state_before = self.reader.read()
        self.reader.step_input(
            self._key_mask(action),
            frames,
            start_frame=state_before["frame"],
        )
        state = self.reader.read()
        reward, terminated, truncated, info = self.reward.update(state)
        current_frame = self.reader.capture_gray()
        observation = max_frames(self._last_frame, current_frame)
        self._last_frame = current_frame
        self._episode_steps += 1
        self.last_state = state
        info = dict(info)
        info.update({
            "telemetry": state,
            "action": action,
            "duration": duration,
            "duration_level": level,
            "action_index": executed,
            "requested_action_index": requested,
            "forced_action": forced,
            "prestart": self.is_prestart(),
            "prestart_action_mask": self.is_prestart(),
        })
        self.last_info = info
        return observation, float(reward), bool(terminated), bool(truncated), info

    def close(self):
        self.reader.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
