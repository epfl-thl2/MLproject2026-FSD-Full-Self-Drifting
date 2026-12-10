"""End-to-end Post-training Pipeline orchestration with resumable task state."""

from __future__ import annotations

import copy
from argparse import Namespace
from pathlib import Path
from typing import Any

from . import closed_loop, common, evaluate, train


def _job_dir(runtime: dict[str, Any]) -> Path:
    return Path(runtime["state_root"]) / "jobs"


def job_path(runtime: dict[str, Any], model_id: str) -> Path:
    return _job_dir(runtime) / f"{model_id}.json"


def load_job(runtime: dict[str, Any], model_id: str) -> dict[str, Any] | None:
    path = job_path(runtime, model_id)
    return common.read_json(path) if path.exists() else None


def write_job(runtime: dict[str, Any], job: dict[str, Any]) -> Path:
    path = job_path(runtime, job["model_id"])
    job["updated_at"] = common.now_iso()
    common.write_json_atomic(path, job)
    return path


def new_job(args, runtime: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": "automation_pipeline_job_v1",
        "model_id": args.model_id,
        "status": "pending",
        "request": {
            key: value for key, value in vars(args).items()
            if key != "action"
        },
        "steps": {
            name: {"status": "pending"}
            for name in ("posttrain", "offline", "closed_loop", "report")
        },
        "artifacts": {},
        "created_at": common.now_iso(),
    }


def _set_step(job: dict[str, Any], name: str, status: str, **fields: Any) -> None:
    row = dict(job["steps"].get(name) or {})
    row.update({"status": status, **fields})
    job["steps"][name] = row


def _latest_dataset_version(runtime: dict[str, Any]) -> str:
    path = Path(runtime["state_root"]) / "dataset_state.json"
    if not path.exists():
        raise ValueError("No dataset state; run Play & Collect first")
    return str(common.read_json(path)["dataset_version"])


def resolved_args(args, runtime: dict[str, Any]) -> Namespace:
    resolved = copy.copy(args)
    defaults = closed_loop.load_defaults()
    if not getattr(resolved, "track", None):
        resolved.track = list(defaults["default_tracks"])
    if not getattr(resolved, "profile", None):
        resolved.profile = defaults["default_profile"]
    if not getattr(resolved, "parent", None):
        resolved.parent = defaults["default_parent"]
    if not getattr(resolved, "val_data", None):
        resolved.val_data = list(defaults.get("validation_data", []))
    if not getattr(resolved, "pool_version", None) and defaults.get(
        "dataset_version"
    ) == "latest":
        resolved.pool_version = _latest_dataset_version(runtime)
    return resolved


def _candidate_checkpoint(result: dict[str, Any]) -> str | None:
    manifest_path = result.get("manifest")
    if manifest_path and Path(manifest_path).exists():
        return str(common.read_json(manifest_path)["best_checkpoint"])
    return None


