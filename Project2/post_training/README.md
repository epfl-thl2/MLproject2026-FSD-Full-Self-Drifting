# Stage 4 Combined (Appendix B)

This directory preserves the separate supervised fine-tuning experiment from [post-train @ a8a6b9a](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/a8a6b9a1a1b2cffd83550d3870b7801361daf1c9). Combined updates the V8 convolutional trunk and classifier using recorded human corrections. The deployed [main system](../README.md) keeps V8 frozen and uses a separate recovery head. Its driving, camera and audio defaults are unchanged. Keep the Stage 4 timings separate from Table III because the starting states, evaluator and trial budgets differ.

## Check the published model

Use Python 3.11 and the [submission dependencies](../requirements.txt). Start in the repository root with that environment active. Run the experiment in a separate Python process because both projects have a package called `src`.

```powershell
cd Project2/post_training
python SupervisedLearning/stage4.py
python SupervisedLearning/stage4.py --list-runs
```

The first command checks the SHA-256 of the [original V8](../SupervisedLearning/checkpoints/bc_model_v8.pt) and [Combined](SupervisedLearning/checkpoints/bc_stage4_combined.pt), loads each CNN on CPU and checks finite predictions for the three button masks on a synthetic frame. It reads the stored best epoch (3), validation macro recall (0.6005 rounded) and split metadata. The second command prints the run IDs and expected paths. Neither command executes a race or recomputes training metrics.

