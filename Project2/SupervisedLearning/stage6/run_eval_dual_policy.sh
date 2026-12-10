#!/bin/zsh

cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u

PY=../../.venv/bin/python
CONFIG=stage6/evaluation/cases/dual_policy_config_v1.json
STATES=stage6/evaluation/cases/normal_start_a1_only.json
ROOT=stage6/evaluation/dual_policy_closed_loop

MODE=${1:-}
STAMP=$(date +%Y%m%d_%H%M%S)

run_episode() {
  local output=$1
  local run_id=$2
  local game_seconds=$3
  local wall_seconds=$4
  echo "=== START dual policy $run_id $(date) ==="
  $PY baseline_eval.py \
    --policy-config $CONFIG \
    --run-id $run_id \
    --output-root $output \
    --state-manifest $STATES --batch-states-only --no-batch-normal \
    --auto-load-lua --no-wait \
    --max-game-seconds $game_seconds --max-wall-seconds $wall_seconds
  local rc=$?
  echo "=== END dual policy $run_id rc=$rc $(date) ==="
  return $rc
}

case "$MODE" in
  smoke)
    run_episode $ROOT/smoke stage6_dual_smoke_$STAMP 60 180 || exit $?
    ;;
  formal)
    for rep in 1 2 3; do
      run_episode $ROOT/dual stage6_dual_a1_rep${rep} 300 600 || exit $?
    done
    ;;
  *)
    echo "Usage: $0 {smoke|formal}" >&2
    exit 2
    ;;
esac

echo "=== DUAL POLICY $MODE DONE $(date) ==="
