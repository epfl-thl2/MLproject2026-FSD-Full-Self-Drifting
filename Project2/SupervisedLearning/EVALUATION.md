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
`official_finish_candidate`. Until Stage 1.3 validates that state against the
results screen, the manifest and report retain `pending_calibration`.

Game `time` is recorded only as `game_time_raw`. No unit conversion is applied
until Stage 1.3. Recovery scoring also remains `pending_calibration` when a
case has no calibrated `drivable_terrain` list.

## macOS normal run

The mGBA scripting engine resets its TCP connection when a state is loaded
from an active Lua session. The reliable sequence on macOS is therefore:

1. load `checkpoints/mgba_start.ss0` before connecting the bridge;
2. start the evaluator with `--no-reset`;
3. load the generated `tmp/state_reader.lua` with mGBA's **Load Script** button;
4. return focus to the game so frame callbacks run.

```bash
cd Project2/SupervisedLearning
../../.venv/bin/python baseline_eval.py \
  --checkpoint checkpoints/bc_model_v8.pt \
  --no-reset \
  --run-id normal_01
```

`--launch-macos --rom /absolute/path/to/rom.gba` starts a fresh mGBA process
with the selected state via mGBA's `-t` option. mGBA 0.10.5 has no documented
command-line option for loading a Lua script, so one **Load Script** action is
still required for each fresh emulator process. Automating that UI would need
macOS Accessibility permission and is deliberately not assumed by the tool.

## Perturbation run

Cases are independent runs. The example cases use exact 6/12/18-frame
durations even though normal decisions are four frames.

```bash
../../.venv/bin/python baseline_eval.py \
  --checkpoint checkpoints/bc_model_v8.pt \
  --no-reset \
  --cases evaluation_cases.example.json \
  --case-id wrong_left_6 \
  --run-id wrong_left_6_repeat_01
```

Before Stage 1.3, the example cases deliberately leave `drivable_terrain`
unset. The tool still records perturbation start, exact duration, control
return, stability inputs and next-gate events, but does not claim a recovery
success rate.

## Aggregate existing runs

```bash
../../.venv/bin/python baseline_eval.py \
  --report-only log/baseline \
  --output-root log/baseline/report
```
