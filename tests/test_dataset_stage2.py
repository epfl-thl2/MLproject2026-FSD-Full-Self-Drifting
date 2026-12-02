"""Tests for the Stage 2 ``supervisable`` field and correction-run classification."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import common, dataset  # noqa: E402


def _save_npz(path, masks, frames=None, **extra):
    n = len(masks)
    if frames is None:
        frames = np.zeros((n, 160, 240), dtype=np.uint8)
    payload = {
        "frames": frames,
        "masks": np.asarray(masks, dtype=np.int64),
        "frame_numbers": np.arange(n, dtype=np.int64),
        "run_id": np.asarray(extra.pop("run_id", "test_run")),
        "decision_frames": np.asarray(4, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
    }
    payload.update(extra)
    with path.open("wb") as handle:
        np.savez_compressed(handle, **payload)


class SupervisableFilterTests(unittest.TestCase):
    """New Stage 2 NPZ with ``supervisable`` field."""

    def test_supervisable_filters_non_supervisable_samples(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "collect_test.npz"
            # 4 samples: 2 supervisable, 2 not (mask=0 and out-of-space)
            _save_npz(
                path,
                masks=[33, 0, 17, 2],  # A+Left, Release, A+Right, B(=2, not in V8)
                teacher_mask=[True, True, True, True],
                supervisable=[True, False, True, False],
            )
            run = dataset.load_run(path)
            self.assertEqual(len(run.masks), 2)
            self.assertEqual(list(run.masks), [33, 17])
            self.assertNotIn(0, run.masks)
            self.assertNotIn(2, run.masks)

    def test_supervisable_takes_priority_over_teacher_mask(self):
        """When both fields exist, supervisable is the authoritative filter."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "collect_test.npz"
            _save_npz(
                path,
                masks=[1, 17, 33],
                teacher_mask=[True, True, True],
                supervisable=[True, False, True],
            )
            run = dataset.load_run(path)
            self.assertEqual(len(run.masks), 2)
            self.assertEqual(list(run.masks), [1, 33])

    def test_old_dagger_files_still_use_teacher_mask(self):
        """Constraint 8: old NPZ files without supervisable stay compatible."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dagger_old.npz"
            _save_npz(
                path,
                masks=[1, 17, 33],
                teacher_mask=[True, False, True],
            )
            run = dataset.load_run(path)
            self.assertEqual(len(run.masks), 2)
            self.assertEqual(list(run.masks), [1, 33])

    def test_plain_recording_without_flags_loads_all(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "run_old.npz"
            _save_npz(path, masks=[1, 17, 33])
            run = dataset.load_run(path)
            self.assertEqual(len(run.masks), 3)


class CorrectionRunTests(unittest.TestCase):
    """Stage 2 collect run_ids must go to the training split."""

    def test_collect_racing_is_correction_run(self):
        self.assertTrue(dataset.is_correction_run("collect_racing_20260101_120000"))

    def test_collect_recovery_is_correction_run(self):
        self.assertTrue(dataset.is_correction_run("collect_recovery_20260101_120000"))

    def test_dagger_prefix_still_correction(self):
        self.assertTrue(dataset.is_correction_run("dagger_20260101_120000"))

    def test_plain_run_is_not_correction(self):
        self.assertFalse(dataset.is_correction_run("run_20260101_120000"))


class SealedTestProtectionTests(unittest.TestCase):
    """Sealed-test cases must never enter the training split."""

    def _save_with_case_id(self, path, run_id, case_id, masks=None):
        n = len(masks or [1])
        payload = {
            "frames": np.zeros((n, 160, 240), dtype=np.uint8),
            "masks": np.asarray(masks or [1], dtype=np.int64),
            "frame_numbers": np.arange(n, dtype=np.int64),
            "run_id": np.asarray(run_id),
            "decision_frames": np.asarray(4, dtype=np.int64),
            "fps": np.asarray(common.FPS, dtype=np.float64),
            "case_ids": np.asarray([case_id] * n),
        }
        with path.open("wb") as h:
            np.savez_compressed(h, **payload)

    def test_sealed_case_id_in_training_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            sealed_path = Path(directory) / "collect_sealed_01.npz"
            self._save_with_case_id(sealed_path, "collect_sealed_01", "sealed_test_01")
            # 5 normal runs so split_runs has enough for val/test
            paths = [sealed_path]
            for i in range(5):
                p = Path(directory) / f"run_{i:02d}.npz"
                self._save_with_case_id(p, f"run_{i:02d}", "")
                paths.append(p)
            with self.assertRaisesRegex(ValueError, "sealed"):
                dataset.split_runs(paths)

    def test_sealed_in_run_id_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            # Use collect_ prefix so it's classified as correction → goes to training
            sealed_path = Path(directory) / "collect_sealed_01.npz"
            self._save_with_case_id(sealed_path, "collect_sealed_01", "")
            paths = [sealed_path]
            for i in range(5):
                p = Path(directory) / f"run_{i:02d}.npz"
                self._save_with_case_id(p, f"run_{i:02d}", "")
                paths.append(p)
            with self.assertRaisesRegex(ValueError, "sealed"):
                dataset.split_runs(paths)

    def test_non_sealed_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for i in range(5):
                p = Path(directory) / f"run_{i:02d}.npz"
                self._save_with_case_id(p, f"run_{i:02d}", "")
                paths.append(p)
            split = dataset.split_runs(paths)
            self.assertGreater(len(split["train"]), 0)


if __name__ == "__main__":
    unittest.main()