def _run_evaluation(job: dict[str, Any], args, runtime: dict[str, Any],
                    result: dict[str, Any],
                    defaults: dict[str, Any]) -> dict[str, Any]:
    model_id = job["model_id"]
    report_dir = Path(runtime["state_root"]).parent / "reports" / model_id
    checkpoint = _candidate_checkpoint(result)
    offline_cfg = defaults.get("offline") or {}
    offline_summary: dict[str, Any] | None = None
    if getattr(args, "skip_offline", False) or not offline_cfg.get("enabled", True):
        _set_step(job, "offline", "skipped", reason="disabled")
    elif job["steps"]["offline"]["status"] == "completed":
        _set_step(job, "offline", "skipped", reason="already_completed")
    else:
        try:
            from . import evaluate as evaluate_module
            offline_summary = evaluate_module.evaluate_offline(
                checkpoint, report_dir, model_id
            )
            _set_step(
                job, "offline", "completed",
                report=offline_summary.get("report"),
            )
        except Exception as error:
            _set_step(job, "offline", "failed", error=str(error))
            raise

    closed_cfg = defaults.get("closed_loop") or {}
    execution: dict[str, Any] | None = None
    if getattr(args, "skip_closed_loop", False) or not closed_cfg.get("enabled", True):
        _set_step(job, "closed_loop", "skipped", reason="disabled")
    elif job["steps"]["closed_loop"]["status"] == "completed":
        _set_step(job, "closed_loop", "skipped", reason="already_completed")
    else:
        execution = closed_loop.run_all(
            runtime, model_id, checkpoint, defaults
        )
        job["artifacts"]["closed_loop_execution"] = execution
        if execution["status"] == "completed":
            _set_step(job, "closed_loop", "completed")
        else:
            _set_step(
                job, "closed_loop", "failed",
                reason=execution.get("reason"),
                technical_failures=execution.get("technical_failures", []),
            )

    default_root = closed_loop.output_root(model_id, defaults)
    candidate_roots = (execution or {}).get("candidate_roots") or [
        str(default_root / "normal"), str(default_root / "recovery")
    ]
    if getattr(args, "closed_loop_root", None):
        candidate_roots = list(args.closed_loop_root)
    from . import evaluate as evaluate_module
    evaluation = evaluate_module.from_posttrain(
        result,
        runtime,
        closed_loop_roots=candidate_roots,
        baseline_roots=getattr(args, "baseline_root", None),
        run_offline=False,
    )
    job["artifacts"]["evaluation"] = evaluation
    if job["artifacts"].get("closed_loop_execution"):
        evaluation["closed_loop_execution"] = job["artifacts"]["closed_loop_execution"]
    _set_step(job, "report", "completed", report=evaluation["report"])
    return evaluation


def run(args, runtime: dict[str, Any] | None = None) -> dict[str, Any]:
    runtime = runtime or common.load_runtime(getattr(args, "runtime", None))
    args = resolved_args(args, runtime)
    defaults = closed_loop.load_defaults()
    job = load_job(runtime, args.model_id) or new_job(args, runtime)
    job["status"] = "running"
    write_job(runtime, job)

    if getattr(args, "dry_run", False):
        try:
            result = train.run(args, runtime)
            evaluation = evaluate.from_posttrain(result, runtime, run_offline=False)
            job["artifacts"]["posttrain_result"] = result
            job["artifacts"]["evaluation"] = evaluation
            _set_step(job, "posttrain", "completed", plan=result["plan"])
            _set_step(job, "offline", "skipped", reason="dry_run")
            _set_step(job, "closed_loop", "skipped", reason="dry_run")
            _set_step(job, "report", "completed", report=evaluation["report"])
            job["status"] = "dry_run"
            write_job(runtime, job)
            return {
                "schema": "automation_pipeline_result_v1",
                "status": "dry_run",
                "model_id": args.model_id,
                "plan": result["plan"],
                "composition": result["composition"],
                "evaluation": evaluation,
                "resume_command": None,
            }
        except Exception as error:
            _set_step(job, "posttrain", "failed", error=str(error))
            job["status"] = "failed"
            write_job(runtime, job)
            return {
                "schema": "automation_pipeline_result_v1",
                "status": "failed",
                "error": str(error),
                "model_id": args.model_id,
            }

    try:
        if job["steps"]["posttrain"]["status"] == "completed":
            result = job["artifacts"]["posttrain_result"]
            _set_step(job, "posttrain", "skipped", reason="already_completed")
        else:
            result = train.run(args, runtime)
            job["artifacts"]["posttrain_result"] = result
            _set_step(job, "posttrain", "completed", manifest=result.get("manifest"))
            write_job(runtime, job)
        evaluation = _run_evaluation(job, args, runtime, result, defaults)
        blocked = job["steps"]["closed_loop"]["status"] == "failed"
        job["status"] = "blocked" if blocked else "completed"
        write_job(runtime, job)
        return {
            "schema": "automation_pipeline_result_v1",
            "status": job["status"],
            "model_id": args.model_id,
            "candidate_dir": result.get("candidate_dir"),
            "manifest": result.get("manifest"),
            "evaluation": evaluation,
            "resume_command": (
                f"python -m automation.posttrain_eval --action resume-evaluation --model-id {args.model_id}"
                if blocked else None
            ),
        }
    except Exception as error:
        job["status"] = "failed"
        write_job(runtime, job)
        return {
            "schema": "automation_pipeline_result_v1",
            "status": "failed",
            "error": str(error),
            "model_id": args.model_id,
            "resume_command": (
                f"python -m automation.posttrain_eval --action resume-evaluation --model-id {args.model_id}"
            ),
        }


