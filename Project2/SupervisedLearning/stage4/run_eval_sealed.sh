#!/bin/zsh
cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u
PY=../../.venv/bin/python
CASES=stage4/cases/stage4_sealed_cases.json

echo "=== START combined sealed $(date) ==="
$PY baseline_eval.py --checkpoint checkpoints/bc_stage4_combined.pt \
  --run-id stage4_sealed_combined --output-root log/stage4_sealed/combined \
  --auto-load-lua --no-wait --cases $CASES \
  --batch-all-cases --batch-repeats 1 \
  --max-game-seconds 600 --max-wall-seconds 900
echo "=== END combined sealed rc=$? $(date) ==="

$PY baseline_eval.py --report-only log/stage4_sealed \
  --output-root log/stage4_sealed/report
echo "=== ALL DONE $(date) ==="
