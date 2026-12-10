"""Stage 5.3 passive-recorder pure logic and Lua-safety tests."""

import json
import signal
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SUPERVISED = ROOT / "Project2" / "SupervisedLearning"
RL_SRC = ROOT / "Project2" / "ReinforceLearning" / "src"
for path in (str(SUPERVISED), str(RL_SRC)):
    if path not in sys.path:
        sys.path.insert(0, path)

import config as rl_config  # noqa: E402
import observation as rl_observation  # noqa: E402
import passive_bridge  # noqa: E402
from src.passive_recorder import (  # noqa: E402
    PassiveRaceTracker, PassiveRecorder, analyze_session, compatible_action,
    decision_samples, decision_stats, sha256_file, GBA_A, GBA_LEFT, GBA_RIGHT,
    repair_trailing_jsonl,
)


def row(frame, lap, cp, time, race_state, keys=0, backwards=0, **extra):
    telemetry = {
        "lap": lap, "cp": cp, "time": time,
        "race_state": race_state, "isGoingBackwards": backwards,
        "speed": 1000, "place": 7, "terrainType": 2,
    }
    telemetry.update(extra)
    return {"frame": frame, "keys": keys, "telemetry": telemetry}


class PassiveBridgeSafetyTests(unittest.TestCase):
    def test_generated_lua_has_no_control_commands(self):
        out = Path("/tmp/stage5_3_passive_template_probe.lua")
        passive_bridge.write_passive_bridge(out, port=18766)
        code_lines = [line for line in out.read_text().splitlines()
                      if not line.strip().startswith("--")]
        code = "\n".join(code_lines)
        for forbidden in ("setKeys", "emu:step", "saveStateFile", "loadStateFile"):
            self.assertNotIn(forbidden, code)

    def test_generate_read_only_script(self):
        out = Path("/tmp/stage5_3_passive_probe.lua")
        result = passive_bridge.write_passive_bridge(out, port=18766, capture_every=4)
        self.assertTrue(out.exists())
        code = "\n".join(line for line in out.read_text().splitlines() if not line.strip().startswith("--"))
        self.assertIn("PASSIVE_START", code)
        self.assertNotIn("setKeys", code)
        self.assertNotIn("loadStateFile", code)
        self.assertEqual(result["path"], out)

    def test_passive_start_path_command_matches_parser(self):
        out = Path("/tmp/stage5_3_passive_path_probe.lua")
        passive_bridge.write_passive_bridge(out, port=18766)
        code = out.read_text()
        self.assertIn('"^(PASSIVE_START)%s+(%d+)%s+(.+)$"', code)

    def test_macos_listen_script_avoids_lua_client_receive_path(self):
        out = Path("/tmp/stage5_3_passive_listen_probe.lua")
        passive_bridge.write_passive_bridge(out, port=18766, listen=True)
        code = out.read_text()
        self.assertIn('socket.bind("127.0.0.1", 18766)', code)
        self.assertNotIn('socket.connect("127.0.0.1", 18766)', code)

    def test_reloading_closes_previous_passive_server(self):
        out = Path("/tmp/stage5_3_passive_reload_probe.lua")
        passive_bridge.write_passive_bridge(out, port=18766, listen=True)
        code = out.read_text()
        self.assertIn("if old.server then", code)
        self.assertIn("old.server:close()", code)


class ActionSpaceTests(unittest.TestCase):
    def test_compatible_actions(self):
        self.assertEqual(GBA_A, 1)
        self.assertEqual(GBA_A | GBA_RIGHT, 17)
        self.assertEqual(GBA_A | GBA_LEFT, 33)
        self.assertEqual(compatible_action(GBA_A), 1)
        self.assertEqual(compatible_action(GBA_A | GBA_LEFT), 33)
        self.assertEqual(compatible_action(GBA_A | GBA_RIGHT), 17)

    def test_unsupported_actions_are_not_coerced(self):
        self.assertIsNone(compatible_action(0))
        self.assertIsNone(compatible_action(GBA_A | GBA_LEFT | GBA_RIGHT))
        self.assertIsNone(compatible_action(GBA_A | (1 << 1)))  # B button
        self.assertIsNone(compatible_action(1 << 7))  # Start, no A


