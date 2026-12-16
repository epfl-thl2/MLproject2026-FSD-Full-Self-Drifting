# Stage 4 Correction Fine-tuning — Final Delivery Report

> **Important correction (evaluation scope):** the first version of the report compared the baseline recovery rate of 50% over all 24 cases directly with the 100% recovery rate of candidate tuning/sealed subsets. Because both the case sets and the scoreable denominators differed, that comparison is invalid. See `stage4/COMPARABILITY_AUDIT.md` for details. Strict paired evaluation, the 12-case independent recovery regression, and the 20-start unperturbed regression have since been completed; the conclusions are given in Sections 4 and 5.

## 1. Data list and acceptance

### Formal sources (dual filtering: whitelist + manifest)

| Source | Scope | Episodes | Pairs | A / Right+A / Left+A |
|---|---|---|---|---|
| Original Demonstration | `demonstrations/collect_racing_20261202_220618.npz` | 1 | 592 | 318 / 108 / 166 |
| Controlled Recovery (3A) | `success/` of `formal_stage3a_...batch01` + `batch02` | 20 | 1225 | 514 / 310 / 401 |
| Policy Correction (3B) | `success/` of `formal_stage3b_...batch01` | 13 | 903 | 406 / 197 / 300 |

- Core fields and lengths of all 34 formal episodes passed validation; all 3A/3B manifests have `outcome=success` and the correct `data_source`.
- Thirteen non-formal files were excluded (2 in 3A archive, 3 integration, 2 Stage 2 smoke, 6 acceptance/pilot/legacy tests); sealed/tuning data never entered training.
- Grouped split (`stage4/split_manifest.json`): train 22 eps / 1947 pairs, validation 8 / 458, test 4 / 315; parent-race groups are isolated atomically with no leakage.

## 2. Training configuration

- Initialisation: `checkpoints/bc_model_v8.pt`, SHA-256 `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d` (not overwritten).
- Resume, LR `2e-4`, 6 epochs, batch 64, `--correction-repeat 2` (oversamples only the original demonstration), CPU, seed 2026.
- Four candidates with independent checkpoints:

| Candidate | File | SHA-256 |
|---|---|---|
| Baseline | `checkpoints/bc_model_v8.pt` | `ed4c8257...` |
| Recovery-only | `checkpoints/bc_stage4_recovery.pt` | `1765051007fbc8aeb2d49950fa150e9d587dc7d96124143afa3f962048345a10` |
| Policy-only | `checkpoints/bc_stage4_policy.pt` | `a6b903207cdadfc624d2bf4997882f83cf479d537d1857ca2150806b4958df50` |
| Combined | `checkpoints/bc_stage4_combined.pt` | `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2` |

## 3. Offline metrics (for reference only)

| Candidate | best epoch | val macro_recall | test macro_recall |
|---|---|---|---|
| Recovery-only | 2 | 0.575 | 0.629 |
| Policy-only | 3 | 0.580 | 0.631 |
| Combined | 3 | 0.600 | 0.668 |

## 4. Closed-loop evaluation (real emulator, unified configuration)

Baseline reuses the existing Stage 1.4 reports (identical checkpoint SHA; `log/baseline/stage1_4_A_normal_fair_report` and `stage1_4_C_perturbed_full_report`):
- Unperturbed: 20/20 finishes, all places 8, top-four rate 0.
- Perturbed: 24/24 finishes, 10/20 = 50% scoreable recoveries, median recovery 146.5 frames.

Tuning (6 tuning perturbation cases + 1 normal case, one batch per checkpoint):

| Candidate | Unperturbed finishes | Perturbed finishes | Scoreable recovery | Median recovery | Place |
|---|---|---|---|---|---|
| Combined | 1/1 | 6/6 | 3/3 (100%) | 164 frames | 8 |
| Recovery-only | 1/1 | 6/6 | 2/4 (50%) | 68 frames | 8 |
| Policy-only | 1/1 | 3/4 (0.75) † | 1/3 (33%) | 71 frames | 8 |

† **Audit correction:** the original Chinese report recorded `6/8 (0.75)` for Policy-only perturbed finishes. Raw evaluation records show that only four Policy-only tuning perturbation cases were executed (3 finished, 1 aborted on a fixed-frame input timeout); the remaining two tuning cases were never executed because the batch ended with `rc=1`. Scoreable recovery remains 1/3 because the aborted case is not scoreable. See `ERRATA_AND_REVIEW_NOTES.md` and `evaluation/scripts/eval_tuning.log`.

