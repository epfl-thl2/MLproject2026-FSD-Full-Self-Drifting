#!/bin/zsh

cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u

# A1-only repeat measurements from the standard Peach Circuit start line.
# Chosen from the measured within-scenario spread: elapsed game time varies by
# 23-69 s between identical conditions, so each model needs more than one
# measurement before the Racing Policy can be selected.

zsh stage6/run_eval_normal_start_rep.sh combined rep2 checkpoints/bc_stage4_combined.pt || exit $?
zsh stage6/run_eval_normal_start_rep.sh peach_v rep2 stage6/checkpoints/bc_stage6_peach_racing_v.pt || exit $?
zsh stage6/run_eval_normal_start_rep.sh peach_c rep2 stage6/checkpoints/bc_stage6_peach_racing_c.pt || exit $?
zsh stage6/run_eval_normal_start_rep.sh peach_v rep3 stage6/checkpoints/bc_stage6_peach_racing_v.pt || exit $?
zsh stage6/run_eval_normal_start_rep.sh peach_c rep3 stage6/checkpoints/bc_stage6_peach_racing_c.pt || exit $?

echo "=== ALL NORMAL START REPS DONE $(date) ==="
