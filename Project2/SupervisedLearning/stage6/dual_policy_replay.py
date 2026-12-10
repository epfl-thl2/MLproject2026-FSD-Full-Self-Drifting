#!/usr/bin/env python3
"""Offline replay of frozen Selector v1 over existing control_step logs.

This is functional verification only: it checks that the frozen selector runs
over historical telemetry without crashing and produces well-formed events.
It is NOT driving evidence and is never used to tune parameters or to claim
that the dual policy is effective.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import policy_selector  # noqa: E402

ANALYSIS = ROOT / "stage6/evaluation/normal_start_analysis.json"
CONFIG = ROOT / "stage6/evaluation/cases/dual_policy_config_v1.json"
OUT = ROOT / "stage6/evaluation/dual_policy_replay_summary.json"


def read_steps(path: Path) -> tuple[int, list[dict]]:
    start_frame = None
    steps: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") == "run_start":
                start_frame = int((event.get("state") or {}).get("frame", -1))
            elif event.get("type") == "control_step":
                steps.append(event)
    if start_frame is None:
        start_frame = int(steps[0]["frame_start"]) if steps else 0
    return start_frame, steps


def replay_one(path: Path, config: policy_selector.PolicySelectorConfig) -> dict:
    start_frame, steps = read_steps(path)
    subject = policy_selector.PolicySelector(config, start_frame=start_frame)
    switches: list[dict] = []
    stalls: list[dict] = []
    recovery_entry = None
    recovery_bouts: list[dict] = []
    valid_events = 0
    for index, step in enumerate(steps):
        state = {key: step.get(key) for key in policy_selector.TELEMETRY_KEYS}
        _, events = subject.choose(state)
        for event in events:
            valid_events += 1
            if event["type"] == "recovery_stalled":
                stalls.append({"decision": index, "frame": event["frame"]})
                continue
            if event["type"] != "policy_switch":
                raise ValueError(f"unexpected selector event {event['type']}")
            row = {
                "decision": index,
                "frame": event["frame"],
                "reason": event["reason"],
                "from_policy": event["from_policy"],
                "to_policy": event["to_policy"],
            }
            switches.append(row)
            if event["to_policy"] == policy_selector.POLICY_RECOVERY:
                recovery_entry = index
            elif recovery_entry is not None:
                recovery_bouts.append({
                    "entry_decision": recovery_entry,
                    "exit_decision": index,
                    "duration_decisions": index - recovery_entry + 1,
                })
                recovery_entry = None
    return {
        "run_dir": str(path.relative_to(ROOT)),
        "start_frame": start_frame,
        "control_steps": len(steps),
        "selector_events": valid_events,
        "switches": len(switches),
        "switch_reasons": {
            reason: sum(1 for row in switches if row["reason"] == reason)
            for reason in sorted({row["reason"] for row in switches})
        },
        "first_switch": switches[0] if switches else None,
        "recovery_bouts": len(recovery_bouts),
        "recovery_durations_decisions": [
            row["duration_decisions"] for row in recovery_bouts
        ],
        "open_recovery_at_end": recovery_entry is not None,
        "stalled_events": len(stalls),
        "final_policy": subject.active_policy,
        "final_reason": subject.reason,
    }


def main() -> int:
    payload = json.loads(CONFIG.read_text(encoding="utf-8"))
    if not payload.get("frozen"):
        raise ValueError("Selector config must be frozen before replay")
    config = policy_selector.PolicySelectorConfig.from_dict(payload["selector"])
    analysis = json.loads(ANALYSIS.read_text(encoding="utf-8"))
    rows = []
    for measurement in analysis["measurements"]:
        path = ROOT / measurement["run_dir"] / "events.jsonl"
        if not path.exists():
            raise FileNotFoundError(path)
        result = replay_one(path, config)
        result["model"] = measurement["model"]
        result["replicate_index"] = measurement["replicate_index"]
        result["measurement_source"] = measurement["measurement_source"]
        rows.append(result)
    output = {
        "schema": "dual_policy_replay_summary_v1",
        "purpose": "functional_verification_only",
        "not_driving_evidence": True,
        "parameters_tuned": False,
        "config": str(CONFIG.relative_to(ROOT)),
        "config_sha256": hashlib.sha256(CONFIG.read_bytes()).hexdigest(),
        "runs": rows,
        "totals": {
            "runs": len(rows),
            "control_steps": sum(row["control_steps"] for row in rows),
            "switches": sum(row["switches"] for row in rows),
            "stalled_events": sum(row["stalled_events"] for row in rows),
            "runs_with_switch": sum(1 for row in rows if row["switches"]),
        },
    }
    OUT.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(output["totals"], indent=2))
    print(f"Replay summary: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
