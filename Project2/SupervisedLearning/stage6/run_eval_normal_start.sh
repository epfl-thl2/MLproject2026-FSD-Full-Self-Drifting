#!/bin/zsh

cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u

PY=../../.venv/bin/python
STATES=stage6/evaluation/cases/normal_start_2.json
ROOT=stage6/evaluation/normal_start_closed_loop

# Round 1: normal-start Racing evaluation.
# Identical configuration for all three models
# (see stage6/evaluation/normal_start_protocol.json).
# Budget: 300 s in-game / 600 s wall, identical for every model.

run() {
  local name=$1
  local checkpoint=$2
  echo "=== START normal start $name $(date) ==="
  $PY baseline_eval.py \
    --checkpoint $checkpoint \
    --run-id stage6_normal_${name} \
    --output-root $ROOT/$name \
    --state-manifest $STATES --batch-states-only --no-batch-normal \
    --auto-load-lua --no-wait \
    --max-game-seconds 300 --max-wall-seconds 600
  local rc=$?
  echo "=== END normal start $name rc=$rc $(date) ==="
  return $rc
}

run combined checkpoints/bc_stage4_combined.pt || exit $?
run peach_v stage6/checkpoints/bc_stage6_peach_racing_v.pt || exit $?
run peach_c stage6/checkpoints/bc_stage6_peach_racing_c.pt || exit $?

echo "=== ALL NORMAL START DONE $(date) ==="
