"""Preflight for mGBA state save/load and screen capture.

Put the game at the desired starting position first. Start this script, then
load state_reader.lua in mGBA. The script saves the current state, captures one
frame, loads the saved state, and reads telemetry again.

    python bridge_test.py
    python bridge_test.py --no-load
    python bridge_test.py --capture ..\log\capture_test.bmp
"""

import argparse
import time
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
                        help="Seconds to wait for lap=0, cp=0, race_state 113/115")
    args = parser.parse_args()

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

            deadline = time.monotonic() + args.wait_start
            last_report = 0.0
            while True:
                before = reader.read()
                valid_start = (
                    before["lap"] == 0
                    and before["cp"] == 0
                    and before["race_state"] in (113, 115)
                )
                now = time.monotonic()
                if valid_start:
                    break
                if now >= deadline:
                    if not args.allow_invalid_start:
                        print("Not saving: expected a clean start with lap=0, "
                              "cp=0, and race_state 113/115.", flush=True)
                        print("Drive slightly past the start line, stop, and rerun; "
                              "or pass --allow-invalid-start for diagnostics.",
                              flush=True)
                        return 2
                    break
                if now - last_report >= 1.0:
                    print("Waiting for clean start:", summarize(before), flush=True)
                    last_report = now
                time.sleep(0.25)
            print("Before:", summarize(before), flush=True)
            print("SAVE:", reader.save_state(), flush=True)
            print("State file:", config.MGBA_STATE_PATH, flush=True)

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
