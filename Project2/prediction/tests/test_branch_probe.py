"""Offline contract checks; synthetic mGBA is not a live emulator validation.

Run: python -m unittest discover -s Project2/prediction/tests -p test_branch_probe.py -v
Lua behavior tests use optional lupa (also searched in tmp/branch_probe_test_deps).
"""

import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tmp" / "branch_probe_test_deps"))
from Project2.prediction.src import branch_probe as probe, future_dataset as dataset

HAS_LUA = importlib.util.find_spec("lupa") is not None


def snapshot(frame, generation=1):
    raw = {name: "00" * int(dtype[-1]) for name, (_, dtype)
           in probe.common.rl_config.MEMORY_FIELDS.items()}
    raw["race_state"] = "71"
    raw["track"] = "23"
    return probe.decode_snapshot(dict(frame=frame, generation=generation,
                                      game_code="AMKE", keys=1, raw=raw))


def example_pair():
    updates = [snapshot(frame) for frame in range(102, 162)]
    for update in updates:
        update["reads"] = [dict(frame=update["frame"] - 1, mask=1)]
    return dict(branch_id="accelerate", anchor_id="a1", requested_mask=1, horizon=60,
                anchor_frame=101, start=snapshot(101),
                target=snapshot(161), updates=updates)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.pair = example_pair()
        self.images = [np.zeros((160, 240), dtype=np.uint8) for _ in range(2)]

    def test_complete_pair_and_no_invented_coordinates(self):
        self.assertEqual(probe.validate_pair(self.pair, self.images), [])
        self.assertIsNone(self.pair["start"]["position"]["world_xy"])
        self.assertIsNone(self.pair["start"]["velocity"]["world_vxy"])

    def test_signed_speed(self):
        state = snapshot(100)
        state["raw"]["speed"] = "10ff"  # signed int16: -240
        self.assertEqual(probe.decode_snapshot(state)["velocity"]["signed_speed_raw"], -240)

    def test_reject_wrong_endpoint(self):
        for delta in (59, 61):
            with self.subTest(delta=delta):
                pair = copy.deepcopy(self.pair)
                pair["target"]["frame"] = pair["start"]["frame"] + delta
                self.assertIn("wrong_frame_delta", probe.validate_pair(pair, self.images))

    def test_reject_midway_input_change_missing_reads_and_reset(self):
        variants = (("mask", "effective_mask_mismatch"),
                    ("missing", "missing_input_read"), ("reset", "generation_changed"))
        for kind, reason in variants:
            with self.subTest(kind=kind):
                pair = copy.deepcopy(self.pair)
                if kind == "mask":
                    pair["updates"][20]["reads"][0]["mask"] = 33
                elif kind == "missing":
                    pair["updates"][20]["reads"] = []
                else:
                    pair["updates"][20]["generation"] = 2
                self.assertIn(reason, probe.validate_pair(pair, self.images))

    def test_reject_transient_finish(self):
        self.pair["updates"][20]["telemetry"]["lap"] = 3
        self.assertIn("prestart_or_finished", probe.validate_pair(self.pair, self.images))

    def test_reject_different_start_and_repeat(self):
        records = {name: copy.deepcopy(self.pair) for name, _ in probe.BRANCHES}
        images = {name: [image.copy() for image in self.images] for name, _ in probe.BRANCHES}
        self.assertTrue(all(probe.evaluate_repeats(records, images).values()))
        images["left"][0][0, 0] = 1
        images["accelerate_repeat"][1][0, 0] = 1
        result = probe.evaluate_repeats(records, images)
        self.assertFalse(result["same_start"])
        self.assertFalse(result["repeat_equal"])

    def test_fragmented_socket_result(self):
        class Connection:
            chunks = iter([b'{"type":', b'"pair"}\n{"type":"done"}\n'])

            def recv(self, _):
                return next(self.chunks, b"")

        self.assertEqual([row["type"] for row in probe.receive_json_lines(Connection())],
                         ["pair", "done"])


