"""Archive integrity and synthetic deterministic input replay."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from test_lap_recorder import HAS_LUA, MOCK_LUA, MANUAL_LUA, run_lap
from Project2.prediction.src import lap_recorder as lap, lap_replay as replay, recording_archive as archive


def build_archive(output, **flags):
    manifest, rows = run_lap(output, **flags)
    trace = lap.LapTrace(output, manifest)
    (output / "raw_stream.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    with (output / "trace.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(trace.consume(row)) + "\n")
    lap.common.write_json(output / "lap_report.json", trace.report())
    lap.common.write_json(output / "anchors_all.json", dict(anchors=trace.anchors))
    archive.seal_archive(output)
    return trace


def simulate_replay(script, source, **flags):
    from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.globals().save_image = lambda path, value: Image.new("RGB", (240, 160), (value, value, value)).save(path)
    lua.execute(MOCK_LUA + "\noriginal_load = emu.loadStateFile\n" + MANUAL_LUA)
    lua.execute('''
        function emu:setKeys(mask) self.keys = mask end
        emu.loadStateFile = original_load
        function replay_advance()
            emu.frame = emu.frame + 1
            dispatch('keysRead')
            if multiple_reads or extra_reads then dispatch('keysRead') end
            dispatch('frame')
        end
    ''')
    for path in (source / "states").glob("*.state"):
        frame = int(path.read_text().split()[-1])
        lua.globals().emu.saved[str(path.resolve()).replace("\\", "/")] = lua.table_from(dict(frame=frame, accum=0, keys=0))
    for key, value in flags.items():
        lua.globals()[key] = value
    lua.execute(script.read_text(encoding="utf-8"))
    for i in range(3000):
        lua.globals().replay_advance()
        if flags.get("reset") and i == 10:
            lua.globals().dispatch("reset")
        if lua.globals().MKSC_replay.sock is None:
            break
    else:
        raise AssertionError("Replay failed to stop")
    return [json.loads(line) for line in lua.globals().wire.splitlines()]


def receive_replay(output, snapshots, rows):
    wire = ("\n".join(json.dumps(row) for row in rows) + "\n").encode()

    class Connection:
        def __init__(self): self.pending = wire
        def __enter__(self): return self
        def __exit__(self, *_): pass
        def settimeout(self, _): pass
        def bind(self, _): pass
        def listen(self, _): pass
        def accept(self): return Connection(), ("127.0.0.1", 1)
        def recv(self, _):
            chunk, self.pending = self.pending[:377], self.pending[377:]
            return chunk

    with patch.object(replay.socket, "socket", return_value=Connection()), patch("builtins.print"):
        return replay.replay(output, snapshots)


@unittest.skipUnless(HAS_LUA, "optional lupa runtime unavailable")
class ReplayTests(unittest.TestCase):
    def test_full_lap_replay_matches_all_frames_including_endpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / "source", Path(temp) / "replay"
            build_archive(source)
            snapshots = replay.prepare_replay(source, output)
            rows = simulate_replay(output / "replay_lap.lua", source)
            report = receive_replay(output, snapshots, rows)
            self.assertTrue(report["replay_verified"])
            self.assertEqual(report["compared_frames"], 605)
            self.assertEqual(snapshots[-1]["frame"], 739)

    def test_multiple_reads_and_delayed_socket_preserve_original_sequence(self):
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / "source", Path(temp) / "replay"
            build_archive(source, multiple_reads=True)
            snapshots = replay.prepare_replay(source, output, frames=60)
            rows = simulate_replay(output / "replay_lap.lua", source, multiple_reads=True, slow_socket=True)
            self.assertTrue(receive_replay(output, snapshots, rows)["replay_verified"])
            self.assertTrue(all(len(row["reads"]) == 2 for row in snapshots[1:]))

    def test_tampered_pixels_telemetry_or_inputs_fail_comparison(self):
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / "source", Path(temp) / "replay"
            build_archive(source)
            snapshots = replay.prepare_replay(source, output, frames=10)
            rows = simulate_replay(output / "replay_lap.lua", source)
            Image.new("RGB", (240, 160), "red").save(output / rows[3]["image_path"])
            rows[4]["raw"]["speed"] = "ffff"
            rows[5]["reads"][0]["mask"] = 999
            report = receive_replay(output, snapshots, rows)
            self.assertFalse(report["replay_verified"])
            self.assertEqual(report["mismatched_frames"], 3)

    def test_reset_extra_reads_and_incomplete_stream_never_verified(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source"
            build_archive(source)
            for i, flags in enumerate((dict(reset=True), dict(extra_reads=True), dict(load_failure=True))):
                output = Path(temp) / f"replay{i}"
                snapshots = replay.prepare_replay(source, output, frames=60)
                rows = simulate_replay(output / "replay_lap.lua", source, **flags)
                self.assertEqual(rows[-1]["type"], "error")
                self.assertFalse(receive_replay(output, snapshots, rows)["replay_verified"])
            output = Path(temp) / "truncated"
            snapshots = replay.prepare_replay(source, output, frames=60)
            rows = simulate_replay(output / "replay_lap.lua", source)
            self.assertFalse(receive_replay(output, snapshots, rows[:-3])["replay_verified"])

    def test_archive_can_move_then_sample_and_replay_from_later_checkpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source"
            build_archive(source)
            moved = Path(temp) / "moved"
            shutil.copytree(source, moved)
            self.assertTrue(archive.verify_archive(moved)["passed"])
            selection = lap.sample_recording(moved, count=4)
            payload = json.loads(selection.read_text())
            self.assertTrue(all(not Path(row["state_path"]).is_absolute() for row in payload["anchors"]))
            output = Path(temp) / "replay"
            snapshots = replay.prepare_replay(moved, output, anchor_id="race1_a00005", frames=60)
            rows = simulate_replay(output / "replay_lap.lua", moved)
            self.assertTrue(receive_replay(output, snapshots, rows)["replay_verified"])

    def test_deleted_frame_and_changed_state_block_archive_use(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source"
            build_archive(source)
            image = next((source / "frames").glob("*.png"))
            original = image.read_bytes()
            image.unlink()
            self.assertFalse(archive.verify_archive(source)["passed"])
            with self.assertRaisesRegex(ValueError, "integrity"):
                replay.prepare_replay(source, Path(temp) / "replay")
            image.write_bytes(original)
            next((source / "states").glob("*.state")).write_bytes(b"changed")
            self.assertFalse(archive.verify_archive(source)["passed"])


if __name__ == "__main__":
    unittest.main()
