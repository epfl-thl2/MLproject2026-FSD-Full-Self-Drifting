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
                 n_combinations=6, n_durations=len(config.ACTION_DURATIONS)):
        super().__init__()
        if n_combinations * n_durations != n_actions:
            raise ValueError(
                "n_combinations * n_durations must equal n_actions"
            )
        self.n_actions = int(n_actions)
        self.n_combinations = int(n_combinations)
        self.n_durations = int(n_durations)
        height, width = input_shape
        self.features = nn.Sequential(
            nn.Conv2d(1, 32, kernel_size=8, stride=4),
            nn.ReLU(),
            nn.Conv2d(32, 64, kernel_size=4, stride=2),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, stride=1),
            nn.ReLU(),
            nn.Flatten(),
        )
        with torch.no_grad():
            flattened = self.features(torch.zeros(1, 1, height, width)).shape[1]
        self.shared = nn.Sequential(
            nn.Linear(flattened, features_dim),
            nn.ReLU(),
        )
        self.combination_actor = nn.Linear(features_dim, self.n_combinations)
        self.duration_actor = nn.Linear(features_dim, self.n_durations)
        self.critic = nn.Linear(features_dim, 1)
        if action_prior is not None:
            prior = torch.as_tensor(action_prior, dtype=torch.float32)
            if prior.numel() != self.n_actions:
                raise ValueError("action_prior must have one value per action")
            prior = prior.clamp_min(1e-8)
            combination_prior = prior.reshape(
                self.n_combinations, self.n_durations
            ).sum(dim=1)
            duration_prior = prior.reshape(
                self.n_combinations, self.n_durations
            ).sum(dim=0)
            self.combination_actor.bias.data.copy_(
                torch.log(combination_prior / combination_prior.sum())
            )
            self.duration_actor.bias.data.copy_(
                torch.log(duration_prior / duration_prior.sum())
            )

    def forward(self, observation):
        combination_logits, duration_logits, value = self.separate_logits(
            observation
        )
        joint_logits = (
            combination_logits.unsqueeze(2)
            + duration_logits.unsqueeze(1)
        ).reshape(combination_logits.shape[0], self.n_actions)
        return joint_logits, value

    def separate_logits(self, observation):
        """Return combination logits, duration logits and state value."""
        if observation.ndim == 3:
            observation = observation.unsqueeze(1)
        shared = self.shared(self.features(observation))
        return (
            self.combination_actor(shared),
            self.duration_actor(shared),
            self.critic(shared).squeeze(-1),
        )

    @staticmethod
    def masked_logits(logits, action_mask=None):
        """Prevent invalid prestart actions from receiving probability mass."""
        if action_mask is None:
            return logits
        if not torch.is_tensor(action_mask):
            action_mask = torch.as_tensor(action_mask, device=logits.device)
        action_mask = action_mask.to(device=logits.device, dtype=torch.bool)
        if action_mask.ndim == 1:
            action_mask = action_mask.unsqueeze(0)
        return logits.masked_fill(~action_mask, -1e9)

    def distribution(self, observation, action_mask=None):
        logits, value = self.forward(observation)
        return Categorical(logits=self.masked_logits(logits, action_mask)), value

    def evaluate_actions(self, observations, actions, action_masks=None):
        """Return log probabilities, entropies and values for PPO updates."""
        logits, values = self.forward(observations)
        logits = self.masked_logits(logits, action_masks)
        distribution = Categorical(logits=logits)
        return (
            distribution.log_prob(actions),
            distribution.entropy(),
            values,
        )


