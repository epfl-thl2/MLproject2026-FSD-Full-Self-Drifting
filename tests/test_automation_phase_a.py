import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from automation import collect, common, play_collect, select  # noqa: E402
from src import passive_recorder as passive_recorder_module  # noqa: E402


def frame_row(frame, keys=1, terrain=2, backwards=0, speed=500, cp=0,
              lap=0, race_state=113, track=35):
    return {
        "frame": frame,
        "keys": keys,
        "telemetry": {
            "speed": speed, "lap": lap, "cp": cp, "time": frame,
            "race_state": race_state, "place": 5,
            "isGoingBackwards": backwards, "terrainType": terrain,
            "track": track, "courseType": 1,
        },
    }


def write_session(raw_root, session_id="session_test", race_id="race_001",
                  rows=None, summary_overrides=None, data_source="human_passive_recording"):
    raw_root = Path(raw_root)
    session_dir = raw_root / "human_passive_recording" / session_id
    race_dir = session_dir / race_id
    shots = session_dir / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    race_dir.mkdir(parents=True, exist_ok=True)
    rows = rows if rows is not None else []
    for row in rows:
        Image.new("RGB", (240, 160), (10, 20, 30)).save(
            shots / f"frame_{row['frame']}.png"
        )
    (race_dir / "frames.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )
    (race_dir / "events.jsonl").write_text("", encoding="utf-8")
    summary = {
        "schema": "stage5_3_race_summary_v1",
        "race_id": race_id,
        "data_source": data_source,
        "started": True,
        "termination_reason": "official_finish_candidate",
        "frame_start": rows[0]["frame"] if rows else 0,
        "frame_end": rows[-1]["frame"] if rows else 0,
        "checkpoint_span": 29,
        "checkpoint_span_source": "track_table",
        "track_id_from_memory": 35,
        "checkpoint_span_conflicts": [],
    }
    summary.update(summary_overrides or {})
    common.write_json_atomic(race_dir / "summary.json", summary)
    common.write_json_atomic(session_dir / "session_summary.json", {
        "schema": "stage5_3_session_summary_v1",
        "session_id": session_id,
        "data_source": data_source,
        "races": [race_id],
        "stopped_by": "test",
        "interrupted": False,
    })
    (session_dir / "frames.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )
    return session_dir


def sample_rows():
    rows = []
    # Four-frame stable Racing window.
    for offset in range(4):
        rows.append(frame_row(100 + offset, keys=1, terrain=2, speed=500))
    # Abnormal anchor followed by verified forward recovery.
    rows.append(frame_row(104, keys=1, terrain=4, speed=60, cp=0))
    for frame in range(105, 300):
        rows.append(frame_row(frame, keys=1, terrain=2, speed=500, cp=4))
    # Unsupported action window.
    for offset in range(4):
        rows.append(frame_row(300 + offset, keys=8, terrain=2, speed=500))
    # Non-active race state: insufficient evidence, kept as Uncertain.
    for offset in range(4):
        rows.append(frame_row(400 + offset, keys=1, terrain=2, speed=500,
                              race_state=4))
    return rows


class TrackResolutionTests(unittest.TestCase):
    def test_unknown_span_is_not_defaulted_to_peach(self):
        with tempfile.TemporaryDirectory() as directory:
            session = write_session(
                directory, summary_overrides={
                    "checkpoint_span": 29,
                    "checkpoint_span_source": "default_peach_scope",
                    "track_id_from_memory": None,
                }
            )
            rules = common.load_rules()
            result = collect.resolve_track_for_race(session / "race_001", rules)
            self.assertEqual(result["track_status"], "unknown")
            self.assertIsNone(result["checkpoint_span"])
            self.assertFalse(result["training_eligible"])

    def test_observed_cp_override_maps_to_riverside_without_calibration(self):
        with tempfile.TemporaryDirectory() as directory:
            session = write_session(
                directory, summary_overrides={
                    "checkpoint_span": 49,
                    "checkpoint_span_source": "observed_cp_override",
                    "track_id_from_memory": 35,
                    "checkpoint_span_conflicts": [
                        {"frame": 105, "from": 29, "to": 49}
                    ],
                }
            )
            rules = common.load_rules()
            result = collect.resolve_track_for_race(session / "race_001", rules)
            self.assertEqual(result["track_name"], "Riverside Park")
            self.assertEqual(result["checkpoint_span"], 49)
            self.assertEqual(result["calibration_status"], "uncalibrated")
            self.assertFalse(result["training_eligible"])

    def test_explicit_override_confirms_peach(self):
        with tempfile.TemporaryDirectory() as directory:
            session = write_session(directory)
            rules = common.load_rules()
            result = collect.resolve_track_for_race(
                session / "race_001", rules, "Peach Circuit"
            )
            self.assertEqual(result["track_status"], "user_confirmed")
            self.assertTrue(result["training_eligible"])


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.raw_root = self.root / "raw"
        self.state_root = self.root / "state"
        self.pool_root = self.root / "pools"
        self.runtime = {
            "raw_root": str(self.raw_root),
            "state_root": str(self.state_root),
            "pool_root": str(self.pool_root),
            "simulator_lock": str(self.root / "state" / "simulator.lock"),
            "default_collection_id": "human_passive_recording",
            "port": 0,
            "capture_every": 4,
        }
        self.rules = common.load_rules()
        self.session = write_session(self.raw_root, rows=sample_rows())
        collect.write_session_index(self.session, self.rules)

    def tearDown(self):
        self.temp.cleanup()

    def test_process_session_classifies_four_categories(self):
        result = select.process_session(self.session, self.rules, self.runtime)
        categories = result["summary"]["categories"]
        self.assertGreaterEqual(categories.get("Racing", 0), 1)
        self.assertGreaterEqual(categories.get("Recovery", 0), 1)
        self.assertEqual(categories.get("Invalid", 0), 1)
        self.assertGreater(categories.get("Uncertain", 0), 0)
        summary = common.read_json(self.session / "race_001" / "selection_summary.json")
        self.assertEqual(summary["split"], "train")

    def test_reprocessing_is_idempotent(self):
        first = select.process_session(self.session, self.rules, self.runtime)
        registry = self.state_root / "dataset_registry.jsonl"
        first_lines = len(registry.read_text().splitlines())
        second = select.process_session(self.session, self.rules, self.runtime)
        self.assertEqual(first["dataset_version"], second["dataset_version"])
        self.assertEqual(len(registry.read_text().splitlines()), first_lines)
        self.assertEqual(second["summary"]["skipped_races"], 1)

    def test_reprocess_after_track_confirmation_updates_latest_registry(self):
        unknown = common.load_rules()
        with tempfile.TemporaryDirectory() as directory:
            session = write_session(
                Path(directory) / "raw", summary_overrides={
                    "checkpoint_span": 29,
                    "checkpoint_span_source": "default_peach_scope",
                    "track_id_from_memory": None,
                },
                rows=[frame_row(100 + i, keys=1) for i in range(4)],
            )
            runtime = dict(self.runtime)
            runtime["raw_root"] = str(Path(directory) / "raw")
            collect.write_session_index(session, unknown)
            first = select.process_session(session, unknown, runtime)
            self.assertEqual(
                first["summary"]["categories"].get("Uncertain"), 1
            )
            collect.write_session_index(session, unknown, {"race_001": "Peach Circuit"})
            second = select.process_session(
                session, unknown, runtime, track_overrides={"race_001": "Peach Circuit"}
            )
            self.assertGreaterEqual(second["summary"]["categories"].get("Racing", 0), 1)
            registry = common.latest_by_key(
                Path(runtime["state_root"]) / "dataset_registry.jsonl", "sample_key"
            )
            latest = next(iter(registry.values()))
            self.assertEqual(latest["category"], "Racing")
            self.assertEqual(latest["track_status"], "user_confirmed")

    def test_abandoned_race_never_enters_training_pool(self):
        session = write_session(
            self.raw_root, session_id="abandoned_session", race_id="race_001",
            rows=[frame_row(100 + i, keys=1) for i in range(8)],
            summary_overrides={"termination_reason": "race_abandoned"},
        )
        collect.write_session_index(session, self.rules)
        result = select.process_session(session, self.rules, self.runtime)
        self.assertEqual(result["summary"]["categories"].get("Invalid"), 2)
        summary = common.read_json(session / "race_001" / "selection_summary.json")
        self.assertEqual(summary["admission"], "invalid")
        self.assertEqual(summary["split"], "unassigned")
        state = common.read_json(Path(self.runtime["state_root"]) / "dataset_state.json")
        self.assertEqual(state["pool_samples"], 0)

    def test_ambiguous_exit_is_uncertain_and_unassigned(self):
        session = write_session(
            self.raw_root, session_id="ambiguous_session", race_id="race_001",
            rows=[frame_row(100 + i, keys=1) for i in range(8)],
            summary_overrides={"termination_reason": "race_ended_unspecified"},
        )
        collect.write_session_index(session, self.rules)
        result = select.process_session(session, self.rules, self.runtime)
        self.assertEqual(result["summary"]["categories"].get("Uncertain"), 2)
        summary = common.read_json(session / "race_001" / "selection_summary.json")
        self.assertEqual(summary["admission"], "uncertain")
        self.assertEqual(summary["split"], "unassigned")

    def test_materialize_pool_uses_single_frame_shape(self):
        select.process_session(self.session, self.rules, self.runtime)
        result = select.materialize_pool(runtime=self.runtime)
        self.assertTrue(result["files"])
        for item in result["files"]:
            with np.load(item["path"]) as data:
                self.assertEqual(data["frames"].ndim, 3)
                self.assertEqual(tuple(data["frames"].shape[1:]), (160, 240))
                self.assertEqual(data["masks"].shape[0], data["frames"].shape[0])
                self.assertEqual(int(data["decision_frames"]), 4)


class LockTests(unittest.TestCase):
    def test_stale_lock_is_recovered(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "simulator.lock"
            common.write_json_atomic(path, {
                "pid": 99999999, "owner": "dead", "purpose": "test",
                "created_epoch": 0,
            })
            lock = common.SimulatorLock(path, "new", "test")
            lock.acquire()
            self.assertTrue(lock.acquired)
            lock.release()
            self.assertFalse(path.exists())

    def test_live_lock_blocks_second_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "simulator.lock"
            lock = common.SimulatorLock(path, "first", "test")
            lock.acquire()
            try:
                with self.assertRaisesRegex(RuntimeError, "locked"):
                    common.SimulatorLock(path, "second", "test").acquire()
            finally:
                lock.release()


class PlayCollectTests(unittest.TestCase):
    def test_pipeline_recorder_invokes_callback_per_race(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "probe"
            recorder = collect.PipelinePassiveRecorder(
                collection_id="test", output_root=path, port=0,
                on_race_finished=lambda race_id: None,
            )
            calls = []
            recorder.on_race_finished = calls.append
            tracker = mock.Mock(race_id="race_001", laps=[], rows=[])
            with mock.patch.object(
                passive_recorder_module.PassiveRecorder, "_finish_current"
            ) as parent:
                recorder._finish_current(tracker)
            parent.assert_called_once_with(tracker)
            self.assertEqual(calls, ["race_001"])

    def test_run_collection_writes_index_and_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw_root = root / "raw"
            session = write_session(raw_root, rows=[
                frame_row(100 + i, keys=1) for i in range(4)
            ])
            runtime = {
                "raw_root": str(raw_root),
                "state_root": str(root / "state"),
                "pool_root": str(root / "pools"),
                "simulator_lock": str(root / "state" / "simulator.lock"),
                "default_collection_id": "human_passive_recording",
                "port": 0,
                "capture_every": 4,
            }
            rules = common.load_rules()

            class FakeRecorder:
                def __init__(self, **kwargs):
                    self.session_dir = session

                def run(self, max_seconds=0.0):
                    return None

            args = mock.Mock(
                collection_id=None, port=None, capture_every=None,
                max_races=0, max_seconds=0.0, track_override=[],
                auto_load_lua=False,
            )
            with mock.patch.object(collect, "PipelinePassiveRecorder", FakeRecorder):
                result = collect.run_collection(args, rules, runtime)
            self.assertEqual(result["races"], 1)
            self.assertEqual(result["selection"]["samples"], 1)
            self.assertTrue((session / "session_index.json").exists())
            self.assertFalse((Path(runtime["simulator_lock"])).exists())


if __name__ == "__main__":
    unittest.main()
