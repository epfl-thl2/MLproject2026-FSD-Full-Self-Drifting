"""Smoke test for the fixed-frame Stable-Retro backend."""

import argparse

from retro_env import RetroMarioKartEnv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=3)
    parser.add_argument("--action", type=int, default=0)
    args = parser.parse_args()

    env = RetroMarioKartEnv()
    try:
        observation = env.reset()
        print(
            f"Retro observation: shape={observation.shape} "
            f"min={observation.min()} max={observation.max()}",
            flush=True,
        )
        for step in range(args.steps):
            observation, reward, terminated, truncated, info = env.step(
                args.action
            )
            state = info["telemetry"]
            print(
                f"step={step + 1} action={info['action']} "
                f"duration={info['duration']:.3f} "
                f"reward={reward:.3f} speed={state.get('speed')} "
                f"lap={state.get('lap')} cp={state.get('cp')} "
                f"done={terminated or truncated}",
                flush=True,
            )
            if terminated or truncated:
                break
    finally:
        env.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
