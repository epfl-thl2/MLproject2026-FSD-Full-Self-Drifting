"""Regression tests for the Stage 2 operator-session lifecycle."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
import torch


SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import collect, common, control_source, evaluation  # noqa: E402


def _args(extra=None):
    argv = [
        "--checkpoint", "checkpoint.pt",
        "--state", "start.state",
        "--mode", "recovery",
        "--no-wait",
        "--no-status-window",
        "--no-self-check",
        "--output-dir", str(Path(tempfile.gettempdir()) / "stage2_session_test"),
        "--case-file", "cases.json",
        "--case-name", "ALL",
    ]
    args = collect.build_parser().parse_args(argv)
    if extra:
        for key, value in extra.items():
            setattr(args, key, value)
    return args


class _Resettable:
    def __init__(self):
        self.reset_count = 0

    def reset(self):
        self.reset_count += 1


class _Reader:
    def __init__(self):
        self.close_count = 0
        self.session_token = "token123"

    def close(self):
        self.close_count += 1


def _patch_model_and_bridge(reader):
    return (
        mock.patch.object(common.automatic, "require_operator_input_access"),
        mock.patch.object(collect, "resolve_device", return_value="cpu"),
        mock.patch.object(
            collect.model, "load_checkpoint",
            return_value=(object(), [1, 17, 33], {
                "class_labels": ["A", "Right+A", "Left+A"],
                "decision_frames": 4,
            }),
        ),
        mock.patch.object(collect.common, "resolve_state_path",
                          return_value=Path("start.state")),
        mock.patch.object(collect.stage2_manifest, "sha256_file", return_value="abc"),
        mock.patch.object(
            collect.steering.SteeringLimiter, "from_class_masks",
            side_effect=[_Resettable(), _Resettable()],
        ),
        mock.patch.object(
            collect.evaluation, "load_cases",
            return_value=[
                evaluation.PerturbationCase(
                    case_id="case_a", split="training_candidate",
                    action_mask=33, duration_frames=6, trigger_after_frames=0,
                ),
                evaluation.PerturbationCase(
                    case_id="case_b", split="training_candidate",
                    action_mask=17, duration_frames=6, trigger_after_frames=0,
                ),
            ],
        ),
        mock.patch.object(collect.common, "open_bridge", return_value=reader),
        mock.patch.object(collect, "_announce"),
    )


class PauseLifecycleTests(unittest.TestCase):
    def test_pause_failure_aborts_instead_of_coasting(self):
        decision = control_source.ControlDecision(
            source=control_source.ActionSource.NONE,
            state=control_source.ControlState.AWAITING_CONFIRM,
            intent_mask=0, executed_mask=0, step_frames=0,
            record=False, supervisable=False, conflict_reason=None,
            pause_simulator=True, resume_simulator=False,
            session_decision=control_source.SessionDecision.PENDING,
        )
        with mock.patch.object(
            collect.common, "pause_game",
            side_effect=TimeoutError("could not freeze the race"),
        ):
            with self.assertRaisesRegex(TimeoutError, "could not freeze the race"):
                collect._pause_and_poll(object(), decision, None, 1, reader=object())

    def test_confirm_recaptures_a_fresh_frame_and_proves_resume(self):
        decision = control_source.ControlDecision(
            source=control_source.ActionSource.NONE,
            state=control_source.ControlState.AWAITING_CONFIRM,
            intent_mask=0, executed_mask=0, step_frames=0,
            record=False, supervisable=False, conflict_reason=None,
            pause_simulator=True, resume_simulator=False,
            session_decision=control_source.SessionDecision.PENDING,
        )
        sm = mock.Mock()
        sm.state = control_source.ControlState.AWAITING_CONFIRM
        sm.teacher_latched = True
        sm.session_decision = control_source.SessionDecision.PENDING
        resumed = control_source.ControlDecision(
            source=control_source.ActionSource.TEACHER,
            state=control_source.ControlState.RACING,
            intent_mask=1, executed_mask=1, step_frames=4,
            record=True, supervisable=True, conflict_reason=None,
            pause_simulator=False, resume_simulator=True,
            session_decision=control_source.SessionDecision.PENDING,
        )
        sm.decide.return_value = resumed
        reader = mock.Mock()
        reader.read.return_value = {"frame": 12, "time": 130}
        frames = [{"frame": 10, "time": 100}, {"frame": 11, "time": 100}]
        obs = object()
        responses = iter([{}, {"confirm_key_held": True}])
        with (
            mock.patch.object(collect.common, "pause_game", return_value=tuple(frames)),
            mock.patch.object(collect.common, "resume_game") as resume,
            mock.patch.object(collect.common, "capture_observation", return_value=obs),
            mock.patch.object(collect, "_read_control_keys",
                              side_effect=lambda: next(responses)),
            mock.patch.object(collect, "_announce"),
        ):
            result = collect._pause_and_poll(sm, decision, frames[0], 1, reader=reader)

        resume.assert_called_once_with(reader, paused_time=100)
        self.assertIs(result.observation, obs)
        self.assertEqual(result.telemetry["frame"], 12)
        self.assertFalse(result.pause_simulator)

    def test_control_keys_ignored_outside_mgba(self):
        with mock.patch.object(common.automatic, "frontmost_is_mgba", return_value=False):
            self.assertFalse(common.key_down_for_operator("y"))
            self.assertEqual(common.read_operator_driving_mask(), 0)


class SessionLifecycleTests(unittest.TestCase):
    def test_retry_reuses_bridge_and_advances_attempt(self):
        reader = _Reader()
        attempts = []

        def run(*_args, **kwargs):
            attempts.append(kwargs["attempt"])
            action = "retry" if len(attempts) == 1 else "stop"
            kwargs["outcome"].update({
                "action": action,
                "case_id": "case_a", "attempt": kwargs["attempt"],
                "path": "saved.npz", "labels": 1,
                "stop_session": action == "stop",
            })
            return action

        with tempfile.TemporaryDirectory() as directory:
            args = _args({"output_dir": directory})
            patches = _patch_model_and_bridge(reader)
            with mock.patch.object(collect, "_run_episode", side_effect=run):
                with patches[0], patches[1], patches[2], patches[3], patches[4], \
                        patches[5], patches[6], patches[7]:
                    result = collect.collect(args)
            summary = json.loads(next(Path(directory).glob("session_summary_*.json")).read_text())

        self.assertEqual(result, 0)
        self.assertEqual(attempts, [1, 2])
        self.assertEqual(summary["results"][-1]["action"], "stop")
        self.assertTrue(summary["stopped_early"])
        self.assertEqual(reader.close_count, 1)

    def test_save_discard_and_next_case(self):
        reader = _Reader()
        cases_seen = []

        def run(*_args, **kwargs):
            case = _args[9]
            cases_seen.append(case.case_id)
            kwargs["outcome"].update({
                "action": kwargs["outcome"].get("forced", "save"),
                "case_id": case.case_id,
                "attempt": kwargs["attempt"], "labels": 2,
            })
            return kwargs["outcome"]["action"]

        with tempfile.TemporaryDirectory() as directory:
            args = _args({"output_dir": directory})
            patches = _patch_model_and_bridge(reader)
            with patches[0], patches[1], patches[2], patches[3], patches[4], \
                    patches[5], patches[6], patches[7]:
                with mock.patch.object(collect, "_run_episode", side_effect=run):
                    result = collect.collect(args)
            summary = json.loads(next(Path(directory).glob("session_summary_*.json")).read_text())

        self.assertEqual(result, 0)
        self.assertEqual(cases_seen, ["case_a", "case_b"])
        self.assertEqual([row["action"] for row in summary["results"]], ["save", "save"])
        self.assertEqual(summary["saved_labels"], 4)

    def test_q_stop_ends_session_without_starting_next_case(self):
        reader = _Reader()
        cases_seen = []

        def run(*_args, **kwargs):
            case = _args[9]
            cases_seen.append(case.case_id)
            kwargs["outcome"].update({
                "action": "stop", "case_id": case.case_id,
                "attempt": kwargs["attempt"], "stop_session": True,
            })
            return "stop"

        with tempfile.TemporaryDirectory() as directory:
            args = _args({"output_dir": directory})
            patches = _patch_model_and_bridge(reader)
            with patches[0], patches[1], patches[2], patches[3], patches[4], \
                    patches[5], patches[6], patches[7]:
                with mock.patch.object(collect, "_run_episode", side_effect=run):
                    collect.collect(args)
            summary = json.loads(next(Path(directory).glob("session_summary_*.json")).read_text())

        self.assertEqual(cases_seen, ["case_a"])
        self.assertTrue(summary["stopped_early"])

    def test_error_is_counted_in_summary(self):
        reader = _Reader()

        def run(*_args, **kwargs):
            kwargs["outcome"].update({
                "action": "error", "case_id": "case_a",
                "attempt": kwargs["attempt"], "error": "boom",
            })
            return "error"

        with tempfile.TemporaryDirectory() as directory:
            args = _args({"output_dir": directory})
            patches = _patch_model_and_bridge(reader)
            with patches[0], patches[1], patches[2], patches[3], patches[4], \
                    patches[5], patches[6], patches[7]:
                with mock.patch.object(collect, "_run_episode", side_effect=run):
                    result = collect.collect(args)
            summary = json.loads(next(Path(directory).glob("session_summary_*.json")).read_text())

        self.assertEqual(result, 1)
        self.assertEqual(summary["error"], 1)
        self.assertEqual(summary["saved"], 0)
        self.assertEqual(summary["results"][0]["action"], "error")


class LuaIdentityTests(unittest.TestCase):
    def test_generated_lua_restores_source_before_listening(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script_path = root / "reader.lua"
            source_state = root / "source.state"
            runtime_state = root / "runtime.state"
            common.observation.write_lua_bridge(
                path=script_path,
                state_path=runtime_state,
                initial_state_path=source_state,
                listen=True,
                session_token="abc123",
            )
            script = script_path.read_text(encoding="utf-8")

        self.assertIn('local initialStatePath = "' + str(source_state.resolve()) + '"', script)
        self.assertIn('local sessionToken = "abc123"', script)
        self.assertIn('op == "HELLO"', script)
        self.assertLess(
            script.index("emu:loadStateFile(initialStatePath)"),
            script.index('socket.bind("127.0.0.1"'),
        )

    def test_generated_lua_rejects_source_as_runtime_target(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "source.state"
            with self.assertRaisesRegex(ValueError, "read-only source state"):
                common.observation.write_lua_bridge(
                    path=Path(directory) / "reader.lua",
                    state_path=state,
                    initial_state_path=state,
                    listen=True,
                )

    def test_identity_check_rejects_stale_lua(self):
        reader = mock.Mock()
        reader._send.return_value = 1
        reader._receive.return_value = {
            "request_id": 1, "command": "HELLO",
            "generation": 0, "payload": "oldtoken",
        }
        with self.assertRaisesRegex(RuntimeError, "Bridge identity mismatch"):
            common.verify_bridge_identity(reader, "newtoken")


class RacingModeTests(unittest.TestCase):
    """Racing mode: no perturbation scheduler, auto-teacher option, auto-save."""

    def test_racing_mode_creates_no_scheduler(self):
        """Racing mode must not create a PerturbationScheduler."""
        args = collect.build_parser().parse_args([
            "--checkpoint", "ckpt.pt", "--mode", "racing", "--no-wait",
            "--no-status-window", "--no-self-check",
        ])
        # _load_case_queue returns [None] for racing with no case args
        cases = collect._load_case_queue(args)
        self.assertEqual(cases, [None])

    def test_racing_auto_teacher_flag_passes_through(self):
        args = collect.build_parser().parse_args([
            "--checkpoint", "ckpt.pt", "--mode", "racing",
            "--racing-auto-teacher", "--no-wait",
            "--no-status-window", "--no-self-check",
        ])
        self.assertTrue(args.racing_auto_teacher)

    def test_racing_mode_does_not_require_c(self):
        """Racing mode has no perturbation, so C (confirm) is never needed."""
        sm = control_source.ControlStateMachine(
            class_masks=[1, 17, 33], decision_frames=4,
            mode="racing", racing_auto_teacher=True,
        )
        # First decision should be teacher, not paused
        d = sm.decide(control_source.ControlInputs(
            frame_now=0, predicted_mask=1, teacher_mask=17,
        ))
        self.assertEqual(d.source, control_source.ActionSource.TEACHER)
        self.assertFalse(d.pause_simulator)


class ConfirmSaveBehaviorTests(unittest.TestCase):
    """Case completion pauses the race and waits for Y/N/D confirmation."""

    def test_post_teacher_gate_pauses_for_confirmation(self):
        """Post-teacher gate leads to SESSION_END pause, not a direct SAVE."""
        sm = control_source.ControlStateMachine(
            class_masks=[1, 17, 33], decision_frames=4,
            mode="recovery",
            perturbation_scheduler=mock.Mock(),
        )
        sm.force_session_end("post_teacher_gate")
        self.assertEqual(sm.state, control_source.ControlState.SESSION_END)
        self.assertEqual(sm.session_decision, control_source.SessionDecision.PENDING)
        self.assertFalse(sm.session_done)

    def test_finish_pauses_instead_of_auto_save(self):
        """finish leads to SESSION_END pause; Y then confirms the save."""
        sm = control_source.ControlStateMachine(
            class_masks=[1, 17, 33], decision_frames=4,
            mode="racing",
        )
        sm.force_session_end("official_finish")
        self.assertEqual(sm.state, control_source.ControlState.SESSION_END)
        self.assertEqual(sm.session_decision, control_source.SessionDecision.PENDING)
        self.assertFalse(sm.session_done)
        d = sm.decide(control_source.ControlInputs(
            frame_now=0, predicted_mask=1, teacher_mask=0, save_key_held=True,
        ))
        self.assertEqual(d.session_decision, control_source.SessionDecision.SAVE)


class ConfirmCaseCompleteTests(unittest.TestCase):
    """_confirm_case_complete pauses the race and polls for Y/N/D."""

    def test_confirm_case_complete_pauses_and_polls(self):
        sm = mock.Mock()
        paused = control_source.ControlDecision(
            source=control_source.ActionSource.NONE,
            state=control_source.ControlState.SESSION_END,
            intent_mask=0, executed_mask=0, step_frames=0,
            record=False, supervisable=False, conflict_reason=None,
            pause_simulator=True, resume_simulator=False,
            session_decision=control_source.SessionDecision.PENDING,
        )
        sm.decide.return_value = paused
        final = control_source.ControlDecision(
            source=control_source.ActionSource.NONE,
            state=control_source.ControlState.SESSION_END,
            intent_mask=0, executed_mask=0, step_frames=0,
            record=False, supervisable=False, conflict_reason=None,
            pause_simulator=False, resume_simulator=False,
            session_decision=control_source.SessionDecision.SAVE,
        )
        reader = mock.Mock()
        with (
            mock.patch.object(collect, "_pause_and_poll", return_value=final) as poll,
            mock.patch.object(collect, "_result_message", return_value="msg"),
        ):
            result = collect._confirm_case_complete(
                sm, {"frame": 10}, 1, 20,
                reader=reader, case_id="racing", attempt=1,
                labels=3, conflicts=0, exclusion_reasons=set(),
            )
        sm.force_session_end.assert_called_once_with("case_complete")
        self.assertEqual(result.session_decision, control_source.SessionDecision.SAVE)
        poll.assert_called_once()
        self.assertEqual(poll.call_args.kwargs["status"], "CASE COMPLETE")


class RacingFinishConfirmSaveTests(unittest.TestCase):
    """A Racing episode that officially finishes pauses for Y/N/D confirmation."""

    def test_official_finish_confirms_save(self):
        decision = control_source.ControlDecision(
            source=control_source.ActionSource.TEACHER,
            state=control_source.ControlState.RACING,
            intent_mask=17, executed_mask=17, step_frames=4,
            record=True, supervisable=True, conflict_reason=None,
            pause_simulator=False, resume_simulator=False,
            session_decision=control_source.SessionDecision.PENDING,
        )
        confirmed = control_source.ControlDecision(
            source=control_source.ActionSource.NONE,
            state=control_source.ControlState.SESSION_END,
            intent_mask=0, executed_mask=0, step_frames=0,
            record=False, supervisable=False, conflict_reason=None,
            pause_simulator=False, resume_simulator=False,
            session_decision=control_source.SessionDecision.SAVE,
        )
        sm = mock.Mock()
        sm.state = control_source.ControlState.RACING
        sm.session_decision = control_source.SessionDecision.PENDING
        sm.stop_session = False
        sm.decide.return_value = decision

        reader = mock.Mock()
        reader.session_case_loaded = False
        reader.read.return_value = {"frame": 0, "lap": 0, "race_state": 0}
        # The next stepped frame crosses lap 3 and reports the official finish.
        reader.step_keys.return_value = (
            12, {"frame": 20, "lap": 3, "race_state": 4, "cp": 5, "time": 100},
        )

        network = mock.Mock()
        network.return_value = torch.tensor([[0.0, 1.0, 0.0]])

        with tempfile.TemporaryDirectory() as directory:
            args = _args({
                "mode": "racing", "racing_auto_teacher": True,
                "output_dir": directory,
            })
            outcome = {}
            with (
                mock.patch.object(collect, "_resolve_output",
                                  return_value=Path(directory) / "episode.npz"),
                mock.patch.object(collect.common, "is_game_paused", return_value=False),
                mock.patch.object(collect.common, "capture_observation",
                                  return_value=np.zeros((3, 3), dtype=np.uint8)),
                mock.patch.object(collect.common, "read_operator_driving_mask",
                                  return_value=0),
                mock.patch.object(collect, "_read_control_keys", return_value={}),
                mock.patch.object(collect.control_source, "ControlStateMachine",
                                  return_value=sm),
                mock.patch.object(collect, "_save_npz", return_value=True) as save,
                mock.patch.object(collect, "_confirm_case_complete",
                                  return_value=confirmed) as confirm,
                mock.patch.object(collect, "_announce"),
            ):
                result = collect._run_episode(
                    args, "cpu", network, [1, 17, 33],
                    ["A", "Right+A", "Left+A"], 4,
                    Path("start.state"), object(), object(), None, "abc",
                    reader=reader, attempt=1, case_index=1, total_cases=1,
                    session_dir=Path(directory), outcome=outcome,
                )

        self.assertEqual(result, "save")
        self.assertEqual(outcome["action"], "save")
        self.assertEqual(outcome["case_id"], "racing")
        self.assertEqual(outcome["labels"], 1)
        self.assertEqual(outcome["finish"]["official_finish"]["frame"], 20)
        save.assert_called_once()
        confirm.assert_called_once()


if __name__ == "__main__":
    unittest.main()
