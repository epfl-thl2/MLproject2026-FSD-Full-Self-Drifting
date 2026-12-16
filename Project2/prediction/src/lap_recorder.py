"""Passive manual driving -> full-state anchors -> reproducible random selection."""

from __future__ import annotations

import argparse
from bisect import bisect_left
from datetime import datetime
import json
from pathlib import Path
import random
import os
import shutil
import socket
import time

from PIL import Image, ImageDraw

from Project2.SupervisedLearning.src import common
from . import branch_probe as probe
from .future_dataset import PREDICTION_DIR, safe_id
from . import recording_archive as archive
from . import race_telemetry

FORMAT = "manual_lap_archive_v2"
VALIDATION_POLICY = "peach_circuit_ordered_cp_v2"
# Raw checkpoint progress is stepped, not a count of 29 distinct gates.
# Reference/script_race.lua divides lapsize by 4; the live USA Peach Circuit
# trace confirms 0,4,...,28 followed by a lap increment and checkpoint wrap.
PEACH_CHECKPOINT_MILESTONES = tuple(range(0, 29, 4))


def prepare_recording(output, race_id, interval=30, port=8768, max_frames=36000, runtime=None, control_source=None, laps=1):
    output = Path(output).resolve()
    safe_id(race_id)
    if not 1 <= interval <= 600 or not 600 <= max_frames <= 216000:
        raise ValueError("interval must be 1..600; max-frames must be 600..216000")
    if laps not in (1,3):
        raise ValueError('Record either one lap or a complete three-lap race')
    output.mkdir(parents=True, exist_ok=False)
    (output / "states").mkdir()
    (output / "frames").mkdir()
    settings = dict(output=output.as_posix(), race_id=race_id, interval=interval,
                    host="127.0.0.1", port=port, max_frames=max_frames,
                    telemetry_schema=race_telemetry.SCHEMA, laps=laps)
    if control_source is not None:
        if control_source.get("kind") not in ("frozen_v8", "rgb_road"):
            raise ValueError("Unsupported automatic recording source")
        settings["keep_reader"] = 1
    if runtime:
        settings["rom_crc32"] = runtime["rom"]["crc32"]
    fields = [dict(name=name, address=address, width=int(dtype[-1]))
              for name, (address, dtype) in race_telemetry.MEMORY_FIELDS.items()]
    source = Path(__file__).with_suffix(".lua").read_text(encoding="utf-8")
    source = source.replace("@SETTINGS@", probe.lua_literal(settings))
    source = source.replace("@FIELDS@", probe.lua_literal(fields))
    (output / "record_lap.lua").write_text(source, encoding="utf-8")
    manifest = dict(format=FORMAT if laps==1 else 'peach_race_archive_v1', parent_race_id=race_id, fps=common.FPS,
                    settings=settings, button_bits=common.KEY_BITS, status="prepared",
                    memory_fields={name: dict(address=hex(address), dtype=dtype)
                                   for name, (address, dtype) in race_telemetry.MEMORY_FIELDS.items()},
                    inputs=("Observed getKeys after the declared driver's keysRead callback" if control_source else
                            "Observed getKeys at keysRead; no injected driving commands"),
                    control_source=control_source or {"kind": "manual"},
                    images="Every completed frame including endpoint: native lossless color PNG; no resize or grayscale",
                    savestate_flags=31, replay_verified=False,
                    boundary="Observed lap transition plus checkpoint wrap; finish lap may end at lap=3",
                    training_ready=False)
    common.write_json(output / "recording.json", manifest)
    archive.save_provenance(output, runtime)
    return manifest


