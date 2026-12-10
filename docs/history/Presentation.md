# Weekly Progress Report

## Mario Kart Super Circuit Reinforcement Learning Environment

**Reporting period:** 24–26 November 2026

**Focus:** Stage A — Windows/mGBA reinforcement learning environment

---

## 1. One-Minute Summary

This week I completed the first major milestone of the Mario Kart reinforcement learning project: a working training interface between Python and mGBA on Windows.

The environment can now save and reload a fair pre-start game state, execute discrete driving actions, read in-game telemetry, capture the native game screen, process it into a native 240×160 grayscale observation, and return a standard interface:

```text
observation, reward, terminated, truncated, info
```

The smoke test passed: the car can start from the countdown state, the observation is produced, and rewards are returned. The next stage is to build and train the DQN policy.

---

## 2. Weekly Goal

The goal for this week was not to train the final agent yet. The goal was to remove the main infrastructure risks before starting RL training.

The required questions were:

- Can Python control Mario Kart reliably in mGBA?
- Can we read enough game information to define progress and rewards?
- Can we reset an episode quickly and consistently?
- Can we obtain a visual observation suitable for a convolutional DQN?
- Can the environment return a clean reinforcement learning interface?

---

## 3. System Architecture

```text
Python Trainer / Environment
        │
        ├── SendInput ───────────────▶ mGBA game window
        │                                  │
        │                                  ▼
        └── TCP ◀──── mGBA Lua bridge ◀── Game RAM
                         │
                         ├── READ telemetry
                         ├── SAVE / LOAD state
                         └── SHOT native screenshot
```

The Python side owns the reinforcement learning environment. The Lua script only provides a bridge to mGBA: it reads game memory, saves or loads an emulator state, and requests a native screenshot.

---

## 4. What Was Implemented

### 4.1 Keyboard control

The driving actions were aligned with the previously verified button mappings:

- Left and right turns: accelerate + direction
- Left and right drifts: accelerate + R + direction
- Reverse: down + brake
- Item, horn and pause actions: hold for a configurable duration
- Confirm: Enter, matching the default mGBA setup

The environment exposes six action combinations with three duration levels; turn/drift use 0.4, 0.5 and 0.6 seconds, while accelerate/reverse use 0.65, 0.8 and 0.95 seconds, for 18 discrete Q-values:

```text
accelerate
turn_left
turn_right
reverse
drift_left
drift_right
```

### 4.2 Telemetry protocol

The Lua bridge supports five commands:

| Command | Purpose |
| --- | --- |
| `READ` | Read a telemetry snapshot |
| `PING` | Check that the bridge is alive |
| `SAVE` | Save the current mGBA state |
| `LOAD` | Load the saved state |
| `SHOT` | Save the native game frame |

The bridge uses request IDs and explicit acknowledgement and error messages, so Python can detect a missing or stale response.

### 4.3 State-based reset

The environment uses an mGBA save state instead of navigating the pause menu for every episode.

The saved state is a fair pre-start state: the karts are on the starting grid during the countdown, before crossing the start line.

The reset flow is:

```text
load state
→ read pre-start telemetry
→ capture visual observation
→ return observation to the agent
```

The agent is then responsible for choosing actions such as waiting or accelerating after the countdown.

### 4.4 Visual observation

The first window-capture implementation used the Windows GDI API, but it captured only the upper-left part of the game screen.

The final solution uses mGBA's native screenshot function:

```text
native 240×160 RGB frame
→ grayscale
→ 240×160 grayscale observation
```

This preserves the HUD, track and minimap. The GDI implementation remains as an optional backup, but it is not the default training path.

---

## 5. Telemetry Findings

Several variables were manually calibrated and cross-checked against the original Gym Retro integration and its associated thesis.

Important findings:

- `lap` is zero-based:

```text
0 = first lap
1 = second lap
2 = third lap
3 = finished
```

- Before crossing the start line, `lap` can contain an uninitialized value such as `2005`.
- `place` is also zero-based:

```text
0 = first place
7 = eighth place
```

- `cp` is the current checkpoint index. It starts at 0 and increases by 4 for each checkpoint.
- The checkpoint progress is:

```text
progress = lap × checkpoint_span + cp
```

- `isGoingBackwards > 15` indicates a wrong-way or reversed heading.
- `terrainType` must be interpreted together with `courseType`.
- `terrainType=7` can represent jump, brake or drift actions rather than ordinary ground.

---

## 6. Reward Design

The reward is a sum of progress, race completion and penalty terms:

