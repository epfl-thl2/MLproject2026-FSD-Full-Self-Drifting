"""PPO actor-critic, rollout buffer and update logic for Mario Kart.

This module is independent of the DQN implementation so PPO experiments can
run without changing the DQN checkpoint format or training loop.
"""

from dataclasses import dataclass
import os
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical

import config


LEFT_COMBINATIONS = (1, 3)   # turn_left, reverse_left_turn
RIGHT_COMBINATIONS = (2, 4)  # turn_right, reverse_right_turn
PPO_CHECKPOINT_VERSION = 14


def resolve_device(name="auto"):
    """Resolve a torch device with CPU fallback."""
    if name == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


@dataclass
class PPOSettings:
    """Hyperparameters for one PPO training process."""

    learning_rate: float = config.PPO_TRAINING["learning_rate"]
    gamma: float = config.PPO_TRAINING["gamma"]
    gae_lambda: float = config.PPO_TRAINING["gae_lambda"]
    clip_ratio: float = config.PPO_TRAINING["clip_ratio"]
    value_coef: float = config.PPO_TRAINING["value_coef"]
    entropy_coef: float = config.PPO_TRAINING["entropy_coef"]
    reward_scale: float = config.PPO_TRAINING["reward_scale"]
    epochs: int = config.PPO_TRAINING["epochs"]
    batch_size: int = config.PPO_TRAINING["batch_size"]
    rollout_steps: int = config.PPO_TRAINING["rollout_steps"]
    max_grad_norm: float = config.PPO_TRAINING["max_grad_norm"]
    features_dim: int = config.PPO_TRAINING["features_dim"]
    seed: int = config.PPO_TRAINING["seed"]
    total_timesteps: int = config.PPO_TRAINING["total_timesteps"]


