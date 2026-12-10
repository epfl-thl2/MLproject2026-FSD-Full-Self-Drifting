# Development environment setup

This guide records the environments used by Full Self Drifting.

**2026-12-10 documentation update:** For the current entry points and prerequisites,
start with the [prediction README](../Project2/prediction/README.md).
Sections 1–10 preserve the earlier Stable-Retro setup and its verification scope;
their Windows caveats refer to that backend, not the standalone mGBA experiments.
Section 11 records the 2026-12-02 collection setup. Later automatic driving uses
a separate mGBA development build supporting `--script`; see
[automatic driving setup](../Project2/prediction/docs/control/road_autopilot.md).
The older “pending” statements below describe the state at the recorded date.

**2026-12-02 update:** Sections 1–10 describe the earlier Stable-Retro setup.
For the current standalone mGBA + Lua data collector on Windows, use
[section 11](#11-windows-standalone-mgba--lua-collection-setup).
The standalone app and local TCP transport are now verified on this machine;
the supplied ROM now matches the project SHA-1 and reaches the game title screen;
driving controls and frame synchronization remain pending.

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

## 11. Windows standalone mGBA + Lua collection setup

This path runs `Project2/prediction/collection/collect_branches.py`. It does not
require Stable-Retro or a trained model. Commands below run from the repository root.

### Installed and checked on 2026-12-02

| Component | Result |
|---|---|
| Python | Conda `fsd`, Windows AMD64, Python 3.13.7; original `.venv` used 3.13.6 |
| NumPy / Pillow | 2.3.4 / 12.0.0; `pip check` passed |
| mGBA | Official portable Windows x64 0.10.5, commit `26b7884bc25a5933960f3cdcd98bac1ae14d42e2` |
| Executable | `Project2/Mario_install/mGBA.exe` |
| GUI | Main window and Tools → Scripting opened successfully |
| Lua | Console returned `Lua 5.4`, `socket=table`, `connect=function` |
| Local TCP | mGBA sent `MGBA_SETUP_OK`; Python received the exact 13 bytes on localhost |
| ROM / real save state | ROM at `emulator/Mario Kart - Super Circuit (USA).gba`, SHA-1 matches; real `prediction_data/anchors/smoke01.state` and JSON saved (79,726 bytes) and reloaded for four action branches |
| Real single-anchor collection | `prediction_data/smoke_retry01` and `smoke_retry01_slow`: 4 accepted, 0 rejected each, frame 3759 → 3819; delayed-receive comparison identical |
| Game launch | Confirmed Mario Kart title screen running at approximately 60 FPS |

The archive came from the [official 0.10.5 release](https://github.com/mgba-emu/mgba/releases/tag/0.10.5),
asset `mGBA-0.10.5-win64.7z`. Its locally recorded SHA-256 is
`b497a57c7d9093834dadc64f33a90f7c411439c21fdb8a0143255a45ea37563a`.
This records the downloaded file identity, not a separate publisher-signature check.
The portable distribution, generated data and virtual environment are ignored by Git.

### Recreate the Python collection environment

```powershell
conda env create -f Project2/prediction/environment.yml
conda activate fsd
python -m pip check
python Project2/prediction/collection/collect_branches.py --help
```

On this machine `fsd` lives at `D:\miniconda3\envs\fsd` and is already created;
only activation in **Miniconda Prompt** is needed for daily use. The current
PowerShell session does not recognize `conda`, and its script policy blocks the
activation hook. Instead, use the executable directly without changing that policy:

```powershell
& 'D:\miniconda3\Scripts\conda.exe' run --no-capture-output -n fsd python Project2/prediction/tools/start_game.py --check
```

Python 3.13.7 was approved because defaults and conda-forge do not provide Windows
Python 3.13.6. pip 25.2, NumPy 2.3.4 and Pillow 12.0.0 match the old `.venv`.
The old `.venv` is retained. The collection environment file is separate from
the earlier Stable-Retro requirements.

### Open mGBA

```powershell
& .\Project2\Mario_install\mGBA.exe --scale 4 -C fullscreen=0 -C lockAspectRatio=1 -C pauseOnFocusLost=0 -C pauseOnMinimize=0
```

The command opens a 4x window with the aspect ratio preserved, and keeps emulation
running when focus moves to Python or the app is minimized. The prediction launcher
uses the same window defaults; pass `--scale 3` for a smaller window. An existing
full-screen window can be switched back with Alt+Enter.
Without a ROM, the mGBA logo is expected; this is not a running game.
The program currently uses the system's Chinese UI: Tools → Scripting is **工具 → 脚本**.

### Use the supplied game file

The current file is at **repository-root** `emulator/Mario Kart - Super Circuit (USA).gba`.
`Project2/emulator` does not currently exist. Its SHA-1 matches the project reference.
The `mGBA-0.10.5-win32-installer.exe` beside it is an installer; use the already
installed x64 portable executable at `Project2/Mario_install/mGBA.exe`.

The prediction launcher finds these locations without moving the ROM:

```powershell
python Project2/prediction/tools/start_game.py --check
python Project2/prediction/tools/start_game.py
```

It also supports `--rom` and `--emulator` overrides, and will find a future
`Project2/emulator` directory if the files are moved there.

Expected SHA-1: `9d327c030c3e2d9007990518594f70c3340ac56f`.
Check manual input first. The existing recorder expects keyboard X=A, Z=B,
S=R, arrow keys=direction, Enter=Start. Confirm these in Tools → Settings
before recording; the bindings have not yet been tested in the game on this machine.

Enter Peach Circuit, cross the start line, and save an anchor:

```powershell
python Project2/SupervisedLearning/save_state.py --output Project2/prediction/prediction_data/anchors/a01.state
```

Load the generated Lua script printed by Python in mGBA's scripting window,
then resume emulation. Follow the [collection README](../Project2/prediction/docs/collection/collection.md)
to capture the remaining anchors and perform normal/slow-receive validation.
Use `python` after activating `fsd`, or the `conda run` form above.

**Remaining verification:** systematic key/memory calibration, broader callback
timing coverage, and the real 10-anchor comparison. The single-anchor normal/slow
experiment establishes a working collection path, not training-dataset readiness.
