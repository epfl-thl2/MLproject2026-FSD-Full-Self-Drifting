"""Atomic keyboard tests for Mario Kart: Super Circuit in mGBA on Windows.

The keys below match this computer's current mGBA configuration.
"""

import ctypes
import subprocess
import time
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
MGBA_PATH = PROJECT_DIR / "Mario_install" / "mGBA.exe"
GAME_PATH = PROJECT_DIR / "Mario Kart - Super Circuit (USA).gba"

# GBA A=X, B=Z, L=A, R=S on the computer keyboard.
KEYS = {
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "a": 0x58,
    "b": 0x5A,
    "l": 0x41,
    "r": 0x53,
    "start": 0x0D,
    "select": 0x08,
}


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class _KeyboardInput(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class _HardwareInput(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class _InputUnion(ctypes.Union):
    _fields_ = [("mi", _MouseInput), ("ki", _KeyboardInput), ("hi", _HardwareInput)]


class _Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("data", _InputUnion)]


def _focus_mgba():
    """Bring the visible mGBA window to the foreground."""
    user32 = ctypes.windll.user32
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    windows = []

    def find_window(hwnd, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(ctypes.c_void_p(hwnd), title, len(title))
        if "mgba" in title.value.lower() and user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
            windows.append(hwnd)
            return False
        return True

    user32.EnumWindows(callback_type(find_window), 0)
    if not windows:
        raise RuntimeError("Open the game in mGBA before testing buttons.")
    if not user32.SetForegroundWindow(ctypes.c_void_p(windows[0])):
        raise RuntimeError("Could not focus the mGBA window.")
    time.sleep(0.1)


def _send_key(key, release=False):
    """Send one key event to the foreground window."""
    flags = 0x0002 if release else 0
    if key in ("up", "down", "left", "right"):
        flags |= 0x0001  # Arrow keys use the extended-key flag.
    keyboard = _KeyboardInput(KEYS[key], 0, flags, 0, None)
    event = _Input(type=1, data=_InputUnion(ki=keyboard))
    sent = ctypes.windll.user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(event))
    if sent != 1:
        raise ctypes.WinError()


def press_buttons(*buttons, seconds=0.2):
    """Hold GBA buttons together for a duration, then release them."""
    _focus_mgba()
    pressed = []
    try:
        for button in buttons:
            _send_key(button)
            pressed.append(button)
        time.sleep(seconds)
    finally:
        for button in reversed(pressed):
            _send_key(button, release=True)


def select_game():
    """Open Mario Kart: Super Circuit in mGBA."""
    return subprocess.Popen([str(MGBA_PATH), str(GAME_PATH)], cwd=PROJECT_DIR)


def select_single_player(seconds=0.2):
    """Confirm the highlighted Single Player option on the title screen."""
    press_buttons("a", seconds=seconds)


def menu_move(direction, steps=1, seconds=0.2):
    """Move the menu cursor using the GBA direction pad."""
    for _ in range(steps):
        press_buttons(direction, seconds=seconds)
        time.sleep(0.15)


def confirm(seconds=0.2):
    """Confirm the highlighted menu option."""
    press_buttons("a", seconds=seconds)


def cancel(seconds=0.2):
    """Return to the previous menu."""
    press_buttons("b", seconds=seconds)


def accelerate(seconds=0.2):
    """Hold the accelerator."""
    press_buttons("a", seconds=seconds)


def turn_left(seconds=0.2):
    """Accelerate while steering left."""
    press_buttons("a", "left", seconds=seconds)


def turn_right(seconds=0.2):
    """Accelerate while steering right."""
    press_buttons("a", "right", seconds=seconds)


def brake(seconds=0.2):
    """Hold the brake."""
    press_buttons("b", seconds=seconds)


def reverse(seconds=0.2):
    """Reverse after the kart has stopped."""
    press_buttons("down", "b", seconds=seconds)


def jump(seconds=0.2):
    """Make a short jump."""
    press_buttons("r", seconds=seconds)


def drift_left(seconds=0.2):
    """Accelerate and drift left."""
    press_buttons("a", "r", "left", seconds=seconds)


def drift_right(seconds=0.2):
    """Accelerate and drift right."""
    press_buttons("a", "r", "right", seconds=seconds)


def spin_turn(direction="left", seconds=0.2):
    """Turn in place by holding accelerator, brake and a direction."""
    press_buttons("a", "b", direction, seconds=seconds)


def use_item(seconds=0.2):
    """Use the held item (GBA L, computer A)."""
    press_buttons("l", seconds=seconds)


def use_item_backward(seconds=0.2):
    """Shoot a shell backward when one is available."""
    press_buttons("down", "l", seconds=seconds)


def use_item_forward(seconds=0.2):
    """Throw a banana forward when one is available."""
    press_buttons("up", "l", seconds=seconds)


def horn(seconds=0.2):
    """Sound the horn during a race."""
    press_buttons("select", seconds=seconds)


def pause(seconds=0.2):
    """Pause or resume the race."""
    press_buttons("start", seconds=seconds)

