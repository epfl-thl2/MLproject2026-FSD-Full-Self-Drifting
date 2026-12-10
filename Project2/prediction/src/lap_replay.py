"""Restore a recorded checkpoint, replay input events and verify every RGB frame."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import socket

from Project2.SupervisedLearning.src import common
from . import branch_probe as probe, recording_archive as archive


def load_recording(recording, anchor_id=None, frames=None):
    recording = Path(recording).resolve()
    integrity = archive.verify_archive(recording)
    if not integrity["passed"]:
        raise ValueError(f"Archive integrity failed: {integrity['failures'][:5]}")
    report = archive.effective_lap_report(recording)
    if not report["complete_lap"]:
        raise ValueError("Replay verification requires a completed, validated recording")
    snapshots = []
    for line in (recording / "trace.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["type"] == "frame":
            snapshots.append(row)
        elif row["type"] == "done":
            snapshots.append(row["snapshot"])
    if not snapshots:
        raise ValueError("No recorded frames")
    if anchor_id:
        matches = [i for i, row in enumerate(snapshots) if row.get("anchor_id") == anchor_id]
        if not matches:
            raise ValueError(f"Unknown anchor ID: {anchor_id}")
        snapshots = snapshots[matches[0]:]
    if frames is not None:
        if frames < 1:
            raise ValueError("--frames must be positive")
        if frames >= len(snapshots):
            raise ValueError("Requested replay extends beyond the recording")
        snapshots = snapshots[:frames + 1]
    if len(snapshots) < 2 or not snapshots[0].get("state_path"):
        raise ValueError("Replay needs a starting savestate and at least one subsequent frame")
    for previous, row in zip(snapshots, snapshots[1:]):
        if row["frame"] != previous["frame"] + 1 or not row["reads"]:
            raise ValueError("Incomplete replay input timeline")
    return snapshots, report["session_info"]["rom_crc32"]


def prepare_replay(recording, output, anchor_id=None, frames=None, port=8769):
    recording, output = Path(recording).resolve(), Path(output).resolve()
    snapshots, crc = load_recording(recording, anchor_id, frames)
    output.mkdir(parents=True, exist_ok=False)
    (output / "frames").mkdir()
    settings = dict(host="127.0.0.1", port=port, output=output.as_posix(), rom_crc32=crc,
                    state_path=archive.local_path(recording, snapshots[0]["state_path"]).as_posix(),
                    start_frame=snapshots[0]["frame"], restore_flags=29,
                    updates=[dict(frame=row["frame"], reads=row["reads"]) for row in snapshots[1:]])
    fields = [dict(name=name, address=address, width=int(dtype[-1]))
              for name, (address, dtype) in probe.race_telemetry.MEMORY_FIELDS.items()
              if name in snapshots[0]['raw']]
    source = Path(__file__).with_suffix(".lua").read_text(encoding="utf-8")
    source = source.replace("@SETTINGS@", probe.lua_literal(settings)).replace("@FIELDS@", probe.lua_literal(fields))
    (output / "replay_lap.lua").write_text(source, encoding="utf-8")
    common.write_json(output / "replay.json", dict(
        source_recording=str(recording), source_integrity_sha256=archive.sha256(recording / "integrity.json"),
        start_frame=snapshots[0]["frame"], end_frame=snapshots[-1]["frame"],
        original_anchor_id=snapshots[0]["anchor_id"], rom_crc32=crc, restore_flags=29,
        note="Restore flags follow existing collector: battery save data is not overwritten. Compare results to verify determinism."))
    return snapshots


def compare_frame(actual, expected, output, start=False):
    reasons = []
    for field in ("frame", "game_code", "raw"):
        if actual.get(field) != expected[field]:
            reasons.append(field + "_mismatch")
    # Inputs attached to the starting screenshot happened before the restore.
    if not start and actual.get("reads") != expected["reads"]:
        reasons.append("input_reads_mismatch")
    try:
        image = archive.local_path(output, actual["image_path"])
        evidence = archive.image_evidence(image)
        if evidence["rgb_sha256"] != expected["image_evidence"]["rgb_sha256"]:
            reasons.append("rgb_pixels_mismatch")
    except (OSError, ValueError, KeyError):
        reasons.append("missing_or_invalid_image")
    return dict(frame=expected["frame"], matched=not reasons, reasons=reasons)


def replay(output, snapshots, port=8769, connect_timeout=300, timeout=60):
    output = Path(output).resolve()
    checks, failure, completed = [], None, False
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.bind(("127.0.0.1", port))
            server.listen(1)
            server.settimeout(connect_timeout)
            print(f"Output: {output}", flush=True)
            print("Open a separate mGBA session with the same ROM; paste into Tools > Scripting:", flush=True)
            print(f'dofile({probe.lua_literal((output / "replay_lap.lua").as_posix())})', flush=True)
            print("Resume emulation; do not press game keys.", flush=True)
            connection, _ = server.accept()
            print("Replay connected. Comparing every frame.", flush=True)
            with connection, (output / "replay_trace.jsonl").open("w", encoding="utf-8") as handle:
                connection.settimeout(timeout)
                for row in probe.receive_json_lines(connection):
                    handle.write(json.dumps(row) + "\n")
                    if row["type"] == "error":
                        raise ValueError(row["reason"])
                    if row["type"] == "done":
                        completed = True
                        break
                    index = len(checks)
                    if index >= len(snapshots) or row["type"] != ("start" if index == 0 else "frame"):
                        raise ValueError("Unexpected replay record")
                    checks.append(compare_frame(row, snapshots[index], output, start=index == 0))
                    if len(checks) % 300 == 0:
                        print(f"Compared {len(checks)}/{len(snapshots)} frames", flush=True)
    except (OSError, ValueError, KeyError, TypeError, KeyboardInterrupt) as error:
        failure = str(error) or type(error).__name__
    mismatches = [row for row in checks if not row["matched"]]
    verified = completed and not failure and len(checks) == len(snapshots) and not mismatches
    result = dict(replay_verified=verified, completed=completed, compared_frames=len(checks),
                  expected_frames=len(snapshots), mismatched_frames=len(mismatches),
                  first_mismatch=mismatches[0] if mismatches else None, failure=failure,
                  verification="Decoded RGB pixels, telemetry bytes, frame numbers and input event sequences")
    common.write_json(output / "frame_comparisons.json", checks)
    common.write_json(output / "replay_report.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recording", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--anchor-id")
    parser.add_argument("--frames", type=int, help="Replay N updates from the selected saved anchor")
    parser.add_argument("--port", type=int, default=8769)
    parser.add_argument("--connect-timeout", type=float, default=300)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--verify-only", action="store_true", help="Check stored files without opening mGBA")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535 or not 0 < args.connect_timeout <= 600 or not 0 < args.timeout <= 600:
        parser.error("Invalid port or timeout")
    try:
        if args.verify_only:
            result = archive.verify_archive(args.recording)
            print(json.dumps(result, indent=2))
            return 0 if result["passed"] else 1
        output = args.output or args.recording / ("replay_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
        snapshots = prepare_replay(args.recording, output, args.anchor_id, args.frames, args.port)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    if args.prepare_only:
        print(f"Prepared: {output / 'replay_lap.lua'}; no replay has run.")
        return 0
    result = replay(output, snapshots, args.port, args.connect_timeout, args.timeout)
    print(json.dumps(result, indent=2))
    return 0 if result["replay_verified"] else 1
