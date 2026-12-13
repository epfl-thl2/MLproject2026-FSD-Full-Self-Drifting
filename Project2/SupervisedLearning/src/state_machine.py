"""Hysteretic normal/recover state machine shared by control and voice."""

from __future__ import annotations


class RecoveryStateMachine:
    def __init__(self, enter_prob: float, exit_prob: float,
                 enter_frames: int, exit_seconds: float,
                 min_seconds: float, max_seconds: float = 1.0,
                 cooldown_seconds: float = 0.5):
        self.enter_prob = float(enter_prob)
        self.exit_prob = float(exit_prob)
        self.enter_frames = max(1, int(enter_frames))
        self.exit_seconds = float(exit_seconds)
        self.min_seconds = float(min_seconds)
        self.max_seconds = float(max_seconds)
        self.cooldown_seconds = float(cooldown_seconds)
        self.active = False
        self.enter_count = 0
        self.active_since = 0.0
        self.exit_since = None
        self.cooldown_until = 0.0
        self.enters = 0
        self.exits = 0

    def update(self, probability: float, now: float,
               allow_enter: bool = True):
        transition = None
        if not self.active:
            if not allow_enter or now < self.cooldown_until:
                self.enter_count = 0
                return False, None
            if probability >= self.enter_prob:
                self.enter_count += 1
            else:
                self.enter_count = 0
            if self.enter_count >= self.enter_frames:
                self.active = True
                self.active_since = now
                self.exit_since = None
                self.enter_count = 0
                self.enters += 1
                transition = "enter"
        else:
            duration = now - self.active_since
            if duration >= self.max_seconds:
                self.active = False
                self.exit_since = None
                self.cooldown_until = now + self.cooldown_seconds
                self.exits += 1
                transition = "timeout"
            elif probability < self.exit_prob:
                if self.exit_since is None:
                    self.exit_since = now
                elif (
                    now - self.exit_since >= self.exit_seconds
                    and duration >= self.min_seconds
                ):
                    self.active = False
                    self.exit_since = None
                    self.cooldown_until = now + self.cooldown_seconds
                    self.exits += 1
                    transition = "exit"
            else:
                self.exit_since = None
        return self.active, transition