```text
reward =
    progress
  + lap
  + coin
  + finish
  + wall
  + terrain
  + backwards
  + time
  + speed
  + stuck
```

Current weights:

| Component | Weight |
| --- | ---: |
| New checkpoint progress | `+1.0` |
| Cross start line into lap 0 | `+2.0` |
| Lost checkpoint progress | `-1.0 per progress unit` |
| Completed lap | `+5.0 + 0.25 × lap number` |
| Coin increase | `+0.1 per coin` |
| Race finish | `+25.0` |
| Collision | `-10.0` |
| Unsafe terrain | `-0.25 / second` |
| Wrong-way driving | `-2.5 / second` |
| Racing time | `-0.05 / second` |
| Signed forward speed | `+0.1` forward; `-0.5 × normalized speed` wrong-way |
| Low speed | `-0.2 × ((300-speed)/300)^2 / second` |
| Same-direction steering/drift | `-0.2 per decision` |
| Stuck episode | `-2.0` |

The reward avoids repeatedly rewarding the same checkpoint and gives a final bonus for completing the race. The weights are still provisional and will be tuned after the first DQN training runs.

---

## 7. Validation Results

### 7.1 Bridge preflight

The following were tested successfully:

- `PING` returned the correct command acknowledgement.
- `SAVE` produced a valid mGBA state file.
- `LOAD` restored the saved state.
- Native `SHOT` produced a full `240×160` frame.
- The pre-start screenshot showed the starting grid and countdown, not the pause menu.

### 7.2 Environment smoke test

The environment smoke test verified:

- observation shape: `(100, 100)`
- observation values in the full `0–255` range
- actions execute and advance the game
- `speed`, `lap`, `cp` and `time` are returned in `info`
- reward and reward components are returned
- `terminated` and `truncated` flags are available

During the countdown, the car initially remains almost stationary. Increasing the action hold time made the acceleration clearly visible. This is expected: the kart cannot move normally until the countdown ends.

---

## 8. Problems Solved

### Problem 1: the pause menu looked like a valid start state

The pause menu and the countdown can have similar telemetry:

- low speed
- `lap=2005`
- similar `race_state` values
- similar terrain state

The solution was to require a change in the game timer between consecutive samples. A paused game keeps `time` unchanged; the countdown advances it.

The preflight tool now also writes a timestamped bridge log, so every waiting sample can be inspected.

### Problem 2: reset waited for a lap that could not start

The initial implementation waited for `lap=0` inside `reset()`. However, the starting state is before the start line, so the car does not move and `lap` remains `2005`.

The reset was changed to return the pre-start observation. Starting the race is now part of the agent's subsequent action sequence.

### Problem 3: the first visual observation was cropped

The Windows GDI capture path did not correctly capture the mGBA viewport. Switching to mGBA's native screenshot solved the issue.

---

## 9. Current Status

**Stage A is complete at the environment level.**

Completed:

- mGBA control and telemetry
- save/load-based reset
- native screen capture
- native 240×160 grayscale observations
- 18 discrete action/duration pairs
- reward and termination interface
- pre-start state validation
- environment smoke test

Not yet completed:

- a full multi-lap stability test
- systematic finish, timeout, stuck and external-reset tests
- optimization of PNG capture and control frequency
- real mGBA training and policy evaluation

---

## 10. Next Steps

1. Receive and address the external code review of `ReinforceLearning/src`.
2. Add final edge-case tests for reset, finish and timeout behavior.
3. Run a short smoke training with the implemented convolutional DQN.
4. Tune training duration, action hold time and reward weights.
5. Train and evaluate a baseline on Peach Circuit.
6. Add simulated input disturbances and train recovery behavior.
7. Later, add the frame-prediction model and voice-guidance pipeline.

---

## 11. Discussion Points for the Meeting

- Is the current 4 Hz baseline with 1/2/3 duration levels and the new per-action timing formulas appropriate while the screenshot path is still file-based?
- Should the first DQN use the current six action combinations, or restore brake or waiting behavior if starts become unstable?
- Should the first training run start at Peach Circuit only, with the other tracks added after stable multi-lap completion?
- Should the first policy use a single grayscale frame with a two-frame max, or a stacked multi-frame observation?
- Which reward should be prioritized first: checkpoint progress, lap completion, or finishing position?

---

## Appendix: Current Milestone Statement

> We have built and validated a Windows mGBA-based reinforcement learning environment for Mario Kart Super Circuit. It can restore a fair pre-start state, execute driving actions, capture visual observations, read game telemetry, compute a progress-based reward, and expose a standard reset/step interface. The next step is to use this environment to train and evaluate the first DQN policy.
