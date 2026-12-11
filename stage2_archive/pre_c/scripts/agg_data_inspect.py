import json
import statistics
from pathlib import Path

BASE = Path("/Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/stage8/b4_evaluation")
LOGS = [
    ("normal_r1", BASE / "normal/candidate/b4_normal_candidate_r1_normal_standing_grid_a1/events.jsonl"),
    ("normal_r2", BASE / "normal/candidate/b4_normal_candidate_r2_normal_standing_grid_a1/events.jsonl"),
    ("normal_r3", BASE / "normal/candidate/b4_normal_candidate_r3_normal_standing_grid_a1/events.jsonl"),
    ("normal_r4", BASE / "normal/candidate/b4_normal_candidate_r4_normal_standing_grid_a1/events.jsonl"),
    ("normal_r5", BASE / "normal/candidate/b4_normal_candidate_r5_normal_standing_grid_a1/events.jsonl"),
    ("recovery_left", BASE / "recovery/candidate/b4_recovery_candidate_tune_left_a_24_f3600_repeat_01/events.jsonl"),
    ("recovery_release", BASE / "recovery/candidate/b4_recovery_candidate_tune_release_18_f1200_repeat_01/events.jsonl"),
    ("recovery_right", BASE / "recovery/candidate/b4_recovery_candidate_tune_right_a_24_f6600_repeat_01/events.jsonl"),
]

def pct(values, p):
    if not values:
        return None
    values = sorted(values)
    i = min(len(values) - 1, max(0, round((len(values) - 1) * p)))
    return values[i]

for name, path in LOGS:
    rows = []
    with path.open() as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("type") == "control_step":
                rows.append(row)
    t = [float(r["wall_time"]) for r in rows]
    dt = [b - a for a, b in zip(t, t[1:])]
    masks = {}
    labels = set()
    fields = sorted(set().union(*(set(r.keys()) for r in rows)))
    for r in rows:
        m = int(r.get("predicted_mask", -1))
        masks[m] = masks.get(m, 0) + 1
        labels.add(r.get("predicted_label"))
    steps = [int(r.get("step_frames", 0)) for r in rows]
    print(name, {
        "decisions": len(rows),
        "wall_s": round(t[-1] - t[0], 3),
        "wall_dt_p50_ms": round(1000 * (pct(dt, 0.5) or 0), 2),
        "wall_dt_p95_ms": round(1000 * (pct(dt, 0.95) or 0), 2),
        "wall_dt_max_ms": round(1000 * max(dt), 2),
        "step_frames": sorted(set(steps)),
        "masks": masks,
        "labels": sorted(labels),
        "fields": fields,
    })
