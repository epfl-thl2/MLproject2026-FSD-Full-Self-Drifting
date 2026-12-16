# Stage 4 Correction Fine-tuning — Implementation Plan

## 1. Data acceptance results (dual filtering: whitelist + manifest)

Formal source scope:

| Source | Collection whitelist | Episodes | Observation–Action pairs | Action distribution A / Right+A / Left+A |
|---|---|---|---|---|
| Original Demonstration | `demonstrations/collect_racing_20261202_220618.npz` | 1 | 592 | 318 / 108 / 166 |
| Controlled Recovery (3A) | `formal_stage3a_controlled_recovery_v8_batch01` + `success/` of `batch02` | 20 | 1225 | 514 / 310 / 401 |
| Policy Correction (3B) | `success/` of `formal_stage3b_policy_correction_v8_batch01` | 13 | 903 | 406 / 197 / 300 |

- All 34 formal episodes passed NPZ field and length validation; there are no duplicate frames.
- All 3A/3B episode manifests satisfy `outcome=success`, matching `data_source`, and `termination_reason=correction_complete`.
- The original demonstration uses the legacy format (no post-training audit fields); its core fields `frames/masks/supervisable/frame_numbers/frame_ends` are complete and load normally.
- Thirteen files were excluded: 2 in 3A `archive/quality_rejected`, 3 integration tests, 2 Stage 2 smoke runs, and 6 acceptance/pilot/legacy tests. No sealed or tuning data entered the formal source set.
- No original collection file was modified or deleted.

## 2. Grouped split (atomic assignment by parent race / save-state derivation)

| Split | Basis | Episodes | Pairs | Source composition |
|---|---|---|---|---|
| train | ORIGINAL + two sessions of 3A batch01 + 3B session01 and session02 race1 | 22 | 1947 | 1 original / 12 recovery / 9 policy |
| val | 3A batch02, independent save state `mgba_countdown_native_v2.state` | 8 | 458 | 8 recovery |
| test | 3B session02 race2, independent parent race | 4 | 315 | 4 policy |

- Each parent-race group appears in exactly one split. Explicit `--train/val/test-run-ids` are passed to the trainer, bypassing the "append everything to train" behaviour of `--stage3-data`.
- Split files: `stage4/split_manifest.json` and `stage4/{train,val,test}_run_ids.txt`.
- Sealed-data guard: `dataset.assert_no_sealed_in_training` is executed both after the split and after any Stage 3 append.

## 3. Training configuration and sampling ratio

Base policy (following PostTraining.md §4): resume from `bc_model_v8.pt`, keep the three action classes and the CNN architecture unchanged, compare LR `2e-4` against `1e-4`, train for a small number of epochs, and select checkpoints by validation `macro_recall`.

Sampling: original demonstrations must be retained. `is_correction_run()` classifies `collect_*` as a correction run, so `--correction-repeat 2` actually oversamples only the original demonstration (592 → 1184 pairs). The reported pair ratio in train is approximately 1184:747:588 (about 47%:30%:23%), in line with the principle of retaining the original demonstration and limiting normal-driving degradation, rather than weighting equally by episode count.

> **Audit note (supplementary; not part of the original plan):** the original Chinese plan states 747 recovery training pairs. The reviewed `stage4/split_manifest.json` contains 767 recovery training pairs (train composition 592 original + 767 recovery + 588 policy = 1947 pairs), which yields 1184:767:588 after the documented repeat. See `ERRATA_AND_REVIEW_NOTES.md`.

Four candidates:

| Candidate | Training data | Output checkpoint |
|---|---|---|
| Baseline | no training | `checkpoints/bc_model_v8.pt` (unchanged) |
| Recovery-only | original + 3A | `checkpoints/bc_stage4_recovery.pt` |
| Policy-only | original + 3B | `checkpoints/bc_stage4_policy.pt` |
| Combined | original + 3A + 3B | `checkpoints/bc_stage4_combined.pt` |

Each main candidate is first run with `--epochs 6 --lr 2e-4 --correction-repeat 2`; depending on offline results, `--epochs 3/9` or `--lr 1e-4` is then used to produce control checkpoints under separate filenames without overwriting V8.

## 4. Evaluation plan

All evaluations use `baseline_eval.py` with the same V8 save state, action execution, and decision interval:

- tuning: the 6 `split=tuning` perturbation cases in `evaluation_cases_stage1_4.json` plus the unperturbed group; used only to select training parameters/candidate checkpoints.
- sealed_test: the 6 `split=sealed_test` cases; used only for final candidate acceptance and never for tuning.
- Metrics: unperturbed finish rate/time/place, perturbation recovery rate and recovery duration, perturbed finish rate, off-track/wrong-way events, etc. (derived from `events.jsonl` and aggregate reports).
- Reports: per-race `summary.json` / `events.jsonl` and batch `baseline_report.json`.

## 5. Blocking-item confirmation

- Data leakage: none (group-level isolation and explicit run IDs).
- Test/invalid data contamination: none (dual whitelist + manifest filtering).
- Training entry point: dry run passed (resume, three classes, validation/test reports normal).
- Sealed protection: `assert_no_sealed_in_training` is effective.
- Pending at plan time: actual training and closed-loop evaluation of the four candidates; evaluation depends on mGBA/Lua automation, whose runnability was to be confirmed separately.
