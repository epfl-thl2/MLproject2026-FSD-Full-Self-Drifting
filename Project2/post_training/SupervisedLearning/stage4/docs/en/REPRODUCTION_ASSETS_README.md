# Stage 4 Reproduction Assets

Optional supplementary assets for independently re-evaluating and retraining
the **Stage 4 Combined** post-training experiment (the research experiment on
the `post-train` branch). Stage 4 Combined is **not** the deployed system: the
deployed system keeps V8 frozen and adds the separate Recovery Head.

**Completeness statement:** This archive contains all 34 Stage 4 recordings,
the two unpublished candidate checkpoints (Recovery-only and Policy-only), the
Stage 4 start states and the core training/evaluation source snapshot. It does
**not** contain the game ROM, battery save, mGBA binary, Python environment,
the baseline `bc_model_v8.pt` or the published `bc_stage4_combined.pt` (those
two weights are already supplied by the submission/Drive input archive and are
not duplicated, by design). Consequently, this is a complete set of Stage 4
*additional* assets, not a standalone executable game bundle; use it together
with the submission checkout and a legal emulator/ROM environment.

## Package layout

```
Stage4_Reproduction_Assets/
├── README.md
├── manifest.json
├── requirements.txt
└── Project2/
    ├── SupervisedLearning/
    │   ├── train.py, baseline_eval.py, generate_eval_states.py, save_state.py
    │   ├── evaluation_calibration.json
    │   ├── src/                         # 11 modules reachable from the entry points
    │   ├── stage4/                      # split manifest, run IDs, cases, run_eval_*.sh
    │   ├── checkpoints/
    │   │   ├── bc_stage4_recovery.pt
    │   │   ├── bc_stage4_policy.pt
    │   │   ├── mgba_start.ss0
    │   │   ├── mgba_start.state
    │   │   ├── mgba_countdown_native_v2.state
    │   │   └── eval_states/start_delay_*.state   (20 files)
    │   ├── demonstrations/              # 34 Stage 4 NPZ recordings at original relative paths
    │   ├── log/baseline/eval_states_manifest.json
    │   └── tools/relocate_state_manifest.py
    └── ReinforceLearning/
        └── src/automatic.py, config.py, observation.py
```

### Included data

- **34 NPZ recordings (30,486,612 bytes total)** at their original relative
  paths under `demonstrations/`:
  - Original demonstration: 1 episode, 592 pairs
    (`demonstrations/collect_racing_20261202_220618.npz`)
  - Controlled Recovery (3A): 20 episodes, 1,225 pairs
    (`formal_stage3a_controlled_recovery_v8_batch01/success/*.npz`,
    `formal_stage3a_controlled_recovery_v8_batch02/success/*.npz`)
  - Policy Correction (3B): 13 episodes, 903 pairs
    (`formal_stage3b_policy_correction_v8_batch01/success/*.npz`)
  - Exact per-file sizes and SHA-256 are in `manifest.json`; split membership
    is in `Project2/SupervisedLearning/stage4/split_manifest.json` and
    `*_run_ids.txt` (train 22/1,947; validation 8/458; test 4/315).
- **Checkpoints:**
  - `bc_stage4_recovery.pt`, 6,603,941 bytes, SHA-256
    `1765051007fbc8aeb2d49950fa150e9d587dc7d96124143afa3f962048345a10`
    (best epoch 2)
  - `bc_stage4_policy.pt`, 6,602,501 bytes, SHA-256
    `a6b903207cdadfc624d2bf4997882f83cf479d537d1857ca2150806b4958df50`
    (best epoch 3)
  - **Not duplicated here** (get from submission/Drive):
    - `bc_model_v8.pt` — 6,597,850 bytes — SHA-256
      `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d`
      (`fsd-submission/Project2/SupervisedLearning/checkpoints/bc_model_v8.pt`)
    - `bc_stage4_combined.pt` — 6,606,309 bytes — SHA-256
      `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2`
      (`fsd-submission/Project2/post_training/SupervisedLearning/checkpoints/bc_stage4_combined.pt`)
- **Start states (all found Stage 4-used states are included):**

