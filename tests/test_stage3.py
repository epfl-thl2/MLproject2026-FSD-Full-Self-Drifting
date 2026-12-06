"""Offline tests for Stage 3 baseline triage and data-quality reporting."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import evaluation, stage3  # noqa: E402


def _write_baseline_run(root: Path, case_id: str, status: str, wrong: bool = False):
    run = root / f"stage1_4_C_perturbed_full_{case_id}_repeat_01"
    run.mkdir(parents=True)
    (run / "summary.json").write_text(json.dumps({
        "run_id": run.name,
        "recovery": {"status": status, "recovery_frames": None},
        "official_finish": {"frame": 999},
        "official_game_time_seconds": 100.0,
    }))
    backwards = 24 if wrong else 0
    rows = [
        {"type": "perturbation_start", "frame": 100},
        {"type": "control_return", "frame": 106},
        {"type": "control_step", "frame_end": 110, "lap": 0, "cp": 4,
         "speed": 150, "isGoingBackwards": backwards, "terrainType": 4},
    ]
    (run / "events.jsonl").write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n"
    )


class BaselineTriageTests(unittest.TestCase):
    def test_failed_wrong_way_case_gets_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _write_baseline_run(root, "train_left", "failed", wrong=True)
            case = evaluation.PerturbationCase(
                case_id="train_left", action_mask=33, duration_frames=6,
                trigger_after_frames=0, split="training_candidate",
            )
            row = stage3.analyze_baseline_case(case, next(root.iterdir()))
            self.assertEqual(row["baseline_recovery_status"], "failed")
            self.assertEqual(row["wrong_way_steps"], 1)
            self.assertGreaterEqual(row["priority_score"], 100)

    def test_prepare_pilot_excludes_tuning_and_sealed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            baseline = root / "baseline"
            baseline.mkdir()
            cases = [
                {"case_id": "train_release", "action_mask": 0, "duration_frames": 6,
                 "trigger_after_frames": 0, "split": "training_candidate"},
                {"case_id": "train_left", "action_mask": 33, "duration_frames": 6,
                 "trigger_after_frames": 0, "split": "training_candidate"},
                {"case_id": "sealed_right", "action_mask": 17, "duration_frames": 6,
                 "trigger_after_frames": 0, "split": "sealed_test"},
            ]
            case_file = root / "cases.json"
            case_file.write_text(json.dumps({"cases": cases}))
            for case in cases:
                _write_baseline_run(baseline, case["case_id"], "failed", wrong=True)
            result = stage3.prepare_pilot(
                case_file, baseline, root / "out", root / "start.state", "parent", 2
            )
            ids = [row["case_id"] for row in result["cases"]]
            self.assertEqual(set(ids), {"train_release", "train_left"})
            self.assertNotIn("sealed_right", ids)


class QualityReportTests(unittest.TestCase):
    def test_quality_report_counts_only_supervisable_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.npz"
            n, audit_n = 3, 5
            payload = {
                "frames": np.zeros((n, 160, 240), dtype=np.uint8),
                "masks": np.asarray([1, 32, 33]),
                "teacher_mask": np.ones(n, dtype=np.bool_),
                "supervisable": np.asarray([True, False, True]),
                "frame_numbers": np.arange(n), "frame_ends": np.arange(n) + 4,
                "run_id": np.asarray("case"), "decision_frames": np.asarray(4),
                "fps": np.asarray(59.7),
                "sources": np.asarray(["model", "perturbation", "teacher", "teacher", "model"]),
                "pre_action_frames": np.arange(audit_n),
                "student_masks": np.ones(audit_n), "requested_masks": np.ones(audit_n),
                "executed_masks": np.ones(audit_n),
                "teacher_labels": np.asarray([-1, -1, 1, 33, -1]),
                "override_reasons": np.asarray([""] * audit_n),
                "audit_frame_starts": np.arange(audit_n),
                "audit_frame_ends": np.arange(audit_n) + 4,
                "parent_race_ids": np.asarray(["parent"] * audit_n),
                "case_ids": np.asarray(["train_case"] * audit_n),
            }
            with path.open("wb") as handle:
                np.savez_compressed(handle, **payload)
            report = stage3.quality_report([path])
            self.assertEqual(report["total_supervisable_samples"], 2)
            self.assertEqual(report["action_counts"], {"A": 1, "Left+A": 1})


if __name__ == "__main__":
    unittest.main()
