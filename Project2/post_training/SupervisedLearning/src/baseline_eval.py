"""Closed-loop baseline evaluation without changing the driving policy."""

from __future__ import annotations

import argparse
import copy
import json
import platform
import shutil
import subprocess
import time
from collections import Counter
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from . import common, evaluation, model, steering

DEFAULT_CALIBRATION = Path(__file__).resolve().parents[1] / "evaluation_calibration.json"
_BATCH_ACTIVE = False
_SHARED_READER = None
_CASE_OVERRIDE = None
_CASE_OVERRIDE_SET = False


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate the frozen BC baseline")
    parser.add_argument("--checkpoint", default=str(common.PROJECT_DIR.parent / "SupervisedLearning" / "checkpoints" / "bc_model_v8.pt"))
    parser.add_argument("--state", default=None)
    parser.add_argument("--no-reset", action="store_true",
                        help="Required on macOS after loading the state in mGBA")
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--output-root", default=str(common.LOG_DIR / "baseline"))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--cases", default=None, help="Perturbation cases JSON")
    parser.add_argument("--case-id", default=None)
    parser.add_argument("--batch-all-cases", action="store_true",
                        help="Run a normal episode followed by every case")
    parser.add_argument("--batch-repeats", type=int, default=1)
    parser.add_argument("--state-manifest", default=None,
                        help="Controlled evaluation-state manifest")
    parser.add_argument("--condition-id", default=None,
                        help=argparse.SUPPRESS)
    parser.add_argument("--batch-states-only", action="store_true",
                        help="Run one normal episode for every manifest state")
    parser.add_argument("--no-batch-normal", action="store_true",
                        help="Do not prepend a normal episode to case batches")
    parser.add_argument("--calibration", default=str(DEFAULT_CALIBRATION))
    parser.add_argument("--max-decisions", type=int, default=12000)
    parser.add_argument("--max-game-seconds", type=float, default=900.0,
                        help="Per-race budget measured by the in-game timer")
    parser.add_argument("--max-wall-seconds", type=float, default=1200.0,
                        help="Safety budget measured by Python monotonic time")
    parser.add_argument("--max-seconds", type=float, default=None,
                        help="Deprecated alias for --max-wall-seconds")
    parser.add_argument("--frame-every", type=int, default=30)
    parser.add_argument("--progress-every", type=int, default=15)
    parser.add_argument("--max-steer-seconds", type=float, default=0.3)
    parser.add_argument("--settlement-timeout-frames", type=int, default=600)
    parser.add_argument("--official-finish-states", type=int, nargs="+", default=[4])
    parser.add_argument("--no-wait", action="store_true")
    parser.add_argument("--auto-load-lua", action="store_true",
                        help="Use macOS Accessibility UI automation to load Lua")
    parser.add_argument("--auto-load-state", action="store_true",
                        help="Use macOS UI automation to restore --state before connecting")
    parser.add_argument("--launch-macos", action="store_true",
                        help="Launch a fresh mGBA process with --state before connecting")
    parser.add_argument("--rom", default=None, help="ROM used with --launch-macos")
    parser.add_argument("--mgba", default="/Applications/mGBA.app/Contents/MacOS/mGBA")
    parser.add_argument("--report-only", nargs="*", default=None,
                        help="Build a report from summary files/directories")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    requested = torch.device(name)
    if requested.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return requested


def select_case(args) -> evaluation.PerturbationCase | None:
    if not args.cases:
        if args.case_id:
            raise ValueError("--case-id requires --cases")
        return None
    cases = evaluation.load_cases(args.cases)
    if not args.case_id:
        if len(cases) != 1:
            raise ValueError("Pass --case-id when the case file has multiple cases")
        return cases[0]
    matches = [case for case in cases if case.case_id == args.case_id]
    if not matches:
        raise ValueError(f"Unknown case_id {args.case_id!r}")
    return matches[0]