For the isolated unit tests, stay in `Project2/post_training`. The optional [Lupa](https://pypi.org/project/lupa/) dependency enables five Lua tests. The replay test fits a tiny synthetic dataset in a temporary directory and checks that the convolutional weights change.

```powershell
python -m pip install lupa==2.8
python -m unittest discover -s tests -p "test_*.py"
```

## Refit with the original recordings

The 34 Stage 4 NPZ recordings are **not unpacked** in the branch or the main 19-run Drive archive; they are preserved inside [Stage4_Reproduction_Assets.zip](SupervisedLearning/stage4/Stage4_Reproduction_Assets.zip) together with the split manifests and additional Stage 4 assets. The exact data split can also be read from the published checkpoint. Independent verification of the original race grouping requires the preserved collection manifests. A new capture session produces a different experiment.

| Split | Recorded episodes | Pairs before oversampling |
| --- | ---: | ---: |
| Train | 22 | 1,947 |
| Validation | 8 | 458 |
| Test | 4 | 315 |

Extract the archive and place the 34 original runs under `SupervisedLearning/demonstrations/` using the relative paths printed by `--list-runs`. From `Project2/post_training` run the following command.

```powershell
python SupervisedLearning/stage4.py --retrain
```

This submission helper reads the archived run IDs, checks masks and filtered pair counts, and calls the [branch trainer](SupervisedLearning/src/trainer.py) with explicit whole-run splits. It initializes from V8, trains all layers on CPU for six epochs with Adam, batch size 64, learning rate 0.0002, weight decay 0.0001, dropout 0.05 and seed 2026. The original `--correction-repeat 2` rule matches the `collect_` run in this split. The helper saves new weights to `SupervisedLearning/artifacts/bc_stage4_replay.pt` and writes metrics under `SupervisedLearning/log/`. It stops if recordings are missing or a previous replay exists. Only use trusted checkpoints.

## Run a new emulator trial

Use the [evaluation guide](SupervisedLearning/EVALUATION.md) with a compatible game, mGBA and your own Peach Circuit start state. Keep one client active. From `Project2/post_training` run one command per session, replacing `START.state` with the same local state path for both. Load the newly generated Lua script when prompted. The branch documents separate macOS state-loading steps.

```powershell
cd SupervisedLearning
python baseline_eval.py --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt --state START.state
python baseline_eval.py --checkpoint checkpoints/bc_stage4_combined.pt --state START.state
```

For new data, see the [collection guide](docs/COLLECTION.md) and [Stage 3 procedures](SupervisedLearning/stage3/README.md). The bundled pilot plan and Stage 1.4 cases are examples and do not reconstruct the historical Stage 4 evaluation sets.

## Evidence and limits

- The original [report](SupervisedLearning/stage4/FINAL_REPORT.md) and [comparability audit](SupervisedLearning/stage4/COMPARABILITY_AUDIT.md) preserve the team's findings in their original Chinese text. Reviewed English translations and review notes are in [docs/en](SupervisedLearning/stage4/docs/en/). Their delivery lists refer to the authors' working directories. The working tree publishes only the Combined checkpoint; the Recovery-only and Policy-only checkpoints, training logs, sealed and tuning scripts and cases, historical 20-start manifest and per-race logs are preserved in the supplementary archives. The supplied scripts support new trials; closed-loop reruns require mGBA and a legally obtained game ROM.
- The original report records 20/20 finishes for each controller and median times of 235.5 s for V8 and 158.1 s for Combined on its own harness. Paired recovery results use only three jointly scorable cases per subset. The extended 7/11 and 10/10 have different denominators. Avoid claims of a change in finishing position.
- Integration changes include a shared V8 path, local imports for the tests, a portable Lua path assertion, relative pilot screenshot references, and the new `stage4.py` helper and replay tests. The archived Combined bytes and both original Stage 4 reports are unchanged. The supplementary archives include Stage 4 start states but no game ROM, battery save or emulator binary.

## Supplementary Stage 4 evidence and reproduction assets

Two supplementary archives accompany this checkout in `SupervisedLearning/stage4/`. They preserve the raw records and optional assets for the separate Stage 4 Combined experiment on the `post-train` branch. They are *not* part of the deployed system (the deployment keeps V8 frozen and uses the separate recovery head).

| Archive | Size (bytes) | SHA-256 |
| --- | ---: | --- |
| [Stage4_Experiment_Evidence.zip](SupervisedLearning/stage4/Stage4_Experiment_Evidence.zip) | 7,229,462 | `3da44c262ef604651206174a6251bb15f69425441007a605bc5a5f16b4bde7f0` |
| [Stage4_Reproduction_Assets.zip](SupervisedLearning/stage4/Stage4_Reproduction_Assets.zip) | 44,298,175 | `0531cceddfc4811ee1ca64e9670b6f9814a38e02089d8d7a5d653ea583d6db49` |

The reviewed English documents are in [SupervisedLearning/stage4/docs/en/](SupervisedLearning/stage4/docs/en/): [PLAN.md](SupervisedLearning/stage4/docs/en/PLAN.md), [TRAINING_RESULTS.md](SupervisedLearning/stage4/docs/en/TRAINING_RESULTS.md), [FINAL_REPORT.md](SupervisedLearning/stage4/docs/en/FINAL_REPORT.md), [COMPARABILITY_AUDIT.md](SupervisedLearning/stage4/docs/en/COMPARABILITY_AUDIT.md), [APPENDIX_RESULTS_TO_EVIDENCE.md](SupervisedLearning/stage4/docs/en/APPENDIX_RESULTS_TO_EVIDENCE.md), [REPRODUCTION_COMMANDS.md](SupervisedLearning/stage4/docs/en/REPRODUCTION_COMMANDS.md), the package overviews [README.md](SupervisedLearning/stage4/docs/en/README.md) and [REPRODUCTION_ASSETS_README.md](SupervisedLearning/stage4/docs/en/REPRODUCTION_ASSETS_README.md), and [ERRATA_AND_REVIEW_NOTES.md](SupervisedLearning/stage4/docs/en/ERRATA_AND_REVIEW_NOTES.md). Package-relative paths such as `data/...`, `training/...` and `evaluation/...` refer to the extracted `Stage4_Experiment_Evidence.zip` root.

### Verify and inspect

From `Project2/post_training` on macOS or Linux:

```bash
shasum -a 256 SupervisedLearning/stage4/Stage4_Experiment_Evidence.zip
shasum -a 256 SupervisedLearning/stage4/Stage4_Reproduction_Assets.zip
unzip -q SupervisedLearning/stage4/Stage4_Experiment_Evidence.zip -d /tmp/stage4_evidence
python3 /tmp/stage4_evidence/Stage4_Experiment_Evidence/tools/verify_stage4_metrics.py
# expected: 171/171 checks passed; 0 failed
```

On Windows PowerShell, use `Get-FileHash ... -Algorithm SHA256`, `Expand-Archive`, and `python` with the same extracted script path.

- Read [docs/en/README.md](SupervisedLearning/stage4/docs/en/README.md) (the `Stage4_Experiment_Evidence/README.md` package overview) for the package map, provenance and path crosswalk to the original working tree.
- Read [ERRATA_AND_REVIEW_NOTES.md](SupervisedLearning/stage4/docs/en/ERRATA_AND_REVIEW_NOTES.md) before citing the experiments. In particular: the Policy-only tuning perturbed-finish count is corrected from `6/8` to **`3/4 (0.75)`** (four executed attempts, one timeout abort, two never run; scoreable recovery 1/3), the sealed case typo `tune_left_a_18_f2100` is corrected to **`test_left_a_18_f2100`**, and the PLAN sampling ratio is corrected to `1184:767:588`.
- The extended recovery figures `7/11` (baseline) vs `10/10` (Combined) have unequal scoreable denominators (11 vs 10); on the 10 commonly scoreable cases the figures are 6/10 vs 10/10. Do not describe them as paired.
- Keep Stage 4 Combined results and timings separate from the deployed system's Table III. The displayed place remains 8 on all 20 unperturbed starts; this is not a place improvement.

### Optional re-evaluation or retraining

`Stage4_Experiment_Evidence.zip` contains frozen JSON/JSONL records, split manifests, cases, training logs/reports, evaluation sources/commands and the metrics checker. `Stage4_Reproduction_Assets.zip` contains the 34 NPZ recordings, the Recovery-only and Policy-only checkpoints, Stage 4 start states and the training/evaluation source snapshot.

- `bc_model_v8.pt` and `bc_stage4_combined.pt` are **not duplicated** in the archives. Obtain them from this checkout at `../SupervisedLearning/checkpoints/bc_model_v8.pt` (SHA-256 `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d`) and `SupervisedLearning/checkpoints/bc_stage4_combined.pt` (SHA-256 `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2`).
- To re-evaluate, extract `Stage4_Reproduction_Assets.zip` and follow [REPRODUCTION_ASSETS_README.md](SupervisedLearning/stage4/docs/en/REPRODUCTION_ASSETS_README.md); it includes a path-relocation helper for the preserved state manifests and links to the recorded evaluation commands. mGBA 0.10.5 with Lua scripting, a legally obtained game ROM/save and the supplied start states are required.
- To retrain Combined from V8, place the 34 recordings from the assets archive under `SupervisedLearning/demonstrations/` at the relative paths printed by `python SupervisedLearning/stage4.py --list-runs`, then run `python SupervisedLearning/stage4.py --retrain` from this directory.
- Game ROMs, battery saves and emulator binaries are not redistributed. Only use checkpoints and data from trusted sources.
