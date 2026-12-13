"""Refine clicked corners by aligning the rectified frame to the known game frame.

Only possible when the displayed frame is known: M1 stills of a paused game,
or playback of recorded frames (VedioCatch.md 2.6), where it can also turn
one rough click per session into precise labels.  ECC (enhanced correlation
coefficient) is invariant to brightness gain and offset, so the camera's tone
curve does not bias the fit.

On M1 samples 1-3 the hand-clicked corners were 1-2 game pixels off and this
refinement roughly halved the pixel error against the source.
"""

from __future__ import annotations

import cv2
import numpy as np

from . import rectify

MAX_MOVE_FRACTION = 0.05   # reject a refinement moving any corner > 5 % of the diagonal
# On the 15 M1 photos the matching frame reached 0.86-0.97, while the other two
# frames of the same race (identical HUD) reached at most 0.78.
MIN_CORRELATION = 0.8
ECC_CRITERIA = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6)
ECC_BLUR = 3


def quad_diagonal(corners) -> float:
    quad = rectify.as_corners(corners)
    return float((np.linalg.norm(quad[2] - quad[0]) + np.linalg.norm(quad[3] - quad[1])) / 2)


def refine_corners(frame: np.ndarray, corners, source_gray: np.ndarray,
                   passes: int = 2) -> tuple[np.ndarray, float]:
    """Return (refined [4,2] corners, final ECC correlation in [-1, 1]).

    Each pass rectifies with the current corners, fits the residual
    homography that maps the source frame onto that rectification, and folds
    it back into camera-space corners.  Raises RuntimeError when ECC does not
    converge or the result moves a corner implausibly far.
    """
    clicked = rectify.as_corners(corners)
    template = np.asarray(source_gray)
    if template.shape != rectify.OUTPUT_SHAPE:
        raise ValueError(f"source must be {rectify.OUTPUT_SHAPE}, got {template.shape}")
    template = template.astype(np.float32)
    quad = clicked
    correlation = float("nan")
    for _ in range(passes):
        rectified = rectify.rectify_gray(frame, quad).astype(np.float32)
        try:
            correlation, warp = cv2.findTransformECC(
                template, rectified, np.eye(3, dtype=np.float32),
                cv2.MOTION_HOMOGRAPHY, ECC_CRITERIA, None, ECC_BLUR)
        except cv2.error as error:
            raise RuntimeError(f"ECC alignment did not converge: {error}") from error
        # warp maps source (= canvas) coordinates into the current rectification;
        # the inverse of homography() maps that rectification back to the camera.
        canvas_to_camera = np.linalg.inv(rectify.homography(quad)) @ warp.astype(np.float64)
        quad = cv2.perspectiveTransform(
            rectify.target_corners().astype(np.float64)[None], canvas_to_camera)[0]
    if correlation < MIN_CORRELATION:
        raise RuntimeError(
            f"ECC correlation {correlation:.2f} < {MIN_CORRELATION}; the photo probably "
            "does not show the same frame as the source")
    moved = np.linalg.norm(quad - clicked, axis=1)
    limit = MAX_MOVE_FRACTION * quad_diagonal(clicked)
    if moved.max() > limit:
        raise RuntimeError(
            f"refinement moved a corner {moved.max():.0f} px (limit {limit:.0f} px); "
            "check that the photo shows the same frame as the source")
    if rectify.quad_problem(quad):
        raise RuntimeError(f"refined quad is invalid: {rectify.quad_problem(quad)}")
    return quad, float(correlation)


def corner_error_game_px(corners, reference) -> np.ndarray:
    """Per-corner distance between two corner sets, in game pixels."""
    scale = rectify.camera_px_per_game_px(reference)
    return np.linalg.norm(rectify.as_corners(corners) - rectify.as_corners(reference), axis=1) / scale
