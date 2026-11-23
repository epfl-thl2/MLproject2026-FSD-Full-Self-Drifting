# Development environment setup

This guide reproduces the environment verified for Full Self Drifting.

## Verified environment

| Component | Verified version |
|---|---|
| Verified platform | macOS ARM64 |
| Windows status | Setup documented; not yet verified |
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

The equivalent Windows PowerShell workflow is documented in [Windows setup](#9-windows-setup-not-yet-verified).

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

## 9. Windows setup (not yet verified)

The following PowerShell workflow is provided for Windows teammates, but it has not yet been validated on a Windows machine. Record the Windows version, CPU architecture, Python version, and test output when verifying it.

### 9.1 Install prerequisites

Install:

- [Python 3.13](https://www.python.org/downloads/windows/) with **Add Python to PATH** enabled
- [Git for Windows](https://git-scm.com/download/win)
- [mGBA 0.10.5](https://mgba.io/downloads.html)

Open PowerShell in the project workspace and verify Python:

```powershell
py -3.13 --version
py -3.13 -c "import platform; print(platform.machine())"
```

### 9.2 Create the virtual environment

From the repository root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If local PowerShell policy prevents activation, use the virtual environment's interpreter directly instead of changing system policy:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Confirm Stable-Retro imports:

```powershell
python -c "import stable_retro; print(stable_retro.__version__)"
```

### 9.3 Verify mGBA and the ROM

Open the legally obtained USA ROM in mGBA and confirm that the title screen and controls work. Then calculate its SHA-1 in PowerShell:

```powershell
(Get-FileHash "C:\path\to\MarioKartSuperCircuit.gba" -Algorithm SHA1).Hash.ToLower()
```

The result must be:

```text
9d327c030c3e2d9007990518594f70c3340ac56f
```

Use the same sibling-directory layout documented above and copy the verified ROM to:

```text
custom_integrations\MarioKartSuperCircuit-GbAdvance\rom.gba
```

Apply the same `scenario.json` and `rom.sha` corrections described in [Prepare the custom integration](#6-prepare-the-custom-integration).

### 9.4 Run the smoke test

With `custom_integrations` beside the team repository:

```powershell
python .\tests\smoke_test.py
```

For a different integration location:

```powershell
python .\tests\smoke_test.py --integration-path "C:\path\to\custom_integrations"
```

The expected successful output begins with `PASS:` and reports a `(160, 240, 3)` `uint8` observation. Until a teammate runs this successfully on Windows, Windows support remains unverified.

## 10. Known issues

- The `lap` memory variable currently returns invalid values such as `6005`, `4005`, and `2005`.
- Multi-lap reward behavior remains unverified.
- Natural race completion has not yet been tested.
- Windows environment compatibility has not yet been verified.

These are game-integration tasks. Do not compensate for them by guessing memory addresses or redesigning the reward function during environment setup.
