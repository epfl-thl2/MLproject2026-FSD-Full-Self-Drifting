"""Unit tests for the Stage 3 human-correction collection profile.

These tests exercise the pure-logic pieces of Stage 3 without mGBA or keyboard:

* ``normalize_teacher_mask`` and the human_correction state machine branch
  (E pauses, Y/N/D semantics, executed-action clamping).
* Cross-session progress tracking (New / Resume / Append bookkeeping).
* Stage 4 dataset discovery that only picks up ``success`` runs.
* Stage 3 manifest metadata fields.
"""

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

SUPERVISED = Path(__file__).resolve().parents[1] / "Project2" / "SupervisedLearning"
sys.path.insert(0, str(SUPERVISED))

from src import collect, dataset, stage2_manifest, steering  # noqa: E402
from src.control_source import (  # noqa: E402
    ActionSource,
    ControlInputs,
    ControlState,
    ControlStateMachine,
    SessionDecision,
    normalize_teacher_mask,
)

CLASS_MASKS = [1, 17, 33]
DECISION_FRAMES = 4
FPS = 60


def _limiter():
    return steering.SteeringLimiter(max_seconds=0.3, fps=FPS, accelerate_mask=1)


def _inputs(frame, predicted_mask=1, teacher_mask=0, **keys):
    return ControlInputs(
        frame_now=frame,
        predicted_mask=predicted_mask,
        teacher_mask=teacher_mask,
        **keys,
    )


def _args(**overrides):
    argv = ["--checkpoint", "ckpt.pt", "--mode", "recovery", "--stage3"]
    parser = collect.build_parser()
    args = parser.parse_args(argv)
    for key, value in overrides.items():
        setattr(args, key, value)
    return args


class Stage3NormalizeTests(unittest.TestCase):
    def test_normalize_clamps_to_three_actions(self):
        self.assertEqual(normalize_teacher_mask(0), 1)     # nothing -> A
        self.assertEqual(normalize_teacher_mask(1), 1)     # A -> A
        self.assertEqual(normalize_teacher_mask(16), 17)   # Right -> A+Right
        self.assertEqual(normalize_teacher_mask(32), 33)   # Left -> A+Left
        self.assertEqual(normalize_teacher_mask(17), 17)   # A+Right -> A+Right
        self.assertEqual(normalize_teacher_mask(33), 33)   # A+Left -> A+Left
        self.assertEqual(normalize_teacher_mask(48), 1)    # Left+Right -> A
        self.assertEqual(normalize_teacher_mask(49), 1)    # A+Left+Right -> A

    def test_normalize_only_emits_known_classes(self):
        for intent in range(0, 256):
            executed = normalize_teacher_mask(intent)
            self.assertIn(executed, CLASS_MASKS)


class Stage3ControlSourceTests(unittest.TestCase):
    def _sm(self):
        return ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="racing", racing_auto_teacher=True, human_correction=True,
            model_limiter=_limiter(),
        )

    def test_teacher_action_is_clamped(self):
        sm = self._sm()
        # Simulate the post-C correction segment: only these steps are labels.
        sm.correction_active = True
        # Raw intent Right (16) is executed as A+Right (17).
        d = sm.decide(_inputs(0, teacher_mask=16))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertEqual(d.executed_mask, 17)
        self.assertEqual(d.intent_mask, 16)
        self.assertTrue(d.supervisable)

    def test_emergency_t_takeover_is_not_a_training_label(self):
        sm = self._sm()
        # T is an emergency takeover, not the C-initiated correction segment.
        d = sm.decide(_inputs(0, teacher_mask=17, takeover_key_held=True))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertFalse(d.supervisable)
        self.assertFalse(sm.correction_active)
        self.assertEqual(d.intent_mask, 17)
        self.assertEqual(d.executed_mask, 17)

    def test_E_pauses_and_asks_ynd(self):
        sm = self._sm()
        sm.decide(_inputs(0, teacher_mask=17))
        d = sm.decide(_inputs(4, teacher_mask=0, end_teaching_key_held=True))
        self.assertEqual(d.state, ControlState.SESSION_END)
        self.assertTrue(d.pause_simulator)
        self.assertEqual(d.session_decision, SessionDecision.PENDING)
        self.assertFalse(sm.teacher_latched)

    def test_Y_success_N_failure_D_retry(self):
        sm = self._sm()
        sm.decide(_inputs(0, teacher_mask=17))
        sm.decide(_inputs(4, end_teaching_key_held=True))
        # Y -> SAVE (success)
        d = sm.decide(_inputs(8, save_key_held=True))
        self.assertEqual(d.session_decision, SessionDecision.SAVE)
        # N -> FAIL (failure archive)
        sm2 = self._sm()
        sm2.decide(_inputs(0, teacher_mask=17))
        sm2.decide(_inputs(4, end_teaching_key_held=True))
        d = sm2.decide(_inputs(8, retry_key_held=True))
        self.assertEqual(d.session_decision, SessionDecision.FAIL)
        # D -> RETRY (discard + retry this case)
        sm3 = self._sm()
        sm3.decide(_inputs(0, teacher_mask=17))
        sm3.decide(_inputs(4, end_teaching_key_held=True))
        d = sm3.decide(_inputs(8, discard_key_held=True))
        self.assertEqual(d.session_decision, SessionDecision.RETRY)


