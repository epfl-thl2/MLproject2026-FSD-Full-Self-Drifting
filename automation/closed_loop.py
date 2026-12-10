"""Thin orchestration for existing real-time baseline_eval closed-loop runs."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

from . import common

DEFAULTS_PATH = common.CONFIG_DIR / "pipeline_defaults_v1.json"
_INTERRUPTED = {"error", "keyboard_interrupt", None}
VALID_START_CLASSES = ("standing_grid", "rolling_start", "local_segment")


class EvaluationReadinessError(RuntimeError):
    """Raised when mGBA or evaluation inputs are not ready."""


def load_defaults(path: str | Path = DEFAULTS_PATH) -> dict[str, Any]:
    payload = common.read_json(path)
    payload["_defaults_sha256"] = common.sha256_file(path)
    return payload


def _resolve(value: str | Path) -> Path:
    return common.resolve_path(value)


def _condition_count(path: Path) -> int:
    payload = common.read_json(path)
    for key in ("conditions", "cases"):
        if isinstance(payload.get(key), list):
            return len(payload[key])
    return 0


def preflight(config: dict[str, Any]) -> dict[str, Any]:
    closed = config["closed_loop"]
    python = Path(closed.get("python") or sys.executable)
    paths = {
        "python": python,
        "script": _resolve(closed["script"]),
        "mgba": _resolve(closed["mgba"]),
        "rom": _resolve(closed["rom"]),
        "calibration": _resolve(closed["calibration"]),
        "normal_state_manifest": _resolve(closed["normal"]["state_manifest"]),
        "recovery_state_manifest": _resolve(
            closed["recovery"].get("state_manifest")
            or closed["normal"]["state_manifest"]
        ),
        "recovery_cases": _resolve(closed["recovery"]["cases"]),
    }
    missing = [name for name, path in paths.items() if not path.exists()]
    return {
        "ready": not missing,
        "missing": missing,
        "paths": {name: str(path) for name, path in paths.items()},
        "config_sha256": config.get("_defaults_sha256"),
    }


def qualify_start_states(config: dict[str, Any]) -> dict[str, Any]:
    """Check start-state eligibility *before* any evaluation is executed.

    A condition qualifies only when its save state exists, matches the manifest
    checksum, declares a supported start class, and its expected telemetry
    passes the driving-state fitness rule used by the Stage 6 analysis.
    """
    from stage6_normal_start_analysis import start_state_fitness

    closed = config["closed_loop"]
    problems: list[str] = []
    conditions: list[dict[str, Any]] = []
    seen: set[str] = set()
    for label, manifest_key in (
        ("normal", "normal"),
        ("recovery", "recovery"),
    ):
        manifest_value = (
            closed[manifest_key].get("state_manifest")
            or closed["normal"]["state_manifest"]
        )
        manifest_path = _resolve(manifest_value)
        if not manifest_path.exists():
            problems.append(f"{label}: state manifest missing: {manifest_path}")
            continue
        manifest = common.read_json(manifest_path)
        for condition in manifest.get("conditions") or []:
            condition_id = condition.get("condition_id")
            state_path = Path(condition.get("state_path") or "")
            telemetry = condition.get("telemetry") or {}
            start_class = condition.get("start_class") or "standing_grid"
            entry = {
                "segment": label,
                "condition_id": condition_id,
                "state_path": str(state_path),
                "state_sha256": condition.get("sha256"),
                "start_class": start_class,
                "qualified": True,
                "problems": [],
            }
            if not state_path.exists():
                entry["qualified"] = False
                entry["problems"].append("save state file missing")
            else:
                actual = common.sha256_file(state_path)
                if condition.get("sha256") and actual != condition["sha256"]:
                    entry["qualified"] = False
                    entry["problems"].append(
                        f"save state checksum mismatch: {actual} != {condition['sha256']}"
                    )
            if start_class not in VALID_START_CLASSES:
                entry["qualified"] = False
                entry["problems"].append(f"unsupported start class: {start_class}")
            if not telemetry:
                entry["qualified"] = False
                entry["problems"].append("expected start telemetry missing")
            else:
                fitness = start_state_fitness(telemetry, start_class)
                if not fitness["ok"]:
                    entry["qualified"] = False
                    entry["problems"].extend(fitness.get("failures", []))
            if not entry["qualified"]:
                problems.append(
                    f"{label}/{condition_id}: " + "; ".join(entry["problems"])
                )
            if condition_id and condition_id not in seen:
                seen.add(condition_id)
                conditions.append(entry)
    return {
        "ready": not problems,
        "problems": problems,
        "conditions": conditions,
        "rule": "save state present + checksum match + supported start class + "
                "expected telemetry passes driving-state fitness",
    }


def output_root(model_id: str, config: dict[str, Any]) -> Path:
    template = str(config["closed_loop"]["output_root"])
    return _resolve(template.format(model_id=model_id))


def _base_argv(config: dict[str, Any], checkpoint: Path,
               calibration: Path) -> list[str]:
    closed = config["closed_loop"]
    python = Path(closed.get("python") or sys.executable)
    argv = [
        str(python), str(_resolve(closed["script"])),
        "--checkpoint", str(checkpoint),
        "--calibration", str(calibration),
        "--no-wait",
    ]
    if closed.get("shared_args", {}).get("auto_load_lua", True):
        argv.append("--auto-load-lua")
    return argv


def build_commands(model_id: str, checkpoint: str | Path,
                   config: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    closed = config["closed_loop"]
    checkpoint = _resolve(checkpoint)
    calibration = _resolve(closed["calibration"])
    root = output_root(model_id, config)
    commands: dict[str, list[dict[str, Any]]] = {"normal": [], "recovery": []}

    normal = closed["normal"]
    if normal.get("enabled", True):
        manifest = _resolve(normal["state_manifest"])
        repeats = max(1, int(normal.get("repeats", 1)))
        for repeat in range(1, repeats + 1):
            run_id = str(normal["run_id"]).format(model_id=model_id)
            argv = _base_argv(config, checkpoint, calibration) + [
                "--output-root", str(root / "normal"),
                "--run-id", f"{run_id}_rep{repeat:02d}",
                "--state-manifest", str(manifest),
                "--batch-states-only", "--no-batch-normal",
                "--max-game-seconds", str(normal["max_game_seconds"]),
                "--max-wall-seconds", str(normal["max_wall_seconds"]),
            ]
            commands["normal"].append({
                "argv": argv, "output_root": str(root / "normal"),
                "expected": _condition_count(manifest),
                "repeat": repeat,
            })

    recovery = closed["recovery"]
    if recovery.get("enabled", True):
        cases = _resolve(recovery["cases"])
        manifest = _resolve(
            recovery.get("state_manifest") or normal["state_manifest"]
        )
        repeats = int(closed.get("shared_args", {}).get("batch_repeats", 1))
        argv = _base_argv(config, checkpoint, calibration) + [
            "--output-root", str(root / "recovery"),
            "--run-id", str(recovery["run_id"]).format(model_id=model_id),
            "--cases", str(cases),
            "--state-manifest", str(manifest),
            "--batch-all-cases", "--batch-repeats", str(repeats),
            "--no-batch-normal",
            "--max-game-seconds", str(recovery["max_game_seconds"]),
            "--max-wall-seconds", str(recovery["max_wall_seconds"]),
        ]
        commands["recovery"].append({
            "argv": argv, "output_root": str(root / "recovery"),
            "expected": _condition_count(cases) * repeats,
        })
    return commands


def _real_outcomes(root: Path) -> list[dict[str, Any]]:
    if not root.exists():
        return []
    outcomes: list[dict[str, Any]] = []
    for summary_path in sorted(root.rglob("summary.json")):
        try:
            summary = common.read_json(summary_path)
        except (OSError, ValueError):
            continue
        if summary.get("end_reason") not in _INTERRUPTED:
            outcomes.append({
                "run_dir": str(summary_path.parent.resolve()),
                "end_reason": summary.get("end_reason"),
                "recovery": summary.get("recovery"),
            })
    return outcomes


def run_segment(runtime: dict[str, Any], name: str,
                command: dict[str, Any]) -> dict[str, Any]:
    root = Path(command["output_root"])
    before = _real_outcomes(root)
    if len(before) >= int(command["expected"]):
        return {
            "status": "skipped_completed",
            "expected": command["expected"],
            "outcomes": len(before),
            "argv": command["argv"],
        }
    lock = common.SimulatorLock(
        runtime["simulator_lock"], f"posttrain_eval:{name}",
        f"candidate closed-loop {name}",
    )
    try:
        with lock:
            completed = subprocess.run(
                command["argv"],
                cwd=str(common.ROOT),
                check=False,
            )
    except Exception as error:
        return {
            "status": "failed",
            "technical_failure": str(error),
            "expected": command["expected"],
            "outcomes": len(_real_outcomes(root)),
            "argv": command["argv"],
        }
    after = _real_outcomes(root)
    enough = len(after) >= int(command["expected"])
    if completed.returncode != 0:
        return {
            "status": "failed",
            "technical_failure": f"baseline_eval exited with {completed.returncode}",
            "expected": command["expected"],
            "outcomes": len(after),
            "argv": command["argv"],
        }
    return {
        "status": "completed" if enough else "incomplete",
        "technical_failure": None if enough else "fewer real outcomes than expected",
        "expected": command["expected"],
        "outcomes": len(after),
        "outcome_details": after,
        "argv": command["argv"],
    }


def run_all(runtime: dict[str, Any], model_id: str, checkpoint: str | Path,
            config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or load_defaults()
    readiness = preflight(config)
    qualification = qualify_start_states(config)
    commands = build_commands(model_id, checkpoint, config)
    if not config.get("closed_loop", {}).get("enabled", True):
        return {
            "schema": "automation_closed_loop_execution_v1",
            "status": "disabled", "readiness": readiness,
            "start_qualification": qualification, "segments": {},
        }
    if not readiness["ready"]:
        return {
            "schema": "automation_closed_loop_execution_v1",
            "status": "blocked",
            "reason": "evaluation conditions unavailable: " + ", ".join(
                readiness["missing"]
            ),
            "readiness": readiness,
            "start_qualification": qualification,
            "segments": {},
        }
    if not qualification["ready"]:
        return {
            "schema": "automation_closed_loop_execution_v1",
            "status": "blocked",
            "reason": "start states failed pre-evaluation qualification",
            "readiness": readiness,
            "start_qualification": qualification,
            "segments": {},
        }
    segments: dict[str, Any] = {}
    for name, group in commands.items():
        results = [
            run_segment(runtime, f"{name}_{index:02d}", command)
            for index, command in enumerate(group)
        ]
        segments[name] = results
    failed = [
        f"{name}[{index}]"
        for name, group in segments.items()
        for index, row in enumerate(group)
        if row["status"] in ("failed", "incomplete")
    ]
    roots = {
        name: command["output_root"]
        for name, group in commands.items()
        for command in group
    }
    return {
        "schema": "automation_closed_loop_execution_v1",
        "status": "blocked" if failed else "completed",
        "technical_failures": failed,
        "readiness": readiness,
        "start_qualification": qualification,
        "segments": segments,
        "candidate_roots": sorted(set(roots.values())),
        "resume_note": "Re-run with --resume-evaluation; completed segments are skipped.",
    }
