# Stage 4 Experiment Evidence

Frozen experimental evidence for the **Stage 4 Combined independent
post-training experiment** of the Mario Kart supervised controller. This
package is prepared for team members and reviewers checking the "Team
post-training exploration (Stage 4 Combined)" paragraph in the report
appendix.

- **Final deployed system:** frozen V8 behaviour cloning + geometric PD +
  separate Recovery Head (`state_head_v2.pt`). Stage 4 Combined is **not** part
  of the deployed system.
- **Stage 4 Combined:** an independent supervised fine-tuning experiment on
  the `post-train` research branch. Its starting-state harness, evaluator
  protocol, and trial budgets differ from the deployed system's Table III;
  results and timings between the two must not be pooled.
- **Evidence capture base:** working tree `MLproject2026-FSD-Full-Self-Drifting`
  on branch `human-training-tools` at `fc0455c4ef41654faaac3c5f6300a82ab413f2d5`
  (`post-train` branch at `a8a6b9a1a1b2cffd83550d3870b7801361daf1c9`);
  submission checkout `fsd-submission` at `a3d0ec6a13c9c0041744f4a76e64b904630fc0c1`.
- **Date compiled:** 2026-12-16.

## Directory structure

```
Stage4_Experiment_Evidence/
├── README.md
├── ERRATA_AND_REVIEW_NOTES.md          # corrections and review limitations
├── manifest.json                       # path -> size, SHA-256 for every file
├── SOURCE_AND_WEIGHT_INDEX.json        # repository/commit provenance, source and weight hashes
├── docs/
│   ├── en/                             # primary English documents (complete translations)
│   │   ├── PLAN.md
│   │   ├── TRAINING_RESULTS.md
│   │   ├── FINAL_REPORT.md
│   │   ├── COMPARABILITY_AUDIT.md
│   │   ├── APPENDIX_RESULTS_TO_EVIDENCE.md
│   │   └── REPRODUCTION_COMMANDS.md
│   └── zh-CN/                          # unmodified original Chinese documents
│       ├── PLAN.md
│       ├── TRAINING_RESULTS.md
│       ├── FINAL_REPORT.md
│       └── COMPARABILITY_AUDIT.md
├── data/
│   ├── split_manifest.json             # 34 episodes, 2,720 pairs, atomic parent-race groups
│   ├── train_run_ids.txt  (22)
│   ├── val_run_ids.txt    (8)
│   ├── test_run_ids.txt   (4)
│   ├── eval_states_manifest.json       # 20 controlled normal-start conditions (hashes included)
│   └── cases/
│       ├── stage4_tuning_cases.json
│       ├── stage4_sealed_cases.json
│       ├── stage4_train_cases.json
│       ├── stage4_full_cases.json
│       └── normal_seg_0.json ... normal_seg_3.json
├── training/
│   ├── logs/
│   │   ├── combined_lr2e4_e6.log
│   │   ├── recovery_lr2e4_e6.log
│   │   └── policy_lr2e4_e6.log
│   └── reports/
│       ├── train_20261207_040900.json  # Combined (best epoch 3)
│       ├── train_20261207_040751.json  # Recovery-only (best epoch 2)
│       └── train_20261207_040827.json  # Policy-only (best epoch 3)
├── evaluation/
│   ├── scripts/                        # exact original run_eval_*.sh + full stdout logs
│   │   ├── run_eval_tuning.sh, eval_tuning.log
│   │   ├── run_eval_sealed.sh, eval_sealed.log
│   │   ├── run_eval_expanded.sh, eval_expanded.log
│   │   └── run_eval_normal_segments.sh, eval_normal_segments.log
│   ├── stage4_logs/                    # JSON/JSONL/MD records; screenshots omitted
│   │   ├── stage4_tuning/{combined,recovery,policy}/... + report/
│   │   ├── stage4_sealed/combined/... + report/
│   │   └── stage4_regression/{training,normal_seg_0..3}/... + report/ + aborted normal/manifest.json
│   └── baseline_logs/                  # corresponding historical Stage 1.4 baseline records
│       ├── stage1_4_C_perturbed_full_report/   # 24-case aggregate: 10/20=50%
│       ├── stage1_4_C_perturbed_full_{train,tune,test}_*/   # 24 per-case records
│       ├── stage1_4_A_normal_fair_report/      # 20-start aggregate: median 235.5 s
│       └── stage1_4_A_normal_fair_normal_start_delay_*/    # 20 per-start records
└── tools/
    └── verify_stage4_metrics.py         # offline metric recomputation (171 checks)
```

