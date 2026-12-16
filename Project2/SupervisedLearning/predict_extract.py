"""Extract APPROXIMATE predictor pairs from existing demonstration runs.

The v8 demonstrations record one frame per decision (~4 emulator frames plus
screenshot latency, so ~7-9 frames apart), not a frame exactly HORIZON frames
later.  This script therefore cannot produce the frame-exact ``t -> t+60``
samples PreMetrics requires; it emits *approximate* pairs for prototyping.

For every maximal run of one constant key mask, it pairs a start frame with a
later frame whose spacing is in ``[horizon, horizon + tolerance]`` — i.e. at
least one second later, preferably a little more.  Each output ``.npz`` carries
``approx=1`` and the real ``held_updates`` count, so these pairs must never be
used as the formal PreMetrics evidence.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import numpy as np

from src import common, dataset, predictor


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", nargs="*", default=None,
                        help="Run files/directories. Default: demonstrations/*.npz")
    parser.add_argument("--horizon", type=int, default=predictor.HORIZON)
    parser.add_argument("--tolerance", type=int, default=10,
                        help="Extra frames above horizon; accepted gap is "
                             "[horizon, horizon+tolerance]")
    parser.add_argument("--start-stride", type=int, default=30,
                        help="Minimum frame spacing between emitted starts")
    parser.add_argument("--output-dir",
                        default=str(common.DEMONSTRATION_DIR / "pairs_approx"))
    return parser


def extract(args) -> int:
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    total = 0
    rejected_no_target = 0
    rejected_mask_change = 0
    per_run = {}
    try:
        run_paths = dataset.discover_runs(args.data)
    except FileNotFoundError as error:
        print(error, flush=True)
        return 1

    for path in run_paths:
        run = dataset.load_run(path)
        masks = run.masks.astype(np.int64)
        frames = run.frames
        frame_numbers = run.frame_numbers.astype(np.int64)
        emitted = 0
        index = 0
        last_start_frame = -10**9
        while index < len(masks):
            mask = masks[index]
            end = index
            while end + 1 < len(masks) and masks[end + 1] == mask:
                end += 1
            # Constant-mask segment [index .. end].
            start = index
            while start < end:
                start_frame = int(frame_numbers[start])
                if start_frame - last_start_frame < args.start_stride:
                    start += 1
                    continue
                target = None
                target_delta = None
                for candidate in range(start + 1, end + 1):
                    delta = int(frame_numbers[candidate]) - start_frame
                    if args.horizon <= delta <= args.horizon + args.tolerance:
                        if target is None or delta < target_delta:
                            target = candidate
                            target_delta = delta
                if target is None:
                    rejected_no_target += 1
                    start += 1
                    continue
                branch = common.mask_label(int(mask)).replace("+", "_") or "Release"
                filename = (
                    f"{run.run_id}_{branch}_f{start_frame}_"
                    f"h{target_delta}_{stamp}.npz"
                )
                np.savez_compressed(
                    output_dir / filename,
                    image_t=run.frames[start],
                    image_target=run.frames[target],
                    mask=np.asarray(int(mask), dtype=np.int64),
                    frame_t=np.asarray(start_frame, dtype=np.int64),
                    frame_target=np.asarray(
                        int(frame_numbers[target]), dtype=np.int64
                    ),
                    held_updates=np.asarray(target_delta, dtype=np.int64),
                    run_id=np.asarray(run.run_id),
                    anchor_id=np.asarray(f"{run.run_id}_f{start_frame}"),
                    branch_id=np.asarray(branch),
                    generation=np.asarray(0, dtype=np.int64),
                    segment=np.asarray(run.run_id),
                    approx=np.asarray(1, dtype=np.int64),
                )
                last_start_frame = start_frame
                emitted += 1
                total += 1
                start += 1
            # The segment boundary is a mask change; only count it once.
            if end + 1 < len(masks):
                rejected_mask_change += 1
            index = end + 1
        per_run[run.run_id] = emitted
        print(f"{run.run_id}: {emitted} pair(s)", flush=True)

    print(f"Total approximate pairs: {total} -> {output_dir}", flush=True)
    print(f"Rejected (no target within tolerance): {rejected_no_target}", flush=True)
    print(f"Mask-change boundaries skipped: {rejected_mask_change}", flush=True)
    print("NOTE: these pairs are APPROXIMATE; do not use as PreMetrics evidence.",
          flush=True)
    return 0


def main() -> int:
    return extract(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
