"""DQN agent, replay memory and CNN policy for Mario Kart observations."""

import copy
import os
import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

import config


def resolve_device(name="auto"):
    """Resolve the configured device with a safe CPU fallback."""
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


class QNetwork(nn.Module):
    """Small Nature-style CNN for one 100x100 grayscale frame."""

    def __init__(self, n_actions, input_shape=config.OBSERVATION_SHAPE, features_dim=512):
        super().__init__()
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
            sample = torch.zeros(1, 1, height, width)
            flattened = self.features(sample).shape[1]
        self.head = nn.Sequential(
            nn.Linear(flattened, features_dim),
            nn.ReLU(),
            nn.Linear(features_dim, n_actions),
        )

    def forward(self, observation):
        if observation.ndim == 3:
            observation = observation.unsqueeze(1)
        return self.head(self.features(observation))


class ReplayBuffer:
    """Fixed-size uint8 replay memory for grayscale frames."""

    def __init__(self, capacity, observation_shape=config.OBSERVATION_SHAPE):
        self.capacity = int(capacity)
        self.observation_shape = tuple(observation_shape)
        self.observations = np.empty(
            (self.capacity, *self.observation_shape), dtype=np.uint8
        )
        self.next_observations = np.empty_like(self.observations)
        self.actions = np.empty(self.capacity, dtype=np.int64)
        self.rewards = np.empty(self.capacity, dtype=np.float32)
        self.dones = np.empty(self.capacity, dtype=np.float32)
        self.position = 0
        self.size = 0

    def add(self, observation, action, reward, next_observation, done):
        index = self.position
        self.observations[index] = observation
        self.actions[index] = action
        self.rewards[index] = float(reward)
        self.next_observations[index] = next_observation
        self.dones[index] = float(done)
        self.position = (self.position + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size, device):
        indices = np.random.randint(0, self.size, size=batch_size)
        observations = torch.as_tensor(
            self.observations[indices], device=device
        ).float().div_(255.0).unsqueeze_(1)
        next_observations = torch.as_tensor(
            self.next_observations[indices], device=device
        ).float().div_(255.0).unsqueeze_(1)
        actions = torch.as_tensor(
            self.actions[indices], device=device, dtype=torch.long
        ).unsqueeze(1)
        rewards = torch.as_tensor(
            self.rewards[indices], device=device, dtype=torch.float32
        )
        dones = torch.as_tensor(
            self.dones[indices], device=device, dtype=torch.float32
        )
        return observations, actions, rewards, next_observations, dones

    def __len__(self):
        return self.size


@dataclass
class DQNSettings:
    learning_rate: float = config.TRAINING["learning_rate"]
    gamma: float = config.TRAINING["gamma"]
    batch_size: int = config.TRAINING["batch_size"]
    buffer_size: int = config.TRAINING["buffer_size"]
    learning_starts: int = config.TRAINING["learning_starts"]
    train_freq: int = config.TRAINING["train_freq"]
    target_update_interval: int = config.TRAINING["target_update_interval"]
    exploration_fraction: float = config.TRAINING["exploration_fraction"]
    exploration_final_eps: float = config.TRAINING["exploration_final_eps"]
    epsilon_start: float = config.TRAINING["epsilon_start_first"]
    features_dim: int = config.TRAINING["features_dim"]
    gradient_clip: float = 10.0
    total_timesteps: int = config.TRAINING["total_timesteps"]


