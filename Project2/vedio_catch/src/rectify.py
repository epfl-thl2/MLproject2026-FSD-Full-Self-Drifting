"""Perspective-correct the game canvas seen by a camera into the V8 observation.

Corner convention
-----------------
Corners are the *outer edges* of the game canvas in camera pixel coordinates,
using OpenCV's convention that pixel centres sit on integers.  They are ordered
by the game content itself: top-left, top-right, bottom-right, bottom-left.  A
camera rolled by 180 degrees therefore still lists the corner that is top-left
in the upright game picture first, and the output stays upright.

The outer edge of a 240-pixel-wide canvas spans [-0.5, 239.5] in pixel-centre
coordinates, so the target quad is (-0.5,-0.5) ... (239.5,159.5).  Mapping the
clicked outer edges to (0,0) ... (239,159), as VedioCatch.md 2.1 writes, would
stretch the picture by 1/239 and move border samples by up to half a pixel.

Sampling
--------
Each output pixel averages a k x k grid of bilinear samples spread over the
central ``footprint`` fraction of its game pixel, with k chosen so samples sit
about one camera pixel apart.  ``footprint=0`` is a single sample at the pixel
centre (plain warpPerspective); ``footprint=1`` is a full box filter.  In a
synthetic sweep (canvas 1.4-4 camera px per game px, optical blur 0-0.5 game
px, sensor noise sigma 5-20) the full box was never best, because it also
averages in the blur from neighbouring game pixels; 0.5 was best or within
~0.5 grey levels of best almost everywhere and beat a single sample by up to
2.4 levels on noisy large canvases.  compare_v8 reports all three on real
photos so the default can be revisited with data.

Output contract
---------------
``rectify_gray`` returns a C-contiguous ``uint8[160,240]`` array, which is exactly
what ``SupervisedLearning.src.model.logits_on_frames`` expects.  Do not divide
by 255 before calling it; the model entry point normalises once.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

OUT_W, OUT_H = 240, 160            # cv2 dsize order: (width, height)
OUTPUT_SHAPE = (OUT_H, OUT_W)      # numpy order: (rows, cols)
CORNER_NAMES = ("top_left", "top_right", "bottom_right", "bottom_left")
DEFAULT_FOOTPRINT = 0.5
MAX_SAMPLES_PER_AXIS = 6


def target_corners(width: int = OUT_W, height: int = OUT_H) -> np.ndarray:
    """Outer-edge corners of a width x height image, in CORNER_NAMES order."""
    return np.array(
        [
            [-0.5, -0.5],
            [width - 0.5, -0.5],
            [width - 0.5, height - 0.5],
            [-0.5, height - 0.5],
        ],
        dtype=np.float32,
    )


def as_corners(corners) -> np.ndarray:
    """Validate and return corners as float64 [4,2] (x, y) rows."""
    quad = np.asarray(corners, dtype=np.float64)
    if quad.shape != (4, 2):
        raise ValueError(f"corners must have shape (4, 2), got {quad.shape}")
    if not np.all(np.isfinite(quad)):
        raise ValueError("corners must be finite numbers")
    return quad


def quad_problem(corners, min_area: float = 16.0) -> str | None:
    """Return why ``corners`` cannot be a game canvas, or None if they can.

    In image coordinates (y points down) the order top-left, top-right,
    bottom-right, bottom-left turns the same way at every corner, so all edge
    cross products are positive.  Rotating the camera keeps that sign;
    listing the corners mirrored (e.g. top-left, bottom-left, ...) flips it.
    """
    quad = as_corners(corners)
    edges = np.roll(quad, -1, axis=0) - quad
    following = np.roll(edges, -1, axis=0)
    turns = edges[:, 0] * following[:, 1] - edges[:, 1] * following[:, 0]
    area = 0.5 * float(np.sum(
        quad[:, 0] * np.roll(quad[:, 1], -1) - np.roll(quad[:, 0], -1) * quad[:, 1]
    ))
    if abs(area) < min_area:
        return f"degenerate quad (area {abs(area):.1f} px^2)"
    if np.all(turns > 0):
        return None
    if np.all(turns < 0):
        return ("corner order is mirrored; expected top-left, top-right, "
                "bottom-right, bottom-left as the game shows them")
    return "quad is not convex or its edges cross"


def canvas_size(corners) -> tuple[float, float]:
    """Mean (width, height) of the canvas in camera pixels."""
    quad = as_corners(corners)
    lengths = np.linalg.norm(np.roll(quad, -1, axis=0) - quad, axis=1)
    top, right, bottom, left = lengths
    return float((top + bottom) / 2), float((left + right) / 2)


def camera_px_per_game_px(corners) -> float:
    """Largest edge magnification from game pixels to camera pixels."""
    quad = as_corners(corners)
    lengths = np.linalg.norm(np.roll(quad, -1, axis=0) - quad, axis=1)
    top, right, bottom, left = lengths
    return float(max(top / OUT_W, bottom / OUT_W, right / OUT_H, left / OUT_H))


def samples_per_axis(corners, footprint: float = DEFAULT_FOOTPRINT) -> int:
    """k such that k samples across ``footprint`` of a game pixel are ~1 camera px apart."""
    span = footprint * camera_px_per_game_px(corners)
    return int(min(MAX_SAMPLES_PER_AXIS, max(1, math.ceil(span - 1e-6))))


def sample_offsets(k: int, footprint: float) -> list[float]:
    """Sub-pixel offsets (in game pixels) of k evenly spaced samples, centred on 0."""
    if k == 1:
        return [0.0]
    return [footprint * ((index + 0.5) / k - 0.5) for index in range(k)]


def bgr_to_gray(frame_bgr: np.ndarray) -> np.ndarray:
    """Project luminance (77R + 150G + 29B) >> 8 on an OpenCV BGR image.

    Same integer formula as ReinforceLearning/src/observation.rgb_to_gray,
    which produced every frame V8 was trained on; only the channel order
    differs because OpenCV stores BGR.
    """
    pixels = np.asarray(frame_bgr, dtype=np.uint16)
    gray = (29 * pixels[..., 0] + 150 * pixels[..., 1] + 77 * pixels[..., 2]) >> 8
    return gray.astype(np.uint8)


def stretch_contrast(gray: np.ndarray, low_pct: float = 2.0,
                     high_pct: float = 98.0) -> np.ndarray:
    """Linearly map the frame's low/high percentiles to 0/255 (clipped).

    Camera captures lift the blacks (ambient light, glare, lens flare) and
    pull down the whites, compressing contrast.  On M1 sample1 the 5-95 %
    range was 93-140 grey levels against 163 in the emulator frame, and V8
    misread 4 of 5 photos; this stretch made all 5 agree.  It relies on the
    hypothesis that the MKSC HUD keeps >= 2 % pure black and >= 2 % pure
    white pixels in every frame (true on the one frame checked so far).
    Needs validation on other frames before it becomes a pipeline default.
    """
    gray = np.asarray(gray)
    if gray.dtype != np.uint8 or gray.ndim != 2:
        raise ValueError("stretch_contrast expects a uint8 [H,W] gray image")
    if not 0.0 <= low_pct < high_pct <= 100.0:
        raise ValueError("need 0 <= low_pct < high_pct <= 100")
    low, high = np.percentile(gray, [low_pct, high_pct])
    if high - low < 1.0:
        return gray.copy()
    out = (gray.astype(np.float32) - np.float32(low)) * np.float32(255.0 / (high - low))
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def homography(corners, width: int = OUT_W, height: int = OUT_H) -> np.ndarray:
    """3x3 matrix mapping camera pixels to a width x height canvas."""
    return cv2.getPerspectiveTransform(
        as_corners(corners).astype(np.float32), target_corners(width, height)
    )


def rectify_gray(frame: np.ndarray, corners,
                 footprint: float = DEFAULT_FOOTPRINT) -> np.ndarray:
    """Warp the canvas inside ``frame`` to a uint8 [160,240] V8 observation.

    frame:     camera image, uint8 [H,W,3] BGR (OpenCV) or uint8 [H,W] gray
    corners:   [4,2] outer canvas edges, see the module docstring
    footprint: fraction of each game pixel to average over, 0..1
               (0 = one sample at the pixel centre); see "Sampling" above
    """
    frame = np.asarray(frame)
    if frame.dtype != np.uint8 or not (
        frame.ndim == 2 or (frame.ndim == 3 and frame.shape[2] == 3)
    ):
        raise ValueError("frame must be uint8 [H,W,3] BGR or uint8 [H,W] gray")
    if not 0.0 <= float(footprint) <= 1.0:
        raise ValueError("footprint must be between 0 and 1")
    quad = as_corners(corners)
    camera_from_canvas = homography(quad)
    offsets = sample_offsets(samples_per_axis(quad, footprint), float(footprint))

    def warp(dx: float, dy: float) -> np.ndarray:
        # Output pixel (x, y) samples canvas point (x + dx, y + dy).
        shift = np.array([[1, 0, -dx], [0, 1, -dy], [0, 0, 1]], dtype=np.float64)
        return cv2.warpPerspective(
            frame, shift @ camera_from_canvas, (OUT_W, OUT_H),
            flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0,
        )

    if len(offsets) == 1:
        warped = warp(0.0, 0.0)
    else:
        total = np.zeros((OUT_H, OUT_W) + frame.shape[2:], dtype=np.float32)
        for dy in offsets:
            for dx in offsets:
                total += warp(dx, dy)
        warped = np.clip(np.rint(total / len(offsets) ** 2), 0, 255).astype(np.uint8)
    gray = warped if warped.ndim == 2 else bgr_to_gray(warped)
    gray = np.ascontiguousarray(gray, dtype=np.uint8)
    if gray.shape != OUTPUT_SHAPE:
        raise AssertionError(f"rectified shape {gray.shape} != {OUTPUT_SHAPE}")
    return gray
