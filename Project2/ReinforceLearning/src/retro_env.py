"""Fixed-frame Stable-Retro environment for Mario Kart: Super Circuit.

This is the replacement for the mGBA screenshot + SendInput + sleep loop:
one environment step advances a fixed number of emulator frames through a
native Retro GBA core and returns an image observation plus telemetry.

The integration files live in Reference/MarioKartSuperCircuit-GbAdvance and
are registered through stable_retro.data.Integrations.add_custom_path().
"""

from pathlib import Path

import numpy as np

import config
from observation import RaceProgressTracker, resize_nearest, rgb_to_gray
from reward import repeat_steering_penalty


RETRO_GAME = "MarioKartSuperCircuit-GbAdvance"
RETRO_STATE = "peach_circuit_M"
RETRO_SCENARIO = "scenario"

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


class RetroMarioKartEnv:
    """Gym-like fixed-frame wrapper around Stable-Retro."""

    RACE_ACTIONS = RACE_ACTIONS
    ACTION_DURATIONS = config.ACTION_DURATIONS
    ACTION_DURATION_FORMULAS = config.ACTION_DURATION_FORMULAS
    ACTION_DURATION_MULTIPLIERS = config.ACTION_DURATION_MULTIPLIERS
    FORCED_FIRST_ACTION_INDEX = (
        config.FIXED_ACTION_DURATION_LEVELS["accelerate"] - 1
    )

    def __init__(self, game=RETRO_GAME, state=RETRO_STATE,
                 scenario=RETRO_SCENARIO, render_mode="rgb_array",
                 frame_skip=1, target_cp=None):
        try:
            import stable_retro as retro
        except ImportError as error:
            raise RuntimeError(
                "stable-retro is not installed. Install it with "
                "`python -m pip install stable-retro`."
            ) from error

        self.retro = retro
        self.frame_skip = max(1, int(frame_skip))
        self.target_cp = target_cp
        self.target_progress = target_cp
        self.frame_count = 0
        self._episode_steps = 0
        self._last_steering_direction = None
        self._steering_streak = 0
        self.progress_tracker = RaceProgressTracker()
        self._last_executed_action = None
        self.last_features = np.zeros(
            config.OBSERVATION_FEATURE_DIM, dtype=np.float32
        )
        self.last_state = {}
        self._register_integration()
        self.env = retro.make(
            game=game,
            state=state,
            scenario=scenario,
            inttype=retro.data.Integrations.ALL,
            use_restricted_actions=retro.Actions.FILTERED,
            render_mode=render_mode,
        )
        self._button_index = {
            str(name).lower(): index for index, name in enumerate(self.env.buttons)
        }
        required = {"a", "b", "left", "right", "down", "r"}
        missing = required.difference(self._button_index)
        if missing:
            self.env.close()
            raise RuntimeError(
                f"Retro GBA core is missing expected buttons: {sorted(missing)}"
            )

    @staticmethod
    def _register_integration():
        import stable_retro as retro

        root = Path(config.PROJECT_DIR) / "Reference"
        integrations = retro.data.Integrations
        if hasattr(integrations, "add_custom_path"):
            integrations.add_custom_path(str(root))
        elif hasattr(retro.data, "add_custom_integration"):
            retro.data.add_custom_integration(str(root))
        else:
            raise RuntimeError(
                "This stable-retro version has no custom integration API."
            )

    @property
    def action_count(self):
        return len(RACE_ACTIONS) * len(config.ACTION_DURATIONS)

    @property
    def observation_shape(self):
        return config.OBSERVATION_SHAPE

    @property
    def first_action_pending(self):
        return False

    def is_prestart(self):
        return False

    def available_action_indices(self):
        return self.racing_action_indices()

    def racing_action_indices(self):
        duration_count = len(config.ACTION_DURATIONS)
        fixed_offset = config.FIXED_STEERING_DURATION_LEVEL - 1
        allowed = []
        for combination, action in enumerate(RACE_ACTIONS):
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
        action_index = int(action_index)
        duration_count = len(config.ACTION_DURATIONS)
        action = RACE_ACTIONS[action_index // duration_count]
        level = config.ACTION_DURATIONS[action_index % duration_count]
        duration = config.resolve_action_duration(action, previous_action)
        return action, duration, level

    decode_action = _decode_action
    duration_level = lambda self, action_index: self._decode_action(
        action_index
    )[2]

    def _action_mask(self, action):
        mask = np.zeros(len(self.env.buttons), dtype=np.uint8)
        for button in ACTION_BUTTONS[action]:
            mask[self._button_index[button]] = 1
        return mask

    def _observation(self, rgb):
        return resize_nearest(rgb_to_gray(rgb), config.FRAME_SIZE)

    def _features(self, state):
        """Scalar observation vector, matching the other backends."""
        from observation import observation_features
        return observation_features(
            state, progress=self.progress_tracker.progress
        )

    def _state(self, info):
        state = dict(info or {})
        state["frame"] = self.frame_count
        state["generation"] = 0
        state.setdefault("track", 35)
        state.setdefault("lap", 0)
        state.setdefault("cp", 0)
        state.setdefault("place", 7)
        state.setdefault("race_state", 113)
        state.setdefault("time", 0)
        state.setdefault("speed", 0)
        state.setdefault("terrainType", 2)
        state.setdefault("courseType", 11)
        state.setdefault("coins", 0)
        state.setdefault("isGoingBackwards", 0)
        state.setdefault("hit", 0)
        state.setdefault("boosting", 0)
        return state

    def reset(self):
        result = self.env.reset()
        if isinstance(result, tuple):
            rgb, info = result
        else:
            rgb, info = result, {}
        self.frame_count = 0
        self._episode_steps = 0
        self._last_steering_direction = None
        self._steering_streak = 0
        self.progress_tracker.reset()
        # A new episode has no predecessor, so its first throttle is 0.8 s.
        self._last_executed_action = None
        self.last_state = self._state(info)
        self.last_features = self._features(self.last_state)
        return self._observation(rgb)

    def step(self, action_index):
        action, duration, level = self._decode_action(
            action_index, self._last_executed_action
        )
        mask = self._action_mask(action)
        frames = config.action_frames(duration)
        total_reward = 0.0
        terminated = truncated = False
        info = {}
        rgb = None
        for _ in range(frames):
            rgb, reward, done, trunc, info = self.env.step(mask)
            total_reward += float(reward)
            self.frame_count += 1
            terminated = terminated or bool(done)
            truncated = truncated or bool(trunc)
            if terminated or truncated:
                break
        self._episode_steps += 1
        state = self._state(info)
        repeat_penalty, repeated, steering_direction, steering_streak = (
            repeat_steering_penalty(
                self._last_steering_direction,
                self._steering_streak,
                action,
            )
        )
        total_reward += repeat_penalty
        self._last_steering_direction = steering_direction
        self._steering_streak = steering_streak
        progress = self.progress_tracker.update(state)
        target_reached = (
            self.target_progress is not None
            and progress is not None
            and progress >= self.target_progress
        )
        if not terminated and not truncated and target_reached:
            total_reward += config.CURRICULUM_TARGET_REWARD
            terminated = True
            info = dict(info or {})
            info["reason"] = "target_cp_reached"
            info["curriculum_reward"] = config.CURRICULUM_TARGET_REWARD
            components_with_target = dict(info.get("components", {}))
            components_with_target["curriculum"] = (
                config.CURRICULUM_TARGET_REWARD
            )
            info["components"] = components_with_target
        state.update({
            "action": action,
            "action_index": int(action_index),
            "duration": duration,
            "duration_level": level,
            "forced_action": False,
            "requested_action_index": int(action_index),
            "prestart": False,
            "prestart_action_mask": False,
            "direction_forward": state["isGoingBackwards"] <= config.BACKWARDS_THRESHOLD
            and state["speed"] >= 0,
        })
        self.last_state = state
        observation = self._observation(rgb)
        info = dict(info or {})
        components = dict(info.get("components", {}))
        components["repeat_action"] = repeat_penalty
        info.update({
            "telemetry": state,
            "components": components,
            "action": action,
            "duration": duration,
            "duration_level": level,
            "action_index": int(action_index),
            "forced_action": False,
            "direction_forward": state["direction_forward"],
            "no_progress_seconds": 0.0,
            "reason": info.get("reason"),
            "repeat_action": repeated,
            "steering_direction": steering_direction,
            "steering_streak": steering_streak,
            "target_cp": self.target_cp,
            "target_progress": self.target_progress,
            "target_reached": target_reached,
            "progress": progress,
            "lap": state.get("lap"),
            "cp": state.get("cp"),
            "requested_frames": frames,
            "previous_action": self._last_executed_action,
            "features": self._features(state),
        })
        self._last_executed_action = action
        self.last_features = info["features"]
        return observation, total_reward, terminated, truncated, info

    def advance_target(self, increment=config.CURRICULUM_CP_INCREMENT):
        if self.target_progress is None:
            self.target_progress = increment
        else:
            self.target_progress += int(increment)
        self.target_cp = self.target_progress
        return self.target_progress

    def close(self):
        self.env.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
