"""Inspect recorded runs before training.

This is the quick alignment check described in the plan: print the emulator
frame numbers where each key combination starts and is released, and show the
decision-to-decision frame deltas.  A long or uneven delta means the recorder
and the label timestamps are not aligned.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

import numpy as np

from . import common, dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check frame/key alignment of recorded supervised runs."
    )
    parser.add_argument("--data", nargs="*", default=None,
                        help="Run files/directories. Default: demonstrations/*.npz")
    parser.add_argument("--max-transitions", type=int, default=40,
                        help="Transitions printed per run; use --all for everything")
    parser.add_argument("--all", action="store_true",
                        help="Print every transition")
    parser.add_argument("--export-dir", default=None,
                        help="Write a BMP frame at each printed transition")
    parser.add_argument("--csv", action="store_true",
                        help="Write a transitions CSV next to each run")
    return parser


def _save_transition_frame(export_dir: Path, run: dataset.Run,
                           sample_index: int, transition_index: int,
                           label: str) -> None:
    frame = np.repeat(run.frames[sample_index][:, :, None], 3, axis=2)
    frame_number = (
        int(run.frame_numbers[sample_index])
        if sample_index < len(run.frame_numbers) else -1
    )
    filename = (
        f"{run.run_id}_transition_{transition_index:04d}_"
        f"frame_{frame_number}_{label.replace('+', '_')}.bmp"
    )
    common.observation.save_bmp(export_dir / filename, frame)


def inspect(args) -> int:
    paths = dataset.discover_runs(args.data)
    if not paths:
        print("No runs found.", flush=True)
        return 1
    export_dir = Path(args.export_dir) if args.export_dir else None
    if export_dir:
        export_dir.mkdir(parents=True, exist_ok=True)
    for path in paths:
        run = dataset.load_run(path)
        print("=" * 78, flush=True)
        print(f"run: {run.run_id}", flush=True)
        print(f"file: {path}", flush=True)
        print(f"samples: {len(run.masks)}", flush=True)
        print("labels: " + common.format_masks(run.masks), flush=True)
        if run.extrema:
            print(f"telemetry extrema: {run.extrema}", flush=True)
        if len(run.frame_numbers) > 1:
            deltas = np.diff(run.frame_numbers)
            delta_counts = Counter(int(delta) for delta in deltas)
            print(
                "decision frame deltas: "
                + ", ".join(
                    f"{delta}={count}"
                    for delta, count in sorted(delta_counts.items())
                ),
                flush=True,
            )
            median = float(np.median(deltas))
            if median > common.DECISION_FRAMES + 2:
                print(
                    f"WARNING: median decision delta is {median:.1f} frames, "
                    f"expected about {common.DECISION_FRAMES}. Screenshot "
                    "capture latency may be inflating the interval.",
                    flush=True,
                )
        transitions = []
        previous = None
        for index, mask in enumerate(run.masks):
            mask = int(mask)
            if mask != previous:
                transitions.append((index, mask))
                previous = mask
        print(f"transitions: {len(transitions)}", flush=True)
        limit = len(transitions) if args.all else min(
            len(transitions), max(0, args.max_transitions)
        )
        csv_rows = []
        for transition_index, (sample_index, mask) in enumerate(transitions):
            frame_number = (
                int(run.frame_numbers[sample_index])
                if sample_index < len(run.frame_numbers) else -1
            )
            next_frame = (
                int(run.frame_numbers[sample_index + 1])
                if sample_index + 1 < len(run.frame_numbers) else frame_number
            )
            label = common.mask_label(mask)
            csv_rows.append({
                "sample": sample_index,
                "frame": frame_number,
                "next_frame": next_frame,
                "delta": next_frame - frame_number,
                "mask": mask,
                "label": label,
            })
            if transition_index < limit:
                print(
                    f"  sample={sample_index:<6} frame={frame_number:<10} "
                    f"label={label}",
                    flush=True,
                )
                if export_dir:
                    _save_transition_frame(
                        export_dir, run, sample_index, transition_index, label
                    )
        if len(transitions) > limit:
            print(
                f"  ... {len(transitions) - limit} more transition(s); "
                "use --all to print everything.",
                flush=True,
            )
        if args.csv and csv_rows:
            csv_path = path.with_suffix(".transitions.csv")
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(csv_rows[0]))
                writer.writeheader()
                writer.writerows(csv_rows)
            print(f"  transitions csv: {csv_path}", flush=True)
    return 0


def main() -> int:
    return inspect(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
