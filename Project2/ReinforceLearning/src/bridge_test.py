"""Preflight for mGBA state save/load and screen capture.

Put the game at the desired starting position first. Start this script, then
load state_reader.lua in mGBA. The script saves the current state, captures one
frame, loads the saved state, and reads telemetry again.

    python bridge_test.py
    python bridge_test.py --no-load
    python bridge_test.py --capture ..\log\capture_test.bmp
"""

import argparse
import atexit
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import automatic
import config
from observation import ObservationReader, save_bmp, write_lua_bridge


SUMMARY_FIELDS = (
    "frame", "generation", "speed", "cp", "lap", "place",
    "race_state", "terrainType", "time", "track",
)


def summarize(state):
    return {name: state[name] for name in SUMMARY_FIELDS}


class Tee:
    """Write every preflight line to both the terminal and a timestamped log."""

    def __init__(self, console, log_file):
        self.console = console
        self.log_file = log_file

    def write(self, text):
        self.console.write(text)
        self.log_file.write(text)
        self.log_file.flush()
        return len(text)

    def flush(self):
        self.console.flush()
        self.log_file.flush()


def open_preflight_log():
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    path = config.LOG_DIR / f"bridge_{datetime.now():%Y%m%d_%H%M%S}.log"
    return path, path.open("w", encoding="utf-8", buffering=1)


def close_preflight_log(console, log_file):
    sys.stdout.flush()
    sys.stdout = console
    log_file.close()


def is_clean_active_start(state):
    return (
        state["lap"] == 0
        and state["cp"] == 0
        and state["race_state"] in (113, 115)
    )


def is_prestart(state, previous):
    """Match a running early timer; paused menus keep time frozen."""
    lap = state["lap"]
    return (
        state["speed"] < 100
        and 0 < state["time"] < 500
        and (lap == 0 or lap > config.TOTAL_LAPS)
        and previous is not None
        and state["time"] > previous["time"]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=config.PORT)
    parser.add_argument("--capture", type=Path,
                        default=config.LOG_DIR / "capture_test.bmp")
    parser.add_argument("--no-load", action="store_true",
                        help="Save and capture without reloading the state")
    parser.add_argument("--allow-invalid-start", action="store_true",
                        help="Save even when lap/cp are not a clean lap-0 state")
    parser.add_argument("--wait-start", type=float, default=30.0,
                        help="Seconds to wait for the selected start condition")
    parser.add_argument("--prestart", action="store_true",
                        help="Save during the countdown before the lights")
    args = parser.parse_args()

    log_path, log_file = open_preflight_log()
    console = sys.stdout
    sys.stdout = Tee(console, log_file)
    atexit.register(close_preflight_log, console, log_file)
    print(f"Preflight log: {log_path}", flush=True)

    reader = ObservationReader(port=args.port)
    try:
        with reader:
            lua_path = write_lua_bridge(port=reader.port)
            print(f"Listening on {reader.host}:{reader.port}", flush=True)
            print("Load this script in mGBA:", lua_path, flush=True)
            print("The game must remain running while the command is handled.",
                  flush=True)
            reader.wait_for_mgba()
            print("Connected.", flush=True)
            print("PING:", reader.ping(), flush=True)

            baseline = reader.read() if args.prestart else None
            baseline_time = baseline["time"] if baseline is not None else 0
            if baseline is not None:
                print("Pause/menu baseline:", summarize(baseline), flush=True)
            deadline = time.monotonic() + args.wait_start
            last_report = 0.0
            previous = baseline
            while True:
                before = reader.read()
                valid_start = (is_prestart(before, previous)
                               if args.prestart
                               else is_clean_active_start(before))
                now = time.monotonic()
                if valid_start:
                    break
                if now >= deadline:
                    if not args.allow_invalid_start:
                        if args.prestart:
                            print("Not saving: prestart requires speed<100, "
                                  "time to advance from the pause baseline, "
                                  "and lap=0 or uninitialized.",
                                  flush=True)
                            print("Use the logged Waiting samples to inspect "
                                  "race_state and timing.", flush=True)
                        else:
                            print("Not saving: expected lap=0, cp=0, "
                                  "and race_state 113/115.", flush=True)
                            print("Drive slightly past the start line, stop, "
                                  "and rerun.", flush=True)
                        print("Use --allow-invalid-start only for diagnostics.",
                              flush=True)
                        return 2
                    break
                if now - last_report >= 1.0:
                    label = "prestart" if args.prestart else "clean start"
                    print(f"Waiting for {label}:", summarize(before), flush=True)
                    last_report = now
                previous = before
                time.sleep(0.25)
            print("Before:", summarize(before), flush=True)
            print("SAVE:", reader.save_state(), flush=True)
            print("State file:", config.MGBA_STATE_PATH, flush=True)
            metadata = {
                "kind": "prestart" if args.prestart else "active",
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "telemetry": summarize(before),
            }
            config.MGBA_STATE_META_PATH.parent.mkdir(parents=True, exist_ok=True)
            config.MGBA_STATE_META_PATH.write_text(
                json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
            )
            print("State metadata:", config.MGBA_STATE_META_PATH, flush=True)

            try:
                automatic.focus_mgba()
            except RuntimeError as error:
                print("Focus warning:", error, flush=True)
            rgb = reader.capture_rgb()
            gray = reader.capture_gray()
            bmp_path = save_bmp(args.capture, rgb)
            print(f"Capture: rgb={rgb.shape} gray={gray.shape} "
                  f"min={gray.min()} max={gray.max()} file={bmp_path}",
                  flush=True)

            if not args.no_load:
                print("LOAD:", reader.load_state(), flush=True)
                after = reader.read()
                print("After:", summarize(after), flush=True)
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nPreflight failed: {error}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
