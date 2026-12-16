"""Corner refinement, comparison metrics and the click-tool magnifier.

Run from the repository root:
    python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py" -v
"""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from Project2.vedio_catch.src import align, annotation, click_corners, compare_v8, rectify

CAMERA_SIZE = (1280, 720)
OBLIQUE = np.array([[250, 110], [1050, 160], [1010, 620], [280, 660]], dtype=np.float64)


def structured_frame(seed=0):
    """Game-like 240x160 BGR frame: flat blocks, thin lines and fine texture."""
    rng = np.random.default_rng(seed)
    blocks = rng.integers(40, 220, size=(16, 24, 3), dtype=np.uint8)
    frame = cv2.resize(blocks, (240, 160), interpolation=cv2.INTER_NEAREST).astype(np.int16)
    frame += rng.integers(-15, 16, size=(160, 240, 1), dtype=np.int16)
    frame[::23, :] = 250
    frame[:, ::31] = 10
    return np.clip(frame, 0, 255).astype(np.uint8)


def fake_camera(canvas_bgr, corners, zoom=4, gain=1.0, offset=0.0):
    big = cv2.resize(canvas_bgr, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
    height, width = big.shape[:2]
    edges = np.float32([[-0.5, -0.5], [width - 0.5, -0.5],
                        [width - 0.5, height - 0.5], [-0.5, height - 0.5]])
    matrix = cv2.getPerspectiveTransform(edges, np.float32(corners))
    camera = np.full((CAMERA_SIZE[1], CAMERA_SIZE[0], 3), 30, np.uint8)
    cv2.warpPerspective(big, matrix, CAMERA_SIZE, dst=camera, flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_TRANSPARENT)
    return np.clip(camera * gain + offset, 0, 255).astype(np.uint8)


def misclick(corners, game_px, seed=1):
    """Move every corner by ``game_px`` game pixels in a random direction."""
    angles = np.random.default_rng(seed).uniform(0, 2 * np.pi, 4)
    scale = rectify.camera_px_per_game_px(corners)
    return corners + np.c_[np.cos(angles), np.sin(angles)] * game_px * scale


class FakeV8:
    labels = ["A", "Left+A"]

    def __init__(self, *args):
        pass

    def predict(self, frames):
        probabilities = np.tile([0.7, 0.3], (len(frames), 1))
        return probabilities.argmax(axis=1), probabilities


class RefineTests(unittest.TestCase):
    def test_refinement_recovers_misclicked_corners_despite_tone_change(self):
        frame = structured_frame()
        source = rectify.bgr_to_gray(frame)
        # Lifted blacks and dimmed whites, like the M1 photos.
        camera = fake_camera(frame, OBLIQUE, gain=0.6, offset=45)
        clicked = misclick(OBLIQUE, game_px=1.5)
        self.assertGreater(align.corner_error_game_px(clicked, OBLIQUE).min(), 1.4)
        refined, correlation = align.refine_corners(camera, clicked, source)
        self.assertLess(align.corner_error_game_px(refined, OBLIQUE).max(), 0.3)
        self.assertGreater(correlation, 0.9)

    def test_refinement_rejects_a_different_frame(self):
        camera = fake_camera(structured_frame(0), OBLIQUE)
        unrelated = rectify.bgr_to_gray(structured_frame(99))
        with self.assertRaises(RuntimeError):
            align.refine_corners(camera, OBLIQUE, unrelated)


class CompareMetricTests(unittest.TestCase):
    def test_probability_distance_and_margin(self):
        self.assertAlmostEqual(compare_v8.probability_distance([1, 0, 0], [1, 0, 0]), 0.0)
        self.assertAlmostEqual(compare_v8.probability_distance([1, 0, 0], [0, 1, 0]), 1.0)
        self.assertAlmostEqual(compare_v8.probability_distance([0.6, 0.4, 0], [0.4, 0.6, 0]), 0.2)
        self.assertAlmostEqual(compare_v8.confidence_margin([0.57, 0.04, 0.39]), 0.18)

    def test_refine_reports_click_error_and_keeps_clicked_corners(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "sample7"
            frame = structured_frame(3)
            source = annotation.write_image(root / "source.png", frame)
            photo = annotation.write_image(root / "front.png", fake_camera(frame, OBLIQUE))
            clicked = misclick(OBLIQUE, game_px=1.2, seed=4)
            annotation.save_annotation(root / "front.corners.json", photo, None,
                                       CAMERA_SIZE, clicked)
            checkpoint = root / "checkpoint.pt"
            checkpoint.write_bytes(b"test checkpoint")
            with patch.object(compare_v8, "V8", FakeV8), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(compare_v8.run_comparison(
                    source, [root], checkpoint=checkpoint, refine=True), 0)
            self.assertIn("click err", output.getvalue())
            summary = json.loads((root / "front" / "summary.json").read_text(encoding="utf-8"))
            row = summary["rows"][0]
            self.assertEqual(row["corners_used"], "refined")
            self.assertTrue(all(1.0 < e < 1.5 for e in row["refine"]["click_error_game_px"]))
            self.assertEqual(row["default"]["prob_distance"], 0.0)
            self.assertAlmostEqual(row["source_margin"], 0.4)
            exported = annotation.load_annotation(root / "front" / "s7_front_corners.json")
            np.testing.assert_allclose(exported["corners"], clicked, atol=0.01)


class MagnifierTests(unittest.TestCase):
    def test_centre_shows_the_photo_pixel_under_the_cursor(self):
        frame = np.random.default_rng(0).integers(0, 256, (300, 400, 3), dtype=np.uint8)
        centres = ((123.0, 77.0), np.array([123.0, 77.0]), (np.float64(123), np.int64(77)))
        for zoom, centre in zip(click_corners.ZOOM_LEVELS, centres * 2):
            inset = click_corners.magnifier(frame, centre, zoom)
            self.assertEqual(inset.shape, (click_corners.MAGNIFIER_SIZE,) * 2 + (3,))
            # Pixel just up-left of the crosshair gap belongs to photo pixel (123, 77).
            middle = click_corners.MAGNIFIER_SIZE // 2
            np.testing.assert_array_equal(inset[middle - 1, middle - 1], frame[77, 123])

    def test_scripted_session_clicks_nudges_and_saves(self):
        """Drive the real event loop with fake mouse/keyboard events (no window)."""
        frame = np.zeros((2000, 3000, 3), np.uint8)
        scale = click_corners.display_scale((3000, 2000), (1600, 900))
        clicks = [(100, 100), (1200, 120), (1180, 800), (120, 780)]
        right_arrow = 2555904
        script = ([("mouse", cv2.EVENT_MOUSEMOVE, 300, 300)]
                  + [("mouse", cv2.EVENT_LBUTTONDOWN, x, y) for x, y in clicks]
                  + [("key", right_arrow), ("key", right_arrow), ("key", ord("+")),
                     ("key", ord("s"))])
        callback, shown = {}, []

        def wait_key(_delay):
            action = script.pop(0)
            if action[0] == "mouse":
                callback["on_mouse"](action[1], action[2], action[3], 0, None)
                return -1
            return action[1]

        with patch.object(cv2, "namedWindow"), patch.object(cv2, "destroyWindow"), \
                patch.object(cv2, "destroyAllWindows"), \
                patch.object(cv2, "setMouseCallback",
                             side_effect=lambda _name, f: callback.update(on_mouse=f)), \
                patch.object(cv2, "imshow", side_effect=lambda name, image: shown.append(name)), \
                patch.object(cv2, "getWindowProperty", return_value=1.0), \
                patch.object(cv2, "waitKeyEx", side_effect=wait_key):
            corners = click_corners.click_corners(frame)

        expected = np.array([click_corners.display_to_image(x, y, scale) for x, y in clicks])
        expected[3] += (2, 0)                       # two right-arrow nudges
        np.testing.assert_allclose(corners, expected)
        self.assertIn(click_corners.PREVIEW_WINDOW, shown)
        self.assertEqual(script, [])

    def test_inset_is_pasted_away_from_the_cursor(self):
        canvas = np.zeros((900, 1600, 3), np.uint8)
        inset = np.full((click_corners.MAGNIFIER_SIZE,) * 2 + (3,), 200, np.uint8)
        click_corners.overlay_inset(canvas, inset, cursor_x=100, label="x4")
        self.assertEqual(int(canvas[100, 1500, 0]), 200)     # right side
        self.assertEqual(int(canvas[100, 100, 0]), 0)
        canvas[:] = 0
        click_corners.overlay_inset(canvas, inset, cursor_x=1500, label="x4")
        self.assertEqual(int(canvas[100, 100, 0]), 200)      # left side


if __name__ == "__main__":
    unittest.main()
