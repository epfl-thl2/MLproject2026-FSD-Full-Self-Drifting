"""Branch collection orchestration, race splits, validated storage and reports."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import itertools
import json
from pathlib import Path
import random
import re
import socket

import numpy as np
from PIL import Image, ImageDraw

from Project2.SupervisedLearning.src import common
from . import branch_probe as probe

PREDICTION_DIR = Path(__file__).resolve().parents[1]


def safe_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("IDs must contain only ASCII letters, digits, underscore or hyphen")
    return value


def action_mask(text):
    try:
        mask = int(text, 0)
    except ValueError:
        names = text.lower().split("+")
        if any(name not in common.DRIVING_BUTTONS for name in names):
            raise ValueError(f"Unknown driving action: {text}") from None
        mask = sum(1 << common.KEY_BITS[name] for name in set(names))
    if mask < 0 or mask & ~common.DRIVING_MASK or common.is_ambiguous_mask(mask):
        raise ValueError(f"Invalid driving mask: {text}")
    return mask


def split_races(anchors, seed):
    """Assign whole races before selecting anchors or generating any branches."""
    races = sorted({row["parent_race_id"] for row in anchors})
    supplied = ["split" in row for row in anchors]
    if any(supplied):
        if not all(supplied):
            raise ValueError("Provide split for every anchor, or omit it for every anchor")
        result = {}
        for row in anchors:
            race, split = row["parent_race_id"], row["split"]
            if split not in ("train", "val", "test"):
                raise ValueError(f"Invalid split: {split}")
            if race in result and result[race] != split:
                raise ValueError(f"Race {race} appears in multiple splits")
            result[race] = split
        return result
    random.Random(seed).shuffle(races)
    # One/two races are useful for a timing pilot, not a generalization test.
    if len(races) < 3:
        return dict.fromkeys(races, "train")
    holdout = max(1, round(len(races) * 0.15))
    return {race: ("test" if i < holdout else "val" if i < 2 * holdout else "train")
            for i, race in enumerate(races)}


def load_anchors(path, count, seed, allow_missing=False):
    path = Path(path).resolve()
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = payload["anchors"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Manifest must contain a nonempty anchors list")
    anchors, seen_ids, seen_paths, seen_hashes = [], set(), set(), set()
    for row in rows:
        anchor = dict(row)
        anchor["anchor_id"] = safe_id(anchor["anchor_id"])
        anchor["parent_race_id"] = safe_id(anchor["parent_race_id"])
        anchor["segment"] = str(anchor.get("segment", "unclassified"))
        state = Path(anchor["state_path"])
        state = (path.parent / state).resolve() if not state.is_absolute() else state.resolve()
        if anchor["anchor_id"] in seen_ids or str(state).casefold() in seen_paths:
            raise ValueError("Duplicate anchor ID or source state path")
        if not state.is_file() and not allow_missing:
            raise ValueError(f"Missing source state: {state}")
        digest = hashlib.sha256(state.read_bytes()).hexdigest() if state.is_file() else None
        if digest and digest in seen_hashes:
            raise ValueError("Identical source state content assigned to multiple anchors")
        if digest:
            seen_hashes.add(digest)
        seen_ids.add(anchor["anchor_id"])
        seen_paths.add(str(state).casefold())
        anchor.update(state_path=str(state), state_sha256=digest)
        anchors.append(anchor)
    assignments = split_races(anchors, seed)
    for anchor in anchors:
        anchor["split"] = assignments[anchor["parent_race_id"]]
    if not 1 <= count <= len(anchors):
        raise ValueError(f"--num-anchors must be between 1 and {len(anchors)}")
    if count < len(anchors):
        anchors = random.Random(seed).sample(anchors, count)
    return anchors, assignments


def prepare_collection(anchors, actions, horizon, output, seed, race_splits,
                       port=8767, read_delay=0):
    if not 1 <= horizon <= 360:
        raise ValueError("horizon must be 1..360")
    if not actions or len(set(actions)) != len(actions):
        raise ValueError("Actions must be nonempty and unique")
    for mask in actions:
        action_mask(str(mask))
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    specs = []
    for anchor in anchors:
        directory = output / "raw" / anchor["anchor_id"]
        directory.mkdir(parents=True)
        branches = [(f"mask_{mask}", mask, False) for mask in actions]
        branches.append((f"mask_{actions[0]}_repeat", actions[0], True))
        specs.append(dict(
            id=anchor["anchor_id"], source_state=Path(anchor["state_path"]).as_posix(),
            boundary_state=(directory / "boundary.state").as_posix(),
            image=(directory / "anchor.png").as_posix(),
            branches=[dict(id=name, mask=mask, is_repeat=int(repeat),
                           start_image=(directory / f"{name}_start.png").as_posix(),
                           target_image=(directory / f"{name}_target.png").as_posix())
                      for name, mask, repeat in branches],
        ))
    settings = dict(host="127.0.0.1", port=port, horizon=horizon, anchors=specs)
    manifest = dict(
        dataset_version=probe.FORMAT, fps=common.FPS, horizon=horizon,
        button_bits=common.KEY_BITS, image_shape=list(common.OBSERVATION_SHAPE),
        image_dtype="uint8", preprocessing="(77*R+150*G+29*B)>>8; full native frame including HUD",
        seed=seed, actions=actions, anchors=anchors, race_splits=race_splits,
        read_delay_seconds=read_delay, status="prepared", settings=settings,
        live_emulator_verified=False,
        memory_fields={name: dict(address=hex(address), dtype=dtype)
                       for name, (address, dtype) in probe.race_telemetry.MEMORY_FIELDS.items()},
        telemetry_schema=probe.race_telemetry.SCHEMA,
        anchor_definition="Restore source; advance neutrally to next frame boundary; save boundary.state; restore it for every branch",
        assumptions=["Live callback ordering requires review on the installed mGBA version",
                     "No manual input, reset or load-state during collection",
                     "Telemetry is diagnostic, not predictor input"],
    )
    common.write_json(output / "manifest.json", manifest)
    probe.generate_lua(settings, output)
    return manifest


def collect_branch(record, anchor, spec, directory, horizon):
    """Decode one Lua-executed branch, retaining evidence and rejection reasons."""
    pair = dict(record)
    images = probe.read_images(directory, spec["id"])
    try:
        pair["start"] = probe.decode_snapshot(pair["start"])
        pair["target"] = probe.decode_snapshot(pair["target"])
        pair["updates"] = [probe.decode_snapshot(row) for row in pair["updates"]]
        reasons = probe.validate_pair(pair, images, horizon)
        if pair["requested_mask"] != spec["mask"]:
            reasons.append("branch_command_mismatch")
        masks = {read["mask"] for update in pair["updates"] for read in update["reads"]}
        pair["effective_mask"] = next(iter(masks)) if len(masks) == 1 else None
        pair["held_updates"] = sum(bool(update["reads"]) and all(
            read["mask"] == spec["mask"] for read in update["reads"]
        ) for update in pair["updates"])
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        reasons = ["malformed_pair"]
    pair.update(parent_race_id=anchor["parent_race_id"], split=anchor["split"],
                segment=anchor["segment"], is_repeat=bool(spec["is_repeat"]))
    return pair, images, sorted(set(reasons))


def validate_pair(pair, images, horizon=60):
    reasons = probe.validate_pair(pair, images, horizon)
    return not reasons, ";".join(reasons)


def save_dataset(pair, images, path):
    """Save one validated pair, using plain arrays loadable with allow_pickle=False."""
    valid, reason = validate_pair(pair, images, pair["horizon"])
    if (not valid or pair["held_updates"] != pair["horizon"]
            or pair["effective_mask"] != pair["requested_mask"]):
        raise ValueError(f"Refusing invalid pair: {reason}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(image_t=images[0], image_target=images[1],
                   frame_t=pair["start"]["frame"], frame_target=pair["target"]["frame"],
                   generation=pair["start"]["generation"], fps=common.FPS,
                   dataset_version=probe.FORMAT)
    for name in ("effective_mask", "requested_mask", "held_updates", "parent_race_id",
                 "anchor_id", "branch_id", "segment", "split", "is_repeat", "horizon"):
        payload[name] = pair[name]
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **{key: np.asarray(value) for key, value in payload.items()})
    temporary.replace(path)


def comparison_figure(output, anchor_id, specs, records, images):
    """Current | future action 1 | future action 2 | future action 3 ..."""
    base = [spec for spec in specs if not spec["is_repeat"]]
    canvas = Image.new("RGB", (240 * (1 + len(base)), 220), "white")
    draw = ImageDraw.Draw(canvas)
    for column in range(1 + len(base)):
        spec = base[max(0, column - 1)]
        name = spec["id"]
        image = images.get(name, [None, None])[int(column > 0)]
        pair = records.get(name, {})
        endpoint = pair.get("start" if column == 0 else "target", {})
        title = "Current" if column == 0 else f"Future: {common.mask_label(spec['mask'])} mask={spec['mask']}"
        draw.text((column * 240 + 4, 4), title, fill="black")
        draw.text((column * 240 + 4, 20), f"frame={endpoint.get('frame', '?')}", fill="black")
        if pair.get("validation", {}).get("reasons"):
            draw.text((column * 240 + 140, 20), "REJECTED", fill="red")
        if image is not None and image.shape == common.OBSERVATION_SHAPE:
            canvas.paste(Image.fromarray(image).convert("RGB"), (column * 240, 40))
        else:
            draw.text((column * 240 + 4, 80), "MISSING / INVALID IMAGE", fill="red")
    draw.text((4, 204), f"{anchor_id} - diagnostics only; see report.json for acceptance", fill="black")
    path = output / "figures" / f"{anchor_id}.png"
    path.parent.mkdir(exist_ok=True)
    canvas.save(path)


def finalize_dataset(output, manifest, raw_records, references, failure=None):
    """Apply per-pair and per-anchor gates before writing any accepted NPZ."""
    output = Path(output)
    accepted, rejected, anchor_reports = [], [], []
    for anchor, setting in zip(manifest["anchors"], manifest["settings"]["anchors"]):
        aid = anchor["anchor_id"]
        directory = output / "raw" / aid
        records, images, reasons = {}, {}, {}
        for spec in setting["branches"]:
            name = spec["id"]
            record = raw_records.get((aid, name))
            if record is None:
                reasons[name] = ["missing_branch"]
                continue
            pair, pictures, errors = collect_branch(record, anchor, spec, directory, manifest["horizon"])
            records[name], images[name], reasons[name] = pair, pictures, errors
        complete = len(records) == len(setting["branches"])
        names = [spec["id"] for spec in setting["branches"]]
        shared = []
        # A failed repeat or missing common start invalidates the whole anchor.
        try:
            reference = references[aid]
            boundary = probe.decode_snapshot(reference["boundary"])
            with Image.open(directory / "anchor.png") as im:
                ref_image = common.observation.rgb_to_gray(np.asarray(im.convert("RGB")))
            if boundary["frame"] != reference["source_frame"] + 1:
                shared.append("anchor_boundary_gap")
            if not (directory / "boundary.state").is_file():
                shared.append("missing_boundary_state")
            for name in names:
                pair = records[name]
                if (probe.snapshot_signature(pair["start"]) != probe.snapshot_signature(boundary)
                        or not np.array_equal(images[name][0], ref_image)):
                    shared.append("initial_state_mismatch")
            first, repeat = names[0], names[-1]
            if (reasons[first] or reasons[repeat]
                    or probe.snapshot_signature(records[first]["target"])
                    != probe.snapshot_signature(records[repeat]["target"])
                    or not np.array_equal(images[first][1], images[repeat][1])):
                shared.append("repeat_not_reproducible")
        except (KeyError, TypeError, ValueError, OSError, AttributeError):
            shared.append("anchor_evidence_incomplete")
        differences, gameplay_differences = {}, {}
        for left, right in itertools.combinations(names[:-1], 2):
            if (left in images and right in images and images[left][1] is not None
                    and images[right][1] is not None
                    and images[left][1].shape == images[right][1].shape):
                differences[f"{left}_vs_{right}"] = float(np.abs(
                    images[left][1].astype(float) - images[right][1]).mean())
                # A diagnostic gameplay crop avoids declaring different HUD
                # counters alone an action effect. Coordinates are documented.
                gameplay_differences[f"{left}_vs_{right}"] = float(np.abs(
                    images[left][1][32:140, :].astype(float)
                    - images[right][1][32:140, :]).mean())
        for spec in setting["branches"]:
            name = spec["id"]
            errors = sorted(set(reasons[name] + shared + (["session_incomplete"] if failure else [])))
            entry = dict(anchor_id=aid, branch_id=name, parent_race_id=anchor["parent_race_id"],
                         split=anchor["split"], reasons=errors)
            if errors:
                rejected.append(entry)
            else:
                relative = Path("samples") / anchor["split"] / aid / f"{name}.npz"
                save_dataset(records[name], images[name], output / relative)
                entry.update(path=relative.as_posix(), is_repeat=bool(spec["is_repeat"]))
                accepted.append(entry)
            if name in records:
                records[name]["validation"] = dict(passed=not errors, reasons=errors)
                common.write_json(directory / f"{name}.json", records[name])
        comparison_figure(output, aid, setting["branches"], records, images)
        anchor_reports.append(dict(anchor_id=aid, complete=complete,
                                   shared_rejections=sorted(set(shared)), future_pair_mae=differences,
                                   gameplay_pair_mae=gameplay_differences,
                                   gameplay_crop_yx=[32, 140, 0, 240],
                                   action_effect_visible=any(value > 0 for value in gameplay_differences.values())))
    common.write_json(output / "index.json", accepted)
    with (output / "rejections.jsonl").open("w", encoding="utf-8") as handle:
        for entry in rejected:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    report = dict(
        accepted=len(accepted), accepted_unique=sum(not row["is_repeat"] for row in accepted),
        rejected=len(rejected), failure=failure,
        rejection_counts=dict(Counter(reason for row in rejected for reason in row["reasons"])),
        anchors=anchor_reports, structural_checks_passed=bool(accepted) and not rejected and failure is None,
        live_emulator_verified=False, training_ready=False,
        note="Structural checks do not certify callback semantics. Review live ordering and compare a delayed-read run.",
    )
    report["coverage"] = {
        "by_segment": dict(Counter(anchor["segment"] for anchor in manifest["anchors"])),
        "accepted_by_mask": dict(Counter(
            row["branch_id"].split("_")[1] for row in accepted if not row["is_repeat"])),
        "accepted_by_split": dict(Counter(row["split"] for row in accepted)),
    }
    report["pilot_scope_met"] = (report["structural_checks_passed"]
                                 and len(anchor_reports) == 10 and manifest["horizon"] == 60
                                 and set(manifest["actions"]) == {1, 33, 17})
    common.write_json(output / "report.json", report)
    manifest["status"] = "captured_needs_live_review" if report["structural_checks_passed"] else "rejected_or_partial"
    common.write_json(output / "manifest.json", manifest)
    return report


def collect_dataset(manifest, output, timeout=60, connect_timeout=300):
    """Run scheduled branches in Lua; Python only receives completed records."""
    output = Path(output)
    records, references, failure = {}, {}, None
    connected, phase = False, "listen"
    expected = {(anchor["id"], branch["id"]) for anchor in manifest["settings"]["anchors"]
                for branch in anchor["branches"]}
    anchor_ids = {anchor["id"] for anchor in manifest["settings"]["anchors"]}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.bind(("127.0.0.1", manifest["settings"]["port"]))
            server.listen(1)
            server.settimeout(connect_timeout)
            manifest["settings"]["port"] = server.getsockname()[1]
            common.write_json(output / "manifest.json", manifest)
            script = probe.generate_lua(manifest["settings"], output)
            print(f"In a separate mGBA session, load the ROM and then Tools > Scripting > {script}", flush=True)
            print("Or paste this into the mGBA Lua console and click Run:", flush=True)
            print(f"dofile({json.dumps(script.as_posix(), ensure_ascii=False)})", flush=True)
            print(f"Waiting up to {connect_timeout:g}s for the NEW branch_probe.lua on port "
                  f"{manifest['settings']['port']}; state_reader.lua cannot collect branches.", flush=True)
            print("Resume emulation; do not press game keys or load/reset the game.", flush=True)
            phase = "wait_connection"
            connection, _ = server.accept()
            connected, phase = True, "wait_first_record"
            print("mGBA connected. Waiting for the first record; resume emulation now.", flush=True)
            with connection:
                connection.settimeout(timeout)
                for record in probe.receive_json_lines(connection, manifest["read_delay_seconds"]):
                    phase = "receive_records"
                    if record["type"] == "error":
                        raise RuntimeError(record["reason"])
                    if record["type"] == "done":
                        break
                    aid = record["anchor_id"]
                    if aid not in anchor_ids:
                        raise ValueError("Unexpected anchor ID")
                    if record["type"] == "anchor":
                        if aid in references:
                            raise ValueError("Duplicate anchor record")
                        references[aid] = record
                        name = "anchor_record"
                        print(f"Captured anchor {aid}", flush=True)
                    elif record["type"] == "pair":
                        key = (aid, record["branch_id"])
                        if key not in expected or key in records:
                            raise ValueError("Unexpected/duplicate branch ID")
                        records[key] = record
                        name = record["branch_id"] + "_raw"
                        print(f"Captured {aid}/{record['branch_id']}", flush=True)
                    else:
                        raise ValueError("Unknown message type")
                    common.write_json(output / "raw" / aid / f"{name}.json", record)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, KeyboardInterrupt) as error:
        failure = str(error) or type(error).__name__
        if isinstance(error, TimeoutError):
            if not connected:
                failure = (f"No mGBA connection within {connect_timeout:g}s. Start a new run "
                           "and load its branch_probe.lua while Python is waiting.")
            else:
                failure = (f"mGBA connected but no complete record arrived for {timeout:g}s. "
                           "Check emulator pause state and the Lua console.")
    report = finalize_dataset(output, manifest, records, references, failure)
    report.update(connection_established=connected, failure_stage=phase if failure else None)
    common.write_json(output / "report.json", report)
    return report


def compare_runs(first, second):
    """Compare accepted data from normal/slow receiving, ignoring restore epochs."""
    first, second = Path(first), Path(second)
    manifests = [json.loads((path / "manifest.json").read_text(encoding="utf-8")) for path in (first, second)]
    differences = []
    for field in ("dataset_version", "fps", "horizon", "button_bits", "actions", "race_splits"):
        if manifests[0][field] != manifests[1][field]:
            differences.append(f"manifest:{field}")
    identities = [{row["anchor_id"]: (row["state_sha256"], row["parent_race_id"], row["split"])
                   for row in manifest["anchors"]} for manifest in manifests]
    if identities[0] != identities[1]:
        differences.append("anchor_identity")
    indexes = [json.loads((path / "index.json").read_text(encoding="utf-8")) for path in (first, second)]
    rows = [{(row["anchor_id"], row["branch_id"]): row for row in index} for index in indexes]
    if not rows[0] or rows[0].keys() != rows[1].keys():
        differences.append("sample_set")
    for key in rows[0].keys() & rows[1].keys():
        with np.load(first / rows[0][key]["path"], allow_pickle=False) as a, np.load(
                second / rows[1][key]["path"], allow_pickle=False) as b:
            for field in ("image_t", "image_target", "frame_t", "frame_target", "effective_mask", "held_updates"):
                if not np.array_equal(a[field], b[field]):
                    differences.append(f"{'/'.join(key)}:{field}")
    for path in (first, second):
        report = json.loads((path / "report.json").read_text(encoding="utf-8"))
        if not report["structural_checks_passed"]:
            differences.append(f"incomplete_run:{path.name}")
    delayed = manifests[0]["read_delay_seconds"] != manifests[1]["read_delay_seconds"]
    return dict(identical=not differences, delay_exercised=delayed,
                delay_check_passed=not differences and delayed, differences=differences,
                compared_samples=len(rows[0].keys() & rows[1].keys()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anchors", type=Path, help="JSON anchor manifest (paths relative to manifest)")
    parser.add_argument("--num-anchors", type=int, default=10)
    parser.add_argument("--horizon", type=int, default=60)
    parser.add_argument("--actions", nargs="+", default=["A", "A+Left", "A+Right"])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--connect-timeout", type=float, default=300,
                        help="Seconds to load Lua and establish TCP (default: 300; max: 600)")
    parser.add_argument("--read-delay", type=float, default=0)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--compare-runs", nargs=2, type=Path, metavar=("NORMAL", "SLOW"))
    args = parser.parse_args(argv)
    if args.compare_runs:
        try:
            result = compare_runs(*args.compare_runs)
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.error(f"Cannot compare runs: {error}")
        common.write_json(args.compare_runs[1] / "delay_comparison.json", result)
        print(json.dumps(result, indent=2))
        return 0 if result["delay_check_passed"] else 1
    if not args.anchors:
        parser.error("--anchors is required for collection")
    if (not 0 <= args.read_delay <= 5 or not 0 < args.timeout <= 60
            or not 0 < args.connect_timeout <= 600 or not 0 <= args.port <= 65535):
        parser.error("read-delay: 0..5; timeout: (0,60]; connect-timeout: (0,600]; port: 0..65535")
    try:
        anchors, splits = load_anchors(args.anchors, args.num_anchors, args.seed, args.prepare_only)
        actions = [action_mask(value) for value in args.actions]
        output = (args.output or PREDICTION_DIR / "prediction_data" /
                  datetime.now().strftime("%Y%m%d_%H%M%S_%f")).resolve()
        manifest = prepare_collection(anchors, actions, args.horizon, output, args.seed,
                                      splits, args.port, args.read_delay)
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
    print(f"Output: {output}", flush=True)
    if args.prepare_only:
        print("Prepared scripts/metadata only. No emulator connected and no samples collected.")
        return 0
    report = collect_dataset(manifest, output, args.timeout, args.connect_timeout)
    print(json.dumps(report, indent=2))
    return 0 if report["structural_checks_passed"] else 1
