#!/bin/zsh

cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u

PY=../../.venv/bin/python
STATES=stage6/evaluation/cases/normal_3.json
ROOT=stage6/evaluation/peach_racing_closed_loop

run() {
  local name=$1
  local checkpoint=$2
  echo "=== START peach normal $name $(date) ==="
  $PY baseline_eval.py \
    --checkpoint $checkpoint \
    --run-id stage6_peach_${name} \
    --output-root $ROOT/$name \
    --state-manifest $STATES --batch-states-only --no-batch-normal \
    --auto-load-lua --no-wait \
    --max-game-seconds 180 --max-wall-seconds 300
  local rc=$?
  echo "=== END peach normal $name rc=$rc $(date) ==="
  return $rc
}

run combined checkpoints/bc_stage4_combined.pt || exit $?
run peach_v stage6/checkpoints/bc_stage6_peach_racing_v.pt || exit $?
run peach_c stage6/checkpoints/bc_stage6_peach_racing_c.pt || exit $?

echo "=== ALL PEACH NORMAL DONE $(date) ==="
