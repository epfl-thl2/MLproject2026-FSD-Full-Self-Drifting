"""live_canvas end to end on a synthetic camera video: detector -> rectify -> V8 (no camera, no YOLO).

Run from the repository root:
    python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py" -v
"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

from Project2.vedio_catch.src import live_canvas, rectify
from Project2.vedio_catch.src.compare_v8 import DEFAULT_CHECKPOINT
from Project2.vedio_catch.tests.test_auto_corners import QUAD, camera_shot, game_frame
from Project2.vedio_catch.tests.test_canvas_tracker import FakeDetector

N_FRAMES, CALIB = 8, 3


class RecordingPolicy:
    """Stands in for compare_v8.V8: remembers every batch it is given."""

    labels = ["A", "Right+A", "Left+A"]

    def __init__(self, checkpoint, device):
        self.inputs = []
        RecordingPolicy.last = self

    def predict(self, frames):
        self.inputs.append(np.array(frames))
        return np.array([2]), np.array([[0.2, 0.1, 0.7]])


class LiveCanvasVideoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.games = [game_frame(seed) for seed in range(N_FRAMES)]
        cls.video = Path(cls.tmp.name) / "capture.avi"
        writer = cv2.VideoWriter(str(cls.video), cv2.VideoWriter_fourcc(*"MJPG"), 10, (1280, 720))
        for game in cls.games:
            writer.write(camera_shot(game))
        writer.release()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_main(self, *extra):
        out = io.StringIO()
        with mock.patch.object(live_canvas, "make_detector", lambda *a, **k: FakeDetector([QUAD])), \
                mock.patch.object(live_canvas, "OUT_DIR", Path(self.tmp.name) / "live"), \
                contextlib.redirect_stdout(out):
            code = live_canvas.main(["--video", str(self.video), "--headless", "1000",
                                     "--calib-frames", str(CALIB), "--device", "cpu", *extra])
        return code, out.getvalue()

    def test_every_locked_frame_reaches_the_policy_rectified(self):
        with mock.patch.object(live_canvas, "V8", RecordingPolicy):
            code, text = self.run_main()
        self.assertEqual(code, 0)
        ok_frames = N_FRAMES - CALIB + 1                 # the frame that completes calibration is "ok"
        inputs = RecordingPolicy.last.inputs
        self.assertEqual(len(inputs), ok_frames)
        for batch, game in zip(inputs, self.games[CALIB - 1:]):
            self.assertEqual(batch.shape, (1,) + rectify.OUTPUT_SHAPE)
            self.assertEqual(batch.dtype, np.uint8)
            truth = rectify.bgr_to_gray(game).astype(float)
            correlation = np.corrcoef(batch[0].astype(float).ravel(), truth.ravel())[0, 1]
            self.assertGreater(correlation, 0.9)        # upright and aligned, not mirrored or shifted
        self.assertIn(f"frames {N_FRAMES}", text)
        self.assertIn(f"ok {ok_frames}", text)
        self.assertIn(f"V8 actions: Left+A {ok_frames}", text)

    def test_no_v8_only_rectifies(self):
        with mock.patch.object(live_canvas, "V8", side_effect=AssertionError("policy loaded")):
            code, text = self.run_main("--no-v8")
        self.assertEqual(code, 0)
        self.assertNotIn("V8 actions", text)

    @unittest.skipUnless(DEFAULT_CHECKPOINT.exists(), "V8 checkpoint not present")
    def test_real_v8_checkpoint_runs_in_the_loop(self):
        code, text = self.run_main()
        self.assertEqual(code, 0)
        line = next(l for l in text.splitlines() if l.startswith("V8 actions: "))
        counts = [int(part.rsplit(" ", 1)[1]) for part in line.split(";")[0][len("V8 actions: "):].split(", ")]
        self.assertEqual(sum(counts), N_FRAMES - CALIB + 1)

    def test_missing_video_is_reported(self):
        with mock.patch.object(live_canvas, "V8", RecordingPolicy), \
                mock.patch.object(live_canvas, "make_detector", lambda *a, **k: FakeDetector([QUAD])), \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                live_canvas.main(["--video", str(Path(self.tmp.name) / "missing.mp4"), "--device", "cpu"])


class PolicyPanelTest(unittest.TestCase):
    def test_panel_adds_action_and_one_bar_per_class(self):
        gray = np.zeros(rectify.OUTPUT_SHAPE, np.uint8)
        plain = live_canvas.policy_panel(gray)
        self.assertEqual(plain.shape, (480, 720, 3))
        panel = live_canvas.policy_panel(gray, ["A", "Right+A", "Left+A"], np.array([0.2, 0.1, 0.7]))
        self.assertEqual(panel.shape, (480 + 34 + 3 * 24, 720, 3))
        self.assertTrue((panel[:480] == plain).all())    # the frame itself is untouched


if __name__ == "__main__":
    unittest.main()
