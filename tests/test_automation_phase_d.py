import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from automation import closed_loop, common, pipeline, posttrain_eval, train  # noqa: E402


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


def make_args(model_id="candidate_d", dry_run=False, pool_version="test-version", **flags):
    argv = [
        "--model-id", model_id,
        "--profile", "single_track_v1",
        "--parent", "Champion",
        "--track", "Peach Circuit",
        "--val-data", str(
            ROOT / "Project2/SupervisedLearning/stage6/data/racing_validation_975.npz"
        ),
    ]
    if pool_version is not None:
        argv.extend(["--pool-version", pool_version])
    for key, value in flags.items():
        if isinstance(value, bool):
            if value:
                argv.append("--" + key.replace("_", "-"))
        else:
            argv.extend(["--" + key.replace("_", "-"), str(value)])
    if dry_run:
        argv.append("--dry-run")
    return posttrain_eval.build_parser().parse_args(argv)


def fake_train(args, runtime):
    candidate_dir = Path(runtime["state_root"]).parent / "models" / "candidates" / args.model_id
    candidate_dir.mkdir(parents=True, exist_ok=True)
    checkpoint = candidate_dir / "model.pt"
    checkpoint.write_bytes(b"candidate-checkpoint")
    manifest = candidate_dir / "manifest.json"
    common.write_json_atomic(manifest, {
        "schema": "automation_candidate_manifest_v1",
        "model_id": args.model_id,
        "best_checkpoint": str(checkpoint),
        "candidate_model_sha256": common.sha256_file(checkpoint),
        "status": "trained",
    })
    return {
        "schema": "automation_posttrain_result_v1",
        "dry_run": False,
        "model_id": args.model_id,
        "candidate_dir": str(candidate_dir),
        "manifest": str(manifest),
        "plan": str(candidate_dir / "plan.json"),
        "composition": {},
        "parent": {"sha256": train.load_profiles()["champion"]["sha256"]},
    }


def fake_evaluation(result, runtime, **kwargs):
    model_id = result["model_id"]
    report_dir = Path(runtime["state_root"]).parent / "reports" / model_id
    report_dir.mkdir(parents=True, exist_ok=True)
    report = report_dir / "evaluation.json"
    common.write_json_atomic(report, {"recommendation": {"decision": "inconclusive"}})
    return {
        "schema": "automation_evaluation_result_v1",
        "report": str(report),
        "recommendation": str(report),
        "decision": "inconclusive",
        "needs_human_confirmation": True,
    }


