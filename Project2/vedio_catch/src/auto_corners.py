"""Find the game canvas in a camera image automatically (no clicking).

Idea
----
The emulator window can sit anywhere on any desktop, so "find the biggest
bright rectangle" is fragile.  Instead we look for the *game picture itself*:
a library of native 240x160 frames recorded earlier (same track) is matched to
the camera image with SIFT features.  The reference frame with the most
geometrically consistent matches gives a homography reference -> camera, and
the reference's outer corners mapped through it are the canvas corners.

Two stages:
  1. coarse: camera image downscaled to ~1280 px, matched against every
     reference; keep the best one (most RANSAC inliers).
  2. refine: warp the full-resolution camera image into the reference frame
     with the coarse homography (now the picture is upright and the right
     size), match again and compose the small correction.

On the 15 m1 photos (3 paused frames x 5 viewpoints) with a library of 82
frames from two recorded laps -- none of them the photographed frame -- every
photo was found and the worst corner was 1.8 game pixels from the ECC-refined
manual corners (median ~0.3).  Detection takes ~1 s with 80 references, so it
is a calibration step: with a fixed camera run it once, not per frame.

Corner convention and order are the same as rectify.py / click_corners.py.

From the repository root:

    # detect + save annotation/preview for a photo, a folder of photos or a video frame
    python -m Project2.vedio_catch.src.auto_corners Project2/vedio_catch/inputs/m1/sample1
    # compare with the manual annotations next to the photos
    python -m Project2.vedio_catch.src.auto_corners Project2/vedio_catch/inputs/m1 --evaluate
"""

from __future__ import annotations

import argparse
import glob
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from . import annotation, rectify

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_LIBRARY_GLOBS = (
    "Project2/prediction/prediction_data/lap01/frames",
    "Project2/prediction/prediction_data/manual_lap_*/frames",
)
DEFAULT_OUT_DIR = REPO_ROOT / "Project2" / "vedio_catch" / "data" / "auto"
REF_SCALE = 4             # references are upscaled to 960x640 before SIFT
COARSE_MAX_SIDE = 1280    # camera image long side for stage 1
MIN_INLIERS = 15
RATIO_COARSE, RATIO_REFINE = 0.75, 0.8
RANSAC_PX = 3.0
PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def _gray(image: np.ndarray) -> np.ndarray:
    return image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


@dataclass
class Reference:
    name: str
    image: np.ndarray          # upscaled gray reference
    keypoints: tuple
    descriptors: np.ndarray


@dataclass
class Detection:
    corners: np.ndarray        # [4,2] camera pixels, rectify convention
    reference: str
    inliers_coarse: int
    inliers_refine: int
    seconds: float
    candidates: list = field(default_factory=list)   # (reference, inliers) top 5

    def to_json(self) -> dict:
        return {"corners": [[round(float(x), 2), round(float(y), 2)] for x, y in self.corners],
                "reference": self.reference, "inliers_coarse": self.inliers_coarse,
                "inliers_refine": self.inliers_refine, "seconds": round(self.seconds, 3)}


