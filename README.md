# Full Self Drifting (FSD)

**Real-Time Mario Kart Co-Pilot for Visually Impaired Players**

## 1. Project Overview

Full Self Drifting (FSD) is a real-time driving assistance project based on *Mario Kart: Super Circuit* (Game Boy Advance). Its goal is to provide visually impaired players with timely, understandable voice guidance.

The project combines an RL driving policy, visual state estimation, and voice guidance. It estimates driving state from game images, uses an RL agent to recommend actions, and converts those actions into spoken instructions for the player.

It also investigates recovery from delayed reactions, incorrect steering, and missed inputs rather than replacing the player with a fully autonomous driving agent.

## 2. Project Objectives

- **RL Driving and Recovery:** Learn a baseline driving policy and simulate delayed, incorrect, or missed player inputs so the agent can recover from abnormal driving states.
- **Visual State Estimation:** Predict the information needed for driving decisions from game images, gradually reducing dependence on emulator-internal data.
- **Real-Time Voice Guidance:** Convert recommended actions into short, timely spoken instructions while accounting for speech and player reaction delays.
- **Performance Evaluation:** Compare driving, recovery, and assistance performance across tracks and disturbance conditions.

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

The project consists of three cooperating functional modules. The first two are the main machine learning tasks:

1. **Module 1 — RL Driving Policy:** Trains the baseline driving policy. User disturbance simulation remains part of this module, allowing the agent to learn recovery from delayed, incorrect, or missed player inputs.
2. **Module 2 — Visual State Estimation:** Collects game screenshots and corresponding state data, then predicts the driving information needed by the RL agent. It will begin with direct game captures and later explore camera images; the model architecture is still TBD.
3. **Module 3 — Voice Guidance:** Converts recommended actions into short spoken instructions using text-to-speech (TTS), while accounting for speech and player reaction delays. This software module may not require a separately trained ML model.

During operation, visual state estimation supplies inputs to the RL driving policy, which recommends an action. Voice guidance then communicates that action to the player as a real-time co-pilot.

## 5. Development Roadmap

- [x] Set up the Python and mGBA development environments on macOS ARM64.
- [x] Integrate Mario Kart with Stable-Retro.
- [x] Verify game observations, actions, rewards, and reset functionality.
- [ ] Implement and train a baseline RL driving policy with user disturbance simulation and recovery.
- [ ] Develop visual state estimation from game captures.
- [ ] Implement real-time voice guidance with TTS.
- [ ] Evaluate driving recovery, visual prediction, and guidance performance.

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
