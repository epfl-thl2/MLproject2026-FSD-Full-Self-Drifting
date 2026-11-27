"""CPU smoke test for the PPO model, rollout buffer and checkpoint I/O."""

from pathlib import Path
import tempfile

import numpy as np

import config
from ppo_agent import PPOAgent, PPOSettings


def main():
    settings = PPOSettings(
        features_dim=32,
        batch_size=2,
        epochs=1,
        rollout_steps=4,
        total_timesteps=4,
    )
    agent = PPOAgent(
        n_actions=len(config.ACTION_DURATIONS) * 6,
        settings=settings,
        device="cpu",
    )
    observation = np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8)
    allowed = tuple(range(9))
    for index in range(4):
        action, log_prob, value, mask = agent.act(
            observation,
            allowed_actions=allowed,
            forced_action=2 if index == 0 else None,
        )
        assert action in allowed
        agent.store(
            observation,
            action,
            log_prob,
            value,
            reward=1.0,
            done=False,
            next_value=0.0,
            action_mask=mask,
        )
    agent.finish_rollout()
    metrics = agent.update()
    assert metrics["rollout_size"] == 4
    assert np.isfinite(metrics["policy_loss"])
    assert agent.steps_done == 4

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "ppo_smoke.pt"
        agent.save(path, extra={"smoke_test": True})
        assert path.exists()
        restored = PPOAgent(
            n_actions=agent.n_actions,
            settings=settings,
            device="cpu",
        )
        checkpoint = restored.load_policy(path)
        assert checkpoint["extra"]["smoke_test"] is True
        assert restored.steps_done == 4

    print("PPO smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
