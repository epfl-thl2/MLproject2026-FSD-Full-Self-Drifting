#!/usr/bin/env python3
"""Analyze the frozen Peach Racing closed-loop comparison without changing it."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parent
BASE = ROOT / "stage6/evaluation/peach_racing_closed_loop"
OUT = ROOT / "stage6/evaluation/peach_racing_closed_loop_analysis.json"
MODELS = {"combined": "Combined", "peach_v": "Peach Racing V", "peach_c": "Peach Racing C"}


def progress(step: dict) -> int:
    # Peach checkpoints are reported in multiples of four.  Keep a monotonic max
    # in callers because the lap boundary telemetry can briefly report lap N/cp28.
    return max(0, int(step["lap"])) * 8 + max(0, int(step["cp"])) // 4


def rate(values: list[int]) -> tuple[float, float]:
    if len(values) < 2:
        return 0.0, 0.0
    changes = sum(a != b for a, b in zip(values, values[1:]))
    direct = sum({a, b} == {17, 33} for a, b in zip(values, values[1:]))
    return changes / (len(values) - 1), direct / (len(values) - 1)


def first_abnormal(steps: list[dict], start_frame: int, start_at: int = 0) -> dict | None:
    wrong = off = low = stall = 0
    max_progress = -1
    for i, step in enumerate(steps):
        if i < start_at:
            max_progress = max(max_progress, progress(step))
            continue
        wrong = wrong + 1 if step["isGoingBackwards"] in (16, 24) else 0
        off = off + 1 if step["terrainType"] in (3, 4) else 0
        if step["frame"] >= start_frame + 180:
            low = low + 1 if step["speed"] < 100 else 0
        else:
            low = 0
        p = progress(step)
        if p > max_progress:
            max_progress, stall = p, 0
        else:
            stall += 1
        kind = None
        if wrong >= 2:
            kind = "wrong_way"
        elif off >= 4:
            kind = "off_course"
        elif low >= 15:
            kind = "low_speed_stall"
        elif stall >= 150:
            kind = "progress_stall"
        if kind:
            return {"kind": kind, "index": i, "decision": step["decision"], "frame": step["frame"],
                    "game_time_raw": step["time"], "progress": max_progress}
    return None


def stable_normal_origin(steps: list[dict], start_frame: int) -> int | None:
    run = 0
    for i, s in enumerate(steps):
        normal = (s["frame"] >= start_frame + 180 and s["terrainType"] in (0, 1, 2)
                  and s["isGoingBackwards"] in (0, 8) and s["speed"] >= 100)
        run = run + 1 if normal else 0
        if run >= 8:
            return i - 7
    return None


def event_bouts(steps: list[dict]) -> dict:
    def bouts(pred) -> int:
        total, active = 0, False
        for s in steps:
            now = pred(s)
            if now and not active:
                total += 1
            active = now
        return total
    return {
        "off_course_bouts": bouts(lambda s: s["terrainType"] in (3, 4)),
        "wrong_way_bouts": bouts(lambda s: s["isGoingBackwards"] in (16, 24)),
        "low_speed_samples": sum(s["speed"] < 100 for s in steps),
    }


def analyze_run(run_dir: Path) -> dict:
    events = [json.loads(x) for x in (run_dir / "events.jsonl").read_text().splitlines()]
    validation = next(x for x in events if x["type"] == "start_state_validation")
    start = next(x for x in events if x["type"] == "run_start")
    steps = [x for x in events if x["type"] == "control_step"]
    summary = json.loads((run_dir / "summary.json").read_text())
    primary = first_abnormal(steps, start["state"]["frame"])
    origin = stable_normal_origin(steps, start["state"]["frame"])
    secondary = first_abnormal(steps, start["state"]["frame"], origin) if origin is not None else None
    end = secondary["index"] if secondary else len(steps)
    normal_steps = steps[origin:end] if origin is not None else []
    pred = [s["predicted_mask"] for s in steps]
    executed = [s["executed_mask"] for s in steps]
    psw, plr = rate(pred)
    esw, elr = rate(executed)
    nsw, nlr = rate([s["predicted_mask"] for s in normal_steps])
    return {
        "condition": run_dir.name.rsplit("normal_", 1)[-1],
        "start_validation": validation["status"],
        "initial_state": start["state"],
        "termination": summary["end_reason"],
        "official_game_time_seconds": summary.get("official_game_time_seconds"),
        "decisions": len(steps),
        "primary_frozen_first_abnormal": primary,
        "post_stabilization_exploratory": {
            "origin_index": origin,
            "origin_game_time_raw": steps[origin]["time"] if origin is not None else None,
            "first_abnormal": secondary,
            "decisions_before_abnormal": len(normal_steps),
            "progress_span": ((max(progress(s) for s in normal_steps) - progress(normal_steps[0]))
                              if normal_steps else 0),
            "elapsed_game_seconds": ((normal_steps[-1]["time"] - normal_steps[0]["time"]) / 100
                                     if len(normal_steps) > 1 else 0),
            "mean_speed": mean(s["speed"] for s in normal_steps) if normal_steps else None,
            "predicted_switch_rate": nsw,
            "predicted_direct_lr_rate": nlr,
        },
        "whole_run": {
            "predicted_action_counts": dict(Counter(s["predicted_label"] for s in steps)),
            "executed_action_counts": dict(Counter(s["executed_label"] for s in steps)),
            "predicted_switch_rate": psw,
            "predicted_direct_lr_rate": plr,
            "executed_switch_rate": esw,
            "executed_direct_lr_rate": elr,
            "steering_limiter_overrides": sum(bool(s["steer_override"]) for s in steps),
            **event_bouts(steps),
        },
    }


def main() -> None:
    result = {"schema": "stage6_peach_closed_loop_analysis_v1", "models": {}}
    for slug, label in MODELS.items():
        dirs = sorted(p for p in (BASE / slug).iterdir() if p.is_dir() and "normal_start" in p.name)
        runs = [analyze_run(p) for p in dirs]
        result["models"][label] = {
            "runs": runs,
            "aggregate": {
                "valid_starts": sum(r["start_validation"] == "passed" for r in runs),
                "official_finishes": sum(r["termination"] == "official_finish_candidate" for r in runs),
                "mean_official_game_time_seconds": mean(r["official_game_time_seconds"] for r in runs),
                "mean_predicted_switch_rate": mean(r["whole_run"]["predicted_switch_rate"] for r in runs),
                "mean_predicted_direct_lr_rate": mean(r["whole_run"]["predicted_direct_lr_rate"] for r in runs),
                "mean_executed_switch_rate": mean(r["whole_run"]["executed_switch_rate"] for r in runs),
                "mean_off_course_bouts": mean(r["whole_run"]["off_course_bouts"] for r in runs),
                "mean_wrong_way_bouts": mean(r["whole_run"]["wrong_way_bouts"] for r in runs),
                "mean_post_stable_time_before_abnormal": mean(
                    r["post_stabilization_exploratory"]["elapsed_game_seconds"] for r in runs),
                "mean_post_stable_progress_span": mean(
                    r["post_stabilization_exploratory"]["progress_span"] for r in runs),
            },
        }
    result["method_note"] = (
        "The frozen primary rule fires during the loaded startup transient because every declared state begins "
        "on terrainType=4; it is retained verbatim. Post-stabilization fields are explicitly exploratory and "
        "start only after eight consecutive normal decisions following the 180-frame grace period."
    )
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(OUT)
    for name, data in result["models"].items():
        print(name, json.dumps(data["aggregate"], sort_keys=True))


if __name__ == "__main__":
    main()
