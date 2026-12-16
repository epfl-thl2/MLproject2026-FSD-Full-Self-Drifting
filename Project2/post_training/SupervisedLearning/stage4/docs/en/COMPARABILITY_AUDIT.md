# Stage 4 Evaluation Scope Check and Corrections

## 1. Finding: the original FINAL_REPORT.md comparison was not like-for-like

A case-by-case review showed that the baseline and the candidates in `FINAL_REPORT.md` were **not evaluated on the same case sets or with the same denominator**:

| Item | Baseline (historical Stage 1.4 report) | Candidate tuning/sealed reports | Problem |
|---|---|---|---|
| Perturbation case set | 24 cases: 12 training + 6 tuning + 6 sealed | tuning: 6 cases only; sealed: 6 cases only | Different case sets; not directly comparable |
| Recovery denominator | 20 of 24 scoreable (4 not triggered/timeout), 10/20 = 50% | tuning: 3 of 6 scoreable, 3/3 = 100%; sealed: 3 of 6 scoreable, 3/3 = 100% | Denominators differ; 100% vs 50% overstates the difference |
| Unperturbed | 20 controlled starts (`eval_states_manifest.json`) | 1 normal start | Sample sizes completely different |

The original claim "baseline 50% → combined 100%, +50 pp above the release threshold" is **not valid** and is withdrawn here.

## 2. Strict paired comparison (same case, scoreable for both)

| Case set | Paired cases | Baseline | Combined |
|---|---|---|---|
| tuning | 3 | 1/3 (33%) | 3/3 (100%) |
| sealed_test | 3 | 0/3 (0%) | 3/3 (100%) |

Under strict pairing Combined remains clearly better than the baseline, but the sample is very small.

## 3. Expanded independent regression (same 12 `training_candidate` cases as baseline)

Using the exact same 12 training-candidate cases as `baseline stage1_4_C_perturbed_full_*`, the same checkpoint starting point, and the same configuration, Combined was re-run:

| Case set | Baseline | Combined |
|---|---|---|
| training_candidate 12 cases | 7/11 scoreable (63.6%) | **10/10 scoreable (100%)**, median recovery 89 frames |

Combined achieved 100% scoreable recovery on the 12 training-candidate cases that were **unused during tuning**, indicating that the improvement is not a chance result of the small tuning sample.

> **Audit note on denominators:** the two groups' scoreable denominators are different (baseline 11, Combined 10). The baseline is scoreable on `train_left_a_30_f9600` (success) and not on `train_right_a_30_f10800`; Combined is not recovery-scoreable on `train_left_a_30_f9600` and its `train_right_a_30_f10800` ended with an evaluation error. On the 10 cases scoreable for both, baseline is 6/10 and Combined is 10/10. The 7/11 vs 10/10 figures are not a paired comparison and must not be presented as one.

Per-case results (Combined): `train_left_a_06_f0300` 317 frames, `train_left_a_18_f4200` 50 frames, `train_left_only_12_f2400` 195 frames, `train_left_only_24_f7200` 174 frames, `train_release_12_f1500` 52 frames, `train_release_24_f6000` 60 frames, `train_right_a_06_f0900` 95 frames, `train_right_a_18_f5100` 208 frames, `train_right_only_12_f3300` 83 frames, and `train_right_only_24_f8400` 50 frames succeeded; `train_left_a_30_f9600` and `train_right_a_30_f10800` were not scored for recovery.

## 4. Expanded unperturbed regression: completed (20 controlled starts, item-by-item pairing)

After reloading the mGBA Lua script, Combined was re-run on exactly the same 20 controlled starts as baseline A_normal_fair (`log/baseline/eval_states_manifest.json`); it achieved 20/20 official finishes with displayed place 8 for every start. Item-by-item paired results:

| Metric | Baseline | Combined |
|---|---|---|
| Official finishes | 20/20 | 20/20 |
| Median time | 235.5 s | 158.1 s |
| Mean time ratio (Combined/Baseline) | — | 0.685 (31.5% faster) |
| Starts where Combined was faster | — | 19/20 |

This supersedes the earlier conservative statement that "place did not improve and unperturbed non-degradation was only a single-start observation": on the same 20 starts the Combined finish rate does not drop, and its finish time is substantially shorter (19/20 faster). Note that the displayed place remains 8 (in-game `place_display_candidate`), coexisting with the time improvement, possibly because final-place computation is decoupled from time; it is not described as a "place improvement".

## 5. Current conclusions

- After correction, the strict pairing, the independent 12-case recovery regression, and the 20-start unperturbed regression consistently support Combined as the best candidate.
- Recovery: tuning 3/3 vs baseline 1/3; sealed 3/3 vs baseline 0/3; independent training-candidate 10/10 vs baseline 7/11 (unequal scoreable denominators: 10 vs 11).
- Unperturbed: 20/20 finishes, median time 158.1 s vs baseline 235.5 s, faster on 19/20 starts.
- The original report's overstatement came from differing case sets/denominators and has been corrected; the expanded regression does not depend on the small tuning sample.
- These Stage 4 results use a separate harness and must not be pooled or directly merged with the deployed main-system results.
