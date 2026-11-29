"""CPU smoke test for the PPO model, rollout buffer and checkpoint I/O."""

from pathlib import Path
import tempfile

import numpy as np
import torch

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
    duration_count = len(config.ACTION_DURATIONS)
    action_names = (
        "accelerate",
        "turn_left",
        "turn_right",
        "reverse_left_turn",
        "reverse_right_turn",
        "disabled",
    )
    allowed_indices = []
    behavior_prior = [0.0] * (duration_count * len(action_names))
    for combination, action in enumerate(action_names):
        if action not in config.ENABLED_ACTIONS:
            continue
        if action in config.FIXED_ACTION_DURATION_LEVELS:
            offsets = (
                config.FIXED_ACTION_DURATION_LEVELS[action] - 1,
            )
        elif action in config.STEERING_ACTIONS:
            offsets = (config.FIXED_STEERING_DURATION_LEVEL - 1,)
        else:
            offsets = tuple(range(duration_count))
        for offset in offsets:
            action_index = combination * duration_count + offset
            allowed_indices.append(action_index)
            behavior_prior[action_index] = (
                config.EXPLORATION_ACTION_WEIGHTS[action] / len(offsets)
            )
    allowed = tuple(allowed_indices)
    valid_count = sum(weight > 0 for weight in behavior_prior)
    uniform = 1.0 / valid_count
    mix = config.POLICY_EXPLORATION_MIX
    prior = [
        max(0.0, (weight - mix * uniform) / (1.0 - mix))
        if weight > 0 else 0.0
        for weight in behavior_prior
    ]
    prior_total = sum(prior)
    prior = [weight / prior_total for weight in prior]
    agent = PPOAgent(
        n_actions=duration_count * 6,
        settings=settings,
        device="cpu",
        action_prior=prior,
    )
    with torch.no_grad():
        logits, _ = agent.network(
            torch.zeros(1, 1, *config.OBSERVATION_SHAPE),
            torch.zeros(1, agent.network.action_history_size),
        )
        allowed_mask = torch.zeros(1, agent.n_actions, dtype=torch.bool)
        allowed_mask[0, list(allowed)] = True
        group_probabilities = agent.network.behavior_logits(
            logits, allowed_mask
        ).softmax(dim=1).reshape(
            6, duration_count
        ).sum(dim=1)
    enabled_probabilities = torch.tensor([
        config.EXPLORATION_ACTION_WEIGHTS[action]
        if action in config.ENABLED_ACTIONS else 0.0
        for action in action_names
    ])
    enabled = enabled_probabilities > 0
    constrained = group_probabilities[enabled]
    assert float(constrained.min()) >= config.MIN_ACTION_PROBABILITY - 1e-6
    assert float(constrained.max()) <= config.MAX_ACTION_PROBABILITY + 1e-6
    assert abs(float(group_probabilities.sum()) - 1.0) < 1e-6
    assert group_probabilities[0] > group_probabilities[1:5].max()
    assert torch.allclose(
        group_probabilities[1:5],
        torch.full((4,), 0.15),
        atol=1e-6,
    )
    cap_mask = torch.zeros(1, agent.n_actions, dtype=torch.bool)
    cap_mask[0, list(allowed)] = True
    capped = agent.network.behavior_logits(
        torch.tensor([[0.0, 20.0] + [0.0] * (agent.n_actions - 2)]),
        cap_mask,
    ).softmax(dim=1)
    capped_allowed = capped[0, list(allowed)]
    # With the annealed mixture a confident policy must be able to act
    # decisively instead of being capped near 60%.
    assert abs(float(capped.sum()) - 1.0) < 1e-6
    assert float(capped_allowed.min()) >= mix * (1.0 / len(allowed)) - 1e-6
    assert float(capped.max()) >= 0.95

    observation = np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8)
    for index in range(4):
        action, log_prob, value, mask = agent.act(
            observation,
            allowed_actions=allowed,
            forced_action=1 if index == 0 else None,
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

    agent.reset_history()
    agent.commit_action(4)  # turn_left, fixed 0.5 s
    history_mask = agent.history_allowed_mask(range(agent.n_actions))
    assert not history_mask[6:9].any()   # block turn_right
    assert not history_mask[12:15].any()  # block reverse_right_turn
    # The same direction stays legal for MAX_CONSECUTIVE_STEERING decisions.
    assert history_mask[3:5].any()
    assert history_mask[1]
    for _ in range(config.MAX_CONSECUTIVE_STEERING - 1):
        agent.commit_action(4)
    history_mask = agent.history_allowed_mask(range(agent.n_actions))
    assert not history_mask[3:6].any()   # all steering blocked at the limit
    assert not history_mask[9:12].any()
    assert history_mask[1]
    agent.commit_action(1)  # accelerator resets steering streak
    history_mask = agent.history_allowed_mask(range(agent.n_actions))
    assert history_mask[1] and history_mask[4] and history_mask[7]
    agent.commit_action(7)  # turn_right, fixed 0.5 s
    history_mask = agent.history_allowed_mask(range(agent.n_actions))
    assert not history_mask[3:6].any()   # block turn_left
    assert not history_mask[9:12].any()  # block reverse_left_turn
    assert history_mask[6:8].any()       # a second right turn is still legal
    assert history_mask[1]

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

        legacy_path = Path(directory) / "ppo_image_only.pt"
        legacy = torch.load(path, map_location="cpu")
        legacy["network"] = dict(legacy["network"])
        weight = legacy["network"]["shared.0.weight"]
        legacy["network"]["shared.0.weight"] = weight[
            :,
            :-(
                agent.network.action_history_size
                + agent.network.feature_dim
            ),
        ]
        legacy["checkpoint_version"] = 1
        legacy.pop("action_history_size", None)
        torch.save(legacy, legacy_path)
        upgraded = PPOAgent(
            n_actions=agent.n_actions,
            settings=settings,
            device="cpu",
        )
        upgraded.load_policy(legacy_path)
        assert upgraded.network.action_history_size == agent.n_actions

    print("PPO smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
