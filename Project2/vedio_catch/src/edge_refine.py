"""Sharpen rough canvas corners by fitting the four canvas border lines.

Content-agnostic (works for any track / game mode): it only needs a visible intensity step
between the game canvas and whatever surrounds it (mGBA frame, black letterbox, desktop).

For each edge of the rough quad:
  1. sample ``samples`` profiles along the edge normal, +-``radius`` camera pixels;
  2. keep the few strongest intensity steps of every profile as candidates (sub-pixel);
  3. RANSAC the line that the largest number of profiles agree on (within 4 degrees of the
     rough edge), so a single strong HUD or window-frame edge cannot hijack the fit;
  4. least squares on its inliers.
Adjacent lines are intersected into corners.  Same corner convention as rectify.py.

Typical use: ``corners, ok = refine(gray, yolo_corners)``; on failure the input is returned
with ok=False.  The caller should also reject a refinement that moves a corner too far
(see yolo_corners.YoloCanvasDetector, which caps it at 4 game pixels).
"""

from __future__ import annotations

import cv2
import numpy as np

MIN_STEP = 8.0            # grey levels; weaker steps are not edge candidates
PEAKS_PER_PROFILE = 3
INLIER_TOL = 1.0          # camera px
MAX_ANGLE_DEG = 4.0
RANSAC_ITERS = 300


def _tls(points: np.ndarray):
    centre = points.mean(0)
    _, _, vt = np.linalg.svd(points - centre)
    return centre, vt[0]


def _intersect(c1, d1, c2, d2) -> np.ndarray:
    t = np.linalg.solve(np.array([d1, -d2]).T, c2 - c1)
    return c1 + t[0] * d1


def _candidates(gray, a, b, normal, radius, samples, margin):
    offsets = np.arange(-radius, radius + 1, 1.0)
    points, profile_ids = [], []
    for pid, t in enumerate(np.linspace(margin, 1 - margin, samples)):
        p = a + t * (b - a)
        xy = (p[None] + offsets[:, None] * normal[None]).astype(np.float32)
        prof = cv2.remap(gray, xy[:, 0][None], xy[:, 1][None], cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REPLICATE)[0]
        g = np.abs(np.diff(prof))
        peaks = [j for j in range(len(g)) if g[j] >= MIN_STEP
                 and (j == 0 or g[j] >= g[j - 1]) and (j == len(g) - 1 or g[j] > g[j + 1])]
        for j in sorted(peaks, key=lambda j: -g[j])[:PEAKS_PER_PROFILE]:
            sub = 0.0
            if 0 < j < len(g) - 1:
                den = g[j - 1] - 2 * g[j] + g[j + 1]
                if den != 0:
                    sub = 0.5 * (g[j - 1] - g[j + 1]) / den
            points.append(p + (offsets[j] + 0.5 + sub) * normal)   # step lies between samples j, j+1
            profile_ids.append(pid)
    return np.array(points).reshape(-1, 2), np.array(profile_ids, dtype=int)


def _edge_line(gray, a, b, normal, radius, samples, margin, rng):
    pts, pid = _candidates(gray, a, b, normal, radius, samples, margin)
    if len(set(pid.tolist())) < 8:
        return None
    rough_dir = (b - a) / np.linalg.norm(b - a)
    cos_max = np.cos(np.radians(MAX_ANGLE_DEG))
    best_key, best_inliers = None, None
    for _ in range(RANSAC_ITERS):
        i, j = rng.choice(len(pts), 2, replace=False)
        if pid[i] == pid[j]:
            continue
        d = pts[j] - pts[i]
        length = np.linalg.norm(d)
        if length < 1e-6:
            continue
        d /= length
        if abs(d @ rough_dir) < cos_max:
            continue
        n = np.array([-d[1], d[0]])
        inliers = np.abs((pts - pts[i]) @ n) < INLIER_TOL
        key = (len(set(pid[inliers].tolist())), -abs((pts[i] - a) @ normal))   # support, then closeness
        if best_key is None or key > best_key:
            best_key, best_inliers = key, inliers
    if best_key is None or best_key[0] < max(8, samples // 3):
        return None
    return _tls(pts[best_inliers])


def refine(gray: np.ndarray, corners, radius: float | None = None, samples: int = 40,
           margin: float = 0.12, seed: int = 0):
    """Return (refined corners [4,2], ok).  ``gray``: uint8 camera image (or BGR)."""
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray.astype(np.float32), (0, 0), 1.0)
    corners = np.asarray(corners, np.float64)
    rng = np.random.default_rng(seed)
    if radius is None:
        side = np.linalg.norm(np.roll(corners, -1, 0) - corners, axis=1).mean()
        radius = max(4.0, 0.05 * side)
    centre = corners.mean(0)
    lines = []
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        d = (b - a) / np.linalg.norm(b - a)
        normal = np.array([-d[1], d[0]])
        if (centre - a) @ normal < 0:
            normal = -normal
        line = _edge_line(gray, a, b, normal, radius, samples, margin, rng)
        if line is None:
            return corners, False
        lines.append(line)
    out = np.array([_intersect(*lines[(i - 1) % 4], *lines[i]) for i in range(4)])
    if not np.all(np.isfinite(out)) or np.max(np.linalg.norm(out - corners, axis=1)) > 2 * radius:
        return corners, False
    return out, True
