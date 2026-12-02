"""Pure-logic control source state machine for Stage 2 DAgger collection.

Coordinates three action sources — Model, Perturbation, Teacher — plus a
paused state that waits for explicit human confirmation before resuming the
simulator.  The module has no mGBA, keyboard or torch dependency so it can be
unit-tested with synthetic inputs.

Design invariants
-----------------
* ``intent_mask`` is always the teacher's raw keyboard mask (0 when the
  teacher is not active).  ``executed_mask`` is what is actually sent to the
  emulator.  They differ only when the deployment steering limiter would
  override the teacher's input; the raw intent is still recorded.
* A teacher sample with ``mask == 0`` (all driving keys released) is a valid
  human-control record, but it is only supervisable when ``0`` is part of the
  checkpoint's action table.  The V8 checkpoint currently does not include a
  release class, so such samples are recorded with ``supervisable=False``.
* Samples whose intent is outside the checkpoint action table, or that the
  steering limiter would rewrite, are marked as conflicts and excluded from
  V8 supervision by default.  The V8 action space is never modified.
* Human takeover and end-of-teaching are triggered by two independent keys
  (latch semantics).  Releasing every driving key does NOT end a teaching
  segment — it merely produces a ``mask=0`` sample.
* After a perturbation ends the simulator is paused (``pause_simulator=True``)
  and a confirmation key must be pressed before the simulator resumes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol

from . import common, dataset


# ---------------------------------------------------------------------------
# Control keys (physical key names; resolved by automatic.key_down at runtime)
# ---------------------------------------------------------------------------

CONTROL_KEYS = {
    "takeover": "t",        # press to enter teacher mode (latch on)
    "end_teaching": "e",    # press to exit teacher mode (latch off)
    "confirm": "c",         # press to resume after a perturbation pause
    "stop": "q",            # press to end the session -> save/retry/discard
    "save": "y",            # press at session end to save the recording
    "retry": "n",           # press at session end to retry from scratch
    "discard": "d",         # press at session end to discard and exit
}


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class ActionSource(str, Enum):
    """Who produced the executed mask this decision step."""
    MODEL = "model"
    PERTURBATION = "perturbation"
    TEACHER = "teacher"
    NONE = "none"           # paused or session-ended: no mask executed


class ControlState(str, Enum):
    """High-level state of the controller."""
    RACING = "racing"                   # model or teacher driving
    PERTURBATION = "perturbation"       # perturbation action being injected
    AWAITING_CONFIRM = "awaiting_confirm"   # paused after perturbation
    SESSION_END = "session_end"         # stopped, awaiting save/retry/discard


class SessionDecision(str, Enum):
    PENDING = "pending"
    SAVE = "save"
    RETRY = "retry"
    DISCARD = "discard"


# ---------------------------------------------------------------------------
# Limiter protocol (structural typing; SteeringLimiter satisfies this)
# ---------------------------------------------------------------------------

class _LimiterLike(Protocol):
    def apply(self, mask: int, frame_now: int) -> tuple[int, bool]: ...
    def reset(self) -> None: ...


# ---------------------------------------------------------------------------
# Data containers
# ---------------------------------------------------------------------------

@dataclass
class ControlInputs:
    """Polled state for one decision step.

    All ``*_held`` fields reflect whether the physical key is currently down
    (level-triggered).  The state machine detects rising edges internally so
    callers only need to poll ``key_down`` each step.
    """
    frame_now: int
    predicted_mask: int
    teacher_mask: int
    takeover_key_held: bool = False
    end_teaching_key_held: bool = False
    confirm_key_held: bool = False
    stop_key_held: bool = False
    save_key_held: bool = False
    retry_key_held: bool = False
    discard_key_held: bool = False
    race_finished: bool = False


@dataclass
class ControlDecision:
    """Everything the caller needs to execute one decision step."""
    source: ActionSource
    state: ControlState
    intent_mask: int
    executed_mask: int
    step_frames: int
    record: bool
    supervisable: bool
    conflict_reason: str | None
    pause_simulator: bool
    resume_simulator: bool
    session_decision: SessionDecision
    prompt: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)

    @property
    def is_teacher(self) -> bool:
        return self.source == ActionSource.TEACHER


# ---------------------------------------------------------------------------
# State machine
# ---------------------------------------------------------------------------

class ControlStateMachine:
    """State machine coordinating Model / Perturbation / Teacher sources.

    Parameters
    ----------
    class_masks
        The checkpoint's action table (e.g. ``[0, 1, 16, 17, 32, 33]``).
        Teacher masks not in this set are marked as conflicts.
    decision_frames
        Emulator frames per decision step (4 in the current project).
    mode
        ``"racing"``  — no perturbation; teacher can latch on/off anytime.
        ``"recovery"`` — a perturbation scheduler is provided; after the
        perturbation ends the simulator pauses and waits for confirmation.
        On resume the teacher is auto-latched so they can demonstrate
        recovery without an extra key press.
    perturbation_scheduler
        Optional ``evaluation.PerturbationScheduler`` instance.  Required for
        ``mode="recovery"``.
    model_limiter
        Optional ``SteeringLimiter`` applied to the model's predictions.
    teacher_limiter
        Optional ``SteeringLimiter`` used to detect whether the teacher's
        intent *would* be overridden at deployment.  The teacher's executed
        mask is always the raw intent — the limiter is only consulted for
        conflict detection, never to rewrite the teacher's action.
    keep_student
        If True, model-controlled steps are also recorded (with
        ``supervisable=False``) for offline analysis.
    auto_teacher_on_resume
        Override the mode default: latch teacher mode on when the simulator
        resumes after a perturbation pause.
    """

    def __init__(
        self,
        *,
        class_masks: list[int],
        decision_frames: int,
        mode: str = "racing",
        perturbation_scheduler: _LimiterLike | None = None,
        model_limiter: _LimiterLike | None = None,
        teacher_limiter: _LimiterLike | None = None,
        keep_student: bool = False,
        auto_teacher_on_resume: bool | None = None,
    ) -> None:
        if mode not in ("racing", "recovery"):
            raise ValueError(f"mode must be 'racing' or 'recovery', got {mode!r}")
        if mode == "recovery" and perturbation_scheduler is None:
            raise ValueError("recovery mode requires a perturbation_scheduler")
        self.class_masks: set[int] = set(int(m) for m in class_masks)
        self.decision_frames = int(decision_frames)
        self.mode = mode
        self.perturbation_scheduler = perturbation_scheduler
        self.model_limiter = model_limiter
        self.teacher_limiter = teacher_limiter
        self.keep_student = keep_student
        if auto_teacher_on_resume is None:
            auto_teacher_on_resume = mode == "recovery"
        self.auto_teacher_on_resume = auto_teacher_on_resume

        self.state = ControlState.RACING
        self.teacher_latched = False
        self.session_decision = SessionDecision.PENDING
        self._prev_keys: dict[str, bool] = {}

    # -- public API ---------------------------------------------------------

    def decide(self, inputs: ControlInputs) -> ControlDecision:
        """Process one polled step and return the decision to execute."""
        takeover_pressed = self._pressed("takeover", inputs.takeover_key_held)
        end_teaching_pressed = self._pressed("end_teaching", inputs.end_teaching_key_held)
        confirm_pressed = self._pressed("confirm", inputs.confirm_key_held)
        stop_pressed = self._pressed("stop", inputs.stop_key_held)
        save_pressed = self._pressed("save", inputs.save_key_held)
        retry_pressed = self._pressed("retry", inputs.retry_key_held)
        discard_pressed = self._pressed("discard", inputs.discard_key_held)

        events: list[dict[str, Any]] = []

        # 1. Already in SESSION_END — wait for save / retry / discard
        if self.state == ControlState.SESSION_END:
            return self._handle_session_end(
                save_pressed, retry_pressed, discard_pressed, events
            )

        # 2. Session-end triggers
        if stop_pressed:
            events.append({"type": "session_end", "reason": "stop_key"})
            self._enter_session_end()
            return self._paused_decision(events=events)

        if inputs.race_finished:
            events.append({"type": "session_end", "reason": "race_finished"})
            self._enter_session_end()
            return self._paused_decision(events=events)

        # 3. Perturbation handling (recovery mode, RACING or PERTURBATION)
        if (
            self.perturbation_scheduler is not None
            and self.state in (ControlState.RACING, ControlState.PERTURBATION)
        ):
            sched_source, sched_mask, sched_frames, sched_events = (
                self.perturbation_scheduler.choose(
                    int(inputs.frame_now),
                    int(inputs.predicted_mask),
                    self.decision_frames,
                )
            )
            events.extend(sched_events)

            if sched_source == "perturbation":
                self.state = ControlState.PERTURBATION
                if self.teacher_latched:
                    self.teacher_latched = False
                    self._reset_limiters()
                return ControlDecision(
                    source=ActionSource.PERTURBATION,
                    state=ControlState.PERTURBATION,
                    intent_mask=0,
                    executed_mask=int(sched_mask),
                    step_frames=int(sched_frames),
                    record=False,
                    supervisable=False,
                    conflict_reason=None,
                    pause_simulator=False,
                    resume_simulator=False,
                    session_decision=SessionDecision.PENDING,
                    events=events,
                )

            # scheduler returned "model" — check whether perturbation just ended
            if any(e.get("type") == "control_return" for e in sched_events):
                self.state = ControlState.AWAITING_CONFIRM
                self._reset_limiters()
                events.append({
                    "type": "awaiting_takeover",
                    "frame": int(inputs.frame_now),
                })
                return self._paused_decision(
                    prompt=(
                        "Perturbation ended. The simulator is paused.\n"
                        "  Take over with your driving keys.\n"
                        f"  Press {CONTROL_KEYS['confirm'].upper()} to resume."
                    ),
                    events=events,
                )

        # 4. AWAITING_CONFIRM — wait for confirmation key
        if self.state == ControlState.AWAITING_CONFIRM:
            if confirm_pressed:
                self.state = ControlState.RACING
                if self.auto_teacher_on_resume:
                    self.teacher_latched = True
                    events.append({
                        "type": "teacher_auto_takeover",
                        "frame": int(inputs.frame_now),
                    })
                else:
                    events.append({
                        "type": "resumed",
                        "frame": int(inputs.frame_now),
                    })
                # Return the first post-resume decision with resume_simulator=True
                # so the caller knows to un-pause mGBA before stepping.
                if self.teacher_latched:
                    decision = self._handle_teacher(inputs, events)
                else:
                    decision = self._handle_model(inputs, events)
                decision.resume_simulator = True
                return decision
            else:
                return self._paused_decision(events=events)

        # 5. RACING — toggle teacher latch, then dispatch
        if takeover_pressed and not self.teacher_latched:
            self.teacher_latched = True
            self._reset_limiters()
            events.append({
                "type": "teacher_takeover",
                "frame": int(inputs.frame_now),
            })
        if end_teaching_pressed and self.teacher_latched:
            self.teacher_latched = False
            self._reset_limiters()
            events.append({
                "type": "teacher_release",
                "frame": int(inputs.frame_now),
            })

        if self.teacher_latched:
            return self._handle_teacher(inputs, events)
        return self._handle_model(inputs, events)

    def reset(self) -> None:
        """Reset for a new episode (e.g. after retry)."""
        self.state = ControlState.RACING
        self.teacher_latched = False
        self.session_decision = SessionDecision.PENDING
        self._prev_keys.clear()
        self._reset_limiters()
        if self.perturbation_scheduler is not None:
            self.perturbation_scheduler.perturbation_start_frame = None
            self.perturbation_scheduler.control_return_frame = None

    def force_session_end(self, reason: str = "external") -> None:
        """Transition to SESSION_END without a key press (max decisions, timeout)."""
        if self.state == ControlState.SESSION_END:
            return
        self._enter_session_end()

    @property
    def session_done(self) -> bool:
        """True once SAVE or DISCARD is chosen (RETRY means restart)."""
        return self.session_decision in (SessionDecision.SAVE, SessionDecision.DISCARD)

    # -- internal helpers ---------------------------------------------------

    def _pressed(self, name: str, held: bool) -> bool:
        """Rising-edge detection: held now but not in the previous call."""
        prev = self._prev_keys.get(name, False)
        self._prev_keys[name] = bool(held)
        return bool(held) and not prev

    def _reset_limiters(self) -> None:
        if self.model_limiter is not None:
            self.model_limiter.reset()
        if self.teacher_limiter is not None:
            self.teacher_limiter.reset()

    def _enter_session_end(self) -> None:
        self.state = ControlState.SESSION_END
        self.teacher_latched = False
        self._reset_limiters()

    def _paused_decision(
        self,
        prompt: str | None = None,
        events: list[dict[str, Any]] | None = None,
    ) -> ControlDecision:
        if prompt is None:
            prompt = (
                f"Session ended. Press "
                f"{CONTROL_KEYS['save'].upper()}=save  "
                f"{CONTROL_KEYS['retry'].upper()}=retry  "
                f"{CONTROL_KEYS['discard'].upper()}=discard"
            )
        return ControlDecision(
            source=ActionSource.NONE,
            state=self.state,
            intent_mask=0,
            executed_mask=0,
            step_frames=0,
            record=False,
            supervisable=False,
            conflict_reason=None,
            pause_simulator=True,
            resume_simulator=False,
            session_decision=self.session_decision,
            prompt=prompt,
            events=events or [],
        )

    def _handle_session_end(
        self,
        save_pressed: bool,
        retry_pressed: bool,
        discard_pressed: bool,
        events: list[dict[str, Any]],
    ) -> ControlDecision:
        decision = SessionDecision.PENDING
        if save_pressed:
            decision = SessionDecision.SAVE
        elif retry_pressed:
            decision = SessionDecision.RETRY
        elif discard_pressed:
            decision = SessionDecision.DISCARD
        if decision != SessionDecision.PENDING:
            self.session_decision = decision
            events.append({"type": "session_decision", "decision": decision.value})
        return self._paused_decision(events=events)

    def _handle_model(
        self, inputs: ControlInputs, events: list[dict[str, Any]]
    ) -> ControlDecision:
        mask = int(inputs.predicted_mask)
        executed_mask = mask
        overridden = False
        if self.model_limiter is not None:
            executed_mask, overridden = self.model_limiter.apply(
                mask, int(inputs.frame_now)
            )
        if overridden:
            events.append({
                "type": "steering_limiter_override",
                "source": "model",
                "intent": mask,
                "executed": executed_mask,
                "frame": int(inputs.frame_now),
            })
        self.state = ControlState.RACING
        return ControlDecision(
            source=ActionSource.MODEL,
            state=ControlState.RACING,
            intent_mask=0,
            executed_mask=executed_mask,
            step_frames=self.decision_frames,
            record=self.keep_student,
            supervisable=False,
            conflict_reason=None,
            pause_simulator=False,
            resume_simulator=False,
            session_decision=SessionDecision.PENDING,
            events=events,
        )

    def _handle_teacher(
        self, inputs: ControlInputs, events: list[dict[str, Any]]
    ) -> ControlDecision:
        intent_mask = int(inputs.teacher_mask)
        executed_mask = intent_mask  # teacher always executes raw intent
        frame_now = int(inputs.frame_now)

        conflict_reasons: list[str] = []

        # Check whether the deployment limiter would override this mask.
        if self.teacher_limiter is not None:
            _, limiter_override = self.teacher_limiter.apply(intent_mask, frame_now)
            if limiter_override:
                conflict_reasons.append("steering_limiter_override")

        # Check whether the intent is in the V8 action table.
        if intent_mask not in self.class_masks:
            if intent_mask == 0:
                conflict_reasons.append("release_not_in_action_space")
            elif common.is_ambiguous_mask(intent_mask):
                conflict_reasons.append("ambiguous_mask")
            else:
                conflict_reasons.append("out_of_action_space")

        conflict_reason = "; ".join(conflict_reasons) if conflict_reasons else None
        supervisable = conflict_reason is None

        if conflict_reason:
            events.append({
                "type": "teacher_conflict",
                "frame": frame_now,
                "intent": intent_mask,
                "reason": conflict_reason,
            })

        self.state = ControlState.RACING
        return ControlDecision(
            source=ActionSource.TEACHER,
            state=ControlState.RACING,
            intent_mask=intent_mask,
            executed_mask=executed_mask,
            step_frames=self.decision_frames,
            record=True,           # always record teacher intent
            supervisable=supervisable,
            conflict_reason=conflict_reason,
            pause_simulator=False,
            resume_simulator=False,
            session_decision=SessionDecision.PENDING,
            events=events,
        )
