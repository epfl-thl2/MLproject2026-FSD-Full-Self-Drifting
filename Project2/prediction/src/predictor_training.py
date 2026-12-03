"""Train/evaluate future frames with race isolation and an explicit fit-only pilot."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import random
import shutil
import time

import numpy as np
from PIL import Image, ImageDraw
import torch
from torch.nn import functional as F

from .frame_predictor import BUTTON_BITS, MODEL_VERSION, FramePredictor, encode_mask, load_predictor


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_pairs(roots, fit_only=False):
    """Validate NPZ metadata against its accepted index; drop diagnostic repeats."""
    samples, sources, races, identities, images, states, excluded = [], [], {}, set(), {}, {}, 0
    for root in roots:
        root = Path(root).resolve()
        manifest, report, index = [read_json(root / name) for name in ("manifest.json", "report.json", "index.json")]
        if not report["structural_checks_passed"] or report["rejected"] or report["failure"]:
            raise ValueError(f"Collection has failed structural checks: {root}")
        if not report["training_ready"] and not fit_only:
            raise ValueError("Collection is not certified training_ready; use --fit-only solely for a diagnostic fitting run")
        if manifest["horizon"] != 60 or manifest["image_shape"] != [160, 240]:
            raise ValueError("Expected native grayscale frames with horizon=60")
        if any(manifest["button_bits"][name] != bit for name, bit in BUTTON_BITS.items()):
            raise ValueError("Button mapping differs from the predictor")
        anchors = {a["anchor_id"]: a for a in manifest["anchors"]}
        source = {"root": str(root), "files": {name: sha256(root / name) for name in
                  ("manifest.json", "report.json", "index.json")}, "samples": []}
        for row in index:
            if row["reasons"]:
                raise ValueError("Rejected entry in accepted index")
            path = (root / row["path"]).resolve()
            if not path.is_relative_to(root):
                raise ValueError("Sample escapes collection directory")
            with np.load(path, allow_pickle=False) as data:
                for name in ("anchor_id", "branch_id", "parent_race_id", "split", "is_repeat"):
                    if data[name].item() != row[name]:
                        raise ValueError(f"Index/NPZ mismatch: {name}: {path}")
                mask = int(data["effective_mask"])
                action = encode_mask(mask)
                if (int(data["horizon"]) != 60 or int(data["held_updates"]) != 60
                        or int(data["frame_target"]) - int(data["frame_t"]) != 60
                        or int(data["requested_mask"]) != mask
                        or data["dataset_version"].item() != manifest["dataset_version"]
                        or abs(float(data["fps"]) - float(manifest["fps"])) > 1e-6
                        or mask not in manifest["actions"]):
                    raise ValueError(f"Invalid action/frame interval: {path}")
                x, y = data["image_t"].copy(), data["image_target"].copy()
                if any(a.shape != (160, 240) or a.dtype != np.uint8 for a in (x, y)):
                    raise ValueError(f"Invalid image shape/dtype: {path}")
            if row["is_repeat"]:
                excluded += 1
                continue
            anchor = anchors[row["anchor_id"]]
            race, split = row["parent_race_id"], row["split"]
            if split not in ("train", "val", "test"):
                raise ValueError("Invalid split")
            if (anchor["parent_race_id"] != race or anchor["split"] != split
                    or manifest["race_splits"][race] != split):
                raise ValueError("Manifest/index race mismatch")
            if race in races and races[race] != split:
                raise ValueError(f"Race leakage across splits: {race}")
            races[race] = split
            state_hash = anchor["state_sha256"]
            if not isinstance(state_hash, str) or not state_hash:
                raise ValueError("Missing source state identity")
            if state_hash in states and states[state_hash] != split:
                raise ValueError("Source state leakage across splits")
            states[state_hash] = split
            identity = (anchor["state_sha256"], mask)
            if identity in identities:
                raise ValueError("Duplicate source state/action across datasets (do not train on delayed/repeat runs)")
            identities.add(identity)
            image_digest = hashlib.sha256(x.tobytes()).hexdigest()
            if image_digest in images and images[image_digest] != split:
                raise ValueError("Identical input image appears across splits")
            images[image_digest] = split
            samples.append(dict(row, mask=mask, x=x, y=y, action=action))
            source["samples"].append({"path": row["path"], "sha256": sha256(path)})
        sources.append(source)
    if not samples or not any(row["split"] == "train" for row in samples):
        raise ValueError("No non-repeat training pairs")
    if not fit_only and not any(row["split"] == "val" for row in samples):
        raise ValueError("A separate validation race is required; use --fit-only for the single-race pilot")
    return samples, {"collections": sources, "races": races, "excluded_repeats": excluded}


def tensors(rows, device):
    x = torch.from_numpy(np.stack([r["x"] for r in rows])).to(device).float()[:, None] / 255
    y = torch.from_numpy(np.stack([r["y"] for r in rows])).to(device).float()[:, None] / 255
    a = torch.from_numpy(np.stack([r["action"] for r in rows])).to(device)
    return x, a, y


def ssim_per_image(x, y):
    """11x11 Gaussian sigma=1.5, valid pixels, population covariance, range=1."""
    c = torch.arange(11, dtype=x.dtype, device=x.device) - 5
    g = torch.exp(-c.square() / (2 * 1.5 ** 2))
    g = g / g.sum()
    kernel = (g[:, None] * g[None, :])[None, None]
    mx, my = F.conv2d(x, kernel), F.conv2d(y, kernel)
    vx = (F.conv2d(x * x, kernel) - mx.square()).clamp_min(0)
    vy = (F.conv2d(y * y, kernel) - my.square()).clamp_min(0)
    cov = F.conv2d(x * y, kernel) - mx * my
    score = ((2 * mx * my + 0.01 ** 2) * (2 * cov + 0.03 ** 2)
             / ((mx.square() + my.square() + 0.01 ** 2) * (vx + vy + 0.03 ** 2)))
    return score.mean((1, 2, 3))


def image_metrics(pred, target):
    return {"mae_255": (pred - target).abs().mean((1, 2, 3)) * 255,
            "ssim": ssim_per_image(pred, target),
            "gameplay_mae_255": (pred[:, :, 32:140] - target[:, :, 32:140]).abs().mean((1, 2, 3)) * 255,
            "gameplay_ssim": ssim_per_image(pred[:, :, 32:140], target[:, :, 32:140])}


@torch.inference_mode()
def evaluate(model, rows, device, batch_size):
    model.eval()
    per_sample, predictions = [], []
    for start in range(0, len(rows), batch_size):
        batch = rows[start:start + batch_size]
        x, a, y = tensors(batch, device)
        pred = model(x, a)
        metrics = {"predictor": image_metrics(pred, y), "copy_current": image_metrics(x, y)}
        values = {kind: {k: v.cpu().tolist() for k, v in result.items()} for kind, result in metrics.items()}
        for i, row in enumerate(batch):
            per_sample.append({"anchor_id": row["anchor_id"], "mask": row["mask"],
                               "parent_race_id": row["parent_race_id"],
                               **{kind: {k: v[i] for k, v in result.items()} for kind, result in values.items()}})
        predictions.extend(pred[:, 0].cpu().numpy())
    means = {kind: {k: float(np.mean([r[kind][k] for r in per_sample])) for k in per_sample[0][kind]}
             for kind in ("predictor", "copy_current")}
    return {"samples": len(rows), **means}, per_sample, np.stack(predictions)


def figures(output, rows, predictions):
    """Fixed evenly spaced cases, plus separately labelled worst training/eval cases."""
    errors = np.abs(predictions * 255 - np.stack([r["y"] for r in rows])).mean((1, 2))
    selections = {"comparison": np.unique(np.linspace(0, len(rows) - 1, min(8, len(rows)), dtype=int)),
                  "worst_cases": np.argsort(-errors)[:min(8, len(rows))]}
    for name, selected in selections.items():
        canvas = Image.new("RGB", (960, 190 * len(selected) + 24), "white")
        draw = ImageDraw.Draw(canvas)
        for column, text in enumerate(("Current (= copy baseline)", "True future: +60 frames", "Predicted future", "Absolute error (0..255)")):
            draw.text((column * 240 + 3, 5), text, fill="black")
        for k, i in enumerate(selected):
            r = rows[i]
            pred = np.clip(np.rint(predictions[i] * 255), 0, 255).astype(np.uint8)
            err = np.abs(pred.astype(np.int16) - r["y"].astype(np.int16)).astype(np.uint8)
            top = 24 + k * 190
            draw.text((3, top), f"{r['split']} {r['anchor_id']} mask={r['mask']} MAE={errors[i]:.2f}", fill="black")
            for col, im in enumerate((r["x"], r["y"], pred, err)):
                canvas.paste(Image.fromarray(im).convert("RGB"), (col * 240, top + 22))
        canvas.save(output / f"{name}.png")


def train(args):
    samples, provenance = load_pairs(args.data, args.fit_only)
    groups = {s: [r for r in samples if r["split"] == s] for s in ("train", "val", "test")}
    if args.fit_only and (groups["val"] or groups["test"]):
        raise ValueError("Fit-only pilot must contain train samples only; do not turn held-out races into training data")
    if args.device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA requested but unavailable")
    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else ("cpu" if args.device == "auto" else args.device)
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    model = FramePredictor(args.width).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, args.epochs, eta_min=args.lr / 10)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    source_dir = output / "source"
    source_dir.mkdir()
    for name in ("frame_predictor.py", "predictor_training.py"):
        shutil.copy2(Path(__file__).with_name(name), source_dir / name)
    masks = sorted({r["mask"] for r in groups["train"]})
    if any(r["mask"] not in masks for r in samples):
        raise ValueError("Held-out data contains actions without training coverage")
    metadata = {"model_version": MODEL_VERSION, "width": args.width, "button_bits": BUTTON_BITS,
                "supported_masks": masks, "image_shape": [160, 240], "horizon": 60,
                "fps": read_json(args.data[0] / "manifest.json")["fps"],
                "preprocessing": "(77*R+150*G+29*B)>>8; uint8/255; full native frame including HUD",
                "fit_only": args.fit_only, "selection_metric": "train_mae_255" if args.fit_only else "val_mae_255"}
    config = {**metadata, "seed": args.seed, "epochs": args.epochs, "batch_size": args.batch_size,
              "learning_rate": args.lr, "loss": "full-frame L1", "optimizer": "Adam",
              "device": device, "device_name": torch.cuda.get_device_name() if device == "cuda" else platform.processor(),
              "python": platform.python_version(), "torch": str(torch.__version__), "numpy": np.__version__,
              "cuda_runtime": torch.version.cuda, "parameters": sum(p.numel() for p in model.parameters()),
              "counts_by_split": {s: len(rows) for s, rows in groups.items()},
              "counts_by_action": dict(Counter(r["mask"] for r in samples)),
              "provenance": provenance, "generalization_evaluated": False,
              "note": "Fit-only numbers measure training fit, not held-out quality. A-only cannot establish action conditioning."}
    write_json(output / "run.json", config)
    best, best_epoch, started = float("inf"), 0, time.perf_counter()
    selection = groups["train"] if args.fit_only else groups["val"]
    with (output / "history.jsonl").open("w", encoding="utf-8") as history:
        for epoch in range(1, args.epochs + 1):
            model.train()
            order = torch.randperm(len(groups["train"])).tolist()
            total = 0.0
            for start in range(0, len(order), args.batch_size):
                batch = [groups["train"][i] for i in order[start:start + args.batch_size]]
                x, action, target = tensors(batch, device)
                optimizer.zero_grad(set_to_none=True)
                loss = F.l1_loss(model(x, action), target)
                if not torch.isfinite(loss):
                    raise ValueError("Non-finite training loss")
                loss.backward()
                optimizer.step()
                total += float(loss.detach()) * len(batch)
            scheduler.step()
            row = {"epoch": epoch, "train_batch_l1": total / len(order), "seconds": time.perf_counter() - started}
            if epoch == 1 or epoch % args.evaluate_every == 0 or epoch == args.epochs:
                result, _, _ = evaluate(model, selection, device, args.batch_size)
                score = result["predictor"]["mae_255"]
                row["selection_metrics"] = result
                if score < best:
                    best, best_epoch = score, epoch
                    torch.save({**metadata, "epoch": epoch, "state_dict": model.state_dict()}, output / "best.pt")
                print(f"epoch={epoch}/{args.epochs} {metadata['selection_metric']}={score:.3f} "
                      f"copy={result['copy_current']['mae_255']:.3f} elapsed={row['seconds']:.1f}s", flush=True)
            history.write(json.dumps(row) + "\n")
            history.flush()
    torch.save({**metadata, "epoch": args.epochs, "state_dict": model.state_dict()}, output / "last.pt")
    model, _ = load_predictor(output / "best.pt", device)
    results = {"fit_only": args.fit_only, "generalization_evaluated": not args.fit_only,
               "action_conditioning_evaluated": False, "best_epoch": best_epoch,
               "selection_metric": metadata["selection_metric"], "gameplay_crop_yx": [32, 140, 0, 240],
               "mae_units": "0..255 grayscale; lower is better", "ssim": "Gaussian11 sigma1.5 valid, population covariance, data_range1; higher is better",
               "training_seconds": time.perf_counter() - started, "splits": {}}
    for split, rows in groups.items():
        if not rows:
            continue
        directory = output / split
        directory.mkdir()
        metrics, per_sample, predictions = evaluate(model, rows, device, args.batch_size)
        results["splits"][split] = metrics
        write_json(directory / "per_sample.json", per_sample)
        np.savez_compressed(directory / "predictions.npz", predicted=predictions,
                            anchor_id=np.asarray([r["anchor_id"] for r in rows]),
                            masks=np.asarray([r["mask"] for r in rows]))
        figures(directory, rows, predictions)
    write_json(output / "metrics.json", results)
    print(json.dumps(results, indent=2), flush=True)
    print(f"Saved checkpoint: {output / 'best.pt'}", flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fit-only", action="store_true", help="Explicit diagnostic training fit; no generalization claim")
    parser.add_argument("--epochs", type=int, default=250)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--width", type=int, default=16)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--evaluate-every", type=int, default=10)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args(argv)
    if min(args.epochs, args.batch_size, args.width, args.evaluate_every, args.lr) <= 0:
        parser.error("Training settings must be positive")
    try:
        return train(args)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
