"""Evaluate canvas detectors on real camera images (corner error in game pixels).

From the repository root:

    python -m Project2.vedio_catch.training.evaluate                     # shipped YOLO weights
    python -m Project2.vedio_catch.training.evaluate --weights path/to/best.pt --no-refine

Sets (each only if present locally; images are git-ignored):
  photos   inputs/m1/sample*/<view>/*_corners.json  (15 photos, ECC-refined manual corners)
  heldout  data/yolo/real_test.txt                  (last 20 % of the recorded DJI frames,
                                                      SIFT labels, saved at 1280x720)
  negative data/live/camera_0.jpg                   (desktop without the game: must not fire)
Error = worst of the 4 corners / camera px per game px of the true quad.
"""

from __future__ import annotations

import argparse
import glob
import json
import time
from pathlib import Path

import cv2
import numpy as np

from Project2.vedio_catch.src import rectify
from Project2.vedio_catch.src.yolo_corners import DEFAULT_WEIGHTS, YoloCanvasDetector

ROOT = Path(__file__).resolve().parents[1]


def photo_cases():
    for js in sorted(glob.glob(str(ROOT / "inputs/m1/sample*/*/s*_corners.json"))):
        d = json.load(open(js, encoding="utf8"))
        yield Path(d["source"]).parent.name + "/" + Path(d["source"]).stem, Path(d["source"]), np.array(d["corners"])


def heldout_cases():
    listing = ROOT / "data/yolo/real_test.txt"
    if not listing.exists():
        return
    for line in listing.read_text().split():
        img_path = Path(line)
        lab = img_path.parent.parent / "labels" / (img_path.stem + ".txt")
        v = list(map(float, lab.read_text().split()[5:]))
        yield img_path.stem, img_path, np.array([[v[i] * 1280, v[i + 1] * 720] for i in range(0, 12, 3)])


def summarize(name, errs, misses, total):
    if not total:
        print(f"{name}: no images found locally"); return
    e = np.array(errs)
    print(f"{name}: found {total - misses}/{total}; worst-corner error median {np.median(e):.2f}, "
          f"p90 {np.percentile(e, 90):.2f}, max {e.max():.2f} game px")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--weights", default=str(DEFAULT_WEIGHTS))
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--no-refine", action="store_true")
    p.add_argument("--verbose", action="store_true")
    a = p.parse_args(argv)
    det = YoloCanvasDetector(a.weights, imgsz=a.imgsz, refine=not a.no_refine, conf=0.25)
    times = []
    for set_name, cases in (("photos", photo_cases()), ("heldout", heldout_cases())):
        errs, misses, total = [], 0, 0
        for name, path, truth in cases or []:
            img = cv2.imread(str(path)); total += 1
            t = time.perf_counter(); d = det.detect(img); times.append(time.perf_counter() - t)
            if d is None:
                misses += 1; errs.append(np.inf)
                if a.verbose: print(f"  {name}: MISS")
                continue
            e = np.max(np.linalg.norm(d.corners - truth, axis=1)) / rectify.camera_px_per_game_px(truth)
            errs.append(e)
            if a.verbose: print(f"  {name}: conf {d.confidence:.2f} refined {d.refined} worst {e:.2f}")
        summarize(set_name, errs, misses, total)
    neg = ROOT / "data/live/camera_0.jpg"
    if neg.exists():
        d = det.detect(cv2.imread(str(neg)))
        print(f"negative {neg.name}: {'no detection' if d is None else f'FALSE POSITIVE conf {d.confidence:.2f}'}")
    if times:
        print(f"detect() median {1000 * np.median(times):.0f} ms per image (incl. refinement: {not a.no_refine})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
