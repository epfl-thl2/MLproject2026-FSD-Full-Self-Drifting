"""Auditable current/predicted/true-future comparison using one frozen v8.

Scores measure fidelity to v8, not driving safety or benefit to a human player.
All image metrics and v8 inputs use the same rounded native uint8 predictions.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw
import torch

from Project2.SupervisedLearning.src import model as policy_model
from . import branch_probe
from .frame_predictor import load_predictor
from .predictor_losses import ROAD_ROI
from .predictor_training import load_pairs, read_json, write_json, sha256, tensors, ssim_per_image

from .predictor_selection import MASKS, LABELS, policy_metrics


def digest_image(image):
    return hashlib.sha256(image.tobytes()).hexdigest()


def audit_pairs(roots, rows):
    """Recheck raw per-update evidence and images, not just the exported index."""
    lookup, reviews = {}, []
    for root in roots:
        root = Path(root).resolve()
        manifest, report = read_json(root / "manifest.json"), read_json(root / "report.json")
        reviews.append(dict(root=str(root), source_rejection_counts=report.get("rejection_counts", {}),
                            source_rejected=report["rejected"],
                            live_emulator_verified=report.get("live_emulator_verified", False),
                            training_ready=report.get("training_ready", False)))
        for anchor in manifest["anchors"]:
            key = (anchor["parent_race_id"], anchor["anchor_id"])
            if key in lookup:
                raise ValueError("Duplicate anchor identity across collections")
            lookup[key] = root, anchor
    evidence = []
    for row in rows:
        root, anchor = lookup[(row["parent_race_id"], row["anchor_id"])]
        directory = root / "raw" / row["anchor_id"]
        raw_path = directory / (row["branch_id"] + ".json")
        pair = read_json(raw_path)
        if pair['anchor_id'] != row['anchor_id'] or pair['branch_id'] != row['branch_id']:
            raise ValueError('Raw evidence belongs to a different anchor/branch')
        images = branch_probe.read_images(directory, row["branch_id"])
        reasons = branch_probe.validate_pair(pair, images, 60)
        if reasons:
            raise ValueError(f"Invalid raw evidence {raw_path}: {reasons}")
        if pair["requested_mask"] != row["mask"] or not all(
                np.array_equal(a, b) for a, b in zip(images, (row["x"], row["y"]))):
            raise ValueError(f"NPZ/raw image or action mismatch: {raw_path}")
        with np.load(root / row["path"], allow_pickle=False) as data:
            if (int(data["frame_t"]) != pair["start"]["frame"]
                    or int(data["frame_target"]) != pair["target"]["frame"]
                    or int(data["generation"]) != pair["start"]["generation"]):
                raise ValueError("NPZ/raw frame or generation mismatch")
        row.update(frame_t=pair["start"]["frame"], frame_target=pair["target"]["frame"],
                   state_sha256=anchor["state_sha256"], input_sha256=digest_image(row["x"]),
                   speed_raw=pair["start"]["telemetry"]["speed"])
        evidence.append(dict(path=str(raw_path), sha256=sha256(raw_path)))
    return evidence, reviews


def fitting_identities(run_path):
    """Read hash-bound training provenance to detect renamed race/state/image leaks."""
    run = read_json(run_path)
    races, states, images = set(), set(), set()
    for collection in run["provenance"]["collections"]:
        root = Path(collection["root"])
        for filename, digest in collection["files"].items():
            if sha256(root / filename) != digest:
                raise ValueError(f"Training provenance changed: {root / filename}")
        manifest = read_json(root / "manifest.json")
        anchors = {a["anchor_id"]: a for a in manifest["anchors"]}
        for sample in collection["samples"]:
            path = root / sample["path"]
            if sha256(path) != sample["sha256"]:
                raise ValueError(f"Training sample changed: {path}")
            if 'target_rgb' in sample:
                rgb_path = (root / sample['target_rgb']).resolve()
                if not rgb_path.is_relative_to(root.resolve()) or sha256(rgb_path) != sample['target_rgb_sha256']:
                    raise ValueError('Training target RGB changed or escaped collection')
            with np.load(path, allow_pickle=False) as data:
                if data["split"].item() not in ("train", "val"):
                    continue
                races.add(data["parent_race_id"].item())
                states.add(anchors[data["anchor_id"].item()]["state_sha256"])
                images.add(digest_image(data["image_t"]))
    if not races:
        raise ValueError("No fitting races in training provenance")
    return races, states, images


def check_holdout(rows, identities):
    races, states, images = identities
    for row in rows:
        for value, known, label in ((row["parent_race_id"], races, "race"),
                                    (row["state_sha256"], states, "source state"),
                                    (row["input_sha256"], images, "input image")):
            if value in known:
                raise ValueError(f"Held-out leakage: {label}; use --split train --diagnostic for fitting analysis")


def uint8_metrics(pred, target):
    y0, y1, x0, x1 = ROAD_ROI
    return {"mae_255": (pred - target).abs().mean((1, 2, 3)),
            "ssim": ssim_per_image(pred, target, data_range=255),
            "road_mae_255": (pred[:, :, y0:y1, x0:x1] - target[:, :, y0:y1, x0:x1]).abs().mean((1, 2, 3)),
            "road_ssim": ssim_per_image(pred[:, :, y0:y1, x0:x1], target[:, :, y0:y1, x0:x1], data_range=255)}


def summarize(records):
    result = {"n": len(records), "races": len({r["parent_race_id"] for r in records}),
              "anchors": len({r["state_sha256"] for r in records})}
    nonoverlapping = 0
    for race in {r['parent_race_id'] for r in records}:
        previous_end = -1
        for row in sorted((r for r in records if r['parent_race_id'] == race), key=lambda r: r['frame_t']):
            if row['frame_t'] >= previous_end:
                nonoverlapping += 1
                previous_end = row['frame_target']
    result['max_nonoverlapping_windows'] = nonoverlapping
    truth = [r["v8_true_future"] for r in records]
    for kind in ("copy_current", "predictor"):
        result[kind] = dict(policy=policy_metrics(truth, [r[kind]["v8_action"] for r in records]),
                            image={key: float(np.mean([r[kind][key] for r in records]))
                                   for key in ("mae_255", "ssim", "road_mae_255", "road_ssim")})
    base, pred = result["copy_current"], result["predictor"]
    result["delta_predictor_minus_baseline"] = {
        **{k: pred["image"][k] - base["image"][k] for k in base["image"]},
        "agreement_pp": 100 * (pred["policy"]["agreement"] - base["policy"]["agreement"]),
        "by_target_action_pp": {k: (100 * (pred["policy"]["by_target_action"][k]["agreement"] - v["agreement"])
                                      if v["n"] else None) for k, v in base["policy"]["by_target_action"].items()},
        "missed_turns": pred["policy"]["missed_turns"] - base["policy"]["missed_turns"]}
    result["paired_helped"] = sum(r["copy_current"]["v8_action"] != r["v8_true_future"] == r["predictor"]["v8_action"] for r in records)
    result["paired_harmed"] = sum(r["copy_current"]["v8_action"] == r["v8_true_future"] != r["predictor"]["v8_action"] for r in records)
    return result


def figures(output, rows, records, predictions):
    roi = Image.fromarray(rows[0]["x"]).convert("RGB")
    y0, y1, x0, x1 = ROAD_ROI
    ImageDraw.Draw(roi).rectangle((x0, y0, x1 - 1, y1 - 1), outline="red", width=2)
    roi.resize((720, 480), Image.Resampling.NEAREST).save(output / "road_roi.png")
    low_error = float(np.quantile([r["predictor"]["mae_255"] for r in records], .25))
    cases = {"turn_helped": [], "turn_harmed": [], "low_error_missed_turn": [], "blur_candidate_correct_turn": []}
    for i, (r, pred) in enumerate(zip(records, predictions)):
        truth, base, estimate = r["v8_true_future"], r["copy_current"]["v8_action"], r["predictor"]["v8_action"]
        if truth == 1:
            continue
        if base != truth == estimate: cases["turn_helped"].append(i)
        if base == truth != estimate: cases["turn_harmed"].append(i)
        if estimate == 1 and r["predictor"]["mae_255"] <= low_error: cases["low_error_missed_turn"].append(i)
        def energy(im):
            im = im[y0:y1, x0:x1].astype(np.float32)
            return float(np.abs(np.diff(im, axis=0)).mean() + np.abs(np.diff(im, axis=1)).mean())
        if estimate == truth and energy(pred) < .75 * energy(rows[i]["y"]):
            cases["blur_candidate_correct_turn"].append(i)
    selected = [(name, indexes[0]) for name, indexes in cases.items() if indexes]
    selected += [("fixed_coverage", int(i)) for i in np.unique(np.linspace(0, len(rows) - 1, min(6, len(rows)), dtype=int))]
    canvas = Image.new("RGB", (960, len(selected) * 210 + 24), "white")
    draw = ImageDraw.Draw(canvas)
    for col, text in enumerate(("Current / baseline", "True +60", "Predicted +60", "Absolute error 0..255")):
        draw.text((col * 240 + 3, 4), text, fill="black")
    for k, (name, i) in enumerate(selected):
        r, row, pred = records[i], rows[i], predictions[i]
        top = k * 210 + 24
        draw.text((3, top), f"{name}: {row['split']} {row['anchor_id']} {r['frame_t']}->{r['frame_target']} held={row['mask']}", fill="black")
        labels = [LABELS[MASKS.index(x)] for x in (r["copy_current"]["v8_action"], r["v8_true_future"], r["predictor"]["v8_action"])]
        draw.text((3, top + 15), f"v8 current/true/pred={labels}; prediction MAE={r['predictor']['mae_255']:.2f}", fill="black")
        error = np.abs(pred.astype(np.int16) - row["y"].astype(np.int16)).astype(np.uint8)
        for col, im in enumerate((row["x"], row["y"], pred, error)):
            canvas.paste(Image.fromarray(im).convert("RGB"), (240 * col, top + 36))
    canvas.save(output / "cases.png")
    return {"available_case_indices": cases, "low_error_threshold_mae_255": low_error,
            "blur_candidate_rule": "road gradient magnitude < .75 * target; requires visual review"}


def write_report(output, report):
    score = report["overall"]
    counts = score["predictor"]["policy"]["by_target_action"]
    lines = ["# Frozen v8 future-action evaluation", "", f"Mode: **{report['mode']}**. Held out: {report['held_out']}.",
             "", "Measures agreement with v8, not human driving benefit. No steering limiter is applied offline.",
             "", f"Samples={score['n']}; source races={score['races']}; unique savestates={score['anchors']} (nearby states can overlap).",
             f"Maximum temporally nonoverlapping windows={score['max_nonoverlapping_windows']}; this is not statistical independence between nearby road situations.",
             "", f"Road ROI y0,y1,x0,x1={list(ROAD_ROI)}. Fixed central near-road crop; incomplete road coverage. Predictions rounded to uint8 before both metrics and v8.",
             "", "![ROI](road_roi.png)", "",
             f"| Method | MAE n={score['n']} | SSIM | Road MAE | Road SSIM | Agreement n={score['n']} | Left n={counts['A+Left']['n']} | Right n={counts['A+Right']['n']} |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    def pct(value): return "no samples" if value is None else f"{100 * value:.2f}%"
    for name in ("copy_current", "predictor"):
        item = score[name]
        metrics = [f"{v:.4f}" for v in item["image"].values()]
        rates = [pct(item["policy"]["agreement"])] + [pct(item["policy"]["by_target_action"][k]["agreement"]) for k in LABELS[1:]]
        lines.append("| " + " | ".join([name, *metrics, *rates]) + " |")
    delta = score["delta_predictor_minus_baseline"]
    dp = lambda v: "no samples" if v is None else f"{v:+.2f} pp"
    lines.append("| pred - baseline | " + " | ".join([*[f"{delta[k]:+.4f}" for k in ("mae_255", "ssim", "road_mae_255", "road_ssim")], dp(delta["agreement_pp"]), *[dp(delta["by_target_action_pp"][k]) for k in LABELS[1:]]]) + " |")
    for name in ("copy_current", "predictor"):
        p = score[name]["policy"]
        lines += ["", f"## {name}: confusion (rows=true future, columns=estimated)", "", "| True / estimated | A | A+Left | A+Right |", "|---|---:|---:|---:|"]
        for label, row in zip(LABELS, p["confusion"]): lines.append(f"| {label} | " + " | ".join(map(str, row)) + " |")
        lines += ["", f"Turn samples={p['turn_n']}; missed turns (predicted A)={p['missed_turns']}; opposite turns={p['opposite_turns']}."]
    lines += ["", "## Per race", "", "| Race | Samples | Copy agreement | Predictor agreement | Delta pp |", "|---|---:|---:|---:|---:|"]
    for race, s in report["per_race"].items():
        lines.append(f"| {race} | {s['n']} | {pct(s['copy_current']['policy']['agreement'])} | {pct(s['predictor']['policy']['agreement'])} | {dp(s['delta_predictor_minus_baseline']['agreement_pp'])} |")
    lines += ["", "## Cases", "", "Absent categories are listed in report.json; gradient-based blur candidates require visual review.", "", "![Four-column cases](cases.png)", "", "Full split/filter counts, per-race turning subsets, provenance and review status: [report.json](report.json). Individual frame/actions: [per_sample.json](per_sample.json).", "", "Collection certification flags are preserved. This report does not promote structurally valid data to training_ready or certify live callback semantics."]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


@torch.inference_mode()
def evaluate(args):
    if args.split != "test" and not args.diagnostic:
        raise ValueError("Non-test evaluation requires --diagnostic")
    torch.set_num_threads(4)
    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else ("cpu" if args.device == "auto" else args.device)
    samples, provenance = load_pairs(args.data, fit_only=True, require_train=False)
    rows = [r for r in samples if r["split"] == args.split]
    if not rows:
        raise ValueError(f"No {args.split} samples")
    if any(r["mask"] != 1 for r in rows):
        raise ValueError("Round-one evaluation requires A-only pairs")
    evidence, reviews = audit_pairs(args.data, rows)
    run_path = args.training_run or args.checkpoint.parent / "run.json"
    if run_path.resolve() != (args.checkpoint.parent / 'run.json').resolve():
        raise ValueError('Keep the original run.json beside its checkpoint; alternate training provenance is not accepted')
    identities = fitting_identities(run_path)
    if args.split == "test": check_holdout(rows, identities)
    predictor, meta = load_predictor(args.checkpoint, device)
    if 1 not in meta["supported_masks"]: raise ValueError("Predictor has no A coverage")
    policy, class_masks, payload = policy_model.load_checkpoint(args.policy_checkpoint, device)
    if set(class_masks) != set(MASKS) or payload.get("normalization") != "uint8_div_255":
        raise ValueError("Expected frozen three-action v8 with uint8_div_255")
    for p in policy.parameters(): p.requires_grad_(False)
    hashes = dict(predictor=sha256(args.checkpoint), policy=sha256(args.policy_checkpoint), training_run=sha256(run_path))
    selected_policy = read_json(run_path).get('selection_policy')
    if selected_policy and selected_policy['sha256'] != hashes['policy']:
        raise ValueError('Evaluation must use the same frozen policy as validation selection')
    records, predictions = [], []
    for start in range(0, len(rows), args.batch_size):
        batch = rows[start:start + args.batch_size]
        x, a, y = tensors(batch, device)
        pred = predictor(x, a)
        if not torch.isfinite(pred).all(): raise ValueError("Non-finite prediction")
        images = {"copy_current": np.stack([r["x"] for r in batch]), "true_future": np.stack([r["y"] for r in batch]),
                  "predictor": pred[:, 0].mul(255).round().clamp(0, 255).byte().cpu().numpy()}
        actions = {kind: np.asarray(class_masks)[policy_model.logits_on_frames(policy, frames).argmax(1).cpu().numpy()].tolist() for kind, frames in images.items()}
        target = torch.from_numpy(images["true_future"]).to(device).float()[:, None]
        metrics = {kind: {k: v.cpu().tolist() for k, v in uint8_metrics(torch.from_numpy(images[kind]).to(device).float()[:, None], target).items()} for kind in ("copy_current", "predictor")}
        for i, row in enumerate(batch):
            records.append({k: row[k] for k in ("anchor_id", "parent_race_id", "state_sha256", "frame_t", "frame_target", "mask", "speed_raw", "split")})
            records[-1].update(v8_true_future=actions["true_future"][i], **{kind: {**{k: v[i] for k, v in values.items()}, "v8_action": actions[kind][i]} for kind, values in metrics.items()})
        predictions.extend(images["predictor"])
    if hashes["policy"] != sha256(args.policy_checkpoint): raise ValueError("Policy checkpoint changed during evaluation")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    case_info = figures(output, rows, records, predictions)
    report = dict(format="premetrics_round1_v1", mode="held-out test" if args.split == "test" else "training/validation diagnostic",
                  held_out=args.split == "test", acceptance_ready=False,
                  note="Independent data and turning gains across races still require review; no human benefit or action-conditioning claim.",
                  roi_yx=list(ROAD_ROI), ssim="Gaussian11 sigma1.5 valid population covariance data_range=255",
                  policy_masks=class_masks, confusion_order=list(LABELS), overall=summarize(records),
                  per_race={race: summarize([r for r in records if r["parent_race_id"] == race]) for race in sorted({r["parent_race_id"] for r in records})},
                  split_counts=dict(Counter(r["split"] for r in samples)),
                  filtering=dict(excluded_repeats=provenance["excluded_repeats"], evaluated=len(rows),
                                 changed_input=0, reset=0, wrong_frame_delta=0, missing_target=0,
                                 note="Fail closed: invalid collection/pair aborts evaluation; source rejection counts below."),
                  collections=reviews, provenance=provenance, raw_evidence=evidence, checkpoint_hashes=hashes,
                  predictor_checkpoint=str(args.checkpoint.resolve()), policy_checkpoint=str(args.policy_checkpoint.resolve()),
                  training_run=str(run_path.resolve()), fitting_races=sorted(identities[0]), cases=case_info)
    write_json(output / "report.json", report)
    write_json(output / "per_sample.json", records)
    np.savez_compressed(output / "predictions.npz", predicted=np.stack(predictions), anchor_id=np.asarray([r["anchor_id"] for r in rows]))
    source = output / "source"
    source.mkdir()
    for path in (Path(__file__), Path(__file__).with_name("predictor_training.py"),
                 Path(__file__).with_name("predictor_losses.py"),
                 Path(__file__).with_name("predictor_selection.py"), Path(policy_model.__file__)):
        shutil.copy2(path, source / path.name)
    write_report(output, report)
    print(f"Saved {report['mode']}: {output / 'report.md'}", flush=True)
    print(report["overall"], flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, nargs="+", required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--policy-checkpoint", type=Path, default=Path(__file__).resolve().parents[2] / "SupervisedLearning/checkpoints/bc_model_v8.pt")
    parser.add_argument("--training-run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "val", "test"), default="test")
    parser.add_argument("--diagnostic", action="store_true")
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args(argv)
    if args.batch_size < 1: parser.error("batch-size must be positive")
    try:
        return evaluate(args)
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
