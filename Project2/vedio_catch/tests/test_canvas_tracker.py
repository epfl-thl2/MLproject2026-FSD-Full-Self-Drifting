"""CanvasTracker life cycle with a scripted fake detector (no YOLO / SIFT needed).

Run from the repository root:
    python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py" -v
"""

import unittest
from types import SimpleNamespace

import numpy as np

from Project2.vedio_catch.src import rectify
from Project2.vedio_catch.src.canvas_tracker import CanvasTracker
from Project2.vedio_catch.tests.test_auto_corners import QUAD, camera_shot, game_frame


class FakeDetector:
    """Returns the queued corners (None = not found); repeats the last item forever."""

    def __init__(self, script):
        self.script = list(script)

    def detect(self, frame, refine=None):
        item = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        return None if item is None else SimpleNamespace(corners=np.asarray(item, float), confidence=0.9)


class CanvasTrackerTest(unittest.TestCase):
    def setUp(self):
        self.frame = camera_shot(game_frame(1))

    def test_calibrates_to_median_then_publishes(self):
        noisy = [QUAD + d for d in (0.5, -0.5, 0.0, 30.0, 0.2)]     # one outlier
        tracker = CanvasTracker(FakeDetector(noisy + [QUAD]), calib_frames=5)
        statuses = [tracker.update(self.frame).status for _ in range(4)]
        self.assertEqual(statuses, ["calibrating"] * 4)
        obs = tracker.update(self.frame)
        self.assertEqual(obs.status, "ok")
        self.assertLess(np.max(np.abs(obs.corners - QUAD)), 0.6)
        self.assertEqual(obs.gray.shape, rectify.OUTPUT_SHAPE)
        self.assertEqual(obs.gray.dtype, np.uint8)
        self.assertEqual(obs.frame_id, 5)

    def test_lost_withholds_image(self):
        tracker = CanvasTracker(FakeDetector([QUAD] * 3 + [None]), calib_frames=3)
        for _ in range(3):
            tracker.update(self.frame)
        obs = tracker.update(self.frame)
        self.assertEqual(obs.status, "lost")
        self.assertIsNone(obs.gray)

    def test_small_jitter_keeps_lock(self):
        tracker = CanvasTracker(FakeDetector([QUAD] * 3 + [QUAD + 2.0]), calib_frames=3, move_frames=3)
        for _ in range(3):
            tracker.update(self.frame)
        for _ in range(10):
            obs = tracker.update(self.frame)
            self.assertEqual(obs.status, "ok")
            np.testing.assert_allclose(obs.corners, QUAD)     # rectified with locked corners

    def test_moved_canvas_triggers_recalibration(self):
        shifted = QUAD + np.array([60.0, 0.0])
        tracker = CanvasTracker(FakeDetector([QUAD] * 3 + [shifted]), calib_frames=3, move_frames=3)
        statuses = [tracker.update(self.frame).status for _ in range(3 + 3)]
        self.assertEqual(statuses[3:5], ["ok", "ok"])
        self.assertEqual(statuses[5], "moved")
        for _ in range(3):
            obs = tracker.update(self.frame)
        self.assertEqual(obs.status, "ok")
        np.testing.assert_allclose(obs.corners, shifted)

    def test_no_monitor_never_calls_detector_after_lock(self):
        det = FakeDetector([QUAD] * 2 + [None])
        tracker = CanvasTracker(det, calib_frames=2, monitor=False)
        for _ in range(2):
            tracker.update(self.frame)
        self.assertEqual(tracker.update(self.frame).status, "ok")


if __name__ == "__main__":
    unittest.main()