MOCK_LUA = r'''
callbacks = {items = {}, next_id = 0}
function callbacks:add(kind, fn)
    self.next_id = self.next_id + 1
    self.items[self.next_id] = {kind = kind, fn = fn}
    return self.next_id
end
function callbacks:remove(id) self.items[id] = nil end
function dispatch(kind)
    local selected = {}
    for _, item in pairs(callbacks.items) do
        if item.kind == kind then selected[#selected + 1] = item.fn end
    end
    for _, fn in ipairs(selected) do fn() end
end
console = {log = function() end, error = function() end}
emu = {frame = 99, keys = 0, accum = 0, saved = {}}
function emu:currentFrame() return self.frame end
function emu:getGameCode() return 'AMKE' end
function emu:loadStateFile(path)
    if load_failure then return false end
    local state = self.saved[path]
    if state then
        self.frame, self.accum, self.keys = state.frame, state.accum, state.keys
    else
        self.frame, self.accum, self.keys = 100, 7, 0
    end
    return true
end
function emu:saveStateFile(path)
    if save_failure then return false end
    self.saved[path] = {frame = self.frame, accum = self.accum, keys = self.keys}
    save_state(path, self.frame)
    return true
end
function emu:setKeys(mask) self.keys = mask end
function emu:getKeys()
    if bad_mask and self.keys ~= 0 then return 0 end
    return self.keys
end
function emu:read8(address)
    if address >= 0x03002E20 and address <= 0x03002E23 then
        return math.floor(0x0805167D / 256 ^ (address - 0x03002E20)) % 256
    end
    if address == 0x0700000D then return 113 end
    if address == 0x03003621 then return 4 end
    if address == 0x03003C5F then return 128 end
    if address == 0x02004B66 then return 35 end
    if address == 0x03003C56 then return self.accum % 256 end
    if address == 0x03003C57 then return math.floor(self.accum / 256) % 256 end
    return 0
end
function emu:screenshot(path)
    if screenshot_failure then error('mock_screenshot_failed') end
    save_image(path, self.accum % 256)
end
wire, send_calls = '', 0
local connection = {}
function connection:send(data, offset)
    send_calls = send_calls + 1
    if slow_socket and send_calls % 3 == 1 then return nil, 'again' end
    local last = #data
    if slow_socket then last = math.min(last, offset + 510) end
    wire = wire .. data:sub(offset, last)
    return last
end
function connection:close() end
socket = {ERRORS = {AGAIN = 'again'}, connect = function() return connection end}
function advance(read_count)
    for i = 1, read_count do dispatch('keysRead') end
    emu.accum = emu.accum + emu.keys
    emu.frame = emu.frame + 1
    dispatch('frame')
end
'''


def simulate_lua(script, *, read_count=1, slow=False, reset=False, **flags):
    from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.globals().save_image = lambda path, value: Image.new(
        "RGB", (240, 160), (value, value, value)).save(path)
    lua.globals().save_state = lambda path, frame: Path(path).write_text(f"MOCK STATE {frame}")
    lua.execute(MOCK_LUA)
    lua.globals().slow_socket = slow
    for key, value in flags.items():
        lua.globals()[key] = value
    lua.execute(script.read_text(encoding="utf-8"))
    for index in range(50000):
        if reset and index == 10:
            lua.globals().dispatch("reset")
        lua.globals().advance(read_count)
        if lua.globals().MKSC_probe.sock is None:
            break
    else:
        raise AssertionError("Lua probe did not complete")
    return [json.loads(line) for line in lua.globals().wire.splitlines()]


