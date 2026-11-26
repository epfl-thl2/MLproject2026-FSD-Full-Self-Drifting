"""Manual smoke test for reset/step, rewards and visual observations.

Start this script, load state_reader.lua in mGBA, then let it run. The saved
mgba_start.state is loaded first and the selected action is repeated.

    python environment_test.py --steps 5 --action 1
"""

import argparse

import config
from enviroment import MarioKartEnvironment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--action", type=int, default=1)
    parser.add_argument("--hold-seconds", type=float, default=config.ACTION_SECONDS)
    args = parser.parse_args()

    env = MarioKartEnvironment(action_seconds=args.hold_seconds)
    try:
        print(f"Action hold time: {args.hold_seconds:.3f}s", flush=True)
        observation = env.reset()
        print(f"Initial observation: shape={observation.shape} "
              f"min={observation.min()} max={observation.max()}", flush=True)
        for step in range(args.steps):
            observation, reward, terminated, truncated, info = env.step(args.action)
            state = info["telemetry"]
            components = {k: round(v, 3)
                          for k, v in info["components"].items() if v}
            print(
                f"step={step + 1} action={info['action']} reward={reward:.3f} "
                f"done={terminated} trunc={truncated} "
                f"obs={observation.shape} speed={state['speed']} "
                f"lap={state['lap']} cp={state['cp']} time={state['time']} "
                f"reason={info['reason']} components={components}",
                flush=True,
            )
            if terminated or truncated:
                break
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print(f"\nEnvironment test failed: {error}", flush=True)
        return 1
    finally:
        env.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
