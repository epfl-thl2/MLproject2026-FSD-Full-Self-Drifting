"""Border-line corner refinement on synthetic camera shots.

Run from the repository root:
    python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py" -v
"""

import unittest

import cv2
import numpy as np

from Project2.vedio_catch.src.edge_refine import refine
from Project2.vedio_catch.tests.test_auto_corners import QUAD, camera_shot, game_frame


class EdgeRefineTest(unittest.TestCase):
    def test_recovers_corners_from_rough_guess(self):
        gray = cv2.cvtColor(camera_shot(game_frame(3)), cv2.COLOR_BGR2GRAY)
        rng = np.random.default_rng(0)
        for _ in range(5):
            rough = QUAD + rng.uniform(-6, 6, QUAD.shape)
            out, ok = refine(gray, rough)
            self.assertTrue(ok)
            self.assertLess(np.max(np.linalg.norm(out - QUAD, axis=1)), 1.0)   # camera px (~0.3 game px)

    def test_accepts_bgr_and_keeps_order(self):
        out, ok = refine(camera_shot(game_frame(4)), QUAD + 3.0)
        self.assertTrue(ok)
        self.assertLess(out[0, 0], out[1, 0])          # TL left of TR
        self.assertLess(out[1, 1], out[2, 1])          # TR above BR

    def test_fails_cleanly_without_edges(self):
        flat = np.full((720, 1280), 90, np.uint8)
        out, ok = refine(flat, QUAD)
        self.assertFalse(ok)
        np.testing.assert_allclose(out, QUAD)


if __name__ == "__main__":
    unittest.main()
