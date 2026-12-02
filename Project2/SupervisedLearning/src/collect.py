"""Stage 2 DAgger collection with an explicit control-source state machine.

Wraps the Stage 1 model, Lua bridge and steering limiter behind the
``control_source.ControlStateMachine``.  Three action sources — Model,
Perturbation, Teacher — are coordinated with a pause state that waits for
explicit human confirmation before resuming the simulator.

Output
------
Each collection session produces:

* ``<run_id>.npz`` — frames + masks + full audit log (all steps, all sources)
* ``<run_id>.manifest.json`` — checkpoint hash, action table, case metadata

The NPZ is backward-compatible with the Stage 1 trainer (``frames``,
``masks``, ``teacher_mask``).  A new ``supervisable`` bool array marks which
teacher steps are valid V8 supervision labels.
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from . import common, control_source, evaluation, model, stage2_manifest, steering


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Collect DAgger demonstrations with explicit control sources."
    )
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--mode", choices=["racing", "recovery"], default="racing")
    parser.add_argument("--output", default=None,
                        help="Output .npz. Default: demonstrations/collect_<mode>_<timestamp>.npz")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--state", default=None)
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--max-decisions", type=int, default=0,
                        help="Max decisions before auto-stop (0 = unlimited, stop with Q)")
    parser.add_argument("--max-seconds", type=float, default=0,
                        help="Max seconds before auto-stop (0 = unlimited, stop with Q)")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--no-wait", action="store_true")
    parser.add_argument("--no-reset", action="store_true")
    parser.add_argument("--keep-student", action="store_true",
                        help="Also record model-controlled steps (supervisable=False)")
    parser.add_argument("--progress-every", type=int, default=25)
    parser.add_argument("--max-steer-seconds", type=float, default=0.3,
                        help="Steering limiter cap for model and teacher conflict check (0 disables)")
    # Recovery-mode perturbation
    parser.add_argument("--perturbation-mask", type=lambda x: int(x, 0), default=None,
                        help="Action mask injected during recovery (e.g. 0x21 = A+Left)")
    parser.add_argument("--perturbation-frames", type=int, default=None,
                        help="Duration of the injected perturbation in emulator frames")
    parser.add_argument("--trigger-after-frames", type=int, default=0,
                        help="Delay before the perturbation fires (emulator frames from start)")
    # Stage 2 metadata
    parser.add_argument("--case-id", default=None,
                        help="Perturbation case ID (for recovery mode linkage)")
    parser.add_argument("--case-split", default=None,
                        help="Split label: training_candidate, tuning, sealed_test")
    parser.add_argument("--parent-race-id", default=None,
                        help="ID of the parent baseline race this collection derives from")
    parser.add_argument("--takeover-reason", default=None,
                        help="Why the teacher took over: model_failure or active_disturbance")
    parser.add_argument("--case-file", default=None,
                        help="Load perturbation case from evaluation cases JSON")
    parser.add_argument("--case-name", default=None,
                        help="Case ID to load from --case-file")
    parser.add_argument("--force", action="store_true",
                        help="Overwrite existing output files")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def _read_control_keys() -> dict:
    keys = control_source.CONTROL_KEYS
    return {
        "takeover_key_held": common._key_down(keys["takeover"]),
        "end_teaching_key_held": common._key_down(keys["end_teaching"]),
        "confirm_key_held": common._key_down(keys["confirm"]),
        "stop_key_held": common._key_down(keys["stop"]),
        "save_key_held": common._key_down(keys["save"]),
        "retry_key_held": common._key_down(keys["retry"]),
        "discard_key_held": common._key_down(keys["discard"]),
    }


def _print_controls(mode: str) -> None:
    keys = control_source.CONTROL_KEYS
    print("Stage 2 collection controls:", flush=True)
    print(f"  Mode: {mode}", flush=True)
    print(f"  {keys['takeover'].upper():>2}  = take over (latch teacher mode)", flush=True)
    print(f"  {keys['end_teaching'].upper():>2}  = end teaching (hand back to model)", flush=True)
    if mode == "recovery":
        print(f"  {keys['confirm'].upper():>2}  = resume after perturbation pause", flush=True)
    print(f"  {keys['stop'].upper():>2}  = stop session", flush=True)
    print(f"  At session end:  {keys['save'].upper()}=save  "
          f"{keys['retry'].upper()}=retry  {keys['discard'].upper()}=discard", flush=True)
    print("  Driving: X=A  Z=B  S=R  arrows=steer  Down+Z=reverse", flush=True)
    print("  NOTE: switch to English/ABC keyboard layout before pressing keys.", flush=True)
    print(f"Decision interval: {common.DECISION_FRAMES} frames "
          f"(~{common.FPS / common.DECISION_FRAMES:.1f} Hz)", flush=True)


def _load_case(args) -> evaluation.PerturbationCase | None:
    """Load a perturbation case from --case-file or CLI arguments."""
    if bool(args.case_file) != bool(args.case_name):
        raise ValueError("--case-file and --case-name must be provided together")
    if args.case_file and args.case_name:
        cases = evaluation.load_cases(args.case_file)
        for case in cases:
            if case.case_id == args.case_name:
                stage2_manifest.assert_not_sealed(case.case_id)
                stage2_manifest.assert_split_allowed(getattr(case, "split", None))
                return case
        raise ValueError(f"Case '{args.case_name}' not found in {args.case_file}")
    if args.perturbation_mask is not None and args.perturbation_frames is not None:
        case_id = args.case_id or f"perturb_{args.perturbation_mask:#x}_{args.perturbation_frames}"
        stage2_manifest.assert_not_sealed(case_id)
        stage2_manifest.assert_split_allowed(args.case_split)
        return evaluation.PerturbationCase(
            case_id=case_id,
            action_mask=int(args.perturbation_mask),
            duration_frames=int(args.perturbation_frames),
            trigger_after_frames=int(args.trigger_after_frames),
            split=args.case_split or "baseline",
        )
    return None


def _pause_and_poll(
    sm: control_source.ControlStateMachine,
    initial_decision: control_source.ControlDecision,
    state_before: dict | None,
    predicted_mask: int,
) -> control_source.ControlDecision:
    """Pause mGBA and poll control keys until the pause resolves."""
    reader_paused = True
    try:
        common.automatic.pause_mgba()
    except Exception as error:
        print(f"  (pause unavailable: {error}; simulator will coast)", flush=True)
        reader_paused = False

    if initial_decision.prompt:
        print(f"\n{initial_decision.prompt}", flush=True)

    decision = initial_decision
    choice_candidate: str | None = None
    choice_since = 0.0
    while decision.pause_simulator and decision.session_decision == control_source.SessionDecision.PENDING:
        time.sleep(0.02)
        teacher_mask = common.read_driving_mask()
        control_keys = _read_control_keys()

        # A save/retry/discard choice changes or destroys the just-recorded
        # episode.  Require one unambiguous key to remain held for a short
        # interval so ordinary typing in another window cannot select it.
        if sm.state == control_source.ControlState.SESSION_END:
            choice_fields = (
                "save_key_held", "retry_key_held", "discard_key_held",
            )
            held = [name for name in choice_fields if control_keys[name]]
            now = time.monotonic()
            if len(held) == 1:
                if held[0] != choice_candidate:
                    choice_candidate = held[0]
                    choice_since = now
                stable = now - choice_since >= 0.25
            else:
                choice_candidate = None
                choice_since = 0.0
                stable = False
            for name in choice_fields:
                control_keys[name] = bool(stable and name == choice_candidate)

        frame = int(state_before.get("frame", -1)) if state_before else 0
        inputs = control_source.ControlInputs(
            frame_now=frame,
            predicted_mask=predicted_mask,
            teacher_mask=teacher_mask,
            **control_keys,
        )
        decision = sm.decide(inputs)
        if decision.session_decision != control_source.SessionDecision.PENDING:
            print(f"  -> {decision.session_decision.value}", flush=True)

    if reader_paused:
        try:
            common.automatic.resume_mgba()
            time.sleep(0.1)
        except Exception:
            pass

    return decision


def _resolve_output(args, run_id: str) -> Path:
    output = (
        Path(args.output) if args.output
        else common.DEMONSTRATION_DIR / f"{run_id}.npz"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = output.with_suffix(".manifest.json")
    existing = [path for path in (output, manifest_path) if path.exists()]
    if existing and not args.force:
        raise FileExistsError(
            f"Output file already exists: {existing[0]}\n"
            "Use --force to overwrite, or choose a different --output / --run-id."
        )
    return output


# ---------------------------------------------------------------------------
# Collection
# ---------------------------------------------------------------------------

def collect(args) -> int:
    device = resolve_device(args.device)
    network, class_masks, payload = model.load_checkpoint(args.checkpoint, device)
    class_labels = payload.get("class_labels") or [
        common.mask_label(mask) for mask in class_masks
    ]
    decision_frames = int(payload.get("decision_frames", common.DECISION_FRAMES))
    state_path = common.resolve_state_path(args.state)
    checkpoint_hash = stage2_manifest.sha256_file(args.checkpoint)

    model_limiter = steering.SteeringLimiter.from_class_masks(
        class_masks, args.max_steer_seconds
    )
    teacher_limiter = steering.SteeringLimiter.from_class_masks(
        class_masks, args.max_steer_seconds
    )

    case = _load_case(args)
    if args.mode == "recovery" and case is None:
        raise ValueError(
            "recovery mode requires a perturbation case: pass --case-file/--case-name "
            "or --perturbation-mask/--perturbation-frames"
        )

    print(f"Checkpoint: {args.checkpoint}", flush=True)
    print(f"Checkpoint SHA-256: {checkpoint_hash[:16]}...", flush=True)
    print(f"Student classes ({len(class_masks)}): {class_labels}", flush=True)
    _print_controls(args.mode)
    if case:
        print(f"Case: {case.case_id}  split={getattr(case, 'split', 'baseline')}", flush=True)

    # Retry loop
    while True:
        result = _run_episode(
            args, device, network, class_masks, class_labels, decision_frames,
            state_path, model_limiter, teacher_limiter, case, checkpoint_hash,
        )
        if result == "retry":
            model_limiter.reset()
            teacher_limiter.reset()
            print("Retrying — reload state and start fresh.", flush=True)
            continue
        return result


def _run_episode(
    args, device, network, class_masks, class_labels, decision_frames,
    state_path, model_limiter, teacher_limiter, case, checkpoint_hash,
) -> int:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = args.run_id or f"collect_{args.mode}_{stamp}"
    output = _resolve_output(args, run_id)

    reader = common.open_bridge(state_path=state_path, port=args.port)

    # Audit log: ALL steps (model + perturbation + teacher)
    audit = {
        "sources": [],
        "pre_action_frames": [],
        "student_masks": [],
        "requested_masks": [],
        "executed_masks": [],
        "teacher_labels": [],
        "override_reasons": [],
        "frame_starts": [],
        "frame_ends": [],
        "parent_race_ids": [],
        "case_ids": [],
    }
    # Supervision buffers: only teacher steps (for NPZ frames/masks)
    sup_frames: list[np.ndarray] = []
    sup_masks: list[int] = []
    sup_intent_masks: list[int] = []
    sup_teacher_flags: list[bool] = []
    sup_supervisable_flags: list[bool] = []
    sup_conflict_reasons: list[str] = []
    sup_predicted_masks: list[int] = []
    sup_frame_numbers: list[int] = []
    sup_frame_ends: list[int] = []
    sup_timestamps: list[float] = []
    sup_rows: dict[str, list] = {name: [] for name in common.TELEMETRY_FIELDS}

    decisions = 0
    corrections = 0
    conflicts = 0
    start = time.monotonic()
    deadline = start + args.max_seconds if args.max_seconds > 0 else None

    # FinishTracker: properly distinguish lap3_crossing from official_finish
    finish_tracker = evaluation.FinishTracker()
    recovery_tracker: evaluation.RecoveryTracker | None = None

    try:
        if not args.no_wait:
            input("Press Enter here, then keep the mGBA window focused: ")
        common.automatic.focus_mgba()
        if not args.no_reset:
            state = common.load_start_state(reader)
            print(f"Loaded start state: {state_path}", flush=True)
        else:
            state = reader.read()
            print("Collecting from the current game frame (no state load).", flush=True)

        start_frame = int(state.get("frame", 0))
        scheduler = None
        if case is not None:
            scheduler = evaluation.PerturbationScheduler(case, start_frame=start_frame)

        sm = control_source.ControlStateMachine(
            class_masks=class_masks,
            decision_frames=decision_frames,
            mode=args.mode,
            perturbation_scheduler=scheduler,
            model_limiter=model_limiter,
            teacher_limiter=teacher_limiter,
            keep_student=args.keep_student,
        )

        stop_key = control_source.CONTROL_KEYS["stop"]
        print(f"Collecting ({args.mode} mode). Press {stop_key.upper()} to stop.", flush=True)

        last_state_before: dict | None = None
        last_predicted: int = 0

        active_teacher_reason: str | None = None

        while (args.max_decisions == 0 or decisions < args.max_decisions) and \
              (deadline is None or time.monotonic() < deadline):
            observation = common.capture_observation(reader)
            state_before = reader.read()
            last_state_before = state_before
            frame_now = int(state_before.get("frame", -1))

            tensor = torch.from_numpy(observation).to(
                device=device, dtype=torch.float32
            ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
            with torch.no_grad():
                predicted_index = int(network(tensor).argmax(dim=1).item())
            predicted_mask = int(class_masks[predicted_index])
            last_predicted = predicted_mask

            teacher_mask = common.read_driving_mask()
            inputs = control_source.ControlInputs(
                frame_now=frame_now,
                predicted_mask=predicted_mask,
                teacher_mask=teacher_mask,
                **_read_control_keys(),
            )
            decision = sm.decide(inputs)
            transition_events = list(decision.events)

            # Handle pause
            if decision.pause_simulator:
                decision = _pause_and_poll(sm, decision, state_before, predicted_mask)
                # Preserve the control_return event that caused the pause.  The
                # polling call returns a new teacher/model decision whose event
                # list otherwise hides that transition.
                decision.events = transition_events + list(decision.events)

            # Start recovery timing at the exact scheduler return frame, before
            # executing the first teacher action after confirmation.
            if (scheduler is not None and recovery_tracker is None and
                    any(e.get("type") == "control_return" for e in decision.events)):
                release_frame = scheduler.control_return_frame or frame_now
                recovery_tracker = evaluation.RecoveryTracker(
                    case=case,
                    release_frame=release_frame,
                    release_lap=state_before.get("lap"),
                    release_cp=state_before.get("cp"),
                )

            if decision.session_decision != control_source.SessionDecision.PENDING:
                break

            if decision.step_frames > 0:
                frame_start, state_after = reader.step_keys(
                    decision.executed_mask, decision.step_frames,
                    start_frame=frame_now,
                )
            else:
                continue

            decisions += 1
            frame_end = int(state_after.get("frame", frame_start))

            # Track why teacher control is active independently of the driving
            # mask.  Auto-takeover after a perturbation is distinct from a
            # manual model-failure takeover or a racing demonstration.
            for event in decision.events:
                if event.get("type") == "teacher_auto_takeover":
                    active_teacher_reason = "active_disturbance"
                elif event.get("type") == "teacher_takeover":
                    active_teacher_reason = (
                        args.takeover_reason
                        or ("racing_demonstration" if args.mode == "racing" else "model_failure")
                    )
                elif event.get("type") == "teacher_release":
                    active_teacher_reason = None

            # --- Determine requested_mask and override_reason ---
            if decision.source == control_source.ActionSource.TEACHER:
                requested_mask = int(decision.intent_mask)
                teacher_label = int(decision.intent_mask)
                override_parts = [
                    value for value in (active_teacher_reason, decision.conflict_reason)
                    if value
                ]
                override_reason = "; ".join(override_parts)
            elif decision.source == control_source.ActionSource.PERTURBATION:
                requested_mask = int(decision.executed_mask)
                teacher_label = -1
                override_reason = ""
            else:  # MODEL
                requested_mask = predicted_mask
                teacher_label = -1
                # Check if limiter overrode
                override_reason = ""
                for event in decision.events:
                    if event.get("type") == "steering_limiter_override":
                        override_reason = "steering_limiter"
                        break

            # --- Audit log (ALL steps) ---
            audit["sources"].append(decision.source.value)
            audit["pre_action_frames"].append(frame_now)
            audit["student_masks"].append(int(predicted_mask))
            audit["requested_masks"].append(int(requested_mask))
            audit["executed_masks"].append(int(decision.executed_mask))
            audit["teacher_labels"].append(int(teacher_label))
            audit["override_reasons"].append(override_reason)
            audit["frame_starts"].append(int(frame_start))
            audit["frame_ends"].append(frame_end)
            audit["parent_race_ids"].append(args.parent_race_id or "")
            audit["case_ids"].append(
                case.case_id if case is not None else ""
            )

            # --- Supervision buffers (teacher steps + optionally model) ---
            if decision.record:
                sup_frames.append(observation)
                sup_masks.append(int(decision.executed_mask))
                sup_intent_masks.append(int(decision.intent_mask))
                sup_teacher_flags.append(decision.is_teacher)
                sup_supervisable_flags.append(decision.supervisable)
                sup_conflict_reasons.append(decision.conflict_reason or "")
                sup_predicted_masks.append(predicted_mask)
                sup_frame_numbers.append(int(frame_start))
                sup_frame_ends.append(frame_end)
                sup_timestamps.append(time.monotonic() - start)
                for name in common.TELEMETRY_FIELDS:
                    sup_rows[name].append(state_after.get(name))
                if decision.is_teacher:
                    corrections += 1
                    if not decision.supervisable:
                        conflicts += 1

            # --- FinishTracker (replaces _finished) ---
            finish_events = finish_tracker.update(state_after)
            for fevent in finish_events:
                etype = fevent.get("type", "")
                if etype == "lap3_crossing":
                    print(f"  [lap3_crossing] frame={fevent.get('frame')} "
                          f"place={fevent.get('place_raw')}", flush=True)
                elif etype == "official_finish_candidate":
                    print(f"  [official_finish] frame={fevent.get('frame')} "
                          f"place={fevent.get('place_display_candidate')} "
                          f"time={fevent.get('game_time_raw')}", flush=True)
                elif etype == "settlement_timeout":
                    print(f"  [settlement_timeout] frame={fevent.get('frame')}", flush=True)

            # --- RecoveryTracker (recovery mode, after perturbation release) ---
            if recovery_tracker is not None and not recovery_tracker.done:
                step_elapsed = max(0, frame_end - int(frame_start))
                rec_events = recovery_tracker.update(
                    state_after,
                    step_elapsed,
                    official_finish=finish_tracker.official is not None,
                )
                for revent in rec_events:
                    print(f"  [{revent.get('type')}] frame={revent.get('frame', '?')}", flush=True)

            # --- Log notable events ---
            for event in decision.events:
                etype = event.get("type", "")
                if etype in ("teacher_takeover", "teacher_auto_takeover"):
                    reason = args.takeover_reason or "manual"
                    print(f"\n  *** TEACHER TAKEOVER *** frame={event.get('frame', '?')}"
                          f"  reason={reason}"
                          f"  (press {control_source.CONTROL_KEYS['end_teaching'].upper()} to hand back)\n",
                          flush=True)
                elif etype == "teacher_release":
                    print(f"\n  *** MODEL RESUMED *** frame={event.get('frame', '?')}\n", flush=True)
                elif etype == "teacher_conflict":
                    extra = f" reason={event.get('reason', '')}"
                    print(f"  [teacher_conflict] frame={event.get('frame', '?')}{extra}", flush=True)
                elif etype in ("perturbation_start", "control_return"):
                    print(f"  [{etype}] frame={event.get('frame', '?')}", flush=True)

            # --- Progress ---
            if args.progress_every and decisions % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                print(
                    f"decision={decisions} rate={decisions/elapsed:.1f}/s "
                    f"source={decision.source.value} "
                    f"executed={common.mask_label(decision.executed_mask)} "
                    f"corrections={corrections} conflicts={conflicts} "
                    f"speed={state_after.get('speed')} lap={state_after.get('lap')} "
                    f"cp={state_after.get('cp')}",
                    flush=True,
                )

            # --- Session end on official finish or settlement timeout ---
            if finish_tracker.done:
                print("Race officially finished.", flush=True)
                finish_inputs = control_source.ControlInputs(
                    frame_now=frame_now,
                    predicted_mask=predicted_mask,
                    teacher_mask=common.read_driving_mask(),
                    race_finished=True,
                    **_read_control_keys(),
                )
                decision = sm.decide(finish_inputs)
                if decision.pause_simulator:
                    decision = _pause_and_poll(sm, decision, state_before, predicted_mask)
                break

        # Loop exited without explicit session end
        if sm.session_decision == control_source.SessionDecision.PENDING:
            print("Session ended (max decisions, timeout, or interrupted).", flush=True)
            sm.force_session_end()
            frame = int(last_state_before.get("frame", -1)) if last_state_before else 0
            initial = sm.decide(control_source.ControlInputs(
                frame_now=frame,
                predicted_mask=last_predicted,
                teacher_mask=common.read_driving_mask(),
                **_read_control_keys(),
            ))
            decision = _pause_and_poll(sm, initial, last_state_before, last_predicted)

    except KeyboardInterrupt:
        print("\nCollection interrupted.", flush=True)
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        print(f"\nCollection stopped by error: {error}", flush=True)
    finally:
        reader.close()

    # Handle session decision
    if sm.session_decision == control_source.SessionDecision.RETRY:
        return "retry"
    if sm.session_decision == control_source.SessionDecision.DISCARD:
        print("Recording discarded.", flush=True)
        return 0

    if not sup_frames:
        print("No supervision samples recorded; nothing saved.", flush=True)
        return 1

    # Build finish result
    finish_result = None
    if finish_tracker.crossing:
        finish_result = {
            "lap3_crossing": dict(finish_tracker.crossing),
            "official_finish": dict(finish_tracker.official) if finish_tracker.official else None,
            "settlement_timeout": dict(finish_tracker.timed_out) if finish_tracker.timed_out else None,
        }

    # Build recovery result
    recovery_result = None
    if recovery_tracker is not None:
        recovery_result = recovery_tracker.result()

    _save_npz(
        output, run_id, args, decision_frames, class_masks, class_labels,
        checkpoint_hash, state_path, case,
        sup_frames, sup_masks, sup_intent_masks, sup_teacher_flags,
        sup_supervisable_flags, sup_conflict_reasons, sup_predicted_masks,
        sup_frame_numbers, sup_frame_ends, sup_timestamps, sup_rows,
        audit, corrections, conflicts, decisions,
        finish_result, recovery_result,
    )
    return 0


def _save_npz(
    output, run_id, args, decision_frames, class_masks, class_labels,
    checkpoint_hash, state_path, case,
    sup_frames, sup_masks, sup_intent_masks, sup_teacher_flags,
    sup_supervisable_flags, sup_conflict_reasons, sup_predicted_masks,
    sup_frame_numbers, sup_frame_ends, sup_timestamps, sup_rows,
    audit, corrections, conflicts, total_decisions,
    finish_result, recovery_result,
) -> None:
    case_id = case.case_id if case is not None else None
    case_split = getattr(case, "split", None) if case is not None else args.case_split

    # --- NPZ payload ---
    payload = {
        # Supervision data (backward-compatible with Stage 1 trainer)
        "frames": np.stack(sup_frames).astype(np.uint8),
        "masks": np.asarray(sup_masks, dtype=np.int64),
        "intent_masks": np.asarray(sup_intent_masks, dtype=np.int64),
        "teacher_mask": np.asarray(sup_teacher_flags, dtype=np.bool_),
        "supervisable": np.asarray(sup_supervisable_flags, dtype=np.bool_),
        "conflict_reasons": np.asarray(sup_conflict_reasons),
        "predicted_masks": np.asarray(sup_predicted_masks, dtype=np.int64),
        "frame_numbers": np.asarray(sup_frame_numbers, dtype=np.int64),
        "frame_ends": np.asarray(sup_frame_ends, dtype=np.int64),
        "timestamps": np.asarray(sup_timestamps, dtype=np.float64),
        "run_id": np.asarray(run_id),
        "decision_frames": np.asarray(decision_frames, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "created_at": np.asarray(datetime.now().isoformat()),
        "mode": np.asarray(args.mode),
        "button_bits": np.asarray(str(common.KEY_BITS)),
        # Full audit log (all steps, all sources)
        "sources": np.asarray(audit["sources"]),
        "pre_action_frames": np.asarray(audit["pre_action_frames"], dtype=np.int64),
        "student_masks": np.asarray(audit["student_masks"], dtype=np.int64),
        "requested_masks": np.asarray(audit["requested_masks"], dtype=np.int64),
        "executed_masks": np.asarray(audit["executed_masks"], dtype=np.int64),
        "teacher_labels": np.asarray(audit["teacher_labels"], dtype=np.int64),
        "override_reasons": np.asarray(audit["override_reasons"]),
        "audit_frame_starts": np.asarray(audit["frame_starts"], dtype=np.int64),
        "audit_frame_ends": np.asarray(audit["frame_ends"], dtype=np.int64),
        "parent_race_ids": np.asarray(audit["parent_race_ids"]),
        "case_ids": np.asarray(audit["case_ids"]),
        # Metadata
        "class_masks": np.asarray(class_masks, dtype=np.int64),
        "checkpoint_sha256": np.asarray(checkpoint_hash),
    }
    for name in common.TELEMETRY_FIELDS:
        payload[name] = np.asarray(sup_rows[name])
        payload[f"{name}_after"] = np.asarray(sup_rows[name])
    payload["speeds"] = np.asarray(sup_rows["speed"])
    payload["laps"] = np.asarray(sup_rows["lap"])
    payload["cps"] = np.asarray(sup_rows["cp"])
    payload["times"] = np.asarray(sup_rows["time"])
    payload["race_states"] = np.asarray(sup_rows["race_state"])

    temporary = output.with_name(output.name + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **payload)
    temporary.replace(output)

    # --- Manifest sidecar ---
    manifest = stage2_manifest.CollectionManifest(
        run_id=run_id,
        mode=args.mode,
        checkpoint_path=str(args.checkpoint),
        checkpoint_sha256=checkpoint_hash,
        class_masks=[int(m) for m in class_masks],
        class_labels=list(class_labels),
        decision_frames=decision_frames,
        fps=float(common.FPS),
        max_steer_seconds=args.max_steer_seconds,
        state_path=str(state_path),
        parent_race_id=args.parent_race_id,
        case_id=case_id,
        case_split=case_split,
        perturbation_mask=(int(case.action_mask) if case is not None else None),
        perturbation_frames=(int(case.duration_frames) if case is not None else None),
        trigger_after_frames=(int(case.trigger_after_frames) if case is not None else None),
        takeover_reason=args.takeover_reason,
        created_at=datetime.now().isoformat(),
        total_steps=total_decisions,
        teacher_steps=corrections,
        supervisable_steps=int(sum(sup_supervisable_flags)),
        conflict_steps=conflicts,
        finish=finish_result,
        recovery=recovery_result,
    )
    manifest_path = output.with_suffix(".manifest.json")
    manifest.write(manifest_path)

    # --- Validate ---
    validation = stage2_manifest.validate_npz(output, manifest.to_dict())
    if validation.valid:
        print(f"  NPZ validation: PASSED", flush=True)
    else:
        print(f"  NPZ validation: FAILED — {validation.errors}", flush=True)
    for warning in validation.warnings:
        print(f"  NPZ warning: {warning}", flush=True)

    n_supervisable = int(sum(sup_supervisable_flags))
    print(
        f"Saved {len(sup_masks)} samples "
        f"({corrections} teacher, {n_supervisable} supervisable, {conflicts} conflicts, "
        f"{total_decisions} total audit steps) to {output}",
        flush=True,
    )
    print(f"Manifest: {manifest_path}", flush=True)
    print(f"Labels: {common.format_masks(sup_masks)}", flush=True)


def main() -> int:
    return collect(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
