import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SUPERVISED = ROOT / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import baseline_eval, common, model, policy_selector  # noqa: E402

POLICY_RACING = policy_selector.POLICY_RACING
POLICY_RECOVERY = policy_selector.POLICY_RECOVERY
START_FRAME = 1000
GRACE_END = START_FRAME + 180


def state(frame=GRACE_END, lap=0, cp=0, speed=500, terrain=1,
          backwards=0, place=5, game_time=1000):
    return {
        "frame": frame,
        "lap": lap,
        "cp": cp,
        "speed": speed,
        "place": place,
        "time": game_time,
        "isGoingBackwards": backwards,
        "race_state": 113,
        "terrainType": terrain,
    }


def selector(**overrides):
    config = policy_selector.PolicySelectorConfig.from_dict(overrides)
    return policy_selector.PolicySelector(config, start_frame=START_FRAME)


def drive(subject, states):
    """Feed states, return (final_policy, all events)."""
    policy = None
    events = []
    for row in states:
        policy, step_events = subject.choose(row)
        events.extend(step_events)
    return policy, events


class ProgressTests(unittest.TestCase):
    def test_prestart_sentinel_normalised_to_lap_zero(self):
        self.assertEqual(
            policy_selector.normalised_progress(state(lap=2005, cp=0)), 0
        )
        self.assertEqual(
            policy_selector.normalised_progress(state(lap=2005, cp=7)), 1
        )
        self.assertEqual(
            policy_selector.normalised_progress(state(lap=1, cp=31)), 15
        )
        self.assertIsNone(
            policy_selector.normalised_progress({"lap": None, "cp": 0})
        )

    def test_progress_gain_uses_checkpoint_granularity(self):
        self.assertEqual(
            policy_selector.normalised_progress(state(cp=3)),
            policy_selector.normalised_progress(state(cp=0)),
        )
        self.assertGreater(
            policy_selector.normalised_progress(state(cp=4)),
            policy_selector.normalised_progress(state(cp=0)),
        )


class EntryRuleTests(unittest.TestCase):
    def test_initial_policy_is_racing_without_events(self):
        subject = selector()
        policy, events = subject.choose(state())
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual(events, [])

    def test_e1_requires_three_consecutive_off_course_decisions(self):
        subject = selector()
        rows = [state(frame=GRACE_END + index, terrain=3) for index in range(3)]
        policy, events = drive(subject, rows[:2])
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual(events, [])
        policy, events = subject.choose(rows[2])
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual([row["reason"] for row in events], ["E1_off_course"])

    def test_e1_counter_resets_after_one_normal_decision(self):
        subject = selector()
        drive(subject, [state(frame=GRACE_END, terrain=3),
                        state(frame=GRACE_END + 1, terrain=2)])
        policy, events = drive(subject, [
            state(frame=GRACE_END + 2, terrain=3),
            state(frame=GRACE_END + 3, terrain=3),
        ])
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual(events, [])

    def test_e2_requires_two_consecutive_wrong_way_decisions(self):
        subject = selector()
        policy, events = drive(subject, [
            state(frame=GRACE_END, backwards=16),
            state(frame=GRACE_END + 1, backwards=24),
        ])
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual([row["reason"] for row in events], ["E2_wrong_way"])

    def test_e3_is_suppressed_during_start_grace(self):
        subject = selector()
        rows = [state(frame=START_FRAME + index, speed=50) for index in range(10)]
        policy, events = drive(subject, rows)
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual(events, [])

    def test_e3_triggers_after_six_low_speed_decisions(self):
        subject = selector()
        rows = [state(frame=GRACE_END + index, speed=50) for index in range(6)]
        policy, events = drive(subject, rows[:5])
        self.assertEqual(policy, POLICY_RACING)
        policy, events = subject.choose(rows[5])
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual([row["reason"] for row in events], ["E3_low_speed"])

    def test_e4_triggers_after_ninety_stalled_decisions(self):
        subject = selector()
        rows = [state(frame=GRACE_END + index, speed=200, cp=0)
                for index in range(90)]
        policy, events = drive(subject, rows[:89])
        self.assertEqual(policy, POLICY_RACING)
        policy, events = subject.choose(rows[89])
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual([row["reason"] for row in events], ["E4_no_progress"])

    def test_e4_resets_when_checkpoint_progress_advances(self):
        subject = selector()
        rows = [state(frame=GRACE_END + index, speed=200, cp=0)
                for index in range(89)]
        drive(subject, rows)
        policy, events = subject.choose(
            state(frame=GRACE_END + 89, speed=200, cp=4)
        )
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual(events, [])
        rows = [state(frame=GRACE_END + 90 + index, speed=200, cp=4)
                for index in range(89)]
        policy, events = drive(subject, rows)
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual(events, [])

    def test_e4_accepts_prestart_sentinel_as_progress_zero(self):
        subject = selector()
        rows = [state(frame=GRACE_END + index, lap=2005, cp=0, speed=200)
                for index in range(89)]
        policy, events = drive(subject, rows)
        self.assertEqual(policy, POLICY_RACING)
        policy, events = subject.choose(
            state(frame=GRACE_END + 89, lap=2005, cp=4, speed=200)
        )
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual(events, [])

    def test_entry_events_are_control_free_and_complete(self):
        subject = selector()
        rows = [state(frame=GRACE_END + index, terrain=3) for index in range(3)]
        _, events = drive(subject, rows)
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event["type"], "policy_switch")
        self.assertEqual(event["from_policy"], POLICY_RACING)
        self.assertEqual(event["to_policy"], POLICY_RECOVERY)
        self.assertEqual(event["frame"], GRACE_END + 2)
        self.assertEqual(event["normalized_progress"], 0)
        self.assertEqual(event["consecutive_decisions"], 3)
        self.assertEqual(set(event["state"]), set(policy_selector.TELEMETRY_KEYS))
        self.assertNotIn("mask", event)


