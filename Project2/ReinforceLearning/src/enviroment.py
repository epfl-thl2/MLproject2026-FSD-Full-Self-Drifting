"""Control Mario Kart in mGBA with the tested atomic keyboard functions.

This module handles actions, menu navigation, and restarting a Time Trial.
Reading observations and calculating rewards still need separate interfaces.
"""

import time

import automatic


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

    def __init__(self, hold_seconds=0.2, show_window=True):
        self.hold_seconds = hold_seconds
        self.show_window = show_window
        self.process = None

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

    def reset(self, paused=False):
        """Restart the current race through the pause menu's TRY AGAIN option.

        Call during an active Time Trial. If the pause menu is already open
        with CONTINUE selected, pass paused=True.
        """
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
        print("no recent function")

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

    def step(self, action_index, seconds=None):
        """Perform one racing action by index; observation/reward come later."""
        action = self.RACE_ACTIONS[action_index]
        self.hold(action, seconds=seconds)

    @property
    def action_count(self):
        return len(self.RACE_ACTIONS)
