"""Tests for Recovery vs Racing mode distinction in banners, controls and CLI."""

import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import collect, evaluation  # noqa: E402


def _args(mode, **extra):
    argv = ["--checkpoint", "checkpoint.pt", "--mode", mode, "--no-wait",
            "--no-status-window", "--no-self-check"]
    args = collect.build_parser().parse_args(argv)
    for key, value in extra.items():
        setattr(args, key, value)
    return args


def _capture(callable_, *args, **kwargs):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        callable_(*args, **kwargs)
    return buffer.getvalue()


class ModeBannerTests(unittest.TestCase):
    def test_recovery_banner_contains_mode_and_perturbation_enabled(self):
        args = _args("recovery")
        cases = [evaluation.PerturbationCase(
            case_id="c1", split="training_candidate",
            action_mask=33, duration_frames=6, trigger_after_frames=0,
        )]
        out = _capture(collect._print_mode_banner, args, cases,
                       "start.state", "checkpoint.pt", ["A", "Right+A", "Left+A"])
        self.assertIn("STAGE 2 MODE: RECOVERY", out)
        self.assertIn("PERTURBATION: ENABLED", out)
        self.assertIn("MODEL → DISTURBANCE → TEACHER → MODEL", out)

    def test_racing_banner_contains_mode_and_perturbation_disabled(self):
        args = _args("racing")
        out = _capture(collect._print_mode_banner, args, [None],
                       "start.state", "checkpoint.pt", ["A", "Right+A", "Left+A"])
        self.assertIn("STAGE 2 MODE: RACING", out)
        self.assertIn("PERTURBATION: DISABLED", out)
        self.assertIn("MODEL DRIVING", out)
        self.assertIn("Press T to take over for Racing demonstration.", out)
        self.assertNotIn("TEACHER CONTROL", out)

    def test_racing_auto_teacher_banner_shows_teacher_control(self):
        args = _args("racing", racing_auto_teacher=True)
        out = _capture(collect._print_mode_banner, args, [None],
                       "start.state", "checkpoint.pt", ["A", "Right+A", "Left+A"])
        self.assertIn("STAGE 2 MODE: RACING", out)
        self.assertIn("PERTURBATION: DISABLED", out)
        self.assertIn("TEACHER CONTROL", out)
        self.assertNotIn("MODEL DRIVING", out)
        self.assertNotIn("READY FOR TEACHER", out)
        self.assertNotIn("DISTURBANCE IN PROGRESS", out)

    def test_recovery_banner_does_not_show_racing(self):
        args = _args("recovery")
        cases = [evaluation.PerturbationCase(
            case_id="c1", split="training_candidate",
            action_mask=33, duration_frames=6, trigger_after_frames=0,
        )]
        out = _capture(collect._print_mode_banner, args, cases,
                       "start.state", "checkpoint.pt", ["A"])
        self.assertNotIn("PERTURBATION: DISABLED", out)


class ModeControlsTests(unittest.TestCase):
    def test_recovery_controls_mention_c_and_emergency_t(self):
        out = _capture(collect._print_controls, "recovery")
        self.assertIn("confirm takeover", out)
        self.assertIn("EMERGENCY takeover", out)
        self.assertNotIn("C is not used in Racing mode", out)

    def test_racing_controls_say_c_not_used(self):
        out = _capture(collect._print_controls, "racing")
        self.assertIn("C is not used in Racing mode.", out)
        self.assertNotIn("EMERGENCY takeover", out)

    def test_racing_auto_teacher_controls_mention_teacher_from_first_frame(self):
        out = _capture(collect._print_controls, "racing", racing_auto_teacher=True)
        self.assertIn("TEACHER CONTROL from the first frame", out)


