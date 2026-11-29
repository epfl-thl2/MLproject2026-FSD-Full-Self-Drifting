"""CPU smoke test for DQN v2 history, masks and checkpoint I/O."""

from pathlib import Path
import tempfile

import numpy as np
import torch

import config
from agent import DQNAgent, DQNSettings, load_policy


def main():
    settings = DQNSettings(
        features_dim=32,
        batch_size=4,
        buffer_size=16,
        learning_starts=4,
        train_freq=1,
        target_update_interval=2,
        total_timesteps=8,
        exploration_fraction=1.0,
        epsilon_start=0.0,
        exploration_final_eps=0.0,
    )
    agent = DQNAgent(
        n_actions=len(config.ACTION_DURATIONS) * 6,
        settings=settings,
        device="cpu",
    )
    allowed = (1, 4, 7, 10, 13)
    agent.reset_history()
    agent.commit_action(4)  # turn_left
    mask = agent.decision_mask(allowed)
    # Opposite-direction steering is blocked immediately; the same direction
    # stays legal until MAX_CONSECUTIVE_STEERING decisions are reached.
    assert np.flatnonzero(mask).tolist() == [1, 4, 10]
    for _ in range(config.MAX_CONSECUTIVE_STEERING - 1):
        agent.commit_action(4)
    mask = agent.decision_mask(allowed)
    assert np.flatnonzero(mask).tolist() == [1]
    agent.commit_action(1)  # accelerate resets steering streak
    assert np.flatnonzero(agent.decision_mask(allowed)).tolist() == list(
        allowed
    )

    agent.reset_history()
    observation = np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8)
    for index in range(8):
        action = agent.select_action(
            observation,
            greedy=True,
            allowed_actions=allowed,
        )
        history = agent.last_action_history.copy()
        agent.commit_action(action)
        next_history = agent.last_action_history.copy()
        next_mask = agent.decision_mask(allowed)
        agent.observe(
            observation,
            history,
            action,
            reward=1.0,
            next_observation=observation,
            next_action_history=next_history,
            next_action_mask=next_mask,
            done=index == 7,
        )
        agent.train_step()
    assert len(agent.replay) == 8

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "dqn_v2.pt"
        agent.save(path, extra={"smoke_test": True})
        restored = DQNAgent(
            agent.n_actions,
            settings=settings,
            device="cpu",
        )
        checkpoint = restored.load(path, load_optimizer=False)
        assert checkpoint["action_history_size"] == agent.n_actions

        legacy = torch.load(path, map_location="cpu")
        legacy["online"] = dict(legacy["online"])
        weight = legacy["online"]["head.0.weight"]
        legacy["online"]["head.0.weight"] = weight[
            :, :-agent.n_actions
        ]
        legacy["target"] = dict(legacy["target"])
        target_weight = legacy["target"]["head.0.weight"]
        legacy["target"]["head.0.weight"] = target_weight[
            :, :-agent.n_actions
        ]
        legacy["checkpoint_version"] = 1
        legacy.pop("action_history_size", None)
        legacy_path = Path(directory) / "dqn_legacy.pt"
        torch.save(legacy, legacy_path)
        upgraded = DQNAgent(
            agent.n_actions,
            settings=settings,
            device="cpu",
        )
        checkpoint = upgraded.load(legacy_path, load_optimizer=False)
        assert checkpoint["history_input_upgraded"]
        _, loaded = load_policy(legacy_path, device="cpu")
        assert loaded["checkpoint_version"] == 1

    print("DQN v2 smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
