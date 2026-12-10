#!/bin/zsh

cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u

PY=../../.venv/bin/python
CASES=stage6/evaluation/cases/tuning_3.json
ROOT=stage6/evaluation/closed_loop

run() {
  local name=$1
  local ckpt=$2
  local output_root=$ROOT/$name/tuning

  echo "=== START tuning $name $(date) ==="
  $PY baseline_eval.py \
    --checkpoint $ckpt \
    --run-id stage6_${name}_tuning \
    --output-root $output_root \
    --auto-load-lua --no-wait \
    --cases $CASES --batch-all-cases --batch-repeats 1 \
    --max-game-seconds 600 --max-wall-seconds 900
  local rc=$?
  echo "=== END tuning $name rc=$rc $(date) ==="
  return $rc
}

run combined checkpoints/bc_stage4_combined.pt || exit $?
run racing_only stage6/checkpoints/bc_stage6_racing_only.pt || exit $?
run racing_mixed stage6/checkpoints/bc_stage6_racing_mixed.pt || exit $?
run racing_joint stage6/checkpoints/bc_stage6_racing_joint.pt || exit $?

echo "=== ALL TUNING DONE $(date) ==="
