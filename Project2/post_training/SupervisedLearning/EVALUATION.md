# Baseline evaluation

This tool evaluates the frozen `bc_model_v8.pt` policy. It does not train,
change checkpoint weights, or change the deployed action decoder.

## Outputs

Each run writes an isolated directory containing:

- `manifest.json`: checkpoint/state hashes, action table, frame cadence,
  perturbation definition, and calibration status;
- `events.jsonl`: every model or perturbation control segment and telemetry;
- `summary.json`: crossing, official-finish candidate, raw result and recovery;
- `screenshots/`: periodic and event screenshots;
- `baseline_report.json` and `baseline_report.md`: aggregate metrics.

`lap == 3` is recorded as `lap3_crossing`. It is not treated as an official
result. A later configured `race_state` is recorded separately as an
`official_finish_candidate`. `evaluation_calibration.json` contains the
scope and evidence for rules validated during Stage 1.3.

Game `time` is always retained as `game_time_raw`; the calibrated conversion is
also reported without discarding the source value. A case can override the
calibration profile's conservative `drivable_terrain` list.

## macOS normal run

The mGBA scripting engine resets its TCP connection when a state is loaded
from an active Lua session. The reliable sequence on macOS is therefore:

1. load `checkpoints/mgba_start.ss0` before connecting the bridge;
2. start the evaluator with `--no-reset`;
3. load the generated `tmp/state_reader.lua` with mGBA's **Load Script** button;
4. return focus to the game so frame callbacks run.

```bash
cd Project2/post_training/SupervisedLearning
python baseline_eval.py \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --no-reset \
  --run-id normal_01
```

`--launch-macos --rom /absolute/path/to/rom.gba` starts a fresh mGBA process
with the selected state via mGBA's `-t` option. mGBA 0.10.5 has no documented
command-line option for loading a Lua script, so one **Load Script** action is
still required for each fresh emulator process. Automating that UI would need
macOS Accessibility permission. Pass `--auto-load-lua` to opt into that UI
automation; after the terminal/Python host has been authorized once, the
evaluator performs **Tools > Scripting > Load Script** automatically.
Pass `--auto-load-state --auto-load-lua --no-reset` together to automate both
state restoration and script loading in an existing mGBA instance. This is the
preferred Stage 1.4 workflow because it minimizes and stabilizes pre-race delay.

## Perturbation run

Cases are independent runs. The example cases use exact 6/12/18-frame
durations even though normal decisions are four frames.

```bash
python baseline_eval.py \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --no-reset \
  --cases evaluation_cases.example.json \
  --case-id wrong_left_6 \
  --run-id wrong_left_6_repeat_01
```

Before Stage 1.3, the example cases deliberately leave `drivable_terrain`
unset. The tool still records perturbation start, exact duration, control
return, stability inputs and next-gate events, but does not claim a recovery
success rate.

## Batch run on macOS

After opening the ROM once, the evaluator can run the normal episode and all
configured perturbations in one Python/Lua session. Later episodes restore the
same native state through the bridge, so mGBA and the Scripting window are not
reopened between cases.

```bash
python baseline_eval.py \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --auto-load-lua --no-wait \
  --cases evaluation_cases.example.json \
  --batch-all-cases --batch-repeats 1 \
  --run-id baseline_batch_01
```

For exact perturbations, `control_return.frame` is the Lua release frame and
`control_return.observed_frame` is the next frame observed by Python. This
keeps transport/telemetry latency separate from the injected duration.

Full-race budgets use `--max-game-seconds` and the calibrated in-game timer.
`--max-wall-seconds` is only a safety limit for a paused or unresponsive
emulator. Normal and perturbed full races must use the same values. The legacy
`--max-seconds` option is retained only as a wall-clock compatibility alias.

On mGBA 0.10.5, changing the path passed to `emu:loadStateFile()` can break the
Lua socket. Batch evaluation therefore copies each selected state to one fixed,
ignored `tmp/baseline_runtime.state` and uses the already validated `LOAD`
command. Manifests continue to hash and identify the original source state.

## Aggregate existing runs

```bash
python baseline_eval.py \
  --report-only log/baseline \
  --output-root log/baseline/report
```
