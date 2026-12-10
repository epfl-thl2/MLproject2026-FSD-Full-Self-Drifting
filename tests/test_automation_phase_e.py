"""Regression tests for the passive data builders and the pipeline defaults."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from automation import common  # noqa: E402
from automation import data_builders as builders  # noqa: E402

GBA_A = 1
GBA_RIGHT = 1 << 4
GBA_LEFT = 1 << 5
STRAIGHT = GBA_A
RIGHT = GBA_A | GBA_RIGHT
LEFT = GBA_A | GBA_LEFT
UNSUPPORTED = GBA_A | (1 << 1)  # A+B is outside the action space

NORMAL_TELEMETRY = {
    "speed": 900, "lap": 0, "cp": 4, "time": 1000,
    "race_state": 113, "isGoingBackwards": 0, "terrainType": 0,
}


def write_session(root: Path, rows, telemetry=None):
    """Create a passive-recorder style session with screenshots."""
    session = root / "session_001"
    (session / "screenshots").mkdir(parents=True, exist_ok=True)
    payload = telemetry if telemetry is not None else NORMAL_TELEMETRY
    with (session / "frames.jsonl").open("w", encoding="utf-8") as handle:
        for frame, keys in rows:
            handle.write(json.dumps({
                "frame": frame, "keys": keys, "telemetry": dict(payload),
            }) + "\n")
    from PIL import Image

    for frame, _ in rows:
        Image.new("RGB", (240, 160), (frame % 256, 40, 40)).save(
            session / "screenshots" / f"frame_{frame}.png"
        )
    return session


def make_source(session: Path, **overrides):
    source = {
        "role": "train",
        "collection_id": "synthetic_collection",
        "session_id": "session_001",
        "track": "Synthetic Circuit",
        "session_root": str(session),
        "screenshots": "screenshots",
        "anchor_interval_frames": 4,
        "window_completeness": "existence",
        "legacy_quality_gate": "time_ordered",
        "transition_quality_gate": "time_ordered",
        "run_id": "synthetic",
        "races": [{"race_id": "race_001", "range": [0, 400]}],
    }
    source.update(overrides)
    return source


def build(source, version, cache=None):
    analysis = builders.analyze_source(source)
    stats, arrays = builders.build_samples(source, analysis, version, cache or {})
    return analysis, stats, arrays


class BuilderSemanticsTests(unittest.TestCase):
    def test_builder_versions_declare_their_own_timing_semantics(self):
        self.assertEqual(builders.BUILDER_VERSIONS["strict_legacy_v1"]["label_offset_frames"], 0)
        self.assertEqual(builders.BUILDER_VERSIONS["transition_f_v1"]["label_offset_frames"], 0)
        self.assertEqual(builders.BUILDER_VERSIONS["transition_f1_v1"]["label_offset_frames"], 1)
        self.assertEqual(
            builders.BUILDER_VERSIONS["strict_legacy_v1"]["timing_mode"],
            "passive_retrospective",
        )
        self.assertEqual(
            builders.BUILDER_VERSIONS["transition_f1_v1"]["timing_mode"],
            "passive_retrospective_f1_candidate",
        )
        self.assertIn("the real deployment latency is not measured by this builder",
                      builders.BUILDER_VERSIONS["transition_f1_v1"]["label_basis"])

    def test_historical_active_collection_is_never_re_timed(self):
        config = common.read_json(common.CONFIG_DIR / "data_products_v1.json")
        excluded = config["historical_components_excluded"]
        self.assertTrue(excluded)
        for entry in excluded:
            self.assertEqual(entry["observation_frame"], "unknown")

    def test_every_builder_is_a_passive_builder(self):
        for version in builders.BUILDER_VERSIONS:
            self.assertTrue(
                version.startswith(("strict_legacy", "transition_")), version
            )


class BuilderBehaviourTests(unittest.TestCase):
    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self.root = Path(self._directory.name)
        rows = []
        for frame in range(0, 53):
            rows.append((frame, STRAIGHT))
        # A turn that starts between two anchors, so the four frame window of
        # the anchor 52 contains the change.
        for frame in range(53, 57):
            rows.append((frame, RIGHT))
        for frame in range(57, 61):
            rows.append((frame, STRAIGHT))
        # A rapid correction with two changes inside one window.
        for frame in range(61, 63):
            rows.append((frame, RIGHT))
        for frame in range(63, 65):
            rows.append((frame, LEFT))
        for frame in range(65, 81):
            rows.append((frame, STRAIGHT))
        for frame in range(81, 97):
            rows.append((frame, UNSUPPORTED))
        for frame in range(97, 125):
            rows.append((frame, STRAIGHT))
        self.session = write_session(self.root, rows)
        self.source = make_source(self.session, races=[{"race_id": "race_001", "range": [0, 124]}])
        self.cache = {}

    def tearDown(self):
        self._directory.cleanup()

    def test_strict_builder_keeps_the_historical_rule(self):
        _analysis, stats, arrays = build(self.source, "strict_legacy_v1", self.cache)
        self.assertEqual(stats["switch_types"], {"steady": stats["samples"]})
        self.assertGreater(stats["excluded"].get("mixed_action_window", 0), 0)
        for index in range(len(arrays["masks"])):
            offset = int(arrays["label_frame"][index]) - int(arrays["observation_frame"][index])
            self.assertEqual(offset, 0)

    def test_transition_builder_keeps_transition_samples(self):
        _analysis, _stats, arrays = build(self.source, "transition_f_v1", self.cache)
        kinds = set(str(value) for value in arrays["switch_types"])
        self.assertIn("turn_start", kinds)
        self.assertIn("turn_end_recenter", kinds)
        self.assertIn("rapid_correction", kinds)

    def test_f1_builder_uses_the_next_frame_as_label(self):
        _analysis, stats, arrays = build(self.source, "transition_f1_v1", self.cache)
        offsets = {
            int(label) - int(observation)
            for label, observation in zip(arrays["label_frame"], arrays["observation_frame"])
        }
        self.assertEqual(offsets, {1})
        self.assertEqual(stats["label_offset_frames"], 1)

    def test_per_sample_provenance_is_recorded(self):
        _analysis, _stats, arrays = build(self.source, "transition_f_v1", self.cache)
        for field in (
            "observation_frame", "label_frame", "source_timing_mode",
            "anchor_gap_frames", "source_session", "source_race",
            "source_sample_identity", "builder_version",
        ):
            self.assertIn(field, arrays)
        identities = [str(value) for value in arrays["source_sample_identity"]]
        self.assertEqual(len(identities), len(set(identities)))
        self.assertEqual(
            set(str(value) for value in arrays["source_timing_mode"]),
            {"passive_retrospective"},
        )

    def test_quality_gate_does_not_depend_on_the_label_rule(self):
        _analysis, f_stats, _arrays = build(self.source, "transition_f_v1", self.cache)
        _analysis, f1_stats, _arrays = build(self.source, "transition_f1_v1", self.cache)
        self.assertEqual(
            f_stats["quality_gate"]["counts"], f1_stats["quality_gate"]["counts"]
        )

    def test_manifest_records_rules_and_hashes(self):
        _analysis, stats, arrays = build(self.source, "transition_f_v1", self.cache)
        output = self.root / "out"
        manifest = builders.write_product(
            output, "unit_product", arrays, stats, {"rule": "unit"}, {"source": "unit"}
        )
        self.assertIn("build_rules", manifest)
        self.assertEqual(manifest["builder_version"], "transition_f_v1")
        self.assertTrue(manifest["files"]["unit_product"]["sha256"])
        self.assertTrue(manifest["dataset_sha256"])
        self.assertTrue((output / "unit_product.manifest.json").exists())
        again = builders.write_product(
            output, "unit_product", arrays, stats, {"rule": "unit"}, {"source": "unit"}
        )
        self.assertEqual(again["dataset_sha256"], manifest["dataset_sha256"])

    def test_dedup_audit_reports_unique_samples(self):
        _analysis, _stats, arrays = build(self.source, "transition_f_v1", self.cache)
        audit = builders.dedup_audit(arrays)
        self.assertEqual(audit["duplicate_identities"], 0)
        self.assertEqual(audit["duplicate_observation_frames"], 0)
        self.assertEqual(audit["unique_identities"], audit["samples"])


class CadenceTests(unittest.TestCase):
    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self.root = Path(self._directory.name)
        rows = [(frame, STRAIGHT) for frame in range(0, 400)]
        self.session = write_session(self.root, rows)
        self.source = make_source(self.session, races=[{"race_id": "race_001", "range": [0, 396]}])
        self.cache = {}

    def tearDown(self):
        self._directory.cleanup()

    def test_cadence_selection_realises_the_target_interval(self):
        analysis = builders.analyze_source(self.source)
        selection = builders.cadence_selection(analysis, 6.3)
        self.assertEqual(len(selection), 1)
        frames = sorted(next(iter(selection.values())))
        gaps = [b - a for a, b in zip(frames, frames[1:])]
        self.assertTrue(gaps)
        self.assertAlmostEqual(sum(gaps) / len(gaps), 6.3, delta=0.4)
        again = builders.cadence_selection(analysis, 6.3)
        self.assertEqual(frames, sorted(next(iter(again.values()))))

    def test_cadence_selection_is_deterministic(self):
        analysis = builders.analyze_source(self.source)
        self.assertEqual(
            builders.cadence_selection(analysis, 6.3),
            builders.cadence_selection(analysis, 6.3),
        )

    def test_transition_samples_are_not_systematically_removed(self):
        rows = [(frame, STRAIGHT) for frame in range(0, 400)]
        for frame in range(200, 204):
            rows[frame] = (frame, RIGHT)
        session = write_session(self.root / "mixed", rows)
        source = make_source(session, races=[{"race_id": "race_001", "range": [0, 396]}])
        analysis = builders.analyze_source(source)
        selection = builders.cadence_selection(analysis, 6.3)
        kept = next(iter(selection.values()))
        transition_kept = [frame for frame in kept if 200 <= frame < 204]
        self.assertGreaterEqual(len(transition_kept), 1)

    def test_fixed_cadence_is_not_thinned(self):
        analysis = builders.analyze_source(self.source)
        self.assertEqual(builders.cadence_selection(analysis, 4), {})


class PipelineDefaultTests(unittest.TestCase):
    def setUp(self):
        self.config = common.read_json(common.CONFIG_DIR / "pipeline_defaults_v1.json")

    def test_default_normal_evaluation_uses_the_a1_start_state_only(self):
        manifest = self.config["closed_loop"]["normal"]["state_manifest"]
        self.assertTrue(manifest.endswith("normal_start_a1_only.json"))
        payload = common.read_json(common.resolve_path(manifest))
        self.assertEqual(payload["condition_count"], 1)
        self.assertEqual([row["condition_id"] for row in payload["conditions"]],
                         ["standing_grid_a1"])

    def test_a2_is_reserved_for_explicit_robustness_experiments(self):
        policy = self.config["closed_loop"]["normal"]["start_state_policy"]
        self.assertEqual(policy["default"], "a1_only")
        self.assertTrue(policy["robustness_manifest"].endswith("normal_start_2.json"))
        self.assertEqual(policy["robustness_manifest_role"], "explicit_experiment_only")
        recovery = self.config["closed_loop"]["recovery"]["state_manifest"]
        self.assertTrue(recovery.endswith("normal_start_a1_only.json"))

    def test_cadence_matching_is_an_independent_configuration(self):
        config = common.read_json(common.CONFIG_DIR / "data_products_v1.json")
        self.assertFalse(config["cadence_matching"]["enabled"])
        self.assertFalse(config["cadence_matching"]["training_started"])
        self.assertFalse(config["policy"]["training_started"])
        for family in config["families"]:
            self.assertEqual(family["cadence"]["target_gap_frames"], 4)
            self.assertEqual(family["cadence"]["mode"], "fixed")


class RealDataRegressionTests(unittest.TestCase):
    """Reproduce the independent audit numbers on the untouched recordings."""

    @classmethod
    def setUpClass(cls):
        config = common.read_json(common.CONFIG_DIR / "data_sources_v1.json")
        cls.sources = config["sources"]

    def _audit(self, name):
        analysis = builders.analyze_source(self.sources[name])
        return analysis.audit

    def test_peach_audit_numbers(self):
        audit = self._audit("peach_human_racing")
        self.assertEqual(audit["true_valid_mixed"], 299)
        self.assertEqual(audit["unsupported"], 119)
        self.assertEqual(audit["incomplete"], 0)
        self.assertEqual(audit["f1_candidate_upper_bound"], 334)
        self.assertEqual(audit["anchors"], 2685)

    def test_riverside_audit_numbers(self):
        audit = self._audit("riverside_human_racing")
        self.assertEqual(audit["true_valid_mixed"], 262)
        self.assertEqual(audit["unsupported"], 30)
        self.assertEqual(audit["incomplete"], 1)
        self.assertEqual(audit["f1_candidate_upper_bound"], 274)
        self.assertEqual(audit["anchors"], 2042)

    def test_candidate_upper_bound_is_not_a_training_sample_count(self):
        for name in ("peach_human_racing", "riverside_human_racing"):
            audit = self._audit(name)
            self.assertLess(
                audit["f1_candidate_upper_bound"],
                audit["anchors"],
            )


if __name__ == "__main__":
    unittest.main()