class PPOActorCritic(nn.Module):
    """Shared CNN trunk with discrete policy and value heads."""

    def __init__(self, n_actions, input_shape=config.OBSERVATION_SHAPE,
                 features_dim=512, action_prior=None,
                 n_combinations=6, n_durations=len(config.ACTION_DURATIONS),
                 previous_action_size=None,
                 feature_dim=config.OBSERVATION_FEATURE_DIM):
        super().__init__()
        if n_combinations * n_durations != n_actions:
            raise ValueError(
                "n_combinations * n_durations must equal n_actions"
            )
        self.n_actions = int(n_actions)
        self.n_combinations = int(n_combinations)
        self.n_durations = int(n_durations)
        self.feature_dim = int(feature_dim)
        self.action_history_size = int(
            self.n_actions if previous_action_size is None
            else previous_action_size
        )
        height, width = input_shape
        self.features = nn.Sequential(
            nn.Conv2d(1, 32, kernel_size=8, stride=4),
            nn.ReLU(),
            nn.Conv2d(32, 64, kernel_size=4, stride=2),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, stride=1),
            nn.ReLU(),
            # Pool to a fixed small grid before flattening. Without this the
            # flattened vector was 16x26x64 = 26624 and the first linear layer
            # alone held 13.6M parameters, while a full 5000-step run only
            # supplies 5000 transitions. At that ratio the network fits a
            # state-independent action bias and the argmax never changes action.
            # 6x8 keeps a coarse spatial layout at 3072 features (~1.6M params).
            nn.AdaptiveAvgPool2d((6, 8)),
            nn.Flatten(),
        )
        with torch.no_grad():
            flattened = self.features(torch.zeros(1, 1, height, width)).shape[1]
        self.shared = nn.Sequential(
            nn.Linear(
                flattened + self.action_history_size + self.feature_dim,
                features_dim,
            ),
            nn.ReLU(),
        )
        self.combination_actor = nn.Linear(features_dim, self.n_combinations)
        self.duration_actor = nn.Linear(features_dim, self.n_durations)
        self.critic = nn.Linear(features_dim, 1)
        if action_prior is not None:
            self.set_action_prior(action_prior)

    def set_action_prior(self, action_prior):
        """Set actor biases so the initial policy equals the given prior."""
        prior = torch.as_tensor(
            action_prior, dtype=torch.float32, device=next(
                self.parameters()
            ).device
        )
        if prior.numel() != self.n_actions or torch.any(prior < 0):
            raise ValueError("action_prior must be non-negative per action")
        grouped = prior.reshape(
            self.n_combinations, self.n_durations
        )
        combination_prior = grouped.sum(dim=1)
        valid_durations = (grouped > 0).sum(dim=1).clamp_min(1)
        combination_score = combination_prior / valid_durations
        if not torch.any(combination_score > 0):
            raise ValueError("action_prior must assign mass to at least one action")
        normalized_score = combination_score / combination_score.sum()
        # Start from the requested prior independently of the current frame.
        # PPO then learns state-dependent actor weights from this baseline.
        self.combination_actor.weight.data.zero_()
        self.duration_actor.weight.data.zero_()
        self.combination_actor.bias.data.copy_(
            torch.where(
                combination_score > 0,
                torch.log(normalized_score.clamp_min(1e-12)),
                torch.full_like(combination_score, -1e9),
            )
        )
        self.duration_actor.bias.data.zero_()

    def forward(self, observation, action_history=None, features=None):
        combination_logits, duration_logits, value = self.separate_logits(
            observation, action_history, features
        )
        joint_logits = (
            combination_logits.unsqueeze(2)
            + duration_logits.unsqueeze(1)
        ).reshape(combination_logits.shape[0], self.n_actions)
        return joint_logits, value

    def separate_logits(self, observation, action_history=None,
                        features=None):
        """Return combination logits, duration logits and state value."""
        if observation.ndim == 3:
            observation = observation.unsqueeze(1)
        visual = self.features(observation)
        if action_history is None:
            action_history = torch.zeros(
                visual.shape[0],
                self.action_history_size,
                dtype=visual.dtype,
                device=visual.device,
            )
        elif action_history.ndim == 1:
            action_history = action_history.unsqueeze(0)
        if action_history.shape != (
                visual.shape[0], self.action_history_size):
            raise ValueError(
                "action_history shape must be "
                f"({visual.shape[0]}, {self.action_history_size}), "
                f"got {tuple(action_history.shape)}"
            )
        if features is None:
            features = torch.zeros(
                visual.shape[0],
                self.feature_dim,
                dtype=visual.dtype,
                device=visual.device,
            )
        elif features.ndim == 1:
            features = features.unsqueeze(0)
        if features.shape != (visual.shape[0], self.feature_dim):
            raise ValueError(
                "features shape must be "
                f"({visual.shape[0]}, {self.feature_dim}), "
                f"got {tuple(features.shape)}"
            )
        shared = self.shared(torch.cat(
            (
                visual,
                action_history.to(visual.dtype),
                features.to(visual.dtype),
            ),
            dim=1,
        ))
        return (
            self.combination_actor(shared),
            self.duration_actor(shared),
            self.critic(shared).squeeze(-1),
        )

    @staticmethod
    def masked_logits(logits, action_mask=None):
        """Prevent masked actions from receiving probability mass."""
        if action_mask is None:
            action_mask = torch.ones_like(logits, dtype=torch.bool)
        else:
            if not torch.is_tensor(action_mask):
                action_mask = torch.as_tensor(
                    action_mask, device=logits.device
                )
            action_mask = action_mask.to(
                device=logits.device, dtype=torch.bool
            )
            if action_mask.ndim == 1:
                action_mask = action_mask.unsqueeze(0)
        return logits.masked_fill(~action_mask, -1e9)

    @staticmethod
    def behavior_logits(logits, action_mask=None, mix=None):
        """Mix trained policy probabilities with uniform exploration."""
        masked = PPOActorCritic.masked_logits(logits, action_mask)
        policy_probabilities = masked.softmax(dim=-1)
        if action_mask is None:
            valid = torch.ones_like(policy_probabilities, dtype=torch.bool)
        else:
            valid = action_mask.to(
                device=logits.device, dtype=torch.bool
            )
            if valid.ndim == 1:
                valid = valid.unsqueeze(0)
        valid_count = valid.sum(dim=1, keepdim=True).clamp_min(1)
        uniform = valid.to(policy_probabilities.dtype) / valid_count
        mix = float(
            config.POLICY_EXPLORATION_MIX if mix is None else mix
        )
        probabilities = (
            (1.0 - mix) * policy_probabilities + mix * uniform
        ).clamp_min(1e-12)
        return probabilities.log().masked_fill(~valid, -1e9)

    def distribution(self, observation, action_history=None, action_mask=None,
                     mix=None):
        logits, value = self.forward(observation, action_history)
        return Categorical(
            logits=self.behavior_logits(logits, action_mask, mix)
        ), value

    def evaluate_actions(self, observations, action_histories, actions,
                         action_masks=None, mix=None, features=None):
        """Return log probabilities, entropies and values for PPO updates.

        ``mix`` must be the value used while sampling this rollout. Recomputing
        the probabilities with a different mixing weight would shift every log
        probability and destroy the on-policy ratio before any gradient step.
        """
        logits, values = self.forward(observations, action_histories, features)
        logits = self.behavior_logits(logits, action_masks, mix)
        distribution = Categorical(logits=logits)
        return (
            distribution.log_prob(actions),
            distribution.entropy(),
            values,
        )


