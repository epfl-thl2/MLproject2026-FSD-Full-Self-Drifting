"""Prepare/collect an experimental frame-boundary prediction data probe.

The probe uses its own Lua script and socket; existing driving is unchanged.
Telemetry is diagnostic, not an additional predictor input. Live mGBA callback
ordering must still be verified on the user's emulator before training use.
"""

from __future__ import annotations

import json
import socket
import time
from pathlib import Path

import numpy as np
from PIL import Image

from Project2.SupervisedLearning.src import common
from . import race_telemetry


_A = 1 << common.KEY_BITS["a"]
BRANCHES = (("accelerate", _A), ("left", _A | (1 << common.KEY_BITS["left"])),
            ("right", _A | (1 << common.KEY_BITS["right"])), ("accelerate_repeat", _A))
FORMAT = "future_frame_pairs_v1"


def lua_literal(value):
    """Encode data as Lua literals without allowing paths to become code."""
    if isinstance(value, str):
        escaped = []
        for char in value:
            if char in ('"', "\\"):
                escaped.append("\\" + char)
            elif ord(char) < 32:
                escaped.append(f"\\{ord(char):03d}")
            else:
                escaped.append(char)
        return '"' + "".join(escaped) + '"'
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "{" + ",".join(lua_literal(item) for item in value) + "}"
    if isinstance(value, dict):
        return "{" + ",".join(
            "[" + lua_literal(key) + "]=" + lua_literal(item)
            for key, item in value.items()
        ) + "}"
    raise TypeError(type(value).__name__)


def generate_lua(settings, output):
    """Generate a dedicated bridge; do not change the driving Lua protocol."""
    fields = [dict(name=name, address=address, width=int(dtype[-1]))
              for name, (address, dtype) in race_telemetry.MEMORY_FIELDS.items()]
    source = Path(__file__).with_suffix(".lua").read_text(encoding="utf-8")
    source = source.replace("@SETTINGS@", lua_literal(settings))
    source = source.replace("@FIELDS@", lua_literal(fields))
    path = output / "branch_probe.lua"
    path.write_text(source, encoding="utf-8")
    return path


def decode_snapshot(snapshot):
    result = dict(snapshot)
    result["telemetry"] = {
        name: common.observation.decode_value(bytes.fromhex(snapshot["raw"][name]), dtype)
        for name, (_, dtype) in common.rl_config.MEMORY_FIELDS.items()
    }
    telemetry = result["telemetry"]
    for name, (_, dtype) in race_telemetry.EXTRA_FIELDS.items():
        if name in snapshot['raw']:
            telemetry[name] = common.observation.decode_value(bytes.fromhex(snapshot['raw'][name]), dtype)
    telemetry = result['telemetry'] = race_telemetry.normalize(telemetry)
    result["position"] = {
        "world_xy": None, "units": None,
        "track_id": telemetry.get('course_id', telemetry['track']),
        "track_id_source": 'course_id' if 'course_id' in telemetry else 'legacy_track',
        "lap_raw": telemetry.get('lap_counter', telemetry['lap']),
        "checkpoint_raw": telemetry["cp"],
        "note": "Track/lap/checkpoint describe coarse progress, not coordinates.",
    }
    result["velocity"] = {
        "world_vxy": None, "signed_speed_raw": telemetry["speed"],
        "units": "uncalibrated_game_units",
    }
    result["heading_radians"] = None
    result["wrong_way_raw"] = telemetry["isGoingBackwards"]
    return result


def validate_pair(pair, images, expected_horizon=60):
    """Return rejection reasons, including malformed records, without crashing."""
    try:
        return _validate_pair(pair, images, expected_horizon)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return ["malformed_pair"]


