"""Evaluation orchestration, Baseline Registry and promotion recommendation.

Phase C reads existing logs and reports; it never launches mGBA, never reruns a
valid historical baseline, and never changes the Champion pointer.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Iterable

from . import common

PROMOTION_RULES_PATH = common.CONFIG_DIR / "promotion_rules_v1.json"
EVAL_ROOT = common.SUPERVISED_DIR / "stage6" / "evaluation"
DEFAULT_BASELINE_ROOTS = [
    EVAL_ROOT / "normal_start_closed_loop",
    EVAL_ROOT / "peach_racing_closed_loop",
    EVAL_ROOT / "peach_racing_closed_loop_confirm",
    EVAL_ROOT / "closed_loop",
]
OFFLINE_REPORTS = [
    EVAL_ROOT / "offline_comparison.json",
    EVAL_ROOT / "peach_racing_offline.json",
]
NORMAL_START_CLASSES = ("standing_grid", "rolling_start", "local_segment")


def load_promotion_rules(path: str | Path = PROMOTION_RULES_PATH) -> dict[str, Any]:
    payload = common.read_json(path)
    payload["_rules_sha256"] = common.sha256_file(path)
    return payload


def _baseline_registry(runtime: dict[str, Any]) -> Path:
    return Path(runtime["state_root"]) / "baseline_registry.jsonl"


def _reports_dir(runtime: dict[str, Any], model_id: str) -> Path:
    return Path(runtime["state_root"]).parent / "reports" / model_id


def _display_path(path: str | Path) -> str:
    path = Path(path).resolve()
    try:
        return str(path.relative_to(common.ROOT))
    except ValueError:
        return str(path)


def _read_events(run_dir: Path) -> list[dict[str, Any]]:
    path = run_dir / "events.jsonl"
    if not path.exists():
        return []
    import json

    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            rows.append(parsed)
    return rows


def _validated_states() -> dict[str, dict[str, Any]]:
    """Start-state metadata of the validated evaluation manifest."""
    from . import closed_loop

    config = closed_loop.load_defaults()
    manifest_path = common.resolve_path(
        config["closed_loop"]["normal"]["state_manifest"]
    )
    if not manifest_path.exists():
        return {}
    payload = common.read_json(manifest_path)
    return {
        str(row.get("condition_id")): row
        for row in (payload.get("conditions") or [])
        if row.get("condition_id")
    }


def _start_class(run_dir: Path, manifest: dict[str, Any],
                 events: list[dict[str, Any]]) -> str:
    validated = _validated_states()
    condition_id = str(manifest.get("condition_id") or "")
    case = manifest.get("case") or {}
    case_id = case.get("case_id") if isinstance(case, dict) else None
    if case_id:
        return "abnormal_recovery"
    if condition_id in validated:
        return str(validated[condition_id].get("start_class") or "standing_grid")
    condition_id = str(manifest.get("condition_id") or "")
    text = " ".join([
        condition_id, str(case_id), str(run_dir),
    ]).lower()
    normal_event = next((row for row in events if row.get("type") == "run_start"), None)
    state = (normal_event or {}).get("state") or {}
    if case_id:
        return "abnormal_recovery"
    if "recovery" in text or "tuning" in text or "abnormal" in text:
        return "abnormal_recovery"
    for name in NORMAL_START_CLASSES:
        if name in text:
            return name
    if "normal" in text:
        return "standing_grid"
    if state:
        return "rolling_start" if state.get("speed", 0) else "standing_grid"
    return "unclassified"


def _start_validity(run_dir: Path, manifest: dict[str, Any],
                    events: list[dict[str, Any]], start_class: str) -> dict[str, Any]:
    from src import baseline_eval

    event = next(
        (row for row in events if row.get("type") == "start_state_validation"),
        None,
    )
    actual = (event or {}).get("actual") or {}
    source = "start_state_validation_event"
    if not event:
        run_start = next(
            (row for row in events if row.get("type") == "run_start"), None
        )
        actual = (run_start or {}).get("state") or {}
        source = "run_start_event"
    if not actual:
        return {
            "file_load_validation": "not_available",
            "expected_source": None,
            "mismatches": [],
            "driving_state_fitness": {"status": "not_available", "ok": False},
            "both_checks_passed": False,
        }
    expected = manifest.get("expected_start_telemetry")
    expected_source = "manifest"
    if not expected:
        state_sha = (manifest.get("start_state") or {}).get("sha256")
        for condition in _validated_states().values():
            if state_sha and condition.get("sha256") == state_sha:
                expected = condition.get("telemetry")
                expected_source = "validated_state_manifest"
                break
    file_check = baseline_eval.validate_expected_start_telemetry(actual, expected)
    if start_class in NORMAL_START_CLASSES:
        from stage6_normal_start_analysis import start_state_fitness
        fitness = start_state_fitness(actual, start_class)
        fitness["status"] = "passed" if fitness["ok"] else "failed"
    else:
        fitness = {
            "status": "not_applicable",
            "ok": True,
            "failures": [],
            "checked": {"start_class": start_class},
        }
    return {
        "file_load_validation": file_check["status"],
        "expected_source": expected_source,
        "actual_source": source,
        "mismatches": file_check.get("mismatches", []),
        "driving_state_fitness": fitness,
        "both_checks_passed": (
            file_check["status"] == "passed" and bool(fitness["ok"])
        ),
    }


def _protocol_details(run_dir: Path) -> dict[str, Any]:
    text = str(run_dir).lower()
    if "normal_start" in text:
        path = EVAL_ROOT / "normal_start_protocol.json"
    elif "peach" in text or "closed_loop" in text:
        path = EVAL_ROOT / "peach_racing_protocol.json"
    else:
        path = common.SUPERVISED_DIR / "evaluation_calibration.json"
    payload = common.read_json(path) if path.exists() else {}
    runtime = dict(payload.get("runtime") or {})
    anomalies = payload.get("anomaly_rules") or payload.get("first_abnormal_event") or {}
    return {
        "protocol": _display_path(path) if path.exists() else None,
        "protocol_sha256": common.sha256_file(path) if path.exists() else None,
        "action_space": [1, 17, 33],
        "decision_interval": runtime.get("decision_frames", 4),
        "steering_limiter": (
            runtime.get("steering_limiter")
            or runtime.get("steering_limiter_seconds")
        ),
        "finish_rule": runtime.get("official_finish_rule")
        or payload.get("official_finish"),
        "budget": {
            key: value for key, value in runtime.items()
            if key.startswith("max_")
        },
        "anomaly_rule_version": (
            anomalies.get("version")
            or anomalies.get("basis")
            or payload.get("schema")
        ),
        "runtime_config_sha": common.sha256_payload(runtime),
    }


def _infer_track(run_dir: Path) -> str:
    text = str(run_dir).lower()
    if "riverside" in text:
        return "Riverside Park"
    return "Peach Circuit"


def _iter_run_rows(roots: Iterable[str | Path] | None,
                   expected_model_sha: str | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for root in roots or []:
        root = Path(root)
        if not root.exists():
            continue
        for summary_path in sorted(root.rglob("summary.json")):
            run_dir = summary_path.parent
            manifest_path = run_dir / "manifest.json"
            if not manifest_path.exists():
                continue
            summary = common.read_json(summary_path)
            manifest = common.read_json(manifest_path)
            model_sha = (manifest.get("checkpoint") or {}).get("sha256")
            if expected_model_sha and model_sha != expected_model_sha:
                continue
            events = _read_events(run_dir)
            start_class = _start_class(run_dir, manifest, events)
            validity = _start_validity(run_dir, manifest, events, start_class)
            case = manifest.get("case") or {}
            case_id = case.get("case_id") if isinstance(case, dict) else None
            rows.append({
                "run_dir": str(run_dir.resolve()),
                "run_id": summary.get("run_id") or run_dir.name,
                "model_sha256": model_sha,
                "state_sha256": (manifest.get("start_state") or {}).get("sha256"),
                "condition_id": manifest.get("condition_id"),
                "case_id": case_id,
                "track": _infer_track(run_dir),
                "start_class": start_class,
                "start_validity": validity,
                "summary": summary,
                "events_path": str((run_dir / "events.jsonl").resolve()),
                "log_paths": sorted(
                    _display_path(path) for path in (
                        run_dir / "events.jsonl",
                        run_dir / "summary.json",
                        manifest_path,
                    ) if path.exists()
                ),
                **_protocol_details(run_dir),
            })
    return rows


def import_baselines(runtime: dict[str, Any],
                     roots: Iterable[str | Path] | None = None) -> dict[str, Any]:
    """Build the append-only Baseline Registry from existing run evidence only."""
    source_roots = list(roots or DEFAULT_BASELINE_ROOTS)
    rows = _iter_run_rows(source_roots)
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = common.sha256_payload([
            row["model_sha256"], row["track"], row["state_sha256"],
            row["start_class"], row["runtime_config_sha"],
            row["decision_interval"], row["finish_rule"],
            row["anomaly_rule_version"],
        ])
        groups[key].append(row)
    entries: list[dict[str, Any]] = []
    for key, group in sorted(groups.items()):
        first = group[0]
        entries.append({
            "entry_id": key,
            "baseline_id": f"baseline_{key[:16]}",
            "schema": "automation_baseline_v1",
            "model_sha256": first["model_sha256"],
            "track": first["track"],
            "state_sha256": first["state_sha256"],
            "start_class": first["start_class"],
            "start_validity": [row["start_validity"] for row in group],
            "action_space": first["action_space"],
            "decision_interval": first["decision_interval"],
            "runtime_config_sha": first["runtime_config_sha"],
            "steering_limiter": first["steering_limiter"],
            "finish_rule": first["finish_rule"],
            "budget": first["budget"],
            "anomaly_rule_version": first["anomaly_rule_version"],
            "protocol": first["protocol"],
            "protocol_sha256": first["protocol_sha256"],
            "log_paths": sorted({path for row in group for path in row["log_paths"]}),
            "repeats": len(group),
            "scope_note": "historical evidence only; no simulator run was started",
            "created_at": common.now_iso(),
        })
    registry = _baseline_registry(runtime)
    existing = [
        row for row in common.load_jsonl(registry)
        if row.get("status") != "invalidated"
    ]
    known_logs = {tuple(row.get("log_paths") or []) for row in existing}
    entries = [
        entry for entry in entries
        if tuple(entry["log_paths"]) not in known_logs
    ]
    added = common.append_jsonl_unique(registry, entries)
    return {
        "schema": "automation_baseline_import_v1",
        "registry": str(registry),
        "source_roots": [_display_path(path) for path in source_roots],
        "runs_seen": len(rows),
        "baselines_total": len(common.load_jsonl(registry)),
        "baselines_added": added,
        "reused_existing": True,
    }


def reuse_offline(model_sha256: str | None) -> dict[str, Any]:
    """Reuse frozen historical offline reports; never recompute a valid baseline."""
    matched: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    for path in OFFLINE_REPORTS:
        if not path.exists():
            continue
        report = common.read_json(path)
        sources.append({
            "path": _display_path(path),
            "sha256": common.sha256_file(path),
            "schema": report.get("schema"),
        })
        for name, row in (report.get("models") or {}).items():
            if model_sha256 and row.get("checkpoint_sha256") != model_sha256:
                continue
            matched.append({
                "model_name": name,
                "source": _display_path(path),
                "checkpoint": row.get("checkpoint"),
                "checkpoint_sha256": row.get("checkpoint_sha256"),
                "splits": row.get("splits") or {},
            })
    return {
        "status": "reused" if matched else "missing",
        "model_sha256": model_sha256,
        "sources": sources,
        "baseline": matched,
    }


def evaluate_offline(checkpoint: str | Path, report_dir: Path,
                     model_id: str) -> dict[str, Any]:
    """Compute candidate offline metrics with the existing frozen Stage 6 rules."""
    import torch
    import stage6_offline_eval as offline
    import stage6_peach_offline_eval as peach_offline
    from src import model

    checkpoint = Path(checkpoint)
    device = torch.device("cpu")
    network, class_masks, payload = model.load_checkpoint(checkpoint, device=device)
    splits = offline.build_splits()
    model_row: dict[str, Any] = {
        "checkpoint": _display_path(checkpoint),
        "checkpoint_sha256": offline.sha256(checkpoint),
        "initialized_from": (payload.get("training") or {}).get("resumed_from"),
        "splits": {},
    }
    for split_name, runs in splits.items():
        metrics = offline.evaluate_runs(network, class_masks, runs, device)
        predicted, boundaries = peach_offline.predicted_sequence(
            network, class_masks, runs, device
        )
        metrics["predicted_sequence"] = peach_offline.switch_metrics(
            predicted, boundaries
        )
        model_row["splits"][split_name] = metrics
    report = {
        "schema": "automation_offline_evaluation_v1",
        "model_id": model_id,
        "data_usage": "offline_evaluation_not_training",
        "selection_split": "racing_validation",
        "stage4_validation_and_test": "auxiliary_regression_only_not_for_selection",
        "models": {model_id: model_row},
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    target = report_dir / "offline.json"
    common.write_json_atomic(target, report)
    return {
        "status": "computed",
        "report": str(target),
        "candidate": model_row,
    }


def _finish_success(row: dict[str, Any]) -> bool:
    summary = row["summary"]
    return bool(summary.get("official_finish") or summary.get("lap3_crossing"))


def _recovery_success(row: dict[str, Any]) -> bool:
    recovery = row["summary"].get("recovery") or {}
    return recovery.get("status") == "success"


def _finish_seconds(row: dict[str, Any]) -> float | None:
    summary = row["summary"]
    value = summary.get("official_game_time_seconds")
    if isinstance(value, (int, float)):
        return float(value)
    finish = summary.get("official_finish") or {}
    raw = finish.get("game_time_raw")
    return float(raw) * 0.01 if isinstance(raw, (int, float)) else None


def _bucket_rows(rows: list[dict[str, Any]], bucket: str) -> list[dict[str, Any]]:
    if bucket == "normal":
        return [row for row in rows if row["start_class"] in NORMAL_START_CLASSES]
    if bucket == "recovery":
        return [row for row in rows if row["start_class"] == "abnormal_recovery"]
    if bucket == "racing":
        return [row for row in rows if row["start_class"] in NORMAL_START_CLASSES]
    return []


def _paired_counts(candidate: list[dict[str, Any]], baseline: list[dict[str, Any]],
                   bucket: str) -> dict[str, Any]:
    grouped: dict[tuple[Any, ...], dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: {"candidate": [], "baseline": []}
    )
    def pair_key(row: dict[str, Any]) -> tuple[Any, ...]:
        if bucket == "recovery":
            return (row["state_sha256"], row["case_id"])
        return (row["state_sha256"], row["condition_id"])

    for row in candidate:
        grouped[pair_key(row)]["candidate"].append(row)
    for row in baseline:
        grouped[pair_key(row)]["baseline"].append(row)
    improvements = regressions = comparable = 0
    second_improvements = second_regressions = 0
    for pair in grouped.values():
        if not pair["candidate"] or not pair["baseline"]:
            continue
        comparable += 1
        if bucket == "racing":
            candidate_seconds = [
                value for value in map(_finish_seconds, pair["candidate"])
                if value is not None
            ]
            baseline_seconds = [
                value for value in map(_finish_seconds, pair["baseline"])
                if value is not None
            ]
            if candidate_seconds and baseline_seconds:
                delta = mean(candidate_seconds) - mean(baseline_seconds)
                improvements += int(delta < 0)
                regressions += int(delta > 0)
                second_improvements = improvements
                second_regressions = regressions
            continue
        score = _recovery_success if bucket == "recovery" else _finish_success
        if any(map(score, pair["candidate"])) and not any(map(score, pair["baseline"])):
            improvements += 1
        if any(map(score, pair["baseline"])) and not any(map(score, pair["candidate"])):
            regressions += 1
    return {
        "paired_conditions": comparable,
        "primary_improvements": improvements,
        "primary_regressions": regressions,
        "seconds_improvements": second_improvements,
        "seconds_regressions": second_regressions,
    }


def collect_closed_loop(runtime: dict[str, Any], candidate_roots: Iterable[str | Path],
                        candidate_model_sha: str | None,
                        baseline_model_sha: str | None,
                        baseline_roots: Iterable[str | Path] | None = None
                        ) -> dict[str, Any]:
    """Aggregate existing candidate runs against historical baseline runs."""
    candidate_rows = _iter_run_rows(candidate_roots, candidate_model_sha)
    baseline_rows = [
        row for row in _iter_run_rows(
            list(baseline_roots or DEFAULT_BASELINE_ROOTS), baseline_model_sha
        )
        if row["start_validity"]["both_checks_passed"]
    ]
    validity = {
        "checked": len(candidate_rows),
        "passed": sum(
            row["start_validity"]["both_checks_passed"] for row in candidate_rows
        ),
        "failures": [
            {"run_id": row["run_id"], "start_validity": row["start_validity"]}
            for row in candidate_rows
            if not row["start_validity"]["both_checks_passed"]
        ],
    }
    def bucket_summary(c_rows: list[dict[str, Any]],
                       b_rows: list[dict[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for bucket in ("normal", "recovery", "racing"):
            candidate = _bucket_rows(c_rows, bucket)
            baseline = _bucket_rows(b_rows, bucket)
            score = _recovery_success if bucket == "recovery" else _finish_success
            seconds = [
                value for value in map(_finish_seconds, candidate) if value is not None
            ]
            out[bucket] = {
                "candidate": {
                    "attempts": len(candidate),
                    "successes": sum(map(score, candidate)),
                    "mean_official_game_time_seconds": mean(seconds) if seconds else None,
                },
                "baseline": {
                    "attempts": len(baseline),
                    "successes": sum(map(score, baseline)),
                },
                "paired": _paired_counts(candidate, baseline, bucket),
            }
        return out

    buckets = bucket_summary(candidate_rows, baseline_rows)
    by_track: dict[str, Any] = {}
    for track in sorted({row["track"] for row in candidate_rows + baseline_rows}):
        by_track[track] = bucket_summary(
            [row for row in candidate_rows if row["track"] == track],
            [row for row in baseline_rows if row["track"] == track],
        )
    return {
        "schema": "automation_closed_loop_evidence_v1",
        "status": "completed" if candidate_rows else "not_run",
        "candidate_model_sha256": candidate_model_sha,
        "baseline_model_sha256": baseline_model_sha,
        "start_validity": validity,
        "buckets": buckets,
        "by_track": by_track,
        "method_note": "Existing run logs only; no mGBA session was started.",
    }


def _offline_comparison(offline: dict[str, Any]) -> dict[str, Any]:
    candidate = offline.get("candidate") if offline else None
    baselines = offline.get("baseline") if offline else []
    if not candidate or not baselines:
        return {"status": "missing"}
    candidate_split = (candidate.get("splits") or {}).get("racing_validation")
    baseline_split = (baselines[0].get("splits") or {}).get("racing_validation")
    if not candidate_split or not baseline_split:
        return {"status": "missing"}
    deltas = {
        name: float(candidate_split[name]) - float(baseline_split[name])
        for name in ("accuracy", "macro_recall")
        if isinstance(candidate_split.get(name), (int, float))
        and isinstance(baseline_split.get(name), (int, float))
    }
    return {"status": "compared", "deltas": deltas}


def recommend(runtime: dict[str, Any], model_id: str,
              offline: dict[str, Any] | None,
              closed_loop: dict[str, Any] | None,
              rules: dict[str, Any] | None = None) -> dict[str, Any]:
    rules = rules or load_promotion_rules()
    requirements = rules["evidence_requirements"]
    reasons: list[str] = []
    offline_comparison = _offline_comparison(offline or {})
    if offline_comparison["status"] != "compared":
        reasons.append("candidate or comparable baseline offline evidence missing")
    else:
        tolerance = float(requirements["offline_max_metric_regression"])
        if any(value < -tolerance for value in offline_comparison["deltas"].values()):
            reasons.append("offline non-regression threshold exceeded")

    evidence = closed_loop or {"status": "not_run", "buckets": {}, "start_validity": {}}
    if evidence.get("status") != "completed":
        reasons.append("no candidate closed-loop evidence")
    validity = evidence.get("start_validity") or {}
    checked = int(validity.get("checked", 0))
    passed = int(validity.get("passed", 0))
    pass_rate = passed / checked if checked else 0.0
    required_rate = float(requirements["start_validity_pass_rate"])
    if not checked or pass_rate < required_rate:
        reasons.append("start validity requirement not met")

    buckets = evidence.get("buckets") or {}
    max_regressions = int(requirements["max_paired_regressions"])
    comparable = any(
        int((bucket.get("paired") or {}).get("paired_conditions", 0)) > 0
        for bucket in buckets.values()
    )
    if not comparable:
        reasons.append("no paired candidate/baseline comparison")
    recovery_regression = int(
        ((buckets.get("recovery") or {}).get("paired") or {}).get(
            "primary_regressions", 0
        )
    ) > max_regressions
    if recovery_regression:
        reasons.append("recovery capability regressed")

    primary = False
    for bucket_name in ("normal", "racing"):
        paired = (buckets.get(bucket_name) or {}).get("paired") or {}
        candidate_attempts = int(
            (buckets.get(bucket_name) or {}).get("candidate", {}).get("attempts", 0)
        )
        baseline_attempts = int(
            (buckets.get(bucket_name) or {}).get("baseline", {}).get("attempts", 0)
        )
        enough = (
            candidate_attempts >= int(requirements["min_valid_attempts_per_side"])
            and baseline_attempts >= int(requirements["min_valid_attempts_per_side"])
            and int(paired.get("paired_conditions", 0)) >= int(
                requirements["min_paired_conditions"]
            )
        )
        if (enough
                and int(paired.get("primary_improvements", 0))
                >= int(requirements["min_paired_improvements"])
                and int(paired.get("primary_regressions", 0)) <= max_regressions):
            primary = True

    if reasons:
        decision = "inconclusive"
    elif primary and not recovery_regression:
        decision = "promote"
    else:
        decision = "retain"
    return {
        "schema": "automation_promotion_recommendation_v1",
        "model_id": model_id,
        "baseline_ids": [
            entry["baseline_id"]
            for entry in common.load_jsonl(_baseline_registry(runtime))
            if entry.get("status") != "invalidated"
            and entry.get("start_validity")
            and all(item.get("both_checks_passed") for item in entry["start_validity"])
        ],
        "decision": decision,
        "reasons": reasons,
        "offline_comparison": offline_comparison,
        "per_track_results": (closed_loop or {}).get("by_track", {}),
        "start_validity_pass_rate": pass_rate,
        "primary_positive_evidence": primary,
        "rule_version": rules.get("config_version"),
        "rules_sha256": rules.get("_rules_sha256"),
        "needs_human_confirmation": bool(rules.get("needs_human_confirmation", True)),
        "promotion_note": "This recommendation never changes the Champion registry.",
    }


def reanalyze_existing(run_roots: Iterable[str | Path], output_dir: Path) -> dict[str, Any]:
    """Rebuild reports from historical events.jsonl; no simulator interaction."""
    from src import baseline_eval

    summary_paths = []
    for root in run_roots or []:
        root = Path(root)
        if root.exists():
            summary_paths.append(str(root))
    summaries = baseline_eval.discover_summaries(summary_paths)
    output_dir.mkdir(parents=True, exist_ok=True)
    report = baseline_eval.build_reports(summaries, output_dir)
    return {
        "schema": "automation_baseline_reanalysis_v1",
        "summaries": len(summaries),
        "report": str(output_dir / "baseline_report.json"),
        "report_schema": report.get("schema"),
        "reran_simulator": False,
    }


def from_posttrain(result: dict[str, Any], runtime: dict[str, Any],
                   closed_loop_roots: Iterable[str | Path] | None = None,
                   baseline_roots: Iterable[str | Path] | None = None,
                   run_offline: bool = False,
                   rules: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build the Phase C report for a Phase B post-training result."""
    rules = rules or load_promotion_rules()
    model_id = result["model_id"]
    report_dir = _reports_dir(runtime, model_id)
    baseline_import = import_baselines(runtime, baseline_roots)
    manifest_path = result.get("manifest")
    manifest = (
        common.read_json(manifest_path)
        if not result.get("dry_run") and manifest_path and Path(manifest_path).exists()
        else None
    )
    parent_sha = (
        (result.get("parent") or {}).get("sha256")
        or (manifest or {}).get("parent_sha256")
    )
    offline = reuse_offline(parent_sha)

    candidate_sha: str | None = None
    closed_loop: dict[str, Any] = {
        "schema": "automation_closed_loop_evidence_v1",
        "status": "not_run",
        "reason": "dry_run; no candidate checkpoint" if result.get("dry_run")
        else "no candidate closed-loop run root supplied",
        "buckets": {},
        "start_validity": {"checked": 0, "passed": 0, "failures": []},
    }
    if not result.get("dry_run") and manifest is not None:
        candidate_sha = manifest.get("candidate_model_sha256")
        offline["candidate"] = None
        offline_path = report_dir / "offline.json"
        if run_offline:
            offline.update(evaluate_offline(
                manifest["best_checkpoint"], report_dir, model_id
            ))
        elif offline_path.exists():
            cached = common.read_json(offline_path)
            offline["candidate"] = (cached.get("models") or {}).get(model_id)
            offline["status"] = "reused_cached_candidate"
        closed_loop = collect_closed_loop(
            runtime,
            closed_loop_roots or [],
            candidate_sha,
            parent_sha,
            baseline_roots,
        )

    recommendation = recommend(runtime, model_id, offline, closed_loop, rules)
    report = {
        "schema": "automation_evaluation_report_v1",
        "model_id": model_id,
        "dry_run": bool(result.get("dry_run")),
        "parent": result.get("parent"),
        "composition": result.get("composition"),
        "baseline_import": baseline_import,
        "offline": offline,
        "closed_loop": closed_loop,
        "recommendation": recommendation,
        "created_at": common.now_iso(),
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    evaluation_path = report_dir / "evaluation.json"
    common.write_json_atomic(evaluation_path, report)
    common.write_json_atomic(
        report_dir / "recommendation.json", recommendation
    )
    if not result.get("dry_run") and result.get("manifest"):
        from . import train
        train.mark_evaluated(
            runtime, model_id, evaluation_path, recommendation["decision"]
        )
    return {
        "schema": "automation_evaluation_result_v1",
        "report": str(report_dir / "evaluation.json"),
        "recommendation": str(report_dir / "recommendation.json"),
        "decision": recommendation["decision"],
        "needs_human_confirmation": recommendation["needs_human_confirmation"],
        "baseline_import": baseline_import,
    }