def batch_plan(args) -> list[evaluation.EvaluationEpisode]:
    """Resolve episode order without loading the model or touching mGBA."""
    if args.batch_states_only:
        if not args.state_manifest:
            raise ValueError("--batch-states-only requires --state-manifest")
        if args.batch_all_cases or args.case_id:
            raise ValueError("State-only batch cannot include perturbation cases")
        return evaluation.build_state_episode_plan(
            evaluation.load_state_conditions(args.state_manifest)
        )
    if not args.batch_all_cases:
        return []
    if not args.cases:
        raise ValueError("--batch-all-cases requires --cases")
    if args.case_id:
        raise ValueError("--case-id cannot be combined with --batch-all-cases")
    cases = evaluation.load_cases(args.cases)
    conditions = (
        evaluation.load_state_conditions(args.state_manifest)
        if args.state_manifest else []
    )
    if conditions:
        cases = [
            replace(
                case,
                state_path=conditions[index % len(conditions)]["state_path"],
            )
            for index, case in enumerate(cases)
        ]
    plan = evaluation.build_episode_plan(
        cases, repeats=args.batch_repeats,
        include_normal=not args.no_batch_normal,
    )
    if conditions:
        condition_by_path = {
            str(Path(row["state_path"]).resolve()): row["condition_id"]
            for row in conditions
        }
        plan = [
            replace(
                episode,
                state_path=(episode.case.state_path if episode.case else None),
                condition_id=(
                    condition_by_path.get(str(Path(episode.case.state_path).resolve()))
                    if episode.case and episode.case.state_path else None
                ),
            )
            for episode in plan
        ]
    return plan


def telemetry(state: dict) -> dict:
    return common.telemetry_snapshot(state)


def save_gray(path: Path, observation: np.ndarray) -> None:
    rgb = np.repeat(observation[:, :, None], 3, axis=2)
    common.observation.save_bmp(path, rgb)


def build_manifest(args, checkpoint: Path, state_path: Path,
                   class_masks: list[int], class_labels: list[str],
                   decision_frames: int,
                   case: evaluation.PerturbationCase | None,
                   calibration: dict) -> dict:
    return {
        "schema": "baseline_evaluation_manifest_v1",
        "created_at": datetime.now().astimezone().isoformat(),
        "checkpoint": {
            "path": str(checkpoint.resolve()),
            "sha256": evaluation.sha256_file(checkpoint),
        },
        "start_state": {
            "path": str(state_path.resolve()),
            "sha256": evaluation.sha256_file(state_path),
            "load_mode": (
                "macos_ui_automation" if args.auto_load_state
                else "manual_before_connect" if args.no_reset else "lua_load"
            ),
        },
        "policy": {
            "class_masks": class_masks,
            "class_labels": class_labels,
            "decision_frames": decision_frames,
            "fps": float(common.FPS),
            "max_steer_seconds": args.max_steer_seconds,
            "unchanged_from_checkpoint": True,
        },
        "finish": {
            "lap3_crossing": "lap == 3",
            "official_finish_state_candidates": args.official_finish_states,
            "settlement_timeout_frames": args.settlement_timeout_frames,
            "rule_status": calibration["official_finish"]["status"],
        },
        "budget": {
            "max_decisions": args.max_decisions,
            "max_game_seconds": args.max_game_seconds,
            "max_wall_seconds": (
                args.max_seconds if args.max_seconds is not None
                else args.max_wall_seconds
            ),
            "game_time_unit": calibration["game_time"]["unit"],
        },
        "calibration": calibration,
        "case": None if case is None else as_case_dict(case),
        "platform": platform.platform(),
        "macos_launch": bool(args.launch_macos),
        "auto_load_lua": bool(args.auto_load_lua),
        "auto_load_state": bool(args.auto_load_state),
        "condition_id": args.condition_id,
    }


def as_case_dict(case: evaluation.PerturbationCase) -> dict:
    payload = dict(case.__dict__)
    if payload.get("drivable_terrain") is not None:
        payload["drivable_terrain"] = list(payload["drivable_terrain"])
    return payload


def _is_real_outcome(run_dir: Path) -> bool:
    """True only if a run_dir holds a genuine race outcome.

    A summary with end_reason 'error' or 'keyboard_interrupt' marks an
    interrupted run (e.g. a Lua disconnect with zero decisions); that is a
    tooling failure, not a real finish/timeout/budget result, so it may be
    re-run to complete the episode. Real outcomes (official_finish_candidate,
    settlement_timeout, max_game_seconds, max_wall_seconds, max_decisions) are
    kept in the denominator and never replaced.
    """
    summary_path = run_dir / "summary.json"
    if not summary_path.exists():
        return False
    try:
        existing = json.loads(summary_path.read_text(encoding="utf-8"))
    except Exception:
        return False
    return existing.get("end_reason") not in (None, "error", "keyboard_interrupt")


