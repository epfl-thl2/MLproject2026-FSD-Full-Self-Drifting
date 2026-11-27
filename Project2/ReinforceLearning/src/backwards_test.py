"""High-rate telemetry and screenshot log for calibrating isGoingBackwards.

The script does not send game controls. Start a race, start this script, load
state_reader.lua in mGBA, then perform the actions manually.

Controls on this machine:
    X                       accelerate (GBA A)
    Z                       brake (GBA B)
    Down + Z                reverse after stopping
    X + S + Left/Right      left/right drift
    X + Z + Left/Right      left/right spin turn
    X                       accelerate
"""

import argparse
import time
from collections import Counter
from datetime import datetime

import config
from observation import ObservationReader, save_bmp, write_lua_bridge


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=120.0)
    parser.add_argument("--interval", type=float, default=0.1)
    parser.add_argument("--port", type=int, default=config.PORT)
    parser.add_argument("--max-screenshots", type=int, default=40)
    args = parser.parse_args()

    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = config.LOG_DIR / f"backwards_{stamp}.log"
    screenshot_dir = config.LOG_DIR / f"backwards_{stamp}"
    screenshot_dir.mkdir(parents=True, exist_ok=True)

    reader = ObservationReader(port=args.port)
    counts = Counter()
    screenshots = 0
    try:
        with log_path.open("w", encoding="utf-8", buffering=1) as log:
            def record(text):
                print(text, flush=True)
                log.write(text + "\n")

            record(f"Backwards log: {log_path}")
            record("Controls: X=accelerate, Z=brake, Down+Z=reverse, "
                   "X+S+Left/Right=drift, X+Z+Left/Right=spin turn")
            record("Suggested sequence: stationary, accelerate, left/right turns, "
                   "brake, reverse, drift, spin turn, then back up.")

            with reader:
                lua_path = write_lua_bridge(port=reader.port)
                record(f"Listening on {reader.host}:{reader.port}")
                record(f"Load this script in mGBA: {lua_path}")
                reader.wait_for_mgba()
                record("Connected. Start the race and perform the actions now.")

                start = time.monotonic()
                end = start + args.seconds
                last_value = None
                while time.monotonic() < end:
                    state = reader.read()
                    value = state["isGoingBackwards"]
                    counts[value] += 1
                    record(
                        f"elapsed={time.monotonic() - start:7.3f} "
                        f"frame={state['frame']} keys=0x{state['keys']:03X} "
                        f"speed={state['speed']:4d} back={value:2d} "
                        f"terrain={state['terrainType']} lap={state['lap']} "
                        f"cp={state['cp']} place={state['place']} "
                        f"lakitu={state['lakituOnScreen']} coins={state['coins']} "
                        f"hit={state['hit']} state={state['race_state']} "
                        f"time={state['time']}"
                    )

                    if value != last_value and screenshots < args.max_screenshots:
                        rgb = reader.capture_rgb()
                        bmp_path = screenshot_dir / (
                            f"back_{value:02d}_frame_{state['frame']}.bmp"
                        )
                        save_bmp(bmp_path, rgb)
                        record(f"SCREENSHOT back={value} file={bmp_path}")
                        screenshots += 1
                    last_value = value
                    time.sleep(max(0.02, args.interval))

            record(f"Summary counts: {dict(sorted(counts.items()))}")
            record(f"Screenshots: {screenshots} in {screenshot_dir}")
            record("Recording finished.")
    except KeyboardInterrupt:
        print("\nStopped by user.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nBackwards test failed: {error}", flush=True)
        return 1
    finally:
        reader.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