class Stage3BControlSourceTests(unittest.TestCase):
    def _sm(self):
        return ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="racing", human_correction=True, correction_on_takeover=True,
            model_limiter=_limiter(),
        )

    def test_t_first_decision_is_aligned_supervisable_teacher_action(self):
        sm = self._sm()
        d = sm.decide(_inputs(
            100, predicted_mask=33, teacher_mask=17, takeover_key_held=True,
        ))
        self.assertEqual(d.source, ActionSource.TEACHER)
        self.assertEqual(d.executed_mask, 17)
        self.assertTrue(d.supervisable)
        self.assertTrue(sm.correction_active)
        self.assertEqual(d.events[0]["frame"], 100)

    def test_multiple_independent_t_e_cycles_use_fresh_state_machines(self):
        for start in (100, 300):
            sm = self._sm()
            first = sm.decide(_inputs(
                start, teacher_mask=33, takeover_key_held=True,
            ))
            self.assertTrue(first.supervisable)
            ended = sm.decide(_inputs(
                start + 4, end_teaching_key_held=True,
            ))
            self.assertTrue(ended.pause_simulator)
            saved = sm.decide(_inputs(start + 8, save_key_held=True))
            self.assertEqual(saved.session_decision, SessionDecision.SAVE)

    def test_d_discards_local_episode(self):
        sm = self._sm()
        sm.decide(_inputs(0, teacher_mask=17, takeover_key_held=True))
        sm.decide(_inputs(4, end_teaching_key_held=True))
        d = sm.decide(_inputs(8, discard_key_held=True))
        # The collector interprets RETRY as clear-buffer-and-resume for 3B;
        # Stage 3A retains its existing reload-the-case behaviour.
        self.assertEqual(d.session_decision, SessionDecision.RETRY)


class Stage3ProgressTests(unittest.TestCase):
    def test_mark_and_query_completed(self):
        with tempfile.TemporaryDirectory() as directory:
            args = _args(output_dir=directory, collection_id="task1")
            path = collect._progress_path(args)
            self.assertFalse(collect._is_case_completed(path, "case_a"))
            collect._mark_case_completed(path, "case_a", "success")
            self.assertTrue(collect._is_case_completed(path, "case_a"))
            self.assertFalse(collect._is_case_completed(path, "case_b"))
            collect._mark_case_completed(path, "case_b", "failure")
            self.assertTrue(collect._is_case_completed(path, "case_b"))

    def test_progress_is_atomic_and_persists(self):
        with tempfile.TemporaryDirectory() as directory:
            args = _args(output_dir=directory, collection_id="task1")
            path = collect._progress_path(args)
            collect._mark_case_completed(path, "case_a", "success")
            self.assertTrue(path.exists())
            payload = collect._load_progress(path)
            self.assertEqual(payload["cases"]["case_a"]["outcome"], "success")

    def test_no_collection_id_means_no_progress(self):
        args = _args(output_dir="/tmp")
        args.collection_id = None
        self.assertIsNone(collect._progress_path(args))