class JsonlRepairTests(unittest.TestCase):
    def test_removes_only_partial_final_row(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frames.jsonl"
            good = '{"frame":1}\n{"frame":2}\n'
            path.write_text(good + '{"frame":', encoding="utf-8")
            self.assertEqual(repair_trailing_jsonl(path), 1)
            self.assertEqual(path.read_text(encoding="utf-8"), good)
            self.assertEqual(repair_trailing_jsonl(path), 0)

    def test_rejects_corruption_before_final_row(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frames.jsonl"
            path.write_text('{bad}\n{"frame":2}\n', encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "before EOF"):
                repair_trailing_jsonl(path)


class PassiveRaceLifecycleTests(unittest.TestCase):
    def test_standing_start_laps_checkpoints_finish(self):
        tracker = PassiveRaceTracker("race_001")
        events = []
        events += tracker.update(row(10, 2005, 28, 0, 115))
        events += tracker.update(row(20, 0, 28, 10, 115))
        self.assertTrue(tracker.started)
        self.assertEqual(events[-1]["type"], "race_start")
        events += tracker.update(row(100, 0, 0, 80, 81, keys=GBA_A))
        events += tracker.update(row(200, 1, 28, 200, 81, keys=GBA_A | GBA_RIGHT))
        self.assertIn("lap_complete", [e["type"] for e in events])
        self.assertIn("checkpoint", [e["type"] for e in events])
        events += tracker.update(row(500, 3, 28, 500, 81))
        self.assertEqual(tracker.termination_reason, "lap3_crossing")
        events += tracker.update(row(510, 3, 28, 510, 4))
        self.assertEqual(tracker.termination_reason, "official_finish_candidate")
        summary = tracker.summary()
        self.assertTrue(summary["finished"])
        self.assertEqual(summary["start_time_raw"], 10)
        self.assertGreater(summary["checkpoint_count"], 0)
        self.assertEqual(summary["data_source"], "human_passive_recording")
        self.assertEqual(summary["split"], "integration_test")
        self.assertIn("unsupported_action_frames", summary)

    def test_pause_state_4_before_finish_is_not_termination(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 81))
        tracker.update(row(30, 0, 28, 15, 4))
        self.assertFalse(tracker.finished)
        self.assertEqual(tracker.pause_frames, 1)

    def test_raw_keys_and_compatible_labels_are_distinguished(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 0, 0, 10, 81, keys=GBA_A))
        tracker.update(row(20, 0, 0, 20, 81, keys=GBA_A | (1 << 1)))
        summary = tracker.summary()
        self.assertEqual(summary["raw_key_counts"]["1"], 1)
        self.assertEqual(summary["raw_key_counts"][str(GBA_A | (1 << 1))], 1)
        self.assertEqual(summary["compatible_action_counts"]["1"], 1)
        self.assertEqual(summary["compatible_action_counts"]["None"], 1)
        self.assertEqual(summary["unsupported_action_frames"], 1)

    def test_pause_then_resume_same_race(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 81))
        self.assertEqual(tracker.phase, "recording")
        events = tracker.update(row(30, 0, 28, 15, 4))
        self.assertEqual(tracker.phase, "paused")
        self.assertEqual(events[-1]["type"], "pause")
        events = tracker.update(row(40, 0, 28, 15, 81))
        self.assertEqual(tracker.phase, "recording")
        self.assertEqual(events[-1]["type"], "resume")
        self.assertFalse(tracker.finished)
        self.assertEqual(len(tracker.pause_events), 1)
        self.assertEqual(len(tracker.resume_events), 1)

    def test_restart_detected_by_sentinel_and_timer_reset(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 81))
        events = tracker.update(row(30, 2005, 28, 0, 115))
        self.assertTrue(tracker.finished)
        self.assertEqual(tracker.termination_reason, "race_restarted")
        self.assertEqual(events[-1]["type"], "race_restarted")

    def test_restart_not_triggered_by_single_checkpoint_backshift(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 81))
        tracker.update(row(30, 0, 0, 20, 81))
        self.assertFalse(tracker.finished)

    def test_ambiguous_exit_uses_neutral_label(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 81))
        tracker.update(row(30, 0, 28, 12, 117))
        self.assertTrue(tracker.finished)
        self.assertEqual(tracker.termination_reason, "race_ended_unspecified")

    def test_lap3_unsettled_is_neutral_and_no_ghost_laps(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 81))
        tracker.update(row(500, 3, 28, 500, 113))  # lap3 crossing
        events = tracker.update(row(510, 2, 0, 510, 113))  # settling lap wobble
        self.assertEqual([e["type"] for e in events], [])
        # lap2 -> lap3 is now recorded as the final flying/standing lap, but the
        # settling wobble must not create an extra ghost lap.
        self.assertEqual(len(tracker.laps), 1)
        tracker.update(row(520, 2, 0, 520, 117))  # settlement state
        self.assertEqual(tracker.termination_reason, "race_finished_unsettled")

    def test_waiting_frames_do_not_start_race(self):
        probe = PassiveRaceTracker("race_001")
        for frame in range(20):
            probe.update(row(frame, 2005, 28, 0, 4))
        self.assertFalse(probe.started)
        self.assertEqual(probe.phase, "waiting")


