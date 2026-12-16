"""Milestone 1: does frozen V8 read a rectified camera shot like the digital frame?

Pause mGBA on a frame, save it with Audio/Video > Take screenshot (native 240x160),
photograph the paused screen, click the corners with click_corners, then from
the repository root:

    python -m Project2.vedio_catch.src.compare_v8 --source data/m1/source.png data/m1

Positional arguments are annotation JSON files, folders containing
*_corners.json (or legacy *.corners.json), or glob patterns. For every capture the script reports the
V8 action on the digital source and on the rectified camera frame (for three
samplers: default central footprint, single centre sample, full box), the
pixel error, and the canvas size in camera pixels, and writes a side-by-side
PNG, annotation, rectified preview and summary.json into <camera image name>/
beside the camera image. --out-dir overrides the parent of these folders.
Artifact names use sN_<image name> when sampleN occurs in the camera path
or --sample is supplied.
Logits are compared before the driving SteeringLimiter.

Besides agreement, each variant reports the probability distance (total
variation, 0..1) to the digital frame, and each row the source's confidence
margin (top-1 minus top-2): on borderline frames agreement flips on tiny
changes, so distance and margin are the more stable signals.  --refine aligns
the clicked corners to the source with ECC (see align.py) to separate click
error from capture error; the clicked corners are still what is exported.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

from . import align, annotation, rectify

PROJECT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CHECKPOINT = PROJECT_DIR / "SupervisedLearning" / "checkpoints" / "bc_model_v8.pt"
# (name, footprint, contrast stretch): default central half, single centre
# sample, full box, and the default sampler followed by stretch_contrast.
VARIANTS = (
    ("default", rectify.DEFAULT_FOOTPRINT, False),
    ("point", 0.0, False),
    ("box", 1.0, False),
    ("stretch", rectify.DEFAULT_FOOTPRINT, True),
)
MAIN = VARIANTS[0][0]


def rectify_variant(frame: np.ndarray, corners, footprint: float,
                    stretch: bool) -> np.ndarray:
    gray = rectify.rectify_gray(frame, corners, footprint=footprint)
    return rectify.stretch_contrast(gray) if stretch else gray


def expand_annotations(items: list[str]) -> list[Path]:
    paths: list[Path] = []
    for item in items:
        path = Path(item)
        if path.is_dir():
            paths.extend(sorted(path.rglob("*.corners.json")))
            paths.extend(sorted(path.rglob("*_corners.json")))
        elif any(char in item for char in "*?["):
            paths.extend(Path(match) for match in sorted(glob.glob(item)))
        else:
            paths.append(path)
    unique = list(dict.fromkeys(path.resolve() for path in paths))
    if not unique:
        raise SystemExit("No annotation files found.")
    # A legacy file and its newly exported copy describe the same capture.
    # Prefer the new format so rerunning a folder does not duplicate results.
    captures = {}
    for path in sorted(unique, key=lambda p: p.name.endswith("_corners.json")):
        note = annotation.load_annotation(path)
        source = Path(note["source"]).resolve()
        frame_index = note.get("frame_index")
        if annotation.is_video(source) and frame_index is None:
            frame_index = 0
        captures[(source, frame_index)] = path
    return list(captures.values())


def load_source_gray(path: str | Path) -> np.ndarray:
    """The digital reference frame, converted exactly like the emulator path."""
    image = annotation.read_image(path)
    if image.shape[:2] != rectify.OUTPUT_SHAPE:
        raise SystemExit(
            f"{path} is {image.shape[1]}x{image.shape[0]}; the source must be the "
            "native 240x160 frame (mGBA: Audio/Video > Take screenshot)."
        )
    return rectify.bgr_to_gray(image)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class V8:
    def __init__(self, checkpoint: Path, device: str = "cpu"):
        import torch

        from Project2.SupervisedLearning.src import common, model

        self.torch = torch
        self.model = model
        self.network, masks, payload = model.load_checkpoint(checkpoint, device)
        self.labels = payload.get("class_labels") or [common.mask_label(m) for m in masks]

    def predict(self, frames: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return (class index, softmax probabilities) per uint8 [160,240] frame."""
        with self.torch.no_grad():
            logits = self.model.logits_on_frames(self.network, frames)
            probabilities = self.torch.softmax(logits, dim=1).cpu().numpy()
        return probabilities.argmax(axis=1), probabilities


