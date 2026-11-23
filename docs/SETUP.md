# Development environment setup

This guide reproduces the environment verified for Full Self Drifting.

## Verified environment

| Component | Verified version |
|---|---|
| Platform | macOS ARM64 |
| Python | 3.13.12 |
| mGBA | 0.10.5 |
| Stable-Retro | 1.0.1 |
| Game | Mario Kart: Super Circuit (USA) |
| ROM SHA-1 | `9d327c030c3e2d9007990518594f70c3340ac56f` |

Windows compatibility has not yet been verified.

## 1. Prerequisites

Install Python 3.13 and Git. On macOS, install mGBA 0.10.5 from [mgba.io](https://mgba.io/) or Homebrew:

```sh
brew install --cask mgba
```

Verify the Python interpreter and machine architecture:

```sh
python3 --version
uname -m
```

## 2. Create the virtual environment

From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

On Windows, virtual-environment activation typically uses `.venv\Scripts\activate`; the complete Windows workflow is not yet verified.

## 3. Install dependencies

```sh
python -m pip install -r requirements.txt
```

Confirm Stable-Retro imports correctly:

```sh
python -c "import stable_retro; print(stable_retro.__version__)"
```

## 4. Verify mGBA manually

Open a legally obtained copy of *Mario Kart: Super Circuit (USA)* in mGBA and confirm that the title screen and controller input work. The standalone application is useful for manual verification; Stable-Retro runs its bundled mGBA libretro core.

## 5. Verify and place the ROM

ROM files are copyrighted and must not be committed to this repository. On macOS, verify the file before using it:

```sh
shasum /path/to/MarioKartSuperCircuit.gba
```

The result must be:

```text
9d327c030c3e2d9007990518594f70c3340ac56f
```

The final integration layout must expose the ROM as `rom.gba`:

```text
custom_integrations/
└── MarioKartSuperCircuit-GbAdvance/
    ├── data.json
    ├── rom.gba
    ├── rom.sha
    ├── scenario.json
    ├── script_race.lua
    └── save_states/
```

## 6. Prepare the custom integration

Obtain the integration files from the [original integration repository](https://github.com/LorenzoSimoncini2/MarioKartSuperCircuit-GbAdvance) and place its game directory under `custom_integrations/`. Keeping `custom_integrations/` beside this repository works with the smoke-test default:

```text
workspace/
├── MLproject2026-FSD-Full-Self-Drifting/
└── custom_integrations/
    └── MarioKartSuperCircuit-GbAdvance/
```

Apply these verified integration corrections locally:

1. In `scenario.json`, replace the missing `script_test.lua` reference with `script_race.lua`.
2. Create `rom.sha` containing only:

   ```text
   9d327c030c3e2d9007990518594f70c3340ac56f
   ```

3. Place the verified ROM at `MarioKartSuperCircuit-GbAdvance/rom.gba`.
4. Keep the existing states under `save_states/`. Stable-Retro 1.0.1 can load them through explicit nested names such as `save_states/mario_circuit_M`.

Do not add the ROM or save states to Git.

## 7. Initialize Stable-Retro

The essential initialization sequence is:

```python
import stable_retro
from stable_retro import data

data.add_custom_integration("../custom_integrations")
env = stable_retro.make(
    "MarioKartSuperCircuit-GbAdvance",
    state="save_states/mario_circuit_M",
    inttype=data.Integrations.CUSTOM_ONLY,
    render_mode="rgb_array",
)
observation, info = env.reset()
env.close()
```

## 8. Run the smoke test

With the sibling-directory layout above:

```sh
python tests/smoke_test.py
```

For a different location:

```sh
python tests/smoke_test.py --integration-path /path/to/custom_integrations
```

The verified test initializes the game, loads `save_states/mario_circuit_M`, resets to a 240×160 RGB observation, submits a few A-button actions, validates Gymnasium step results, and closes cleanly.

## 9. Known issues

- The `lap` memory variable currently returns invalid values such as `6005`, `4005`, and `2005`.
- Multi-lap reward behavior remains unverified.
- Natural race completion has not yet been tested.
- Windows environment compatibility has not yet been verified.

These are game-integration tasks. Do not compensate for them by guessing memory addresses or redesigning the reward function during environment setup.
