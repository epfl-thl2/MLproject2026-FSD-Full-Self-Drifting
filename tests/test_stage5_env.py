"""Pure and mocked tests for the Stage 5.2 environment."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
RL_SRC = Path(__file__).resolve().parents[1] / "Project2" / "ReinforceLearning" / "src"
sys.path.insert(0, str(SUPERVISED))
sys.path.insert(0, str(RL_SRC))

import observation as rl_observation  # noqa: E402
from src import stage5_env, stage5_repeatability, steering  # noqa: E402


def state(frame, lap, cp, *, time=100, race_state=81, backwards=0, speed=500, keys=1):
    return {
        "frame": frame, "lap": lap, "cp": cp, "time": time,
        "race_state": race_state, "isGoingBackwards": backwards,
        "speed": speed, "terrainType": 2, "place": 7, "keys": keys,
    }


class TrackerTests(unittest.TestCase):
    def test_standing_starts_after_sentinel_and_ends_first_lap(self):
        spec = stage5_env.EpisodeSpec("s", "standing_lap", "x.state")
        tracker = stage5_env.LapSegmentTracker(spec, state(0, 2005, 0, time=0, race_state=113))
        self.assertFalse(tracker.update(state(4, 2005, 0, time=0, race_state=113)))
        events = tracker.update(state(8, 0, 0, time=1))
        self.assertEqual(events[0]["type"], "standing_start")
        self.assertFalse(tracker.result.done)
        self.assertEqual(tracker.update(state(100, 1, 0, time=100))[0]["type"], "lap_complete")

    def test_flying_loaded_after_crossing_needs_only_next_crossing(self):
        spec = stage5_env.EpisodeSpec("f", "flying_lap", "x.state")
        tracker = stage5_env.LapSegmentTracker(spec, state(100, 1, 0))
        self.assertIsNotNone(tracker.result.start_event)
        self.assertFalse(tracker.update(state(200, 1, 12)))
        self.assertEqual(tracker.update(state(300, 2, 0))[0]["type"], "lap_complete")

    def test_pause_state_four_is_not_lap_completion(self):
        spec = stage5_env.EpisodeSpec("f", "flying_lap", "x.state")
        tracker = stage5_env.LapSegmentTracker(spec, state(100, 1, 3))
        self.assertFalse(tracker.update(state(104, 1, 3, race_state=4)))
        self.assertFalse(tracker.result.done)

    def test_segment_requires_leaving_start_and_forward_target(self):
        spec = stage5_env.EpisodeSpec("g", "segment", "x.state", target_cp=8)
        tracker = stage5_env.LapSegmentTracker(spec, state(100, 1, 0))
        self.assertFalse(tracker.update(state(104, 1, 0)))
        self.assertFalse(tracker.update(state(108, 1, 4)))
        self.assertFalse(tracker.update(state(112, 1, 0, backwards=24)))
        self.assertFalse(tracker.update(state(116, 1, 4)))
        self.assertEqual(tracker.update(state(120, 1, 8))[0]["type"], "target_gate")

    def test_segment_checkpoint_wrap_is_forward(self):
        spec = stage5_env.EpisodeSpec("w", "segment", "x.state", target_cp=0)
        tracker = stage5_env.LapSegmentTracker(spec, state(100, 1, 28))
        self.assertEqual(tracker.update(state(104, 2, 0))[0]["type"], "target_gate")

    def test_timeout_and_race_finish(self):
        timeout = stage5_env.EpisodeSpec("g", "segment", "x.state", target_cp=7, max_frames=8)
        tracker = stage5_env.LapSegmentTracker(timeout, state(100, 1, 1))
        self.assertEqual(tracker.update(state(108, 1, 2))[0]["type"], "max_frames")
        finish = stage5_env.LapSegmentTracker(
            stage5_env.EpisodeSpec("h", "segment", "x.state", target_cp=7),
            state(100, 2, 1),
        )
        self.assertEqual(finish.update(state(104, 3, 0))[0]["type"], "race_finished")

    def test_standing_start_timeout(self):
        spec = stage5_env.EpisodeSpec(
            "s", "standing_lap", "x.state", max_frames=8
        )
        tracker = stage5_env.LapSegmentTracker(
            spec, state(0, 2005, 0, time=0, race_state=81)
        )
        self.assertEqual(
            tracker.update(state(8, 2005, 0, time=1, race_state=81))[0]["type"],
            "start_timeout_frames",
        )


class _Reader:
    def __init__(self, state_value):
        self.value = dict(state_value)
        self.saved = None
        self.released = 0

    def read(self):
        return dict(self.value)

    def save_state_path(self, path):
        Path(path).write_bytes(b"state")

    def release(self):
        self.released += 1

    def load_state(self):
        self.value["frame"] = 1000


class SnapshotTests(unittest.TestCase):
    def test_snapshot_rebases_limiter_and_restores_python_state(self):
        reader = _Reader(state(100, 1, 3))
        limiter = steering.SteeringLimiter(max_seconds=0.3, fps=60, accelerate_mask=1)
        limiter.direction = "left"
        limiter.start_frame = 88
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(
            stage5_env.common, "capture_observation", return_value=np.zeros((160, 240), np.uint8)
        ):
            snapshot = stage5_env.Stage5Snapshot.capture(
                reader, limiter, directory, "snap", counters={"decision": 4},
                time_bases={"episode_frame": 80},
            )
            runtime = Path(directory) / "runtime.state"
            restored = snapshot.restore(reader, limiter, runtime)
        self.assertEqual(snapshot.limiter_elapsed_frames, 12)
        self.assertEqual(limiter.direction, "left")
        self.assertEqual(limiter.start_frame, 988)
        self.assertEqual(restored["counters"], {"decision": 4})
        self.assertEqual(restored["current_keys"], 1)
        self.assertEqual(reader.released, 1)


class AtomicBridgeTests(unittest.TestCase):
    def test_generated_lua_contains_atomic_boundary_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reader.lua"
            rl_observation.write_lua_bridge(
                path, state_path=Path(directory) / "runtime.state",
                screenshot_path=Path(directory) / "shot.png",
            )
            code = path.read_text(encoding="utf-8")
            for token in (
                "ATOMIC_CAPTURE", "ATOMIC_LOAD", "ATOMIC_SEQUENCE",
                "bridge.actionQueue", "sequence_tick", "frame_overshoot",
            ):
                self.assertIn(token, code)

    def test_atomic_capture_sends_one_command_and_reads_two_lines(self):
        reader = rl_observation.ObservationReader()
        reader.client = mock.Mock()
        reader.request_id = 0
        snapshot_row = {"request_id": 1, "generation": 7, "frame": 100, "keys": 0}
        acknowledgement = {
            "request_id": 1, "generation": 7, "command": "ATOMIC_CAPTURE",
        }
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "snap.state"
            shot_path = Path(directory) / "snap.png"
            with mock.patch.object(
                reader, "_receive", side_effect=[snapshot_row, acknowledgement]
            ):
                parsed, ack = reader.atomic_capture(state_path, shot_path)
        self.assertEqual(parsed["frame"], 100)
        self.assertEqual(ack["command"], "ATOMIC_CAPTURE")
        sent = reader.client.sendall.call_args[0][0].decode()
        self.assertTrue(sent.startswith("ATOMIC_CAPTURE\t1\t"))
        self.assertIn("\t" + str(shot_path.resolve()) + "\t", sent)
        self.assertTrue(sent.endswith(str(state_path.resolve()) + "\n"))

    def test_frame_lock_is_opt_in_for_stage5_cli(self):
        repeatability = stage5_repeatability.build_parser().parse_args([
            "--state", "x.state", "--output", "report.json",
        ])
        environment = stage5_env.build_parser().parse_args([
            "--manifest", "manifest.json", "--checkpoint", "model.pt",
        ])
        self.assertFalse(repeatability.frame_lock)
        self.assertFalse(environment.frame_lock)

    def test_atomic_result_parses_snapshots_and_boundary_rows(self):
        fields = rl_observation.config.MEMORY_FIELDS
        raw = "\t".join("00" * int(dtype[-1]) for _address, dtype in fields.values())
        snapshot_line = (
            f"MKSC1\t{rl_observation.schema_id(fields)}\t1\t1\t100\tTEST\t0\t{raw}\n"
        )
        boundary = {
            "schema": "stage5_atomic_boundary_v1", "request": 1, "index": 0,
            "scheduled_frame": 100, "observed_frame": 100,
            "frame_overshoot": 0, "shot": "/tmp/seq_1_0.png",
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.jsonl"
            path.write_text(snapshot_line + json.dumps(boundary) + "\n", encoding="utf-8")
            snapshots, boundaries = stage5_repeatability._atomic_result(
                mock.Mock(fields=fields), path
            )
        self.assertEqual(len(snapshots), 1)
        self.assertEqual(snapshots[0]["frame"], 100)
        self.assertEqual(boundaries[0]["frame_overshoot"], 0)


class AtomicSnapshotTests(unittest.TestCase):
    class _AtomicReader(_Reader):
        def __init__(self, value):
            super().__init__(value)
            self.atomic_calls = []
            self.atomic_load_calls = []

        def atomic_capture(self, state_path, shot_path):
            self.atomic_calls.append((state_path, shot_path))
            Path(state_path).write_bytes(b"state")
            return dict(self.value), {"command": "ATOMIC_CAPTURE", "generation": 1}

        def capture_gray_from(self, path, previous_mtime_ns=0):
            return np.zeros((160, 240), np.uint8)

        def atomic_load(self, state_path, mask, hold_frames, shot_path):
            self.atomic_load_calls.append((state_path, mask, hold_frames, shot_path))
            self.value["frame"] = 1000
            return dict(self.value), {"command": "ATOMIC_LOAD", "generation": 1}

    def test_default_snapshot_stays_real_time_even_with_atomic_reader(self):
        reader = self._AtomicReader(state(100, 1, 3))
        limiter = steering.SteeringLimiter(max_seconds=0.3, fps=60, accelerate_mask=1)
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(
            stage5_env.common, "capture_observation",
            return_value=np.zeros((160, 240), np.uint8),
        ):
            snapshot = stage5_env.Stage5Snapshot.capture(
                reader, limiter, directory, "snap"
            )
            restored = snapshot.restore(
                reader, limiter, Path(directory) / "runtime.state"
            )
        self.assertEqual(reader.atomic_calls, [])
        self.assertEqual(reader.atomic_load_calls, [])
        self.assertEqual(reader.released, 1)
        self.assertFalse(restored["atomic_restore"]["used"])

    def test_snapshot_uses_atomic_capture_and_restore_without_release(self):
        reader = self._AtomicReader(state(100, 1, 3))
        limiter = steering.SteeringLimiter(max_seconds=0.3, fps=60, accelerate_mask=1)
        limiter.direction = "left"
        limiter.start_frame = 88
        with tempfile.TemporaryDirectory() as directory:
            snapshot = stage5_env.Stage5Snapshot.capture(
                reader, limiter, directory, "snap", counters={"decision": 4},
                frame_lock=True,
            )
            runtime = Path(directory) / "runtime.state"
            restored = snapshot.restore(reader, limiter, runtime, frame_lock=True)
            metadata = json.loads((Path(directory) / "snap.json").read_text())
        self.assertEqual(metadata["atomic_capture"]["used"], True)
        self.assertEqual(metadata["atomic_capture"]["frame"], 100)
        self.assertEqual(len(reader.atomic_calls), 1)
        self.assertEqual(len(reader.atomic_load_calls), 1)
        self.assertEqual(reader.atomic_load_calls[0][1], 1)
        self.assertEqual(reader.released, 0)
        self.assertEqual(restored["atomic_restore"]["used"], True)
        self.assertEqual(restored["atomic_restore"]["frame"], 1000)
        self.assertEqual(limiter.start_frame, 988)


if __name__ == "__main__":
    unittest.main()
