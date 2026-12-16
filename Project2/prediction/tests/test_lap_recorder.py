"""Manual-lap behavior and selection tests. Lua tests are synthetic, not live laps."""

import copy
import importlib.util
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tmp" / "branch_probe_test_deps"))
from Project2.prediction.src import lap_recorder as lap
from Project2.prediction.src.future_dataset import load_anchors
from test_branch_probe import MOCK_LUA

HAS_LUA = importlib.util.find_spec("lupa") is not None


MANUAL_LUA = r'''
function emu:getGameCode() return 'AGB-AMKE' end
function emu:checksum(_) return string.char(18, 52, 86, 120) end
function emu:getGameTitle() return 'MARIO KART' end
function emu:romSize() return 8388608 end
function emu:frequency() return 16777216 end
function emu:frameCycles() return 280896 end
function emu:screenshot(path) save_image(path, self.frame % 256) end
function emu:setKeys(_) error('manual_input_was_overwritten') end
function emu:loadStateFile(_) error('manual_game_was_restored') end
function emu:read8(address)
    if address >= 0x03002E20 and address <= 0x03002E23 then
        local scene = (wrong_scene or (leave_scene and self.frame > 200)) and 0 or 0x0805167D
        return math.floor(scene / 256 ^ (address - 0x03002E20)) % 256
    end
    local f = self.frame
    local lap, cp = 0, 28
    if f >= 131 and not no_crossing then lap = 1 end
    if f >= 135 and not no_crossing then cp = math.min(28, math.floor((f - 135) * 29 / 600)) end
    if f >= 735 and not no_crossing then lap = 2 end
    if f >= 739 and not no_crossing then cp = 0 end
    if stepped_checkpoints then cp = math.floor(cp / 4) * 4 end
    if countdown then
        lap = lap - 1
        if f < 135 then lap, cp = 2005, 0 end
    end
    if address == 0x0700000D then return varying_oam and (self.frame % 256) or 113 end
    if address == 0x02004B66 then return wrong_track and 11 or 35 end
    if address == 0x03003621 then return wrong_track and 5 or 4 end
    if address == 0x030023CC then return cp end
    if address == 0x03003C5D then return math.floor(lap / 100) % 10 end
    if address == 0x03003C5E then return math.floor(lap / 1000) % 10 end
    if address == 0x03003C5F then return lap == 2005 and 127 or 128 + lap end
    if address == 0x03003C60 then return math.floor(lap / 10) % 10 end
    if address == 0x03003C56 then return 10 end
    return 0
end
function manual_advance()
    emu.frame = emu.frame + 1
    emu.keys = emu.frame % 3 == 0 and 33 or 1
    if not missing_reads then
        dispatch('keysRead')
        if multiple_reads then emu.keys = 17; dispatch('keysRead') end
    end
    dispatch('frame')
end
'''


def run_lap(output, automatic=False, **flags):
    from lupa import LuaRuntime
    manifest = lap.prepare_recording(output, "race1", max_frames=1200,
                                     control_source={"kind": "frozen_v8"} if automatic else None)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.globals().save_state = lambda path, frame: Path(path).write_text(f"MOCK STATE {frame}")
    lua.globals().save_image = lambda path, value: Image.new("RGB", (240, 160), (value, value, value)).save(path)
    lua.execute(MOCK_LUA + MANUAL_LUA)
    if automatic:
        lua.execute("MKSC_reader = {stop = function() error('active_driver_stopped') end}; "
                    "callbacks:add('keysRead', function() emu.keys = 17 end)")
    for key, value in flags.items():
        lua.globals()[key] = value
    lua.execute((output / "record_lap.lua").read_text(encoding="utf-8"))
    for i in range(2000):
        lua.globals().manual_advance()
        if flags.get("reset") and i == 200:
            lua.globals().dispatch("reset")
        if lua.globals().MKSC_lap.sock is None:
            break
    else:
        raise AssertionError("Lap recorder failed to stop")
    rows = [json.loads(line) for line in lua.globals().wire.splitlines()]
    return manifest, rows


