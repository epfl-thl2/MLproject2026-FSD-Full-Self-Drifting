"""Exercise per-capture exports and legacy annotation compatibility."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from Project2.vedio_catch.src import annotation, click_corners, compare_v8, rectify


class FakeV8:
    labels = ["A"]

    def __init__(self, *args):
        pass

    def predict(self, frames):
        return np.zeros(len(frames), dtype=int), np.ones((len(frames), 1))


class OutputLayoutTests(unittest.TestCase):
    def test_folder_compares_each_photo_before_opening_next(self):
        for custom_reference in (False, True):
            with self.subTest(custom_reference=custom_reference), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary) / "sample4"
                frame = np.zeros((160, 240, 3), np.uint8)
                annotation.write_image(root / "source.png", frame)
                reference = root / "source.png"
                if custom_reference:
                    reference = annotation.write_image(root / "reference.png", frame)
                for name in ("front.rectified.png", "front.compare.png", "s4_front_rectified.png",
                             "s4_front_compare.png", "front/old.png"):
                    annotation.write_image(root / name, frame)
                # Create out of order; the picker must visit filenames in order.
                annotation.write_image(root / "rightside.JPG", frame + 20)
                annotation.write_image(root / "front.jpg", frame + 10)
                checkpoint = root / "test.pt"
                checkpoint.write_bytes(b"test checkpoint")
                argv = ["click_corners", str(root), "--checkpoint", str(checkpoint)]
                if custom_reference:
                    argv += ["--source", str(reference)]
                seen = []

                def pick(image, max_display):
                    seen.append(int(image[0, 0, 0]))
                    if len(seen) == 2:
                        # Previous report and compare image exist before the next UI opens.
                        report = json.loads((root / "front/summary.json").read_text(encoding="utf-8"))
                        self.assertEqual(report["source"], str(reference.resolve()))
                        self.assertEqual(len(report["rows"]), 1)
                        self.assertTrue((root / "front/s4_front_compare.png").exists())
                    return rectify.target_corners()

                with patch("sys.argv", argv), patch.object(click_corners, "click_corners", side_effect=pick), \
                        patch.object(compare_v8, "V8", FakeV8), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(click_corners.main(), 0)
                self.assertEqual(seen, [10, 20])
                self.assertTrue((root / "rightside/summary.json").exists())

    def test_folder_cancel_stops_batch_and_keeps_previous_result(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "sample1"
            frame = np.zeros((160, 240, 3), np.uint8)
            for name in ("a", "b", "c"):
                annotation.write_image(root / f"{name}.jpg", frame)
            with patch("sys.argv", ["click_corners", str(root), "--no-compare"]), \
                    patch.object(click_corners, "click_corners",
                                 side_effect=[rectify.target_corners(), None]) as picker, \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(click_corners.main(), 1)
            self.assertEqual(picker.call_count, 2)
            self.assertTrue((root / "a/s1_a_corners.json").exists())
            self.assertFalse((root / "b").exists())
            self.assertFalse((root / "c").exists())

    def test_save_automatically_compares_only_current_capture(self):
        for explicit_source in (False, True):
            with self.subTest(explicit_source=explicit_source), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary) / "sample1"
                frame = np.zeros((160, 240, 3), np.uint8)
                photo = annotation.write_image(root / "rightside.jpg", frame)
                reference = annotation.write_image(
                    root / ("reference.png" if explicit_source else "source.png"), frame)
                # Another annotation must not be included in automatic comparison.
                annotation.save_annotation(root / "front.corners.json", root / "missing.jpg",
                                           None, (240, 160), rectify.target_corners())
                checkpoint = root / "test.pt"
                checkpoint.write_bytes(b"test checkpoint")
                argv = ["click_corners", str(photo), "--checkpoint", str(checkpoint)]
                if explicit_source:
                    argv += ["--source", str(reference), "--out-dir", str(root / "results"),
                             "--sample", "3", "--device", "test-device"]
                with patch("sys.argv", argv), \
                        patch.object(click_corners, "click_corners", return_value=rectify.target_corners()), \
                        patch.object(compare_v8, "V8", side_effect=FakeV8) as model, \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(click_corners.main(), 0)
                model.assert_called_once_with(checkpoint, "test-device" if explicit_source else "cpu")
                folder = (root / "results" if explicit_source else root) / "rightside"
                prefix = "s3" if explicit_source else "s1"
                self.assertEqual({p.name for p in folder.iterdir()}, {
                    f"{prefix}_rightside_corners.json", f"{prefix}_rightside_rectified.png",
                    f"{prefix}_rightside_compare.png", "summary.json"})
                report = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
                self.assertEqual(report["source"], str(reference.resolve()))
                self.assertEqual(len(report["rows"]), 1)
                self.assertEqual(report["rows"][0]["camera_image"], str(photo.resolve()))

    def test_comparison_skip_cancel_and_failure_preserve_saved_work(self):
        for mode in ("no_compare", "cancel", "missing_default", "missing_explicit", "failure"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary) / "sample1"
                frame = np.zeros((160, 240, 3), np.uint8)
                photo = annotation.write_image(root / "front.jpg", frame)
                if mode not in ("missing_default", "missing_explicit"):
                    annotation.write_image(root / "source.png", frame)
                argv = ["click_corners", str(photo)]
                if mode == "no_compare":
                    argv += ["--no-compare"]
                elif mode == "missing_explicit":
                    argv += ["--source", str(root / "missing.png")]
                corners = None if mode == "cancel" else rectify.target_corners()
                output = io.StringIO()
                with patch("sys.argv", argv), \
                        patch.object(click_corners, "click_corners", return_value=corners), \
                        patch.object(compare_v8, "run_comparison", side_effect=RuntimeError("test failure")) as run, \
                        contextlib.redirect_stdout(output):
                    self.assertEqual(click_corners.main(),
                                     1 if mode in ("cancel", "missing_explicit", "failure") else 0)
                self.assertEqual(run.call_count, 1 if mode == "failure" else 0)
                self.assertEqual((root / "front" / "s1_front_corners.json").exists(), mode != "cancel")
                self.assertEqual((root / "front" / "s1_front_rectified.png").exists(), mode != "cancel")
                if mode == "failure":
                    self.assertIn("test failure", output.getvalue())

    def test_batch_exports_and_rerun_prefer_new_annotations(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "sample2"
            frame = np.zeros((160, 240, 3), dtype=np.uint8)
            source = annotation.write_image(root / "source.png", frame)
            for name in ("front", "rightside"):
                photo = annotation.write_image(root / f"{name}.jpg", frame)
                # Simulate a dataset moved after annotation.
                annotation.save_annotation(
                    root / f"{name}.corners.json", root / "old" / photo.name,
                    None, (240, 160), rectify.target_corners())
            checkpoint = root / "checkpoint.pt"
            checkpoint.write_bytes(b"test checkpoint")
            argv = ["compare_v8", "--source", str(source), "--checkpoint",
                    str(checkpoint), str(root)]
            with patch("sys.argv", argv), patch.object(compare_v8, "V8", FakeV8), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(compare_v8.main(), 0)
                # New annotations take precedence even if legacy ones differ.
                legacy = root / "front.corners.json"
                payload = json.loads(legacy.read_text(encoding="utf-8"))
                payload["corners"] = [[0, 0]] * 4
                legacy.write_text(json.dumps(payload), encoding="utf-8")
                self.assertEqual(compare_v8.main(), 0)
            paths = compare_v8.expand_annotations([str(root)])
            self.assertEqual(len(paths), 2)
            for name in ("front", "rightside"):
                folder = root / name
                self.assertEqual({p.name for p in folder.iterdir()}, {
                    f"s2_{name}_corners.json", f"s2_{name}_rectified.png",
                    f"s2_{name}_compare.png", "summary.json"})
                summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
                self.assertEqual(len(summary["rows"]), 1)
                self.assertEqual(Path(summary["rows"][0]["camera_image"]),
                                 (root / f"{name}.jpg").resolve(strict=True))
                self.assertTrue(summary["rows"][0]["default"]["agrees"])
                self.assertIn((folder / f"s2_{name}_corners.json").resolve(strict=True), paths)

    def test_click_export_uses_custom_root_and_sample_number(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            photo = annotation.write_image(root / "front.jpg", np.zeros((160, 240, 3), np.uint8))
            output = root / "results"
            argv = ["click_corners", str(photo), "--out-dir", str(output), "--sample", "3"]
            with patch("sys.argv", argv), \
                    patch.object(click_corners, "click_corners", return_value=rectify.target_corners()), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(click_corners.main(), 0)
            saved = output / "front" / "s3_front_corners.json"
            self.assertEqual(annotation.load_annotation(saved)["source"], str(photo.resolve()))
            self.assertTrue((output / "front" / "s3_front_rectified.png").exists())


if __name__ == "__main__":
    unittest.main()
