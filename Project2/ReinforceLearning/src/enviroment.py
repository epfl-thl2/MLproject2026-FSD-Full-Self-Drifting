"""mGBA-based Mario Kart environment with visual observations and rewards."""

import json
import time

import numpy as np

import automatic
import config
from observation import ObservationReader, max_frames, write_lua_bridge
from reward import RewardCalculator, repeat_steering_penalty


TAP_ACTIONS = {
    "select_single_player": automatic.select_single_player,
    "confirm": automatic.confirm,
    "cancel": automatic.cancel,
    "jump": automatic.jump,
    "use_item": automatic.use_item,
    "use_item_backward": automatic.use_item_backward,
    "use_item_forward": automatic.use_item_forward,
    "horn": automatic.horn,
    "pause": automatic.pause,
}

HOLD_ACTIONS = {
    "accelerate": automatic.accelerate,
    "turn_left": automatic.turn_left,
    "turn_right": automatic.turn_right,
    "brake": automatic.brake,
    "reverse": automatic.reverse,
    "reverse_left_turn": automatic.reverse_left_turn,
    "reverse_right_turn": automatic.reverse_right_turn,
    "drift_left": automatic.drift_left,
    "drift_right": automatic.drift_right,
}


class MarioKartEnvironment:
    """Connect discrete racing actions to the existing mGBA controls."""

    MENU_DELAY = 1.5
    BOOT_DELAY = 1.0
    RACE_DELAY = 7.0

    CHARACTERS = (
        "Mario", "Luigi", "Peach", "Toad", "Yoshi",
        "Donkey Kong", "Wario", "Bowser",
    )
    CHARACTER_MOVES = (
        ("up", "left"), ("up",), ("up", "right"),
        ("left",), ("right",),
        ("down", "left"), ("down",), ("down", "right"),
    )
    TRACKS = (
        "Peach Circuit", "Shy Guy Beach", "Riverside Park", "Bowser Castle 1",
        "Mario Circuit", "Boo Lake", "Cheese Land", "Bowser Castle 2",
        "Luigi Circuit", "Sky Garden", "Cheep-Cheep Island", "Sunset Wilds",
        "Snow Land", "Ribbon Road", "Yoshi Desert", "Bowser Castle 3",
        "Lakeside Park", "Broken Pier", "Bowser Castle 4", "Rainbow Road",
    )

    RACE_ACTIONS = (
        "accelerate",
        "turn_left",
        "turn_right",
        "reverse_left_turn",
        "reverse_right_turn",
        "disabled",
    )
    ACTION_DURATIONS = config.ACTION_DURATIONS
    ACTION_DURATION_FORMULAS = config.ACTION_DURATION_FORMULAS
    ACTION_DURATION_MULTIPLIERS = config.ACTION_DURATION_MULTIPLIERS
    # accelerate uses the fixed level configured in config.py.
    FORCED_FIRST_ACTION_INDEX = (
        config.FIXED_ACTION_DURATION_LEVELS["accelerate"] - 1
    )

    def __init__(self, hold_seconds=0.2, show_window=True, reader=None,
                 reward_calculator=None, connect_timeout=config.CONNECT_TIMEOUT,
                 action_seconds=config.ACTION_SECONDS, force_first_action=True,
                 prestart_action_mask=True, target_cp=None):
        self.target_cp = target_cp
        self.target_progress = target_cp
        self.hold_seconds = hold_seconds
        self.action_seconds = action_seconds
        self.force_first_action = bool(force_first_action)
        self.prestart_action_mask = bool(prestart_action_mask)
        self.show_window = show_window
        self.process = None
        self.reader = reader
        self.reward = reward_calculator or RewardCalculator()
        self.connect_timeout = connect_timeout
        self._owns_reader = reader is None
        self.connected = bool(reader is not None and reader.client is not None)
        self._last_frame = None
        self._last_steering_direction = None
        self._steering_streak = 0
        self._episode_steps = 0
        self._last_executed_action = None
        self.last_state = None
        self.last_info = None
        self.last_features = np.zeros(
            config.OBSERVATION_FEATURE_DIM, dtype=np.float32
        )

    def _check_window_mode(self):
        if not self.show_window:
            raise NotImplementedError(
                "Hidden mGBA control is not available yet. "
                "automatic.py requires a visible foreground window."
            )

    def open_game(self):
        """Launch the game if this environment has not launched it already."""
        self._check_window_mode()
        if self.process is None or self.process.poll() is not None:
            self.process = automatic.select_game()
        return self.process

    def connect(self):
        """Start the telemetry listener and wait for the Lua bridge to connect."""
        self._check_window_mode()
        if self.connected:
            return self.reader
        if self.reader is None:
            self.reader = ObservationReader()
        if self.reader.server is None:
            self.reader.start()
        lua_path = write_lua_bridge(port=self.reader.port)
        print(f"Listening on {self.reader.host}:{self.reader.port}", flush=True)
        print("Load this script in mGBA:", lua_path, flush=True)
        if self.reader.client is None:
            self.reader.wait_for_mgba(timeout=self.connect_timeout)
        self.connected = True
        return self.reader

    def close(self):
        """Close the owned telemetry connection."""
        if self._owns_reader and self.reader is not None:
            self.reader.close()
        self.connected = False

    def _validate_start_state(self, state):
        if config.MGBA_STATE_META_PATH.exists():
            metadata = json.loads(config.MGBA_STATE_META_PATH.read_text(encoding="utf-8"))
            kind = metadata.get("kind")
            if kind not in ("prestart", "active", "trial"):
                raise RuntimeError(
                    f"Unsupported state kind: {metadata.get('kind')!r}"
                )
            expected = metadata.get("telemetry", {})
            mismatches = {
                name: (expected.get(name), state[name])
                for name in ("track", "lap", "cp", "place", "race_state")
                if expected.get(name) != state[name]
            }
            if mismatches:
                raise RuntimeError(f"Loaded state does not match metadata: {mismatches}")
            if kind == "prestart" and abs(int(state["speed"])) >= 100:
                raise RuntimeError(
                    "Loaded prestart state is already moving: "
                    f"speed={state['speed']}"
                )
            if kind == "prestart" and int(state["time"]) > 500:
                raise RuntimeError(
                    "Loaded prestart state has an invalid race timer: "
                    f"time={state['time']}"
                )
        if state["race_state"] not in (113, 115, 117):
            raise RuntimeError(
                f"Loaded state is not a race/countdown state: "
                f"race_state={state['race_state']}"
            )

    def _load_start_state(self):
        """Load and validate the prestart state, retrying transient failures."""
        last_error = None
        for attempt in range(3):
            try:
                try:
                    automatic.focus_mgba()
                except RuntimeError:
                    pass
                self.reader.load_state()
                state = self.reader.read()
                self._validate_start_state(state)
                return state
            except (OSError, ValueError, RuntimeError, TimeoutError) as error:
                last_error = error
                if attempt < 2:
                    time.sleep(0.25)
        raise RuntimeError(
            f"Could not restore a valid start state after 3 attempts: {last_error}"
        )

    def reset(self):
        """Load the saved state and return the prestart visual observation."""
        self._check_window_mode()
        if not config.MGBA_STATE_PATH.exists():
            raise FileNotFoundError(
                f"Missing start state: {config.MGBA_STATE_PATH}. "
                "Run bridge_test.py at a valid race start first."
            )
        self.connect()
        state = self._load_start_state()
        self.reward.reset(state)
        first = self.reader.capture_gray()
        time.sleep(1 / config.FPS)
        second = self.reader.capture_gray()
        state = self.reader.read()
        self.reward.reset(state)
        self._last_frame = second
        self._last_steering_direction = None
        self._steering_streak = 0
        self._episode_steps = 0
        # A new episode has no predecessor, so its first throttle is 0.8 s.
        self._last_executed_action = None
        self.last_state = state
        self.last_info = None
        self.last_features = self.reward.features(state)
        return max_frames(first, second)

    def reset_via_menu(self, paused=False):
        """Restart through the pause menu; kept for manual control tests."""
        self._check_window_mode()
        if not paused:
            self.tap("pause")
            time.sleep(self.MENU_DELAY)
        self.tap("menu_move", direction="down")
        time.sleep(self.MENU_DELAY)
        self.tap("confirm")
        time.sleep(self.RACE_DELAY)

    def start_time_trial(self):
        """Enter Single Player > Time Trial > Trial with character k and track m.

        Both indices start at 1; see CHARACTERS and TRACKS. m covers the 20 GBA
        tracks, and the selected cup must already be unlocked. Start with the
        ROM open in mGBA. The game is rebooted to obtain the default menu
        positions: Single Player, Mario GP, Trial, RANDOM, and Mushroom Cup.
        Menu progress is timed; it is not detected from the game screen.
        """
        raise NotImplementedError(
            "Automatic menu navigation is not implemented. "
            "Enter the desired race manually before loading the training state."
        )

    def tap(self, action, direction=None, steps=1):
        """Press a menu, item, or other one-shot action once."""
        self._check_window_mode()
        if action == "menu_move":
            return automatic.menu_move(direction, steps=steps)
        return TAP_ACTIONS[action]()

    def hold(self, action, seconds=None, direction=None, buttons=(),
             interrupt=None):
        """Hold a driving action for the requested number of seconds."""
        self._check_window_mode()
        duration = self.hold_seconds if seconds is None else seconds
        if action == "spin_turn":
            return automatic.spin_turn(
                direction or "left", seconds=duration, interrupt=interrupt
            )
        if action == "press_buttons":
            return automatic.press_buttons(
                *buttons, seconds=duration, interrupt=interrupt
            )
        if action == "coast":
            return automatic.press_buttons(
                seconds=duration, interrupt=interrupt
            )
        return HOLD_ACTIONS[action](seconds=duration, interrupt=interrupt)

    def is_prestart(self):
        """Return whether the reset state has not crossed the start line yet."""
        if self.last_state is None:
            return False
        lap = self.last_state.get("lap")
        return lap is not None and not 0 <= lap <= config.TOTAL_LAPS

    @property
    def first_action_pending(self):
        """Whether the next step will be the permanent accelerate launch."""
        return self.force_first_action and self._episode_steps == 0

    def available_action_indices(self):
        """Force the launch action, then expose every enabled race action."""
        if self.first_action_pending:
            return (self.FORCED_FIRST_ACTION_INDEX,)
        return self.racing_action_indices()

    def racing_action_indices(self):
        """Return enabled race actions independently of temporary masks."""
        combinations = range(len(self.RACE_ACTIONS))
        duration_count = len(self.ACTION_DURATIONS)
        fixed_offset = config.FIXED_STEERING_DURATION_LEVEL - 1
        allowed = []
        for combination in combinations:
            action = self.RACE_ACTIONS[combination]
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

    def exploration_action_weights(self):
        """Return weighted random-action probabilities for allowed actions."""
        allowed = self.available_action_indices()
        durations = len(self.ACTION_DURATIONS)
        weights = {}
        for combination_index, action in enumerate(self.RACE_ACTIONS):
            if action not in config.ENABLED_ACTIONS:
                continue
            group_weight = config.EXPLORATION_ACTION_WEIGHTS.get(action, 0.0)
            group_indices = [
                combination_index * durations + duration_index
                for duration_index in range(durations)
                if combination_index * durations + duration_index in allowed
            ]
            if not group_indices:
                continue
            for action_index in group_indices:
                weights[action_index] = group_weight / len(group_indices)
        if not any(weights.values()):
            return {action_index: 1.0 for action_index in allowed}
        total = sum(weights.values())
        return {action_index: weight / total for action_index, weight in weights.items()}

    def step(self, action_index, interrupt=None):
        """Execute one action/duration pair and return the RL transition."""
        if self._last_frame is None:
            raise RuntimeError("Call reset() before step()")
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        requested_action_index = int(action_index)
        forced_action = self.force_first_action and self._episode_steps == 0
        executed_action_index = (
            self.FORCED_FIRST_ACTION_INDEX
            if forced_action else requested_action_index
        )
        if executed_action_index not in self.available_action_indices():
            raise ValueError(
                f"Action {executed_action_index} is disabled during prestart; "
                f"allowed={self.available_action_indices()}"
            )
        prestart = self.is_prestart()
        # Resolve the duration only after the forced-launch substitution, so the
        # timing rule sees the action that will really run.
        action, duration = self.decode_action(
            executed_action_index, self._last_executed_action
        )
        duration_level = self.duration_level(executed_action_index)
        self.hold(action, seconds=duration, interrupt=interrupt)
        state = self.reader.read()
        reward, terminated, truncated, info = self.reward.update(
            state, action=action
        )
        repeat_penalty, repeated, steering_direction, steering_streak = (
            repeat_steering_penalty(
                self._last_steering_direction,
                self._steering_streak,
                action,
            )
        )
        reward = float(reward) + repeat_penalty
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
            components_with_target = dict(info.get("components", {}))
            components_with_target["curriculum"] = (
                config.CURRICULUM_TARGET_REWARD
            )
            info["components"] = components_with_target
        current_frame = self.reader.capture_gray()
        observation = max_frames(self._last_frame, current_frame)
        self._last_frame = current_frame
        self.last_state = state
        info = dict(info)
        info["telemetry"] = state
        info["action"] = action
        info["duration"] = duration
        info["duration_level"] = duration_level
        info["action_index"] = executed_action_index
        info["requested_action_index"] = requested_action_index
        info["forced_action"] = forced_action
        info["prestart"] = prestart
        info["prestart_action_mask"] = (
            self.prestart_action_mask and prestart
        )
        info["repeat_action"] = repeated
        info["steering_direction"] = steering_direction
        info["steering_streak"] = steering_streak
        info["target_cp"] = self.target_cp
        info["target_progress"] = self.target_progress
        info["target_reached"] = target_reached
        info["progress"] = progress
        info["lap"] = state.get("lap")
        info["cp"] = state.get("cp")
        info["requested_frames"] = config.action_frames(duration)
        info["previous_action"] = self._last_executed_action
        info["features"] = self.reward.features(state)
        info["components"]["repeat_action"] = repeat_penalty
        self.last_info = info
        self._last_steering_direction = steering_direction
        self._steering_streak = steering_streak
        self._last_executed_action = action
        self.last_features = info["features"]
        self._episode_steps += 1
        return observation, reward, terminated, truncated, info

    def advance_target(self, increment=config.CURRICULUM_CP_INCREMENT):
        if self.target_progress is None:
            self.target_progress = increment
        else:
            self.target_progress += int(increment)
        self.target_cp = self.target_progress
        return self.target_progress

    @property
    def action_count(self):
        return len(self.RACE_ACTIONS) * len(self.ACTION_DURATIONS)

    def decode_action(self, action_index, previous_action=None):
        """Map a flat Q-value index to (action name, duration in seconds)."""
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        action_index = int(action_index)
        durations = len(self.ACTION_DURATIONS)
        action = self.RACE_ACTIONS[action_index // durations]
        duration = config.resolve_action_duration(action, previous_action)
        return action, duration

    def duration_level(self, action_index):
        """Return the selected 1/2/3 duration level for a flat action."""
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        durations = len(self.ACTION_DURATIONS)
        return self.ACTION_DURATIONS[int(action_index) % durations]
