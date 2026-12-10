import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path


SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import baseline_eval, common, eval_states, evaluation  # noqa: E402


def state(frame, lap=0, cp=0, place=5, game_time=100, race_state=113,
          backwards=0, terrain=1):
    return {
        "frame": frame,
        "lap": lap,
        "cp": cp,
        "place": place,
        "time": game_time,
        "race_state": race_state,
        "isGoingBackwards": backwards,
        "terrainType": terrain,
    }


class FinishTrackerTests(unittest.TestCase):
    def test_start_telemetry_validation_accepts_small_runtime_drift(self):
        expected = state(100, game_time=1000, race_state=113, terrain=4)
        actual = state(112, game_time=1015, race_state=113, terrain=4)
        actual["speed"] = 390
        expected["speed"] = 408
        result = baseline_eval.validate_expected_start_telemetry(actual, expected)
        self.assertEqual(result["status"], "passed")

    def test_start_telemetry_validation_rejects_residual_race_state(self):
        expected = state(100, lap=0, cp=0, game_time=1000,
                         race_state=113, backwards=0, terrain=4)
        actual = state(5000, lap=2, cp=28, game_time=25000,
                       race_state=81, backwards=24, terrain=4)
        result = baseline_eval.validate_expected_start_telemetry(actual, expected)
        self.assertEqual(result["status"], "failed")
        self.assertIn("lap", {row["field"] for row in result["mismatches"]})
        self.assertIn("frame", {row["field"] for row in result["mismatches"]})

    def test_default_state_prefers_newer_mgba_slot_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            slot = root / "mgba_start.ss0"
            exported = root / "mgba_start.state"
            slot.write_bytes(b"slot")
            exported.write_bytes(b"old-export")
            with mock.patch.object(common, "DEFAULT_LOCAL_STATE", slot), \
                    mock.patch.object(common, "DEFAULT_LOCAL_STATE_FALLBACK", exported), \
                    mock.patch.object(common, "DEFAULT_RL_STATE", root / "missing.ss0"), \
                    mock.patch.object(common, "DEFAULT_RL_STATE_FALLBACK", root / "missing.state"):
                self.assertEqual(common.resolve_state_path(None), slot)

    def test_race_state_81_is_only_valid_for_prestart_sentinel(self):
        self.assertTrue(common.is_valid_start_state(
            state(1, lap=2005, race_state=81)
        ))
        self.assertTrue(common.is_valid_start_state(
            state(1, lap=0, race_state=81)
        ))
        self.assertFalse(common.is_valid_start_state(
            state(1, lap=3, race_state=81)
        ))

    def test_prestart_and_pause_like_state_do_not_finish(self):
        tracker = evaluation.FinishTracker()
        self.assertEqual(tracker.update(state(1, lap=2005, race_state=4)), [])
        self.assertFalse(tracker.done)

    def test_lap_three_is_crossing_not_official_finish(self):
        tracker = evaluation.FinishTracker()
        events = tracker.update(state(100, lap=3, race_state=113))
        self.assertEqual([row["type"] for row in events], ["lap3_crossing"])
        self.assertFalse(tracker.done)
        self.assertEqual(tracker.crossing["place_raw"], 5)
        self.assertEqual(tracker.crossing["place_display_candidate"], 6)

    def test_official_candidate_requires_prior_crossing(self):
        tracker = evaluation.FinishTracker()
        tracker.update(state(10, lap=2, race_state=4))
        self.assertIsNone(tracker.official)
        tracker.update(state(20, lap=3, race_state=113))
        events = tracker.update(state(30, lap=3, race_state=4, place=2))
        self.assertEqual(events[0]["type"], "official_finish_candidate")
        self.assertEqual(tracker.official["place_display_candidate"], 3)
        self.assertTrue(tracker.done)

    def test_settlement_timeout(self):
        tracker = evaluation.FinishTracker(evaluation.FinishConfig(
            settlement_timeout_frames=20
        ))
        tracker.update(state(100, lap=3))
        events = tracker.update(state(120, lap=3))
        self.assertEqual(events[0]["type"], "settlement_timeout")

    def test_repeated_official_state_emits_once(self):
        tracker = evaluation.FinishTracker()
        tracker.update(state(10, lap=3, race_state=113))
        self.assertEqual(len(tracker.update(state(20, lap=3, race_state=4))), 1)
        self.assertEqual(tracker.update(state(30, lap=3, race_state=4)), [])