def consume(output, manifest, rows):
    trace = lap.LapTrace(output, manifest)
    for row in rows:
        trace.consume(row)
    return trace


class SelectionTests(unittest.TestCase):
    def test_random_selection_is_reproducible_spaced_and_preserves_race(self):
        rows = [dict(source_frame=i * 30, parent_race_id="race1") for i in range(100)]
        result = lap.choose_spaced(rows, 10, 2026, 120)
        self.assertEqual(result, lap.choose_spaced(list(reversed(rows)), 10, 2026, 120))
        self.assertNotEqual(result, lap.choose_spaced(rows, 10, 2027, 120))
        self.assertEqual(len(result), 10)
        self.assertTrue(all(b["source_frame"] - a["source_frame"] >= 120 for a, b in zip(result, result[1:])))
        self.assertEqual({row["parent_race_id"] for row in result}, {"race1"})

    def test_feasibility_matches_exhaustive_small_sets(self):
        rows = [dict(source_frame=f) for f in (0, 3, 7, 8, 15, 16)]
        for count in range(1, 7):
            for gap in (1, 4, 8, 20):
                valid = [subset for subset in itertools.combinations(rows, count)
                         if all(b["source_frame"] - a["source_frame"] >= gap for a, b in zip(subset, subset[1:]))]
                if valid:
                    self.assertIn(tuple(lap.choose_spaced(rows, count, 2026, gap)), valid)
                else:
                    with self.assertRaises(ValueError):
                        lap.choose_spaced(rows, count, 2026, gap)