class PPORolloutBuffer:
    """Small on-policy rollout buffer; observations stay uint8 in host memory."""

    def __init__(self, n_actions, feature_dim=None):
        self.n_actions = int(n_actions)
        self.feature_dim = int(
            config.OBSERVATION_FEATURE_DIM
            if feature_dim is None else feature_dim
        )
        self.reset()

    def reset(self):
        self.observations = []
        self.action_histories = []
        self.features = []
        self.actions = []
        self.old_log_probs = []
        self.values = []
        self.rewards = []
        self.dones = []
        self.episode_ends = []
        self.next_values = []
        self.action_masks = []
        self.returns = None
        self.advantages = None

    def add(self, observation, action_history, action, old_log_prob, value,
            reward, done, next_value, action_mask, episode_end=None,
            features=None):
        self.observations.append(np.asarray(observation, dtype=np.uint8).copy())
        self.action_histories.append(
            np.asarray(action_history, dtype=np.float32).copy()
        )
        self.features.append(
            np.zeros(self.feature_dim, dtype=np.float32)
            if features is None
            else np.asarray(features, dtype=np.float32).copy()
        )
        self.actions.append(int(action))
        self.old_log_probs.append(float(old_log_prob))
        self.values.append(float(value))
        self.rewards.append(float(reward))
        self.dones.append(bool(done))
        # ``done`` only controls the TD target; the episode boundary must cut
        # the GAE recursion separately, otherwise a truncated episode leaks
        # advantage into the next one inside the same rollout.
        self.episode_ends.append(
            bool(done) if episode_end is None else bool(episode_end)
        )
        self.next_values.append(float(next_value))
        self.action_masks.append(
            np.asarray(action_mask, dtype=np.bool_).copy()
            if action_mask is not None
            else np.ones(self.n_actions, dtype=np.bool_)
        )

    def __len__(self):
        return len(self.actions)

    def compute_gae(self, gamma, gae_lambda):
        """Compute GAE. Truncations bootstrap the value but end the recursion."""
        values = np.asarray(self.values, dtype=np.float32)
        rewards = np.asarray(self.rewards, dtype=np.float32)
        next_values = np.asarray(self.next_values, dtype=np.float32)
        dones = np.asarray(self.dones, dtype=np.float32)
        ends = np.asarray(self.episode_ends, dtype=np.float32)
        advantages = np.zeros_like(rewards)
        next_advantage = 0.0
        for index in range(len(rewards) - 1, -1, -1):
            delta = (
                rewards[index]
                + gamma * next_values[index] * (1.0 - dones[index])
                - values[index]
            )
            next_advantage = (
                delta + gamma * gae_lambda * (1.0 - ends[index]) * next_advantage
            )
            advantages[index] = next_advantage
        self.advantages = advantages
        self.returns = advantages + values
        return self.returns, self.advantages

    def tensors(self, device):
        if len(self) == 0:
            raise RuntimeError("Cannot build tensors from an empty rollout")
        observations = torch.as_tensor(
            np.stack(self.observations), device=device, dtype=torch.float32
        ).div_(255.0).unsqueeze_(1)
        action_histories = torch.as_tensor(
            np.stack(self.action_histories),
            device=device,
            dtype=torch.float32,
        )
        features = torch.as_tensor(
            np.stack(self.features), device=device, dtype=torch.float32
        )
        actions = torch.as_tensor(
            self.actions, device=device, dtype=torch.long
        )
        old_log_probs = torch.as_tensor(
            self.old_log_probs, device=device, dtype=torch.float32
        )
        returns = torch.as_tensor(
            self.returns, device=device, dtype=torch.float32
        )
        advantages = torch.as_tensor(
            self.advantages, device=device, dtype=torch.float32
        )
        masks = torch.as_tensor(
            np.stack(self.action_masks), device=device, dtype=torch.bool
        )
        return (
            observations,
            action_histories,
            actions,
            old_log_probs,
            returns,
            advantages,
            masks,
            features,
        )