class SessionControlTests(unittest.TestCase):
    def make_recorder(self, root: Path) -> PassiveRecorder:
        return PassiveRecorder(
            collection_id="session_control_test", output_root=root,
            session_id="session_test", listen_stdin=False,
        )

    def test_end_session_requests_clean_stop_and_summary_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            recorder = self.make_recorder(Path(directory))
            recorder.start_session()
            self.assertTrue(recorder.session_active)
            recorder.end_session("stdin_end")
            self.assertTrue(recorder.stop_requested)
            self.assertEqual(recorder.stop_reason, "stdin_end")
            recorder.stop()
            summary = recorder.session_dir / "session_summary.json"
            first = summary.read_bytes()
            recorder.stop()
            self.assertEqual(summary.read_bytes(), first)
            payload = json.loads(first)
            self.assertEqual(payload["session_state"], "ended")
            self.assertEqual(payload["stopped_by"], "stdin_end")
            self.assertFalse(payload["interrupted"])
            self.assertIn("decision_analysis", payload)

    def test_sigint_sets_stop_request_without_error_status(self):
        with tempfile.TemporaryDirectory() as directory:
            recorder = self.make_recorder(Path(directory))
            recorder._handle_sigint(signal.SIGINT, None)
            self.assertEqual(recorder.stop_reason, "sigint")
            self.assertTrue(recorder.interrupted)
            recorder.stop()
            payload = json.loads((recorder.session_dir / "session_summary.json").read_text())
            self.assertEqual(payload["stopped_by"], "sigint")

    def test_run_finishes_when_sigint_arrives_before_start_completes(self):
        with tempfile.TemporaryDirectory() as directory:
            recorder = self.make_recorder(Path(directory))

            def interrupted_start():
                recorder._handle_sigint(signal.SIGINT, None)
                return False

            recorder.start = interrupted_start
            recorder.run()
            payload = json.loads((recorder.session_dir / "session_summary.json").read_text())
            self.assertEqual(payload["stopped_by"], "sigint")
            self.assertEqual(payload["race_count"], 0)
            self.assertFalse(recorder.session_active)

    def test_run_stops_poll_loop_on_end_session(self):
        with tempfile.TemporaryDirectory() as directory:
            recorder = self.make_recorder(Path(directory))
            calls = []

            def ending_poll():
                calls.append(1)
                recorder.end_session("sigint")

            recorder.start = lambda: True
            recorder.poll = ending_poll
            recorder.run(poll_interval=0.001)
            self.assertEqual(len(calls), 1)
            payload = json.loads((recorder.session_dir / "session_summary.json").read_text())
            self.assertEqual(payload["stopped_by"], "sigint")

    def test_active_race_is_archived_when_session_ends(self):
        with tempfile.TemporaryDirectory() as directory:
            recorder = self.make_recorder(Path(directory))
            tracker = recorder._new_race()
            tracker.update(row(10, 2005, 28, 0, 115))
            tracker.update(row(20, 0, 0, 10, 115, keys=GBA_A))
            recorder.end_session("stdin_end")
            recorder.stop()
            summary = json.loads(
                (recorder.session_dir / "race_001" / "summary.json").read_text()
            )
            self.assertEqual(summary["termination_reason"], "session_ended")
            self.assertFalse(summary["finished"])
            self.assertIn(
                "session_ended", [event["type"] for event in summary["events"]]
            )


