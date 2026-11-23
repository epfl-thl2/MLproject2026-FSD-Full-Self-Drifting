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
| Verified Platform | macOS ARM64 |
| Windows Support | Setup documented; not yet verified |
| Programming Language | Python 3.13.12 |
| Game | Mario Kart: Super Circuit (GBA) |
| Emulator | mGBA 0.10.5 |
| RL Environment | Stable-Retro 1.0.1 / Gymnasium |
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

- [x] Set up the Python and mGBA development environments on macOS ARM64.
- [x] Integrate Mario Kart with Stable-Retro.
- [x] Verify game observations, actions, rewards, and reset functionality.
- [ ] Implement and train a baseline RL agent.
- [ ] Develop human disturbance simulation.
- [ ] Evaluate driving performance and recovery.
- [ ] Explore real-time driving assistance.

## 6. Environment Setup

**Status: Verified on macOS ARM64**

The verified environment uses Python 3.13.12, mGBA 0.10.5, and Stable-Retro 1.0.1. Windows compatibility has not yet been verified.

See [the development environment setup guide](docs/SETUP.md) for installation, custom integration, ROM verification, and smoke-test instructions.

Game ROM files and save data are not distributed with this repository.

## 7. References

- [Stable-Retro](https://github.com/Farama-Foundation/stable-retro) — Reinforcement learning environments for retro games.
- [mGBA](https://mgba.io/) — Game Boy Advance emulator.
- [Mario Kart: Super Circuit — Gym Retro Integration](https://github.com/LorenzoSimoncini2/MarioKartSuperCircuit-GbAdvance) — Existing game integration and related reinforcement learning research.

The existing integration has been adapted locally for Stable-Retro compatibility after licensing and environment checks.

## 8. Project Status

**Initial Development — Environment Verified**

Stable-Retro can initialize the game, load the supplied integration states, produce RGB observations, accept controller actions, and return rewards and termination flags. Game-integration validation remains in progress: the current `lap` memory variable is invalid, multi-lap reward behavior is unverified, and natural race completion has not yet been tested.