def run(args) -> int:
    global _SHARED_READER
    if (platform.system() == "Darwin" and _SHARED_READER is None
            and not args.no_reset and not args.auto_load_state
            and not args.auto_load_lua
            and not _BATCH_ACTIVE):
        print(
            "On macOS, load checkpoints/mgba_start.ss0 in mGBA first and "
            "pass --no-reset; Lua state loading resets the scripting socket.",
            flush=True,
        )
        return 2
    checkpoint = Path(args.checkpoint)
    device = resolve_device(args.device)
    network, class_masks, payload = model.load_checkpoint(checkpoint, device)
    class_labels = payload.get("class_labels") or [
        common.mask_label(mask) for mask in class_masks
    ]
    decision_frames = int(payload.get("decision_frames", common.DECISION_FRAMES))
    if tuple(payload.get("observation_shape", common.OBSERVATION_SHAPE)) != common.OBSERVATION_SHAPE:
        raise ValueError("Checkpoint observation shape differs from the live recorder")
    case = _CASE_OVERRIDE if _CASE_OVERRIDE_SET else select_case(args)
    calibration_path = Path(args.calibration)
    calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
    if case and case.drivable_terrain is None:
        verified_terrain = calibration.get("terrain", {}).get("drivable_values")
        if verified_terrain:
            case = replace(case, drivable_terrain=tuple(verified_terrain))
    state_path = common.resolve_state_path(
        case.state_path if case and case.state_path else args.state
    )
    bridge_state_path = state_path
    if _BATCH_ACTIVE:
        bridge_state_path = common.TMP_DIR / "baseline_runtime.state"
        bridge_state_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(state_path, bridge_state_path)
    if args.launch_macos and _SHARED_READER is None:
        if platform.system() != "Darwin":
            raise ValueError("--launch-macos is only available on macOS")
        if not args.rom:
            raise ValueError("--launch-macos requires --rom")
        subprocess.Popen([
            str(Path(args.mgba).resolve()), "-t", str(state_path.resolve()),
            str(Path(args.rom).resolve()),
        ])
        common.automatic.wait_for_mgba_ui()
    if args.auto_load_state and _SHARED_READER is None:
        if platform.system() != "Darwin":
            raise ValueError("--auto-load-state is only available on macOS")
        common.automatic.load_mgba_state(state_path)
        args.no_reset = True
        time.sleep(0.5)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = args.run_id or (case.case_id if case else f"normal_{stamp}")
    run_dir = Path(args.output_root) / run_id
    if _is_real_outcome(run_dir):
        raise FileExistsError(f"Run directory already has a completed summary: {run_dir}")
    screenshot_dir = run_dir / "screenshots"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    event_path = run_dir / "events.jsonl"
    manifest = build_manifest(
        args, checkpoint, state_path, class_masks, class_labels,
        decision_frames, case, calibration,
    )
    evaluation.write_json(run_dir / "manifest.json", manifest)

    finish = evaluation.FinishTracker(evaluation.FinishConfig(
        official_race_states=tuple(args.official_finish_states),
        settlement_timeout_frames=args.settlement_timeout_frames,
        rule_status=calibration["official_finish"]["status"],
    ))
    limiter = steering.SteeringLimiter.from_class_masks(
        class_masks, args.max_steer_seconds
    )
    if _SHARED_READER is None:
        reader = common.open_bridge(
            state_path=bridge_state_path, port=args.port,
            auto_load_lua=args.auto_load_lua,
        )
        if _BATCH_ACTIVE:
            _SHARED_READER = reader
    else:
        reader = _SHARED_READER
    event_file = event_path.open("w", encoding="utf-8", buffering=1)
    scheduler = None
    recovery = None
    counts = Counter()
    decisions = 0
    segments = 0
    start_wall = time.monotonic()
    last_state = None
    end_reason = "unknown"

    def emit(row: dict) -> None:
        row = dict(row)
        row.setdefault("wall_time", time.time())
        event_file.write(json.dumps(evaluation.json_ready(row), ensure_ascii=False) + "\n")

    def capture_event(event: dict, observation: np.ndarray) -> str:
        name = f"{int(event.get('frame', -1)):09d}_{event['type']}.bmp"
        path = screenshot_dir / name
        save_gray(path, observation)
        event["screenshot"] = str(path)
        return str(path)

    try:
        if not args.no_wait:
            input("Press Enter after mGBA has loaded the generated Lua script: ")
        if args.no_reset:
            state = reader.read()
        else:
            state = common.load_start_state(reader)
        last_state = state
        start_frame = int(state["frame"])
        scheduler = (
            evaluation.PerturbationScheduler(case, start_frame)
            if case else None
        )
        emit({"type": "run_start", "run_id": run_id, "state": telemetry(state)})
        wall_budget = (
            args.max_seconds if args.max_seconds is not None
            else args.max_wall_seconds
        )
        deadline = start_wall + wall_budget
        start_game_time_raw = int(state.get("time", 0) or 0)
        seconds_per_raw = float(calibration["game_time"]["seconds_per_raw_unit"])
        max_game_raw = int(args.max_game_seconds / seconds_per_raw)
        while decisions < args.max_decisions and time.monotonic() < deadline:
            observation = common.capture_observation(reader)
            before = reader.read()
            frame_now = int(before["frame"])
            tensor = torch.from_numpy(observation).to(
                device=device, dtype=torch.float32
            ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
            with torch.inference_mode():
                probabilities = torch.softmax(network(tensor), dim=1).squeeze(0)
                confidence, index_tensor = probabilities.max(dim=0)
            index = int(index_tensor.item())
            predicted_mask = int(class_masks[index])
            limited_mask, steer_override = limiter.apply(predicted_mask, frame_now)
            source, executed_mask, step_frames, control_events = (
                scheduler.choose(frame_now, limited_mask, decision_frames)
                if scheduler else ("model", limited_mask, decision_frames, [])
            )
            if source == "perturbation":
                limiter.reset()
            for control_event in control_events:
                capture_event(control_event, observation)
                emit(control_event)
                if control_event["type"] == "control_return":
                    recovery = evaluation.RecoveryTracker(
                        case=case,
                        release_frame=int(control_event["frame"]),
                        release_lap=before.get("lap"),
                        release_cp=before.get("cp"),
                    )
            frame_start, after = reader.step_keys(
                executed_mask, step_frames, start_frame=frame_now,
                continuous=(source == "model"),
            )
            last_state = after
            segments += 1
            if source == "model" and step_frames == decision_frames:
                decisions += 1
            counts[f"{source}:{common.mask_label(executed_mask)}"] += 1
            row = {
                "type": "control_step",
                "segment": segments,
                "decision": decisions,
                "source": source,
                "frame_start": frame_start,
                "frame_end": after.get("frame"),
                "step_frames": step_frames,
                "predicted_mask": predicted_mask,
                "predicted_label": class_labels[index],
                "requested_mask": case.action_mask if source == "perturbation" else limited_mask,
                "executed_mask": executed_mask,
                "executed_label": common.mask_label(executed_mask),
                "steer_override": bool(steer_override),
                "confidence": float(confidence.item()),
                **telemetry(after),
            }
            emit(row)
            finish_events = finish.update(after)
            post_step_observation = None
            for finish_event in finish_events:
                if post_step_observation is None:
                    post_step_observation = common.capture_observation(reader)
                screenshot = capture_event(finish_event, post_step_observation)
                if finish_event["type"] == "lap3_crossing" and finish.crossing:
                    finish.crossing["screenshot"] = screenshot
                elif finish_event["type"] == "official_finish_candidate" and finish.official:
                    finish.official["screenshot"] = screenshot
                elif finish_event["type"] == "settlement_timeout" and finish.timed_out:
                    finish.timed_out["screenshot"] = screenshot
                emit(finish_event)
            if recovery is not None:
                recovery_events = recovery.update(
                    after,
                    elapsed_frames=int(after["frame"]) - int(frame_start),
                    official_finish=finish.official is not None,
                )
                for recovery_event in recovery_events:
                    if post_step_observation is None:
                        post_step_observation = common.capture_observation(reader)
                    capture_event(recovery_event, post_step_observation)
                    emit(recovery_event)
            if args.frame_every and segments % args.frame_every == 0:
                save_gray(
                    screenshot_dir / f"{int(after['frame']):09d}_periodic.bmp",
                    observation,
                )
            if args.progress_every and segments % args.progress_every == 0:
                print(
                    f"segment={segments} source={source} "
                    f"action={common.mask_label(executed_mask)} "
                    f"lap={after.get('lap')} cp={after.get('cp')} "
                    f"place={after.get('place')} time_raw={after.get('time')}",
                    flush=True,
                )
            if finish.done:
                end_reason = (
                    "official_finish_candidate" if finish.official
                    else "settlement_timeout"
                )
                break
            current_game_raw = int(after.get("time", start_game_time_raw) or 0)
            if current_game_raw - start_game_time_raw >= max_game_raw:
                end_reason = "max_game_seconds"
                break
        else:
            end_reason = (
                "max_decisions" if decisions >= args.max_decisions
                else "max_wall_seconds"
            )
    except KeyboardInterrupt:
        end_reason = "keyboard_interrupt"
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        end_reason = "error"
        emit({"type": "error", "message": str(error)})
        print(f"Evaluation stopped: {error}", flush=True)
    finally:
        if _BATCH_ACTIVE:
            reader.release()
        else:
            reader.close()
        event_file.close()

    summary = {
        "schema": "baseline_evaluation_run_v1",
        "run_id": run_id,
        "case_id": case.case_id if case else None,
        "end_reason": end_reason,
        "decisions": decisions,
        "segments": segments,
        "wall_seconds": time.monotonic() - start_wall,
        "budget": {
            "max_decisions": args.max_decisions,
            "max_game_seconds": args.max_game_seconds,
            "max_wall_seconds": (
                args.max_seconds if args.max_seconds is not None
                else args.max_wall_seconds
            ),
        },
        "action_counts": dict(counts),
        "last_state": telemetry(last_state) if last_state else None,
        "lap3_crossing": finish.crossing,
        "official_finish": finish.official,
        "settlement_timeout": finish.timed_out,
        "official_rule_status": calibration["official_finish"]["status"],
        "official_game_time_raw": (
            finish.crossing.get("game_time_raw") if finish.official and finish.crossing else None
        ),
        "official_game_time_seconds": (
            finish.crossing.get("game_time_raw")
            * float(calibration["game_time"]["seconds_per_raw_unit"])
            if finish.official and finish.crossing else None
        ),
        "game_time_unit": calibration["game_time"]["unit"],
        "recovery": recovery.result() if recovery else None,
    }
    evaluation.write_json(run_dir / "summary.json", summary)
    build_reports([summary], run_dir)
    print(f"Evaluation output: {run_dir}", flush=True)
    if end_reason == "keyboard_interrupt":
        return 130
    return 0 if end_reason != "error" else 1


def discover_summaries(paths: list[str]) -> list[dict]:
    files: list[Path] = []
    for value in paths:
        path = Path(value)
        if path.is_dir():
            files.extend(path.rglob("summary.json"))
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(path)
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(set(files))]