Each per-race directory normally holds `summary.json`, `events.jsonl`,
`manifest.json`, `baseline_report.json` and `baseline_report.md`. Bitmap
screenshots from the original `log/` directories are omitted from this
delivery because all numeric claims are recomputed from the JSON/JSONL records
and the screenshots are large; the original working directory remains the
source of the raw screenshots.

## Path mapping back to the original working tree

Package paths are relative reorganizations of `MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/`:

| Package path | Original working-tree path |
|---|---|
| `data/split_manifest.json`, `data/*_run_ids.txt` | `stage4/split_manifest.json`, `stage4/*_run_ids.txt` |
| `data/cases/*.json` | `stage4/cases/*.json` |
| `data/eval_states_manifest.json` | `log/baseline/eval_states_manifest.json` |
| `training/logs/*.log` | `stage4/train_logs/*.log` |
| `training/reports/train_20261207_*.json` | `log/train_20261207_*.json` |
| `evaluation/scripts/run_eval_*.sh` | `stage4/run_eval_*.sh` |
| `evaluation/scripts/eval_*.log` | `stage4/eval_*.log` |
| `evaluation/stage4_logs/stage4_*/...` | `log/stage4_*/...` |
| `evaluation/baseline_logs/stage1_4_*/...` | `log/baseline/stage1_4_*/...` |

`SOURCE_AND_WEIGHT_INDEX.json` records the original path, commit provenance
and tracking status for every material category (tracked at `0e96bf8`/`fc0455c`/
`a8a6b9a`, untracked working-tree documents, or gitignored experiment outputs).
No original file was altered.

## Integrity check

`manifest.json` lists every file with `path` (relative to this directory), `size`
and `sha256`. To verify after extraction:

```python
import hashlib, json
from pathlib import Path
root = Path("Stage4_Experiment_Evidence")  # adjust to extracted directory
m = json.loads((root / "manifest.json").read_text())
bad = []
for item in m["files"]:
    p = root / item["path"]
    if not p.is_file() or p.stat().st_size != item["size"] or \
       hashlib.sha256(p.read_bytes()).hexdigest() != item["sha256"]:
        bad.append(item["path"])
print(m["file_count"], "files;", "bad:", bad)
```

The package zip itself is hashed externally in the delivery report.

## Checking the reported results (three levels)

### 1. Recompute the paper-appendix metrics from the frozen evidence

No model, GPU or emulator is needed:

```bash
python3 tools/verify_stage4_metrics.py
# -> 171/171 checks passed; 0 failed
python3 tools/verify_stage4_metrics.py --json-out verification_report.json
```

This checks:

- split: 34 episodes, 2,720 pairs, 1,947/458/315, disjoint parent-race groups,
  run-id files, per-source pair counts (592/767/588 train);
- training reports/logs: best epochs, validation/test macro-recall (rounded),
  315 test samples, split counts, all recorded training hyperparameters;
- checkpoint SHA-256 values recorded in `SOURCE_AND_WEIGHT_INDEX.json`;
- baseline perturbed aggregate 24 attempts / 24 finishes / 20 scoreable / 10
  successes / median 146.5 frames, and baseline normal 20/20 with median 235.5 s;
- tuning Combined 6/6, 3/3, 164 frames; Recovery-only 2/4, 68 frames; Policy-only
  corrected 3/4 (0.75), 1/3, 71 frames, including missing unexecuted cases and
  the logged timeout/`rc=1`;
- strict paired tuning (3 cases: baseline 1/3 vs Combined 3/3) and sealed
  (3 cases: baseline 0/3 vs Combined 3/3);
- sealed Combined 6/6, 3/3, frames 185/62/113, median 113, p90 185;
- extended 12-case regression: baseline 7/11 vs Combined 10/10, frames median
  89, explicit unequal denominators (common 10 cases: baseline 6/10 vs Combined
  10/10);
