"""Atomic controls for Mario Kart: Super Circuit in mGBA.

Confirm selections with Enter. Menu directions and other one-shot actions
use a fixed short tap. Driving actions accept a hold duration in seconds.
"""

import ctypes
import platform
import subprocess
import time
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[2]
MGBA_PATH = PROJECT_DIR / "Mario_install" / "mGBA.exe"
GAME_PATH = PROJECT_DIR / "Mario Kart - Super Circuit (USA).gba"
TAP_SECONDS = 0.1
MENU_GAP = 0.15

# GBA A=X, B=Z, L=A, R=S, Start=Enter, Select=Backspace.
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

# Hardware key codes used by CGEventSourceKeyState on macOS.  These describe
# the physical keys used by the existing mGBA mapping, not Unicode characters.
MAC_KEY_CODES = {
    "up": 126,
    "down": 125,
    "left": 123,
    "right": 124,
    "a": 7,       # X key -> GBA A
    "b": 6,       # Z key -> GBA B
    "l": 0,       # A key -> GBA L
    "r": 1,       # S key -> GBA R
    "start": 36,  # Return
    "select": 51, # Delete/Backspace
    "q": 12,
    "t": 17,
    # Stage 2 control keys (not mapped to GBA buttons).
    "e": 14,      # end-teaching
    "c": 8,       # confirm resume
    "y": 16,      # save
    "n": 45,      # retry (new attempt)
    "d": 2,       # discard
}


def key_down(name):
    """Return whether a physical control key is held on Windows or macOS."""
    if platform.system() == "Windows":
        virtual_key = KEYS.get(name, name)
        if isinstance(virtual_key, str):
            virtual_key = ord(virtual_key.upper())
        return bool(ctypes.windll.user32.GetAsyncKeyState(int(virtual_key)) & 0x8000)
    if platform.system() == "Darwin":
        key_code = MAC_KEY_CODES.get(str(name).lower())
        if key_code is None:
            raise ValueError(f"No macOS key code configured for {name!r}")
        application_services = ctypes.CDLL(
            "/System/Library/Frameworks/ApplicationServices.framework/"
            "ApplicationServices"
        )
        application_services.CGEventSourceKeyState.argtypes = [
            ctypes.c_uint32, ctypes.c_uint16
        ]
        application_services.CGEventSourceKeyState.restype = ctypes.c_bool
        return bool(application_services.CGEventSourceKeyState(0, int(key_code)))
    raise RuntimeError("Physical key state is supported only on Windows and macOS")


def require_operator_input_access():
    """Fail before starting collection when global keyboard access is denied.

    Read-only preflight: never requests or changes macOS permissions.
    Accessibility can also authorize keyboard observation on macOS.
    """
    if platform.system() != "Darwin":
        return
    services = ctypes.CDLL(
        "/System/Library/Frameworks/ApplicationServices.framework/"
        "ApplicationServices"
    )
    preflight = services.CGPreflightListenEventAccess
    preflight.argtypes = []
    preflight.restype = ctypes.c_bool
    trusted = services.AXIsProcessTrusted
    trusted.argtypes = []
    trusted.restype = ctypes.c_bool
    if not preflight() and not trusted():
        raise RuntimeError(
            "KEYBOARD ACCESS REQUIRED: macOS has not authorized this host to "
            "read operator keys. In System Settings > Privacy & Security > "
            "Input Monitoring, enable the app launching Python (Codex when "
            "launched by the agent, Terminal when launched there), then restart "
            "that app if macOS requests it. Collection has not started."
        )


_FRONTMOST_CACHE = (0.0, None)


def frontmost_app_bundle():
    """Return the foreground application's bundle id without Accessibility.

    On macOS this uses JXA/AppKit rather than System Events, so the query does
    not require the accessibility permission that the menu-based pause path
    needs.  Cached briefly because key polling runs every decision step.
    """
    global _FRONTMOST_CACHE
    if platform.system() != "Darwin":
        return None
    now = time.monotonic()
    if now - _FRONTMOST_CACHE[0] < 0.25:
        return _FRONTMOST_CACHE[1]
    script = ('ObjC.import("AppKit"); '
              '$.NSWorkspace.sharedWorkspace.frontmostApplication.bundleIdentifier.js')
    try:
        result = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", script],
            capture_output=True, text=True, check=False, timeout=2.0,
        )
        value = result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        value = None
    if value is None and not getattr(frontmost_app_bundle, "warned", False):
        frontmost_app_bundle.warned = True
        print(
            "WARNING: cannot identify the frontmost application; Stage 2 "
            "control keys will be read from the physical keyboard. Keep "
            "mGBA focused while collecting.",
            flush=True,
        )
    _FRONTMOST_CACHE = (now, value)
    return value