class CheckpointCalibrationTests(unittest.TestCase):
    def test_stale_track_field_is_recalibrated_from_observed_cp(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115, track="23"))  # 0x23 = 35, stale
        tracker.update(row(20, 0, 0, 10, 115, track="23"))
        frame = 30
        for cp in (4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48):
            tracker.update(row(frame, 0, cp, 10 + frame, 115, track="23"))
            frame += 10
        # The decisive evidence is the wrap at the lap boundary, not one high cp.
        tracker.update(row(frame, 0, 0, 10 + frame, 115, track="23"))
        self.assertEqual(tracker.checkpoint_span, 49)
        self.assertEqual(tracker.span_source, "observed_wrap_override")
        self.assertEqual(tracker.last_cp, 0)
        self.assertEqual(tracker.checkpoints[-1]["forward_delta"], 1)
        self.assertEqual(tracker.checkpoints[-2]["forward_delta"], 4)
        self.assertTrue(tracker.span_conflicts)
        summary = tracker.summary()
        self.assertEqual(summary["checkpoint_span"], 49)
        self.assertEqual(summary["track_id_from_memory"], 35)

    def test_checkpoint_wrap_uses_one_step_for_span_49(self):
        tracker = PassiveRaceTracker("race_001", checkpoint_span=49,
                                     span_source="explicit_override")
        tracker.update(row(10, 2005, 48, 0, 115))
        tracker.update(row(20, 0, 0, 10, 115))
        tracker.update(row(30, 0, 48, 20, 115))
        tracker.update(row(40, 1, 0, 30, 115))
        tracker.update(row(50, 1, 4, 40, 115))
        self.assertEqual(
            [event["forward_delta"] for event in tracker.checkpoints], [1, 4]
        )

    def test_explicit_span_is_never_overridden(self):
        tracker = PassiveRaceTracker("race_001", checkpoint_span=29,
                                     span_source="explicit_override")
        tracker.update(row(10, 2005, 48, 0, 115, track="23"))
        tracker.update(row(20, 0, 48, 10, 115, track="23"))
        tracker.update(row(30, 0, 48, 20, 115, track="23"))
        self.assertEqual(tracker.checkpoint_span, 29)
        self.assertEqual(tracker.span_conflicts, [])

    def test_lap3_crossing_records_final_lap_with_kind(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 115))
        tracker.update(row(100, 1, 28, 200, 115))
        tracker.update(row(200, 2, 28, 500, 115))
        tracker.update(row(300, 3, 28, 900, 113))
        self.assertEqual(
            [(lap["lap_index"], lap["kind"], lap["lap_time_raw"]) for lap in tracker.laps],
            [(0, "standing", 190), (1, "flying", 300), (2, "flying", 400)],
        )

    def test_settlement_waits_through_transition_states(self):
        tracker = PassiveRaceTracker("race_001")
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 115))
        tracker.update(row(100, 3, 28, 500, 113))
        tracker.update(row(200, 3, 28, 600, 150))
        self.assertFalse(tracker.finished)
        events = tracker.update(row(700, 3, 28, 700, 4, place=0))
        self.assertEqual(events[-1]["type"], "official_finish_candidate")
        self.assertEqual(events[-1]["place_raw"], 0)
        self.assertEqual(events[-1]["place_display"], 1)
        self.assertEqual(tracker.termination_reason, "official_finish_candidate")

    def test_settlement_timeout_stays_unsettled(self):
        tracker = PassiveRaceTracker("race_001", settle_frame_limit=100)
        tracker.update(row(10, 2005, 28, 0, 115))
        tracker.update(row(20, 0, 28, 10, 115))
        tracker.update(row(100, 3, 28, 500, 113))
        tracker.update(row(199, 3, 28, 600, 150))
        self.assertFalse(tracker.finished)
        tracker.update(row(210, 3, 28, 700, 150))
        self.assertEqual(tracker.termination_reason, "race_finished_unsettled")

    def test_decision_samples_distinguish_anchor_and_strict_windows(self):
        keys = [1, 1, 1, 1, 1, 17, 17, 17, 1, 1]
        rows = [{"frame": frame, "keys": mask} for frame, mask in enumerate(keys)]
        samples = decision_samples(rows)
        self.assertEqual([sample["frame"] for sample in samples], [0, 4, 8])
        stats = decision_stats(samples)
        self.assertEqual(stats["sample_count"], 3)
        self.assertEqual(stats["stable_windows"], 1)
        self.assertEqual(stats["mixed_windows"], 1)
        self.assertEqual(stats["incomplete_windows"], 1)
        self.assertEqual(stats["anchor_compatible_counts"]["1"], 3)
        self.assertEqual(stats["strict_compatible_counts"]["1"], 1)
        self.assertIsNone(samples[1]["strict_action"])

    def test_analyze_session_does_not_modify_raw_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            session = root / "formal_output" / "collection" / "session_test"
            race = session / "race_001"
            race.mkdir(parents=True)
            raw_rows = []
            for frame in range(20):
                telemetry = {
                    "lap": "00008310", "cp": "00", "time": "0000",
                    "race_state": "51", "place": "00000000",
                    "isGoingBackwards": "00", "speed": "0000",
                    "terrainType": "0200", "track": "17",  # Reference 23
                }
                raw_rows.append({"frame": frame, "keys": 1, "telemetry": telemetry})
            (session / "frames.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in raw_rows), encoding="utf-8"
            )
            (race / "summary.json").write_text(
                json.dumps({"frame_start": 0, "frame_end": 19, "lap_events": []}),
                encoding="utf-8",
            )
            (session / "session_summary.json").write_text(
                json.dumps({"collection_id": "collection"}), encoding="utf-8"
            )
            before = {
                str(path.relative_to(session)): sha256_file(path)
                for path in session.rglob("*") if path.is_file()
            }
            result = analyze_session(session, output_root=root / "analysis")
            self.assertEqual(result["payload"]["checkpoint_span"], 49)
            self.assertTrue(result["payload"]["raw_files_unchanged"])
            after = {
                str(path.relative_to(session)): sha256_file(path)
                for path in session.rglob("*") if path.is_file()
            }
            self.assertEqual(before, after)


