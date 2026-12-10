import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from automation import common, posttrain_eval, train  # noqa: E402

SUPERVISED = ROOT / "Project2" / "SupervisedLearning"
REPLAY_A = str(SUPERVISED / "stage6/peach_racing/v8_normal_replay.npz")
REPLAY_B = str(SUPERVISED / "stage6/peach_racing/peach_racing_train_pool.npz")
VAL = str(SUPERVISED / "stage6/data/racing_validation_975.npz")
LEGACY_UNLABELED = str(SUPERVISED / "stage6/data/legacy_train_1947.npz")
RIVERSIDE = str(SUPERVISED / "stage6/data/racing_train_1749.npz")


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


def make_args(model_id="candidate_test", profile="single_track_v1", dry_run=True,
              tracks=None, pool_version=None, replay=None, val_data=None,
              replay_track=None, default_replay=True, repeat_source=None,
              runtime=None):
    argv = []
    if runtime:
        argv.extend(["--runtime", str(runtime)])
    argv.extend([
        "--model-id", model_id,
        "--profile", profile,
        "--parent", "Champion",
    ])
    for value in (tracks if tracks is not None else ["Peach Circuit"]):
        argv.extend(["--track", value])
    for value in (replay if replay is not None else [REPLAY_A, REPLAY_B]):
        argv.extend(["--replay", value])
    for value in replay_track or []:
        argv.extend(["--replay-track", value])
    for value in (val_data if val_data is not None else [VAL]):
        argv.extend(["--val-data", value])
    for value in repeat_source or []:
        argv.extend(["--repeat-source", value])
    if not default_replay:
        argv.append("--no-default-replay")
    if pool_version:
        argv.extend(["--pool-version", pool_version])
    if dry_run:
        argv.append("--dry-run")
    return posttrain_eval.build_parser().parse_args(argv)


def runtime_with_pool_state(root: Path) -> dict:
    state_dir = root / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    for name in ("dataset_state.json", "dataset_registry.jsonl"):
        shutil.copy2(ROOT / "automation" / "state" / name, state_dir / name)
    runtime = make_runtime(root)
    runtime["raw_root"] = str(ROOT / "automation" / "raw")
    return runtime