| File | Bytes | SHA-256 | Role |
|---|---:|---|---|
| `checkpoints/mgba_start.ss0` | 76,972 | `06a39f5c736902ea06db5f2939573d1539d38e0cb32e36a3da4453389e0eeeef` | default perturbation/evaluation start (`load_mode=lua_load`) |
| `checkpoints/mgba_start.state` | 76,951 | `8ebd91a026650a375cc3270957315370954ad09f9c3e9a04957f83745c83b836` | base state from which the 20 derivative starts were made |
| `checkpoints/mgba_countdown_native_v2.state` | 77,786 | `19abd3006b07af26982c5516f9970387356a8a4edc9576ea57d810d8ffef0b5d` | listed as training-recording state path |
| `checkpoints/eval_states/start_delay_*.state` (20) | — | Each file's SHA-256 is in `log/baseline/eval_states_manifest.json`; all 20 verify locally | 20 controlled normal-start conditions |

  The 20 derivative states were verified against the preserved manifest
  hashes. Note: the historical paper-appendix state hash `a1d532bb...9ec5db` is
  **not** among these and was not found in the workspace or Drive archive; see
  the Evidence package's `ERRATA_AND_REVIEW_NOTES.md` E6. These three base/other
  states and the 20 derivative states are the ones actually referenced by the
  Stage 4 evaluation and split manifests.

### Source snapshot and version

- Source comes from `MLproject2026-FSD-Full-Self-Drifting`, branch
  `human-training-tools`, working tree at
  `fc0455c4ef41654faaac3c5f6300a82ab413f2d5` (Stage 4 experiments were recorded
  on the `post-train` branch at `a8a6b9a1a1b2cffd83550d3870b7801361daf1c9` and
  later inspected in this working tree).
- The copied modules are the transitive source closure of `train.py`,
  `baseline_eval.py`, `generate_eval_states.py`, and `save_state.py`:
  `train.py`, `baseline_eval.py`, `generate_eval_states.py`, `save_state.py`,
  `evaluation_calibration.json`, the 11 modules in `src/` (`__init__`,
  `baseline_eval`, `common`, `dataset`, `eval_states`, `evaluation`, `model`,
  `policy_selector`, `state_tool`, `steering`, `trainer`) and the three bridge
  modules `ReinforceLearning/src/{automatic,config,observation}.py`.
  Per-file sizes, SHA-256 and last-commit provenance are recorded in
  `SOURCE_AND_WEIGHT_INDEX.json` in this package (also present in
  `Stage4_Experiment_Evidence.zip`).
- **Version note:** the submission checkout's
  `Project2/post_training/SupervisedLearning/src/` is a parallel copy that
  differs from this working-tree snapshot in some files (`src/baseline_eval.py`,
  `src/common.py`, `src/eval_states.py`, `src/trainer.py`, `src/stage3.py`,
  `src/stage2_manifest.py`, `ReinforceLearning/src/observation.py`,
  `automatic.py`; `src/policy_selector.py` is absent there). This archive
  preserves the working-tree snapshot that matches the recorded Stage 4 runs.
  The two modified-but-unused working-tree files `src/collect.py` and
  `src/stage2_manifest.py` are not part of the Stage 4 training/evaluation
  runtime and are not included.
- `requirements.txt` is the submission's pinned list: Python 3.11.7, PyTorch
  2.2.1, NumPy 1.26.4, SciPy 1.11.4, scikit-learn 1.2.2, Matplotlib 3.8.0,
  Pillow 10.2.0. The original Stage 4 training reports record `device: cpu`.

## Prerequisites and platform notes

- Python 3.11.7 environment with the packages in `requirements.txt` (PyTorch
  CPU is sufficient for offline training; CUDA was not used for the recorded
  Stage 4 training, which ran on CPU).
- For closed-loop evaluation, mGBA 0.10.5 with Lua scripting, a legal game
  ROM/save and one active Lua client. The submission's
  `post_training/SupervisedLearning/EVALUATION.md` documents the macOS
  state-loading workflow (`--no-reset`, `--no-wait`, Lua script load, etc.);
  Windows and macOS can run the Python evaluation side with the appropriate
  emulator setup, while the main project's live keyboard/audio paths are
  Windows-oriented. Stage 4's evaluator only needs the emulator bridge.
- Keep one Python process using a given `src` package at a time, and run the
  submission's `post_training` helper from `Project2/post_training` as
  documented there, because both `SupervisedLearning` and `post_training` have
  their own `src` package.

## How to use this package

### 1. Verify integrity and state hashes

