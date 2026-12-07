"""Stage 2 DAgger collection with an explicit control-source state machine.

Wraps the Stage 1 model, Lua bridge and steering limiter behind the
``control_source.ControlStateMachine``.  Three action sources — Model,
Perturbation, Teacher — are coordinated with an in-game pause that waits for
explicit human confirmation before resuming the race.

One process owns one Lua connection for the whole case queue.  The operator
loads the generated Lua once, then only drives and judges demonstrations;
pause, resume, retry, save and case switching are automatic.

Output
------
Each case attempt produces:

* ``<run_id>.npz`` — frames + masks + full audit log (all steps, all sources)
* ``<run_id>.manifest.json`` — checkpoint hash, action table, case metadata

The NPZ is backward-compatible with the Stage 1 trainer (``frames``,
``masks``, ``teacher_mask``).  A new ``supervisable`` bool array marks which
teacher steps are valid V8 supervision labels.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from . import common, control_source, evaluation, model, stage2_manifest, steering


# Diagnostic trace, enabled with MKSC_DEBUG=1.  Prints only and never changes
# control flow; used to isolate "model does not drive / C does not respond".
_DEBUG = os.environ.get("MKSC_DEBUG") == "1"
_KEYS_DEBUG_AT = 0.0


def _debug(label: str, **fields) -> None:
    if not _DEBUG:
        return
    parts = " ".join(f"{k}={v}" for k, v in fields.items())
    print(f"[debug] {label}: {parts}", flush=True)


# ---------------------------------------------------------------------------
# Operator-visible status (never rely on the AI's terminal log alone)
# ---------------------------------------------------------------------------

_CONTEXT = {
    "mode": "-",
    "case": "-",
    "attempt": 0,
    "total": 0,
    "source": "none",
    "labels": 0,
    "conflicts": 0,
    "frame": 0,
}


class OperatorStatus:
    """Small always-on-top, non-focus-stealing window next to the game."""

    def __init__(self, enabled: bool = True) -> None:
        self.root = None
        self.label = None
        if not enabled:
            return
        try:
            import tkinter as tk

            root = tk.Tk()
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.attributes("-alpha", 0.92)
            width, height = 560, 156
            x = max(0, root.winfo_screenwidth() - width - 24)
            y = max(0, root.winfo_screenheight() - height - 48)
            root.geometry(f"{width}x{height}+{x}+{y}")
            root.configure(bg="#101820")
            label = tk.Label(
                root,
                text="Stage 2 starting...",
                justify="left",
                anchor="nw",
                fg="#e8f1ff",
                bg="#101820",
                font=("Menlo", 12),
            )
            label.pack(fill="both", expand=True, padx=12, pady=10)
            root.update()
            self.root, self.label = root, label
        except Exception as error:
            print(f"(status window unavailable: {error})", flush=True)

    def show(self, status: str, message: str, keys: str = "") -> None:
        if self.root is None:
            return
        body = (
            f"MODE {_CONTEXT['mode'].upper()}   CASE {_CONTEXT['case']}   "
            f"ATTEMPT {_CONTEXT['attempt']}/{_CONTEXT['total']}\n"
            f"SOURCE {_CONTEXT['source']}   FRAME {_CONTEXT['frame']}   "
            f"VALID LABELS {_CONTEXT['labels']}   EXCLUDED {_CONTEXT['conflicts']}\n"
            f"{message}\n"
            f"KEYS: {keys}"
        )
        self.label.configure(text=f"{status}\n{body}")
        self.root.update()

    def close(self) -> None:
        if self.root is not None:
            try:
                self.root.destroy()
            except Exception:
                pass
            self.root = self.label = None


_STATUS: OperatorStatus | None = None


def _announce(status: str, message: str, *, notify: bool = True,
              keys: str | None = None) -> None:
    """Show an operator-facing transition on screen, not only in the log.

    Every line carries the current mode / case / attempt / source / frame so
    Recovery and Racing sessions are never ambiguous in the operator log.
    """
    context = (
        f"[{_CONTEXT['mode'].upper()}] "
        f"case={_CONTEXT['case']} "
        f"attempt={_CONTEXT['attempt']}/{_CONTEXT['total']} "
        f"source={_CONTEXT['source']} "
        f"frame={_CONTEXT['frame']}"
    )
    print(f"\n=== {status} ===\n{context}\n{message}\n", flush=True)
    if _STATUS is not None:
        _STATUS.show(status, message.replace("\n", " "), keys or "")
    if not notify:
        return
    try:
        common.automatic.notify_user(f"Mario Kart: {status}", message)
    except Exception as error:
        print(f"  (notification unavailable: {error})", flush=True)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Collect DAgger demonstrations with explicit control sources.\n\n"
        "MODES:\n"
        "  recovery  MODEL → DISTURBANCE → READY FOR TEACHER → C → TEACHER → E → MODEL.\n"
        "            Requires --session-file, --case-file/--case-name, or\n"
        "            --perturbation-mask/--perturbation-frames.  Perturbation is ENABLED.\n"
        "  racing    Human drives (auto or after pressing T).  No perturbation, no C key.\n"
        "            Use --racing-auto-teacher to start directly in TEACHER CONTROL.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--mode", choices=["racing", "recovery"], default=None,
                        help="Collection mode. Defaults to 'racing' with a printed warning.")
    parser.add_argument("--output", default=None,
                        help="Single-case output .npz (Session mode uses --output-dir)")
    parser.add_argument("--output-dir", default=None,
                        help="Directory for a multi-case session")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--state", default=None)
    parser.add_argument(
        "--port", type=int, default=0,
        help="Bridge port (default 0 selects a fresh port on macOS)",
    )
    parser.add_argument("--max-decisions", type=int, default=0,
                        help="Max decisions per case (0 = follow the case gate/Q)")
    parser.add_argument("--max-seconds", type=float, default=0,
                        help="Max seconds per case (0 = follow the case gate/Q)")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--no-wait", action="store_true",
                        help="Do not wait for Enter before starting")
    parser.add_argument("--no-reset", action="store_true")
    parser.add_argument("--keep-student", action="store_true",
                        help="Also record model-controlled steps (supervisable=False)")
    parser.add_argument("--progress-every", type=int, default=25)
    parser.add_argument("--max-steer-seconds", type=float, default=0.3,
                        help="Steering limiter cap for model and teacher conflict check")
    parser.add_argument("--perturbation-mask", type=lambda x: int(x, 0), default=None,
                        help="Action mask injected during recovery (e.g. 0x21 = A+Left)")
    parser.add_argument("--perturbation-frames", type=int, default=None,
                        help="Duration of the injected perturbation in emulator frames")
    parser.add_argument("--trigger-after-frames", type=int, default=0,
                        help="Delay before the perturbation fires (emulator frames)")
    parser.add_argument("--case-id", default=None)
    parser.add_argument("--case-split", default=None)
    parser.add_argument("--parent-race-id", default=None)
    parser.add_argument("--takeover-reason", default=None)
    parser.add_argument("--case-file", default=None)
    parser.add_argument("--case-name", default=None,
                        help="Case ID from --case-file, or ALL for every non-sealed case")
    parser.add_argument("--session-file", default=None,
                        help="JSON with a 'cases' list; one Lua load for the whole queue")
    parser.add_argument("--force", action="store_true",
                        help="Overwrite existing output files")
    parser.add_argument("--auto-end-after-teacher-gate", action="store_true",
                        help="End recovery cases after the next gate (default in recovery)")
    parser.add_argument("--no-auto-end", action="store_true",
                        help="Keep driving until Q instead of the post-teacher gate")
    parser.add_argument("--racing-auto-teacher", action="store_true",
                        help="Racing mode: start in teacher control without pressing T")
    parser.add_argument(
        "--post-teacher-max-frames", type=int, default=600,
        help="Maximum emulator frames to observe after E before ending a case",
    )
    parser.add_argument("--no-status-window", action="store_true",
                        help="Disable the always-on-top operator status window")
    parser.add_argument("--no-self-check", action="store_true",
                        help="Skip the startup pause/resume/retry bridge self-check")
    parser.add_argument("--stage3", action="store_true",
                        help="Stage 3 human-correction profile: E pauses and asks "
                             "Y/N/D, teacher actions are clamped to {A, A+Left, A+Right}")
    parser.add_argument("--collection-id", default=None,
                        help="Collection task ID enabling cross-session progress "
                             "tracking (progress_<id>.json)")
    parser.add_argument("--collection-intent", choices=["new", "resume", "append"],
                        default="new",
                        help="new=start fresh; resume=skip completed cases; "
                             "append=re-collect without skip")
    parser.add_argument("--max-model-decisions", type=int, default=0,
                        help="Stage 3: max autonomous (model/perturbation) decisions "
                             "per case (0 = unlimited)")
    parser.add_argument("--max-correction-decisions", type=int, default=0,
                        help="Stage 3: max human-correction decisions per case "
                             "(0 = unlimited)")
    parser.add_argument("--stage3b", action="store_true",
                        help="Stage 3B policy-correction profile: uninterrupted CNN race; "
                             "T starts a labelled local correction and E pauses for Y/N/D")
    parser.add_argument("--max-races", type=int, default=0,
                        help="Stage 3B: number of races in this session (0 = until Q)")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def _read_control_keys() -> dict:
    global _KEYS_DEBUG_AT
    keys = control_source.CONTROL_KEYS
    result = {
        "takeover_key_held": common.key_down_for_operator(keys["takeover"]),
        "end_teaching_key_held": common.key_down_for_operator(keys["end_teaching"]),
        "confirm_key_held": common.key_down_for_operator(keys["confirm"]),
        "stop_key_held": common.key_down_for_operator(keys["stop"]),
        "save_key_held": common.key_down_for_operator(keys["save"]),
        "retry_key_held": common.key_down_for_operator(keys["retry"]),
        "discard_key_held": common.key_down_for_operator(keys["discard"]),
    }
    if _DEBUG and time.monotonic() - _KEYS_DEBUG_AT >= 0.5:
        _KEYS_DEBUG_AT = time.monotonic()
        _debug(
            "KEYS",
            frontmost_mgba=common.automatic.frontmost_is_mgba(),
            confirm=result["confirm_key_held"],
            end_teaching=result["end_teaching_key_held"],
            takeover=result["takeover_key_held"],
        )
    return result


def _print_mode_banner(args, cases, state_path, checkpoint_path, class_labels) -> None:
    """Print a mode banner that unambiguously separates Recovery from Racing."""
    mode = args.mode
    stage3 = bool(getattr(args, "stage3", False))
    stage3b = bool(getattr(args, "stage3b", False))
    print("=" * 70, flush=True)
    profile = "STAGE 3B" if stage3b else ("STAGE 3A" if stage3 else "STAGE 2")
    print(f"{profile} MODE: {mode.upper()}", flush=True)
    if mode == "recovery":
        print("PERTURBATION: ENABLED", flush=True)
        if stage3:
            print("CONTROL FLOW: MODEL → DISTURBANCE → C → CORRECTION → E → Y/N/D", flush=True)
        else:
            print("CONTROL FLOW: MODEL → DISTURBANCE → TEACHER → MODEL", flush=True)
    else:
        print("PERTURBATION: DISABLED", flush=True)
        if stage3b:
            print("POLICY CORRECTION: CNN drives; T starts a labelled local correction.", flush=True)
        elif getattr(args, "racing_auto_teacher", False):
            print("TEACHER CONTROL", flush=True)
        else:
            print("MODEL DRIVING", flush=True)
            print("Press T to take over for Racing demonstration.", flush=True)
    print(f"Checkpoint: {checkpoint_path}", flush=True)
    print(f"Save State: {state_path}", flush=True)
    print(f"Student classes ({len(class_labels)}): {class_labels}", flush=True)
    if mode == "recovery":
        print(f"Cases ({len(cases)}): "
              f"{[case.case_id for case in cases if case is not None]}", flush=True)
    else:
        print("Cases: N/A (Racing does not use perturbation cases)", flush=True)
    print("=" * 70, flush=True)


def _print_controls(mode: str, racing_auto_teacher: bool = False, stage3: bool = False,
                    stage3b: bool = False) -> None:
    keys = control_source.CONTROL_KEYS
    print("Keys (TAP the key; no long hold; keys count only when mGBA is focused):",
          flush=True)
    if mode == "recovery":
        print(f"  {keys['confirm'].upper():>2}  = confirm takeover after the disturbance ends "
              "(auto teacher control)", flush=True)
        if stage3:
            print(f"  {keys['end_teaching'].upper():>2}  = end correction & pause for Y/N/D "
                  "(no model takeover)", flush=True)
        else:
            print(f"  {keys['end_teaching'].upper():>2}  = end manual teaching, hand control back "
                  "to the CNN", flush=True)
        print(f"  {keys['takeover'].upper():>2}  = EMERGENCY takeover only (model failure)", flush=True)
        print(f"  {keys['stop'].upper():>2}  = request to stop the session", flush=True)
        if stage3:
            print("  Stage 3 flow: MODEL → DISTURBANCE → READY FOR TEACHER → C → "
                  "CORRECTION → E → Y/N/D", flush=True)
        else:
            print("  Normal flow: MODEL → DISTURBANCE → READY FOR TEACHER → C → TEACHER → E → MODEL",
                  flush=True)
    else:
        purpose = "start a Policy Correction episode" if stage3b else "take over for Racing demonstration"
        end = "end correction and pause for Y/N/D" if stage3b else "hand control back to the CNN"
        print(f"  {keys['takeover'].upper():>2}  = {purpose}", flush=True)
        print(f"  {keys['end_teaching'].upper():>2}  = {end}", flush=True)
        print(f"  {keys['stop'].upper():>2}  = request to stop the session", flush=True)
        print("  C is not used in Racing mode.", flush=True)
        if racing_auto_teacher:
            print("  Racing auto-teacher: you are in TEACHER CONTROL from the first frame.",
                  flush=True)
    if stage3 or stage3b:
        print("  At CORRECTION COMPLETE: Y=success+next  N=failure+next  D=discard+retry",
              flush=True)
    else:
        print("  At CASE COMPLETE: Y=save+next case  N=retry this case  D=discard+next case",
              flush=True)
    print("  At STOP REQUESTED: Y=save + end session  N=discard + end session  C=cancel stop",
          flush=True)
    print("  Driving: X=A  Z=B  S=R  arrows=steer  Down+Z=reverse", flush=True)
    print("  Releasing all driving keys stays TEACHER CONTROL and is still recorded.", flush=True)
    print("  NOTE: use the English/ABC keyboard layout before pressing control keys.", flush=True)
    print(f"Decision interval: {common.DECISION_FRAMES} frames "
          f"(~{common.FPS / common.DECISION_FRAMES:.1f} Hz)", flush=True)


def _case_from_payload(row: dict) -> evaluation.PerturbationCase:
    fields = evaluation.PerturbationCase.__dataclass_fields__
    filtered = {name: value for name, value in row.items() if name in fields}
    return evaluation.PerturbationCase.from_dict(filtered)


def _load_case_queue(args) -> list[evaluation.PerturbationCase | None]:
    """Build one ordered queue; sealed cases are never collected.

    Racing mode never creates a perturbation scheduler, so it always returns
    a single ``None`` slot regardless of any case-related arguments.
    """
    if args.mode == "racing":
        return [None]
    rows: list[dict] = []
    if args.session_file:
        payload = json.loads(Path(args.session_file).read_text(encoding="utf-8"))
        raw = payload.get("cases", payload) if isinstance(payload, dict) else payload
        rows = [dict(row) for row in raw]
    elif args.case_file and args.case_name:
        cases = evaluation.load_cases(args.case_file)
        if args.case_name.upper() == "ALL":
            rows = [dict(case.__dict__) for case in cases]
        else:
            rows = [dict(case.__dict__) for case in cases
                    if case.case_id == args.case_name]
            if not rows:
                raise ValueError(f"Case '{args.case_name}' not found in {args.case_file}")
    elif args.perturbation_mask is not None and args.perturbation_frames is not None:
        case_id = args.case_id or (
            f"perturb_{args.perturbation_mask:#x}_{args.perturbation_frames}"
        )
        rows = [{
            "case_id": case_id,
            "action_mask": int(args.perturbation_mask),
            "duration_frames": int(args.perturbation_frames),
            "trigger_after_frames": int(args.trigger_after_frames),
            "split": args.case_split or "baseline",
        }]
    cases: list[evaluation.PerturbationCase | None] = []
    for row in rows:
        case = _case_from_payload(row)
        stage2_manifest.assert_not_sealed(case.case_id)
        stage2_manifest.assert_split_allowed(case.split)
        cases.append(case)
    if args.mode == "recovery" and not cases:
        raise ValueError(
            "recovery mode requires cases: pass --session-file, "
            "--case-file/--case-name, or --perturbation-mask/--perturbation-frames"
        )
    if args.session_file and not cases:
        raise ValueError("session file has no cases")
    return cases


def _pause_and_poll(
    sm: control_source.ControlStateMachine,
    initial_decision: control_source.ControlDecision,
    state_before: dict | None,
    predicted_mask: int,
    *,
    reader,
    status: str | None = None,
    message: str | None = None,
    keys: str | None = None,
) -> control_source.ControlDecision:
    """Pause via the game menu, wait for a real key, then verify the resume."""
    paused_samples = common.pause_game(reader)
    paused_time = paused_samples[-1].get("time")
    reader.last_paused_time = paused_time

    if status is None:
        if sm.state == control_source.ControlState.AWAITING_CONFIRM:
            status = "READY FOR TEACHER"
        elif sm.stop_requested:
            status = "STOP REQUESTED"
        else:
            status = "CASE COMPLETE"
    if message is None:
        message = initial_decision.prompt or "The race is paused."
    if keys is None:
        if status == "READY FOR TEACHER":
            keys = "C = resume and take control | driving keys stay released until C"
        elif status == "STOP REQUESTED":
            keys = "Y = save + stop | N = discard + stop | C = cancel"
        else:
            keys = "Y = save + next case | N = retry this case | D = discard + next case"
    _announce(status, message, keys=keys)

    decision = initial_decision
    # Suppress a key that was already held when the screen appeared.  This
    # prevents the N just used to retry from immediately saving the next case.
    suppressed = {name for name, held in _read_control_keys().items() if held}
    last_refresh = 0.0

    while decision.pause_simulator and \
            decision.session_decision == control_source.SessionDecision.PENDING:
        time.sleep(0.02)
        control_keys = _read_control_keys()
        for name in tuple(suppressed):
            if not control_keys[name]:
                suppressed.remove(name)
        for name in suppressed:
            control_keys[name] = False
        now = time.monotonic()
        if _STATUS is not None and now - last_refresh > 0.1:
            _STATUS.show(status, message.replace("\n", " "), keys)
            last_refresh = now

        frame = int(state_before.get("frame", -1)) if state_before else 0
        inputs = control_source.ControlInputs(
            frame_now=frame,
            predicted_mask=predicted_mask,
            teacher_mask=0,  # driving keys never operate the pause menu
            **control_keys,
        )
        decision = sm.decide(inputs)
        if decision.session_decision != control_source.SessionDecision.PENDING:
            print(f"  -> {decision.session_decision.value}", flush=True)
            _announce("CHOICE RECEIVED", f"{decision.session_decision.value}", keys="")

    if decision.resume_simulator:
        # Resume only after the operator's C, then prove the race is moving.
        common.resume_game(reader, paused_time=paused_time)
        observation = common.capture_observation(reader)
        fresh_state = reader.read()
        decision.observation = observation
        decision.telemetry = fresh_state
        label = "TEACHER CONTROL" if sm.teacher_latched else "MODEL RESUMED"
        _announce(
            label,
            f"Race time resumed at {fresh_state.get('time')}; "
            "a fresh frame was captured for the first post-resume action.",
            keys="T/E = control | X/Z/S/arrows = drive",
        )
    return decision


def _resolve_output(output_dir: Path, run_id: str, args) -> Path:
    output = output_dir / f"{run_id}.npz"
    manifest_path = output.with_suffix(".manifest.json")
    existing = [path for path in (output, manifest_path) if path.exists()]
    if existing and not args.force:
        raise FileExistsError(
            f"Output file already exists: {existing[0]}\n"
            "Use --force or a different session directory."
        )
    return output


def _result_message(summary: dict, *, stop_requested: bool = False,
                    protection: bool = False) -> str:
    reasons = summary.get("exclusion_reasons") or ["none"]
    if stop_requested:
        ending = "This was a Q stop; no next case starts until you confirm."
    elif protection:
        ending = "A protection limit ended the case. Choose Y/N to archive, or D to retry THIS case."
    else:
        ending = "The case is complete and the race is paused. Choose Y/N/D to save, retry, or discard."
    return (
        f"Case {summary.get('case_id', '-')} attempt {summary.get('attempt', '-')}: "
        f"{summary.get('labels', 0)} valid labels, "
        f"{summary.get('conflicts', 0)} excluded.\n"
        f"Excluded reasons: {', '.join(str(value) for value in reasons)}.\n"
        + ending
    )


def _confirm_case_complete(
    sm: control_source.ControlStateMachine,
    state_before: dict | None,
    predicted_mask: int,
    frame_end: int,
    *,
    reader,
    case_id: str,
    attempt: int,
    labels: int,
    conflicts: int,
    exclusion_reasons: set[str],
    protection: bool = False,
) -> control_source.ControlDecision:
    """Pause the race and ask the operator to confirm save / retry / discard.

    Every normal completion (official finish, post-teacher gate/timeout, max
    decisions/seconds) now freezes the emulator via ``_pause_and_poll`` and
    waits for Y/N/D instead of auto-saving.  ``protection=True`` marks a
    run-limit termination where success is not offered (Y/N both archive).
    """
    summary = {
        "case_id": case_id,
        "attempt": attempt,
        "labels": int(labels),
        "conflicts": conflicts,
        "exclusion_reasons": sorted(exclusion_reasons),
    }
    sm.protection = protection
    sm.force_session_end("case_complete")
    inputs = control_source.ControlInputs(
        frame_now=int(frame_end),
        predicted_mask=int(predicted_mask),
        teacher_mask=0,
    )
    decision = sm.decide(inputs)
    if protection:
        keys = "Y=archive | N=archive | D=retry THIS case"
    elif sm.human_correction:
        keys = "Y=success+next | N=failure+next | D=discard+retry"
    else:
        keys = "Y=save | N=retry | D=discard"
    return _pause_and_poll(
        sm, decision, state_before, predicted_mask, reader=reader,
        status="PROTECTION LIMIT" if protection else "CASE COMPLETE",
        message=_result_message(summary, stop_requested=False, protection=protection),
        keys=keys,
    )


# ---------------------------------------------------------------------------
# Cross-session progress tracking (Stage 3 New / Resume / Append)
# ---------------------------------------------------------------------------

def _progress_path(args) -> Path | None:
    """Progress file for a named collection task, or None without --collection-id."""
    if not getattr(args, "collection_id", None):
        return None
    base = Path(args.output_dir) if args.output_dir else common.DEMONSTRATION_DIR
    return base / f"progress_{args.collection_id}.json"


_PROGRESS_COUNTERS = (
    "processed", "success", "failure", "archived", "retried", "discarded",
)


def _refresh_progress_counts(progress: dict) -> None:
    """Derive terminal counts from case statuses; retries stay separate."""
    prior = progress.get("counts") or {}
    counts = {name: 0 for name in _PROGRESS_COUNTERS}
    for name in ("retried", "discarded"):
        counts[name] = int(prior.get(name, 0))
    for row in progress.get("cases", {}).values():
        if row.get("status") != "done":
            continue
        counts["processed"] += 1
        outcome = str(row.get("outcome", "")).lower()
        if outcome == "success":
            counts["success"] += 1
        elif outcome == "failure":
            counts["failure"] += 1
        elif outcome == "archive":
            counts["archived"] += 1
    progress["counts"] = counts


def _load_progress(path: Path | None) -> dict:
    if path is None or not path.exists():
        payload = {"cases": {}}
    else:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                payload = {"cases": {}}
        except (OSError, ValueError):
            payload = {"cases": {}}
        payload.setdefault("cases", {})
    _refresh_progress_counts(payload)
    return payload


def _save_progress(path: Path | None, payload: dict) -> None:
    if path is None:
        return
    _refresh_progress_counts(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    temporary.replace(path)


def _reset_progress_for_new(path: Path | None) -> None:
    """New starts a fresh progress ledger; existing data files are untouched."""
    if path is None or not path.exists():
        return
    print(f"New collection: resetting progress ledger {path}", flush=True)
    _save_progress(path, {"cases": {}, "counts": {}})


def _record_attempt_counter(path: Path | None, name: str) -> None:
    """Record D/retry attempts that intentionally do not mark a case done."""
    if path is None or name not in ("retried", "discarded"):
        return
    progress = _load_progress(path)
    progress.setdefault("counts", {})[name] = int(
        progress.get("counts", {}).get(name, 0)
    ) + 1
    _save_progress(path, progress)


def _mark_case_completed(path: Path | None, case_id: str, outcome: str) -> None:
    """Mark a case as handled (Y success / N failure / archive)."""
    if path is None:
        return
    progress = _load_progress(path)
    progress.setdefault("cases", {})[case_id] = {
        "status": "done",
        "outcome": outcome,
        "updated_at": datetime.now().isoformat(),
    }
    _save_progress(path, progress)


def _is_case_completed(path: Path | None, case_id: str) -> bool:
    if path is None:
        return False
    case = _load_progress(path).get("cases", {}).get(case_id, {})
    return case.get("status") == "done"


def _should_skip_case(args, path: Path | None, case_id: str) -> bool:
    """Only Resume skips processed cases; Append may re-collect them."""
    return bool(
        getattr(args, "stage3", False)
        and getattr(args, "collection_intent", "new") == "resume"
        and _is_case_completed(path, case_id)
    )


def _session_summary_path(session_dir: Path, session_id: str) -> Path:
    """One summary per session id; concurrent/later sessions cannot collide."""
    return session_dir / f"session_summary_{session_id}.json"


def _reconcile_progress_from_disk(progress_path, directories) -> None:
    """Repair progress after a crash between the data write and progress write.

    No single-file atomic write can make NPZ + manifest + progress consistent.
    On startup every saved episode is checked: the NPZ must exist and load,
    and its manifest must carry a recognised terminal outcome.  Only then is
    the case marked done.  Archives are included so a protective-termination
    archive saved just before a crash is not re-collected on Resume.
    """
    if progress_path is None:
        return
    progress = _load_progress(progress_path)
    cases = progress.setdefault("cases", {})
    candidates: dict[str, tuple[str, str, str]] = {}
    terminal = {"success", "failure", "archive"}
    for directory in directories:
        if directory is None or not Path(directory).is_dir():
            continue
        directory = Path(directory)
        for manifest_path in sorted(directory.glob("*.manifest.json")):
            try:
                payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            case_id = payload.get("case_id")
            outcome = str(payload.get("outcome") or "").lower()
            if not case_id or outcome not in terminal:
                continue
            # run_id.manifest.json -> run_id.npz (with_suffix would produce
            # run_id.manifest.npz and silently miss the saved episode).
            npz_path = manifest_path.with_name(
                manifest_path.name[:-len(".manifest.json")] + ".npz"
            )
            if not npz_path.exists():
                continue
            try:
                with np.load(npz_path, allow_pickle=False) as data:
                    if "frames" not in data or "masks" not in data:
                        continue
            except Exception:
                continue
            created = str(payload.get("created_at") or "")
            previous = candidates.get(str(case_id))
            if previous is None or created >= previous[0]:
                candidates[str(case_id)] = (created, outcome, str(manifest_path))
    changed = False
    for case_id, (created, outcome, manifest_path) in candidates.items():
        if cases.get(case_id, {}).get("status") != "done":
            cases[case_id] = {
                "status": "done",
                "outcome": outcome,
                "updated_at": created or datetime.now().isoformat(),
                "recovered_from": manifest_path,
            }
            changed = True
    if changed:
        _save_progress(progress_path, progress)


# ---------------------------------------------------------------------------
# Collection
# ---------------------------------------------------------------------------

def collect(args) -> int:
    global _STATUS
    # Resolve the mode before anything else so the banner and every subsequent
    # state line are unambiguous.
    if args.mode is None:
        args.mode = "racing"
        print("DEFAULT MODE: RACING (no --mode specified).", flush=True)
        print("WARNING: using Racing mode. Pass --mode recovery for Recovery collection.",
              flush=True)
    _CONTEXT["mode"] = args.mode
    if args.stage3 and args.stage3b:
        raise ValueError("--stage3 (3A) and --stage3b are mutually exclusive")
    if getattr(args, "stage3", False) and args.mode != "recovery":
        raise ValueError(
            "--stage3 is a Recovery Mode profile; pass --mode recovery. "
            "Racing demonstrations remain Stage 2 behaviour."
        )
    if getattr(args, "stage3b", False) and args.mode != "racing":
        raise ValueError("--stage3b is Policy Correction; pass --mode racing")

    common.automatic.require_operator_input_access()
    device = resolve_device(args.device)
    network, class_masks, payload = model.load_checkpoint(args.checkpoint, device)
    class_labels = payload.get("class_labels") or [
        common.mask_label(mask) for mask in class_masks
    ]
    decision_frames = int(payload.get("decision_frames", common.DECISION_FRAMES))
    state_path = common.resolve_state_path(args.state)
    checkpoint_hash = stage2_manifest.sha256_file(args.checkpoint)
    source_state_hash = stage2_manifest.sha256_file(state_path)

    model_limiter = steering.SteeringLimiter.from_class_masks(
        class_masks, args.max_steer_seconds
    )
    teacher_limiter = steering.SteeringLimiter.from_class_masks(
        class_masks, args.max_steer_seconds
    )

    cases = _load_case_queue(args)
    _print_mode_banner(args, cases, state_path, args.checkpoint, class_labels)
    print(f"Checkpoint SHA-256: {checkpoint_hash[:16]}...", flush=True)
    print(f"Start state SHA-256: {source_state_hash}", flush=True)
    _print_controls(args.mode, racing_auto_teacher=args.racing_auto_teacher,
                    stage3=args.stage3, stage3b=args.stage3b)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.output_dir:
        session_dir = Path(args.output_dir)
    elif args.output:
        session_dir = Path(args.output).parent
    else:
        session_dir = common.DEMONSTRATION_DIR / f"stage2_session_{stamp}"
    session_dir.mkdir(parents=True, exist_ok=True)

    # Stage 3: persistent session id, progress tracking and split output dirs.
    args.session_id = getattr(args, "session_id", None) or f"session_{stamp}"
    progress_path = _progress_path(args)
    correction_profile = bool(args.stage3 or args.stage3b)
    success_dir = session_dir / "success" if correction_profile else None
    failure_dir = session_dir / "failure" if correction_profile else None
    archive_dir = session_dir / "archive" if correction_profile else None
    for directory in (success_dir, failure_dir, archive_dir):
        if directory is not None:
            directory.mkdir(parents=True, exist_ok=True)
    if correction_profile:
        if args.collection_intent == "new":
            _reset_progress_for_new(progress_path)
        # Recover progress for cases whose data was saved but whose progress
        # entry was lost to a crash between the two writes.  Include archives
        # and the legacy session root so protective-termination data is also
        # accounted for.
        _reconcile_progress_from_disk(
            progress_path, [success_dir, failure_dir, archive_dir, session_dir]
        )

    _STATUS = OperatorStatus(enabled=not args.no_status_window)

    # One bridge for the whole session.  Closing it while mGBA is paused
    # deadlocks on macOS: Lua needs frame callbacks to accept a connection.
    runtime_state_path = common.TMP_DIR / f"collection_runtime_{os.getpid()}.state"
    runtime_state_path.parent.mkdir(parents=True, exist_ok=True)
    reader = None
    results: list[dict] = []
    try:
        reader = common.open_bridge(
            state_path=runtime_state_path,
            port=args.port,
            initial_state_path=None if args.no_reset else state_path,
        )
        if stage2_manifest.sha256_file(state_path) != source_state_hash:
            raise RuntimeError(
                f"Source Save State changed during bridge startup: {state_path}. "
                "Collection aborted to protect the original state."
            )

        if not args.no_self_check:
            _announce(
                "STARTUP SELF-CHECK",
                "Checking the game pause, Lua responsiveness, race resume and "
                "a state reload on this same connection. Do not press keys.",
                keys="No action required.",
            )
            paused_samples = common.pause_game(reader)
            common.resume_game(reader, paused_time=paused_samples[-1].get("time"))
            checked = common.load_start_state(reader)
            if not common.is_valid_start_state(checked):
                raise RuntimeError("Startup self-check restored an invalid race state")
            if stage2_manifest.sha256_file(state_path) != source_state_hash:
                raise RuntimeError("Source Save State changed during the self-check")
            reader.last_paused_time = None
            _announce(
                "SELF-CHECK PASSED",
                f"Race time froze at {paused_samples[-1].get('time')} and resumed; "
                f"a retry state reload worked on the same Lua connection.",
                keys=("Next: MODEL DRIVING, then READY FOR TEACHER."
                      if args.mode == "recovery" else "Next: TEACHER DRIVING."),
            )

        stopped = False
        continue_current_race = False
        races_completed = 0
        args.active_parent_race_id = args.parent_race_id or f"{args.session_id}_race_001"
        for case_index, case in enumerate(cases, 1):
            case_id = case.case_id if case is not None else "racing"
            if _should_skip_case(args, progress_path, case_id):
                print(f"Skipping completed case: {case_id}", flush=True)
                continue
            attempt = 1
            while True:
                _CONTEXT.update({
                    "case": case_id,
                    "attempt": attempt,
                    "total": len(cases),
                    "source": "none",
                    "labels": 0,
                    "conflicts": 0,
                })
                model_limiter.reset()
                teacher_limiter.reset()
                outcome: dict = {}
                result = _run_episode(
                    args, device, network, class_masks, class_labels,
                    decision_frames, state_path, model_limiter, teacher_limiter,
                    case, checkpoint_hash, reader=reader, attempt=attempt,
                    case_index=case_index, total_cases=len(cases),
                    session_dir=session_dir, outcome=outcome,
                    success_dir=success_dir, failure_dir=failure_dir,
                    archive_dir=archive_dir,
                    continue_current_race=continue_current_race,
                )
                if args.stage3b and result == "race_complete":
                    results.append(outcome)
                    races_completed += 1
                    if args.max_races and races_completed >= args.max_races:
                        stopped = True
                        break
                    attempt += 1
                    continue_current_race = False
                    args.active_parent_race_id = (
                        args.parent_race_id or
                        f"{args.session_id}_race_{races_completed + 1:03d}"
                    )
                    _announce("NEXT RACE", "Loading the configured race start state.",
                              keys="No action required.")
                    continue
                if (args.stage3b and not outcome.get("stop_session")
                        and result in ("save", "fail", "retry", "discard")):
                    if result == "retry":
                        # In 3B D discards only this local episode; it never
                        # reloads or replays the race.
                        outcome.update({"action": "discard", "labels": 0})
                    results.append(outcome)
                    attempt += 1
                    continue_current_race = True
                    _announce(
                        "MODEL RESUMED",
                        "The correction buffer is clear; continuing the same race under CNN control.",
                        keys="T = new correction | Q = end session",
                    )
                    continue
                if result == "retry":
                    _record_attempt_counter(progress_path, "retried")
                    attempt += 1
                    _announce(
                        "RETRYING CASE",
                        f"Attempt {attempt - 1} was discarded from memory only. "
                        f"Reloading the same start state for attempt {attempt}; "
                        "nothing was deleted from disk and no Lua reload is needed.",
                        keys="No action required; wait for MODEL DRIVING.",
                    )
                    continue
                if not outcome:
                    outcome = {
                        "action": result,
                        "case_id": case_id,
                        "attempt": attempt,
                        "labels": 0,
                        "conflicts": 0,
                    }
                # A case moves to the next one for save / fail / archive; retry
                # and discard stay in memory only and are never marked done.
                if result == "save":
                    _mark_case_completed(progress_path, case_id, "success")
                elif result == "fail":
                    _mark_case_completed(progress_path, case_id, "failure")
                elif result == "archive":
                    _mark_case_completed(progress_path, case_id, "archive")
                elif result == "discard":
                    _record_attempt_counter(progress_path, "discarded")
                results.append(outcome)
                if result == "error":
                    stopped = True
                elif result == "stop" or outcome.get("stop_session"):
                    stopped = True
                break
            if stopped:
                break

        actions = [row.get("action") for row in results]
        progress_counts = _load_progress(progress_path).get("counts", {})
        summary = {
            "schema": "stage2_session_summary_v1",
            "created_at": datetime.now().isoformat(),
            "mode": args.mode,
            "checkpoint": str(args.checkpoint),
            "checkpoint_sha256": checkpoint_hash,
            "start_state": str(state_path),
            "source_state_sha256": source_state_hash,
            "case_count": len(cases),
            "executed_cases": len(results),
            "stopped_early": stopped,
            "session_token": getattr(reader, "session_token", None),
            "collection_id": getattr(args, "collection_id", None),
            "session_id": getattr(args, "session_id", None),
            "collection_intent": getattr(args, "collection_intent", None),
            "progress_counts": progress_counts,
            "saved": actions.count("save"),
            "retried": actions.count("retry"),
            "discarded": actions.count("discard"),
            "failed": actions.count("fail"),
            "archived": actions.count("archive"),
            "error": actions.count("error"),
            "results": results,
            "saved_files": [row["path"] for row in results if row.get("path")],
            "saved_labels": sum(int(row.get("labels", 0)) for row in results
                                if row.get("action") == "save"),
        }
        summary_path = common.write_json(
            _session_summary_path(session_dir, args.session_id), summary)
        _announce(
            "SESSION COMPLETE",
            f"{summary['executed_cases']}/{len(cases)} cases handled; "
            f"{summary['saved_labels']} valid labels saved to {session_dir}.",
            keys="Close the terminal when ready; no further Lua load is needed.",
        )
        print(f"Session summary: {summary_path}", flush=True)
        return 0 if all(row.get("action") != "error" for row in results) else 1
    except KeyboardInterrupt:
        _announce("SESSION ERROR", "Interrupted by user; no automatic save was performed.")
        return 130
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        _announce(
            "SESSION ERROR",
            f"Collection stopped before a valid result: {error}",
            keys="Inspect the message above; no case was auto-saved.",
        )
        return 1
    finally:
        if reader is not None:
            reader.close()
        if _STATUS is not None:
            _STATUS.close()
            _STATUS = None


def _run_episode(
    args, device, network, class_masks, class_labels, decision_frames,
    state_path, model_limiter, teacher_limiter, case, checkpoint_hash,
    *, reader, attempt: int, case_index: int, total_cases: int,
    session_dir: Path, outcome: dict,
    success_dir: Path | None = None, failure_dir: Path | None = None,
    archive_dir: Path | None = None,
    continue_current_race: bool = False,
) -> str:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    case_id = case.case_id if case is not None else "racing"
    base_run_id = args.run_id or f"c{case_index:02d}_{case_id}_{stamp}"
    run_id = f"{base_run_id}_a{attempt:02d}"
    # Do not check for collisions here: the final destination depends on the
    # operator's Y/N/D or archive choice, which is known only at save time.
    output = session_dir / f"{run_id}.npz"

    audit = {
        "sources": [], "pre_action_frames": [], "student_masks": [],
        "requested_masks": [], "executed_masks": [], "teacher_labels": [],
        "override_reasons": [], "frame_starts": [], "frame_ends": [],
        "parent_race_ids": [], "case_ids": [],
    }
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
    exclusion_reasons: set[str] = set()
    start = time.monotonic()
    deadline = start + args.max_seconds if args.max_seconds > 0 else None

    finish_tracker = evaluation.FinishTracker()
    recovery_tracker: evaluation.RecoveryTracker | None = None
    sm: control_source.ControlStateMachine | None = None
    auto_end = case is not None and not args.no_auto_end

    try:
        if not args.no_wait and attempt == 1 and case_index == 1:
            input("Press Enter here, then keep the mGBA window focused: ")
        if common.is_game_paused(reader.read()):
            # The previous attempt left the race at the decision screen.  A
            # retry and the next case both continue on the same connection.
            common.resume_game(reader, paused_time=getattr(reader, "last_paused_time", None))
        if continue_current_race:
            state = reader.read()
            print("Continuing the current Stage 3B race without reloading state.", flush=True)
        elif attempt > 1 or not _first_attempt_of_session(reader):
            state = common.load_start_state(reader)
            print(f"Restored the same start state from the runtime copy: {state_path}",
                  flush=True)
        elif args.no_reset:
            state = reader.read()
            reader.save_state()
            print("Captured the current game frame as the retry start.", flush=True)
        else:
            state = reader.read()
            print(f"Loaded start state before bridge connection: {state_path}", flush=True)
        reader.session_case_loaded = True
        _debug(
            "START_STATE",
            race_state=state.get("race_state"),
            lap=state.get("lap"),
            frame=state.get("frame"),
            time=state.get("time"),
        )

        if args.mode == "recovery":
            _announce(
                "MODEL DRIVING",
                f"Case {case_index}/{total_cases} ({case_id}), attempt {attempt}. "
                "Wait for READY FOR TEACHER; the disturbance is automatic.",
                keys="T = emergency takeover | Q = stop session",
            )
        else:
            if args.racing_auto_teacher:
                _announce(
                    "TEACHER CONTROL",
                    "Drive the race manually. C is not used in Racing mode.",
                    keys="X/Z/S/arrows = drive | E = hand back | Q = stop session",
                )
            else:
                _announce(
                    "MODEL DRIVING",
                    "Press T to take over for Racing demonstration.",
                    keys="T = take over | Q = stop session",
                )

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
            racing_auto_teacher=args.racing_auto_teacher,
            human_correction=bool(args.stage3 or args.stage3b),
            correction_on_takeover=args.stage3b,
        )

        last_state_before: dict | None = None
        state_before: dict | None = None
        last_predicted = 0
        predicted_mask = 0
        frame_end = start_frame
        active_teacher_reason: str | None = None
        teacher_release_frame: int | None = None
        teacher_release_lap: int | None = None
        teacher_release_cp: int | None = None
        final_decision: control_source.ControlDecision | None = None
        protection_termination = False
        model_decisions = 0
        correction_decisions = 0

        while (args.max_decisions == 0 or decisions < args.max_decisions) and \
              (deadline is None or time.monotonic() < deadline) and \
              (not args.stage3 or args.max_model_decisions == 0 or
               model_decisions < args.max_model_decisions) and \
              (not args.stage3 or args.max_correction_decisions == 0 or
               correction_decisions < args.max_correction_decisions):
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

            inputs = control_source.ControlInputs(
                frame_now=frame_now,
                predicted_mask=predicted_mask,
                teacher_mask=common.read_operator_driving_mask(),
                **_read_control_keys(),
            )
            decision = sm.decide(inputs)
            transition_events = list(decision.events)

            if any(event.get("type") == "perturbation_start" for event in decision.events):
                _announce(
                    "DISTURBANCE IN PROGRESS",
                    f"Case {case_id}: injecting {common.mask_label(case.action_mask)} "
                    f"for {case.duration_frames} frames. Do not touch the controls.",
                    keys="Wait; the pause and READY prompt are automatic.",
                )

            if decision.pause_simulator:
                ending = (sm.state == control_source.ControlState.SESSION_END)
                if ending:
                    summary = {
                        "case_id": case_id,
                        "attempt": attempt,
                        "labels": int(sum(sup_supervisable_flags)),
                        "conflicts": conflicts,
                        "exclusion_reasons": sorted(exclusion_reasons),
                    }
                    status = "STOP REQUESTED" if sm.stop_requested else "CASE COMPLETE"
                    decision = _pause_and_poll(
                        sm, decision, state_before, predicted_mask, reader=reader,
                        status=status,
                        message=_result_message(summary, stop_requested=sm.stop_requested),
                        keys=("Y=save+stop | N=discard+stop | C=cancel"
                              if sm.stop_requested else
                              ("Y=success+next | N=failure+next | D=discard+retry"
                               if sm.human_correction else
                               "Y=save+next case | N=retry this case | D=discard+next case")),
                    )
                else:
                    decision = _pause_and_poll(
                        sm, decision, state_before, predicted_mask, reader=reader,
                        status="READY FOR TEACHER",
                        message=(
                            f"The disturbance ended and the race is frozen. "
                            f"Case {case_index}/{total_cases}, attempt {attempt}.\n"
                            "Press C when you are ready; then you are in control."
                        ),
                        keys="C = resume & take control | other keys ignored while paused",
                    )
                decision.events = transition_events + list(decision.events)
                if decision.observation is not None:
                    observation = decision.observation
                if decision.telemetry is not None:
                    state_before = decision.telemetry
                    frame_now = int(state_before.get("frame", frame_now))
                if ending:
                    final_decision = decision
                    break

            if decision.session_decision != control_source.SessionDecision.PENDING:
                final_decision = decision
                break

            if decision.step_frames <= 0:
                continue

            _CONTEXT["source"] = decision.source.value
            _CONTEXT["frame"] = frame_now
            frame_start, state_after = reader.step_keys(
                decision.executed_mask, decision.step_frames, start_frame=frame_now,
            )
            decisions += 1
            if decision.source == control_source.ActionSource.TEACHER:
                correction_decisions += 1
            else:
                model_decisions += 1
            frame_end = int(state_after.get("frame", frame_start))
            _debug(
                "DECISION",
                decisions=decisions,
                frame=frame_end,
                predicted=last_predicted,
                executed=decision.executed_mask,
                source=decision.source.value,
            )

            for event in decision.events:
                etype = event.get("type", "")
                if etype == "teacher_auto_takeover":
                    active_teacher_reason = "active_disturbance"
                elif etype == "teacher_takeover":
                    active_teacher_reason = (
                        args.takeover_reason
                        or ("policy_correction" if args.stage3b
                            else "racing_demonstration" if args.mode == "racing"
                            else "model_failure")
                    )
                    _announce(
                        "TEACHER CONTROL",
                        f"Manual takeover ({active_teacher_reason}). "
                        "Drive to correct the line; press E when done.",
                        keys="X/Z/S/arrows = drive | E = hand back | releasing keys stays teacher",
                    )
                elif etype == "teacher_release":
                    active_teacher_reason = None
                    teacher_release_frame = frame_end
                    teacher_release_lap = state_after.get("lap")
                    teacher_release_cp = state_after.get("cp")
                    # Post-training §2: recovery timing starts when control
                    # actually returns to the model, not when the disturbance
                    # ended and certainly not while waiting at the pause menu.
                    if case is not None and recovery_tracker is None:
                        recovery_tracker = evaluation.RecoveryTracker(
                            case=case,
                            release_frame=frame_end,
                            release_lap=teacher_release_lap,
                            release_cp=teacher_release_cp,
                        )
                    _announce(
                        "MODEL RESUMED",
                        "The CNN has control again; observing the next gate or a "
                        "bounded timeout.",
                        keys="T = take over again | Q = stop session",
                    )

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
            else:
                requested_mask = predicted_mask
                teacher_label = -1
                override_reason = ""
                if any(event.get("type") == "steering_limiter_override"
                       for event in decision.events):
                    override_reason = "steering_limiter"

            audit["sources"].append(decision.source.value)
            audit["pre_action_frames"].append(frame_now)
            audit["student_masks"].append(int(predicted_mask))
            audit["requested_masks"].append(int(requested_mask))
            audit["executed_masks"].append(int(decision.executed_mask))
            audit["teacher_labels"].append(int(teacher_label))
            audit["override_reasons"].append(override_reason)
            audit["frame_starts"].append(int(frame_start))
            audit["frame_ends"].append(frame_end)
            audit["parent_race_ids"].append(
                getattr(args, "active_parent_race_id", None) or args.parent_race_id or ""
            )
            audit["case_ids"].append(case_id if case is not None else "")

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
                    _CONTEXT["labels"] = int(sum(sup_supervisable_flags))
                    if not decision.supervisable:
                        conflicts += 1
                        _CONTEXT["conflicts"] = conflicts
                        if decision.conflict_reason:
                            exclusion_reasons.update(
                                part.strip()
                                for part in decision.conflict_reason.split(";")
                                if part.strip()
                            )
                    if decision.intent_mask == 0 and not decision.supervisable:
                        exclusion_reasons.add("teacher_release_not_in_v8_action_space")

            finish_events = finish_tracker.update(state_after)
            for fevent in finish_events:
                etype = fevent.get("type", "")
                print(f"  [{etype}] frame={fevent.get('frame')}", flush=True)

            if recovery_tracker is not None and not recovery_tracker.done:
                step_elapsed = max(0, frame_end - int(frame_start))
                rec_events = recovery_tracker.update(
                    state_after, step_elapsed,
                    official_finish=finish_tracker.official is not None,
                )
                for revent in rec_events:
                    print(f"  [{revent.get('type')}] frame={revent.get('frame', '?')}",
                          flush=True)

            for event in decision.events:
                etype = event.get("type", "")
                if etype in ("teacher_takeover", "teacher_auto_takeover"):
                    print(f"  teacher source frame={event.get('frame', '?')} "
                          f"reason={active_teacher_reason or args.takeover_reason or 'manual'}",
                          flush=True)
                elif etype == "teacher_conflict":
                    print(f"  [teacher_conflict] frame={event.get('frame', '?')} "
                          f"reason={event.get('reason', '')}", flush=True)

            if args.progress_every and decisions % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                print(
                    f"decision={decisions} rate={decisions / elapsed:.1f}/s "
                    f"source={decision.source.value} "
                    f"executed={common.mask_label(decision.executed_mask)} "
                    f"corrections={corrections} conflicts={conflicts} "
                    f"lap={state_after.get('lap')} cp={state_after.get('cp')}",
                    flush=True,
                )

            if auto_end and teacher_release_frame is not None:
                lap_now, cp_now = state_after.get("lap"), state_after.get("cp")
                passed_gate = (
                    isinstance(lap_now, int) and isinstance(cp_now, int)
                    and isinstance(teacher_release_lap, int)
                    and isinstance(teacher_release_cp, int)
                    and (
                        lap_now > teacher_release_lap
                        or (lap_now == teacher_release_lap and cp_now != teacher_release_cp)
                    )
                )
                post_teacher_timeout = (
                    frame_end - teacher_release_frame >= args.post_teacher_max_frames
                )
                if passed_gate or post_teacher_timeout:
                    reason = "post_teacher_gate" if passed_gate else "post_teacher_timeout"
                    _announce(
                        "CASE COMPLETE",
                        f"[{reason}] at frame {frame_end}. "
                        f"{int(sum(sup_supervisable_flags))} valid labels; "
                        "pausing for save confirmation.",
                    )
                    final_decision = _confirm_case_complete(
                        sm, state_before, predicted_mask, frame_end,
                        reader=reader, case_id=case_id, attempt=attempt,
                        labels=int(sum(sup_supervisable_flags)), conflicts=conflicts,
                        exclusion_reasons=exclusion_reasons,
                    )
                    break

            if finish_tracker.done:
                print("Race officially finished.", flush=True)
                if args.stage3b and not sm.teacher_latched and not sup_frames:
                    # A 3B race with no unconfirmed correction has no dataset
                    # payload to judge. Advance directly to the next race;
                    # already confirmed episodes were saved immediately.
                    outcome.update({
                        "action": "race_complete", "case_id": case_id,
                        "attempt": attempt,
                        "parent_race_id": getattr(args, "active_parent_race_id", None),
                        "finish": {
                            "lap3_crossing": dict(finish_tracker.crossing)
                            if finish_tracker.crossing else None,
                            "official_finish": dict(finish_tracker.official)
                            if finish_tracker.official else None,
                            "settlement_timeout": dict(finish_tracker.timed_out)
                            if finish_tracker.timed_out else None,
                        },
                        "labels": 0, "conflicts": conflicts,
                    })
                    return "race_complete"
                _announce(
                    "CASE COMPLETE",
                    f"Official finish at frame {frame_end}. "
                    f"{int(sum(sup_supervisable_flags))} valid labels; "
                    "pausing for save confirmation.",
                )
                final_decision = _confirm_case_complete(
                    sm, state_before, predicted_mask, frame_end,
                    reader=reader, case_id=case_id, attempt=attempt,
                    labels=int(sum(sup_supervisable_flags)), conflicts=conflicts,
                    exclusion_reasons=exclusion_reasons,
                )
                break

        if final_decision is None and sm is not None and \
                sm.session_decision == control_source.SessionDecision.PENDING:
            # Loop exited via max_decisions or timeout — a protection limit, not
            # a normal correction completion.  Success is not offered.
            protection_termination = True
            _announce(
                "PROTECTION LIMIT",
                f"Max decisions or timeout reached before normal correction. "
                f"{int(sum(sup_supervisable_flags))} valid labels; "
                "pausing for archive / retry.",
            )
            final_decision = _confirm_case_complete(
                sm, state_before, predicted_mask, frame_end,
                reader=reader, case_id=case_id, attempt=attempt,
                labels=int(sum(sup_supervisable_flags)), conflicts=conflicts,
                exclusion_reasons=exclusion_reasons, protection=True,
            )

    except KeyboardInterrupt:
        return "error"
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        _announce(
            "CASE ERROR",
            f"Case {case_id} attempt {attempt}: {error}",
            keys="Nothing was saved for this attempt.",
        )
        outcome.update({
            "action": "error", "case_id": case_id, "attempt": attempt,
            "error": str(error), "labels": int(sum(sup_supervisable_flags)),
            "conflicts": conflicts,
        })
        return "error"

    if sm is None or final_decision is None:
        return "error"
    session_decision = sm.session_decision
    if session_decision == control_source.SessionDecision.RETRY:
        outcome.update({"action": "retry", "case_id": case_id, "attempt": attempt})
        return "retry"
    if session_decision == control_source.SessionDecision.DISCARD:
        _announce("CASE DISCARDED", "This attempt was discarded in memory only; "
                                    "previously saved files were not touched.")
        outcome.update({
            "action": "discard", "case_id": case_id, "attempt": attempt,
            "stop_session": bool(sm.stop_session),
            "labels": 0, "conflicts": conflicts,
        })
        return "stop" if sm.stop_session else "discard"

    finish_result = None
    if finish_tracker.crossing:
        finish_result = {
            "lap3_crossing": dict(finish_tracker.crossing),
            "official_finish": dict(finish_tracker.official) if finish_tracker.official else None,
            "settlement_timeout": dict(finish_tracker.timed_out) if finish_tracker.timed_out else None,
        }
    recovery_result = recovery_tracker.result() if recovery_tracker is not None else None
    termination_reason = "correction_complete" if (args.stage3 or args.stage3b) else None
    if protection_termination:
        termination_reason = "protection_limit"

    # Stage 3: N = failure -> archive separately, never into the success set.
    if session_decision == control_source.SessionDecision.FAIL:
        outcome.update({
            "action": "fail", "case_id": case_id, "attempt": attempt,
            "stop_session": bool(sm.stop_session),
            "labels": int(sum(sup_supervisable_flags)),
            "conflicts": conflicts,
            "recovery": recovery_result,
            "finish": finish_result,
        })
        if sup_frames and failure_dir is not None:
            fail_output = _resolve_output(failure_dir, run_id, args)
            _save_npz(
                fail_output, run_id, args, decision_frames, class_masks, class_labels,
                checkpoint_hash, state_path, case,
                sup_frames, sup_masks, sup_intent_masks, sup_teacher_flags,
                sup_supervisable_flags, sup_conflict_reasons, sup_predicted_masks,
                sup_frame_numbers, sup_frame_ends, sup_timestamps, sup_rows,
                audit, corrections, conflicts, decisions,
                finish_result, recovery_result, attempt=attempt,
                outcome="failure", termination_reason=termination_reason,
            )
            outcome["path"] = str(fail_output)
            outcome["manifest"] = str(fail_output.with_suffix(".manifest.json"))
        _announce(
            "FAILURE ARCHIVED",
            f"Failure labelled for case {case_id}; archived for analysis, not training.",
            keys="No key required; the next case is loading.",
        )
        return "fail"

    # Protection-limit termination: archive the recording without a success /
    # failure label.  Written to archive/ (never the success set) so it stays
    # out of training while remaining available for analysis.
    if session_decision == control_source.SessionDecision.ARCHIVE:
        outcome.update({
            "action": "archive", "case_id": case_id, "attempt": attempt,
            "stop_session": bool(sm.stop_session),
            "labels": int(sum(sup_supervisable_flags)),
            "conflicts": conflicts,
            "exclusion_reasons": sorted(exclusion_reasons),
            "recovery": recovery_result,
            "finish": finish_result,
        })
        if sup_frames:
            archive_output = (
                _resolve_output(archive_dir, run_id, args)
                if archive_dir is not None else output
            )
            validation_ok = _save_npz(
                archive_output, run_id, args, decision_frames, class_masks,
                class_labels, checkpoint_hash, state_path, case,
                sup_frames, sup_masks, sup_intent_masks, sup_teacher_flags,
                sup_supervisable_flags, sup_conflict_reasons, sup_predicted_masks,
                sup_frame_numbers, sup_frame_ends, sup_timestamps, sup_rows,
                audit, corrections, conflicts, decisions,
                finish_result, recovery_result, attempt=attempt,
                outcome="archive", termination_reason=termination_reason,
            )
            outcome["path"] = str(archive_output)
            outcome["manifest"] = str(archive_output.with_suffix(".manifest.json"))
            outcome["validation_ok"] = validation_ok
        _announce(
            "CASE ARCHIVED",
            f"Protection limit reached for case {case_id}; recording archived "
            f"for analysis, not training. Next case starts automatically.",
            keys="No key required; the next case is loading.",
        )
        return "archive"

    if not sup_frames:
        if args.stage3b and finish_result is not None:
            outcome.update({
                "action": "race_complete", "case_id": case_id, "attempt": attempt,
                "parent_race_id": getattr(args, "active_parent_race_id", None),
                "finish": finish_result, "labels": 0, "conflicts": conflicts,
            })
            return "race_complete"
        print("No supervision samples recorded; nothing saved.", flush=True)
        outcome.update({"action": "error", "case_id": case_id, "attempt": attempt,
                        "error": "no teacher samples", "stop_session": bool(sm.stop_session)})
        return "stop" if sm.stop_session else "error"

    save_output = output
    if (args.stage3 or args.stage3b) and success_dir is not None:
        save_output = _resolve_output(success_dir, run_id, args)
    validation_ok = _save_npz(
        save_output, run_id, args, decision_frames, class_masks, class_labels,
        checkpoint_hash, state_path, case,
        sup_frames, sup_masks, sup_intent_masks, sup_teacher_flags,
        sup_supervisable_flags, sup_conflict_reasons, sup_predicted_masks,
        sup_frame_numbers, sup_frame_ends, sup_timestamps, sup_rows,
        audit, corrections, conflicts, decisions,
        finish_result, recovery_result, attempt=attempt,
        outcome="success", termination_reason=termination_reason,
    )
    status = "DATA SAVED" if validation_ok else "DATA SAVED - VALIDATION FAILED"
    _announce(
        status,
        f"{int(sum(sup_supervisable_flags))} valid labels saved; "
        f"{conflicts} excluded. Next case starts automatically.",
        keys="No key required; the next case is loading.",
    )
    outcome.update({
        "action": "save", "case_id": case_id, "attempt": attempt,
        "stop_session": bool(sm.stop_session),
        "labels": int(sum(sup_supervisable_flags)),
        "conflicts": conflicts,
        "exclusion_reasons": sorted(exclusion_reasons),
        "path": str(save_output),
        "manifest": str(save_output.with_suffix(".manifest.json")),
        "validation_ok": validation_ok,
        "recovery": recovery_result,
        "finish": finish_result,
    })
    return "stop" if sm.stop_session else "save"


def _first_attempt_of_session(reader) -> bool:
    """True only before the generated Lua has loaded the source state."""
    return not getattr(reader, "session_case_loaded", False)


def _save_npz(
    output, run_id, args, decision_frames, class_masks, class_labels,
    checkpoint_hash, state_path, case,
    sup_frames, sup_masks, sup_intent_masks, sup_teacher_flags,
    sup_supervisable_flags, sup_conflict_reasons, sup_predicted_masks,
    sup_frame_numbers, sup_frame_ends, sup_timestamps, sup_rows,
    audit, corrections, conflicts, total_decisions,
    finish_result, recovery_result, *, attempt: int = 1,
    outcome: str | None = None, termination_reason: str | None = None,
) -> bool:
    case_id = case.case_id if case is not None else None
    case_split = getattr(case, "split", None) if case is not None else args.case_split

    payload = {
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

    manifest = stage2_manifest.CollectionManifest(
        run_id=run_id,
        mode=args.mode,
        attempt=attempt,
        checkpoint_path=str(args.checkpoint),
        checkpoint_sha256=checkpoint_hash,
        class_masks=[int(mask) for mask in class_masks],
        class_labels=list(class_labels),
        decision_frames=decision_frames,
        fps=float(common.FPS),
        max_steer_seconds=args.max_steer_seconds,
        state_path=str(state_path),
        parent_race_id=(getattr(args, "active_parent_race_id", None)
                        or args.parent_race_id),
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
        collection_id=getattr(args, "collection_id", None),
        session_id=getattr(args, "session_id", None),
        episode_id=run_id,
        correction_steps=corrections,
        correction_frames=corrections * decision_frames,
        outcome=outcome,
        termination_reason=termination_reason,
        data_source=("policy_correction" if getattr(args, "stage3b", False)
                     else "controlled_recovery" if getattr(args, "stage3", False)
                     else "racing_demonstration" if args.mode == "racing"
                     else None),
    )
    manifest_path = output.with_suffix(".manifest.json")
    manifest.write(manifest_path)

    validation = stage2_manifest.validate_npz(output, manifest.to_dict())
    print(f"  NPZ validation: {'PASSED' if validation.valid else 'FAILED'}", flush=True)
    if not validation.valid:
        print(f"  NPZ errors: {validation.errors}", flush=True)
    for warning in validation.warnings:
        print(f"  NPZ warning: {warning}", flush=True)
    print(
        f"Saved {len(sup_masks)} samples ({corrections} teacher, "
        f"{int(sum(sup_supervisable_flags))} supervisable, {conflicts} conflicts, "
        f"{total_decisions} total audit steps) to {output}",
        flush=True,
    )
    print(f"Manifest: {manifest_path}", flush=True)
    print(f"Labels: {common.format_masks(sup_masks)}", flush=True)
    return bool(validation.valid)


def main() -> int:
    return collect(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
