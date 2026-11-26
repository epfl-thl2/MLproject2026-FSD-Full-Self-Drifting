"""Manual, read-only mGBA telemetry test. No training and no automatic driving.

    python test2.py
    python test2.py --seconds 180 --interval 0.5
    python test2.py --raw
    python test2.py --prepare-only

First select Time Trial, a car and a track manually. Start this program, then
load the printed Lua path through mGBA Tools > Scripting > Load script.
Keep the game running; manually accelerate, brake, go off-road and finish a
lap while comparing the terminal fields to the screen. Ctrl+C stops reading.
Restart this program and reload Lua for a new connection.
"""

import argparse
import atexit
import sys
import time
from datetime import datetime

import config
from observation import ObservationReader, race_progress, write_lua_bridge
from reward import RewardCalculator


class Tee:
    """Write every console line to the console and the run log."""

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


def open_run_log():
    """Create a timestamped telemetry log under ReinforceLearning/log."""
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    path = config.LOG_DIR / f"telemetry_{datetime.now():%Y%m%d_%H%M%S}.log"
    return path, path.open("w", encoding="utf-8", buffering=1)


def close_run_log(console, log_file):
    """Flush the tee and restore the original process stdout."""
    sys.stdout.flush()
    sys.stdout = console
    log_file.close()


def print_snapshot(state, previous):
    """Show decoded values and raw bytes; '*' marks a changed value."""
    delta = "-" if previous is None else str(state["frame"] - previous["frame"])
    print(f"\nROM={state['game_code']}  frame={state['frame']}  delta={delta}  "
          f"generation={state['generation']}  GBA keys=0x{state['keys']:03X}")
    print(f"{'Field':18} {'Value':>18}  {'Address':10} {'Type':5} Raw bytes")
    for name, (address, dtype) in config.MEMORY_FIELDS.items():
        mark = "*" if previous is not None and state[name] != previous[name] else " "
        raw = state["raw"][name].hex(" ")
        print(f"{mark}{name:17} {state[name]:18}  0x{address:08X} {dtype:5} {raw}")
    print("Candidate unwrapped checkpoint:", race_progress(state))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=config.TEST_SECONDS)
    parser.add_argument("--interval", type=float, default=config.TEST_INTERVAL)
    parser.add_argument("--port", type=int, default=config.PORT)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--raw", action="store_true", help="Show raw bytes on every snapshot")
    args = parser.parse_args()
    if args.prepare_only:
        print(write_lua_bridge(port=args.port))
        return

    log_path, log_file = open_run_log()
    console = sys.stdout
    sys.stdout = Tee(console, log_file)
    atexit.register(close_run_log, console, log_file)
    print(f"Log file: {log_path}", flush=True)
    if args.interval > 0:
        print(f"Snapshot interval: {args.interval:.3f}s "
              f"({1 / args.interval:.2f} Hz)", flush=True)
    else:
        print("Snapshot interval: as fast as possible", flush=True)

    reader = ObservationReader(port=args.port)
    try:
        with reader:
            path = write_lua_bridge(port=reader.port)
            print(f"Listening on {reader.host}:{reader.port}", flush=True)
            print("In mGBA: Tools > Scripting > Load script:", flush=True)
            print(path, flush=True)
            print("Select Time Trial/car/track manually. Resume the emulator.", flush=True)
            print("Lua only reads state. All reward values below are provisional.", flush=True)
            print("If focus loss pauses mGBA, keep its game window focused.", flush=True)
            reader.wait_for_mgba()
            print("Connected. Drive manually; Ctrl+C stops the test.", flush=True)
            print("Check speed/brake, checkpoint/lap, terrain, reverse and finish flags.")
            rewards = RewardCalculator()
            previous = None
            end = time.monotonic() + args.seconds
            count = 0
            while time.monotonic() < end:
                state = reader.read()
                if args.raw or previous is None:
                    print_snapshot(state, previous)
                value, terminated, truncated, info = rewards.update(state)
                print(f"frame={state['frame']} track={state['track']} "
                      f"course={state['courseType']} lap={state['lap']} "
                      f"cp={state['cp']} place={state['place']} speed={state['speed']} "
                      f"terrain={state['terrainType']} "
                      f"state={state['race_state']} hit={state['hit']} "
                      f"backwards={state['isGoingBackwards']} time={state['time']} "
                      f"reward={value:.3f}", flush=True)
                components = {k: round(v, 3) for k, v in info["components"].items() if v}
                if args.raw or any(v for k, v in components.items() if k != "time"):
                    print("Reward components:", components)
                if info["reason"] and (args.raw or terminated or truncated or previous is None):
                    print("Reason:", info["reason"])
                if terminated or truncated:
                    print("Reward preview re-baselined; telemetry reading continues.")
                    rewards.reset(state)
                previous = state
                count += 1
                time.sleep(max(0.0, args.interval))
            print(f"\nReceived {count} snapshots. This checks transport, not field meanings.")
    except KeyboardInterrupt:
        print("\nStopped. No game input was sent.")
    except TimeoutError:
        print("\nNo telemetry in time. Check Lua console errors and whether mGBA is paused.")
        print("Restart test2.py, reload the generated Lua script, and resume the game.")
        return 1
    except (OSError, ValueError) as error:
        print(f"\nRead test failed: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