def labelled(gray: np.ndarray, text: str, zoom: int = 3) -> np.ndarray:
    tile = cv2.resize(gray, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
    tile = cv2.cvtColor(tile, cv2.COLOR_GRAY2BGR)
    cv2.rectangle(tile, (0, 0), (tile.shape[1], 24), (0, 0, 0), -1)
    cv2.putText(tile, text, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (255, 255, 255), 1, cv2.LINE_AA)
    return tile


def probability_distance(p: np.ndarray, q: np.ndarray) -> float:
    """Total variation distance between two class distributions, 0..1."""
    return float(0.5 * np.abs(np.asarray(p, float) - np.asarray(q, float)).sum())


def confidence_margin(p: np.ndarray) -> float:
    """Top-1 minus top-2 probability; small values mark borderline frames."""
    ranked = np.sort(np.asarray(p, float))[::-1]
    return float(ranked[0] - ranked[1]) if len(ranked) > 1 else float(ranked[0])


def refine_or_keep(frame: np.ndarray, corners, source_gray: np.ndarray,
                   name: str) -> tuple[np.ndarray, dict]:
    """ECC-refine the clicked corners; fall back to them if alignment fails."""
    try:
        refined, correlation = align.refine_corners(frame, corners, source_gray)
    except RuntimeError as error:
        print(f"REFINE FAILED {name}: {error}; using clicked corners", flush=True)
        return corners, {"used": False, "error": str(error)}
    return refined, {
        "used": True,
        "ecc_correlation": round(correlation, 4),
        "click_error_game_px": [
            round(float(e), 2) for e in align.corner_error_game_px(corners, refined)],
        "refined_corners": [[round(float(x), 2), round(float(y), 2)] for x, y in refined],
    }


def compare(source_gray: np.ndarray, annotation_paths: list[Path], v8: V8,
            out_dir: Path | None = None, sample: int | None = None,
            refine: bool = False) -> list[dict]:
    rows = []
    for json_path in annotation_paths:
        note = annotation.load_annotation(json_path)
        frame = annotation.load_frame(note["source"], note.get("frame_index"))
        corners = note["corners"]           # as clicked; re-exported unchanged below
        problem = rectify.quad_problem(corners)
        if problem:
            print(f"SKIP {json_path.name}: {problem}", flush=True)
            continue
        used, refine_info = (refine_or_keep(frame, corners, source_gray, json_path.name)
                             if refine else (corners, None))
        rectified = {name: rectify_variant(frame, used, footprint, stretch)
                     for name, footprint, stretch in VARIANTS}
        batch = np.stack([source_gray] + [rectified[name] for name, _, _ in VARIANTS])
        indices, probabilities = v8.predict(batch)
        source_index = int(indices[0])

        canvas_w, canvas_h = rectify.canvas_size(used)
        row = {
            "annotation": str(json_path),
            "camera_image": str(note["source"]),
            "frame_index": note.get("frame_index"),
            "canvas_px": [round(canvas_w, 1), round(canvas_h, 1)],
            "camera_px_per_game_px": round(canvas_h / rectify.OUT_H, 3),
            "samples_per_axis": rectify.samples_per_axis(used),
            "corners_used": "refined" if refine_info and refine_info["used"] else "clicked",
            "source_label": v8.labels[source_index],
            "source_probabilities": [round(float(p), 4) for p in probabilities[0]],
            "source_margin": round(confidence_margin(probabilities[0]), 4),
        }
        if refine_info is not None:
            row["refine"] = refine_info
        for offset, (name, _, _) in enumerate(VARIANTS, start=1):
            diff = np.abs(rectified[name].astype(np.int16) - source_gray.astype(np.int16))
            row[name] = {
                "label": v8.labels[int(indices[offset])],
                "agrees": bool(int(indices[offset]) == source_index),
                "probabilities": [round(float(p), 4) for p in probabilities[offset]],
                "prob_distance": round(
                    probability_distance(probabilities[offset], probabilities[0]), 4),
                "mae": round(float(diff.mean()), 2),
                "mean_bias": round(float(rectified[name].mean() - source_gray.mean()), 2),
            }
        rows.append(row)

        diff = np.abs(rectified[MAIN].astype(np.int16) - source_gray.astype(np.int16))
        panel = np.hstack([
            labelled(source_gray, f"source: {row['source_label']}"),
            labelled(rectified[MAIN],
                     f"camera: {row[MAIN]['label']} "
                     f"({row['camera_px_per_game_px']:.2f} px/px"
                     f"{', refined' if row['corners_used'] == 'refined' else ''})"),
            labelled(np.clip(diff * 2, 0, 255).astype(np.uint8),
                     f"|diff| x2, MAE {row[MAIN]['mae']:.1f}"),
        ])
        capture_dir, stem = annotation.output_layout(
            note["source"], note.get("frame_index"), out_dir, sample)
        saved_annotation = annotation.save_annotation(
            capture_dir / f"{stem}_corners.json", note["source"],
            note.get("frame_index"), (frame.shape[1], frame.shape[0]), corners)
        annotation.write_image(capture_dir / f"{stem}_compare.png", panel)
        annotation.write_image(capture_dir / f"{stem}_rectified.png", rectified[MAIN])
        row["annotation"] = str(saved_annotation.resolve())
        row["output_dir"] = str(capture_dir.resolve())
    return rows


def print_table(rows: list[dict], labels: list[str]) -> None:
    refined = any("refine" in row for row in rows)
    print(f"\nV8 classes: {labels}")
    print("dist = probability distance to the digital frame (0 same, 1 opposite); "
          "margin = source top-1 minus top-2")
    header = f"{'capture':<24} {'canvas px':>11} {'px/px':>6}"
    if refined:
        header += f" {'click err':>9}"
    header += f" {'source':>8} {'margin':>6}"
    for name, _, _ in VARIANTS:
        header += f" | {name:>8} {'ok':>2} {'dist':>4} {'MAE':>4}"
    print(header)
    print("-" * len(header))
    for row in rows:
        name = Path(row["annotation"]).name.removesuffix(".corners.json").removesuffix("_corners.json")[:24]
        line = (f"{name:<24} {row['canvas_px'][0]:>5.0f}x{row['canvas_px'][1]:<5.0f} "
                f"{row['camera_px_per_game_px']:>6.2f}")
        if refined:
            info = row.get("refine") or {}
            error = (f"{max(info['click_error_game_px']):.1f} gpx" if info.get("used")
                     else "failed")
            line += f" {error:>9}"
        line += f" {row['source_label']:>8} {row['source_margin']:>6.2f}"
        for variant, _, _ in VARIANTS:
            result = row[variant]
            line += (f" | {result['label']:>8} {'Y' if result['agrees'] else 'N':>2} "
                     f"{result['prob_distance']:>4.2f} {result['mae']:>4.1f}")
        print(line)
    if refined:
        print("click err = largest distance from a clicked corner to its refined "
              "position, in game pixels (gpx)")
    for variant, _, _ in VARIANTS:
        agree = sum(row[variant]["agrees"] for row in rows)
        mean_distance = np.mean([row[variant]["prob_distance"] for row in rows]) if rows else 0.0
        print(f"{variant:>8}: agrees on {agree}/{len(rows)}, "
              f"mean probability distance {mean_distance:.3f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("annotations", nargs="+",
                        help="*_corners.json / *.corners.json files, folders (recursive), or globs")
    parser.add_argument("--source", required=True,
                        help="native 240x160 screenshot of the same paused frame")
    parser.add_argument("--checkpoint", default=str(DEFAULT_CHECKPOINT))
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--out-dir", default=None,
                        help="parent of per-image output folders (default: each camera image's folder)")
    parser.add_argument("--sample", type=int, default=None,
                        help="sample number (default: infer from sampleN in camera path)")
    parser.add_argument("--refine", action="store_true",
                        help="align the clicked corners to the source with ECC before "
                             "comparing; clicked corners stay in *_corners.json")
    return parser