class LapTrace:
    """Validate chronological evidence before allowing any anchor selection."""

    def __init__(self, output, manifest):
        self.output, self.manifest = Path(output), manifest
        self.start = self.end = None
        self.frames = 0
        self.anchors = []
        self.checkpoints = set()
        self.checkpoint_milestone_frames = []
        self.missing_input_frames = 0
        self.image_count = 0
        self.session_info = None
        self.target_laps = manifest['settings'].get('laps',1)
        self.lap_reports = []
        self.segment_start = None
        self.segment_grass = 0

    def finish_segment(self, state):
        start=self.segment_start
        frames=state['frame']-start['frame']
        coverage=len(self.checkpoint_milestone_frames)==len(PEACH_CHECKPOINT_MILESTONES)
        report=dict(lap=start['telemetry']['lap']+1,start_frame=start['frame'],end_frame=state['frame'],
                    frames=frames,emulator_seconds=frames/common.FPS,
                    grass_frames=self.segment_grass,grass_frame_fraction=self.segment_grass/frames if frames else None,
                    checkpoint_frames=list(self.checkpoint_milestone_frames),
                    complete_lap=coverage and frames>=300)
        self.lap_reports.append(report)
        return report

    def validate_inputs(self, state):
        reads = state["reads"]
        if not reads:
            self.missing_input_frames += 1
        for read in reads:
            if not state["frame"] - 1 <= read["frame"] <= state["frame"]:
                raise ValueError("Manual input observation outside frame")
            if not isinstance(read["mask"], int) or not 0 <= read["mask"] < 1024:
                raise ValueError("Invalid observed GBA input mask")

    def validate_image(self, state):
        expected = f"frames/frame_{state['frame']:09d}.png"
        if state.get("image_path") != expected:
            raise ValueError("Missing or incorrect full-frame image path")
        state["image_evidence"] = archive.image_evidence(self.output / expected)
        self.image_count += 1

    def decode(self, state):
        state = probe.decode_snapshot(state)
        schema = self.manifest['settings'].get('telemetry_schema')
        required = (race_telemetry.EXTRA_FIELDS if schema == race_telemetry.SCHEMA else
                    race_telemetry.V2_FIELDS if schema == 'mksc_race_v2' else {})
        if not set(required) <= set(state['raw']):
            raise ValueError('Missing required race telemetry: ' + str(schema))
        if state["game_code"] not in ("AMKE", "AGB-AMKE") or not race_telemetry.is_peach(state['telemetry']):
            raise ValueError("Recording must stay on USA Mario Kart / Peach Circuit")
        return state

    def consume(self, row):
        kind = row["type"]
        if kind in ("ready", "waiting"):
            if self.start is not None:
                raise ValueError("Unexpected waiting message after lap start")
            if kind == "ready":
                expected = self.manifest["settings"].get("rom_crc32")
                if expected and row.get("rom_crc32") != expected:
                    raise ValueError("Loaded ROM differs from the configured ROM")
                self.session_info = row
            return row
        if kind == "error":
            raise ValueError(row["reason"])
        if kind == "start":
            if self.start is not None:
                raise ValueError("Duplicate lap start")
            self.start = self.decode(row["snapshot"])
            telemetry = self.start["telemetry"]
            if not 0 <= telemetry["lap"] < 3 or not 0 <= telemetry["cp"] <= 2:
                raise ValueError("Lap must start at an observed start/finish crossing")
            if self.target_laps==3 and telemetry['lap']!=0:
                raise ValueError('A full race must start at the first lap crossing')
            self.segment_start=self.start
            return dict(type=kind, snapshot=self.start)
        if self.start is None or self.end is not None:
            raise ValueError("Frame/end received outside a lap")
        state = self.decode(row["snapshot"] if kind == "done" else row)
        if state["frame"] != self.start["frame"] + self.frames:
            raise ValueError("Nonconsecutive manual lap frames")
        self.validate_inputs(state)
        self.validate_image(state)
        if kind == "done":
            if row["anchor_count"] != len(self.anchors):
                raise ValueError("Anchor count mismatch")
            if state["telemetry"]["lap"] != self.start["telemetry"]["lap"] + self.target_laps:
                raise ValueError("Missing end-of-lap transition")
            if state["telemetry"]["lap"] < 3 and state["telemetry"]["cp"] > 2:
                raise ValueError("Missing checkpoint wrap at lap end")
            if state.get("state_path") != "states/end.state" or not (self.output / "states/end.state").is_file():
                raise ValueError("Missing endpoint savestate")
            state["state_sha256"] = archive.sha256(self.output / "states/end.state")
            self.end = state
            if state['telemetry']['lap'] != self.segment_start['telemetry']['lap']+1:
                raise ValueError('Missing intermediate lap transition')
            self.finish_segment(state)
            return dict(type=kind, snapshot=state, anchor_count=len(self.anchors))
        if kind != "frame":
            raise ValueError(f"Unknown recording message: {kind}")
        telemetry = state["telemetry"]
        if not race_telemetry.is_active_race(telemetry):
            raise ValueError("Inactive race frame in lap")
        if telemetry["lap"] not in (self.segment_start["telemetry"]["lap"], self.segment_start["telemetry"]["lap"] + 1):
            raise ValueError("Lap counter changed unexpectedly")
        if telemetry['lap']==self.segment_start['telemetry']['lap']+1 and telemetry['cp']<=2:
            if self.target_laps==1 or telemetry['lap']>=self.target_laps:
                raise ValueError('Expected final endpoint, not another recording frame')
            self.finish_segment(state)
            self.segment_start=state
            self.segment_grass=0
            self.checkpoint_milestone_frames=[]
        self.segment_grass+=telemetry.get('terrainType')==4
        self.checkpoints.add(telemetry["cp"])
        milestone = len(self.checkpoint_milestone_frames)
        if (milestone < len(PEACH_CHECKPOINT_MILESTONES)
                and telemetry["cp"] == PEACH_CHECKPOINT_MILESTONES[milestone]):
            self.checkpoint_milestone_frames.append(state["frame"])
        reads = state["reads"]
        due = self.frames % self.manifest["settings"]["interval"] == 0
        if due != ("anchor_id" in state):
            raise ValueError("Missing or unexpected periodic anchor")
        if due:
            aid = safe_id(state["anchor_id"])
            expected = f"{self.manifest['parent_race_id']}_a{len(self.anchors) + 1:05d}"
            if aid != expected:
                raise ValueError("Unexpected anchor ID")
            path = self.output / "states" / f"{aid}.state"
            if state.get("state_path") != f"states/{aid}.state":
                raise ValueError("Incorrect savestate path")
            if not path.is_file() or path.stat().st_size == 0:
                raise ValueError(f"Missing/empty saved state: {path}")
            state["state_sha256"] = archive.sha256(path)
            self.anchors.append(dict(
                anchor_id=aid, parent_race_id=self.manifest["parent_race_id"],
                state_path=state["state_path"], image_path=state["image_path"],
                state_sha256=state["state_sha256"],
                source_frame=state["frame"], segment="unclassified", telemetry=telemetry,
                observed_keys=state["keys"], input_reads=reads))
        self.frames += 1
        return state

    def report(self, failure=None):
        reasons = []
        if failure:
            reasons.append(str(failure))
        if self.start is None or self.end is None:
            reasons.append("missing_lap_boundary")
        if self.frames < 300:
            reasons.append("lap_too_short")
        if len(self.checkpoint_milestone_frames) != len(PEACH_CHECKPOINT_MILESTONES):
            reasons.append("insufficient_checkpoint_coverage")
        if self.missing_input_frames:
            reasons.append("missing_input_reads")
        if self.image_count != self.frames + 1:
            reasons.append("missing_full_frame_images")
        if self.target_laps==3 and (len(self.lap_reports)!=3 or not all(r['complete_lap'] for r in self.lap_reports)):
            reasons.append('missing_three_complete_laps')
        return dict(format=self.manifest['format'], validation_policy=(VALIDATION_POLICY if self.target_laps==1 else 'peach_three_laps_ordered_cp_v1'),
                    complete_lap=not reasons and self.target_laps==1,
                    complete_race=not reasons and self.target_laps==3,
                    target_laps=self.target_laps, lap_reports=self.lap_reports,
                    finish_place=(self.end['telemetry']['place']+1 if self.end and 0<=self.end['telemetry'].get('place',-1)<8 else None),
                    finish_time_raw=self.end['telemetry'].get('time') if self.end else None,
                    reasons=reasons,
                    frames=self.frames, emulator_seconds=self.frames / common.FPS,
                    saved_anchors=len(self.anchors), checkpoints=sorted(self.checkpoints),
                    checkpoint_coverage=dict(required_in_order=list(PEACH_CHECKPOINT_MILESTONES),
                                             matched_frames=self.checkpoint_milestone_frames,
                                             passed=len(self.checkpoint_milestone_frames) == len(PEACH_CHECKPOINT_MILESTONES)),
                    missing_input_frames=self.missing_input_frames,
                    start_frame=None if self.start is None else self.start["frame"],
                    end_frame=None if self.end is None else self.end["frame"],
                    start_lap=None if self.start is None else self.start["telemetry"]["lap"],
                    saved_images=self.image_count, session_info=self.session_info,
                    replay_verified=False, training_ready=False,
                    note="Lap boundaries use project telemetry; review lap_preview.gif. Branch pairs are collected separately.")


