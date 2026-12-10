#!/bin/zsh

cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u

PY=../../.venv/bin/python
STATES=stage6/evaluation/cases/normal_start_a1_only.json
ROOT=stage6/evaluation/normal_start_closed_loop

# Repeat measurements from the standard Peach Circuit start line only.
# Identical configuration for every model (see normal_start_protocol.json).
# Usage: run_eval_normal_start_rep.sh <replicate-tag> <model-slug> <checkpoint>

TAG=$1
SLUG=$2
CHECKPOINT=$3

echo "=== START normal start ${SLUG}_${TAG} $(date) ==="
$PY baseline_eval.py \
  --checkpoint $CHECKPOINT \
  --run-id stage6_normal_${SLUG}_${TAG} \
  --output-root $ROOT/$SLUG \
  --state-manifest $STATES --batch-states-only --no-batch-normal \
  --auto-load-lua --no-wait \
  --max-game-seconds 300 --max-wall-seconds 600
RC=$?
echo "=== END normal start ${SLUG}_${TAG} rc=$RC $(date) ==="
exit $RC