```python
# from the directory containing the extracted Stage4_Reproduction_Assets
import hashlib, json
from pathlib import Path
root = Path("Stage4_Reproduction_Assets")
m = json.loads((root / "manifest.json").read_text())
bad = []
for it in m["files"]:
    p = root / it["path"]
    if not p.is_file() or p.stat().st_size != it["size"] or hashlib.sha256(p.read_bytes()).hexdigest() != it["sha256"]:
        bad.append(it["path"])
print(m["file_count"], "files; bad:", bad)
```

### 2. Re-evaluate with existing weights (no retraining)

The evaluation code and its default start state live under
`Project2/SupervisedLearning`:

```bash
cd Project2/SupervisedLearning
# Use the combined weight from the submission checkout (not duplicated here)
COMB=/path/to/fsd-submission/Project2/post_training/SupervisedLearning/checkpoints/bc_stage4_combined.pt
python baseline_eval.py --checkpoint "$COMB" \
  --cases stage4/cases/stage4_sealed_cases.json \
  --auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900
```

For the 20 controlled normal starts, the preserved manifest contains original
absolute `state_path` values. Create a local copy without modifying the
preserved file:

```bash
cd Project2/SupervisedLearning
python3 tools/relocate_state_manifest.py \
  --input log/baseline/eval_states_manifest.json \
  --state-dir checkpoints/eval_states \
  --base-state checkpoints/mgba_start.state \
  --output /tmp/eval_states_manifest.local.json
python baseline_eval.py --checkpoint "$COMB" --no-reset \
  --state-manifest /tmp/eval_states_manifest.local.json --batch-states-only \
  --auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900
```

Use the same pattern for `stage4/cases/normal_seg_*.json` and the tuning/training
cases; the exact original commands are in the Evidence package
`docs/en/REPRODUCTION_COMMANDS.md` and the preserved `stage4/run_eval_*.sh`
scripts. These scripts contain the author's absolute paths and `.venv` path and
must be adapted on another machine.

### 3. Retrain Combined from V8 (optional; not performed during this delivery)

The submission's verified helper reproduces the recorded training split and
hyperparameters from the checkpoint metadata:

```bash
# Copy the 34 recordings into the submission helper's expected tree:
#   fsd-submission/Project2/post_training/SupervisedLearning/demonstrations/...
# using the relative paths printed by --list-runs, then:
cd /path/to/fsd-submission/Project2/post_training
python SupervisedLearning/stage4.py --list-runs
python SupervisedLearning/stage4.py --retrain
```

Alternatively, from this asset tree with V8 supplied via `--resume`, the
equivalent upstream `train.py` command is documented in
`../Stage4_Experiment_Evidence/docs/en/REPRODUCTION_COMMANDS.md` §3. The
recorded configuration is: 6 epochs, batch 64, learning rate 2e-4, weight decay
1e-4, features dim 512, dropout 0.05, balanced loss, `--correction-repeat 2`,
seed 2026, CPU, initialized from `bc_model_v8.pt`; `--correction-repeat 2`
oversamples only the original demonstration (592 → 1,184 pairs, recovery 767,
policy 588). The original command-line shell transcript was not logged; the
command in the Evidence package is a reconstruction from recorded metadata and
split files.

## Known limits and missing materials

- **ROM, save and mGBA are not included** (cannot be redistributed). Without
  them, closed-loop re-evaluation cannot run.
- **V8 and Combined weights are not included**; obtain them from submission /
  the Drive input archive using the hashes above.
- **Original screenshots** (BMP) are not included; raw JSON/JSONL evidence is in
  `Stage4_Experiment_Evidence.zip`. Original working-tree screenshots remain on
  the authors' machine.
- **Historical `mgba_start.state` `a1d532bb...`** from the paper appendix is not
  present in the workspace/archive; all Stage 4-used states are included and
  hash-verified (`mgba_start.ss0`, `mgba_start.state`,
  `mgba_countdown_native_v2.state`, 20 `eval_states`).
- **Source snapshot vs submission copy:** some files differ; see the version
  note above and `ERRATA_AND_REVIEW_NOTES.md` E8. Use this snapshot for the
  recorded Stage 4 source version.
- **Training/evaluation reruns were not executed for this delivery**; only
  static integrity/hash checks and the offline metric recomputation in the
  Evidence package (171 checks) were run. Do not treat a successful unzip or
  import check as proof of an end-to-end emulator run.
