"""Geometry and output-contract tests for the camera rectifier.

Run from the repository root:
    python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py" -v
"""

import unittest
from pathlib import Path

import cv2
import numpy as np

from Project2.vedio_catch.src import rectify

CAMERA_SIZE = (1280, 720)
# An oblique canvas in a 1280x720 "camera", listed TL, TR, BR, BL.
OBLIQUE = np.array([[250, 110], [1050, 160], [1010, 620], [280, 660]], dtype=np.float64)
# A nearly frontal canvas at ~4 camera px per game px.
LARGE = np.array([[160, 40], [1120, 60], [1100, 690], [180, 670]], dtype=np.float64)
CHECKPOINT = (Path(__file__).resolve().parents[2]
              / "SupervisedLearning" / "checkpoints" / "bc_model_v8.pt")


def game_frame(seed=0):
    """A 240x160 BGR frame with per-pixel texture, so any flip is obvious."""
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, size=(160, 240, 3), dtype=np.uint8)


def fake_camera(canvas_bgr, corners, zoom=4, background=40):
    """Show ``canvas_bgr`` on a monitor seen by a camera, with known corners.

    The canvas is first enlarged with nearest-neighbour (one game pixel ->
    zoom x zoom monitor pixels), then pasted so that its outer edges land on
    ``corners``.  Written independently of rectify.target_corners.
    """
    big = cv2.resize(canvas_bgr, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
    height, width = big.shape[:2]
    edges = np.float32([[-0.5, -0.5], [width - 0.5, -0.5],
                        [width - 0.5, height - 0.5], [-0.5, height - 0.5]])
    matrix = cv2.getPerspectiveTransform(edges, np.float32(corners))
    camera = np.full((CAMERA_SIZE[1], CAMERA_SIZE[0], 3), background, np.uint8)
    cv2.warpPerspective(big, matrix, CAMERA_SIZE, dst=camera, flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_TRANSPARENT)
    return camera


def mae(a, b):
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())


def rotate_180(corners):
    """The same corners after rolling the camera by 180 degrees."""
    return np.column_stack([CAMERA_SIZE[0] - 1 - corners[:, 0],
                            CAMERA_SIZE[1] - 1 - corners[:, 1]])