class PerturbationTests(unittest.TestCase):
    def test_exact_non_multiple_duration_and_control_return(self):
        case = evaluation.PerturbationCase(
            case_id="left6", action_mask=33, duration_frames=6,
            trigger_after_frames=5,
        )
        scheduler = evaluation.PerturbationScheduler(case, start_frame=100)
        source, mask, frames, _ = scheduler.choose(100, 1, 4)
        self.assertEqual((source, mask, frames), ("model", 1, 4))
        source, mask, frames, _ = scheduler.choose(104, 1, 4)
        self.assertEqual((source, frames), ("model", 1))
        source, mask, frames, events = scheduler.choose(105, 1, 4)
        self.assertEqual((source, mask, frames), ("perturbation", 33, 4))
        self.assertEqual(events[0]["type"], "perturbation_start")
        source, mask, frames, _ = scheduler.choose(109, 1, 4)
        self.assertEqual((source, frames), ("perturbation", 2))
        source, mask, frames, events = scheduler.choose(111, 1, 4)
        self.assertEqual((source, mask, frames), ("model", 1, 4))
        self.assertEqual(events[0]["type"], "control_return")
        self.assertEqual(events[0]["actual_duration_frames"], 6)
        self.assertEqual(events[0]["frame"], 111)
        self.assertEqual(events[0]["observed_frame"], 111)

    def test_control_return_separates_exact_and_observed_frame(self):
        case = evaluation.PerturbationCase(
            case_id="left6", action_mask=33, duration_frames=6,
            trigger_after_frames=0,
        )
        scheduler = evaluation.PerturbationScheduler(case, start_frame=100)
        scheduler.choose(100, 1, 4)
        scheduler.choose(104, 1, 2)
        _, _, _, events = scheduler.choose(107, 1, 4)
        self.assertEqual(events[0]["frame"], 106)
        self.assertEqual(events[0]["observed_frame"], 107)
        self.assertEqual(events[0]["actual_duration_frames"], 6)


class RecoveryTests(unittest.TestCase):
    def test_success_requires_stability_and_next_gate(self):
        case = evaluation.PerturbationCase(
            case_id="case", action_mask=33, duration_frames=6,
            trigger_after_frames=0, stable_frames=8,
            drivable_terrain=(1,), recovery_window_frames=20,
        )
        tracker = evaluation.RecoveryTracker(case, 100, 0, 4)
        tracker.update(state(104, cp=4), 4)
        events = tracker.update(state(108, cp=4), 4)
        self.assertEqual(events[0]["type"], "stable_recovery")
        self.assertFalse(tracker.done)
        events = tracker.update(state(112, cp=8), 4)
        self.assertEqual([row["type"] for row in events], [
            "post_release_gate", "recovery_success"
        ])
        self.assertEqual(tracker.result()["recovery_frames"], 12)

    def test_wrong_way_resets_stability(self):
        case = evaluation.PerturbationCase(
            case_id="case", action_mask=33, duration_frames=6,
            trigger_after_frames=0, stable_frames=8,
            drivable_terrain=(1,), recovery_window_frames=20,
        )
        tracker = evaluation.RecoveryTracker(case, 100, 0, 4)
        tracker.update(state(104, backwards=0), 4)
        tracker.update(state(108, backwards=16), 4)
        self.assertEqual(tracker.stable_accumulated_frames, 0)

    def test_missing_terrain_is_pending_calibration(self):
        case = evaluation.PerturbationCase(
            case_id="case", action_mask=0, duration_frames=6,
            trigger_after_frames=0, recovery_window_frames=8,
        )
        tracker = evaluation.RecoveryTracker(case, 100, 0, 4)
        tracker.update(state(108, cp=8), 8)
        self.assertEqual(tracker.result()["status"], "pending_calibration")

    def test_gate_has_independent_deadline_after_stability(self):
        case = evaluation.PerturbationCase(
            case_id="case", action_mask=33, duration_frames=6,
            trigger_after_frames=0, stable_frames=4,
            recovery_window_frames=8, gate_deadline_frames=20,
            drivable_terrain=(1,),
        )
        tracker = evaluation.RecoveryTracker(case, 100, 0, 4)
        tracker.update(state(104, cp=4), 4)
        self.assertIsNotNone(tracker.stable_frame)
        self.assertFalse(tracker.done)
        tracker.update(state(120, cp=4), 16)
        self.assertEqual(tracker.result()["status"], "failed")