class CaseQueueTests(unittest.TestCase):
    def test_racing_returns_none_even_with_case_args(self):
        args = _args("racing", perturbation_mask=33, perturbation_frames=6)
        self.assertEqual(collect._load_case_queue(args), [None])

    def test_racing_returns_none_without_case_args(self):
        args = _args("racing")
        self.assertEqual(collect._load_case_queue(args), [None])

    def test_recovery_without_cases_raises_readable_error(self):
        args = _args("recovery")
        with self.assertRaisesRegex(ValueError, "recovery mode requires cases"):
            collect._load_case_queue(args)

    def test_recovery_with_case_file_returns_cases(self):
        args = _args("recovery", case_file="cases.json", case_name="ALL")
        with mock.patch.object(collect.evaluation, "load_cases", return_value=[
            evaluation.PerturbationCase(
                case_id="c1", split="training_candidate",
                action_mask=33, duration_frames=6, trigger_after_frames=0,
            ),
        ]):
            cases = collect._load_case_queue(args)
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].case_id, "c1")


class CliHelpTests(unittest.TestCase):
    def test_help_describes_both_modes(self):
        help_text = collect.build_parser().format_help()
        self.assertIn("recovery", help_text.lower())
        self.assertIn("racing", help_text.lower())
        self.assertIn("DISTURBANCE", help_text)

    def test_racing_and_recovery_generate_different_banners(self):
        args_recovery = _args("recovery")
        args_racing = _args("racing")
        cases = [evaluation.PerturbationCase(
            case_id="c1", split="training_candidate",
            action_mask=33, duration_frames=6, trigger_after_frames=0,
        )]
        recovery_out = _capture(collect._print_mode_banner, args_recovery, cases,
                                "s.state", "c.pt", ["A"])
        racing_out = _capture(collect._print_mode_banner, args_racing, [None],
                              "s.state", "c.pt", ["A"])
        self.assertIn("RECOVERY", recovery_out)
        self.assertIn("RACING", racing_out)
        self.assertNotEqual(recovery_out, racing_out)


class DefaultModeTests(unittest.TestCase):
    def test_default_mode_is_none(self):
        # parser default for --mode is None (so collect can warn)
        parser = collect.build_parser()
        args = parser.parse_args(["--checkpoint", "c.pt"])
        self.assertIsNone(args.mode)


class ResultMessageTests(unittest.TestCase):
    def test_result_message_asks_for_confirmation(self):
        msg = collect._result_message(
            {"case_id": "c1", "attempt": 1, "labels": 2, "conflicts": 0,
             "exclusion_reasons": ["none"]},
        )
        self.assertNotIn("auto-save", msg)
        self.assertIn("paused", msg)
        self.assertIn("Y/N/D", msg)

    def test_result_message_stop_requested_keeps_confirm(self):
        msg = collect._result_message(
            {"case_id": "c1", "attempt": 1, "labels": 2, "conflicts": 0,
             "exclusion_reasons": ["none"]},
            stop_requested=True,
        )
        self.assertIn("Q stop", msg)


class ManifestAttemptTests(unittest.TestCase):
    def test_manifest_has_attempt_field(self):
        from src import stage2_manifest
        manifest = stage2_manifest.CollectionManifest(
            run_id="r1", mode="recovery", attempt=3,
        )
        d = manifest.to_dict()
        self.assertEqual(d["attempt"], 3)

    def test_manifest_default_attempt_is_one(self):
        from src import stage2_manifest
        manifest = stage2_manifest.CollectionManifest(run_id="r1")
        self.assertEqual(manifest.attempt, 1)


class StatusWindowContextTests(unittest.TestCase):
    def test_announce_context_contains_mode_and_frame(self):
        collect._CONTEXT.update({
            "mode": "recovery", "case": "c1", "attempt": 1, "total": 2,
            "source": "teacher", "frame": 1234, "labels": 0, "conflicts": 0,
        })
        out = _capture(collect._announce, "READY FOR TEACHER", "take control",
                       notify=False)
        self.assertIn("[RECOVERY]", out)
        self.assertIn("frame=1234", out)
        self.assertIn("source=teacher", out)


if __name__ == "__main__":
    unittest.main()