class DQNAgent:
    """DQN with target network and epsilon-greedy exploration."""

    def __init__(self, n_actions, settings=None, device="auto",
                 observation_shape=config.OBSERVATION_SHAPE):
        self.n_actions = int(n_actions)
        self.settings = settings or DQNSettings()
        self.device = resolve_device(device)
        self.observation_shape = tuple(observation_shape)
        self.online = QNetwork(
            self.n_actions, self.observation_shape, self.settings.features_dim
        ).to(self.device)
        self.target = copy.deepcopy(self.online).to(self.device)
        self.target.eval()
        self.optimizer = torch.optim.Adam(
            self.online.parameters(), lr=self.settings.learning_rate
        )
        self.replay = ReplayBuffer(
            self.settings.buffer_size, self.observation_shape
        )
        self.steps_done = 0
        self.epsilon_start = float(self.settings.epsilon_start)
        self.epsilon_steps_done = 0
        self.epsilon_horizon = max(
            1,
            int(self.settings.exploration_fraction * self.settings.total_timesteps),
        )

    def reset_epsilon(self, start=None, exploration_steps=None):
        """Restart epsilon decay for a fresh run or a resumed run."""
        if start is not None:
            self.epsilon_start = float(start)
        steps = (
            self.settings.total_timesteps
            if exploration_steps is None else exploration_steps
        )
        self.epsilon_steps_done = 0
        self.epsilon_horizon = max(
            1, int(self.settings.exploration_fraction * max(1, steps))
        )

    def epsilon(self):
        progress = min(1.0, self.epsilon_steps_done / self.epsilon_horizon)
        return (
            self.settings.exploration_final_eps
            + (1.0 - progress)
            * (self.epsilon_start - self.settings.exploration_final_eps)
        )

    def select_action(self, observation, greedy=False, seed=None,
                      allowed_actions=None, action_weights=None):
        allowed = (
            tuple(range(self.n_actions))
            if allowed_actions is None else tuple(dict.fromkeys(
                int(action) for action in allowed_actions
            ))
        )
        if not allowed:
            raise ValueError("allowed_actions must contain at least one action")
        if any(not 0 <= action < self.n_actions for action in allowed):
            raise IndexError("allowed action outside the Q-value action space")
        if not greedy and random.random() < self.epsilon():
            if action_weights is not None:
                weights = [
                    max(0.0, float(action_weights.get(action, 0.0)))
                    for action in allowed
                ]
                if sum(weights) > 0:
                    return random.choices(allowed, weights=weights, k=1)[0]
            return random.choice(allowed)
        tensor = torch.as_tensor(
            observation, device=self.device, dtype=torch.float32
        ).div_(255.0).unsqueeze(0).unsqueeze(0)
        with torch.no_grad():
            q_values = self.online(tensor)
            if len(allowed) != self.n_actions:
                mask = torch.full_like(q_values, float("-inf"))
                mask[:, list(allowed)] = q_values[:, list(allowed)]
                q_values = mask
            return int(q_values.argmax(dim=1).item())

    def observe(self, observation, action, reward, next_observation, done):
        self.replay.add(observation, action, reward, next_observation, done)
        self.steps_done += 1
        self.epsilon_steps_done += 1

    def train_step(self):
        if len(self.replay) < self.settings.learning_starts:
            return None
        if self.steps_done % self.settings.train_freq != 0:
            return None

        observations, actions, rewards, next_observations, dones = self.replay.sample(
            self.settings.batch_size, self.device
        )
        q_values = self.online(observations).gather(1, actions).squeeze(1)
        with torch.no_grad():
            next_values = self.target(next_observations).max(dim=1).values
            targets = rewards + self.settings.gamma * next_values * (1.0 - dones)

        loss = F.smooth_l1_loss(q_values, targets)
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(
            self.online.parameters(), self.settings.gradient_clip
        )
        self.optimizer.step()

        if self.steps_done % self.settings.target_update_interval == 0:
            self.target.load_state_dict(self.online.state_dict())
        return float(loss.detach().cpu())

    def save(self, path, extra=None):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        checkpoint = {
            "online": self.online.state_dict(),
            "target": self.target.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "steps_done": self.steps_done,
            "n_actions": self.n_actions,
            "observation_shape": self.observation_shape,
            "settings": vars(self.settings),
            "extra": extra or {},
        }
        temporary = path.with_name(path.name + ".tmp")
        torch.save(checkpoint, temporary)
        os.replace(temporary, path)

    def load(self, path, load_optimizer=True):
        checkpoint = torch.load(path, map_location=self.device)
        self.online.load_state_dict(checkpoint["online"])
        self.target.load_state_dict(checkpoint["target"])
        if load_optimizer and "optimizer" in checkpoint:
            self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.steps_done = int(checkpoint.get("steps_done", 0))
        return checkpoint


def load_policy(path, n_actions=None, device="auto", observation_shape=None):
    """Load only the online network for deterministic evaluation."""
    resolved = resolve_device(device)
    checkpoint = torch.load(path, map_location=resolved)
    actions = n_actions or int(checkpoint["n_actions"])
    shape = tuple(
        observation_shape
        or checkpoint.get("observation_shape", config.OBSERVATION_SHAPE)
    )
    features_dim = checkpoint.get("settings", {}).get("features_dim", 512)
    network = QNetwork(actions, shape, features_dim).to(resolved)
    network.load_state_dict(checkpoint["online"])
    network.eval()
    return network, checkpoint