class PassiveRecorderSocketShutdownTests(unittest.TestCase):
    def test_end_session_over_socket_stops_bridge_and_writes_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as finder:
                finder.bind(("127.0.0.1", 0))
                port = int(finder.getsockname()[1])
            recorder = PassiveRecorder(
                collection_id="socket_shutdown_test", output_root=Path(directory),
                session_id="socket_session", port=port, listen_stdin=False,
            )
            stop_events: list[int] = []

            def fake_lua() -> None:
                client = None
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    try:
                        client = socket.create_connection(("127.0.0.1", port), timeout=0.5)
                        break
                    except OSError:
                        time.sleep(0.02)
                if client is None:
                    return
                client.settimeout(2.0)
                buffer = b""
                frame = 1000
                while True:
                    if b"\n" not in buffer:
                        try:
                            chunk = client.recv(8192)
                        except socket.timeout:
                            continue
                        if not chunk:
                            break
                        buffer += chunk
                        continue
                    line, buffer = buffer.split(b"\n", 1)
                    parts = line.decode("ascii", errors="replace").split()
                    if not parts:
                        continue
                    request = next((p for p in parts[1:] if p.isdigit()), parts[-1])
                    command = parts[0]
                    if command == "HELLO":
                        client.sendall(
                            f"MKSC_ACK {request} HELLO 1 {recorder.session_token}\n".encode()
                        )
                    elif command == "READ":
                        raw = "\t".join(
                            "00" * int(dtype[-1])
                            for _address, dtype in rl_config.MEMORY_FIELDS.values()
                        )
                        packet = (
                            f"MKSC1\t{rl_observation.schema_id(rl_config.MEMORY_FIELDS)}\t"
                            f"{request}\t1\t{frame}\tTEST\t0\t{raw}\n"
                        )
                        client.sendall(packet.encode())
                        frame += 4
                    elif command.startswith("PASSIVE_START"):
                        client.sendall(f"MKSC_ACK {request} PASSIVE_START 1\n".encode())
                    elif command == "PASSIVE_STOP":
                        stop_events.append(frame)
                        client.sendall(f"MKSC_ACK {request} PASSIVE_STOP 1\n".encode())
                        break
                client.close()

            bridge = threading.Thread(target=fake_lua, daemon=True)
            bridge.start()

            def end_later() -> None:
                time.sleep(0.4)
                recorder.end_session("stdin_end")

            ender = threading.Thread(target=end_later, daemon=True)
            ender.start()
            with mock.patch("src.passive_recorder.platform.system", return_value="Linux"):
                recorder.run(poll_interval=0.01)
            bridge.join(timeout=3.0)
            ender.join(timeout=3.0)

            self.assertTrue(stop_events, "PASSIVE_STOP was not received by the bridge")
            payload = json.loads((recorder.session_dir / "session_summary.json").read_text())
            self.assertEqual(payload["session_state"], "ended")
            self.assertEqual(payload["stopped_by"], "stdin_end")


if __name__ == "__main__":
    unittest.main()
