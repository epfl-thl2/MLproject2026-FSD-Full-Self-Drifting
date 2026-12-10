#!/bin/zsh
cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u
PY=../../.venv/bin/python
CKPT=checkpoints/bc_stage4_combined.pt
COMMON="--auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900"

echo "=== START training_candidate regression $(date) ==="
$PY baseline_eval.py --checkpoint $CKPT --run-id stage4_reg_train \
  --output-root log/stage4_regression/training \
  --cases stage4/cases/stage4_train_cases.json \
  --batch-all-cases --batch-repeats 1 \
  --auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900
echo "=== END training rc=$? $(date) ==="

echo "=== START normal 20 starts $(date) ==="
$PY baseline_eval.py --checkpoint $CKPT --run-id stage4_reg_normal \
  --output-root log/stage4_regression/normal \
  --no-reset --state-manifest log/baseline/eval_states_manifest.json \
  --batch-states-only \
  --auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900
echo "=== END normal rc=$? $(date) ==="

$PY baseline_eval.py --report-only log/stage4_regression \
  --output-root log/stage4_regression/report
echo "=== ALL DONE $(date) ==="
