# Full Self Drifting (FSD)

**Reinforcement Learning for Mario Kart with Human Disturbance Simulation**

## 1. Project Overview

Full Self Drifting (FSD) is a reinforcement learning project based on *Mario Kart: Super Circuit* (Game Boy Advance).

The project aims to train an AI agent to navigate racing tracks using visual observations and investigate its ability to handle human-like driving disturbances, such as delayed reactions, incorrect steering, and missed inputs.

The project also explores the potential application of learned driving policies to an AI-assisted driving system.

## 2. Project Objectives

- **Autonomous Driving:** Train an RL agent to navigate Mario Kart tracks using screen observations.
- **Human Disturbance Simulation:** Introduce simulated human input errors into the driving process.
- **Robustness and Recovery:** Evaluate the agent's ability to recover from unexpected driving situations.
- **Driving Assistance:** Explore how learned driving policies can support real-time driving guidance.
- **Performance Evaluation:** Compare driving performance under different disturbance conditions.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Game | Mario Kart: Super Circuit (GBA) |
| Emulator | mGBA |
| RL Environment | Stable-Retro |
| RL Framework | PyTorch / Stable-Baselines3 (TBD) |
| RL Algorithm | DQN / PPO (TBD) |

## 4. System Overview

The proposed RL pipeline consists of:

1. **Game Environment:** Runs Mario Kart and provides visual observations and game feedback.
2. **RL Agent:** Processes observations and learns driving policies.
3. **Action Controller:** Translates agent decisions into game inputs.
4. **Disturbance Module:** Simulates human-like input errors.
5. **Evaluation Module:** Measures driving performance, robustness, and recovery.

The architecture may be extended with a guidance module for human-AI interaction.

## 5. Development Roadmap

- [ ] Set up the Python and mGBA development environments.
- [ ] Integrate Mario Kart with Stable-Retro.
- [ ] Verify game observations, actions, rewards, and reset functionality.
- [ ] Implement and train a baseline RL agent.
- [ ] Develop human disturbance simulation.
- [ ] Evaluate driving performance and recovery.
- [ ] Explore real-time driving assistance.

## 6. Environment Setup

**Status: In Progress**

The project targets Windows and macOS.

Development environment requirements and installation instructions will be documented after compatibility testing.

Game ROM files are not distributed with this repository.

## 7. References

- [Stable-Retro](https://github.com/Farama-Foundation/stable-retro) — Reinforcement learning environments for retro games.
- [mGBA](https://mgba.io/) — Game Boy Advance emulator.
- [Mario Kart: Super Circuit — Gym Retro Integration](https://github.com/LorenzoSimoncini2/MarioKartSuperCircuit-GbAdvance) — Existing game integration and related reinforcement learning research.

Existing integrations may be adapted after compatibility and licensing checks.

## 8. Project Status

**Initial Development — Environment Setup**

Current work focuses on establishing a reproducible development environment and preparing the baseline RL training pipeline.