def frontmost_is_mgba():
    """True only when mGBA owns the keyboard focus (macOS)."""
    if platform.system() != "Darwin":
        return True
    bundle = frontmost_app_bundle()
    # Some macOS/mGBA combinations expose no frontmostApplication through
    # the non-Accessibility AppKit query.  Treating that as ``False`` makes
    # every operator key silently disappear, even when mGBA visibly owns the
    # screen.  Continue to reject a *known* non-mGBA foreground app, but fail
    # open when the OS cannot identify one and warn the operator above.
    if bundle is None:
        return True
    return "mgba" in bundle.lower()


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
    if platform.system() == "Darwin":
        # Fixed-frame controls are injected by the Lua bridge and do not need
        # application focus.  `open -a mGBA` can send an open event to an
        # existing macOS instance and tear down its active scripting socket.
        return
    if platform.system() != "Windows":
        raise RuntimeError("Focusing mGBA is supported only on Windows and macOS")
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
    virtual_key = KEYS[key] if isinstance(key, str) else key
    keyboard = _KeyboardInput(virtual_key, 0, flags, 0, None)
    event = _Input(type=1, data=_InputUnion(ki=keyboard))
    sent = ctypes.windll.user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(event))
    if sent != 1:
        raise ctypes.WinError()


def press_buttons(*buttons, seconds=0.2, interrupt=None):
    """Hold a GBA button combination until duration or an interrupt."""
    pressed = []
    try:
        for button in buttons:
            _send_key(button)
            pressed.append(button)
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if interrupt is not None and interrupt():
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.01, remaining))
    finally:
        for button in reversed(pressed):
            _send_key(button, release=True)


def focus_mgba():
    """Bring the visible mGBA game window to the foreground."""
    _focus_mgba()