class Stage3DatasetTests(unittest.TestCase):
    def test_discover_stage3_only_picks_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            success = root / "session1" / "success"
            failure = root / "session1" / "failure"
            top_level = root
            success.mkdir(parents=True)
            failure.mkdir(parents=True)
            (success / "c01_a.npz").write_bytes(b"")
            (success / "c02_b.npz").write_bytes(b"")
            (failure / "c03_c.npz").write_bytes(b"")
            (top_level / "stage2_recording.npz").write_bytes(b"")

            runs = dataset.discover_stage3_runs([root])
            names = {Path(run).name for run in runs}
            self.assertEqual(names, {"c01_a.npz", "c02_b.npz"})
            self.assertNotIn("c03_c.npz", names)
            self.assertNotIn("stage2_recording.npz", names)


class Stage3ManifestTests(unittest.TestCase):
    def test_manifest_has_stage3_fields(self):
        manifest = stage2_manifest.CollectionManifest(
            run_id="r", mode="recovery",
            collection_id="task1", session_id="session_1", episode_id="ep_1",
            correction_steps=3, correction_frames=12,
            outcome="success", termination_reason="correction_complete",
        )
        payload = manifest.to_dict()
        self.assertEqual(payload["collection_id"], "task1")
        self.assertEqual(payload["session_id"], "session_1")
        self.assertEqual(payload["episode_id"], "ep_1")
        self.assertEqual(payload["correction_steps"], 3)
        self.assertEqual(payload["correction_frames"], 12)
        self.assertEqual(payload["outcome"], "success")
        self.assertEqual(payload["termination_reason"], "correction_complete")

    def test_manifest_distinguishes_policy_correction_source(self):
        manifest = stage2_manifest.CollectionManifest(
            run_id="p", mode="racing", data_source="policy_correction",
            outcome="success",
        )
        self.assertEqual(manifest.to_dict()["data_source"], "policy_correction")

    def test_stage2_manifest_omits_stage3_fields(self):
        manifest = stage2_manifest.CollectionManifest(run_id="r", mode="racing")
        payload = manifest.to_dict()
        self.assertNotIn("outcome", payload)
        self.assertNotIn("collection_id", payload)


def _write_fake_episode(directory: Path, name: str, case_id: str,
                        outcome: str, *, with_npz: bool = True) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {
        "case_id": case_id,
        "outcome": outcome,
        "created_at": "2026-12-07T00:00:00",
        "run_id": name,
    }
    (directory / f"{name}.manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    if with_npz:
        np.savez(
            directory / f"{name}.npz",
            frames=np.zeros((1, 160, 240), dtype=np.uint8),
            masks=np.asarray([1], dtype=np.int64),
        )


class _Scheduler:
    perturbation_start_frame = None
    control_return_frame = None


class Stage3ProtectionTests(unittest.TestCase):
    def _protected_sm(self):
        sm = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="recovery", perturbation_scheduler=_Scheduler(),
            human_correction=True,
        )
        sm.protection = True
        sm.force_session_end("limit")
        return sm

    def test_protective_y_and_n_archive_d_retries(self):
        for key, expected in [
            ("save_key_held", SessionDecision.ARCHIVE),
            ("retry_key_held", SessionDecision.ARCHIVE),
            ("discard_key_held", SessionDecision.RETRY),
        ]:
            decision = self._protected_sm().decide(_inputs(8, **{key: True}))
            self.assertEqual(decision.session_decision, expected)
            self.assertFalse(decision.stop_session)

    def test_protection_flag_resets_for_next_episode(self):
        sm = self._protected_sm()
        self.assertTrue(sm.protection)
        sm.reset()
        self.assertFalse(sm.protection)
        self.assertFalse(sm.correction_active)
        self.assertEqual(sm.session_decision, SessionDecision.PENDING)
        fresh = ControlStateMachine(
            class_masks=CLASS_MASKS, decision_frames=DECISION_FRAMES,
            mode="recovery", perturbation_scheduler=_Scheduler(),
            human_correction=True,
        )
        self.assertFalse(fresh.protection)

    def test_stage3_requires_recovery_mode(self):
        args = collect.build_parser().parse_args(
            ["--checkpoint", "ckpt.pt", "--stage3", "--mode", "racing"]
        )
        with self.assertRaisesRegex(ValueError, "--mode recovery"):
            collect.collect(args)