Sealed_test (only the best candidate selected from tuning, Combined; 6 sealed perturbation cases + 1 normal case):
- Unperturbed finishes 1/1, place 8.
- Perturbed finishes 6/6, scoreable recovery 3/3 (100%), median recovery 113 frames, P90 185 frames.
- Per case: `test_left_a_18_f2100` 185 frames, `test_left_only_45_f11400` 62 frames, `test_right_a_18_f5400` 113 frames succeeded; 3 cases timed out during recovery but still finished. ‡
  ‡ **Audit correction:** the original Chinese report wrote `tune_left_a_18_f2100` for the first sealed case; the raw sealed summary is `test_left_a_18_f2100`. See `ERRATA_AND_REVIEW_NOTES.md`.

### Scope correction and expanded regressions

- The first version compared the baseline's full 24-case recovery rate (10/20 = 50%) directly with candidate subsets at 3/3 = 100%; the case sets and scoreable denominators differ, so the comparison is invalid. See `stage4/COMPARABILITY_AUDIT.md` for the full check.
- Strict pairing (same case, scoreable for both controllers): tuning 3 cases, baseline 1/3 vs Combined 3/3; sealed 3 cases, baseline 0/3 vs Combined 3/3.
- Expanded independent regression: on the same 12 `training_candidate` cases as the baseline (unused during tuning), Combined achieved 10/10 scoreable recovery (median 89 frames), while the baseline over the same 12 cases was 7/11 (63.6%). The denominators differ (11 vs 10 scoreable): baseline also scored on `train_left_a_30_f9600` (success), whereas Combined's `train_left_a_30_f9600` was not recovery-scoreable and `train_right_a_30_f10800` ended with an evaluation error in both runs. On the 10 cases scoreable for both, baseline was 6/10 and Combined 10/10. This supports that the recovery improvement is not a small-sample tuning artefact.
- Unperturbed regression over 20 controlled starts (same manifest as baseline A_normal_fair) completed: Combined 20/20 official finishes, median time 158.1 s; baseline on the same set 20/20, median time 235.5 s; Combined was faster on 19/20 starts, mean time ratio 0.685. The displayed place remains 8; this is not described as a place improvement.

## 5. Basis for selecting the best model

**Combined (`bc_stage4_combined.pt`) was selected.** Reasons:
1. Under strict pairing, tuning (1/3→3/3) and sealed (0/3→3/3) both favour Combined over the baseline; the expanded independent regression on 12 `training_candidate` cases reached 10/10 versus baseline 7/11, supporting that the recovery improvement is not accidental.
2. Unperturbed regression on the same 20 starts: finish rate stays at 20/20, median time 158.1 s vs baseline 235.5 s, faster on 19/20 starts, mean time ratio 0.685; this supports no degradation in normal driving and a clear time improvement.
3. Offline validation/test macro_recall is also highest among the three candidates (0.600 / 0.668).
4. Final sealed_test acceptance: 100% perturbed finishes, 3/3 scoreable recovery, median recovery 113 frames.
5. Policy-only on its own degrades perturbation recovery (tuning recovery only 1/3; perturbed finish 0.75 = 3/4 on the executed batch), indicating that Stage 3A recovery data and the original demonstration must be retained jointly.
6. The in-game displayed place remains 8; this is not described as a place improvement. No Stage 5/Racing collection was entered.

## 6. Deliverable paths

- Plan: `stage4/PLAN.md`
- Data split: `stage4/split_manifest.json`, `stage4/{train,val,test}_run_ids.txt`
- Training results: `stage4/TRAINING_RESULTS.md`, `stage4/train_logs/`
- Candidate checkpoints: `checkpoints/bc_stage4_recovery.pt`, `bc_stage4_policy.pt`, `bc_stage4_combined.pt`
- Evaluation cases: `stage4/cases/stage4_tuning_cases.json`, `stage4_sealed_cases.json`
- Evaluation scripts: `stage4/run_eval_tuning.sh`, `stage4/run_eval_sealed.sh`
- Tuning evaluation: `log/stage4_tuning/{combined,policy,recovery}/`, summary `log/stage4_tuning/report/`
- Sealed evaluation: `log/stage4_sealed/combined/`, summary `log/stage4_sealed/report/`
- Logs: `stage4/eval_tuning.log`, `stage4/eval_sealed.log`

## 7. Constraint compliance

- Original collection files were not modified or deleted; the V8 checkpoint was not overwritten.
- The collector was not modified, no unrelated refactoring was performed, and no Stage 5 Racing data collection was conducted.
- sealed_test is used only for final candidate acceptance; tuning is used only for candidate selection; training data are isolated by parent-race group.
- The model was not selected on offline accuracy/loss alone; the final choice is based on real closed-loop finish rate, recovery rate, recovery duration, and place.