def choose_spaced(anchors, count, seed, min_gap):
    """Uniformly sample a valid subset with a minimum gap, without greedy dead ends."""
    if count < 1 or min_gap < 1:
        raise ValueError("num-anchors and min-gap-frames must be positive")
    rows = sorted(anchors, key=lambda row: row["source_frame"])
    frames = [row["source_frame"] for row in rows]
    n = len(rows)
    if count > n:
        raise ValueError(f"Requested {count} anchors; only {n} are available")
    next_index = [bisect_left(frames, frame + min_gap, lo=i + 1) for i, frame in enumerate(frames)]
    ways = [[0] * (count + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        ways[i][0] = 1
    for i in range(n - 1, -1, -1):
        for remaining in range(1, count + 1):
            ways[i][remaining] = ways[i + 1][remaining] + ways[next_index[i]][remaining - 1]
    if ways[0][count] == 0:
        raise ValueError(f"Cannot choose {count} anchors at least {min_gap} frames apart; reduce count or gap")
    rng, selected, i, remaining = random.Random(seed), [], 0, count
    while remaining:
        take = ways[next_index[i]][remaining - 1]
        if rng.randrange(ways[i][remaining]) < take:
            selected.append(rows[i])
            remaining -= 1
            i = next_index[i]
        else:
            i += 1
    return selected


def contact_sheet(anchors, path):
    columns, height = 4, 200
    canvas = Image.new("RGB", (columns * 240, ((len(anchors) + columns - 1) // columns) * height), "white")
    draw = ImageDraw.Draw(canvas)
    for index, row in enumerate(anchors):
        x, y = (index % columns) * 240, (index // columns) * height
        with Image.open(row["image_path"]) as picture:
            canvas.paste(picture.convert("RGB"), (x, y + 40))
        telemetry = row["telemetry"]
        draw.text((x + 3, y + 3), f"#{index + 1} frame={row['source_frame']} cp={telemetry['cp']}", fill="black")
        draw.text((x + 3, y + 20), f"speed(raw)={telemetry['speed']} keys={row['observed_keys']}", fill="black")
    canvas.save(path)


def preview_lap(anchors, path):
    if not anchors:
        return
    # Bound preview memory; saved source PNGs remain at the full recording cadence.
    stride = max(1, (len(anchors) + 239) // 240)
    selected = anchors[::stride]
    pictures = []
    durations = []
    for i, row in enumerate(selected):
        with Image.open(row["image_path"]) as picture:
            pictures.append(picture.convert("RGB"))
        delta = selected[min(i + 1, len(selected) - 1)]["source_frame"] - row["source_frame"]
        durations.append(max(20, round(1000 * delta / common.FPS)) if delta else 500)
    pictures[0].save(path, save_all=True, append_images=pictures[1:], duration=durations, loop=0)


def sample_recording(recording, output=None, count=10, seed=2026, min_gap=120):
    recording = Path(recording).resolve()
    report = archive.effective_lap_report(recording)
    if not report["complete_lap"]:
        raise ValueError("Recording did not pass full-lap checks; inspect lap_report.json")
    pool = json.loads((recording / "anchors_all.json").read_text(encoding="utf-8"))["anchors"]
    if (recording / "integrity.json").exists() and not archive.verify_archive(recording)["passed"]:
        raise ValueError("Recording files changed or are missing; integrity verification failed")
    # Verify provenance instead of silently using edited/missing save files.
    for row in pool:
        for name in ("state_path", "image_path"):
            row[name] = str((recording / row[name]).resolve())
        if archive.sha256(row["state_path"]) != row["state_sha256"]:
            raise ValueError(f"Saved state changed: {row['anchor_id']}")
    selected = choose_spaced(pool, count, seed, min_gap)
    output = Path(output).resolve() if output else recording / f"selection_seed{seed}_n{count}_gap{min_gap}"
    if output.exists():
        raise ValueError(f"Selection already exists: {output}; choose a new --output")
    output.mkdir(parents=True)
    portable = [dict(row, state_path=Path(os.path.relpath(row["state_path"], output)).as_posix(),
                     image_path=Path(os.path.relpath(row["image_path"], output)).as_posix()) for row in selected]
    common.write_json(output / "anchors.json", dict(
        source_recording=str(recording), seed=seed, min_gap_frames=min_gap,
        selection="Uniform random subset subject to minimum temporal spacing",
        anchors=portable,
        split_note="All anchors retain parent_race_id; one recorded race is assigned to train by the branch collector."))
    contact_sheet(selected, output / "selected_anchors.png")
    return output / "anchors.json"


def record(manifest, output, connect_timeout=300, idle_timeout=600, listener=None, stop_event=None):
    output = Path(output)
    trace, failure, connected = LapTrace(output, manifest), None, False
    try:
        with (listener if listener is not None else socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as server:
            if listener is None:
                server.bind(("127.0.0.1", manifest["settings"]["port"]))
                server.listen(1)
            server.settimeout(min(1, connect_timeout) if stop_event is not None else connect_timeout)
            script = output.resolve() / "record_lap.lua"
            print(f"Output: {output.resolve()}", flush=True)
            if manifest.get('control_source', {}).get('kind') not in ('frozen_v8', 'rgb_road') and not manifest.get('control_source',{}).get('auto_load'):
                print(f"Lua script: {script}", flush=True)
                print(f"Paste into mGBA Tools > Scripting, then click Run:\ndofile({probe.lua_literal(script.as_posix())})", flush=True)
            print(f"Waiting up to {connect_timeout:g}s for mGBA. Source: {manifest.get('control_source', {'kind': 'manual'})['kind']}. Resume Peach Circuit.", flush=True)
            deadline = time.monotonic() + connect_timeout
            while True:
                if stop_event is not None and stop_event.is_set():
                    raise InterruptedError('recording_cancelled')
                try:
                    connection, _ = server.accept()
                    break
                except socket.timeout:
                    if time.monotonic() >= deadline:
                        raise
            connected = True
            print("mGBA connected. Waiting for the next start/finish crossing; keep driving.", flush=True)
            with connection, (output / "trace.jsonl").open("w", encoding="utf-8") as handle, (output / "raw_stream.jsonl").open("w", encoding="utf-8") as raw:
                connection.settimeout(min(1, idle_timeout) if stop_event is not None else idle_timeout)
                started = time.monotonic()
                for row in probe.receive_json_lines(connection, stop_event=stop_event):
                    # Keep the original message even if decoding/validation fails.
                    raw.write(json.dumps(row, ensure_ascii=False) + "\n")
                    decoded = trace.consume(row)
                    decoded["received_elapsed_seconds"] = time.monotonic() - started
                    handle.write(json.dumps(decoded, ensure_ascii=False) + "\n")
                    if row["type"] in ("start", "done"):
                        print(("Recording three-lap race now." if trace.target_laps==3 else "Recording one full lap now.")
                              if row["type"]=="start" else ("Race complete." if trace.target_laps==3 else "Lap complete."),flush=True)
                    if "anchor_id" in row:
                        handle.flush()
                        raw.flush()
                        if shutil.disk_usage(output).free < 512 * 1024 ** 2:
                            raise OSError("Free disk space below 512 MiB; recording stopped with partial files retained")
                        if len(trace.anchors) % 10 == 0:
                            state = decoded["telemetry"]
                            print(f"Saved {len(trace.anchors)} states; lap={state['lap']} cp={state['cp']} speed(raw)={state['speed']}", flush=True)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, KeyboardInterrupt) as error:
        failure = str(error) or type(error).__name__
        if isinstance(error, TimeoutError):
            failure = ("No mGBA connection; reload the new record_lap.lua while Python is waiting"
                       if not connected else "No frames received; check game pause state and Lua console")
    report = trace.report(failure)
    report["connection_established"] = connected
    common.write_json(output / "lap_report.json", report)
    common.write_json(output / "anchors_all.json", dict(anchors=trace.anchors))
    completed=report['complete_lap'] or report.get('complete_race',False)
    manifest["status"] = "complete" if completed else "incomplete"
    common.write_json(output / "recording.json", manifest)
    archive.seal_archive(output)
    archive.write_viewer(output, completed)
    preview_rows = [dict(row, image_path=str(output / row["image_path"])) for row in trace.anchors]
    preview_lap(preview_rows, output / "lap_preview.gif")
    return report


def selection_arguments(parser):
    parser.add_argument("--num-anchors", type=int, default=10)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--min-gap-frames", type=int, default=120)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--race-id", help="Use the same ID for all recordings from the same original race")
    parser.add_argument("--interval", type=int, default=30, help="Full savestate interval; native PNGs are always saved every frame")
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--emulator", type=Path)
    parser.add_argument("--port", type=int, default=8768)
    parser.add_argument("--connect-timeout", type=float, default=300)
    parser.add_argument("--idle-timeout", type=float, default=600)
    parser.add_argument("--max-frames", type=int, default=36000, help="Maximum waiting + recording frames")
    parser.add_argument("--prepare-only", action="store_true", help="Generate script only; actual recording requires a fresh output")
    selection_arguments(parser)
    args = parser.parse_args(argv)
    if (not 1 <= args.port <= 65535 or not 0 < args.connect_timeout <= 600
            or not 0 < args.idle_timeout <= 3600 or args.num_anchors < 1 or args.min_gap_frames < 1):
        parser.error("Invalid port/timeouts/sample count/gap")
    race_id = args.race_id or datetime.now().strftime("race_%Y%m%d_%H%M%S_%f")
    output = (args.output or PREDICTION_DIR / "prediction_data" / race_id).resolve()
    try:
        runtime = archive.runtime_provenance(args.rom, args.emulator)
        manifest = prepare_recording(output, race_id, args.interval, args.port, args.max_frames, runtime)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    if args.prepare_only:
        print(f"Prepared only: {output / 'record_lap.lua'}; no game data recorded.")
        return 0
    report = record(manifest, output, args.connect_timeout, args.idle_timeout)
    print(json.dumps(report, indent=2))
    if not report["complete_lap"]:
        return 1
    try:
        anchors = sample_recording(output, count=args.num_anchors, seed=args.seed, min_gap=args.min_gap_frames)
    except (ValueError, OSError) as error:
        print(f"Lap saved, but anchor selection failed: {error}\nUse sample_anchors.py with fewer anchors or a smaller gap.")
        return 1
    print(f"Selected anchors: {anchors}")
    print("Next: run the following command, then load its NEW branch_probe.lua in a separate mGBA session:")
    print(f'python Project2/prediction/collection/collect_branches.py --anchors "{anchors}" --num-anchors {args.num_anchors} --output "{output / "branches"}"')
    return 0


def sample_main(argv=None):
    parser = argparse.ArgumentParser(description="Sample spaced anchors from a completed manual lap")
    parser.add_argument("--recording", type=Path, required=True)
    parser.add_argument("--output", type=Path, help="New selection directory; existing results are not overwritten")
    selection_arguments(parser)
    args = parser.parse_args(argv)
    try:
        path = sample_recording(args.recording, args.output, args.num_anchors, args.seed, args.min_gap_frames)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"Selected anchors: {path}")
    return 0