def build_reports(summaries: list[dict], output_dir: Path) -> dict:
    calibration = json.loads(DEFAULT_CALIBRATION.read_text(encoding="utf-8"))
    calibrated = [
        evaluation.apply_calibration(summary, calibration)
        for summary in summaries
    ]
    report = evaluation.build_report(calibrated, common.FPS)
    evaluation.write_json(output_dir / "baseline_report.json", report)
    (output_dir / "baseline_report.md").write_text(
        evaluation.markdown_report(report), encoding="utf-8"
    )
    return report


def main() -> int:
    global _BATCH_ACTIVE, _SHARED_READER, _CASE_OVERRIDE, _CASE_OVERRIDE_SET
    args = build_parser().parse_args()
    if args.report_only is not None:
        inputs = args.report_only or [args.output_root]
        summaries = discover_summaries(inputs)
        output = Path(args.output_root)
        build_reports(summaries, output)
        print(f"Report written to {output}", flush=True)
        return 0
    plan = batch_plan(args)
    if not plan:
        return run(args)

    prefix = args.run_id or datetime.now().strftime("batch_%Y%m%d_%H%M%S")
    summaries: list[Path] = []
    status = 0
    _BATCH_ACTIVE = True
    try:
        for index, episode in enumerate(plan):
            episode_args = copy.copy(args)
            episode_args.run_id = f"{prefix}_{episode.episode_id}"
            episode_args.batch_all_cases = False
            episode_args.batch_states_only = False
            episode_args.case_id = None
            if episode.state_path:
                episode_args.state = episode.state_path
            episode_args.condition_id = episode.condition_id
            _CASE_OVERRIDE = episode.case
            _CASE_OVERRIDE_SET = True
            episode_dir = Path(episode_args.output_root) / episode_args.run_id
            if _is_real_outcome(episode_dir):
                # Resume: this episode already produced a genuine result
                # (finish/timeout/budget). Keep it in the denominator and skip
                # it so a crashed batch can be continued without replacing prior
                # results. Interrupted runs (end_reason error/keyboard_interrupt)
                # are NOT skipped; they are re-run to complete the episode.
                summaries.append(episode_dir)
                print(f"resume: {episode_args.run_id} already complete", flush=True)
                continue
            if index:
                # The Lua bridge stays connected; restore the embedded state
                # through its LOAD command before each later episode.
                episode_args.launch_macos = False
                episode_args.auto_load_state = False
                episode_args.auto_load_lua = False
                episode_args.no_reset = False
            status = run(episode_args)
            if (episode_dir / "summary.json").exists():
                summaries.append(episode_dir)
            if status:
                break
    finally:
        if _SHARED_READER is not None:
            _SHARED_READER.close()
        _SHARED_READER = None
        _BATCH_ACTIVE = False
        _CASE_OVERRIDE = None
        _CASE_OVERRIDE_SET = False

    if summaries:
        report_dir = Path(args.output_root) / f"{prefix}_report"
        build_reports(discover_summaries([str(path) for path in summaries]), report_dir)
        print(f"Batch report: {report_dir}", flush=True)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
