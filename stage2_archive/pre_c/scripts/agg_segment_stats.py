import json
import sys
from pathlib import Path

sys.path.insert(0, "/Users/anthony/Projects/University/Mario-EPFL/audio-output-aggregation-worktree")
from decision_aggregation import load_log, _segments, _stats, LEFT, RIGHT

BASE = Path("/Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/stage8/b4_evaluation")
PATHS = [
    BASE / "normal/candidate/b4_normal_candidate_r1_normal_standing_grid_a1/events.jsonl",
    BASE / "normal/candidate/b4_normal_candidate_r2_normal_standing_grid_a1/events.jsonl",
    BASE / "recovery/candidate/b4_recovery_candidate_tune_release_18_f1200_repeat_01/events.jsonl",
]
all_durations = []
lr_durations = []
for path in PATHS:
    decisions = load_log(path)
    segments = _segments(decisions, "action", decisions[-1]["timestamp"])
    for segment in segments:
        all_durations.append(segment["duration"])
        if segment["value"] in (LEFT, RIGHT):
            lr_durations.append(segment["duration"])
print("all_action_segments", len(all_durations), _stats(all_durations))
print("left_right_segments", len(lr_durations), _stats(lr_durations))
short = [d for d in lr_durations if d < 0.5]
print("left_right_under_0.5", len(short), "share", round(len(short) / len(lr_durations), 4), _stats(short))