class ExitRuleTests(unittest.TestCase):
    def _enter_recovery(self, subject, cp=0, lap=0):
        drive(subject, [
            state(frame=GRACE_END, lap=lap, cp=cp, terrain=3),
            state(frame=GRACE_END + 1, lap=lap, cp=cp, terrain=3),
            state(frame=GRACE_END + 2, lap=lap, cp=cp, terrain=3),
        ])
        self.assertEqual(subject.active_policy, POLICY_RECOVERY)

    def test_exit_requires_all_conditions_and_twelve_stable_decisions(self):
        subject = selector()
        self._enter_recovery(subject)
        stable = [state(frame=GRACE_END + 3 + index, cp=4)
                  for index in range(18)]
        policy, events = drive(subject, stable)
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual(events, [])
        policy, events = subject.choose(state(frame=GRACE_END + 21, cp=4))
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual([row["reason"] for row in events], ["exit_stable"])

    def test_exit_rejects_off_road_or_backwards_or_slow(self):
        for overrides in ({"terrain": 3}, {"backwards": 16}, {"speed": 50}):
            with self.subTest(overrides=overrides):
                subject = selector()
                self._enter_recovery(subject)
                rows = [state(frame=GRACE_END + 3 + index, cp=4, **overrides)
                        for index in range(40)]
                policy, events = drive(subject, rows)
                self.assertEqual(policy, POLICY_RECOVERY)
                self.assertEqual(events, [])

    def test_exit_rejects_driving_on_road_without_forward_progress(self):
        subject = selector()
        self._enter_recovery(subject)
        rows = [state(frame=GRACE_END + 3 + index, cp=0)
                for index in range(40)]
        policy, events = drive(subject, rows)
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual(events, [])

    def test_progress_gate_allows_rejoin_behind_entry_within_rollback(self):
        subject = selector()
        self._enter_recovery(subject, cp=28)
        behind = [state(frame=GRACE_END + 3 + index, cp=20)
                  for index in range(8)]
        ahead = [state(frame=GRACE_END + 11 + index, cp=24)
                 for index in range(12)]
        policy, events = drive(subject, behind + ahead)
        self.assertEqual(policy, POLICY_RACING)
        self.assertEqual([row["reason"] for row in events], ["exit_stable"])
        self.assertEqual(events[0]["normalized_progress"], 6)

    def test_progress_gate_rejects_deep_rollback(self):
        subject = selector()
        self._enter_recovery(subject, cp=28)
        rows = [state(frame=GRACE_END + 3 + index, cp=12)
                for index in range(40)]
        policy, events = drive(subject, rows)
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual(events, [])

    def test_min_dwell_delays_exit(self):
        subject = selector(min_dwell_decisions=8, exit_consecutive_decisions=12)
        self._enter_recovery(subject)
        rows = [state(frame=GRACE_END + 3 + index, cp=4)
                for index in range(19)]
        policy, events = drive(subject, rows[:18])
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual(events, [])

    def test_e1_retriggers_immediately_after_exit(self):
        subject = selector()
        self._enter_recovery(subject)
        stable = [state(frame=GRACE_END + 3 + index, cp=4)
                  for index in range(19)]
        drive(subject, stable)
        self.assertEqual(subject.active_policy, POLICY_RACING)
        policy, events = drive(subject, [
            state(frame=GRACE_END + 22, terrain=3),
            state(frame=GRACE_END + 23, terrain=3),
            state(frame=GRACE_END + 24, terrain=3),
        ])
        self.assertEqual(policy, POLICY_RECOVERY)
        self.assertEqual([row["reason"] for row in events], ["E1_off_course"])

    def test_recovery_stalled_emitted_once(self):
        subject = selector()
        self._enter_recovery(subject)
        rows = [state(frame=GRACE_END + 3 + index, terrain=3, speed=50)
                for index in range(130)]
        _, events = drive(subject, rows)
        stalled = [row for row in events if row["type"] == "recovery_stalled"]
        self.assertEqual(len(stalled), 1)
        self.assertEqual(stalled[0]["frame"], GRACE_END + 3 + 119)
        self.assertEqual(stalled[0]["from_policy"], POLICY_RECOVERY)
        self.assertEqual(stalled[0]["to_policy"], POLICY_RECOVERY)
        self.assertEqual(subject.active_policy, POLICY_RECOVERY)


