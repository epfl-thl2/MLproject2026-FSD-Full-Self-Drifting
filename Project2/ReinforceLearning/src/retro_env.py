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
from observation import resize_nearest, rgb_to_gray


RETRO_GAME = "MarioKartSuperCircuit-GbAdvance"
RETRO_STATE = "peach_circuit_M"
RETRO_SCENARIO = "scenario"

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


class RetroMarioKartEnv:
    """Gym-like fixed-frame wrapper around Stable-Retro."""

    RACE_ACTIONS = RACE_ACTIONS
    ACTION_DURATIONS = config.ACTION_DURATIONS
    ACTION_DURATION_FORMULAS = config.ACTION_DURATION_FORMULAS
    ACTION_DURATION_MULTIPLIERS = config.ACTION_DURATION_MULTIPLIERS

    def __init__(self, game=RETRO_GAME, state=RETRO_STATE,
                 scenario=RETRO_SCENARIO, render_mode="rgb_array",
                 frame_skip=1):
        try:
            import stable_retro as retro
        except ImportError as error:
            raise RuntimeError(
                "stable-retro is not installed. Install it with "
                "`python -m pip install stable-retro`."
            ) from error

        self.retro = retro
        self.frame_skip = max(1, int(frame_skip))
        self.frame_count = 0
        self._episode_steps = 0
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
        return tuple(range(self.action_count))

    def _decode_action(self, action_index):
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        action_index = int(action_index)
        duration_count = len(config.ACTION_DURATIONS)
        action = RACE_ACTIONS[action_index // duration_count]
        level = config.ACTION_DURATIONS[action_index % duration_count]
        base, step = config.ACTION_DURATION_FORMULAS[action]
        duration = base + level * step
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
        self.last_state = self._state(info)
        return self._observation(rgb)

    def step(self, action_index):
        action, duration, level = self._decode_action(action_index)
        mask = self._action_mask(action)
        frames = max(1, round(duration * config.FPS))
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
        info.update({
            "telemetry": state,
            "components": info.get("components", {}),
            "action": action,
            "duration": duration,
            "duration_level": level,
            "action_index": int(action_index),
            "forced_action": False,
            "direction_forward": state["direction_forward"],
            "no_progress_seconds": 0.0,
            "reason": info.get("reason"),
        })
        return observation, total_reward, terminated, truncated, info

    def close(self):
        self.env.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
