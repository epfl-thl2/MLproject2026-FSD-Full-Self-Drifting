"""One interface for both canvas detectors: camera frame in -> corners, confidence, status,
rectified uint8[160,240] out.

    tracker = CanvasTracker(make_detector("yolo"))     # or "sift"
    obs = tracker.update(frame_bgr)                     # every camera frame
    if obs.status == "ok":
        policy_input = obs.gray                         # uint8 [160,240]

Life cycle
----------
calibrating  the first ``calib_frames`` successful detections are collected (with refinement);
             their per-corner median is *locked*.  No image is published meanwhile.
ok           every frame is rectified with the locked corners, so the output does not jitter.
             If the detector is fast enough (``monitor=True``, the YOLO default), each frame is
             also checked:
lost         the canvas is not found (menu, covered, out of view): ``gray`` is None, so a
             stale or wrong picture is never handed downstream.
moved        detector corners stayed more than ``move_px`` game pixels from the locked ones for
             ``move_frames`` frames (camera bumped / window dragged): recalibrates.
The SIFT detector (~1 s per call) is used with ``monitor=False``: calibrate once, then lock.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from . import rectify


@dataclass
class Observation:
    frame_id: int
    timestamp: float                    # time.monotonic() of the camera frame (or caller's)
    status: str                         # "calibrating" | "ok" | "lost" | "moved"
    reason: str
    corners: np.ndarray | None          # [4,2] corners used for this frame (locked ones)
    confidence: float                   # detector confidence of this frame (0 if not run)
    gray: np.ndarray | None             # uint8 [160,240] when status == "ok", else None
    detected: np.ndarray | None = field(default=None, repr=False)   # this frame's raw detection


class _SiftAdapter:
    """auto_corners.CanvasDetector with the YOLO detector's call signature."""

    def __init__(self, detector):
        self.detector = detector

    def detect(self, frame, refine=None):
        d = self.detector.detect(frame)
        if d is None:
            return None
        d.confidence = min(1.0, d.inliers_refine / 100.0)
        return d


def make_detector(backend: str = "yolo", **kwargs):
    """``"yolo"`` (fast, every frame) or ``"sift"`` (accurate, Peach Circuit library, ~1 s)."""
    if backend == "yolo":
        from .yolo_corners import YoloCanvasDetector
        return YoloCanvasDetector(**kwargs)
    if backend == "sift":
        from .auto_corners import CanvasDetector
        return _SiftAdapter(CanvasDetector.from_globs(**kwargs))
    raise ValueError(f"unknown backend {backend!r}")


def game_px_distance(a: np.ndarray, b: np.ndarray, reference: np.ndarray) -> float:
    """Largest corner distance between two quads, in game pixels of ``reference``."""
    return float(np.max(np.linalg.norm(np.asarray(a) - np.asarray(b), axis=1))
                 / rectify.camera_px_per_game_px(reference))


class CanvasTracker:
    def __init__(self, detector, calib_frames: int = 10, monitor: bool = True,
                 move_px: float = 4.0, move_frames: int = 10, max_calib_attempts: int = 60,
                 footprint: float = 0.0):
        self.detector = detector
        self.calib_frames, self.monitor = calib_frames, monitor
        self.move_px, self.move_frames = move_px, move_frames
        self.max_calib_attempts, self.footprint = max_calib_attempts, footprint
        self.locked: np.ndarray | None = None
        self.lock_info = ""
        self.frame_id = 0
        self.recalibrate()

    def recalibrate(self) -> None:
        self._calib, self._attempts, self._moved = [], 0, 0
        self._calibrating = True

    def _observation(self, ts, status, reason, confidence, gray=None, detected=None):
        return Observation(self.frame_id, ts, status, reason, self.locked, confidence, gray, detected)

    def update(self, frame: np.ndarray, timestamp: float | None = None) -> Observation:
        self.frame_id += 1
        ts = time.monotonic() if timestamp is None else timestamp
        if self._calibrating:
            det = self.detector.detect(frame, refine=True)
            self._attempts += 1
            if det is not None:
                self._calib.append(det.corners)
            if len(self._calib) < self.calib_frames:
                if self._attempts >= self.max_calib_attempts and len(self._calib) < max(3, self.calib_frames // 2):
                    self.recalibrate()
                    return self._observation(ts, "lost", "calibration failed: canvas not found", 0.0)
                return self._observation(ts, "calibrating", f"{len(self._calib)}/{self.calib_frames} detections",
                                         0.0 if det is None else det.confidence,
                                         detected=None if det is None else det.corners)
            stack = np.stack(self._calib)
            self.locked = np.median(stack, axis=0)
            spread = max(game_px_distance(q, self.locked, self.locked) for q in stack)
            self.lock_info = (f"locked from {len(stack)} frames, spread {spread:.2f} game px, "
                              f"{rectify.camera_px_per_game_px(self.locked):.1f} camera px / game px")
            self._calibrating = False
            gray = rectify.rectify_gray(frame, self.locked, footprint=self.footprint)
            return self._observation(ts, "ok", self.lock_info, det.confidence, gray, det.corners)

        confidence, detected = 0.0, None
        if self.monitor:
            det = self.detector.detect(frame, refine=False)
            if det is None:
                return self._observation(ts, "lost", "canvas not visible", 0.0)
            confidence, detected = det.confidence, det.corners
            if game_px_distance(detected, self.locked, self.locked) > self.move_px:
                self._moved += 1
                if self._moved >= self.move_frames:
                    self.recalibrate()
                    return self._observation(ts, "moved", "canvas moved: recalibrating", confidence,
                                             detected=detected)
            else:
                self._moved = 0
        gray = rectify.rectify_gray(frame, self.locked, footprint=self.footprint)
        return self._observation(ts, "ok", self.lock_info, confidence, gray, detected)