@unittest.skipUnless(HAS_LUA, "optional lupa runtime unavailable")
class LuaBehaviorTests(unittest.TestCase):
    def run_probe(self, *, read_count=1, slow=False, reset=False,
                  bad_mask=False, load_failure=False, save_failure=False, screenshot_failure=False):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            settings = dict(host="127.0.0.1", port=8767, horizon=60, anchors=[dict(
                id="a1", source_state=str(output / 'a "quoted" 状态.state'),
                boundary_state=str(output / "boundary.state"), image=str(output / "anchor.png"),
                branches=[dict(id=name, mask=mask, start_image=str(output / f"{name}_start.png"),
                               target_image=str(output / f"{name}_target.png")) for name, mask in probe.BRANCHES])])
            script = probe.generate_lua(settings, output)
            rows = simulate_lua(script, read_count=read_count, slow=slow, reset=reset,
                                bad_mask=bad_mask, load_failure=load_failure,
                                screenshot_failure=screenshot_failure, save_failure=save_failure)
            records, images = {}, {}
            for row in rows:
                if row["type"] != "pair":
                    continue
                name = row["branch_id"]
                row["start"] = probe.decode_snapshot(row["start"])
                row["target"] = probe.decode_snapshot(row["target"])
                row["updates"] = [probe.decode_snapshot(item) for item in row["updates"]]
                images[name] = probe.read_images(output, name)
                records[name] = row
            return rows, records, images

    def test_four_branches_and_reproducible_anchor(self):
        rows, records, images = self.run_probe()
        self.assertEqual(rows[-1]["type"], "done")
        self.assertEqual(list(records), [name for name, _ in probe.BRANCHES])
        for name, pair in records.items():
            self.assertEqual(probe.validate_pair(pair, images[name]), [])
        self.assertTrue(all(probe.evaluate_repeats(records, images).values()))
        self.assertFalse(np.array_equal(images["left"][1], images["right"][1]))

    def test_multiple_input_reads_do_not_shorten_horizon(self):
        _, records, images = self.run_probe(read_count=2)
        for name, pair in records.items():
            self.assertEqual(probe.validate_pair(pair, images[name]), [])
            self.assertEqual(sum(len(item["reads"]) for item in pair["updates"]), 120)
            self.assertEqual(pair["target"]["frame"] - pair["start"]["frame"], 60)

    def test_network_backpressure_does_not_change_captured_pairs(self):
        _, fast, fast_images = self.run_probe()
        _, slow, slow_images = self.run_probe(slow=True)
        self.assertEqual(fast, slow)
        for name in fast:
            self.assertTrue(np.array_equal(fast_images[name], slow_images[name]))

    def test_missing_or_conflicting_input_reads_rejected(self):
        for options, reason in ((dict(read_count=0), "missing_input_read"),
                                (dict(bad_mask=True), "effective_mask_mismatch")):
            _, records, images = self.run_probe(**options)
            for name, pair in records.items():
                self.assertIn(reason, probe.validate_pair(pair, images[name]))

    def test_reset_load_and_screenshot_failures(self):
        for options, reason in ((dict(reset=True), "external_reset"),
                                (dict(load_failure=True), "load_failed"),
                                (dict(save_failure=True), "save_failed"),
                                (dict(screenshot_failure=True), "mock_screenshot_failed")):
            with self.subTest(options=options):
                rows, records, _ = self.run_probe(**options)
                self.assertEqual(rows[-1]["type"], "error")
                self.assertIn(reason, rows[-1]["reason"])
                self.assertEqual(records, {})


