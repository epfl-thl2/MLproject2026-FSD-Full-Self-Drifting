# Errata and Review Notes — Stage 4 Evidence

This document records corrections made while reviewing and translating the Stage 4
documents and the evidence boundaries that matter when the material is cited.
The original Chinese documents are retained unchanged under `docs/zh-CN/`.
The English versions under `docs/en/` carry the corrections below and are the
primary documents for external review. Raw logs, JSON/JSONL records, data files,
and model weights were not modified.

## E1. Policy-only tuning perturbed finishes: `6/8` → `3/4`

- **Original text:** `docs/zh-CN/FINAL_REPORT.md` (Section 4, table row Policy-only;
  also echoed as "0.75" in Section 5 item 5) records perturbed finishes as
  `6/8 (0.75)`.
- **Corrected value:** `3/4 (0.75)`.
- **Evidence:**
  - `evaluation/stage4_logs/stage4_tuning/policy/` contains four executed
    perturbation directories and one normal directory: `tune_left_a_24_f3600`
    (finished; recovery `failed`), `tune_left_only_30_f9000` (not finished;
    `end_reason=error`), `tune_release_18_f1200` (finished; recovery `success`,
    71 frames), `tune_right_a_24_f6600` (finished; recovery `failed`), and the
    single normal run (finished).
  - `evaluation/scripts/eval_tuning.log` records the stopping event:
    `Evaluation stopped: Timed out waiting for fixed-frame input to finish: target=5812, actual=5810`
    at the policy batch, followed by `=== END policy rc=1`.
  - The other two tuning cases (`tune_release_45_f15000` and
    `tune_right_only_30_f12600`) were never executed in that batch and are not
    counted as finishes or failures. Recovery scoreability remains **1/3**, because
    the aborted case is not scoreable; the single success took 71 frames.
- **Why it happened:** the `6/8` figure cannot arise from the six tuning cases;
  it duplicates numerator and denominator of `3/4 = 0.75`. The raw per-case records
  and log were used to correct the English translation; the Chinese original is
  left as-is with this erratum.

## E2. Sealed_test case name typo: `tune_left_a_18_f2100` → `test_left_a_18_f2100`

- **Original text:** `docs/zh-CN/FINAL_REPORT.md` Section 4, sealed bullet, lists
  `tune_left_a_18_f2100` 185 frames.
- **Corrected value:** `test_left_a_18_f2100` 185 frames.
- **Evidence:** `evaluation/stage4_logs/stage4_sealed/combined/` contains
  `test_left_a_18_f2100` with recovery `success` and 185 frames; no
  `tune_left_a_18_f2100` exists in `data/cases/stage4_sealed_cases.json`
  or in the sealed run directory. The other two sealed success cases are
  `test_left_only_45_f11400` (62 frames) and `test_right_a_18_f5400` (113 frames).
  The aggregate report `evaluation/stage4_logs/stage4_sealed/report/baseline_report.json`
  gives median 113 and `p90_frames` 185.0.

## E3. Sampling-ratio arithmetic in PLAN.md: recovery train pairs 747 → 767

- **Original text:** `docs/zh-CN/PLAN.md` Section 3 states the train pair mix
  after the repeat is about `1184:747:588`.
- **Checked value:** from `data/split_manifest.json`, train pairs by source are
  original demonstration 592, controlled recovery 767, policy correction 588
  (total 1,947). With the documented repeat of the original demonstration
  (592 → 1184), the mix is **1184:767:588**. The English translation preserves the
  original statement and adds a clearly marked audit note pointing here.

## E4. Extended Recovery denominators are not equal

`COMPARABILITY_AUDIT.md` reports baseline 7/11 and Combined 10/10 on the same
12 `training_candidate` cases. The scoreable denominators differ (11 vs 10):

- Baseline is scoreable on 11 of the 12 cases; `train_right_a_30_f10800` is not
  scoreable for baseline. Baseline succeeds on `train_left_a_30_f9600`.
