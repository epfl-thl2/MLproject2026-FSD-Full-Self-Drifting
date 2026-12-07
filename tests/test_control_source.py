"""Unit tests for the Stage 2 control source state machine.

These tests exercise the pure-logic state machine without any mGBA, keyboard
or torch dependency.  The SteeringLimiter and PerturbationScheduler are real
Stage 1 objects (they are already pure logic).
"""

import sys
import unittest
from pathlib import Path

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import common, dataset, evaluation, steering  # noqa: E402
from src.control_source import (  # noqa: E402
    ActionSource,
    ControlDecision,
    ControlInputs,
    ControlState,
    ControlStateMachine,
    SessionDecision,
)

# Real V8 action table from bc_model_v8.pt: A, Right+A, Left+A (no Release class)
CLASS_MASKS = [1, 17, 33]
DECISION_FRAMES = 4
FPS = 60


def _limiter(max_seconds=0.3, accelerate_mask=1):
    return steering.SteeringLimiter(
        max_seconds=max_seconds, fps=FPS, accelerate_mask=accelerate_mask
    )


def _inputs(frame, predicted_mask=1, teacher_mask=0, **keys):
    return ControlInputs(
        frame_now=frame,
        predicted_mask=predicted_mask,
        teacher_mask=teacher_mask,
        **keys,
    )