class PPORolloutBuffer:
    """Small on-policy rollout buffer; observations stay uint8 in host memory."""

    def __init__(self, n_actions):
        self.n_actions = int(n_actions)
        self.reset()

    def reset(self):
        self.observations = []
        self.actions = []
        self.old_log_probs = []
        self.values = []
        self.rewards = []
        self.dones = []
        self.next_values = []
        self.action_masks = []
        self.returns = None
        self.advantages = None

    def add(self, observation, action, old_log_prob, value, reward,
            done, next_value, action_mask):
        self.observations.append(np.asarray(observation, dtype=np.uint8).copy())
        self.actions.append(int(action))
        self.old_log_probs.append(float(old_log_prob))
        self.values.append(float(value))
        self.rewards.append(float(reward))
        self.dones.append(bool(done))
        self.next_values.append(float(next_value))
        self.action_masks.append(
            np.asarray(action_mask, dtype=np.bool_).copy()
            if action_mask is not None
            else np.ones(self.n_actions, dtype=np.bool_)
        )

    def __len__(self):
        return len(self.actions)

    def compute_gae(self, gamma, gae_lambda):
        """Compute GAE. Truncations bootstrap; true terminations do not."""
        values = np.asarray(self.values, dtype=np.float32)
        rewards = np.asarray(self.rewards, dtype=np.float32)
        next_values = np.asarray(self.next_values, dtype=np.float32)
        dones = np.asarray(self.dones, dtype=np.float32)
        advantages = np.zeros_like(rewards)
        next_advantage = 0.0
        for index in range(len(rewards) - 1, -1, -1):
            nonterminal = 1.0 - dones[index]
            delta = rewards[index] + gamma * next_values[index] - values[index]
            next_advantage = (
                delta + gamma * gae_lambda * nonterminal * next_advantage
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
        return observations, actions, old_log_probs, returns, advantages, masks


class PPOAgent:
    """Discrete PPO agent with masked stochastic rollouts."""

    def __init__(self, n_actions, settings=None, device="auto",
                 observation_shape=config.OBSERVATION_SHAPE,
                 action_prior=None):
        self.n_actions = int(n_actions)
        self.settings = settings or PPOSettings()
        self.device = resolve_device(device)
        self.observation_shape = tuple(observation_shape)
        self.network = PPOActorCritic(
            self.n_actions,
            self.observation_shape,
            self.settings.features_dim,
            action_prior=action_prior,
        ).to(self.device)
        self.optimizer = torch.optim.Adam(
            self.network.parameters(),
            lr=self.settings.learning_rate,
        )
        self.buffer = PPORolloutBuffer(self.n_actions)
        self.steps_done = 0

    def _observation_tensor(self, observation):
        return torch.as_tensor(
            observation, device=self.device, dtype=torch.float32
        ).div_(255.0).unsqueeze(0).unsqueeze(0)

    def _mask_tensor(self, allowed_actions):
        if allowed_actions is None:
            return None
        allowed = list(dict.fromkeys(int(action) for action in allowed_actions))
        if not allowed:
            raise ValueError("allowed_actions must contain at least one action")
        if any(not 0 <= action < self.n_actions for action in allowed):
            raise IndexError("allowed action outside the PPO action space")
        mask = np.zeros(self.n_actions, dtype=np.bool_)
        mask[allowed] = True
        return mask

    def act(self, observation, allowed_actions=None, forced_action=None,
            deterministic=False):
        """Sample an action and return (action, log_prob, value, action_mask)."""
        action_mask = self._mask_tensor(allowed_actions)
        tensor = self._observation_tensor(observation)
        with torch.no_grad():
            logits, value = self.network(tensor)
            logits = self.network.masked_logits(
                logits,
                None if action_mask is None else torch.as_tensor(
                    action_mask, device=self.device
                ).unsqueeze(0),
            )
            distribution = Categorical(logits=logits)
            if forced_action is not None:
                if action_mask is not None and not action_mask[int(forced_action)]:
                    raise ValueError("forced_action is disabled by action mask")
                action = torch.tensor(
                    [int(forced_action)], device=self.device, dtype=torch.long
                )
            elif deterministic:
                action = torch.argmax(logits, dim=-1)
            else:
                action = distribution.sample()
            log_prob = distribution.log_prob(action)
            return (
                int(action.item()),
                float(log_prob.item()),
                float(value.item()),
                action_mask if action_mask is not None else np.ones(
                    self.n_actions, dtype=np.bool_
                ),
            )

    def value(self, observation):
        """Evaluate V(s) for GAE bootstrapping."""
        tensor = self._observation_tensor(observation)
        with torch.no_grad():
            _, value = self.network(tensor)
            return float(value.item())

    def store(self, observation, action, old_log_prob, value, reward,
              done, next_value, action_mask):
        self.buffer.add(
            observation, action, old_log_prob, value, reward,
            done, next_value, action_mask,
        )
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
        observations, actions, old_log_probs, returns, advantages, masks = (
            self.buffer.tensors(self.device)
        )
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
                    actions[batch_tensor],
                    masks[batch_tensor],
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
            "network": self.network.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "steps_done": self.steps_done,
            "n_actions": self.n_actions,
            "n_combinations": self.network.n_combinations,
            "n_durations": self.network.n_durations,
            "factorized_actor": True,
            "observation_shape": self.observation_shape,
            "settings": vars(self.settings),
            "extra": extra or {},
        }
        temporary = path.with_name(path.name + ".tmp")
        torch.save(checkpoint, temporary)
        os.replace(temporary, path)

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
        self.network.load_state_dict(checkpoint["network"])
        if load_optimizer and "optimizer" in checkpoint:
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
        self.network.load_state_dict(checkpoint["network"])
        self.network.eval()
        self.steps_done = int(checkpoint.get("steps_done", 0))
        return checkpoint