def run_comparison(source: str | Path, annotations: list[str | Path],
                   checkpoint: str | Path = DEFAULT_CHECKPOINT, device: str = "cpu",
                   out_dir: str | Path | None = None, sample: int | None = None,
                   refine: bool = False) -> int:
    """Run comparison and export reports, shared by the CLI and corner picker."""
    paths = expand_annotations([str(path) for path in annotations])
    out_dir = Path(out_dir) if out_dir is not None else None
    checkpoint = Path(checkpoint)
    source_gray = load_source_gray(source)
    v8 = V8(checkpoint, device)

    rows = compare(source_gray, paths, v8, out_dir, sample, refine)
    print_table(rows, v8.labels)
    summary = {
        "source": str(Path(source).resolve()),
        "checkpoint": str(checkpoint.resolve()),
        "checkpoint_sha256": sha256(checkpoint),
        "classes": v8.labels,
    }
    grouped = {}
    for row in rows:
        grouped.setdefault(row["output_dir"], []).append(row)
    for folder, capture_rows in grouped.items():
        summary_path = Path(folder) / "summary.json"
        summary_path.write_text(
            json.dumps({**summary, "rows": capture_rows}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print(f"Wrote {summary_path} and {len(capture_rows)} comparison PNG(s)")
    return 0 if rows else 1


def main() -> int:
    args = build_parser().parse_args()
    return run_comparison(args.source, args.annotations, args.checkpoint,
                          args.device, args.out_dir, args.sample, args.refine)


if __name__ == "__main__":
    raise SystemExit(main())
