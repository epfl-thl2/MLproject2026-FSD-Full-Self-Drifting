# Appendix Claims → Raw Evidence Crosswalk

Source paper text: `Project2/Report/Write_Course/main.tex` (Appendix: "Team
post-training exploration (Stage 4 Combined)") and `Report/Write_IEEE/main.tex`
(Appendix, same paragraph). This file maps every quantitative claim in that
paragraph to the raw evidence in this package. No claim is taken from the
summary report alone.

| # | Paper claim | Raw evidence in this package | Recomputed value / status |
|---|---|---|---|
| 1 | 2,720 mixed standard/recovery/correction pairs, 34 episodes | `data/split_manifest.json` (`episodes` list, `splits`) | 34 episodes; sum of pairs = 2,720 (592+1,225+903); PASS |
| 2 | Parent-race split 1,947 / 458 / 315 | `data/split_manifest.json`; `data/{train,val,test}_run_ids.txt` | 22 episodes/1,947; 8/458; 4/315; parent groups disjoint; run-id files match manifest; PASS |
| 3 | LR 2×10⁻⁴ | `training/reports/train_20261207_040900.json` (`training.learning_rate`), `training/logs/combined_lr2e4_e6.log` | 0.0002; PASS |
| 4 | Best epoch 3 | `training/reports/train_20261207_040900.json` (`best.epoch`); `training/logs/combined_lr2e4_e6.log`; `SOURCE_AND_WEIGHT_INDEX.json` | 3; PASS |
| 5 | `bc_stage4_combined.pt`, SHA-256 prefix `20fd665a` | `SOURCE_AND_WEIGHT_INDEX.json`; full hash in `docs/en/TRAINING_RESULTS.md`; checkpoint delivered in submission checkout (not duplicated) | `20fd665a...` matches recorded hash; model file is outside this zip; PASS on recorded hash/index |
| 6 | Both base BC and Combined completed 20/20 starts | `evaluation/stage4_logs/stage4_regression/normal_seg_0..3/*/summary.json` (Combined); `evaluation/baseline_logs/stage1_4_A_normal_fair_normal_start_delay_*/baseline_report.json` (baseline) | 20/20 both; PASS |
| 7 | Median times 235.5 s (base) vs 158.1 s (Combined) | same 20-start records as #6 | baseline median 235.5 s; Combined median 158.1 s; PASS |
| 8 | Strict paired tuning 1/3 → 3/3 | `evaluation/baseline_logs/stage1_4_C_perturbed_full_tune_*/baseline_report.json`; `evaluation/stage4_logs/stage4_tuning/combined/*/summary.json`; `data/cases/stage4_tuning_cases.json` | common scoreable cases = 3 (`tune_left_a_24_f3600`, `tune_release_18_f1200`, `tune_right_a_24_f6600`); baseline 1/3; Combined 3/3; PASS |
| 9 | Strict paired sealed 0/3 → 3/3 | `evaluation/baseline_logs/stage1_4_C_perturbed_full_test_*/baseline_report.json`; `evaluation/stage4_logs/stage4_sealed/combined/*/summary.json`; `data/cases/stage4_sealed_cases.json` | common scoreable cases = 3 (`test_left_a_18_f2100`, `test_left_only_45_f11400`, `test_right_a_18_f5400`); baseline 0/3; Combined 3/3; PASS |
| 10 | Extended 7/11 vs 10/10 with unequal denominators | `evaluation/baseline_logs/stage1_4_C_perturbed_full_train_*/baseline_report.json` (12 cases); `evaluation/stage4_logs/stage4_regression/training/*/summary.json` (12 cases); `data/cases/stage4_train_cases.json` | baseline 7/11 scoreable; Combined 10/10 scoreable; denominators differ (11 vs 10); on common 10 cases baseline 6/10 vs Combined 10/10; PASS with explicit denominator note |
| 11 | Separate experiment on `post-train` (`a8a6b9a`) | `SOURCE_AND_WEIGHT_INDEX.json` (provenance, git branches/commits); `training/reports/*`; `evaluation/` logs | Raw files produced in `human-training-tools` working tree with tracked files introduced on `post-train` commits `0e96bf8` / `a8a6b9a`; PASS with provenance caveats (untracked logs/data) |
| 12 | Main system uses frozen base BC + modular recovery head, not Combined; timings not pooled | Not a numeric claim; documented in `FINAL_REPORT.md`, `COMPARABILITY_AUDIT.md`, and `ERRATA_AND_REVIEW_NOTES.md` | Preserved in translation; no merged comparison added |

Additional supporting results (not all repeated in the paper appendix, but
present in the Stage 4 report and raw evidence):

| Result | Raw evidence | Recomputed |
|---|---|---|
| Tuning Combined pert finishes 6/6, recovery 3/3, median 164 frames | `evaluation/stage4_logs/stage4_tuning/combined/` | PASS |
| Tuning Recovery-only (2/4, 68 frames), normal 1/1, pert 6/6 | `evaluation/stage4_logs/stage4_tuning/recovery/` | PASS |
| Tuning Policy-only corrected 3/4 finishes (0.75), recovery 1/3, median 71; 2 cases never run after timeout | `evaluation/stage4_logs/stage4_tuning/policy/`, `evaluation/scripts/eval_tuning.log` | PASS (see `ERRATA_AND_REVIEW_NOTES.md` E1) |
| Sealed normal 1/1; pert 6/6; recovery 3/3, frames 185/62/113, median 113 | `evaluation/stage4_logs/stage4_sealed/combined/` | PASS |
| Baseline full perturbed set: 24/24 finishes, 10/20 scoreable (50%), median 146.5 frames | `evaluation/baseline_logs/stage1_4_C_perturbed_full_report/baseline_report.json` and 24 per-case records | PASS |
| 19/20 starts Combined faster; mean time ratio 0.685; displayed place 8 for all | 20-start normal records in #6 | PASS |
| Offline: Recovery-only epoch 2, val 0.575/test 0.629; Policy-only epoch 3, 0.580/0.631; Combined epoch 3, 0.600/0.668 | `training/reports/*.json`, `training/logs/*.log` | PASS (rounded as reported) |

Every listed numeric check is executed by `tools/verify_stage4_metrics.py`
(171 checks, all passing on this package).