class CanvasDetector:
    """Holds the SIFT reference library; ``detect`` returns a Detection or None."""

    def __init__(self, reference_paths, max_references: int = 80, nfeatures: int = 4000,
                 pool: int = 5, refine_rounds: int = 2):
        self.pool = pool
        self.refine_rounds = refine_rounds
        self.sift = cv2.SIFT_create(nfeatures=nfeatures)
        self.matcher = cv2.BFMatcher()
        paths = [Path(p) for p in reference_paths]
        if len(paths) > max_references:
            keep = np.linspace(0, len(paths) - 1, max_references).round().astype(int)
            paths = [paths[i] for i in sorted(set(keep))]
        self.references = []
        for path in paths:
            ref = self._load_reference(path)
            if ref is not None:
                self.references.append(ref)
        if not self.references:
            raise ValueError("No usable reference frames (need native 240x160 game frames)")
        size = np.array([[-0.5, -0.5], [239.5, -0.5], [239.5, 159.5], [-0.5, 159.5]], np.float32)
        self.ref_corners = ((size + 0.5) * REF_SCALE - 0.5)[None]

    @classmethod
    def from_globs(cls, patterns=DEFAULT_LIBRARY_GLOBS, **kwargs) -> "CanvasDetector":
        paths = []
        for pattern in patterns:
            base = Path(pattern) if Path(pattern).is_absolute() else REPO_ROOT / pattern
            for folder in sorted(glob.glob(str(base))):
                folder = Path(folder)
                files = sorted(folder.glob("*.png")) if folder.is_dir() else [folder]
                paths.extend(files)
        if not paths:
            raise ValueError(f"No reference frames found for {list(patterns)}")
        # Spread the budget evenly over the folders' frames.
        return cls(paths, **kwargs)

    def _load_reference(self, path: Path):
        image = _gray(annotation.read_image(path))
        if image.shape != rectify.OUTPUT_SHAPE:
            return None
        big = cv2.resize(image, None, fx=REF_SCALE, fy=REF_SCALE, interpolation=cv2.INTER_NEAREST)
        big = cv2.GaussianBlur(big, (0, 0), REF_SCALE * 0.5)   # like a camera's optical blur
        keypoints, descriptors = self.sift.detectAndCompute(big, None)
        if descriptors is None or len(keypoints) < MIN_INLIERS:
            return None
        return Reference(path.name, big, keypoints, descriptors)

    def _homography(self, ref: Reference, keypoints, descriptors, ratio: float):
        if descriptors is None or len(keypoints) < 2:
            return None, 0
        pairs = self.matcher.knnMatch(ref.descriptors, descriptors, k=2)
        good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < ratio * p[1].distance]
        if len(good) < 8:
            return None, 0
        src = np.float32([ref.keypoints[m.queryIdx].pt for m in good])
        dst = np.float32([keypoints[m.trainIdx].pt for m in good])
        H, mask = cv2.findHomography(src, dst, cv2.RANSAC, RANSAC_PX)
        if H is None:
            return None, 0
        return H, int(mask.sum())

    def detect(self, frame: np.ndarray) -> Detection | None:
        started = time.perf_counter()
        gray = _gray(np.asarray(frame))
        scale = min(1.0, COARSE_MAX_SIDE / max(gray.shape))
        small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        keypoints, descriptors = self.sift.detectAndCompute(small, None)
        scored = []
        for ref in self.references:
            H, n = self._homography(ref, keypoints, descriptors, RATIO_COARSE)
            if H is not None:
                scored.append((n, ref, H))
        if not scored:
            return None
        scored.sort(key=lambda item: -item[0])
        n_coarse, ref, H = scored[0]
        if n_coarse < MIN_INLIERS:
            return None
        # ref -> full-resolution camera
        H = np.diag([1 / scale, 1 / scale, 1.0]) @ H
        # Stage 2 (repeated): look at the camera image from the reference's point of view.
        n_refine = 0
        for _ in range(self.refine_rounds):
            h, w = ref.image.shape
            upright = cv2.warpPerspective(gray, np.linalg.inv(H), (w, h), flags=cv2.INTER_AREA)
            kp2, de2 = self.sift.detectAndCompute(upright, None)
            # All references share the same canvas coordinates, so matches from the
            # best few can be pooled: different frames cover different screen parts.
            src, dst = [], []
            for _, other, _ in scored[:self.pool]:
                pairs = self.matcher.knnMatch(other.descriptors, de2, k=2) if de2 is not None else []
                for p in pairs:
                    if len(p) == 2 and p[0].distance < RATIO_REFINE * p[1].distance:
                        src.append(other.keypoints[p[0].queryIdx].pt)
                        dst.append(kp2[p[0].trainIdx].pt)
            H2, n_refine = None, 0
            if len(src) >= 8:
                H2, mask = cv2.findHomography(np.float32(src), np.float32(dst), cv2.RANSAC, RANSAC_PX)
                n_refine = 0 if mask is None else int(mask.sum())
            if H2 is not None and n_refine >= MIN_INLIERS:
                H = H @ H2
            else:
                n_refine = 0
            if not n_refine:
                break
        corners = cv2.perspectiveTransform(self.ref_corners, H)[0].astype(np.float64)
        if rectify.quad_problem(corners) is not None:
            return None
        return Detection(corners, ref.name, n_coarse, n_refine, time.perf_counter() - started,
                         [(r.name, n) for n, r, _ in scored[:5]])