class RectifyTests(unittest.TestCase):
    def test_identity_corners_reproduce_frame_exactly(self):
        frame = game_frame()
        out = rectify.rectify_gray(frame, rectify.target_corners())
        np.testing.assert_array_equal(out, rectify.bgr_to_gray(frame))

    def test_gray_formula_matches_project_observation(self):
        try:
            from Project2.SupervisedLearning.src import common
        except ImportError as error:  # pragma: no cover - needs the Windows bridge
            self.skipTest(f"project observation module unavailable: {error}")
        frame = game_frame(1)
        np.testing.assert_array_equal(
            rectify.bgr_to_gray(frame),
            common.observation.rgb_to_gray(frame[..., ::-1]),
        )

    def assert_round_trip(self, corners):
        frame = game_frame(2)
        expected = rectify.bgr_to_gray(frame)
        out = rectify.rectify_gray(fake_camera(frame, corners), corners)
        error = mae(out, expected)
        self.assertLess(error, 12.0)
        # A mirrored or upside-down result would be uncorrelated texture.
        self.assertGreater(mae(out, expected[:, ::-1]), 4 * error)
        self.assertGreater(mae(out, expected[::-1, :]), 4 * error)

    def test_round_trip_oblique_view(self):
        self.assert_round_trip(OBLIQUE)

    def test_round_trip_camera_rolled_180_degrees_stays_upright(self):
        rolled = rotate_180(OBLIQUE)
        self.assertIsNone(rectify.quad_problem(rolled))
        self.assert_round_trip(rolled)

    def test_output_contract(self):
        camera = fake_camera(game_frame(3), OBLIQUE)
        for footprint in (rectify.DEFAULT_FOOTPRINT, 0.0, 1.0):
            out = rectify.rectify_gray(camera, OBLIQUE, footprint=footprint)
            self.assertEqual(out.shape, (160, 240))
            self.assertEqual(out.dtype, np.uint8)
            self.assertTrue(out.flags["C_CONTIGUOUS"])
            scaled = out / 255.0
            self.assertGreaterEqual(scaled.min(), 0.0)
            self.assertLessEqual(scaled.max(), 1.0)
        gray_camera = rectify.bgr_to_gray(camera)
        self.assertEqual(rectify.rectify_gray(gray_camera, OBLIQUE).shape, (160, 240))

    def test_rejects_bad_inputs(self):
        camera = fake_camera(game_frame(), OBLIQUE)
        with self.assertRaises(ValueError):
            rectify.rectify_gray(camera.astype(np.float32), OBLIQUE)
        with self.assertRaises(ValueError):
            rectify.rectify_gray(camera, OBLIQUE[:3])
        with self.assertRaises(ValueError):
            rectify.rectify_gray(camera, OBLIQUE, footprint=1.5)

    def test_quad_problem(self):
        self.assertIsNone(rectify.quad_problem(OBLIQUE))
        mirrored = OBLIQUE[[1, 0, 3, 2]]          # TR, TL, BL, BR
        self.assertIn("mirrored", rectify.quad_problem(mirrored))
        bowtie = OBLIQUE[[0, 1, 3, 2]]            # TL, TR, BL, BR
        self.assertIn("convex", rectify.quad_problem(bowtie))
        flat = np.array([[0, 0], [100, 0], [200, 0], [300, 0.01]])
        self.assertIn("degenerate", rectify.quad_problem(flat))

    def test_central_footprint_beats_point_and_box_on_noisy_large_canvas(self):
        # ~4 camera px per game px with sensor noise: averaging the central
        # half removes noise, a single sample keeps it, and a full box also
        # averages in the edges shared with neighbouring game pixels.
        frame = game_frame(4)
        expected = rectify.bgr_to_gray(frame)
        camera = fake_camera(frame, LARGE).astype(np.float64)
        noise = np.random.default_rng(5).normal(0, 20, camera.shape)
        noisy = np.clip(camera + noise, 0, 255).astype(np.uint8)
        self.assertGreaterEqual(rectify.samples_per_axis(LARGE), 2)
        central = mae(rectify.rectify_gray(noisy, LARGE), expected)
        point = mae(rectify.rectify_gray(noisy, LARGE, footprint=0.0), expected)
        box = mae(rectify.rectify_gray(noisy, LARGE, footprint=1.0), expected)
        self.assertLess(central, 0.8 * point)
        self.assertLess(central, 0.8 * box)

    def test_small_canvas_falls_back_to_one_centre_sample(self):
        small = np.array([[500, 300], [836, 300], [836, 524], [500, 524]], float)  # 1.4x
        self.assertEqual(rectify.samples_per_axis(small), 1)
        camera = fake_camera(game_frame(7), small)
        np.testing.assert_array_equal(
            rectify.rectify_gray(camera, small),
            rectify.rectify_gray(camera, small, footprint=0.0),
        )

    def test_stretch_contrast_undoes_a_camera_like_compression(self):
        # A frame whose 2 % tails are pure black / white, as the HUD provides,
        # seen with lifted blacks (+40) and dimmed whites (x0.6).
        frame = rectify.bgr_to_gray(game_frame(8))
        frame[:8, :] = 0                       # >= 2 % pure black
        frame[-8:, :] = 255                    # >= 2 % pure white
        compressed = np.rint(40 + 0.6 * frame.astype(np.float64)).astype(np.uint8)
        restored = rectify.stretch_contrast(compressed)
        self.assertEqual(restored.dtype, np.uint8)
        self.assertEqual(restored.shape, frame.shape)
        self.assertLessEqual(np.abs(restored.astype(int) - frame.astype(int)).max(), 1)

    def test_stretch_contrast_leaves_flat_frames_alone(self):
        flat = np.full((160, 240), 90, np.uint8)
        np.testing.assert_array_equal(rectify.stretch_contrast(flat), flat)
        with self.assertRaises(ValueError):
            rectify.stretch_contrast(flat.astype(np.float32))

    def test_canvas_size(self):
        width, height = rectify.canvas_size(rectify.target_corners())
        self.assertAlmostEqual(width, 240.0)
        self.assertAlmostEqual(height, 160.0)


@unittest.skipUnless(CHECKPOINT.exists(), "V8 checkpoint not present")
class V8InputTests(unittest.TestCase):
    def test_v8_accepts_rectified_frame_like_the_digital_one(self):
        try:
            import torch

            from Project2.SupervisedLearning.src import model
        except ImportError as error:  # pragma: no cover
            self.skipTest(f"torch/V8 unavailable: {error}")
        network, _, _ = model.load_checkpoint(CHECKPOINT, "cpu")
        frame = game_frame(6)
        digital = rectify.bgr_to_gray(frame)
        rectified = rectify.rectify_gray(frame, rectify.target_corners())
        with torch.no_grad():
            logits = model.logits_on_frames(network, np.stack([digital, rectified]))
        self.assertEqual(tuple(logits.shape)[0], 2)
        torch.testing.assert_close(logits[0], logits[1])
        with self.assertRaises(ValueError):   # the entry point normalises once
            model.logits_on_frames(network, rectified / 255.0)


if __name__ == "__main__":
    unittest.main()
