# Stage 5.2 integration environment

This directory contains configuration only. `integration_output/` is ignored
and must never be added to a training dataset.

Run all three environments with the accepted Stage 4 model:

```bash
../../.venv/bin/python stage5_env.py \
  --manifest stage5_2/integration_manifest.json \
  --checkpoint checkpoints/bc_stage4_combined.pt \
  --output-dir stage5_2/integration_output
```

Run the ten-load fixed-frame repeatability check separately:

```bash
../../.venv/bin/python stage5_repeatability.py \
  --state checkpoints/eval_states_race8/start_delay_000.state \
  --repeats 10 --frames 4 --actions 1,17,1,33,1 \
  --output stage5_2/integration_output/repeatability.json
```

Both commands write audit artifacts only, never supervised NPZ files.
