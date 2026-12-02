"""Tests for Stage 2 manifest, NPZ validator and sealed-test protection."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import stage2_manifest  # noqa: E402


def _save_valid_npz(path, n=5, audit_n=None, **extra):
    """Create a minimal valid Stage 2 NPZ for testing."""
    masks = [1, 17, 33, 1, 17][:n]
    teacher = [True, True, True, False, False][:n]
    supervisable = [True, True, True, False, False][:n]
    payload = {
        "frames": np.zeros((n, 160, 240), dtype=np.uint8),
        "masks": np.asarray(masks[:n], dtype=np.int64),
        "teacher_mask": np.asarray(teacher[:n], dtype=np.bool_),
        "supervisable": np.asarray(supervisable[:n], dtype=np.bool_),
        "sources": np.asarray(["teacher", "teacher", "teacher", "model", "model"][:n]),
        "frame_numbers": np.arange(n, dtype=np.int64),
        "frame_ends": np.arange(n, dtype=np.int64) + 4,
        "run_id": np.asarray("test_run"),
        "decision_frames": np.asarray(4, dtype=np.int64),
        "fps": np.asarray(59.7275, dtype=np.float64),
    }
    # Audit log fields intentionally may outnumber supervision samples.
    audit_n = n if audit_n is None else audit_n
    audit_masks = np.resize(np.asarray([1, 17, 33], dtype=np.int64), audit_n)
    payload["sources"] = np.resize(
        np.asarray(["model", "perturbation", "teacher"]), audit_n
    )
    payload["pre_action_frames"] = np.arange(audit_n, dtype=np.int64)
    payload["student_masks"] = audit_masks.copy()
    payload["requested_masks"] = audit_masks.copy()
    payload["executed_masks"] = audit_masks.copy()
    payload["teacher_labels"] = np.where(
        payload["sources"] == "teacher", audit_masks, -1
    ).astype(np.int64)
    payload["override_reasons"] = np.asarray([""] * audit_n)
    payload["audit_frame_starts"] = np.arange(audit_n, dtype=np.int64)
    payload["audit_frame_ends"] = np.arange(audit_n, dtype=np.int64) + 4
    payload["parent_race_ids"] = np.asarray([""] * audit_n)
    payload["case_ids"] = np.asarray([""] * audit_n)
    payload.update(extra)
    with path.open("wb") as handle:
        np.savez_compressed(handle, **payload)


class ManifestTests(unittest.TestCase):
    def test_manifest_serializes_and_writes(self):
        m = stage2_manifest.CollectionManifest(
            run_id="test", mode="racing",
            class_masks=[1, 17, 33],
            checkpoint_sha256="abc123",
        )
        d = m.to_dict()
        self.assertEqual(d["run_id"], "test")
        self.assertEqual(d["class_masks"], [1, 17, 33])
        self.assertNotIn("parent_race_id", d)  # None omitted

        with tempfile.TemporaryDirectory() as directory:
            path = m.write(Path(directory) / "test.manifest.json")
            self.assertTrue(path.exists())
            import json
            loaded = json.loads(path.read_text())
            self.assertEqual(loaded["run_id"], "test")

    def test_sha256_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.bin"
            path.write_bytes(b"hello")
            digest = stage2_manifest.sha256_file(path)
            self.assertEqual(len(digest), 64)
            self.assertEqual(digest[:8], "2cf24dba")


class ValidatorTests(unittest.TestCase):
    def test_valid_npz_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "valid.npz"
            _save_valid_npz(path, n=3)
            result = stage2_manifest.validate_npz(path)
            self.assertTrue(result.valid, msg=str(result.errors))

    def test_audit_and_supervision_tables_may_have_different_lengths(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mixed.npz"
            _save_valid_npz(path, n=2, audit_n=7)
            result = stage2_manifest.validate_npz(
                path, {"class_masks": [1, 17, 33], "total_steps": 7}
            )
            self.assertTrue(result.valid, msg=str(result.errors))

    def test_missing_field_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.npz"
            payload = {"frames": np.zeros((1, 160, 240), dtype=np.uint8)}
            with path.open("wb") as h:
                np.savez_compressed(h, **payload)
            result = stage2_manifest.validate_npz(path)
            self.assertFalse(result.valid)
            self.assertTrue(any("masks" in e for e in result.errors))

    def test_supervisable_subset_of_teacher(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.npz"
            # supervisable=True but teacher_mask=False → invalid
            _save_valid_npz(path, n=3,
                            teacher_mask=np.asarray([False, True, True], dtype=np.bool_),
                            supervisable=np.asarray([True, True, True], dtype=np.bool_))
            result = stage2_manifest.validate_npz(path)
            self.assertFalse(result.valid)
            self.assertTrue(any("non-teacher" in e for e in result.errors))

    def test_manifest_class_table_check(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.npz"
            # mask=32 (pure Left) is supervisable but not in V8 [1,17,33]
            _save_valid_npz(path, n=3,
                            masks=np.asarray([32, 17, 1], dtype=np.int64),
                            supervisable=np.asarray([True, True, True], dtype=np.bool_),
                            teacher_mask=np.asarray([True, True, True], dtype=np.bool_))
            manifest = {"class_masks": [1, 17, 33]}
            result = stage2_manifest.validate_npz(path, manifest)
            self.assertFalse(result.valid)
            self.assertTrue(any("32" in e for e in result.errors))


class SealedTestProtectionTests(unittest.TestCase):
    def test_sealed_case_id_detected(self):
        self.assertTrue(stage2_manifest.is_sealed_case("sealed_left_06"))
        self.assertTrue(stage2_manifest.is_sealed_case("test_sealed_01"))
        self.assertFalse(stage2_manifest.is_sealed_case("train_left_06"))
        self.assertFalse(stage2_manifest.is_sealed_case(None))

    def test_assert_not_sealed_raises(self):
        with self.assertRaises(ValueError):
            stage2_manifest.assert_not_sealed("sealed_test_01")

    def test_assert_not_sealed_passes_for_training(self):
        stage2_manifest.assert_not_sealed("train_left_06")
        stage2_manifest.assert_not_sealed(None)

    def test_assert_split_allowed_rejects_sealed(self):
        with self.assertRaises(ValueError):
            stage2_manifest.assert_split_allowed("sealed_test")

    def test_assert_split_allowed_passes_for_training(self):
        stage2_manifest.assert_split_allowed("training_candidate")
        stage2_manifest.assert_split_allowed(None)


class AuditLogFieldTests(unittest.TestCase):
    """Verify PostTraining §3 required audit fields are present in NPZ."""

    REQUIRED = stage2_manifest.REQUIRED_AUDIT_FIELDS

    def test_all_required_fields_in_valid_npz(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.npz"
            _save_valid_npz(path, n=5)
            with np.load(path, allow_pickle=False) as data:
                for field_name in self.REQUIRED:
                    self.assertIn(field_name, data.files,
                                  f"missing audit field: {field_name}")


if __name__ == "__main__":
    unittest.main()
