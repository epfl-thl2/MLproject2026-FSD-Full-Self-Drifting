import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from automation import common, evaluate  # noqa: E402

MODEL_SHA = "a" * 64
PARENT_SHA = "b" * 64
STATE_SHA = "c" * 64


def make_runtime(root: Path) -> dict:
    return {
        "raw_root": str(root / "raw"),
        "state_root": str(root / "state"),
        "pool_root": str(root / "pools"),
        "simulator_lock": str(root / "state/simulator.lock"),
        "default_collection_id": "human_passive_recording",
        "port": 0,
        "capture_every": 4,
    }


def write_run(root: Path, name: str, model_sha: str, condition_id: str,
              *, success: bool, seconds: float | None,
              recovery: bool | None = None) -> Path:
    run_dir = root / name
    run_dir.mkdir(parents=True, exist_ok=True)
    telemetry = {
        "lap": 2005, "cp": 0, "race_state": 81, "isGoingBackwards": 8,
        "terrainType": 1, "frame": 100, "time": 1000, "speed": 0,
    }
    manifest = {
        "schema": "baseline_evaluation_manifest_v1",
        "checkpoint": {"path": f"/tmp/{model_sha[:8]}.pt", "sha256": model_sha},
        "start_state": {"path": "/tmp/state.state", "sha256": STATE_SHA},
        "condition_id": condition_id,
        "expected_start_telemetry": telemetry,
        "case": None,
    }
    summary = {
        "schema": "baseline_evaluation_run_v1",
        "run_id": name,
        "end_reason": "official_finish_candidate" if success else "budget_termination",
        "official_finish": {"game_time_raw": int(seconds * 100)} if success else None,
        "lap3_crossing": {"game_time_raw": int(seconds * 100)} if success else None,
        "official_game_time_seconds": seconds,
        "recovery": {"status": "success" if recovery else "failed"}
        if recovery is not None else None,
    }
    events = [
        {"type": "start_state_validation", "actual": telemetry, "mismatches": []},
        {"type": "run_start", "state": telemetry},
    ]
    common.write_json_atomic(run_dir / "manifest.json", manifest)
    common.write_json_atomic(run_dir / "summary.json", summary)
    (run_dir / "events.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in events), encoding="utf-8"
    )
    return run_dir


def synthetic_offline() -> dict:
    return {
        "status": "reused",
        "candidate": {
            "splits": {
                "racing_validation": {
                    "accuracy": 0.90, "macro_recall": 0.85,
                }
            }
        },
        "baseline": [{
            "splits": {
                "racing_validation": {
                    "accuracy": 0.88, "macro_recall": 0.84,
                }
            }
        }],
    }


class PromotionRulesTests(unittest.TestCase):
    def test_rules_are_frozen_and_require_human_confirmation(self):
        rules = evaluate.load_promotion_rules()
        self.assertTrue(rules["frozen_before_evaluation"])
        self.assertTrue(rules["needs_human_confirmation"])
        self.assertIn("min_paired_improvements", rules["evidence_requirements"])