class ConfigAndSummaryTests(unittest.TestCase):
    def test_config_rejects_overlapping_rules_and_zero_thresholds(self):
        with self.assertRaises(ValueError):
            policy_selector.PolicySelectorConfig.from_dict({
                "drivable_terrain": [0, 1, 2, 3],
            })
        with self.assertRaises(ValueError):
            policy_selector.PolicySelectorConfig.from_dict({
                "e1_consecutive_decisions": 0,
            })

    def test_config_round_trip(self):
        config = policy_selector.PolicySelectorConfig.from_dict({
            "max_rollback_units": 3,
        })
        restored = policy_selector.PolicySelectorConfig.from_dict(config.to_dict())
        self.assertEqual(restored, config)

    def test_summary_counts_decisions_seconds_and_switches(self):
        subject = selector()
        policy, events = drive(subject, [
            state(frame=GRACE_END, terrain=3),
            state(frame=GRACE_END + 5, terrain=3),
            state(frame=GRACE_END + 10, terrain=3),
        ])
        self.assertEqual(policy, POLICY_RECOVERY)
        summary = subject.summary(60.0)
        self.assertEqual(summary["switches"], 1)
        self.assertEqual(summary["switch_reasons"], {"E1_off_course": 1})
        self.assertEqual(summary["racing_decisions"], 2)
        self.assertEqual(summary["recovery_decisions"], 1)
        self.assertAlmostEqual(summary["racing_seconds"], 5 / 60.0)
        self.assertAlmostEqual(summary["recovery_seconds"], 5 / 60.0)


class DualPolicyLoaderTests(unittest.TestCase):
    CONFIG = (SUPERVISED
              / "stage6/evaluation/cases/dual_policy_config_v1.json")

    def _checkpoint_payload(self):
        return {
            "class_masks": [1, 17, 33],
            "class_labels": ["accelerate", "left", "right"],
            "decision_frames": 4,
            "observation_shape": list(common.OBSERVATION_SHAPE),
        }

    def test_frozen_config_loads_two_checkpoints(self):
        payload = dict(self._checkpoint_payload())
        with mock.patch.object(model, "load_checkpoint",
                               return_value=(object(), [1, 17, 33], payload)) as loader:
            bundle = baseline_eval.resolve_dual_policy(self.CONFIG, "cpu")
        self.assertEqual(loader.call_count, 2)
        self.assertTrue(bundle["manifest"]["frozen"])
        self.assertEqual(bundle["class_masks"], [1, 17, 33])
        self.assertEqual(bundle["selector_config"].e1_consecutive_decisions, 3)
        self.assertIn(POLICY_RACING, bundle["networks"])
        self.assertIn(POLICY_RECOVERY, bundle["networks"])
        self.assertGreaterEqual(bundle["load_seconds"], 0.0)

    def test_non_frozen_config_is_rejected(self):
        raw = json.loads(self.CONFIG.read_text(encoding="utf-8"))
        raw["frozen"] = False
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dual_policy_config.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not frozen"):
                baseline_eval.resolve_dual_policy(path, "cpu")

    def test_checkpoint_metadata_mismatch_is_rejected(self):
        first = self._checkpoint_payload()
        second = dict(first)
        second["class_masks"] = [1, 17]
        with mock.patch.object(
            model, "load_checkpoint",
            side_effect=[(object(), [1, 17, 33], first),
                         (object(), [1, 17], second)],
        ):
            with self.assertRaisesRegex(ValueError, "metadata differs"):
                baseline_eval.resolve_dual_policy(self.CONFIG, "cpu")


if __name__ == "__main__":
    unittest.main()