class ChampionRegistryTests(unittest.TestCase):
    def test_champion_registered_once_with_verified_sha(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            profiles = train.load_profiles()
            first = train.ensure_champion_registry(profiles, runtime)
            second = train.ensure_champion_registry(profiles, runtime)
            rows = common.load_jsonl(train._model_registry(runtime))
            champions = [row for row in rows if row.get("role") == "Champion"]
            self.assertEqual(len(champions), 1)
            self.assertEqual(first["model_id"], "stage4_combined")
            self.assertEqual(second["sha256"], first["sha256"])
            self.assertEqual(champions[0]["sha256"], profiles["champion"]["sha256"])

    def test_candidate_output_cannot_equal_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            profiles = train.load_profiles()
            parent = train.resolve_parent(profiles, runtime, "Champion")
            directory_path = Path(runtime["state_root"]).parent / "models" / "candidates" / "candidate_test"
            directory_path.mkdir(parents=True)
            with self.assertRaisesRegex(FileExistsError, "refusing to overwrite"):
                train.run(make_args(), runtime)


class DryRunTests(unittest.TestCase):
    def test_dry_run_uses_historical_data_and_writes_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            result = train.run(make_args(), runtime)
            self.assertTrue(result["dry_run"])
            plan_path = Path(result["plan"])
            self.assertTrue(plan_path.exists())
            plan = common.read_json(plan_path)
            self.assertEqual(plan["status"], "dry_run")
            self.assertEqual(plan["parent"]["model_id"], "stage4_combined")
            self.assertEqual(plan["parent"]["sha256"],
                             train.load_profiles()["champion"]["sha256"])
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["replay_files"], 3)
            self.assertEqual(composition["train_samples"], 3519)
            self.assertEqual(composition["train_track_counts"], {"Peach Circuit": 3519})
            self.assertEqual(composition["validation_samples"], 975)
            self.assertEqual(composition["dedupe"]["removed_total"], 770)
            self.assertEqual(composition["dedupe"]["content_identity_hits"], 770)
            self.assertEqual(composition["certified_replay"][0]["samples"], 1562)
            candidate_dir = plan_path.parent
            self.assertFalse((candidate_dir / "model.pt").exists())
            entries = common.load_jsonl(train._model_registry(runtime))
            self.assertTrue(any(row.get("status") == "dry_run" for row in entries))

    def test_cross_source_dedupe_keeps_superset_only(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            result = train.run(make_args(
                default_replay=False, replay=[REPLAY_A, REPLAY_B]
            ), runtime)
            plan = common.read_json(Path(result["plan"]))
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["dedupe"]["removed_total"], 385)
            self.assertEqual(composition["train_samples"], 1957)
            self.assertEqual(composition["train_source_categories"]["v8_normal_replay"], 385)
            self.assertEqual(len(plan["sources"]["train_files"]), 1)

    def test_content_dedupe_removes_legacy_original_overlap(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            result = train.run(make_args(replay=[REPLAY_A, REPLAY_B]), runtime)
            plan = common.read_json(Path(result["plan"]))
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["dedupe"]["removed_total"], 770)
            self.assertEqual(composition["dedupe"]["content_identity_hits"], 770)
            self.assertEqual(composition["train_samples"], 3519)
            certified = composition["certified_replay"][0]
            self.assertEqual(certified["samples"], 1562)
            self.assertEqual(certified["source_categories"], {
                "original_demonstration": 207,
                "controlled_recovery": 767,
                "policy_correction": 588,
            })

    def test_certified_legacy_replay_preserves_categories(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            result = train.run(make_args(
                replay=[LEGACY_UNLABELED], default_replay=False
            ), runtime)
            plan = common.read_json(Path(result["plan"]))
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["train_samples"], 1947)
            self.assertEqual(composition["train_track_counts"], {"Peach Circuit": 1947})
            certified = composition["certified_replay"][0]
            self.assertEqual(certified["status"], "certified_prior_audit")
            self.assertEqual(certified["source_categories"], {
                "original_demonstration": 592,
                "controlled_recovery": 767,
                "policy_correction": 588,
            })
            self.assertEqual(set(certified["preserve_categories"]), {
                "base_driving", "recovery", "policy_correction",
            })

    def test_pool_version_includes_phase_a_samples(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = runtime_with_pool_state(root)
            runtime_path = root / "runtime.json"
            common.write_json_atomic(runtime_path, runtime)
            version = common.read_json(root / "state" / "dataset_state.json")["dataset_version"]
            result = train.run(make_args(
                runtime=runtime_path,
                pool_version=version,
                replay=[REPLAY_A, REPLAY_B],
            ), runtime)
            plan = common.read_json(Path(result["plan"]))
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["pool_dataset_version"], version)
            self.assertEqual(composition["pool_train_samples"], 166)
            self.assertEqual(composition["train_source_categories"]["Racing"], 166)
            self.assertEqual(composition["train_samples"], 3685)
            self.assertEqual(composition["dedupe"]["removed_total"], 770)
            self.assertEqual(composition["dedupe"]["content_identity_hits"], 770)

    def test_repeat_source_is_explicit_after_dedupe(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            result = train.run(make_args(
                default_replay=False,
                replay=[REPLAY_B],
                repeat_source=[f"{REPLAY_B}=2"],
            ), runtime)
            plan = common.read_json(Path(result["plan"]))
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["train_samples"], 3914)
            self.assertEqual(composition["repeated_sampling"]["applied"][0]["count"], 2)

    def test_repeated_model_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            train.run(make_args(model_id="repeat_candidate"), runtime)
            with self.assertRaises(FileExistsError):
                train.run(make_args(model_id="repeat_candidate"), runtime)

    def test_multi_track_profile_requires_explicit_tracks(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            with self.assertRaisesRegex(ValueError, "Explicit --track is required"):
                train.run(make_args(profile="multi_track_v1", tracks=[]), runtime)

    def test_missing_dataset_state_rejects_pool_version(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            with self.assertRaisesRegex(ValueError, "No dataset state"):
                train.run(make_args(pool_version="abc"), runtime)


class TrainerArgTests(unittest.TestCase):
    def test_trainer_args_use_parent_validation_and_output_path(self):
        profiles = train.load_profiles()
        runtime = make_runtime(Path("/tmp/automation_phase_b_test"))
        parent = train.resolve_parent(profiles, runtime, "Champion")
        candidate_dir = Path("/tmp/candidate_test")
        sources = {
            "train_files": [{"path": REPLAY_A}],
            "val_files": [{"path": VAL, "run_ids": ["val_run"]}],
            "test_files": [],
        }
        args = train.build_trainer_args(
            parent, candidate_dir, sources, profiles["profiles"]["single_track_v1"]
        )
        self.assertEqual(args.resume, parent["checkpoint"])
        self.assertEqual(args.output, str(candidate_dir / "model.pt"))
        self.assertEqual(args.val_run_ids, ["val_run"])
        self.assertIn(VAL, args.data)
        self.assertEqual(args.val_runs, 1)
        self.assertEqual(args.epochs, 6)
        self.assertEqual(args.seed, 2026)

    def test_validation_split_reaches_the_real_trainer_interface(self):
        from src import dataset

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            profiles = train.load_profiles()
            candidate_dir = root / "candidate"
            args = make_args(model_id="val_interface", dry_run=True)
            sources = train.resolve_sources(
                args, runtime, profiles, candidate_dir
            )
            parent = train.resolve_parent(profiles, runtime, "Champion")
            trainer_args = train.build_trainer_args(
                parent, candidate_dir, sources,
                profiles["profiles"]["single_track_v1"],
            )
            splits = dataset.split_runs(
                trainer_args.data,
                val_runs=trainer_args.val_runs,
                test_runs=trainer_args.test_runs,
                train_run_ids=trainer_args.train_run_ids,
                val_run_ids=trainer_args.val_run_ids,
                test_run_ids=trainer_args.test_run_ids,
            )
            self.assertTrue(splits["val"])
            self.assertTrue(all(
                "racing_validation_975" in path.name for path in splits["val"]
            ))
            self.assertFalse(any(
                "racing_validation_975" in path.name for path in splits["train"]
            ))
            self.assertEqual(trainer_args.epochs, 6)
            self.assertEqual(trainer_args.correction_repeat, 2)


class CandidateManifestTests(unittest.TestCase):
    def test_real_training_manifest_records_lineage_and_sha(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            profiles = train.load_profiles()
            champion_sha_before = common.sha256_file(
                common.resolve_path(profiles["champion"]["checkpoint"])
            )

            def fake_train(args):
                Path(args.output).write_bytes(b"candidate-checkpoint")
                stamp = Path(args.output).parent / "train_log_20260101_000000.json"
                common.write_json_atomic(stamp, {"epochs": args.epochs})
                return 0

            with mock.patch.object(train.trainer, "train", fake_train):
                result = train.run(make_args(dry_run=False, model_id="trained_test"), runtime)
            manifest = common.read_json(result["manifest"])
            self.assertEqual(manifest["status"], "trained")
            self.assertEqual(manifest["parent_model_id"], "stage4_combined")
            self.assertEqual(manifest["parent_sha256"], champion_sha_before)
            self.assertEqual(manifest["composition"]["train_samples"], 3519)
            self.assertTrue(manifest["train_log"])
            entries = common.load_jsonl(train._model_registry(runtime))
            trained = [row for row in entries if row.get("status") == "trained"]
            self.assertEqual(len(trained), 1)
            self.assertEqual(
                common.sha256_file(common.resolve_path(profiles["champion"]["checkpoint"])),
                champion_sha_before,
            )


class TrackIsolationTests(unittest.TestCase):
    def _mixed_npz(self, path: Path) -> None:
        np.savez(
            path,
            frames=np.zeros((4, 160, 240), dtype=np.uint8),
            masks=np.asarray([1, 17, 1, 17], dtype=np.int64),
            frame_numbers=np.asarray([100, 101, 102, 103], dtype=np.int64),
            tracks=np.asarray([
                "Peach Circuit", "Riverside Park",
                "Peach Circuit", "Riverside Park",
            ]),
            run_ids=np.asarray(["mixed"] * 4),
            decision_frames=np.asarray(4),
            fps=np.asarray(59.7275),
            class_masks=np.asarray([1, 17, 33], dtype=np.int64),
        )

    def test_mixed_replay_is_filtered_to_selected_track(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            mixed = root / "mixed.npz"
            self._mixed_npz(mixed)
            result = train.run(
                make_args(replay=[str(mixed)], default_replay=False), runtime
            )
            plan = common.read_json(Path(result["plan"]))
            train_file = next(
                item for item in plan["sources"]["train_files"]
                if "filtered" in item["path"]
            )
            with np.load(train_file["path"]) as data:
                self.assertEqual(data["frames"].shape[0], 2)
                self.assertEqual(set(data["tracks"].tolist()), {"Peach Circuit"})
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["train_samples"], 2)
            self.assertEqual(composition["train_track_counts"], {"Peach Circuit": 2})

    def test_riverside_only_replay_is_rejected_for_single_track(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            with self.assertRaisesRegex(ValueError, "No samples"):
                train.run(
                    make_args(replay=[RIVERSIDE], default_replay=False), runtime
                )

    def test_unlabeled_replay_requires_explicit_declaration(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = make_runtime(root)
            unlabeled = root / "unlabeled.npz"
            np.savez(
                unlabeled,
                frames=np.zeros((2, 160, 240), dtype=np.uint8),
                masks=np.asarray([1, 17], dtype=np.int64),
            )
            with self.assertRaisesRegex(ValueError, "no track provenance"):
                train.run(
                    make_args(replay=[str(unlabeled)], default_replay=False),
                    runtime,
                )
            result = train.run(make_args(
                model_id="declared_replay",
                replay=[str(unlabeled)],
                replay_track=[f"{unlabeled}=Peach Circuit"],
                default_replay=False,
            ), runtime)
            plan = common.read_json(Path(result["plan"]))
            composition = plan["sources"]["composition"]
            self.assertEqual(composition["train_samples"], 2)
            self.assertEqual(composition["train_track_counts"], {"Peach Circuit": 2})

    def test_explicit_track_is_required(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            with self.assertRaisesRegex(ValueError, "Explicit --track is required"):
                train.run(make_args(tracks=[]), runtime)


class ChampionIterationTests(unittest.TestCase):
    def test_promoted_candidate_becomes_next_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            profiles = train.load_profiles()

            def fake_train(args):
                Path(args.output).write_bytes(b"candidate-checkpoint")
                common.write_json_atomic(
                    Path(args.output).parent / "train_log_20260101_000000.json",
                    {"epochs": args.epochs},
                )
                return 0

            with mock.patch.object(train.trainer, "train", fake_train):
                first = train.run(make_args(dry_run=False, model_id="gen1"), runtime)
            report_path = Path(first["candidate_dir"]) / "recommendation.json"
            common.write_json_atomic(report_path, {"decision": "promote"})
            train.mark_evaluated(runtime, "gen1", report_path, "promote")
            promotion = train.record_promotion(runtime, "gen1", approved=True)
            self.assertEqual(promotion["old_champion"], "stage4_combined")
            parent = train.resolve_parent(profiles, runtime, "Champion")
            self.assertEqual(parent["model_id"], "gen1")
            self.assertEqual(parent["sha256"], promotion["sha256"])
            latest = common.latest_by_key(train._model_registry(runtime), "model_id")
            self.assertEqual(latest["stage4_combined"]["role"], "Archived")

            second = train.run(make_args(dry_run=True, model_id="gen2"), runtime)
            plan = common.read_json(Path(second["plan"]))
            self.assertEqual(plan["parent"]["model_id"], "gen1")
            self.assertEqual(plan["parent"]["sha256"], promotion["sha256"])

    def test_failed_candidate_does_not_replace_champion(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = make_runtime(Path(directory))
            profiles = train.load_profiles()
            before = train.resolve_parent(profiles, runtime, "Champion")
            train.run(make_args(dry_run=True, model_id="not_promoted"), runtime)
            after = train.resolve_parent(profiles, runtime, "Champion")
            self.assertEqual(after["model_id"], before["model_id"])
            self.assertEqual(after["sha256"], before["sha256"])


if __name__ == "__main__":
    unittest.main()