def wait_for_mgba_ui(timeout=20.0):
    """Wait until the macOS game window and scripting menu are usable."""
    if platform.system() != "Darwin":
        return
    script = r'''
tell application "System Events"
    if not (exists process "mGBA") then return "WAIT"
    tell process "mGBA"
        if not (exists menu "Tools" of menu bar 1) then return "WAIT"
        if not (exists first window whose name does not contain "Scripting") then return "WAIT"
    end tell
end tell
return "READY"
'''
    deadline = time.monotonic() + float(timeout)
    last_detail = "mGBA process not visible"
    while time.monotonic() < deadline:
        result = subprocess.run(
            ["osascript", "-e", script], capture_output=True, text=True,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip() == "READY":
            return
        last_detail = result.stderr.strip() or result.stdout.strip() or last_detail
        time.sleep(0.25)
    raise TimeoutError(f"mGBA UI did not become ready: {last_detail}")


def load_mgba_script(path):
    """Load a Lua file through the macOS mGBA UI.

    mGBA 0.10.5 exposes no command-line script option.  This opt-in helper is
    used by the evaluator to avoid repeating Tools > Scripting > Load Script.
    It requires the terminal/Python host to have macOS Accessibility access.
    """
    if platform.system() != "Darwin":
        raise RuntimeError("Automatic Lua loading is currently supported on macOS only")
    apple_script = r'''
on run argv
    set luaPath to item 1 of argv
    set luaCommand to "dofile(" & quote & luaPath & quote & ")"
    tell application "System Events"
        tell process "mGBA"
            set frontmost to true
            if not (exists window "Scripting") then
                if exists menu item "Scripting…" of menu "Tools" of menu bar 1 then
                    click menu item "Scripting…" of menu "Tools" of menu bar 1
                else
                    click menu item "Scripting..." of menu "Tools" of menu bar 1
                end if
                delay 0.4
            end if
            set scriptingWindow to first window whose name contains "Scripting"
            set scriptPane to splitter group 1 of scriptingWindow
            set value of text field 1 of scriptPane to "if MKSC_reader then MKSC_reader.stop() end"
            click button "Run" of scriptPane
            delay 0.5
            set value of text field 1 of scriptPane to luaCommand
            click button "Run" of scriptPane
            delay 0.4
            try
                set gameWindow to first window whose name does not contain "Scripting"
                perform action "AXRaise" of gameWindow
                set gamePosition to position of gameWindow
                click at {(item 1 of gamePosition) + 120, (item 2 of gamePosition) + 120}
            end try
        end tell
    end tell
end run
'''
    result = subprocess.run(
        ["osascript", "-e", apple_script, str(Path(path).resolve())],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
        raise RuntimeError(
            "Could not load the mGBA Lua script automatically. Grant "
            f"Accessibility access to the terminal/Python host, then retry: {detail}"
        )


def load_mgba_state(path):
    """Load an mGBA state file through the macOS scripting console."""
    if platform.system() != "Darwin":
        raise RuntimeError("Automatic state loading is currently supported on macOS only")
    apple_script = r'''
on run argv
    set statePath to item 1 of argv
    set stateCommand to "emu:loadStateFile(" & quote & statePath & quote & ")"
    tell application "System Events"
        tell process "mGBA"
            set frontmost to true
            if not (exists window "Scripting") then
                if exists menu item "Scripting…" of menu "Tools" of menu bar 1 then
                    click menu item "Scripting…" of menu "Tools" of menu bar 1
                else
                    click menu item "Scripting..." of menu "Tools" of menu bar 1
                end if
                delay 0.4
            end if
            set scriptingWindow to first window whose name contains "Scripting"
            set scriptPane to splitter group 1 of scriptingWindow
            set value of text field 1 of scriptPane to stateCommand
            click button "Run" of scriptPane
            delay 0.4
            try
                set gameWindow to first window whose name does not contain "Scripting"
                perform action "AXRaise" of gameWindow
                set gamePosition to position of gameWindow
                click at {(item 1 of gamePosition) + 120, (item 2 of gamePosition) + 120}
            end try
        end tell
    end tell
end run
'''
    result = subprocess.run(
        ["osascript", "-e", apple_script, str(Path(path).resolve())],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
        raise RuntimeError(
            f"Could not load the mGBA state through the scripting console: {detail}"
        )


def _set_mgba_paused(paused: bool, timeout: float = 5.0):
    """Set mGBA's pause state via the Emulation menu (macOS only).

    In mGBA 0.10.5 the item remains labelled *Pause* in both states and uses
    ``AXMenuItemMarkChar`` (a check mark) to expose whether it is active.  Read
    that mark before clicking so pause/resume are genuinely idempotent.  Focus
    is not changed because physical-key polling is global on macOS.
    """
    if platform.system() != "Darwin":
        raise RuntimeError("mGBA pause/resume is supported on macOS only")
    desired = "true" if paused else "false"
    apple_script = f'''
tell application "System Events"
    tell process "mGBA"
        if not (exists menu item "Pause" of menu "Emulation" of menu bar 1) then
            error "mGBA Pause menu item is unavailable"
        end if
        set pauseItem to menu item "Pause" of menu "Emulation" of menu bar 1
        set markValue to value of attribute "AXMenuItemMarkChar" of pauseItem
        set isPaused to (markValue is not missing value and markValue is not "")
        set wantPaused to {desired}
        if isPaused is not wantPaused then click pauseItem
    end tell
end tell
'''
    deadline = time.monotonic() + float(timeout)
    last_detail = "mGBA Pause menu item is unavailable"
    while time.monotonic() < deadline:
        try:
            result = subprocess.run(
                ["osascript", "-e", apple_script],
                capture_output=True, text=True, check=False,
                timeout=max(0.1, deadline - time.monotonic()),
            )
        except subprocess.TimeoutExpired:
            last_detail = "AppleScript timed out while waiting for the Pause menu"
            continue
        if result.returncode == 0:
            return
        last_detail = result.stderr.strip() or result.stdout.strip() or last_detail
        time.sleep(min(0.1, max(0.0, deadline - time.monotonic())))
    raise TimeoutError(f"Could not change mGBA pause state: {last_detail}")


def pause_mgba():
    """Pause the mGBA emulator (macOS)."""
    _set_mgba_paused(True)


def resume_mgba():
    """Resume the mGBA emulator (macOS)."""
    _set_mgba_paused(False)


def notify_user(title: str, message: str) -> None:
    """Emit a short local notification without changing application focus."""
    if platform.system() == "Darwin":
        script = r'''
on run argv
    display notification (item 2 of argv) with title (item 1 of argv) sound name "Glass"
end run
'''
        result = subprocess.run(
            ["osascript", "-e", script, str(title), str(message)],
            capture_output=True, text=True, check=False, timeout=5.0,
        )
        if result.returncode:
            detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
            raise RuntimeError(f"Could not show notification: {detail}")
        return
    if platform.system() == "Windows":
        ctypes.windll.user32.MessageBeep(0x00000040)
        return
    print("\a", end="", flush=True)


def _tap_buttons(*buttons):
    """Press and release once using the fixed TAP_SECONDS pulse."""
    _focus_mgba()
    press_buttons(*buttons, seconds=TAP_SECONDS)


def select_game():
    """Open Mario Kart: Super Circuit in mGBA."""
    return subprocess.Popen([str(MGBA_PATH), str(GAME_PATH)], cwd=PROJECT_DIR)


def reset_game():
    """Tap Ctrl+R to reboot the emulator, rather than retry the current race."""
    _tap_buttons(0x11, 0x52)


def select_single_player():
    """Press Enter while Single Player is highlighted."""
    confirm()


def menu_move(direction, steps=1):
    """Tap up, down, left, or right once per step; do not confirm."""
    for _ in range(steps):
        _tap_buttons(direction)
        time.sleep(MENU_GAP)


def confirm():
    """Tap Enter (GBA Start) once to confirm the current selection."""
    _tap_buttons("start")


def cancel():
    """Tap Z (GBA B) once to cancel the current selection."""
    _tap_buttons("b")


def accelerate(seconds=0.2, interrupt=None):
    """Hold X (GBA A) to accelerate."""
    press_buttons("a", seconds=seconds, interrupt=interrupt)


def turn_left(seconds=0.2, interrupt=None):
    """Accelerate while steering left."""
    press_buttons("a", "left", seconds=seconds, interrupt=interrupt)


def turn_right(seconds=0.2, interrupt=None):
    """Accelerate while steering right."""
    press_buttons("a", "right", seconds=seconds, interrupt=interrupt)


def reverse_left_turn(seconds=0.2, interrupt=None):
    """Reverse while steering right, producing a left turn in reverse."""
    press_buttons("down", "b", "right", seconds=seconds, interrupt=interrupt)


def reverse_right_turn(seconds=0.2, interrupt=None):
    """Reverse while steering left, producing a right turn in reverse."""
    press_buttons("down", "b", "left", seconds=seconds, interrupt=interrupt)


def brake(seconds=0.2, interrupt=None):
    """Hold Z (GBA B) to brake."""
    press_buttons("b", seconds=seconds, interrupt=interrupt)


def reverse(seconds=0.2, interrupt=None):
    """Reverse after the kart has stopped."""
    press_buttons("down", "b", seconds=seconds, interrupt=interrupt)


def jump(seconds=0.2, interrupt=None):
    """Make a short jump by holding S (GBA R)."""
    press_buttons("r", seconds=seconds, interrupt=interrupt)


def drift_left(seconds=0.2, interrupt=None):
    """Accelerate and drift left."""
    press_buttons("a", "r", "left", seconds=seconds, interrupt=interrupt)


def drift_right(seconds=0.2, interrupt=None):
    """Accelerate and drift right."""
    press_buttons("a", "r", "right", seconds=seconds, interrupt=interrupt)


def spin_turn(direction="left", seconds=0.2, interrupt=None):
    """Hold X, Z, and the requested direction to turn in place."""
    press_buttons("a", "b", direction, seconds=seconds, interrupt=interrupt)


def use_item(seconds=0.2):
    """Hold keyboard A (GBA L) to use the held item."""
    press_buttons("l", seconds=seconds)


def use_item_backward(seconds=0.2):
    """Shoot a shell backward when one is available."""
    press_buttons("down", "l", seconds=seconds)


def use_item_forward(seconds=0.2):
    """Throw a banana forward when one is available."""
    press_buttons("up", "l", seconds=seconds)


def horn(seconds=0.2):
    """Hold Backspace (GBA Select) to sound the horn."""
    press_buttons("select", seconds=seconds)


def pause(seconds=0.2):
    """Hold Enter (GBA Start) to pause or resume a race."""
    press_buttons("start", seconds=seconds)

