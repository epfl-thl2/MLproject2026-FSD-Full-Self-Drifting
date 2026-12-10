"""Emit the start-state qualification evidence without running any evaluation.

The command performs the pre-evaluation qualification of the pipeline default
configuration, prints the commands that *would* be executed and writes the
evidence to a JSON file.  No emulator is started and no evaluation runs.

Usage::

    export KMP_DUPLICATE_LIB_OK=TRUE
    python3 -m automation.verify_start_states --out automation/state/start_qualification.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import closed_loop
from . import common


def collect(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or closed_loop.load_defaults()
    qualification = closed_loop.qualify_start_states(config)
    commands = closed_loop.build_commands("dry_run_evidence", "model.pt", config)
    normal_manifest = common.resolve_path(config["closed_loop"]["normal"]["state_manifest"])
    normal_payload = common.read_json(normal_manifest)
    policy = config["closed_loop"]["normal"].get("start_state_policy", {})
    robustness_conditions: list[str] = []
    if policy.get("robustness_manifest"):
        payload = common.read_json(common.resolve_path(policy["robustness_manifest"]))
        robustness_conditions = [
            str(row.get("condition_id")) for row in payload.get("conditions") or []
        ]
    default_conditions = [
        str(row.get("condition_id")) for row in normal_payload.get("conditions") or []
    ]
    return {
        "schema": "automation_start_qualification_evidence_v1",
        "created_at": common.now_iso(),
        "evaluation_executed": False,
        "note": "Qualification only. No emulator was started and no evaluation was run.",
        "start_qualification": qualification,
        "default_normal": {
            "manifest": str(normal_manifest),
            "condition_ids": default_conditions,
            "repeats": config["closed_loop"]["normal"].get("repeats"),
        },
        "default_recovery": {
            "manifest": str(config["closed_loop"]["recovery"].get("state_manifest")),
        },
        "start_state_policy": policy,
        "robustness_only_condition_ids": robustness_conditions,
        "a2_excluded_from_default": (
            "standing_grid_a2" in robustness_conditions
            and "standing_grid_a2" not in default_conditions
        ),
        "planned_commands": {
            name: [row.get("argv") for row in group]
            for name, group in commands.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Emit start-state qualification evidence")
    parser.add_argument("--out", default=str(common.STATE_DIR / "start_qualification.json"))
    args = parser.parse_args()
    evidence = collect()
    target = Path(args.out)
    common.write_json_atomic(target, evidence)
    print(json.dumps({
        "out": str(target),
        "ready": evidence["start_qualification"]["ready"],
        "default_normal_conditions": evidence["default_normal"]["condition_ids"],
        "a2_excluded_from_default": evidence["a2_excluded_from_default"],
        "evaluation_executed": evidence["evaluation_executed"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