- 20 controlled normal starts: 20/20 both, medians 158.1 s vs 235.5 s, 19/20
  Combined faster, mean paired time ratio 0.685, displayed place 8 for all.

See `docs/en/APPENDIX_RESULTS_TO_EVIDENCE.md` for the paper claim crosswalk and
`ERRATA_AND_REVIEW_NOTES.md` for corrections and limitations.

### 2. Re-evaluate with existing weights

This needs `Stage4_Reproduction_Assets.zip` plus the existing V8/Combined
weights, mGBA and the game ROM. The original evaluation commands are preserved
in `evaluation/scripts/run_eval_*.sh` and documented in
`docs/en/REPRODUCTION_COMMANDS.md`. The preserved manifests contain absolute
paths from the authors' workstation; use the relocation helper in the assets
package to generate a local copy with verified state hashes.

### 3. Retrain or fine-tune

The full training configuration is recorded in the three report JSONs and in
the Combined checkpoint metadata. `Stage4_Reproduction_Assets.zip` supplies the
34 recordings, Recovery-only/Policy-only weights, start states and the
working-tree training/evaluation source snapshot. The submission's
`post_training/SupervisedLearning/stage4.py --retrain` replays the Combined
configuration from checkpoint metadata once the 34 recordings are placed at the
paths printed by `stage4.py --list-runs`. No retraining was performed for this
delivery.

## Known corrections and limitations

Read `ERRATA_AND_REVIEW_NOTES.md` before citing. Key points:

- Policy-only tuning perturbed finishes: original `6/8 (0.75)` → corrected
  **`3/4 (0.75)`**; the batch stopped on a fixed-frame input timeout after 4 of
  6 perturbation cases and the last 2 were never executed; scoreable recovery
  remains 1/3.
- Sealed success case typo: `tune_left_a_18_f2100` → **`test_left_a_18_f2100`**
  (185 frames).
- PLAN sampling ratio `1184:747:588` → verified split-manifest value
  `1184:767:588` (recovery train pairs 767); see erratum.
- Extended Recovery denominators differ (11 vs 10; see erratum). Do not
  present 7/11 vs 10/10 as paired.
- Do not restore the withdrawn "50% → 100%" comparison; no place improvement
  (all displayed place 8); do not pool Stage 4 timings with the deployed
  system's Table III.
- The 20-start unperturbed rerun succeeded in four segments after the first
  batch failed during Lua bridge reconnection; the successful records are
  `normal_seg_0..3`.
- `mgba_start.state` SHA `a1d532bb...` cited elsewhere in the report was not
  found; all Stage 4 states that were found are listed in the assets README and
  their hashes are verified.
- Original shell-level training invocation was not logged; the equivalent
  command reconstruction and the exact recorded parameters are documented in
  `docs/en/REPRODUCTION_COMMANDS.md`.

## Resources that must be obtained elsewhere

- **Weights (deliberately not duplicated here):**
  - `bc_model_v8.pt`, 6,597,850 bytes, SHA-256
    `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d`:
    in `fsd-submission/Project2/SupervisedLearning/checkpoints/bc_model_v8.pt`
    and in the Google Drive inputs archive (`SupervisedLearning/checkpoints/bc_model_v8.pt`).
  - `bc_stage4_combined.pt`, 6,606,309 bytes, SHA-256
    `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2`:
    in `fsd-submission/Project2/post_training/SupervisedLearning/checkpoints/bc_stage4_combined.pt`.
  - Recovery-only and Policy-only weights are in `Stage4_Reproduction_Assets.zip`.
- **Not redistributed:** game ROM, battery save, mGBA executable, Python virtual
  environment, and original bitmap screenshots. The user must supply a legal
  ROM/mGBA installation; mGBA 0.10.5 with Lua scripting was used originally.
- **Historical `mgba_start.state` `a1d532bb...`:** absent from workspace and
  archive; see `ERRATA_AND_REVIEW_NOTES.md` E6. Stage 4's own start states are
  included in the assets package.

## Validation performed for this delivery

- The metrics script was executed on the unpacked package: **171/171 checks
  passed**.
- All package files are hashed in `manifest.json` and re-verified after
  re-extraction from the ZIP.
- This package was assembled and statically verified; no models were retrained,
  no emulator races were rerun, and no source in the working tree/submission
  was modified.
