"""Find the game canvas in a camera frame with a YOLOv8-pose model (+ border-line refinement).

The model has one class ``game_viewport`` and 4 keypoints = outer canvas corners in the
rectify.py convention (TL, TR, BR, BL of the upright game content).  It was trained on
synthetic camera shots (training/gen_synth.py) plus real DJI frames auto-labelled by the SIFT
detector (training/record_labels.py); see the README for numbers.

Speed: ~13 ms per 1920x1080 frame on an RTX 5060 Ti (imgsz 640), so it can run every frame;
the border refinement (edge_refine.py) costs 30-90 ms in Python and is used at calibration.

Needs the optional dependency ``ultralytics`` (see requirements-yolo.txt).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from . import rectify
from .edge_refine import refine as refine_edges

DEFAULT_WEIGHTS = Path(__file__).resolve().parents[1] / "weights" / "canvas_yolov8n_pose.pt"


@dataclass
class YoloDetection:
    corners: np.ndarray        # [4,2] camera pixels, rectify convention
    confidence: float          # YOLO box confidence 0..1
    refined: bool              # border-line refinement accepted
    seconds: float


class YoloCanvasDetector:
    """``detect(frame)`` -> YoloDetection or None (no canvas with confidence >= ``conf``)."""

    def __init__(self, weights=DEFAULT_WEIGHTS, imgsz: int = 640, conf: float = 0.5,
                 refine: bool = True, max_refine_game_px: float = 4.0, device=None):
        try:
            from ultralytics import YOLO
        except ImportError as exc:      # pragma: no cover - depends on the environment
            raise ImportError("YOLO backend needs `pip install ultralytics` "
                              "(see Project2/vedio_catch/requirements-yolo.txt)") from exc
        weights = Path(weights)
        if not weights.exists():
            raise FileNotFoundError(f"YOLO weights not found: {weights}")
        self.model = YOLO(str(weights))
        self.imgsz, self.conf, self.refine, self.device = imgsz, conf, refine, device
        self.max_refine_game_px = max_refine_game_px

    def detect(self, frame: np.ndarray, refine: bool | None = None) -> YoloDetection | None:
        started = time.perf_counter()
        result = self.model.predict(frame, imgsz=self.imgsz, conf=self.conf, verbose=False,
                                    device=self.device)[0]
        if result.keypoints is None or len(result.boxes) == 0:
            return None
        best = int(result.boxes.conf.argmax())
        corners = result.keypoints.xy[best].cpu().numpy().astype(np.float64)
        confidence = float(result.boxes.conf[best])
        if rectify.quad_problem(corners) is not None:
            return None
        refined = False
        if self.refine if refine is None else refine:
            gray = frame if frame.ndim == 2 else cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            better, ok = refine_edges(gray, corners)
            moved = np.max(np.linalg.norm(better - corners, axis=1)) / rectify.camera_px_per_game_px(corners)
            if ok and moved <= self.max_refine_game_px and rectify.quad_problem(better) is None:
                corners, refined = better, True
        return YoloDetection(corners, confidence, refined, time.perf_counter() - started)