class Stage3ArchiveExclusionTests(unittest.TestCase):
    def test_archives_and_failures_never_enter_training_discovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _write_fake_episode(root / "success", "ok", "case_ok", "success")
            _write_fake_episode(root / "archive", "arch", "case_arch", "archive")
            _write_fake_episode(root / "failure", "bad", "case_bad", "failure")
            _write_fake_episode(root, "legacy_arch", "case_old", "archive")
            _write_fake_episode(root, "plain", "case_plain", "success")
            (root / "plain.manifest.json").unlink()

            runs = {path.name for path in dataset.discover_runs([root])}
            self.assertEqual(runs, {"plain.npz"})
            stage3 = {path.name for path in dataset.discover_stage3_runs([root])}
            self.assertEqual(stage3, {"ok.npz"})
            self.assertEqual(
                dataset.discover_stage3_runs(root / "archive" / "arch.npz"), []
            )


class ProgressCrashRecoveryTests(unittest.TestCase):
    def test_recovers_archived_and_saved_cases_but_not_orphans(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            success = root / "success"
            failure = root / "failure"
            archive = root / "archive"
            _write_fake_episode(success, "ok", "case_ok", "success")
            _write_fake_episode(failure, "bad", "case_bad", "failure")
            _write_fake_episode(archive, "arch", "case_arch", "archive")
            _write_fake_episode(root, "legacy", "case_legacy", "archive")
            _write_fake_episode(root, "orphan", "case_orphan", "success",
                                with_npz=False)
            args = _args(output_dir=directory, collection_id="crash")
            progress = collect._progress_path(args)

            collect._reconcile_progress_from_disk(
                progress, [success, failure, archive, root]
            )
            payload = collect._load_progress(progress)
            done = {case: row["outcome"] for case, row in payload["cases"].items()}
            self.assertEqual(done, {
                "case_ok": "success", "case_bad": "failure",
                "case_arch": "archive", "case_legacy": "archive",
            })
            self.assertNotIn("case_orphan", done)
            counts = payload["counts"]
            self.assertEqual(counts["processed"], 4)
            self.assertEqual(counts["success"], 1)
            self.assertEqual(counts["failure"], 1)
            self.assertEqual(counts["archived"], 2)

    def test_new_resets_resume_skips_append_recollects(self):
        with tempfile.TemporaryDirectory() as directory:
            args = _args(output_dir=directory, collection_id="task",
                         collection_intent="resume")
            progress = collect._progress_path(args)
            collect._mark_case_completed(progress, "case_a", "success")
            collect._mark_case_completed(progress, "case_b", "archive")
            collect._record_attempt_counter(progress, "retried")
            collect._record_attempt_counter(progress, "discarded")
            self.assertTrue(collect._should_skip_case(args, progress, "case_a"))
            self.assertTrue(collect._should_skip_case(args, progress, "case_b"))
            counts = collect._load_progress(progress)["counts"]
            self.assertEqual(counts["processed"], 2)
            self.assertEqual(counts["archived"], 1)
            self.assertEqual(counts["retried"], 1)
            self.assertEqual(counts["discarded"], 1)

            args.collection_intent = "append"
            self.assertFalse(collect._should_skip_case(args, progress, "case_a"))
            args.collection_intent = "new"
            collect._reset_progress_for_new(progress)
            args.collection_intent = "resume"
            self.assertFalse(collect._should_skip_case(args, progress, "case_a"))
            self.assertFalse(collect._should_skip_case(args, progress, "case_b"))

    def test_session_summaries_are_unique_per_session(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = collect._session_summary_path(root, "session_1")
            second = collect._session_summary_path(root, "session_2")
            self.assertNotEqual(first, second)
            self.assertEqual(first.name, "session_summary_session_1.json")


if __name__ == "__main__":
    unittest.main()
