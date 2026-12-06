"""Unit tests for Recovery-mode auto pause/resume (no mGBA required).

These tests pin down the Stage 2 recovery contract:

* the pause menu is detected from a *frozen race timer* (not ``race_state == 4``
  alone, which is ambiguous with the finish screen);
* resume sends the ``Continue`` action (A) and never Retry (Down+A) or Quit
  (Down+Down+A);
* every pause/resume failure carries a telemetry diagnostic block.

The reader is a scripted fake, so no emulator, Lua bridge or torch is involved.
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import common, control_source, evaluation  # noqa: E402

CLASS_MASKS = [1, 17, 33]  # A, Right+A, Left+A (bc_model_v8.pt)


class _FakeReader:
    """Scripted reader: returns queued states, records injected inputs."""

    def __init__(self, states):
        self._states = list(states)
        self._last = None
        self.step_calls = []       # (mask, frames, continuous)
        self.release_calls = 0
        self.save_calls = 0
        self.load_calls = 0

    def read(self):
        if self._states:
            self._last = self._states.pop(0)
        return self._last

    def step_keys(self, mask, frames, continuous=True, **kwargs):
        self.step_calls.append((int(mask), int(frames), bool(continuous)))
        frame = int(self._last.get("frame", 0)) if self._last else 0
        return frame, (self._last or {})

    def release(self):
        self.release_calls += 1

    def save_state(self):
        self.save_calls += 1

    def load_state(self):
        self.load_calls += 1

    def save_state_path(self, path):
        self.save_calls += 1

    def load_state_path(self, path):
        self.load_calls += 1


class _DeadReader:
    """A reader whose Lua bridge has disconnected."""

    def read(self):
        raise ConnectionError("mGBA disconnected")

    def step_keys(self, *args, **kwargs):
        raise AssertionError("must not inject keys after a disconnect")

    def release(self):
        pass


class _PauseResumeTestCase(unittest.TestCase):
    def setUp(self):
        # The 0.32 s sampling window is pure delay; collapse it for speed.
        patcher = mock.patch.object(common.time, "sleep", return_value=None)
        self.addCleanup(patcher.stop)
        patcher.start()


class ClassifyPauseTests(_PauseResumeTestCase):
    def test_frozen_timer_without_menu_race_state_is_pause_candidate(self):
        """race_state != 4, but frame advances and time freezes -> candidate."""
        first = {"frame": 100, "time": 500, "race_state": 113, "lap": 1, "cp": 5}
        last = {"frame": 120, "time": 500, "race_state": 113, "lap": 1, "cp": 5}
        self.assertEqual(
            common.classify_pause(first, last), "unknown_frozen_timer"
        )

    def test_menu_race_state_and_frozen_timer_is_menu_detected(self):
        first = {"frame": 100, "time": 500, "race_state": 4}
        last = {"frame": 120, "time": 500, "race_state": 4}
        self.assertEqual(common.classify_pause(first, last), "menu_detected")

    def test_running_race_state_is_running(self):
        first = {"frame": 100, "time": 500, "race_state": 113}
        last = {"frame": 120, "time": 503, "race_state": 113}
        self.assertEqual(common.classify_pause(first, last), "running")

    def test_frame_and_time_both_stalled_is_anomaly(self):
        """Frame counter stopped -> the emulator itself is paused, not the menu."""
        first = {"frame": 100, "time": 500, "race_state": 113}
        last = {"frame": 100, "time": 500, "race_state": 113}
        self.assertEqual(common.classify_pause(first, last), "frame_stalled")


class PauseGameTests(_PauseResumeTestCase):
    def test_recognized_menu_reports_no_error(self):
        reader = _FakeReader([
            {"frame": 100, "time": 500, "race_state": 113},
            {"frame": 110, "time": 500, "race_state": 4, "lap": 1, "cp": 6},
            {"frame": 130, "time": 500, "race_state": 4, "lap": 1, "cp": 6},
        ])
        first, last = common.pause_game(reader)
        self.assertEqual(last["pause_state"], "menu_detected")
        self.assertEqual(last["time"], 500)

    def test_frozen_timer_without_menu_is_pending_calibration_not_error(self):
        reader = _FakeReader([
            {"frame": 100, "time": 500, "race_state": 113},
            {"frame": 110, "time": 500, "race_state": 113},
            {"frame": 130, "time": 500, "race_state": 113},
        ])
        first, last = common.pause_game(reader)
        self.assertEqual(last["pause_state"], "unknown_frozen_timer")

    def test_frame_stalled_reports_emulator_anomaly(self):
        reader = _FakeReader([
            {"frame": 100, "time": 500, "race_state": 113},
            {"frame": 100, "time": 500, "race_state": 113},
            {"frame": 100, "time": 500, "race_state": 113},
        ])
        with self.assertRaisesRegex(RuntimeError, "frame counter stopped"):
            common.pause_game(reader)

    def test_lua_disconnect_reports_clear_error(self):
        with self.assertRaisesRegex(RuntimeError, "Lua bridge stopped responding"):
            common.pause_game(_DeadReader())


class ResumeGameTests(_PauseResumeTestCase):
    def test_resume_sends_continue_not_retry_or_quit(self):
        reader = _FakeReader([
            {"frame": 100, "time": 500, "race_state": 4},
            {"frame": 110, "time": 501, "race_state": 113},
            {"frame": 130, "time": 503, "race_state": 113},
        ])
        common.resume_game(reader)
        self.assertEqual(reader.step_calls, [(common.CONTINUE_MASK, 1, False)])
        self.assertEqual(common.CONTINUE_MASK, 1 << common.KEY_BITS["a"])
        self.assertNotEqual(common.CONTINUE_MASK, common.START_MASK)

    def test_resume_verifies_frame_and_time_advance(self):
        reader = _FakeReader([
            {"frame": 100, "time": 500, "race_state": 4},
            {"frame": 110, "time": 501, "race_state": 113},
            {"frame": 130, "time": 503, "race_state": 113},
        ])
        first, last = common.resume_game(reader)
        self.assertGreater(last["frame"], first["frame"])
        self.assertGreater(common._time_value(last), common._time_value(first))

    def test_resume_restart_detection_rejects_retry(self):
        """If the timer jumped backwards the wrong menu item was chosen."""
        reader = _FakeReader([
            {"frame": 100, "time": 500, "race_state": 4},
            {"frame": 110, "time": 100, "race_state": 113},
            {"frame": 130, "time": 102, "race_state": 113},
        ])
        with self.assertRaisesRegex(RuntimeError, "restart instead of CONTINUE"):
            common.resume_game(reader, paused_time=500)

    def test_lua_disconnect_reports_clear_error(self):
        with self.assertRaisesRegex(RuntimeError, "Lua bridge stopped responding"):
            common.resume_game(_DeadReader())


class RecoveryFlowTests(_PauseResumeTestCase):
    def test_full_recovery_cycle(self):
        """disturbance -> pause detected -> C -> teacher -> E -> model resumed."""
        case = evaluation.PerturbationCase(
            case_id="left6", action_mask=33, duration_frames=6,
            trigger_after_frames=0,
        )
        scheduler = evaluation.PerturbationScheduler(case, start_frame=100)
        sm = control_source.ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=4,
            mode="recovery", perturbation_scheduler=scheduler,
        )

        def inputs(frame, **keys):
            return control_source.ControlInputs(
                frame_now=frame, predicted_mask=1, teacher_mask=0, **keys
            )

        # disturbance in progress
        d = sm.decide(inputs(100))
        self.assertEqual(d.source, control_source.ActionSource.PERTURBATION)

        # perturbation ends -> pause_simulator
        d = sm.decide(inputs(108))
        self.assertEqual(d.state, control_source.ControlState.AWAITING_CONFIRM)
        self.assertTrue(d.pause_simulator)

        # pause detected: frame advances, timer frozen, menu race_state
        self.assertEqual(
            common.classify_pause(
                {"frame": 108, "time": 300, "race_state": 113},
                {"frame": 130, "time": 300, "race_state": 4},
            ),
            "menu_detected",
        )

        # C -> teacher auto-latched
        d = sm.decide(inputs(130, confirm_key_held=True))
        self.assertEqual(d.source, control_source.ActionSource.TEACHER)
        self.assertTrue(sm.teacher_latched)

        # E -> model resumed
        d = sm.decide(inputs(134, end_teaching_key_held=True))
        self.assertEqual(d.source, control_source.ActionSource.MODEL)


class InvariantTests(_PauseResumeTestCase):
    def test_pause_resume_never_mutates_state_or_model(self):
        """Pause/resume only inject menu keys; no state save/load (no weight IO)."""
        reader = _FakeReader([
            # pause: running -> tap Start -> menu detected
            {"frame": 100, "time": 500, "race_state": 113},
            {"frame": 110, "time": 501, "race_state": 113},
            {"frame": 130, "time": 502, "race_state": 113},
            {"frame": 140, "time": 502, "race_state": 4},
            {"frame": 160, "time": 502, "race_state": 4},
            # resume: tap A -> running
            {"frame": 160, "time": 502, "race_state": 4},
            {"frame": 170, "time": 503, "race_state": 113},
            {"frame": 190, "time": 505, "race_state": 113},
        ])
        common.pause_game(reader)
        common.resume_game(reader)
        self.assertEqual(
            reader.step_calls,
            [(common.START_MASK, 1, False), (common.CONTINUE_MASK, 1, False)],
        )
        self.assertEqual(reader.save_calls, 0)
        self.assertEqual(reader.load_calls, 0)

    def test_v8_action_space_unchanged(self):
        self.assertEqual(CLASS_MASKS, [1, 17, 33])
        # Continue reuses the existing A button; Start/Select/L are still menu-only.
        self.assertIn(common.CONTINUE_MASK, CLASS_MASKS)
        for button in ("start", "select", "l"):
            self.assertNotIn(button, common.DRIVING_BUTTONS)
        self.assertNotIn(1 << common.KEY_BITS["start"], CLASS_MASKS)
        self.assertNotIn(1 << common.KEY_BITS["select"], CLASS_MASKS)
        self.assertNotIn(1 << common.KEY_BITS["down"], CLASS_MASKS)


if __name__ == "__main__":
    unittest.main()