def resume(model_id: str, runtime: dict[str, Any]) -> dict[str, Any]:
    """Resume an interrupted full run using the persisted original request."""
    job = load_job(runtime, model_id)
    if job is None:
        raise ValueError(f"No pipeline job for {model_id}")
    request = dict(job["request"])
    request.update({"action": "run", "dry_run": False, "model_id": model_id})
    return run(Namespace(**request), runtime)


def resume_evaluation(model_id: str, runtime: dict[str, Any]) -> dict[str, Any]:
    job = load_job(runtime, model_id)
    if job is None:
        raise ValueError(f"No pipeline job for {model_id}")
    if job["steps"]["posttrain"]["status"] != "completed":
        raise ValueError(f"Cannot resume evaluation before post-training: {model_id}")
    request = dict(job["request"])
    request.update({
        "action": "run", "dry_run": False, "model_id": model_id,
    })
    args = Namespace(**request)
    defaults = closed_loop.load_defaults()
    result = job["artifacts"]["posttrain_result"]
    evaluation = _run_evaluation(job, args, runtime, result, defaults)
    blocked = job["steps"]["closed_loop"]["status"] == "failed"
    job["status"] = "blocked" if blocked else "completed"
    write_job(runtime, job)
    return {
        "schema": "automation_pipeline_result_v1",
        "status": job["status"],
        "model_id": model_id,
        "evaluation": evaluation,
        "resume_command": (
            f"python -m automation.posttrain_eval --action resume-evaluation --model-id {model_id}"
            if blocked else None
        ),
    }


def status(runtime: dict[str, Any], model_id: str | None = None) -> dict[str, Any]:
    profiles = train.load_profiles()
    champion = train.ensure_champion_registry(profiles, runtime)
    latest = common.latest_by_key(train._model_registry(runtime), "model_id")
    candidates = [
        {
            "model_id": row["model_id"],
            "status": row.get("status"),
            "checkpoint": row.get("checkpoint"),
            "decision": row.get("evaluation_decision"),
        }
        for row in latest.values() if row.get("role") == "Candidate"
    ]
    jobs: list[dict[str, Any]] = []
    directory = _job_dir(runtime)
    if directory.exists():
        for path in sorted(directory.glob("*.json")):
            row = common.read_json(path)
            if model_id and row.get("model_id") != model_id:
                continue
            jobs.append({
                "model_id": row.get("model_id"),
                "status": row.get("status"),
                "steps": row.get("steps"),
            })
    return {
        "schema": "automation_pipeline_status_v1",
        "champion": champion,
        "candidates": candidates,
        "jobs": jobs,
    }


def promote(model_id: str, runtime: dict[str, Any], approved: bool) -> dict[str, Any]:
    result = train.record_promotion(runtime, model_id, approved=approved)
    job = load_job(runtime, model_id)
    if job is not None:
        job["status"] = "promoted"
        write_job(runtime, job)
    return {"schema": "automation_promotion_result_v1", **result}


def rollback(model_id: str, runtime: dict[str, Any], approved: bool) -> dict[str, Any]:
    result = train.record_rollback(runtime, model_id, approved=approved)
    job = load_job(runtime, model_id)
    if job is not None:
        job["status"] = "rolled_back"
        write_job(runtime, job)
    return {"schema": "automation_rollback_result_v1", **result}
