"""Lightweight Stable-Retro integration smoke test."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import stable_retro
from stable_retro import data

GAME = "MarioKartSuperCircuit-GbAdvance"
DEFAULT_STATE = "save_states/mario_circuit_M"


def parse_args() -> argparse.Namespace:
    default_path = Path(__file__).resolve().parents[2] / "custom_integrations"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--integration-path",
        type=Path,
        default=default_path,
        help="directory containing the Mario Kart integration",
    )
    parser.add_argument(
        "--state",
        default=DEFAULT_STATE,
        help="integration-relative save-state name without .state",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    integration_path = args.integration_path.expanduser().resolve()
    game_path = integration_path / GAME

    required = ("data.json", "scenario.json", "rom.sha", "rom.gba")
    missing = [name for name in required if not (game_path / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing integration files in {game_path}: {', '.join(missing)}"
        )

    data.add_custom_integration(str(integration_path))
    if GAME not in data.list_games(data.Integrations.CUSTOM_ONLY):
        raise RuntimeError(f"Stable-Retro did not register {GAME}")

    env = stable_retro.make(
        GAME,
        state=args.state,
        inttype=data.Integrations.CUSTOM_ONLY,
        render_mode="rgb_array",
    )
    try:
        observation, info = env.reset()
        if observation.shape != (160, 240, 3) or observation.dtype != np.uint8:
            raise AssertionError(
                f"Unexpected RGB observation: {observation.shape}, {observation.dtype}"
            )
        if not isinstance(info, dict):
            raise AssertionError("reset() info must be a dictionary")

        action = np.zeros(env.action_space.shape, dtype=np.int8)
        if "A" not in env.buttons:
            raise AssertionError("The GBA A button is not exposed by the emulator")
        action[env.buttons.index("A")] = 1

        for _ in range(5):
            observation, reward, terminated, truncated, info = env.step(action)
            if observation.shape != (160, 240, 3):
                raise AssertionError(f"Unexpected step observation: {observation.shape}")
            if not isinstance(reward, (int, float)):
                raise AssertionError(f"Unexpected reward type: {type(reward).__name__}")
            if not isinstance(terminated, bool) or not isinstance(truncated, bool):
                raise AssertionError("Termination flags must be booleans")
            if not isinstance(info, dict):
                raise AssertionError("step() info must be a dictionary")

        print(
            "PASS:",
            GAME,
            f"observation={observation.shape}/{observation.dtype}",
            f"reward={reward}",
            f"terminated={terminated}",
            f"truncated={truncated}",
        )
    finally:
        env.close()


if __name__ == "__main__":
    main()
