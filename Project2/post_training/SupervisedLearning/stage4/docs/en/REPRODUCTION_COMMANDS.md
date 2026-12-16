# Recorded Experiment Commands and Parameters

This file separates three levels of activity:

1. **Recomputing the reported numbers from frozen evidence** — runs only on
   this package and needs Python 3 (no PyTorch/emulator).
2. **Re-running the evaluation with existing weights** — needs Python 3.11,
   PyTorch/NumPy, mGBA 0.10.5 with Lua scripting, the game ROM and a valid
   start state.
3. **Retraining from V8 or from scratch** — needs the 34 recordings, V8 and
   Combined weights (see `Stage4_Reproduction_Assets.zip`), and a training
   environment.

## 0. Environment recorded for the original runs

From `Report/Write_Course/main.tex` and `training/logs/*.log`:

- Python 3.11.7; PyTorch 2.2.1; NumPy 1.26.4; scikit-learn 1.2.2; Matplotlib
  3.8.0; mGBA 0.10.5 with Lua scripting (closed-loop evaluation).
- Stage 4 training reports record `device: "cpu"`, 6 epochs, batch size 64,
  learning rate `2e-4`, weight decay `1e-4`, features dim 512, dropout 0.05,
  balanced loss `true`, `drop_release=false`, `require_accelerate=false`,
  `correction_repeat=2`, seed 2026, resumed from `checkpoints/bc_model_v8.pt`.
- Submission dependency declaration (`Project2/requirements.txt`): `numpy==1.26.4`,
  `scipy==1.11.4`, `torch==2.2.1`, `scikit-learn==1.2.2`, `matplotlib==3.8.0`,
  `Pillow==10.2.0`; Python 3.11.7. (Stage 4's closed-loop evaluator also uses
  numpy/torch and the Lua bridge modules.)

## 1. Freeze-evidence checks (no emulator)

```bash
# from the extracted Stage4_Experiment_Evidence directory
python3 tools/verify_stage4_metrics.py
# optional machine-readable report
python3 tools/verify_stage4_metrics.py --json-out verification_report.json
```

Expected: `171/171 checks passed; 0 failed`.

Check package integrity against `manifest.json` (e.g. `sha256sum -c` on a
generated checksum list, or the JSON check in the asset README).

## 2. Recorded closed-loop evaluation commands (exact scripts preserved)

The following are the original `run_eval_*.sh` scripts, executed from
`MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning` with
`PY=../../.venv/bin/python`. The raw scripts are preserved under
`evaluation/scripts/`; the absolute workspace paths and `PY` are workstation
specific and must be adapted for a new machine. The exact recorded commands are:

### Tuning (per candidate; `--batch-all-cases --batch-repeats 1`)

```bash
python baseline_eval.py --checkpoint checkpoints/bc_stage4_combined.pt \
  --run-id stage4_tune_combined --output-root log/stage4_tuning/combined \
  --auto-load-lua --no-wait --cases stage4/cases/stage4_tuning_cases.json \
  --batch-all-cases --batch-repeats 1 --max-game-seconds 600 --max-wall-seconds 900
# same command for policy and recovery with their checkpoints/output roots
python baseline_eval.py --report-only log/stage4_tuning --output-root log/stage4_tuning/report
```

### Sealed test (Combined only)

```bash
python baseline_eval.py --checkpoint checkpoints/bc_stage4_combined.pt \
  --run-id stage4_sealed_combined --output-root log/stage4_sealed/combined \
  --auto-load-lua --no-wait --cases stage4/cases/stage4_sealed_cases.json \
  --batch-all-cases --batch-repeats 1 --max-game-seconds 600 --max-wall-seconds 900
python baseline_eval.py --report-only log/stage4_sealed --output-root log/stage4_sealed/report
```

### Extended 12-case regression

```bash
python baseline_eval.py --checkpoint checkpoints/bc_stage4_combined.pt \
  --run-id stage4_reg_train --output-root log/stage4_regression/training \
  --cases stage4/cases/stage4_train_cases.json --batch-all-cases --batch-repeats 1 \
  --auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900
```

### 20-start unperturbed regression (completed via 4 segments of 5)

The first attempt in `eval_expanded.log` ended with a bridge reconnection
failure (`rc=1`); the successful rerun used `run_eval_normal_segments.sh`:

```bash
for seg in 0 1 2 3; do
  # build stage4/cases/normal_seg_<seg>.json from log/baseline/eval_states_manifest.json (5 conditions)
  python baseline_eval.py --checkpoint checkpoints/bc_stage4_combined.pt \
    --run-id stage4_normal_seg_$seg --output-root log/stage4_regression/normal_seg_$seg \
    --no-reset --state-manifest stage4/cases/normal_seg_$seg.json \
    --batch-states-only --no-batch-normal \
    --auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900
done
python baseline_eval.py --report-only log/stage4_regression --output-root log/stage4_regression/report
```

The original manifest and `normal_seg_*.json` contain absolute state paths from
the authors' workstation. Use `Stage4_Reproduction_Assets/.../tools/relocate_state_manifest.py`
to make a local copy with verified hashes without editing the preserved files.

## 3. Training command reconstruction (original shell invocation not logged)

The original training shell transcripts were not saved; the training logs start
at `Split:`. The exact parameters are preserved in each training report JSON and
in the Combined checkpoint metadata (`training` block). The submission's
verified helper replays the Combined configuration from that metadata:

```bash
# after placing the 34 recordings under Project2/post_training/SupervisedLearning/
# at the relative paths listed by stage4.py --list-runs
cd Project2/post_training
python SupervisedLearning/stage4.py --list-runs
python SupervisedLearning/stage4.py --retrain
```

`stage4.py --retrain` runs the branch trainer with
`--data <34 paths> --resume <V8> --output artifacts/bc_stage4_replay.pt`
and the recorded `epochs=6 batch-size=64 learning-rate=2e-4 weight-decay=1e-4
dropout=0.05 features-dim=512 correction-repeat=2 seed=2026 device=cpu`, with
explicit `--train-run-ids` / `--val-run-ids` / `--test-run-ids`.

The equivalent standalone upstream command (from the Assets package) is:

```bash
cd Project2/SupervisedLearning
python train.py \
  --data demonstrations/collect_racing_20261202_220618.npz \
         demonstrations/formal_stage3a_controlled_recovery_v8_batch01/success/*.npz \
         demonstrations/formal_stage3a_controlled_recovery_v8_batch02/success/*.npz \
         demonstrations/formal_stage3b_policy_correction_v8_batch01/success/*.npz \
  --resume /path/to/fsd-submission/Project2/SupervisedLearning/checkpoints/bc_model_v8.pt \
  --output /tmp/bc_stage4_combined_replay.pt \
  --epochs 6 --batch-size 64 --learning-rate 2e-4 --weight-decay 1e-4 \
  --features-dim 512 --dropout 0.05 --seed 2026 --device cpu --correction-repeat 2 \
  --train-run-ids $(cat stage4/train_run_ids.txt) \
  --val-run-ids $(cat stage4/val_run_ids.txt) \
  --test-run-ids $(cat stage4/test_run_ids.txt)
```

`--correction-repeat 2` repeats only the original demonstration
(`collect_*` is treated as a correction run), producing the 592→1,184
expansion while recovery/policy counts stay at 767/588. This command string is
a faithful reconstruction from recorded parameters and split files, not a
verbatim capture of the original shell history.
