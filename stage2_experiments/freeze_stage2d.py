"""Freeze Stage 2D A4 implementation and smoke outputs."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "stage2d_results"

FILES = [
    "decision_aggregation.py",
    "stage2_experiments/generate_stage2d_smoke.py",
    "stage2_experiments/freeze_stage2d.py",
    "stage2d_results/smoke.json",
    "stage2d_results/smoke_timelines/intermittent_turn.jsonl",
    "stage2d_results/smoke_timelines/turn_start.jsonl",
    "stage2d_results/smoke_timelines/turn_end.jsonl",
    "stage2d_results/smoke_timelines/direction_reversal.jsonl",
    "stage2d_results/smoke_timelines/long_conflict.jsonl",
    "stage2d_results/smoke_timelines/uncertainty_timeout.jsonl",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    hashes = {name: sha256(ROOT / name) if (ROOT / name).is_file() else None for name in FILES}
    freeze = {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_commit": "545e4d849dc3446b4034df2b5fc79a9696734209",
        "stage": "Stage 2D A4 Stateful Aggregation",
        "stage2c_frozen_algorithm_sha256": (
            "e6ef343425423982bf875391c84d2d2ae4926e5a869572bf58603c5ebe16a103"
        ),
        "stage2d_algorithm_sha256": hashes["decision_aggregation.py"],
        "artifacts": hashes,
        "status": (
            "A4 functional smoke only. No Stage 2E formal comparison, no final algorithm "
            "or parameter selection, and no historical-validation tuning."
        ),
    }
    (OUT / "FREEZE.json").write_text(
        json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(freeze, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
