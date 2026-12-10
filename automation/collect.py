"""Collection orchestration around the already-accepted PassiveRecorder."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

from . import common
from src import common as sl_common
from src import passive_recorder


def parse_track_overrides(values: list[str] | None) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for value in values or []:
        if "=" not in value:
            raise ValueError(f"Invalid track override {value!r}; use race_id=track")
        race_id, track = value.split("=", 1)
        overrides[race_id.strip()] = track.strip()
    return overrides


def _registry_by_name(rules: dict[str, Any], name: str) -> dict[str, Any] | None:
    registry = rules.get("track_registry", {})
    entry = registry.get(name)
    return dict(entry, name=name) if entry else None


def _registry_by_track_id(rules: dict[str, Any], track_id: int) -> dict[str, Any] | None:
    for name, entry in rules.get("track_registry", {}).items():
        if track_id in {int(value) for value in entry.get("track_ids", [])}:
            return dict(entry, name=name)
    return None


def _registry_by_request(rules: dict[str, Any], request: str) -> dict[str, Any] | None:
    if request.isdigit():
        return _registry_by_track_id(rules, int(request))
    return _registry_by_name(rules, request)


def resolve_track_for_race(race_dir: str | Path, rules: dict[str, Any],
                           explicit: str | None = None) -> dict[str, Any]:
    """Resolve one race's track without falling back to Peach's span.

    Evidence: explicit per-race override, passive telemetry track id, checkpoint
    span table, observed-cp conflicts and the calibration registry.  Unknown or
    conflicting evidence is retained as raw data but never auto-trained.
    """
    race_dir = Path(race_dir)
    summary_path = race_dir / "summary.json"
    summary = common.read_json(summary_path) if summary_path.exists() else {}
    evidence: list[str] = []
    span = summary.get("checkpoint_span")
    source = summary.get("checkpoint_span_source") or "unavailable"
    track_id = summary.get("track_id_from_memory")
    conflicts = summary.get("checkpoint_span_conflicts") or []
    if conflicts:
        evidence.append(f"checkpoint_span_conflicts={len(conflicts)}")

    if explicit:
        entry = _registry_by_request(rules, explicit)
        if entry is None:
            return {
                "track_name": "Unknown Track", "track_id": None,
                "checkpoint_span": None, "track_status": "unknown",
                "span_source": "unresolved_override", "calibration_status": "unknown",
                "role": "collection_only", "training_eligible": False,
                "evidence": [f"unrecognised explicit track override {explicit!r}"],
            }
        ids = [int(value) for value in entry.get("track_ids", [])]
        calibration = entry.get("calibration_status", "unknown")
        role = entry.get("role", "collection_only")
        return {
            "track_name": entry["name"],
            "track_id": ids[0] if ids else None,
            "checkpoint_span": entry.get("checkpoint_span"),
            "track_status": "user_confirmed",
            "span_source": "user_override",
            "calibration_status": calibration,
            "role": role,
            "training_eligible": calibration == "verified" and role == "racing",
            "evidence": [f"explicit override {explicit!r}"],
        }

    if source == "default_peach_scope":
        return {
            "track_name": "Unknown Track", "track_id": None,
            "checkpoint_span": None, "track_status": "unknown",
            "span_source": source, "calibration_status": "unknown",
            "role": "collection_only", "training_eligible": False,
            "evidence": ["recorder used the Peach default scope; ignored for track identity"],
        }

    span_to_track = {
        str(key): int(value) for key, value in rules.get("span_to_track_id", {}).items()
    }
    if source == "explicit_override" or source == "observed_cp_override" or conflicts:
        resolved_id = span_to_track.get(str(span))
        if resolved_id is not None:
            entry = _registry_by_track_id(rules, resolved_id) or {}
            evidence.append(f"span {span} maps to track id {resolved_id}")
            status = "confirmed"
            name = entry.get("name") or f"track_{resolved_id}"
        else:
            resolved_id = track_id if isinstance(track_id, int) else None
            status = "uncertain"
            name = f"track_{resolved_id}" if resolved_id is not None else "Unknown Track"
            evidence.append("span/track conflict could not be resolved by calibrated span table")
    elif source == "track_table" and isinstance(track_id, int):
        entry = _registry_by_track_id(rules, track_id)
        expected = entry.get("checkpoint_span") if entry else None
        if expected is not None and expected == span:
            status = "confirmed"
            name = entry["name"]
            evidence.append(f"telemetry track {track_id} and span {span} agree")
        else:
            status = "uncertain"
            name = f"track_{track_id}"
            evidence.append("telemetry track has no matching calibrated span" if entry is None
                            else f"telemetry span {span} differs from registry span {expected}")
        resolved_id = track_id
    else:
        return {
            "track_name": "Unknown Track", "track_id": None,
            "checkpoint_span": None, "track_status": "unknown",
            "span_source": source, "calibration_status": "unknown",
            "role": "collection_only", "training_eligible": False,
            "evidence": evidence + [f"no usable track evidence from {source}"],
        }

    calibration = (
        rules.get("track_registry", {}).get(name, {})
        .get("calibration_status", "unknown")
    )
    role = rules.get("track_registry", {}).get(name, {}).get("role", "collection_only")
    return {
        "track_name": name,
        "track_id": resolved_id,
        "checkpoint_span": span if status == "confirmed" else None,
        "track_status": status,
        "span_source": source,
        "calibration_status": calibration,
        "role": role,
        "training_eligible": (
            status in ("confirmed", "user_confirmed")
            and calibration == "verified"
            and role == "racing"
        ),
        "evidence": evidence,
    }


def write_session_index(session_dir: str | Path, rules: dict[str, Any],
                        track_overrides: dict[str, str] | None = None) -> dict[str, Any]:
    session_dir = Path(session_dir)
    session_summary_path = session_dir / "session_summary.json"
    session_summary = (
        common.read_json(session_summary_path) if session_summary_path.exists() else {}
    )
    race_ids = [str(value) for value in session_summary.get("races", [])]
    if not race_ids:
        race_ids = sorted(
            path.name for path in session_dir.iterdir()
            if path.is_dir() and path.name.startswith("race_")
        )
    screenshot_dir = session_dir / "screenshots"
    screenshot_count = (
        len(list(screenshot_dir.glob("frame_*.png"))) if screenshot_dir.exists() else 0
    )
    races = []
    for race_id in race_ids:
        race_dir = session_dir / race_id
        track = resolve_track_for_race(
            race_dir, rules, (track_overrides or {}).get(race_id)
        )
        raw_hashes = {}
        for name in ("frames.jsonl", "events.jsonl", "summary.json"):
            path = race_dir / name
            raw_hashes[name] = common.sha256_file(path) if path.exists() else None
        race_summary = common.read_json(race_dir / "summary.json") if (
            race_dir / "summary.json").exists() else {}
        races.append({
            "race_id": race_id,
            "race_dir": str(race_dir),
            "raw_sha256": raw_hashes,
            "selection_status": "pending",
            "termination_reason": race_summary.get("termination_reason"),
            "started": race_summary.get("started"),
            **track,
        })
    payload = {
        "schema": "automation_session_index_v1",
        "session_id": session_summary.get("session_id") or session_dir.name,
        "session_dir": str(session_dir),
        "created_at": common.now_iso(),
        "data_source": session_summary.get("data_source", "human_passive_recording"),
        "stopped_by": session_summary.get("stopped_by"),
        "interrupted": bool(session_summary.get("interrupted", False)),
        "screenshot_count": screenshot_count,
        "session_summary_sha256": (
            common.sha256_file(session_summary_path) if session_summary_path.exists() else None
        ),
        "rules_sha256": rules.get("_rules_sha256"),
        "races": races,
    }
    path = common.write_json_atomic(session_dir / "session_index.json", payload)
    return common.read_json(path)


class PipelinePassiveRecorder(passive_recorder.PassiveRecorder):
    """PassiveRecorder with a hook that runs selection at each race boundary."""

    def __init__(self, *args, on_race_finished=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.on_race_finished = on_race_finished

    def _finish_current(self, tracker) -> None:
        super()._finish_current(tracker)
        if self.on_race_finished is not None:
            self.on_race_finished(tracker.race_id)


def run_collection(args, rules: dict[str, Any], runtime: dict[str, Any]) -> dict[str, Any]:
    """Run one passive collection session and select every completed race."""
    from . import select

    overrides = parse_track_overrides(args.track_override)
    lock = common.SimulatorLock(
        runtime["simulator_lock"], owner="play_collect", purpose="human_passive_recording"
    )
    holder: dict[str, PipelinePassiveRecorder] = {}

    def after_race(race_id: str) -> None:
        session_dir = holder["recorder"].session_dir
        write_session_index(session_dir, rules, overrides)
        result = select.process_session(
            session_dir, rules, runtime, track_overrides=overrides
        )
        summary = result["summary"]
        print(
            f"[AUTOMATION] race={race_id} selection done "
            f"samples={summary['samples']} categories={summary['categories']} "
            f"dataset_version={summary['dataset_version'][:12]}",
            flush=True,
        )

    with lock:
        recorder = PipelinePassiveRecorder(
            collection_id=args.collection_id or runtime["default_collection_id"],
            output_root=Path(runtime["raw_root"]),
            port=int(args.port if args.port is not None else runtime["port"]),
            capture_every=int(
                args.capture_every if args.capture_every is not None
                else runtime["capture_every"]
            ),
            max_races=int(args.max_races),
            checkpoint_span=None,
            listen_stdin=True,
            on_race_finished=after_race,
        )
        holder["recorder"] = recorder
        stop_loader = threading.Event()

        def load_lua_when_ready() -> None:
            while not stop_loader.wait(0.05):
                if getattr(recorder, "reader", None) is None:
                    continue
                time.sleep(0.1)
                last_error = None
                for _ in range(3):
                    try:
                        sl_common.automatic.load_mgba_script(recorder.lua_path)
                        sl_common.automatic.focus_mgba()
                        last_error = None
                        break
                    except RuntimeError as error:
                        last_error = error
                        time.sleep(1.0)
                if last_error is not None:
                    print(f"[AUTOMATION] Lua auto-load failed: {last_error}", flush=True)
                return

        loader = None
        if getattr(args, "auto_load_lua", True):
            loader = threading.Thread(target=load_lua_when_ready, daemon=True)
            loader.start()
        try:
            recorder.run(max_seconds=float(args.max_seconds or 0.0))
        finally:
            stop_loader.set()
            if loader is not None:
                loader.join(timeout=2.0)
        session_dir = recorder.session_dir
    index = write_session_index(session_dir, rules, overrides)
    selection = select.process_session(
        session_dir, rules, runtime,
        track_overrides=parse_track_overrides(args.track_override),
    )
    return {
        "schema": "automation_collection_result_v1",
        "session_dir": str(session_dir),
        "session_index": str(session_dir / "session_index.json"),
        "races": len(index["races"]),
        "selection": selection["summary"],
    }
