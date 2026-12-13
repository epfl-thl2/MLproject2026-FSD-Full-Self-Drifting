"""Automatic canvas detection on synthetic camera shots.

Run from the repository root:
    python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py" -v
"""

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from Project2.vedio_catch.src import annotation, auto_corners, rectify

QUAD = np.array([[250, 110], [1050, 160], [1010, 620], [280, 660]], dtype=np.float64)


def game_frame(seed):
    """Game-like 240x160 BGR frame with plenty of texture for SIFT."""
    rng = np.random.default_rng(seed)
    blocks = rng.integers(30, 230, size=(20, 30, 3), dtype=np.uint8)
    frame = cv2.resize(blocks, (240, 160), interpolation=cv2.INTER_NEAREST)
    for _ in range(12):
        x, y = int(rng.integers(0, 220)), int(rng.integers(0, 140))
        cv2.putText(frame, str(int(rng.integers(0, 99))), (x, y + 15), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (255, 255, 255), 1)
    return frame


def camera_shot(frame, quad=QUAD, size=(1280, 720)):
    H = cv2.getPerspectiveTransform(rectify.target_corners(), quad.astype(np.float32))
    background = np.full((size[1], size[0], 3), 40, np.uint8)
    big = cv2.warpPerspective(frame, H, size, flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(np.full(frame.shape[:2], 255, np.uint8), H, size)
    background[mask > 0] = big[mask > 0]
    return cv2.GaussianBlur(background, (0, 0), 1.0)


class AutoCornersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.frames = [game_frame(seed) for seed in range(4)]
        paths = [annotation.write_image(Path(cls.tmp.name) / f"ref_{i}.png", f)
                 for i, f in enumerate(cls.frames)]
        cls.detector = auto_corners.CanvasDetector(paths)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_finds_known_quad(self):
        found = self.detector.detect(camera_shot(self.frames[2]))
        self.assertIsNotNone(found)
        self.assertEqual(found.reference, "ref_2.png")
        error = np.linalg.norm(found.corners - QUAD, axis=1) / rectify.camera_px_per_game_px(QUAD)
        self.assertLess(error.max(), 0.5, error)
        self.assertIsNone(rectify.quad_problem(found.corners))

    def test_rejects_image_without_game(self):
        rng = np.random.default_rng(99)
        noise = rng.integers(0, 255, size=(720, 1280, 3), dtype=np.uint8)
        self.assertIsNone(self.detector.detect(noise))

    def test_median_of_detections(self):
        shots = [self.detector.detect(camera_shot(f)) for f in self.frames[:3]]
        corners = auto_corners.median_corners(shots)
        self.assertEqual(corners.shape, (4, 2))

    def test_rejects_wrong_size_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = annotation.write_image(Path(tmp) / "big.png", np.zeros((100, 100, 3), np.uint8))
            with self.assertRaises(ValueError):
                auto_corners.CanvasDetector([path])


if __name__ == "__main__":
    unittest.main()