- Combined is scoreable on 10 of the 12 cases; `train_left_a_30_f9600` finished
  without a scoreable recovery and `train_right_a_30_f10800` ended with
  `end_reason=error`. Combined succeeds on all 10.
- On the 10 cases scoreable for both, baseline is 6/10 and Combined is 10/10.
- Therefore `7/11` and `10/10` must not be described as a paired comparison;
  the common scoreable subset and its denominator must be stated alongside them.

## E5. Interpretation limits that must be preserved

- The withdrawn comparison (baseline full 24-case 50% vs candidate tuning/sealed
  100%) must not be reinstated; the case sets and scoreable denominators differ.
- The 20-start unperturbed regression uses the same manifest as the historical
  baseline, but only 20 starts with one run per start; it is separate from the
  deployed system's Table III and timings must not be pooled across harnesses.
- The displayed place remains 8 on all 20 starts and on the sealed normal run;
  the time improvement is not a place improvement.
- The 12 `training_candidate` cases were unused during tuning, but the Stage 4
  evaluation set is still finite (3 paired tuning, 3 paired sealed, 12 extended,
  20 normal starts). No stronger claim is justified.
- Stage 4 Combined is an independent post-training experiment; the deployed
  main system uses frozen V8 plus the recovery head, not Combined.

## E6. Historical initial-state hash discrepancy (outside Stage 4)

The paper appendix cites `mgba_start.state` with SHA-256 prefix
`a1d532bb...9ec5db`. That file/hash was not found anywhere in the preserved
workspace or Drive input archive. The states actually used by Stage 4 are:

| File | SHA-256 | Use |
|---|---|---|
| `checkpoints/mgba_start.ss0` | `06a39f5c736902ea06db5f2939573d1539d38e0cb32e36a3da4453389e0eeeef` | default perturbation start state (`manifest.json` in Stage 4 runs) |
| `checkpoints/mgba_start.state` | `8ebd91a026650a375cc3270957315370954ad09f9c3e9a04957f83745c83b836` | base state for the 20 controlled derivative starts |
| `checkpoints/mgba_countdown_native_v2.state` | `19abd3006b07af26982c5516f9970387356a8a4edc9576ea57d810d8ffef0b5d` | listed for training-recording state paths in `split_manifest.json` |
| `checkpoints/eval_states/start_delay_*.state` (20 files) | per-file SHA-256 in `data/eval_states_manifest.json` | 20 controlled normal-start conditions |

This does not affect the recomputation of Stage 4 numbers, but the exact
historical paper-level start state behind `a1d532bb...` still needs to be supplied
or the hash reference corrected. See `Stage4_Reproduction_Assets/README.md`.

## E7. First expanded normal-start batch failed before evaluation

`evaluation/scripts/eval_expanded.log` shows that the initial 20-start batch in
`log/stage4_regression/normal/` ended with `rc=1` because the Lua bridge did not
reconnect (`Bridge reconnection failed after 3 attempts ... [Errno 32] Broken pipe`).
The only file preserved there is the aborted attempt's `manifest.json`. The
successful 20-start records are under `evaluation/stage4_logs/stage4_regression/normal_seg_0..3/`,
produced by `run_eval_normal_segments.sh` after reloading the Lua script; all 20
starts are present and are the source of the 20/20 and 158.1 s figures.

## E8. Source-version difference between working tree and submission copy

The Stage 4 experiments were run from the `human-training-tools` working tree
at head `fc0455c4ef41654faaac3c5f6300a82ab413f2d5` (with the `post-train` branch
at `a8a6b9a1a1b2cffd83550d3870b7801361daf1c9`). The submission's
`Project2/post_training/SupervisedLearning/src/` copy is a later/parallel copy
and differs in some modules (`src/baseline_eval.py`, `src/common.py`,
`src/eval_states.py`, `src/trainer.py`, `src/stage3.py`, `src/stage2_manifest.py`,
`ReinforceLearning/src/observation.py`, `automatic.py`; `src/policy_selector.py`
is absent there). The reproduction source snapshot in
`Stage4_Reproduction_Assets.zip` is the working-tree snapshot associated with
the recorded runs; this difference is documented in the asset README.