class DatasetValidationTests(unittest.TestCase):
    def test_timeout_distinguishes_missing_connection_from_missing_frames(self):
        for connected in (False, True):
            with self.subTest(connected=connected), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / "run"
                anchors = [dict(anchor_id="a1", parent_race_id="r1", state_path="source.state",
                                state_sha256="synthetic", split="train", segment="synthetic")]
                manifest = dataset.prepare_collection(anchors, [1, 33, 17], 60, output,
                                                      2026, {"r1": "train"})

                class TimedOutSocket:
                    def __enter__(self):
                        return self

                    def __exit__(self, *_):
                        pass

                    def bind(self, _):
                        pass

                    def listen(self, _):
                        pass

                    def settimeout(self, _):
                        pass

                    def getsockname(self):
                        return "127.0.0.1", 8767

                    def accept(self):
                        if not connected:
                            raise TimeoutError("timed out")
                        return self, ("127.0.0.1", 12345)

                    def recv(self, _):
                        raise TimeoutError("timed out")

                with patch.object(dataset.socket, "socket", return_value=TimedOutSocket()), patch("builtins.print"):
                    report = dataset.collect_dataset(manifest, output)
                self.assertEqual(report["connection_established"], connected)
                self.assertEqual(report["failure_stage"], "wait_first_record" if connected else "wait_connection")
                self.assertIn("mGBA connected" if connected else "No mGBA connection", report["failure"])
                self.assertEqual(report["accepted"], 0)
                self.assertFalse(report["structural_checks_passed"])

    def test_group_splits_stable_and_explicit_conflicts_rejected(self):
        anchors = [dict(parent_race_id=f"race_{i // 3}") for i in range(30)]
        splits = dataset.split_races(anchors, 2026)
        self.assertEqual(splits, dataset.split_races(list(reversed(anchors)), 2026))
        self.assertEqual(set(splits.values()), {"train", "val", "test"})
        with self.assertRaises(ValueError):
            dataset.split_races([dict(parent_race_id="r", split="train"),
                                 dict(parent_race_id="r", split="test")], 1)

    def test_duplicate_state_hash_rejected_even_across_races(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("a.state", "b.state"):
                (root / name).write_bytes(b"same state")
            manifest = root / "anchors.json"
            manifest.write_text(json.dumps(dict(anchors=[dict(anchor_id=f"a{i}", parent_race_id=f"r{i}",
                                 state_path=name) for i, name in enumerate(("a.state", "b.state"))])))
            with self.assertRaisesRegex(ValueError, "Identical source"):
                dataset.load_anchors(manifest, 2, 2026)

    def test_action_encoding_and_contradictions(self):
        self.assertEqual([dataset.action_mask(text) for text in ("A", "A+Left", "A+Right")], [1, 33, 17])
        for text in ("A+Left+Right", "Start", "2048", "-1"):
            with self.assertRaises(ValueError):
                dataset.action_mask(text)

    def test_missing_images_and_malformed_records_rejected(self):
        self.assertIn("missing_image", probe.validate_pair(example_pair(), [None, None]))
        self.assertEqual(probe.validate_pair({}, []), ["malformed_pair"])


@unittest.skipUnless(HAS_LUA, "optional lupa runtime unavailable")
class EndToEndDatasetTests(unittest.TestCase):
    def test_receiver_persists_evidence_and_rejects_interrupted_session(self):
        for interrupted in (False, True):
            with self.subTest(interrupted=interrupted), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / "run"
                anchors = [dict(anchor_id="a1", parent_race_id="r1", state_path="source.state",
                                state_sha256="synthetic", split="train", segment="synthetic")]
                manifest = dataset.prepare_collection(anchors, [1, 33, 17], 60, output,
                                                      2026, {"r1": "train"})
                rows = simulate_lua(output / "branch_probe.lua")
                if interrupted:
                    rows[-1] = dict(type="error", reason="external_reset")
                wire = ("\n".join(json.dumps(row) for row in rows) + "\n").encode()

                class FakeConnection:
                    def __init__(self):
                        self.pending = wire

                    def __enter__(self):
                        return self

                    def __exit__(self, *args):
                        pass

                    def settimeout(self, value):
                        pass

                    def recv(self, size):
                        chunk, self.pending = self.pending[:377], self.pending[377:]
                        return chunk

                class FakeServer(FakeConnection):
                    def bind(self, address):
                        pass

                    def listen(self, backlog):
                        pass

                    def getsockname(self):
                        return "127.0.0.1", 8767

                    def accept(self):
                        return FakeConnection(), ("127.0.0.1", 1234)

                with patch.object(dataset.socket, "socket", return_value=FakeServer()), patch("builtins.print"):
                    report = dataset.collect_dataset(manifest, output)
                self.assertEqual(report["accepted"], 0 if interrupted else 4)
                self.assertEqual(len(list((output / "raw/a1").glob("*_raw.json"))), 4)
                self.assertEqual(report["structural_checks_passed"], not interrupted)

    def build_run(self, output, count=10, horizon=60, slow=False, mutate=None):
        anchors = [dict(anchor_id=f"a{i:02}", parent_race_id=f"race_{i // 3}",
                        state_path=str(output.parent / f"source_{i}.state"), state_sha256=f"synthetic_{i}",
                        segment="synthetic") for i in range(count)]
        splits = dataset.split_races(anchors, 2026)
        for anchor in anchors:
            anchor["split"] = splits[anchor["parent_race_id"]]
        manifest = dataset.prepare_collection(anchors, [1, 33, 17], horizon, output, 2026,
                                              splits, read_delay=0.5 if slow else 0)
        rows = simulate_lua(output / "branch_probe.lua", slow=slow)
        records = {(row["anchor_id"], row["branch_id"]): row for row in rows if row["type"] == "pair"}
        references = {row["anchor_id"]: row for row in rows if row["type"] == "anchor"}
        if mutate:
            mutate(output, records, references)
        report = dataset.finalize_dataset(output, manifest, records, references)
        return report, records

    def test_ten_anchors_schema_split_and_delayed_reads(self):
        with tempfile.TemporaryDirectory() as temp:
            fast, slow = Path(temp) / "fast", Path(temp) / "slow"
            report, _ = self.build_run(fast)
            self.assertTrue(report["structural_checks_passed"])
            self.assertEqual((report["accepted"], report["accepted_unique"]), (40, 30))
            self.assertFalse(report["training_ready"])
            self.assertEqual(len(list((fast / "figures").glob("*.png"))), 10)
            index = json.loads((fast / "index.json").read_text())
            self.assertEqual({row["split"] for row in index}, {"train", "val", "test"})
            for race in {row["parent_race_id"] for row in index}:
                self.assertEqual(len({row["split"] for row in index if row["parent_race_id"] == race}), 1)
            with Image.open(fast / "figures/a00.png") as figure:
                self.assertEqual(figure.size, (960, 220))
            needed = {"image_t", "image_target", "effective_mask", "frame_t", "frame_target", "held_updates",
                      "parent_race_id", "anchor_id", "branch_id", "generation", "segment", "split"}
            for path in fast.glob("samples/*/*/*.npz"):
                with np.load(path, allow_pickle=False) as sample:
                    self.assertTrue(needed.issubset(sample.files))
                    self.assertEqual(sample["image_t"].shape, (160, 240))
                    self.assertEqual(sample["image_t"].dtype, np.uint8)
                    self.assertEqual(int(sample["held_updates"]), 60)
                    self.assertEqual(int(sample["frame_target"] - sample["frame_t"]), 60)
            self.build_run(slow, slow=True)
            self.assertTrue(dataset.compare_runs(fast, slow)["delay_check_passed"])

    def test_configurable_horizon(self):
        with tempfile.TemporaryDirectory() as temp:
            report, _ = self.build_run(Path(temp) / "run", count=1, horizon=7)
            self.assertEqual(report["accepted"], 4)

    def test_invalid_pairs_never_written_to_samples(self):
        def remove_image(output, records, references):
            (output / "raw/a00/mask_33_target.png").unlink()

        def reset_midway(output, records, references):
            records[("a00", "mask_33")]["updates"][10]["generation"] += 1

        def corrupt_repeat(output, records, references):
            Image.new("RGB", (240, 160), "red").save(output / "raw/a00/mask_1_repeat_target.png")

        def corrupt_start(output, records, references):
            Image.new("RGB", (240, 160), "red").save(output / "raw/a00/mask_33_start.png")

        def bad_interval(output, records, references):
            records[("a00", "mask_33")]["target"]["frame"] -= 1

        def missing_coverage(output, records, references):
            records[("a00", "mask_33")]["updates"][20]["reads"] = []

        for mutate, expected in ((remove_image, 3), (reset_midway, 3), (corrupt_repeat, 0),
                                 (corrupt_start, 0), (bad_interval, 3), (missing_coverage, 3)):
            with self.subTest(mutate=mutate.__name__), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / "run"
                report, _ = self.build_run(output, count=1, mutate=mutate)
                self.assertFalse(report["structural_checks_passed"])
                self.assertEqual(report["accepted"], expected)
                self.assertEqual(len(list(output.glob("samples/*/*/*.npz"))), expected)
                self.assertTrue((output / "rejections.jsonl").read_text().strip())


if __name__ == "__main__":
    unittest.main()
