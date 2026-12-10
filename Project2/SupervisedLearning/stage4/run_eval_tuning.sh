#!/bin/zsh
cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u
PY=../../.venv/bin/python
CASES=stage4/cases/stage4_tuning_cases.json

run() {
  local name=$1 ckpt=$2
  echo "=== START $name $(date) ==="
  $PY baseline_eval.py --checkpoint $ckpt --run-id stage4_tune_$name \
    --output-root log/stage4_tuning/$name \
    --auto-load-lua --no-wait --cases $CASES \
    --batch-all-cases --batch-repeats 1 \
    --max-game-seconds 600 --max-wall-seconds 900
  echo "=== END $name rc=$? $(date) ==="
}

# Baseline v8 already evaluated in Stage 1.4 with the same checkpoint hash;
# reuse log/baseline/stage1_4_* reports instead of re-running.
run combined checkpoints/bc_stage4_combined.pt
run policy checkpoints/bc_stage4_policy.pt
run recovery checkpoints/bc_stage4_recovery.pt

$PY baseline_eval.py --report-only log/stage4_tuning \
  --output-root log/stage4_tuning/report
echo "=== ALL DONE $(date) ==="