def median_corners(detections) -> np.ndarray:
    """Robust combination of several detections of a still camera."""
    stack = np.stack([d.corners for d in detections])
    return np.median(stack, axis=0)


# --------------------------------------------------------------------------- CLI

def _photos(paths):
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if (child.suffix.lower() in PHOTO_SUFFIXES and child.parent.name.startswith("sample")
                        and child.stem != "source" and "rectified" not in child.stem
                        and "compare" not in child.stem):
                    yield child
        else:
            yield path


def _manual_reference(photo: Path):
    """ECC-refined manual corners if available, else the clicked ones."""
    folder = photo.parent / photo.stem
    summary = folder / "summary.json"
    if summary.exists():
        rows = json.loads(summary.read_text(encoding="utf-8")).get("rows", [])
        if rows and rows[0].get("refine", {}).get("used"):
            return np.array(rows[0]["refine"]["refined_corners"], dtype=np.float64), "ecc_refined"
    for found in sorted(folder.glob("*_corners.json")):
        return annotation.load_annotation(found)["corners"], "clicked"
    return None, None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inputs", nargs="+", help="photos, videos (frame --frame) or folders")
    parser.add_argument("--library", nargs="+", default=list(DEFAULT_LIBRARY_GLOBS),
                        help="folders (globs, relative to the repo root) of native 240x160 frames")
    parser.add_argument("--max-references", type=int, default=80)
    parser.add_argument("--frame", type=int, default=None, help="frame index for video inputs")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--evaluate", action="store_true",
                        help="compare with the manual annotations next to each photo")
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    detector = CanvasDetector.from_globs(args.library, max_references=args.max_references)
    print(f"library: {len(detector.references)} reference frames ({time.perf_counter() - t0:.1f}s)")
    errors, failures = [], 0
    for photo in _photos(args.inputs):
        frame = annotation.load_frame(photo, args.frame)
        found = detector.detect(frame)
        if found is None:
            failures += 1
            print(f"FAIL  {photo}")
            continue
        folder, stem = annotation.output_layout(photo, args.frame, args.out_dir)
        annotation.save_annotation(folder / f"{stem}_auto_corners.json", photo, args.frame,
                                   (frame.shape[1], frame.shape[0]), found.corners)
        preview = rectify.rectify_gray(frame, found.corners)
        annotation.write_image(folder / f"{stem}_auto_rectified.png", preview)
        line = (f"ok    {photo}  ref={found.reference} inliers={found.inliers_coarse}/"
                f"{found.inliers_refine} {found.seconds:.2f}s")
        if args.evaluate:
            manual, kind = _manual_reference(photo)
            if manual is not None:
                per_game_px = rectify.camera_px_per_game_px(manual)
                err = np.linalg.norm(found.corners - manual, axis=1) / per_game_px
                errors.append(err)
                line += f"  error vs {kind} (game px) TL/TR/BR/BL={np.round(err, 2).tolist()}"
        print(line)
    if errors:
        all_err = np.concatenate(errors)
        print(f"\n{len(errors)} photos compared, {failures} failed: corner error median "
              f"{np.median(all_err):.2f}, 90% {np.percentile(all_err, 90):.2f}, "
              f"max {all_err.max():.2f} game px")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