class ReportTests(unittest.TestCase):
    def test_calibration_enriches_old_verified_finish_log(self):
        summary = {
            "official_finish": {"place_display_candidate": 8},
            "lap3_crossing": {"game_time_raw": 56421},
            "official_rule_status": "pending_calibration",
        }
        calibration = json.loads(
            (SUPERVISED / "evaluation_calibration.json").read_text(encoding="utf-8")
        )
        enriched = evaluation.apply_calibration(summary, calibration)
        self.assertEqual(
            enriched["official_rule_status"], "verified_single_recorded_race"
        )
        self.assertEqual(enriched["official_game_time_raw"], 56421)
        self.assertAlmostEqual(enriched["official_game_time_seconds"], 564.21)
        self.assertNotIn("official_game_time_raw", summary)

    def test_unfinished_live_place_is_not_an_official_place(self):
        summary = {
            "case_id": None,
            "end_reason": "max_game_seconds",
            "last_state": {"place": 7, "lap": 2, "cp": 28},
            "lap3_crossing": None,
            "official_finish": None,
        }
        report = evaluation.build_report([summary], fps=60)
        self.assertEqual(report["place_display_candidates"], [])
        self.assertEqual(report["official_finish_rate"], 0.0)

    def test_report_denominators_and_percentiles(self):
        summaries = [
            {
                "lap3_crossing": {"frame": 1},
                "official_finish": {"place_display_candidate": 3, "game_time_raw": 100},
                "official_rule_status": "verified_single_recorded_race",
                "official_game_time_raw": 100,
                "official_game_time_seconds": 1.0,
                "game_time_unit": "centisecond",
                "recovery": {"status": "success", "recovery_frames": 10},
            },
            {
                "lap3_crossing": None,
                "official_finish": None,
                "recovery": {"status": "failed", "recovery_frames": None},
            },
            {
                "lap3_crossing": {"frame": 2},
                "official_finish": None,
                "recovery": {"status": "pending_calibration"},
            },
        ]
        report = evaluation.build_report(summaries, fps=10)
        self.assertEqual(report["attempts"], 3)
        self.assertEqual(report["normal_attempts"], 3)
        self.assertEqual(report["perturbation_attempts"], 0)
        self.assertAlmostEqual(report["lap3_crossing_rate"], 2 / 3)
        self.assertAlmostEqual(report["official_finish_rate"], 1 / 3)
        self.assertEqual(report["recovery"]["scoreable_attempts"], 2)
        self.assertEqual(report["recovery"]["rate"], 0.5)
        self.assertEqual(report["recovery"]["median_seconds"], 1.0)
        self.assertEqual(report["game_times_seconds"], [1.0])
        self.assertEqual(report["game_time_unit"], "centisecond")

    def test_short_perturbations_do_not_reduce_normal_finish_rate(self):
        summaries = [
            {
                "case_id": None,
                "lap3_crossing": {"frame": 1},
                "official_finish": {"place_display_candidate": 8},
                "official_rule_status": "verified_single_recorded_race",
                "official_game_time_raw": 56421,
                "official_game_time_seconds": 564.21,
                "game_time_unit": "centisecond",
            },
            {
                "case_id": "wrong_left_6",
                "lap3_crossing": None,
                "official_finish": None,
                "recovery": {"status": "success", "recovery_frames": 100},
            },
        ]
        report = evaluation.build_report(summaries, fps=50)
        self.assertEqual(report["attempts"], 2)
        self.assertEqual(report["normal_attempts"], 1)
        self.assertEqual(report["perturbation_attempts"], 1)
        self.assertEqual(report["official_finish_rate"], 1.0)
        self.assertEqual(report["recovery"]["rate"], 1.0)

    def test_case_loader_rejects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cases.json"
            row = {"case_id": "x", "action_mask": 1,
                   "duration_frames": 6, "trigger_after_frames": 1}
            path.write_text(json.dumps({"cases": [row, row]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                evaluation.load_cases(path)

    def test_committed_calibration_keeps_unknown_terrain_unclassified(self):
        path = SUPERVISED / "evaluation_calibration.json"
        calibration = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(calibration["official_finish"]["states"], [4])
        self.assertEqual(calibration["game_time"]["seconds_per_raw_unit"], 0.01)
        self.assertEqual(calibration["terrain"]["drivable_values"], [2])
        self.assertIn(3, calibration["terrain"]["unknown_values"])


class BatchPlanTests(unittest.TestCase):
    def test_stage14_case_catalog_has_required_coverage(self):
        cases = evaluation.load_cases(
            SUPERVISED / "evaluation_cases_stage1_4.json"
        )
        self.assertGreaterEqual(len(cases), 20)
        self.assertEqual(
            {case.split for case in cases},
            {"training_candidate", "tuning", "sealed_test"},
        )
        self.assertTrue({0, 16, 17, 32, 33}.issubset(
            {case.action_mask for case in cases}
        ))
        self.assertTrue({6, 12, 18, 24, 30, 45}.issubset(
            {case.duration_frames for case in cases}
        ))

    def test_controlled_variant_delays_are_distinct(self):
        self.assertEqual(eval_states.variant_delays(4, 3, 20), [0, 3, 6, 9])
        with self.assertRaisesRegex(ValueError, "smaller"):
            eval_states.variant_delays(4, 10, 30)

    def test_state_episode_plan_preserves_condition_identity(self):
        conditions = [
            {"condition_id": "a", "state_path": "/tmp/a.state"},
            {"condition_id": "b", "state_path": "/tmp/b.state"},
        ]
        plan = evaluation.build_state_episode_plan(conditions)
        self.assertEqual([row.condition_id for row in plan], ["a", "b"])
        self.assertEqual(plan[1].state_path, "/tmp/b.state")

    def test_normal_then_cases_order_is_reproducible(self):
        cases = [
            evaluation.PerturbationCase(
                case_id="left", action_mask=33, duration_frames=6,
                trigger_after_frames=300,
            ),
            evaluation.PerturbationCase(
                case_id="right", action_mask=17, duration_frames=12,
                trigger_after_frames=300,
            ),
        ]
        plan = evaluation.build_episode_plan(cases, repeats=2)
        self.assertEqual(
            [episode.episode_id for episode in plan],
            [
                "normal_repeat_01", "left_repeat_01", "right_repeat_01",
                "normal_repeat_02", "left_repeat_02", "right_repeat_02",
            ],
        )
        self.assertIsNone(plan[0].case)
        self.assertEqual(plan[1].case.case_id, "left")

    def test_batch_repeats_must_be_positive(self):
        with self.assertRaisesRegex(ValueError, "repeats"):
            evaluation.build_episode_plan([], repeats=0)


if __name__ == "__main__":
    unittest.main()