class ClosedLoopCommandTests(unittest.TestCase):
    def test_builds_normal_and_recovery_commands(self):
        config = closed_loop.load_defaults()
        commands = closed_loop.build_commands("candidate_x", "/tmp/model.pt", config)
        self.assertEqual(set(commands), {"normal", "recovery"})
        self.assertTrue(commands["normal"])
        normal = " ".join(commands["normal"][0]["argv"])
        recovery = " ".join(commands["recovery"][0]["argv"])
        self.assertIn("--state-manifest", normal)
        self.assertIn("--batch-states-only", normal)
        self.assertIn("--auto-load-lua", normal)
        self.assertIn("--no-wait", normal)
        self.assertIn("--cases", recovery)
        self.assertIn("--batch-all-cases", recovery)
        self.assertIn("--batch-repeats", recovery)
        self.assertIn("--state-manifest", recovery)
        self.assertIn("--no-batch-normal", recovery)
        self.assertNotIn("--policy-config", normal + recovery)

    def test_start_states_are_qualified_before_evaluation(self):
        config = closed_loop.load_defaults()
        qualification = closed_loop.qualify_start_states(config)
        self.assertTrue(qualification["ready"], qualification["problems"])
        classes = {
            row["condition_id"] for row in qualification["conditions"]
        }
        self.assertIn("standing_grid_a1", classes)
        self.assertNotIn("start_delay_000", classes)

    def test_unqualified_manifest_is_rejected(self):
        config = closed_loop.load_defaults()
        broken = json.loads(json.dumps(config))
        broken["closed_loop"]["normal"]["state_manifest"] = (
            "Project2/SupervisedLearning/stage6/evaluation/cases/normal_3.json"
        )
        qualification = closed_loop.qualify_start_states(broken)
        self.assertFalse(qualification["ready"])
        self.assertTrue(any("start_delay" in problem for problem in qualification["problems"]))

    def test_completed_segment_is_skipped_and_lock_blocks_new_work(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            output = root / "normal"
            output.mkdir()
            (output / "summary.json").write_text(
                json.dumps({"end_reason": "official_finish_candidate"}), encoding="utf-8"
            )
            command = {
                "argv": ["python", "baseline_eval.py"],
                "output_root": str(output), "expected": 1,
            }
            skipped = closed_loop.run_segment(runtime, "normal", command)
            self.assertEqual(skipped["status"], "skipped_completed")

            empty = root / "recovery"
            command["output_root"] = str(empty)
            lock = common.SimulatorLock(
                runtime["simulator_lock"], "play_collect", "manual play"
            )
            with lock:
                blocked = closed_loop.run_segment(runtime, "recovery", command)
            self.assertEqual(blocked["status"], "failed")
            self.assertIn("locked", blocked["technical_failure"])


class PipelineResumeTests(unittest.TestCase):
    def test_dry_run_persists_job(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            result = {
                "schema": "automation_posttrain_result_v1",
                "dry_run": True, "model_id": "dry_job",
                "plan": str(root / "plan.json"), "composition": {},
            }
            with mock.patch.object(pipeline.train, "run", return_value=result) as train_mock, \
                    mock.patch.object(pipeline.evaluate, "from_posttrain",
                                      return_value=fake_evaluation(result, runtime)):
                outcome = pipeline.run(make_args("dry_job", dry_run=True), runtime)
            self.assertEqual(outcome["status"], "dry_run")
            self.assertEqual(train_mock.call_count, 1)
            job = pipeline.load_job(runtime, "dry_job")
            self.assertEqual(job["status"], "dry_run")
            self.assertEqual(job["steps"]["posttrain"]["status"], "completed")
            self.assertEqual(job["steps"]["closed_loop"]["status"], "skipped")

    def test_blocked_evaluation_resumes_without_retraining(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            args = make_args("candidate_resume")
            blocked = {
                "schema": "automation_closed_loop_execution_v1",
                "status": "blocked", "reason": "mgba unavailable",
                "technical_failures": [], "segments": {},
                "candidate_roots": [],
            }
            completed = dict(blocked, status="completed", reason=None)
            with mock.patch.object(pipeline.train, "run", side_effect=fake_train) as train_mock, \
                    mock.patch.object(pipeline.evaluate, "evaluate_offline",
                                      return_value={"status": "computed"}), \
                    mock.patch.object(pipeline.evaluate, "from_posttrain",
                                      side_effect=fake_evaluation) as report_mock, \
                    mock.patch.object(pipeline.closed_loop, "run_all",
                                      side_effect=[blocked, completed]):
                first = pipeline.run(args, runtime)
                self.assertEqual(first["status"], "blocked")
                self.assertEqual(train_mock.call_count, 1)
                self.assertEqual(report_mock.call_count, 1)
                resumed = pipeline.resume_evaluation("candidate_resume", runtime)
                self.assertEqual(resumed["status"], "completed")
                self.assertEqual(train_mock.call_count, 1)
                self.assertEqual(report_mock.call_count, 2)
            job = pipeline.load_job(runtime, "candidate_resume")
            self.assertEqual(job["steps"]["posttrain"]["status"], "completed")
            self.assertEqual(job["steps"]["closed_loop"]["status"], "completed")

    def test_status_reports_current_champion(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            report = pipeline.status(runtime)
            self.assertEqual(report["champion"]["model_id"], "stage4_combined")


class LifecycleTests(unittest.TestCase):
    def _fresh_checkpoint(self, candidate_dir: Path) -> Path:
        candidate_dir.mkdir(parents=True, exist_ok=True)
        checkpoint = candidate_dir / "model.pt"
        checkpoint.write_bytes(b"candidate-checkpoint-" + candidate_dir.name.encode())
        return checkpoint

    def test_full_lifecycle_and_rollback_use_dynamic_champion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            profiles = train.load_profiles()
            champion_before = common.sha256_file(
                common.resolve_path(profiles["champion"]["checkpoint"])
            )

            def trainer_stub(args):
                self._fresh_checkpoint(Path(args.output).parent)
                common.write_json_atomic(
                    Path(args.output).parent / "train_log_20260101_000000.json",
                    {"epochs": args.epochs},
                )
                return 0

            with mock.patch.object(train.trainer, "train", trainer_stub):
                first = train.run(make_args("gen1", pool_version=None), runtime)
            report = Path(first["candidate_dir"]) / "recommendation.json"
            common.write_json_atomic(report, {"decision": "promote"})
            train.mark_evaluated(runtime, "gen1", report, "promote")
            promoted = train.record_promotion(runtime, "gen1", approved=True)
            self.assertEqual(promoted["new_champion"], "gen1")

            next_parent = train.resolve_parent(profiles, runtime, "Champion")
            self.assertEqual(next_parent["model_id"], "gen1")
            self.assertEqual(next_parent["sha256"], promoted["sha256"])

            with mock.patch.object(train.trainer, "train", trainer_stub):
                second = train.run(make_args("gen2", pool_version=None), runtime)
            plan = common.read_json(Path(second["candidate_dir"]) / "plan.json")
            self.assertEqual(plan["parent"]["model_id"], "gen1")

            rolled = train.record_rollback(runtime, "stage4_combined", approved=True)
            self.assertEqual(rolled["restored_champion"], "stage4_combined")
            self.assertEqual(
                train.resolve_parent(profiles, runtime, "Champion")["model_id"],
                "stage4_combined",
            )
            self.assertEqual(
                common.sha256_file(common.resolve_path(profiles["champion"]["checkpoint"])),
                champion_before,
            )

    def test_promotion_guards(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            checkpoint = self._fresh_checkpoint(
                Path(runtime["state_root"]).parent / "models/candidates/guarded"
            )
            common.append_jsonl_unique(train._model_registry(runtime), [{
                "entry_id": "dry-candidate", "model_id": "dry_candidate",
                "role": "Candidate", "status": "dry_run",
                "checkpoint": str(checkpoint), "sha256": common.sha256_file(checkpoint),
            }, {
                "entry_id": "trained-candidate", "model_id": "trained_candidate",
                "role": "Candidate", "status": "trained",
                "checkpoint": str(checkpoint), "sha256": common.sha256_file(checkpoint),
            }])
            with self.assertRaisesRegex(ValueError, "human confirmation"):
                train.record_promotion(runtime, "trained_candidate")
            with self.assertRaisesRegex(ValueError, "evaluation"):
                train.record_promotion(runtime, "trained_candidate", approved=True)
            with self.assertRaisesRegex(ValueError, "evaluation"):
                train.record_promotion(runtime, "dry_candidate", approved=True)


if __name__ == "__main__":
    unittest.main()