def _validate_pair(pair, images, expected_horizon):
    """Conservative audit: unsupported/missing timing evidence is rejected."""
    reasons = []
    start, target = pair["start"], pair["target"]
    mask = pair["requested_mask"]
    if (not isinstance(mask, int) or mask < 0 or mask & ~common.DRIVING_MASK
            or common.is_ambiguous_mask(mask)):
        reasons.append("unsupported_action")
    if pair["horizon"] != expected_horizon:
        reasons.append("wrong_horizon")
    if target["frame"] - start["frame"] != expected_horizon:
        reasons.append("wrong_frame_delta")
    if start["frame"] != pair["anchor_frame"]:
        reasons.append("wrong_anchor_frame")
    updates = pair["updates"]
    if len(updates) != expected_horizon:
        reasons.append("wrong_update_count")
    for index, update in enumerate(updates, 1):
        if update["frame"] != start["frame"] + index:
            reasons.append("nonconsecutive_update")
        reads = update["reads"]
        if not reads:
            reasons.append("missing_input_read")
        for read in reads:
            if read["mask"] != mask:
                reasons.append("effective_mask_mismatch")
            # Preserve raw callback frame numbering for live ordering review.
            if not update["frame"] - 1 <= read["frame"] <= update["frame"]:
                reasons.append("input_read_outside_update")
    for state in [start, *updates, target]:
        if state["generation"] != start["generation"]:
            reasons.append("generation_changed")
        if state["game_code"] != start["game_code"]:
            reasons.append("game_changed")
        telemetry = state["telemetry"]
        if race_telemetry.course_identity(telemetry) != race_telemetry.course_identity(start['telemetry']):
            reasons.append("track_changed")
        if not race_telemetry.is_peach(telemetry):
            reasons.append("not_peach_circuit")
        if not race_telemetry.is_active_race(telemetry):
            reasons.append("not_active_race")
        if not 0 <= telemetry["lap"] < common.rl_config.TOTAL_LAPS:
            reasons.append("prestart_or_finished")
    if updates and any(target[key] != updates[-1][key]
                       for key in ("frame", "generation", "raw")):
        reasons.append("endpoint_not_last_update")
    for image in images:
        if image is None:
            reasons.append("missing_image")
            continue
        if image.shape != common.OBSERVATION_SHAPE or image.dtype != np.uint8:
            reasons.append("invalid_image")
    if len(images) != 2:
        reasons.append("missing_image")
    return sorted(set(reasons))


def snapshot_signature(state):
    return state["frame"], state["game_code"], state["raw"]


def evaluate_repeats(records, images, branches=BRANCHES):
    names = [name for name, _ in branches]
    if any(name not in records for name in names):
        return {"same_start": False, "repeat_equal": False, "complete": False}
    first = records[names[0]]["start"]
    same_start = all(
        snapshot_signature(records[name]["start"]) == snapshot_signature(first)
        and np.array_equal(images[name][0], images[names[0]][0])
        for name in names
    )
    repeat_equal = (
        snapshot_signature(records[names[0]]["target"])
        == snapshot_signature(records[names[-1]]["target"])
        and np.array_equal(images[names[0]][1], images[names[-1]][1])
    )
    return dict(same_start=same_start, repeat_equal=repeat_equal, complete=True)


def receive_json_lines(connection, delay_seconds=0, stop_event=None):
    """Receive buffered results; host delay never chooses a screenshot frame."""
    buffer = b""
    while True:
        if stop_event is not None and stop_event.is_set():
            raise InterruptedError('recording_cancelled')
        if b"\n" not in buffer:
            if delay_seconds:
                time.sleep(delay_seconds)
            try:
                chunk = connection.recv(65536)
            except socket.timeout:
                if stop_event is None:
                    raise
                continue
            if not chunk:
                raise ConnectionError("mGBA disconnected before the done record")
            buffer += chunk
            if len(buffer) > 4_000_000:
                raise ValueError("Oversized probe response")
            continue
        line, buffer = buffer.split(b"\n", 1)
        result = json.loads(line)
        yield result
        if result["type"] in ("done", "error"):
            return


def read_images(output, name):
    result = []
    for suffix in ("start", "target"):
        try:
            with Image.open(output / f"{name}_{suffix}.png") as image:
                result.append(common.observation.rgb_to_gray(np.asarray(image.convert("RGB"))))
        except (OSError, ValueError):
            result.append(None)
    return result
