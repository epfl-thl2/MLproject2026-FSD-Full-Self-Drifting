"""Build the future-action dataset index and lock the global horizon k.

Run from anywhere:
    python SupervisedLearning/future_build.py
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, dataset  # noqa: E402
from src import future_action as fa  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--output-dir",
                        default=str(SUPERVISED_DIR / "future_action" / "data"))
    parser.add_argument("--v8",
                        default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--k", type=int, default=None,
                        help="Override the scanned k; the scan is still reported")
    parser.add_argument("--spot-check-per-class", type=int, default=10)
    parser.add_argument("--seed", type=int, default=2026)
    return parser


def _unit_checks() -> dict:
    frames = np.zeros((5, 160, 240), dtype=np.uint8)
    masks = np.asarray([1, 1, 1, 33, 33], dtype=np.int64)
    frame_numbers = np.asarray([0, 6, 13, 19, 25], dtype=np.int64)
    run = fa.RunData(
        run_id="synthetic",
        split="train",
        path=Path("synthetic.npz"),
        frames=frames,
        masks=masks,
        frame_numbers=frame_numbers,
        frame_ends=frame_numbers + 4,
        race_states=None,
    )
    run.segments = fa.segment_bounds(run)
    pairs, excluded = fa.build_pairs_for_run(run, 12)
    checks = {
        "irregular_gap_pairs": len(pairs),
        "irregular_gap_labels": [
            [pair.frame_i, pair.frame_j, pair.target_mask] for pair in pairs
        ],
        "irregular_gap_excluded": excluded,
        "irregular_gap_expected": {
            "pairs": 1,
            "frame_i": 13,
            "frame_j": 25,
            "target_mask": 33,
        },
    }
    gap_run = fa.RunData(
        run_id="gap",
        split="train",
        path=Path("gap.npz"),
        frames=np.zeros((4, 160, 240), dtype=np.uint8),
        masks=np.asarray([1, 1, 33, 33], dtype=np.int64),
        frame_numbers=np.asarray([0, 6, 30, 36], dtype=np.int64),
        frame_ends=None,
        race_states=None,
    )
    gap_run.segments = fa.segment_bounds(gap_run)
    gap_pairs, _ = fa.build_pairs_for_run(gap_run, 12)
    checks["cross_segment_pairs"] = len(gap_pairs)
    checks["cross_segment_expected"] = 0
    checks["segment_sizes"] = [list(bounds) for bounds in gap_run.segments]
    checks["passed"] = (
        checks["irregular_gap_pairs"] == 1
        and checks["irregular_gap_labels"] == [[13, 25, 33]]
        and checks["cross_segment_pairs"] == 0
    )
    return checks


def _duplicate_groups(runs: list[fa.RunData]) -> list[dict]:
    groups: dict[str, list[str]] = {}
    for run in runs:
        digest = fa.sha256_json({
            "frame_numbers": run.frame_numbers.tolist(),
            "masks": run.masks.tolist(),
        })
        groups.setdefault(digest, []).append(run.run_id)
    return [
        {"signature": signature, "runs": run_ids}
        for signature, run_ids in groups.items()
        if len(run_ids) > 1
    ]


def main() -> int:
    args = build_parser().parse_args()
    rng = np.random.default_rng(args.seed)
    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    runs = []
    run_rows = []
    for split, run_ids in fa.EXPECTED_RUNS.items():
        for run_id in run_ids:
            path = data_dir / f"{run_id}.npz"
            run = fa.load_run_data(path)
            if run.run_id != run_id:
                raise ValueError(f"{path} run_id={run.run_id!r}, expected {run_id}")
            if run.split != split:
                raise ValueError(f"{run_id} split mismatch")
            runs.append(run)
            counts = Counter(int(mask) for mask in run.masks)
            run_rows.append({
                "run_id": run_id,
                "split": split,
                "path": str(path.resolve()),
                "sha256": fa.sha256_file(path),
                "samples": int(len(run.masks)),
                "frame_range": [int(run.frame_numbers[0]),
                                int(run.frame_numbers[-1])],
                "fps": float(common.FPS),
                "parent_race_id": None,
                "parent_race_note": (
                    "NPZ has no parent id; run_id is the recording id"
                ),
                "frame_shape": list(run.frames.shape[1:]),
                "mask_counts": {
                    common.mask_label(mask): int(count)
                    for mask, count in sorted(counts.items())
                },
                "segments": fa.continuous_checks(run),
            })

    scan = fa.scan_k(runs)
    chosen_k = int(args.k if args.k is not None else scan["chosen_k"])
    scan["chosen_k"] = chosen_k
    scan["chosen_seconds"] = chosen_k / common.FPS
    scan["override_requested"] = args.k is not None

    pairs_by_split = {split: [] for split in fa.EXPECTED_RUNS}
    excluded_by_run = {}
    for run in runs:
        run_pairs, excluded = fa.build_pairs_for_run(run, chosen_k)
        pairs_by_split[run.split].extend(run_pairs)
        excluded_by_run[run.run_id] = excluded
    all_pairs = [
        pair for split in fa.EXPECTED_RUNS for pair in pairs_by_split[split]
    ]
    if not all_pairs:
        raise ValueError("No pairs were built")

    pair_rows = [pair.as_row() for pair in all_pairs]
    duplicate_keys = Counter(
        (pair.run_id, pair.i, pair.j) for pair in all_pairs
    )
    duplicates = sum(count - 1 for count in duplicate_keys.values() if count > 1)
    frame_mismatch = sum(
        pair.frame_j - pair.frame_i != chosen_k for pair in all_pairs
    )
    cross_segment = sum(
        pair.segment_id != runs[
            [run.run_id for run in runs].index(pair.run_id)
        ].segment_offsets()[pair.i]
        for pair in all_pairs
    )
    invalid_target = sum(
        pair.target_mask not in fa.TARGET_INDEX for pair in all_pairs
    )

    events = {}
    event_rows = []
    for run in runs:
        run_events = fa.extract_turn_events(run)
        events[run.run_id] = [
            {
                "event_id": event.event_id,
                "run_id": event.run_id,
                "direction": event.direction,
                "direction_index": event.direction_index,
                "start": event.start,
                "end": event.end,
                "frame_start": event.frame_start,
            }
            for event in run_events
        ]
        event_rows.extend(events[run.run_id])

    pair_path = fa.save_pairs(output_dir / f"pairs_k{chosen_k}.npz", all_pairs)
    fa.write_csv(output_dir / f"pairs_k{chosen_k}.csv", pair_rows)
    fa.write_csv(output_dir / "events.csv", event_rows)
    fa.write_json(output_dir / "events.json", events)
    fa.write_json(output_dir / "k_scan.json", scan)

    unit_checks = _unit_checks()
    if not unit_checks["passed"]:
        raise RuntimeError(f"Unit checks failed: {unit_checks}")

    spot_rows = []
    for mask in fa.TARGET_MASKS:
        candidates = [
            pair for pair in all_pairs if pair.target_mask == mask
        ]
        choose = rng.choice(
            len(candidates), size=min(args.spot_check_per_class, len(candidates)),
            replace=False,
        )
        for position in sorted(int(value) for value in choose):
            pair = candidates[position]
            spot_rows.append({
                **pair.as_row(),
                "source_npz": str(
                    (data_dir / f"{pair.run_id}.npz").resolve()
                ),
            })
    fa.write_csv(output_dir / "spot_check.csv", spot_rows)

    split_summary = {}
    for split, split_pairs in pairs_by_split.items():
        counts = fa.target_counts(split_pairs)
        split_summary[split] = {
            "pairs": len(split_pairs),
            "target_counts": {
                common.mask_label(mask): int(counts[mask])
                for mask in fa.TARGET_MASKS
            },
            "current_counts": {
                common.mask_label(mask): int(count)
                for mask, count in sorted(Counter(
                    pair.current_mask for pair in split_pairs
                ).items())
            },
            "current_a_to_left": sum(
                1 for pair in split_pairs
                if pair.current_mask == 1 and pair.target_mask == 33
            ),
            "current_a_to_right": sum(
                1 for pair in split_pairs
                if pair.current_mask == 1 and pair.target_mask == 17
            ),
            "runs": fa.EXPECTED_RUNS[split],
        }

    manifest = {
        "task": "future_action",
        "created_at": fa.utc_stamp(),
        "k": chosen_k,
        "k_seconds": chosen_k / common.FPS,
        "fps": float(common.FPS),
        "decision_frames": int(common.DECISION_FRAMES),
        "observation_shape": list(common.OBSERVATION_SHAPE),
        "normalization": "uint8_div_255",
        "target_masks": list(fa.TARGET_MASKS),
        "target_labels": list(fa.TARGET_LABELS),
        "pair_rule": (
            "same continuous segment; frame_numbers[j] = "
            "frame_numbers[i] + k; target mask in {1,17,33}; "
            "input frame at i only, label mask at j only"
        ),
        "split_policy": "V8 checkpoint whole-run split; no random frames",
        "splits": fa.EXPECTED_RUNS,
        "split_summary": split_summary,
        "train_target_mode": int(max(
            fa.TARGET_MASKS,
            key=lambda mask: split_summary["train"]["target_counts"][
                common.mask_label(mask)
            ],
        )),
        "runs": run_rows,
        "excluded": excluded_by_run,
        "duplicate_trajectory_groups": _duplicate_groups(runs),
        "pairs_file": str(pair_path.resolve()),
        "pairs_sha256": fa.sha256_file(pair_path),
        "v8_checkpoint": str(Path(args.v8).resolve()),
        "v8_sha256": fa.sha256_file(args.v8),
        "checks": {
            "pairs": len(all_pairs),
            "duplicate_pair_keys": int(duplicates),
            "frame_mismatch": int(frame_mismatch),
            "cross_segment": int(cross_segment),
            "invalid_target": int(invalid_target),
            "spot_check_rows": len(spot_rows),
            "unit": unit_checks,
        },
    }
    manifest["manifest_sha256"] = fa.sha256_json(manifest)
    manifest_path = fa.write_json(output_dir / "manifest.json", manifest)
    fa.write_json(output_dir / "build_checks.json", manifest["checks"])

    print(f"k={chosen_k} ({fa.seconds_text(chosen_k)})")
    for split, summary in split_summary.items():
        print(f"{split}: pairs={summary['pairs']} "
              f"targets={summary['target_counts']}")
    print(f"pair file: {pair_path}")
    print(f"manifest: {manifest_path} sha256={manifest['manifest_sha256']}")
    print(f"V8 sha256={manifest['v8_sha256']}")
    print(f"checks: duplicates={duplicates} frame_mismatch={frame_mismatch} "
          f"cross_segment={cross_segment} invalid_target={invalid_target}")
    print(f"unit checks passed={unit_checks['passed']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
