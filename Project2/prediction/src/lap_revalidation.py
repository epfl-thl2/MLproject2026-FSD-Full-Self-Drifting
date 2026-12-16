"""Audit raw messages and preserve a versioned validation beside the original data."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from . import lap_recorder as lap, recording_archive as archive


def revalidate(recording):
    recording = Path(recording).resolve()
    integrity = archive.verify_archive(recording)
    if not integrity["passed"]:
        raise ValueError(f"Original archive integrity failed: {integrity['failures'][:5]}")
    required = {"recording.json", "trace.jsonl", "raw_stream.jsonl", "anchors_all.json", "lap_report.json"}
    original_integrity = json.loads((recording / "integrity.json").read_text(encoding="utf-8"))
    if not required.issubset(original_integrity["files"]):
        raise ValueError("Archive must include sealed raw messages, trace, manifest, anchors and report")
    manifest = json.loads((recording / "recording.json").read_text(encoding="utf-8"))
    if manifest["format"] != lap.FORMAT:
        raise ValueError("Unsupported recording format")
    trace = lap.LapTrace(recording, manifest)
    failure, done = None, False
    original_trace = (recording / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    original_rows = iter(original_trace)
    try:
        with (recording / "raw_stream.jsonl").open(encoding="utf-8") as raw:
            for line in raw:
                if done:
                    raise ValueError("Unexpected raw messages after end of recording")
                decoded = trace.consume(json.loads(line))
                original = json.loads(next(original_rows))
                # Receive timestamps are host diagnostics, not emulator evidence.
                original.pop("received_elapsed_seconds", None)
                if decoded != original:
                    raise ValueError("Original decoded trace differs from the rechecked raw evidence")
                done = decoded["type"] == "done"
        if next(original_rows, None) is not None:
            raise ValueError("Extra decoded trace records without matching raw messages")
        if not done:
            raise ValueError("Recording ended without a done message")
        original_anchors = json.loads((recording / "anchors_all.json").read_text(encoding="utf-8"))["anchors"]
        if trace.anchors != original_anchors:
            raise ValueError("Saved anchor index differs from the raw evidence")
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
        failure = str(error) or type(error).__name__
    report = trace.report(failure)
    report["connection_established"] = trace.session_info is not None
    moment = datetime.now(timezone.utc)
    directory = recording / "revalidations" / moment.strftime("%Y%m%dT%H%M%S_%fZ")
    directory.mkdir(parents=True, exist_ok=False)
    for source in (Path(lap.__file__), Path(archive.__file__), Path(__file__), Path(lap.probe.__file__),
                   Path(lap.common.observation.__file__), Path(lap.common.rl_config.__file__)):
        shutil.copyfile(source, directory / source.name)
    original_digest = archive.sha256(recording / "integrity.json")
    result = dict(validated_at_utc=moment.isoformat(), validation_policy=lap.VALIDATION_POLICY,
                  source_integrity_sha256=original_digest, integrity=integrity,
                  validator_files={path.name: archive.sha256(path) for path in directory.glob("*.py")},
                  original_report=json.loads((recording / "lap_report.json").read_text(encoding="utf-8")),
                  report=report, note="Original archive files and integrity manifest are unchanged; this is a separate revalidation.")
    lap.common.write_json(directory / "report.json", result)
    pointer = dict(source_integrity_sha256=original_digest,
                   report_path=(directory / "report.json").relative_to(recording).as_posix(),
                   report_sha256=archive.sha256(directory / "report.json"))
    temporary = recording / "validation.json.tmp"
    lap.common.write_json(temporary, pointer)
    temporary.replace(recording / "validation.json")
    archive.write_viewer(recording, report["complete_lap"])
    return result, directory / "report.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recording", type=Path, required=True)
    parser.add_argument("--num-anchors", type=int, default=10)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--min-gap-frames", type=int, default=120)
    parser.add_argument("--no-sample", action="store_true")
    args = parser.parse_args(argv)
    if args.num_anchors < 1 or args.min_gap_frames < 1:
        parser.error("num-anchors and min-gap-frames must be positive")
    try:
        result, path = revalidate(args.recording)
        print(f"Revalidation report: {path}")
        print(json.dumps(result["report"], indent=2))
        if not result["report"]["complete_lap"]:
            return 1
        if not args.no_sample:
            selection = lap.sample_recording(args.recording, count=args.num_anchors,
                                             seed=args.seed, min_gap=args.min_gap_frames)
            print(f"Selected anchors: {selection}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    return 0