class BaselineRegistryTests(unittest.TestCase):
    def test_imports_existing_runs_without_simulator(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            baseline_root = root / "peach_racing_closed_loop"
            for index in range(2):
                write_run(
                    baseline_root, f"combined_{index:02d}", PARENT_SHA,
                    f"standing_grid_{index:02d}", success=True, seconds=160.0,
                )
            result = evaluate.import_baselines(runtime, [baseline_root])
            self.assertEqual(result["runs_seen"], 2)
            self.assertEqual(result["baselines_added"], 1)
            rows = common.load_jsonl(evaluate._baseline_registry(runtime))
            self.assertEqual(len(rows), 1)
            row = rows[0]
            self.assertEqual(row["model_sha256"], PARENT_SHA)
            self.assertEqual(row["repeats"], 2)
            self.assertEqual(row["track"], "Peach Circuit")
            self.assertTrue(all(
                item["both_checks_passed"] for item in row["start_validity"]
            ))
            self.assertTrue(row["scope_note"].startswith("historical evidence only"))
            again = evaluate.import_baselines(runtime, [baseline_root])
            self.assertEqual(again["baselines_added"], 0)

    def test_reuses_frozen_offline_report(self):
        champion_sha = common.read_json(
            ROOT / "automation/config/training_profiles_v1.json"
        )["champion"]["sha256"]
        offline = evaluate.reuse_offline(champion_sha)
        self.assertEqual(offline["status"], "reused")
        self.assertTrue(offline["sources"])
        self.assertTrue(offline["baseline"])


class ClosedLoopEvidenceTests(unittest.TestCase):
    def test_paired_evidence_and_start_validity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            baseline_root = root / "peach_racing_closed_loop"
            candidate_root = root / "candidate_runs"
            for index in range(3):
                condition = f"standing_grid_{index:02d}"
                write_run(
                    baseline_root, f"combined_{index:02d}", PARENT_SHA, condition,
                    success=index == 2,
                    seconds=170.0 + index,
                )
                write_run(
                    candidate_root, f"candidate_{index:02d}", MODEL_SHA, condition,
                    success=True,
                    seconds=160.0 + index,
                )
            evidence = evaluate.collect_closed_loop(
                runtime, [candidate_root], MODEL_SHA, PARENT_SHA,
                baseline_roots=[baseline_root],
            )
            self.assertEqual(evidence["status"], "completed")
            self.assertIn("Peach Circuit", evidence["by_track"])
            self.assertEqual(evidence["start_validity"]["checked"], 3)
            self.assertEqual(evidence["start_validity"]["passed"], 3)
            normal = evidence["buckets"]["normal"]
            self.assertEqual(normal["candidate"]["attempts"], 3)
            self.assertEqual(normal["baseline"]["attempts"], 3)
            self.assertEqual(normal["paired"]["primary_improvements"], 2)
            self.assertEqual(normal["paired"]["primary_regressions"], 0)
            racing = evidence["buckets"]["racing"]
            self.assertEqual(racing["paired"]["seconds_improvements"], 3)


class RecommendationTests(unittest.TestCase):
    def test_promote_requires_evidence_and_human_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            baseline_root = root / "peach_racing_closed_loop"
            candidate_root = root / "candidate_runs"
            for index in range(3):
                condition = f"standing_grid_{index:02d}"
                write_run(
                    baseline_root, f"combined_{index:02d}", PARENT_SHA, condition,
                    success=index == 2, seconds=170.0 + index,
                )
                write_run(
                    candidate_root, f"candidate_{index:02d}", MODEL_SHA, condition,
                    success=True, seconds=160.0 + index,
                )
            evidence = evaluate.collect_closed_loop(
                runtime, [candidate_root], MODEL_SHA, PARENT_SHA,
                baseline_roots=[baseline_root],
            )
            recommendation = evaluate.recommend(
                runtime, "candidate_test", synthetic_offline(), evidence
            )
            self.assertEqual(recommendation["decision"], "promote")
            self.assertTrue(recommendation["needs_human_confirmation"])
            self.assertTrue(recommendation["primary_positive_evidence"])

    def test_dry_run_is_inconclusive_without_candidate_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            recommendation = evaluate.recommend(
                runtime, "dry_candidate", synthetic_offline(), None
            )
            self.assertEqual(recommendation["decision"], "inconclusive")
            self.assertIn("no candidate closed-loop evidence", recommendation["reasons"])


class PosttrainIntegrationTests(unittest.TestCase):
    def test_dry_run_writes_evaluation_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            empty_baseline_root = root / "empty_baseline"
            empty_baseline_root.mkdir()
            result = evaluate.from_posttrain(
                {
                    "schema": "automation_posttrain_result_v1",
                    "dry_run": True,
                    "model_id": "dry_eval",
                    "parent": {"sha256": PARENT_SHA},
                    "composition": {},
                },
                runtime,
                baseline_roots=[empty_baseline_root],
            )
            self.assertEqual(result["decision"], "inconclusive")
            report = common.read_json(result["report"])
            self.assertEqual(report["schema"], "automation_evaluation_report_v1")
            self.assertTrue(report["dry_run"])
            self.assertTrue(Path(result["recommendation"]).exists())


if __name__ == "__main__":
    unittest.main()
