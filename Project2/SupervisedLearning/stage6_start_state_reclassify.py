#!/usr/bin/env python3
"""Classify every Stage 6 closed-loop run by the condition of its start state.

The classification is derived from the telemetry the evaluator actually observed
when it loaded the start state (``run_start`` in ``events.jsonl``), not from the
manifest label: the manifest label only proves that the declared state was the
state that got loaded, never that the state itself was suitable for driving.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGE6 = ROOT / "stage6/evaluation"


def load_events(run_dir: Path) -> list:
    path = run_dir / "events.jsonl"
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def classify(run_dir: Path):
    events = load_events(run_dir)
    if not events:
        return None
    start = next((e for e in events if e["type"] == "run_start"), None)
    if start is None:
        return None
    telemetry = start.get("state", {})
    summary_path = run_dir / "summary.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
    manifest_path = run_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    case = manifest.get("case")
    case_id = case.get("case_id") if isinstance(case, dict) else None
    case_id = case_id or summary.get("case_id")

    terrain = telemetry.get("terrainType")
    speed = telemetry.get("speed")
    if terrain in (3, 4):
        base = "abnormal_offcourse"
    elif speed == 0:
        base = "normal_standing_grid"
    else:
        base = "normal_moving_ontrack"

    if case_id:
        experiment = "recovery_perturbation"
    elif base == "abnormal_offcourse":
        experiment = "abnormal_start_integrated_driving"
    else:
        experiment = "normal_start_racing"

    return {
        "run_dir": str(run_dir.relative_to(ROOT)),
        "model_checkpoint": (manifest.get("checkpoint") or {}).get("path"),
        "start_state_path": (manifest.get("start_state") or {}).get("path"),
        "start_state_sha256": (manifest.get("start_state") or {}).get("sha256"),
        "condition_id": manifest.get("condition_id"),
        "perturbation_case": case_id,
        "start_telemetry": telemetry,
        "start_category": base,
        "experiment_class": experiment,
        "end_reason": summary.get("end_reason"),
        "decisions": summary.get("decisions"),
        "official_game_time_seconds": summary.get("official_game_time_seconds"),
    }


def main() -> None:
    rows = []
    for summary_path in sorted(STAGE6.rglob("summary.json")):
        row = classify(summary_path.parent)
        if row is not None:
            rows.append(row)

    grouped = {}
    for row in rows:
        grouped.setdefault(row["experiment_class"], []).append(row)

    payload = {
        "schema": "stage6_start_state_reclassification_v1",
        "basis": "run_start telemetry observed by the evaluator at takeover",
        "categories": {
            "normal_standing_grid": "on drivable terrain, speed 0, lap/cp at the start grid",
            "normal_moving_ontrack": "on drivable terrain, already moving, lap 0 / cp 0",
            "abnormal_offcourse": "on non-drivable terrain (terrain 3/4) at takeover",
            "recovery_perturbation": "a perturbation case applied on top of the start state",
        },
        "counts": {key: len(value) for key, value in sorted(grouped.items())},
        "runs": rows,
    }
    out = STAGE6 / "start_state_reclassification.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(out)
    for key, value in sorted(grouped.items()):
        print(key, len(value))
        for row in value:
            state = row["start_telemetry"]
            print("   ", row["run_dir"])
            print("      terrain=%s speed=%s lap=%s cp=%s time=%s case=%s" % (
                state.get("terrainType"), state.get("speed"), state.get("lap"),
                state.get("cp"), state.get("time"), row["perturbation_case"]))


if __name__ == "__main__":
    main()