class PPOAgent:
    """Discrete PPO agent with masked stochastic rollouts."""

    def __init__(self, n_actions, settings=None, device="auto",
                 observation_shape=config.OBSERVATION_SHAPE,
                 action_prior=None):
        self.n_actions = int(n_actions)
        self.settings = settings or PPOSettings()
        self.device = resolve_device(device)
        self.observation_shape = tuple(observation_shape)
        self.action_prior = (
            None if action_prior is None
            else np.asarray(action_prior, dtype=np.float32).copy()
        )
        self.network = PPOActorCritic(
            self.n_actions,
            self.observation_shape,
            self.settings.features_dim,
            action_prior=self.action_prior,
        ).to(self.device)
        self.optimizer = torch.optim.Adam(
            self.network.parameters(),
            lr=self.settings.learning_rate,
        )
        self.buffer = PPORolloutBuffer(
            self.n_actions, feature_dim=self.network.feature_dim
        )
        self.steps_done = 0
        self.previous_action = None
        self.consecutive_steering = 0
        self.last_action_probabilities = None
        self.last_model_probabilities = None
        self.exploration_mix = float(config.POLICY_EXPLORATION_MIX)
        # Decision-time copy of the previous-action one-hot. ``commit_action``
        # overwrites ``_last_history`` before the trainer stores the sample, so
        # without this the buffer would hold the wrong history.
        self._pending_history = None
        self._last_history = np.zeros(
            self.network.action_history_size,
            dtype=np.float32,
        )

    def _observation_tensor(self, observation):
        return torch.as_tensor(
            observation, device=self.device, dtype=torch.float32
        ).div_(255.0).unsqueeze(0).unsqueeze(0)

    def _history_tensor(self):
        return torch.as_tensor(
            self._last_history,
            device=self.device,
            dtype=torch.float32,
        ).unsqueeze(0)

    def _mask_tensor(self, allowed_actions):
        mask = np.zeros(self.n_actions, dtype=np.bool_)
        if allowed_actions is None:
            mask[:] = True
        else:
            allowed = list(dict.fromkeys(
                int(action) for action in allowed_actions
            ))
            if not allowed:
                raise ValueError(
                    "allowed_actions must contain at least one action"
                )
            if any(not 0 <= action < self.n_actions for action in allowed):
                raise IndexError("allowed action outside the PPO action space")
            mask[allowed] = True
        if self.previous_action is not None:
            previous_combination = (
                int(self.previous_action) // self.network.n_durations
            )
            blocked = ()
            if previous_combination in LEFT_COMBINATIONS:
                blocked = RIGHT_COMBINATIONS
            elif previous_combination in RIGHT_COMBINATIONS:
                blocked = LEFT_COMBINATIONS
            if (
                blocked
                and self.consecutive_steering
                >= config.MAX_CONSECUTIVE_STEERING
            ):
                blocked = LEFT_COMBINATIONS + RIGHT_COMBINATIONS
            for combination in blocked:
                start = combination * self.network.n_durations
                mask[start:start + self.network.n_durations] = False
        if not mask.any():
            raise ValueError("No action remains after history masking")
        return mask

    def history_allowed_mask(self, allowed_actions=None):
        """Return the exact mask used by the next action decision."""
        return self._mask_tensor(allowed_actions)

    def reset_history(self):
        """Clear the previous decision at an episode boundary."""
        self.previous_action = None
        self.consecutive_steering = 0
        self._pending_history = None
        self._last_history[:] = 0.0

    def set_exploration_mix(self, mix):
        """Freeze the uniform-mixing weight for the next rollout."""
        self.exploration_mix = float(min(1.0, max(0.0, mix)))

    def commit_action(self, action):
        """Record the action actually executed by the environment."""
        action = int(action)
        if not 0 <= action < self.n_actions:
            raise IndexError("executed action outside the PPO action space")
        previous_combination = (
            None if self.previous_action is None
            else self.previous_action // self.network.n_durations
        )
        combination = action // self.network.n_durations
        steering_combinations = LEFT_COMBINATIONS + RIGHT_COMBINATIONS
        if combination in steering_combinations:
            self.consecutive_steering = (
                self.consecutive_steering + 1
                if previous_combination in steering_combinations else 1
            )
        else:
            self.consecutive_steering = 0
        self.previous_action = action
        self._last_history[:] = 0.0
        self._last_history[action] = 1.0

    def apply_action_prior(self, action_prior=None):
        """Reset actor logits to the configured initial action distribution."""
        prior = self.action_prior if action_prior is None else action_prior
        if prior is None:
            raise ValueError("No action prior was configured")
        self.action_prior = np.asarray(prior, dtype=np.float32).copy()
        self.network.set_action_prior(self.action_prior)
        self.reset_optimizer()

    def reset_optimizer(self):
        self.optimizer = torch.optim.Adam(
            self.network.parameters(),
            lr=self.settings.learning_rate,
        )

    def _feature_tensor(self, features):
        if features is None:
            return torch.zeros(
                1, self.network.feature_dim,
                dtype=torch.float32, device=self.device,
            )
        return torch.as_tensor(
            np.asarray(features, dtype=np.float32), device=self.device
        ).reshape(1, -1)

    def act(self, observation, allowed_actions=None, forced_action=None,
            deterministic=False, features=None):
        """Sample an action and return (action, log_prob, value, action_mask).

        The previous-action history is snapshotted before the decision. That
        snapshot is the state input the network actually saw, and it is what
        ``store()`` must persist.
        """
        action_mask = self._mask_tensor(allowed_actions)
        tensor = self._observation_tensor(observation)
        feature_tensor = self._feature_tensor(features)
        decision_history = self._last_history.copy()
        history = torch.as_tensor(
            decision_history, device=self.device, dtype=torch.float32
        ).unsqueeze(0)
        with torch.no_grad():
            logits, value = self.network(tensor, history, feature_tensor)
            mask_tensor = torch.as_tensor(
                action_mask, device=self.device
            ).unsqueeze(0)
            model_logits = self.network.masked_logits(logits, mask_tensor)
            model_probabilities = model_logits.softmax(dim=-1)
            behavior_logits = self.network.behavior_logits(
                model_logits, mask_tensor, self.exploration_mix
            )
            distribution = Categorical(logits=behavior_logits)
            self.last_model_probabilities = (
                model_probabilities.squeeze(0).cpu().numpy().copy()
            )
            self.last_action_probabilities = (
                distribution.probs.detach().squeeze(0).cpu().numpy().copy()
            )
            if forced_action is not None:
                if not action_mask[int(forced_action)]:
                    raise ValueError("forced_action is disabled by action mask")
                action = torch.tensor(
                    [int(forced_action)], device=self.device, dtype=torch.long
                )
            elif deterministic:
                # Greedy evaluation reads the policy itself, not the uniform
                # mixture used for exploration during training.
                action = torch.argmax(model_logits, dim=-1)
            else:
                action = distribution.sample()
            log_prob = distribution.log_prob(action)
            selected = int(action.item())
            self._pending_history = decision_history
            self.commit_action(selected)
            return (
                selected,
                float(log_prob.item()),
                float(value.item()),
                action_mask,
            )

    def value(self, observation, features=None):
        """Evaluate V(s) for GAE bootstrapping."""
        tensor = self._observation_tensor(observation)
        with torch.no_grad():
            _, value = self.network(
                tensor, self._history_tensor(), self._feature_tensor(features)
            )
            return float(value.item())

    def store(self, observation, action, old_log_prob, value, reward,
              done, next_value, action_mask, episode_end=None,
              features=None):
        """Append one transition using the decision-time action history."""
        history = (
            self._last_history if self._pending_history is None
            else self._pending_history
        )
        self.buffer.add(
            observation, history, action, old_log_prob, value, reward,
            done, next_value, action_mask, episode_end=episode_end,
            features=features,
        )
        self._pending_history = None
        self.steps_done += 1

    def finish_rollout(self):
        """Compute GAE values before performing PPO epochs."""
        if len(self.buffer) == 0:
            return None
        return self.buffer.compute_gae(
            self.settings.gamma,
            self.settings.gae_lambda,
        )

    def update(self):
        """Run PPO clipped-objective epochs and clear the rollout."""
        if len(self.buffer) == 0:
            return {}
        (
            observations,
            action_histories,
            actions,
            old_log_probs,
            returns,
            advantages,
            masks,
            rollout_features,
        ) = self.buffer.tensors(self.device)
        advantages = (
            advantages - advantages.mean()
        ) / (advantages.std(unbiased=False) + 1e-8)
        count = len(self.buffer)
        batch_size = max(1, min(self.settings.batch_size, count))
        indices = np.arange(count)
        policy_losses = []
        value_losses = []
        entropies = []
        for _ in range(self.settings.epochs):
            np.random.shuffle(indices)
            for start in range(0, count, batch_size):
                batch = indices[start:start + batch_size]
                batch_tensor = torch.as_tensor(
                    batch, device=self.device, dtype=torch.long
                )
                log_probs, entropy, values = self.network.evaluate_actions(
                    observations[batch_tensor],
                    action_histories[batch_tensor],
                    actions[batch_tensor],
                    masks[batch_tensor],
                    mix=self.exploration_mix,
                    features=rollout_features[batch_tensor],
                )
                ratio = torch.exp(log_probs - old_log_probs[batch_tensor])
                surrogate = ratio * advantages[batch_tensor]
                clipped = torch.clamp(
                    ratio,
                    1.0 - self.settings.clip_ratio,
                    1.0 + self.settings.clip_ratio,
                ) * advantages[batch_tensor]
                policy_loss = -torch.min(surrogate, clipped).mean()
                value_loss = F.mse_loss(values, returns[batch_tensor])
                entropy_mean = entropy.mean()
                loss = (
                    policy_loss
                    + self.settings.value_coef * value_loss
                    - self.settings.entropy_coef * entropy_mean
                )
                self.optimizer.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(
                    self.network.parameters(),
                    self.settings.max_grad_norm,
                )
                self.optimizer.step()
                policy_losses.append(float(policy_loss.detach().cpu()))
                value_losses.append(float(value_loss.detach().cpu()))
                entropies.append(float(entropy_mean.detach().cpu()))
        metrics = {
            "policy_loss": float(np.mean(policy_losses)),
            "value_loss": float(np.mean(value_losses)),
            "entropy": float(np.mean(entropies)),
            "rollout_size": count,
        }
        self.buffer.reset()
        return metrics

    def save(self, path, extra=None):
        """Atomically save PPO model, optimizer and training state."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        checkpoint = {
            "algorithm": "PPO",
            "checkpoint_version": PPO_CHECKPOINT_VERSION,
            "network": self.network.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "steps_done": self.steps_done,
            "n_actions": self.n_actions,
            "n_combinations": self.network.n_combinations,
            "n_durations": self.network.n_durations,
            "action_history_size": self.network.action_history_size,
            "observation_feature_dim": self.network.feature_dim,
            "observation_feature_names": list(
                config.OBSERVATION_FEATURE_NAMES
            ),
            "action_prior": (
                None if self.action_prior is None
                else self.action_prior.tolist()
            ),
            "exploration_mix": self.exploration_mix,
            "factorized_actor": True,
            "observation_shape": self.observation_shape,
            "settings": vars(self.settings),
            "extra": extra or {},
        }
        temporary = path.with_name(path.name + ".tmp")
        torch.save(checkpoint, temporary)
        os.replace(temporary, path)

    def _load_network_state(self, checkpoint):
        """Load legacy image-only weights and append zero history weights."""
        state = dict(checkpoint["network"])
        current = self.network.state_dict()
        key = "shared.0.weight"
        upgraded = False
        if key in state and state[key].shape != current[key].shape:
            old_weight = state[key]
            expected_columns = (
                current[key].shape[1]
                - self.network.action_history_size
                - self.network.feature_dim
            )
            if old_weight.shape != (
                    current[key].shape[0], expected_columns):
                raise ValueError(
                    "PPO checkpoint network shape is incompatible: "
                    f"{tuple(old_weight.shape)} vs "
                    f"{tuple(current[key].shape)}. A run trained before the "
                    "scalar observation inputs existed cannot be resumed."
                )
            expanded = torch.zeros_like(current[key])
            expanded[:, :old_weight.shape[1]] = old_weight
            state[key] = expanded
            upgraded = True
        self.network.load_state_dict(state)
        checkpoint["history_input_upgraded"] = upgraded
        return upgraded

    def load(self, path, load_optimizer=True):
        checkpoint = torch.load(path, map_location=self.device)
        if int(checkpoint.get("n_actions", -1)) != self.n_actions:
            raise ValueError(
                f"PPO checkpoint action count {checkpoint.get('n_actions')} "
                f"does not match environment {self.n_actions}"
            )
        if tuple(checkpoint.get("observation_shape", ())) != self.observation_shape:
            raise ValueError(
                f"PPO checkpoint observation shape "
                f"{checkpoint.get('observation_shape')} does not match "
                f"environment {self.observation_shape}"
            )
        upgraded = self._load_network_state(checkpoint)
        if load_optimizer and not upgraded and "optimizer" in checkpoint:
            self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.steps_done = int(checkpoint.get("steps_done", 0))
        return checkpoint

    def load_policy(self, path):
        """Load only the network for deterministic evaluation."""
        checkpoint = torch.load(path, map_location=self.device)
        if int(checkpoint.get("n_actions", -1)) != self.n_actions:
            raise ValueError(
                f"PPO checkpoint action count {checkpoint.get('n_actions')} "
                f"does not match environment {self.n_actions}"
            )
        if tuple(checkpoint.get("observation_shape", ())) != self.observation_shape:
            raise ValueError(
                f"PPO checkpoint observation shape "
                f"{checkpoint.get('observation_shape')} does not match "
                f"environment {self.observation_shape}"
            )
        self._load_network_state(checkpoint)
        self.network.eval()
        self.steps_done = int(checkpoint.get("steps_done", 0))
        return checkpoint
