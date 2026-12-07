# Stage 3B integration test workspace

This directory is reserved for the interactive Stage 3B pilot. It is separate
from Stage 3A case manifests and from formal collection output.

Run from `Project2/SupervisedLearning` only when the operator is ready:

```bash
MKSC_DEBUG=1 ../../.venv/bin/python collect.py \
  --stage3b --mode racing \
  --checkpoint checkpoints/bc_model_v8.pt \
  --collection-id stage3b_integration \
  --collection-intent append \
  --output-dir stage3b/integration_test/output \
  --state checkpoints/mgba_start.ss0 \
  --max-races 1
```

The intended checkpoints are: startup/self-check; first T/E/Y; second T/E/N
in the same race; third T/E/D in the same race; Q with no pending episode;
then inspect NPZ/manifest isolation and the session summary. Do not reuse this
directory for formal collection.
