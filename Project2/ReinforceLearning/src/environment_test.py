"""Manual smoke test for reset/step, rewards and visual observations.

Start this script, load state_reader.lua in mGBA, then let it run. The saved
mgba_start.state is loaded first and the selected action is repeated.

    python environment_test.py --steps 60 --action 0
"""

import argparse

from enviroment import MarioKartEnvironment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--action", type=int, default=0,
                        help="Flat action index; accelerate/level1 is index 0")
    parser.add_argument("--no-force-first-action", action="store_true",
                        help="Do not replace the first episode action with accelerate/level1")
    parser.add_argument("--no-prestart-action-mask", action="store_true",
                        help="Allow reverse and drift before the start line")
    args = parser.parse_args()

    env = MarioKartEnvironment(
        force_first_action=not args.no_force_first_action,
        prestart_action_mask=not args.no_prestart_action_mask,
    )
    try:
        print(f"Action count: {env.action_count} "
              f"(action combinations × {len(env.ACTION_DURATIONS)} durations)",
              flush=True)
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
                f"duration={info.get('duration')} "
                f"level={info.get('duration_level')} "
                f"forced={info.get('forced_action', False)} "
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
