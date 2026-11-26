"""mGBA-based Mario Kart environment with visual observations and rewards."""

import json
import time

import automatic
import config
from observation import ObservationReader, max_frames, write_lua_bridge
from reward import RewardCalculator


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
        "coast",
        "accelerate",
        "turn_left",
        "turn_right",
        "brake",
        "reverse",
        "drift_left",
        "drift_right",
    )

    def __init__(self, hold_seconds=0.2, show_window=True, reader=None,
                 reward_calculator=None, connect_timeout=config.CONNECT_TIMEOUT,
                 action_seconds=config.ACTION_SECONDS):
        self.hold_seconds = hold_seconds
        self.action_seconds = action_seconds
        self.show_window = show_window
        self.process = None
        self.reader = reader
        self.reward = reward_calculator or RewardCalculator()
        self.connect_timeout = connect_timeout
        self._owns_reader = reader is None
        self.connected = bool(reader is not None and reader.client is not None)
        self._last_frame = None
        self.last_state = None
        self.last_info = None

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

    def reset(self):
        """Load the saved state and return the prestart visual observation."""
        self._check_window_mode()
        if not config.MGBA_STATE_PATH.exists():
            raise FileNotFoundError(
                f"Missing start state: {config.MGBA_STATE_PATH}. "
                "Run bridge_test.py at a valid race start first."
            )
        self.connect()
        try:
            automatic.focus_mgba()
        except RuntimeError:
            pass
        self.reader.load_state()
        state = self.reader.read()
        if config.MGBA_STATE_META_PATH.exists():
            metadata = json.loads(config.MGBA_STATE_META_PATH.read_text(encoding="utf-8"))
            if metadata.get("kind") not in ("prestart", "active"):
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
        if state["race_state"] not in (113, 115, 117):
            raise RuntimeError(
                f"Loaded state is not a race/countdown state: "
                f"race_state={state['race_state']}"
            )
        self.reward.reset(state)
        first = self.reader.capture_gray()
        time.sleep(1 / config.FPS)
        second = self.reader.capture_gray()
        state = self.reader.read()
        self.reward.reset(state)
        self._last_frame = second
        self.last_state = state
        self.last_info = None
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

    def hold(self, action, seconds=None, direction=None, buttons=()):
        """Hold a driving action for the requested number of seconds."""
        self._check_window_mode()
        duration = self.hold_seconds if seconds is None else seconds
        if action == "spin_turn":
            return automatic.spin_turn(direction or "left", seconds=duration)
        if action == "press_buttons":
            return automatic.press_buttons(*buttons, seconds=duration)
        if action == "coast":
            return automatic.press_buttons(seconds=duration)
        return HOLD_ACTIONS[action](seconds=duration)

    def step(self, action_index):
        """Execute one discrete action and return observation/reward/done/info."""
        if self._last_frame is None:
            raise RuntimeError("Call reset() before step()")
        if not 0 <= action_index < self.action_count:
            raise IndexError(f"Action index out of range: {action_index}")
        action = self.RACE_ACTIONS[action_index]
        self.hold(action, seconds=self.action_seconds)
        state = self.reader.read()
        reward, terminated, truncated, info = self.reward.update(state)
        current_frame = self.reader.capture_gray()
        observation = max_frames(self._last_frame, current_frame)
        self._last_frame = current_frame
        self.last_state = state
        info = dict(info)
        info["telemetry"] = state
        info["action"] = action
        info["action_index"] = action_index
        self.last_info = info
        return observation, reward, terminated, truncated, info

    @property
    def action_count(self):
        return len(self.RACE_ACTIONS)
