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

The 34 Stage 4 NPZ recordings are **not included** in the branch or the main 19-run Drive archive. The exact data split can be read from the published checkpoint. Independent verification of the original race grouping requires the missing collection manifests. A new capture session produces a different experiment.

| Split | Recorded episodes | Pairs before oversampling |
| --- | ---: | ---: |
| Train | 22 | 1,947 |
| Validation | 8 | 458 |
| Test | 4 | 315 |

With access to the original runs, place them under `SupervisedLearning/demonstrations/` using the relative paths printed by `--list-runs`. From `Project2/post_training` run the following command.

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

- The [original report](SupervisedLearning/stage4/FINAL_REPORT.md) and [comparability audit](SupervisedLearning/stage4/COMPARABILITY_AUDIT.md) preserve the team's findings. Their delivery lists refer to the authors' working directories. Only the Combined candidate was published with the source branch. The training run logs, other candidate weights, sealed and tuning scripts and cases, historical 20-start manifest and per-race logs are absent. The supplied scripts support new trials. They cannot independently reconstruct those historical results from this checkout alone.
- The original report records 20/20 finishes for each controller and median times of 235.5 s for V8 and 158.1 s for Combined on its own harness. Paired recovery results use only three jointly scorable cases per subset. The extended 7/11 and 10/10 have different denominators. Avoid claims of a change in finishing position.
- Integration changes include a shared V8 path, local imports for the tests, a portable Lua path assertion, relative pilot screenshot references, and the new `stage4.py` helper and replay tests. The archived Combined bytes and both Stage 4 reports are unchanged. No game or emulator save is redistributed here.
