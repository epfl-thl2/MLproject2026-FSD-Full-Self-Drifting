"""Correct validation policy without rewriting a completed recording's evidence."""

import json
from pathlib import Path
import tempfile
import unittest

from test_lap_replay import build_archive, HAS_LUA
from Project2.prediction.src import lap_revalidation as validation, recording_archive as archive
from Project2.prediction.src import lap_recorder as lap, lap_replay as replay


@unittest.skipUnless(HAS_LUA, "optional lupa runtime unavailable")
class RevalidationTests(unittest.TestCase):
    def test_old_false_rejection_rechecked_without_changing_original_files(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "recording"
            build_archive(source, stepped_checkpoints=True)
            original = json.loads((source / "lap_report.json").read_text())
            original.update(complete_lap=False, reasons=["insufficient_checkpoint_coverage"])
            lap.common.write_json(source / "lap_report.json", original)
            archive.seal_archive(source)
            original_integrity = (source / "integrity.json").read_bytes()
            result, report_path = validation.revalidate(source)
            self.assertTrue(result["report"]["complete_lap"])
            self.assertFalse(result["original_report"]["complete_lap"])
            self.assertEqual((source / "integrity.json").read_bytes(), original_integrity)
            self.assertTrue(archive.verify_archive(source)["passed"])
            self.assertEqual(json.loads((source / "lap_report.json").read_text()), original)
            self.assertTrue(archive.effective_lap_report(source)["complete_lap"])
            self.assertTrue(lap.sample_recording(source, count=4).is_file())
            self.assertEqual(len(replay.load_recording(source, frames=60)[0]), 61)
            report_path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "report changed"):
                archive.effective_lap_report(source)

    def test_corrupt_files_cannot_be_revalidated(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "recording"
            build_archive(source, stepped_checkpoints=True)
            next((source / "frames").glob("*.png")).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "integrity failed"):
                validation.revalidate(source)
            self.assertFalse((source / "validation.json").exists())

    def test_missing_done_or_disagreeing_trace_stays_incomplete(self):
        for corruption in ("missing_done", "trace_changed"):
            with self.subTest(corruption=corruption), tempfile.TemporaryDirectory() as temp:
                source = Path(temp) / "recording"
                build_archive(source, stepped_checkpoints=True)
                if corruption == "missing_done":
                    path = source / "raw_stream.jsonl"
                    rows = path.read_text().splitlines()
                    path.write_text("\n".join(rows[:-1]) + "\n")
                else:
                    path = source / "trace.jsonl"
                    rows = [json.loads(line) for line in path.read_text().splitlines()]
                    next(row for row in rows if row["type"] == "frame")["telemetry"]["speed"] = 999
                    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
                archive.seal_archive(source)
                result, _ = validation.revalidate(source)
                self.assertFalse(result["report"]["complete_lap"])
                with self.assertRaisesRegex(ValueError, "full-lap checks"):
                    lap.sample_recording(source, count=4)


if __name__ == "__main__":
    unittest.main()