@unittest.skipUnless(HAS_LUA, "optional lupa runtime unavailable")
class ManualLapTests(unittest.TestCase):
    def test_oam_changes_do_not_abort_active_scene(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'lap'
            manifest, rows = run_lap(output, varying_oam=True)
            self.assertTrue(consume(output, manifest, rows).report()['complete_lap'])

    def test_real_scene_exit_is_rejected_with_error_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'lap'
            manifest, rows = run_lap(output, leave_scene=True)
            self.assertEqual(rows[-1]['type'], 'error')
            self.assertIn('left_active_race', rows[-1]['reason'])
            self.assertEqual(rows[-1]['snapshot']['raw']['scene_main'], '00000000')
            with self.assertRaisesRegex(ValueError, 'left_active_race'):
                consume(output, manifest, rows)

    def test_declared_autodriver_observed_after_injection(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "lap"
            manifest, rows = run_lap(output, automatic=True)
            self.assertEqual(manifest['control_source']['kind'], 'frozen_v8')
            self.assertTrue(consume(output, manifest, rows).report()['complete_lap'])
            frames = [row for row in rows if row['type'] == 'frame']
            self.assertEqual({read['mask'] for row in frames for read in row['reads']}, {17})

    def test_real_peach_checkpoint_stride_is_complete(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "lap"
            manifest, rows = run_lap(output, stepped_checkpoints=True)
            report = consume(output, manifest, rows).report()
            self.assertTrue(report["complete_lap"])
            self.assertEqual(report["checkpoints"], [0, 4, 8, 12, 16, 20, 24, 28])
            self.assertEqual(len(report["checkpoint_coverage"]["matched_frames"]), 8)

    def test_missing_or_wrongly_ordered_milestones_still_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "lap"
            manifest, rows = run_lap(output, stepped_checkpoints=True)
            for mapping in ({12: 8}, {4: 8, 8: 4}):
                changed = copy.deepcopy(rows)
                for row in changed:
                    if row["type"] == "frame":
                        cp = int(row["raw"]["cp"], 16)
                        row["raw"]["cp"] = f"{mapping.get(cp, cp):02x}"
                report = consume(output, manifest, changed).report()
                self.assertFalse(report["complete_lap"])
                self.assertIn("insufficient_checkpoint_coverage", report["reasons"])

    def test_full_lap_waits_for_checkpoint_wrap_and_never_injects_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "lap"
            manifest, rows = run_lap(output)
            trace = consume(output, manifest, rows)
            self.assertTrue(trace.report()["complete_lap"])
            self.assertEqual((trace.start["frame"], trace.end["frame"]), (135, 739))
            self.assertEqual(trace.frames, 604)
            self.assertEqual(len(trace.anchors), 21)
            self.assertEqual(trace.report()["saved_images"], 605)
            self.assertEqual(len(list((output / "frames").glob("*.png"))), 605)
            self.assertTrue((output / "states/end.state").is_file())
            frames = [row for row in rows if row["type"] == "frame"]
            self.assertEqual({read["mask"] for row in frames for read in row["reads"]}, {1, 33})
            self.assertEqual(list(trace.start["telemetry"][key] for key in ("lap", "cp")), [1, 0])

    def test_countdown_records_first_lap(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "lap"
            manifest, rows = run_lap(output, countdown=True)
            trace = consume(output, manifest, rows)
            self.assertTrue(trace.report()["complete_lap"])
            self.assertEqual(trace.start["telemetry"]["lap"], 0)

    def test_slow_receiver_does_not_change_recorded_frames_or_states(self):
        with tempfile.TemporaryDirectory() as temp:
            first, second = Path(temp) / "fast", Path(temp) / "slow"
            _, fast = run_lap(first)
            _, slow = run_lap(second, slow_socket=True)
            self.assertEqual(fast, slow)
            for path in (first / "states").iterdir():
                self.assertEqual(path.read_bytes(), (second / "states" / path.name).read_bytes())

    def test_partial_lap_reset_and_save_failure_are_not_complete(self):
        for flags, reason in ((dict(no_crossing=True), "recording_frame_limit"),
                              (dict(reset=True), "external_reset"),
                              (dict(save_failure=True), "save_failed")):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / "lap"
                manifest, rows = run_lap(output, **flags)
                self.assertEqual(rows[-1]["type"], "error")
                self.assertIn(reason, rows[-1]["reason"])
                trace = consume(output, manifest, rows[:-1])
                self.assertFalse(trace.report(reason)["complete_lap"])

    def test_missing_input_and_frame_gaps_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "lap"
            manifest, rows = run_lap(output, missing_reads=True)
            trace = consume(output, manifest, rows)
            self.assertIn("missing_input_reads", trace.report()["reasons"])
            changed = copy.deepcopy(rows)
            changed[next(i for i, row in enumerate(changed) if row["type"] == "frame")]["frame"] += 1
            with self.assertRaisesRegex(ValueError, "Nonconsecutive"):
                consume(output, manifest, changed)

    def test_record_sample_and_existing_collector_integration(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "lap"
            manifest, rows = run_lap(output)
            wire = ("\n".join(json.dumps(row) for row in rows) + "\n").encode()

            class Connection:
                def __init__(self):
                    self.pending = wire
                def __enter__(self): return self
                def __exit__(self, *_): pass
                def settimeout(self, _): pass
                def bind(self, _): pass
                def listen(self, _): pass
                def accept(self): return Connection(), ("127.0.0.1", 1)
                def recv(self, _):
                    chunk, self.pending = self.pending[:377], self.pending[377:]
                    return chunk

            with patch.object(lap.socket, "socket", return_value=Connection()), patch("builtins.print"):
                report = lap.record(manifest, output)
            self.assertTrue(report["complete_lap"])
            self.assertTrue((output / "trace.jsonl").is_file())
            self.assertTrue((output / "lap_preview.gif").is_file())
            self.assertIn('"frame": 739', (output / "viewer.html").read_text(encoding="utf-8"))
            path = lap.sample_recording(output, count=4)
            anchors, splits = load_anchors(path, 4, 2026)
            self.assertEqual(len(anchors), 4)
            self.assertEqual(splits, {"race1": "train"})
            self.assertTrue((path.parent / "selected_anchors.png").is_file())
            with self.assertRaisesRegex(ValueError, "already exists"):
                lap.sample_recording(output, count=4)
            Path(anchors[0]["state_path"]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                lap.sample_recording(output, output / "another_selection", count=4)


if __name__ == "__main__":
    unittest.main()
