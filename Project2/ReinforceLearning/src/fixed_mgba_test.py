"""Smoke test for fixed-frame mGBA stepping without keyboard injection."""

import argparse

from fixed_mgba_env import FixedMGBAMarioKartEnv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--action", type=int, default=0)
    args = parser.parse_args()

    env = FixedMGBAMarioKartEnv()
    try:
        observation = env.reset()
        print(
            f"Initial observation: shape={observation.shape} "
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
                f"duration={info['duration']:.3f} level={info['duration_level']} "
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
