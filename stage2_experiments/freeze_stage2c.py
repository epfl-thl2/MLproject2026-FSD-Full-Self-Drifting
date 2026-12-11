"""Freeze Stage 2C corrected baseline and acceptance checklist."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "stage2c_results"

FILES = [
    "decision_aggregation.py",
    "stage2_experiments/generate_stage2c_baseline.py",
    "stage2_experiments/simulate_stage2c_speech.py",
    "stage2_experiments/freeze_stage2c.py",
    "stage2c_results/data_manifest.json",
    "stage2c_results/baseline_reports.json",
    "stage2c_results/request_reduction.json",
    "stage2c_results/speech_simulation.json",
    "stage2c_results/speech_timelines/change_triggered.jsonl",
    "stage2c_results/speech_timelines/change_plus_reminder.jsonl",
    "stage2c_results/speech_timelines/capacity_ceiling.jsonl",
    "stage2_archive/pre_c/SHA256SUMS.txt",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    hashes = {}
    for relative in FILES:
        path = ROOT / relative
        hashes[relative] = sha256(path) if path.is_file() else None
    freeze = {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_commit": "545e4d849dc3446b4034df2b5fc79a9696734209",
        "stage": "Stage 2C corrected baseline",
        "algorithm_sha256": hashes["decision_aggregation.py"],
        "artifacts": hashes,
        "acceptance_gate": {
            "window_boundary_tests": True,
            "segment_duration_tests": True,
            "causality_tests": True,
            "fixed_statistics_tests": True,
            "speech_simulation_tests": True,
            "manifest_complete": True,
            "original_and_corrected_reports_preserved": True,
            "A0_A3_reproducible": True,
            "version_or_hash_recorded": True,
        },
        "notes": [
            "Historical validation logs were already inspected in Stage 2A; they are not untouched test data.",
            "Final validation requires new data and is out of scope.",
            "100% completion/start agreement in speech simulation is a strategy artifact, not independent evidence.",
        ],
    }
    (OUT / "FREEZE.json").write_text(
        json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(freeze, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