class TeacherLatchTests(unittest.TestCase):
    """Constraint 3: independent takeover / end-teaching keys (latch)."""

    def test_takeover_key_latches_teacher_mode(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        # step 1: model driving
        d = sm.decide(_inputs(0, predicted_mask=17))
        self.assertEqual(d.source, ActionSource.MODEL)
        # step 2: press takeover key (rising edge)
        d = sm.decide(_inputs(4, predicted_mask=17, takeover_key_held=True))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertTrue(sm.teacher_latched)
        # step 3: release takeover key — teacher stays latched
        d = sm.decide(_inputs(8, predicted_mask=17, teacher_mask=17))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertTrue(sm.teacher_latched)

    def test_end_teaching_key_unlatches(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        self.assertTrue(sm.teacher_latched)
        # press end-teaching key (rising edge)
        d = sm.decide(_inputs(8, predicted_mask=1, end_teaching_key_held=True))
        self.assertEqual(d.source, ActionSource.MODEL)
        self.assertFalse(sm.teacher_latched)

    def test_releasing_all_driving_keys_does_not_end_teaching(self):
        """Constraint 5: mask=0 is still a valid teacher record."""
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        # teacher holds nothing — mask=0
        d = sm.decide(_inputs(8, predicted_mask=1, teacher_mask=0))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertTrue(sm.teacher_latched)
        self.assertTrue(d.record)          # still recorded
        self.assertEqual(d.intent_mask, 0)


class MaskZeroTests(unittest.TestCase):
    """Constraint 5: mask=0 is valid but not a V8 supervision label."""

    def test_mask_zero_recorded_but_not_supervisable(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        d = sm.decide(_inputs(8, predicted_mask=1, teacher_mask=0))
        self.assertTrue(d.record)
        self.assertFalse(d.supervisable)
        self.assertEqual(d.conflict_reason, "release_not_in_action_space")

    def test_mask_zero_supervisable_when_zero_in_class_table(self):
        sm = ControlStateMachine(
            class_masks=[0, 1, 17], decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        d = sm.decide(_inputs(8, predicted_mask=1, teacher_mask=0))
        self.assertTrue(d.supervisable)
        self.assertIsNone(d.conflict_reason)


class ConflictDetectionTests(unittest.TestCase):
    """Constraint 6: mark conflicts, exclude from V8, don't modify action space."""

    def test_out_of_action_space_mask_is_conflict(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        # B (brake) alone = mask 2, not in CLASS_MASKS
        d = sm.decide(_inputs(8, predicted_mask=1, teacher_mask=2))
        self.assertTrue(d.record)
        self.assertFalse(d.supervisable)
        self.assertIn("out_of_action_space", d.conflict_reason)

    def test_ambiguous_mask_is_conflict(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        # Left + Right = 48
        left_right = (1 << common.KEY_BITS["left"]) | (1 << common.KEY_BITS["right"])
        d = sm.decide(_inputs(8, predicted_mask=1, teacher_mask=left_right))
        self.assertFalse(d.supervisable)
        self.assertIn("ambiguous_mask", d.conflict_reason)

    def test_steering_limiter_override_is_conflict(self):
        """Teacher holds Left past the limiter cap → conflict."""
        max_frames = int(0.3 * FPS)  # 18 frames
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(max_seconds=0.3),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        # hold A+Left = 33 for enough frames to exceed the cap
        frame = 8
        last_override = False
        for _ in range(10):
            d = sm.decide(_inputs(frame, predicted_mask=1, teacher_mask=33))
            frame += DECISION_FRAMES
            if d.conflict_reason and "steering_limiter_override" in d.conflict_reason:
                last_override = True
                break
        self.assertTrue(last_override, "expected steering_limiter_override conflict")
        # intent and executed are still preserved
        self.assertEqual(d.intent_mask, 33)
        self.assertEqual(d.executed_mask, 33)

    def test_valid_teacher_mask_is_supervisable(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        d = sm.decide(_inputs(8, predicted_mask=1, teacher_mask=33))
        self.assertTrue(d.supervisable)
        self.assertIsNone(d.conflict_reason)
        self.assertEqual(d.intent_mask, 33)
        self.assertEqual(d.executed_mask, 33)


class ModelSourceTests(unittest.TestCase):
    def test_model_samples_not_recorded_by_default(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        d = sm.decide(_inputs(0, predicted_mask=17))
        self.assertEqual(d.source, ActionSource.MODEL)
        self.assertFalse(d.record)
        self.assertFalse(d.supervisable)

    def test_keep_student_records_model_samples(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), keep_student=True,
        )
        d = sm.decide(_inputs(0, predicted_mask=17))
        self.assertTrue(d.record)
        self.assertFalse(d.supervisable)

    def test_model_limiter_applied(self):
        max_frames = int(0.3 * FPS)
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(max_seconds=0.3),
        )
        frame = 0
        overridden_seen = False
        for _ in range(10):
            d = sm.decide(_inputs(frame, predicted_mask=32))  # Left
            frame += DECISION_FRAMES
            if d.executed_mask != 32:
                overridden_seen = True
                break
        self.assertTrue(overridden_seen)


class EdgeDetectionTests(unittest.TestCase):
    def test_holding_key_does_not_repeat_trigger(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        events = []
        for _ in range(5):
            d = sm.decide(_inputs(0, predicted_mask=1, takeover_key_held=True))
            events.extend(d.events)
        takeovers = [e for e in events if e.get("type") == "teacher_takeover"]
        self.assertEqual(len(takeovers), 1)


class PerturbationFlowTests(unittest.TestCase):
    """Constraint 4: perturbation ends → pause → confirm → resume."""

    def _recovery_sm(self, trigger_after=0, duration=6):
        case = evaluation.PerturbationCase(
            case_id="left6", action_mask=33, duration_frames=duration,
            trigger_after_frames=trigger_after,
        )
        scheduler = evaluation.PerturbationScheduler(case, start_frame=100)
        return ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="recovery", perturbation_scheduler=scheduler,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )

    def test_perturbation_active_source(self):
        sm = self._recovery_sm(trigger_after=0, duration=6)
        d = sm.decide(_inputs(100, predicted_mask=1))
        self.assertEqual(d.source, ActionSource.PERTURBATION)
        self.assertEqual(d.executed_mask, 33)
        self.assertFalse(d.record)

    def test_perturbation_ends_then_pauses(self):
        sm = self._recovery_sm(trigger_after=0, duration=6)
        # frame 100: perturbation starts (6 frames → ends at 106)
        sm.decide(_inputs(100, predicted_mask=1))
        # frame 104: still in perturbation (2 remaining)
        d = sm.decide(_inputs(104, predicted_mask=1))
        self.assertEqual(d.source, ActionSource.PERTURBATION)
        # frame 108: past perturbation end → control_return → pause
        d = sm.decide(_inputs(108, predicted_mask=1))
        self.assertEqual(d.state, ControlState.AWAITING_CONFIRM)
        self.assertTrue(d.pause_simulator)
        self.assertEqual(d.step_frames, 0)
        self.assertIsNotNone(d.prompt)

    def test_confirm_resumes_and_auto_latches_teacher(self):
        sm = self._recovery_sm(trigger_after=0, duration=6)
        sm.decide(_inputs(100, predicted_mask=1))
        sm.decide(_inputs(104, predicted_mask=1))
        sm.decide(_inputs(108, predicted_mask=1))  # → AWAITING_CONFIRM
        # polling without confirm stays paused
        d = sm.decide(_inputs(108, predicted_mask=1))
        self.assertEqual(d.state, ControlState.AWAITING_CONFIRM)
        # press confirm
        d = sm.decide(_inputs(108, predicted_mask=1, confirm_key_held=True))
        self.assertEqual(d.state, ControlState.RACING)
        self.assertTrue(d.resume_simulator)
        self.assertTrue(sm.teacher_latched)  # auto-teacher in recovery mode
        self.assertEqual(d.source, ActionSource.TEACHER)

    def test_resume_without_auto_teacher_in_racing_mode(self):
        """Racing mode doesn't auto-latch (no perturbation scheduler)."""
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="racing", auto_teacher_on_resume=True,
            model_limiter=_limiter(),
        )
        # In racing mode there's no perturbation, so AWAITING_CONFIRM is
        # never entered naturally.  Force it to test the resume path.
        sm.state = ControlState.AWAITING_CONFIRM
        d = sm.decide(_inputs(100, predicted_mask=1, confirm_key_held=True))
        self.assertEqual(d.state, ControlState.RACING)
        self.assertTrue(sm.teacher_latched)


class SessionEndTests(unittest.TestCase):
    """Constraint 9: save / retry / discard in both modes."""

    def test_stop_key_enters_session_end(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        d = sm.decide(_inputs(4, predicted_mask=1, stop_key_held=True))
        self.assertEqual(d.state, ControlState.SESSION_END)
        self.assertTrue(d.pause_simulator)
        self.assertEqual(d.session_decision, SessionDecision.PENDING)

    def test_race_finished_enters_session_end(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        d = sm.decide(_inputs(0, predicted_mask=1, race_finished=True))
        self.assertEqual(d.state, ControlState.SESSION_END)
        self.assertTrue(d.pause_simulator)

    def test_race_finished_pauses_for_confirmation(self):
        """Official finish pauses the race and waits for Y/N/D confirmation."""
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        d = sm.decide(_inputs(0, predicted_mask=1, race_finished=True))
        self.assertEqual(d.session_decision, SessionDecision.PENDING)
        self.assertTrue(d.pause_simulator)
        self.assertFalse(sm.session_done)
        # The save key then decides the outcome at the pause.
        d = sm.decide(_inputs(4, predicted_mask=1, save_key_held=True))
        self.assertEqual(d.session_decision, SessionDecision.SAVE)
        self.assertTrue(sm.session_done)

    def test_save_retry_discard_at_case_complete(self):
        for key, expected in [
            ("save_key_held", SessionDecision.SAVE),
            ("retry_key_held", SessionDecision.RETRY),
            ("discard_key_held", SessionDecision.DISCARD),
        ]:
            sm = ControlStateMachine(
                class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
                model_limiter=_limiter(),
            )
            sm.decide(_inputs(0, predicted_mask=1))
            sm.force_session_end("post_teacher_gate")
            d = sm.decide(_inputs(8, predicted_mask=1, **{key: True}))
            self.assertEqual(d.session_decision, expected)
            self.assertFalse(d.stop_session)

    def test_q_stop_never_retries_or_starts_a_new_case(self):
        for key, expected in [
            ("save_key_held", SessionDecision.SAVE),
            ("retry_key_held", SessionDecision.DISCARD),
            ("discard_key_held", SessionDecision.DISCARD),
        ]:
            sm = ControlStateMachine(
                class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
                model_limiter=_limiter(),
            )
            sm.decide(_inputs(0, predicted_mask=1))
            sm.decide(_inputs(4, predicted_mask=1, stop_key_held=True))
            d = sm.decide(_inputs(8, predicted_mask=1, **{key: True}))
            self.assertEqual(d.session_decision, expected)
            self.assertTrue(d.stop_session)

    def test_q_stop_can_be_cancelled_with_c(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, stop_key_held=True))
        self.assertTrue(sm.stop_requested)
        d = sm.decide(_inputs(8, predicted_mask=1, confirm_key_held=True))
        self.assertFalse(sm.stop_requested)
        self.assertEqual(sm.session_decision, SessionDecision.PENDING)
        self.assertTrue(d.resume_simulator)
        self.assertEqual(d.state, ControlState.RACING)

    def test_session_done_property(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, stop_key_held=True))
        sm.decide(_inputs(8, predicted_mask=1, save_key_held=True))
        self.assertTrue(sm.session_done)

    def test_reset_clears_state_for_retry(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, stop_key_held=True))
        sm.reset()
        self.assertEqual(sm.state, ControlState.RACING)
        self.assertFalse(sm.teacher_latched)
        self.assertEqual(sm.session_decision, SessionDecision.PENDING)


class IntentVsExecutedTests(unittest.TestCase):
    """Constraint 6: preserve teacher intent and actual executed action."""

    def test_teacher_intent_equals_executed(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        d = sm.decide(_inputs(8, predicted_mask=1, teacher_mask=33))
        self.assertEqual(d.intent_mask, 33)
        self.assertEqual(d.executed_mask, 33)

    def test_teacher_limiter_does_not_rewrite_executed(self):
        """Even when the limiter would override, executed == intent."""
        max_frames = int(0.3 * FPS)
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            model_limiter=_limiter(), teacher_limiter=_limiter(max_seconds=0.3),
        )
        sm.decide(_inputs(0, predicted_mask=1))
        sm.decide(_inputs(4, predicted_mask=1, takeover_key_held=True))
        frame = 8
        for _ in range(10):
            d = sm.decide(_inputs(frame, predicted_mask=1, teacher_mask=32))
            frame += DECISION_FRAMES
            # executed always equals intent, even on conflict
            self.assertEqual(d.executed_mask, d.intent_mask)


class RecoveryFullCycleTests(unittest.TestCase):
    """End-to-end: perturbation → pause → confirm → teacher → end → save."""

    def test_full_recovery_cycle(self):
        case = evaluation.PerturbationCase(
            case_id="left6", action_mask=33, duration_frames=6,
            trigger_after_frames=0,
        )
        scheduler = evaluation.PerturbationScheduler(case, start_frame=100)
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="recovery", perturbation_scheduler=scheduler,
            model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        # perturbation
        d = sm.decide(_inputs(100, predicted_mask=1))
        self.assertEqual(d.source, ActionSource.PERTURBATION)
        # perturbation ends → pause
        d = sm.decide(_inputs(108, predicted_mask=1))
        self.assertEqual(d.state, ControlState.AWAITING_CONFIRM)
        # confirm → teacher auto-latched
        d = sm.decide(_inputs(108, predicted_mask=1, confirm_key_held=True))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertTrue(sm.teacher_latched)
        # teacher drives
        d = sm.decide(_inputs(112, predicted_mask=1, teacher_mask=17))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertTrue(d.supervisable)
        # end teaching — control returns to the CNN and its action executes
        d = sm.decide(_inputs(116, predicted_mask=1, end_teaching_key_held=True))
        self.assertEqual(d.source, ActionSource.MODEL)
        # The executed action is the CNN prediction (1), not the teacher's 17.
        self.assertEqual(d.executed_mask, 1)
        # stop → session end
        d = sm.decide(_inputs(120, predicted_mask=1, stop_key_held=True))
        self.assertEqual(d.state, ControlState.SESSION_END)
        # save
        d = sm.decide(_inputs(124, predicted_mask=1, save_key_held=True))
        self.assertEqual(d.session_decision, SessionDecision.SAVE)
        self.assertTrue(sm.session_done)


class RacingFullCycleTests(unittest.TestCase):
    """End-to-end: model → takeover → teacher → end → discard."""

    def test_full_racing_cycle(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="racing", model_limiter=_limiter(), teacher_limiter=_limiter(),
        )
        # model driving
        d = sm.decide(_inputs(0, predicted_mask=17))
        self.assertEqual(d.source, ActionSource.MODEL)
        # takeover
        d = sm.decide(_inputs(4, predicted_mask=17, takeover_key_held=True))
        self.assertEqual(d.source, ActionSource.TEACHER)
        # teacher corrects with A+Left (33) — a valid V8 action
        d = sm.decide(_inputs(8, predicted_mask=17, teacher_mask=33))
        # end teaching
        d = sm.decide(_inputs(12, predicted_mask=17, end_teaching_key_held=True))
        self.assertEqual(d.source, ActionSource.MODEL)
        # stop → discard
        sm.decide(_inputs(16, predicted_mask=17, stop_key_held=True))
        d = sm.decide(_inputs(20, predicted_mask=17, discard_key_held=True))
        self.assertEqual(d.session_decision, SessionDecision.DISCARD)
        self.assertTrue(sm.session_done)


class ConstructorValidationTests(unittest.TestCase):
    def test_recovery_mode_requires_scheduler(self):
        with self.assertRaises(ValueError):
            ControlStateMachine(
                class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
                mode="recovery",
            )

    def test_invalid_mode_rejected(self):
        with self.assertRaises(ValueError):
            ControlStateMachine(
                class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
                mode="time_attack",
            )


class RacingAutoTeacherTests(unittest.TestCase):
    """Racing mode with --racing-auto-teacher: starts in teacher control."""

    def test_auto_teacher_starts_latched(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="racing", model_limiter=_limiter(), teacher_limiter=_limiter(),
            racing_auto_teacher=True,
        )
        self.assertTrue(sm.teacher_latched)
        d = sm.decide(_inputs(0, predicted_mask=1, teacher_mask=17))
        self.assertEqual(d.source, ActionSource.TEACHER)

    def test_auto_teacher_unlatches_with_e(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="racing", model_limiter=_limiter(), teacher_limiter=_limiter(),
            racing_auto_teacher=True,
        )
        sm.decide(_inputs(0, predicted_mask=1, teacher_mask=17))
        d = sm.decide(_inputs(4, predicted_mask=1, end_teaching_key_held=True))
        self.assertEqual(d.source, ActionSource.MODEL)
        self.assertFalse(sm.teacher_latched)

    def test_racing_no_auto_teacher_starts_model(self):
        """Without --racing-auto-teacher, Racing starts in model mode."""
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="racing", model_limiter=_limiter(), teacher_limiter=_limiter(),
            racing_auto_teacher=False,
        )
        self.assertFalse(sm.teacher_latched)
        d = sm.decide(_inputs(0, predicted_mask=17))
        self.assertEqual(d.source, ActionSource.MODEL)


if __name__ == "__main__":
    unittest.main()
