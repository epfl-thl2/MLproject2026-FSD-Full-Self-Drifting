"""Build the passive dataset products (A/B/C) and the cadence-matched variants."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from . import common
from . import data_builders as builders

DEFAULT_SOURCES = common.CONFIG_DIR / "data_sources_v1.json"
DEFAULT_PRODUCTS = common.CONFIG_DIR / "data_products_v1.json"

LEGACY_REFERENCE = {
    "peach_human_racing": {
        "legacy_dataset": "Project2/SupervisedLearning/stage6/peach_racing/peach_racing_filtered.npz",
        "legacy_samples": 1572,
        "legacy_actions": {"1": 734, "17": 332, "33": 506},
    },
    "riverside_human_racing": {
        "legacy_dataset": "Project2/SupervisedLearning/stage6/data/racing_train_1749.npz",
        "legacy_samples": 1749,
        "legacy_actions": {"1": 785, "17": 480, "33": 484},
    },
    "peach_validation_racing": {
        "legacy_dataset": "Project2/SupervisedLearning/stage6/data/racing_validation_975.npz",
        "legacy_samples": 975,
        "legacy_actions": {"1": 522, "17": 164, "33": 289},
    },
}

AUDIT_REFERENCE = {
    "peach_human_racing": {
        "true_valid_mixed": 299,
        "unsupported": 119,
        "incomplete": 0,
        "f1_candidate_upper_bound": 334,
    },
    "riverside_human_racing": {
        "true_valid_mixed": 262,
        "unsupported": 30,
        "incomplete": 1,
        "f1_candidate_upper_bound": 274,
    },
}


def _source_report(source: dict[str, Any], analysis: builders.SourceAnalysis
                   ) -> dict[str, Any]:
    session_root = common.resolve_path(source["session_root"])
    frames_path = session_root / "frames.jsonl"
    report = {
        "session_id": source["session_id"],
        "collection_id": source.get("collection_id", ""),
        "track": source.get("track", ""),
        "role": source.get("role", "train"),
        "session_root": str(session_root),
        "frames_jsonl_sha256": common.sha256_file(frames_path),
        "window_completeness": source.get("window_completeness", "existence"),
        "legacy_quality_gate": source.get("legacy_quality_gate", "none"),
        "transition_quality_gate": source.get("transition_quality_gate", "none"),
        "audit": analysis.audit,
    }
    reference = AUDIT_REFERENCE.get(str(source.get("audit_reference", "")))
    if reference:
        audit = analysis.audit
        report["independent_audit_reference"] = reference
        report["independent_audit_match"] = {
            "true_valid_mixed": audit["true_valid_mixed"] == reference["true_valid_mixed"],
            "unsupported": audit["unsupported"] == reference["unsupported"],
            "incomplete": audit["incomplete"] == reference["incomplete"],
            "f1_candidate_upper_bound": (
                audit["f1_candidate_upper_bound"] == reference["f1_candidate_upper_bound"]
            ),
        }
    return report


def _action_table(arrays: dict[str, Any]) -> dict[str, int]:
    counter = Counter(int(value) for value in arrays["masks"])
    return {str(mask): int(counter.get(mask, 0)) for mask in builders.CLASS_MASKS}


def _switch_table(arrays: dict[str, Any]) -> dict[str, int]:
    counter = Counter(str(value) for value in arrays["switch_types"])
    return dict(sorted(counter.items()))


def _family_products(family: dict[str, Any], cadence: dict[str, Any],
                     analyses: dict[str, builders.SourceAnalysis],
                     sources: dict[str, dict[str, Any]],
                     cache: dict[Any, Any]) -> dict[str, dict[str, Any]]:
    """Build one family (builder version + cadence) into per-split arrays."""
    builder_version = str(family["builder_version"])
    target_gap = float(cadence["target_gap_frames"])
    thinned = cadence["mode"] == "thinned"
    per_split: dict[str, list[dict[str, np.ndarray]]] = {}
    per_source_stats: dict[str, Any] = {}
    for name, analysis in analyses.items():
        source = sources[name]
        selection = builders.cadence_selection(analysis, target_gap) if thinned else None
        stats, arrays = builders.build_samples(
            source, analysis, builder_version, cache, selection
        )
        if thinned:
            kept_anchors = sum(len(value) for value in selection.values())
            stats["cadence"] = builders.cadence_statistics(
                arrays, target_gap,
                dropped_switch=Counter(stats.get("cadence_dropped_switch_types", {})),
                kept_anchor_count=kept_anchors,
                dropped_anchor_count=len(analysis.records) - kept_anchors,
            )
        else:
            stats["cadence"] = {
                "applied": False,
                "target_gap_frames": target_gap,
                "reason": "fixed anchor cadence",
            }
        per_source_stats[name] = stats
        per_split.setdefault(str(source.get("role", "train")), []).append(arrays)
    products: dict[str, dict[str, Any]] = {}
    for split, parts in per_split.items():
        merged = builders.merge_arrays(parts)
        merged = builders.recompute_gaps(merged)
        products[split] = {"arrays": merged, "per_source": per_source_stats}
    return products


def build(config_path: Path, dry_run: bool) -> dict[str, Any]:
    config = common.read_json(config_path)
    sources_config = common.read_json(
        common.resolve_path(config.get("sources_config", DEFAULT_SOURCES))
    )
    sources = sources_config["sources"]
    output_root = common.resolve_path(config["output_root"])

    analyses: dict[str, builders.SourceAnalysis] = {}
    source_reports: dict[str, Any] = {}
    for name, source in sources.items():
        analysis = builders.analyze_source(source)
        analyses[name] = analysis
        source_reports[name] = _source_report(source, analysis)

    cache: dict[Any, Any] = {}
    cadence = config["cadence_matching"]
    families: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for family in config["families"]:
        families.append((family["id"], family, dict(family["cadence"])))
    for family in config["families"]:
        if family["id"] not in cadence.get("applies_to_families", []):
            continue
        families.append((
            f"{family['id']}_cadence_{cadence['id']}",
            family,
            {"mode": "thinned", "target_gap_frames": cadence["target_gap_frames"]},
        ))

    report: dict[str, Any] = {
        "schema": "automation_data_build_report_v1",
        "created_at": common.now_iso(),
        "dry_run": bool(dry_run),
        "output_root": str(output_root),
        "sources": source_reports,
        "historical_components_excluded": config.get("historical_components_excluded", []),
        "products": {},
        "legacy_reproduction": {},
    }

    for family_id, family, family_cadence in families:
        builder_version = str(family["builder_version"])
        products = _family_products(family, family_cadence, analyses, sources, cache)
        entry: dict[str, Any] = {
            "builder_version": builder_version,
            "label_basis": builders.BUILDER_VERSIONS[builder_version]["label_basis"],
            "cadence": family_cadence,
            "splits": {},
        }
        for split, payload in products.items():
            arrays = payload["arrays"]
            stats = {
                "samples": int(len(arrays["masks"])),
                "actions": _action_table(arrays),
                "switch_types": _switch_table(arrays),
                "per_source": payload["per_source"],
            }
            name = f"passive_{family_id}_{split}"
            rules = {
                "builder_version": builder_version,
                "builder_rules": builders.BUILDER_VERSIONS[builder_version],
                "cadence": family_cadence,
                "quality_gate_constants": {
                    "normal_terrain": sorted(builders.NORMAL_TERRAIN),
                    "abnormal_terrain": sorted(builders.ABNORMAL_TERRAIN),
                    "forward_values": sorted(builders.FORWARD_VALUES),
                    "low_speed_threshold": builders.LOW_SPEED,
                    "start_grace_frames": builders.START_GRACE_FRAMES,
                    "post_abnormal_stable_windows": builders.RECOVERY_STABLE_WINDOWS,
                    "anchor_interval_frames": builders.ANCHOR_INTERVAL,
                    "window_frames": builders.WINDOW_FRAMES,
                },
                "source_rules": {
                    key: {
                        "role": source.get("role", "train"),
                        "window_completeness": source.get("window_completeness", "existence"),
                        "legacy_quality_gate": source.get("legacy_quality_gate", "none"),
                        "transition_quality_gate": source.get("transition_quality_gate", "none"),
                    }
                    for key, source in sources.items()
                },
                "timing_semantics": {
                    "passive_recorder": "retrospective label: the action effective at the observation frame",
                    "transition_f1_v1": "F+1 is a prospective candidate label definition for data reconstruction; the real deployment latency is still unmeasured",
                    "historical_active_collection": "never re-timed by the passive rule; observation_frame recorded as unknown",
                },
            }
            if dry_run:
                entry["splits"][split] = {"name": name, "statistics": stats, "dry_run": True}
                continue
            manifest = builders.write_product(
                output_root, name, arrays, stats, rules, dict(source_reports),
            )
            entry["splits"][split] = {
                "name": name,
                "statistics": stats,
                "manifest": str(output_root / f"{name}.manifest.json"),
                "dataset_sha256": manifest["dataset_sha256"],
                "npz_sha256": manifest["files"][name]["sha256"],
                "dedup_audit": builders.dedup_audit(arrays),
            }
        if "train" in entry["splits"] and "validation" in entry["splits"]:
            entry["split_audit"] = builders.split_audit(
                products["train"]["arrays"], products["validation"]["arrays"]
            )
        report["products"][family_id] = entry

    legacy_entry = report["products"].get("A_strict_legacy", {})
    for split in ("train", "validation"):
        block = legacy_entry.get("splits", {}).get(split)
        if not block:
            continue
        comparison: dict[str, Any] = {}
        for name, reference in LEGACY_REFERENCE.items():
            stats = block["statistics"]["per_source"].get(name)
            if not stats:
                continue
            comparison[name] = {
                "legacy_dataset": reference["legacy_dataset"],
                "legacy_samples": reference["legacy_samples"],
                "rebuilt_samples": stats["samples"],
                "samples_match": stats["samples"] == reference["legacy_samples"],
                "legacy_actions": reference["legacy_actions"],
                "rebuilt_actions": stats["actions"],
                "actions_match": stats["actions"] == reference["legacy_actions"],
            }
        report["legacy_reproduction"][split] = comparison

    if not dry_run:
        common.write_json_atomic(output_root / "build_report.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the passive dataset products")
    parser.add_argument("--config", default=str(DEFAULT_PRODUCTS))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    report = build(Path(args.config).resolve(), args.dry_run)
    summary = {
        "dry_run": report["dry_run"],
        "output_root": report["output_root"],
        "products": {
            family_id: {
                split: block["statistics"]["samples"]
                for split, block in entry["splits"].items()
            }
            for family_id, entry in report["products"].items()
        },
        "audit_reproduction": {
            name: {
                "computed": {
                    "true_valid_mixed": source["audit"]["true_valid_mixed"],
                    "unsupported": source["audit"]["unsupported"],
                    "incomplete": source["audit"]["incomplete"],
                    "f1_candidate_upper_bound": source["audit"]["f1_candidate_upper_bound"],
                },
                "reference": source.get("independent_audit_reference"),
                "match": source.get("independent_audit_match"),
            }
            for name, source in report["sources"].items()
        },
        "legacy_reproduction": report["legacy_reproduction"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
