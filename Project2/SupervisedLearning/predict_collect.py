"""Collect paired (current frame, held action, t+60 frame) samples.

For each branch mask, the collector restores the anchor state, captures the
current frame, holds the mask for ``HORIZON`` emulator updates, then captures
the future frame.  Each branch is saved as one ``.npz`` pair.

Drive to a spot, save a state with ``save_state.py``, then run:

    python predict_collect.py --state <state> --masks A,A+Left,A+Right \
        --output-dir demonstrations\\pairs
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from src import common, predictor

MASK_NAMES = {
    "A": 1 << common.KEY_BITS["a"],
    "A+Left": (1 << common.KEY_BITS["a"]) | (1 << common.KEY_BITS["left"]),
    "A+Right": (1 << common.KEY_BITS["a"]) | (1 << common.KEY_BITS["right"]),
    "Left": 1 << common.KEY_BITS["left"],
    "Right": 1 << common.KEY_BITS["right"],
    "Release": 0,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", default=None,
                        help="mGBA state to restore for each branch")
    parser.add_argument("--no-reset", action="store_true",
                        help="Use the current game position (one branch only)")
    parser.add_argument("--masks", default="A,A+Left,A+Right",
                        help="Comma-separated action names or raw key masks")
    parser.add_argument("--horizon", type=int, default=predictor.HORIZON)
    parser.add_argument("--output-dir",
                        default=str(common.DEMONSTRATION_DIR / "pairs"))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--no-wait", action="store_true")
    return parser


def parse_masks(spec: str) -> list[int]:
    masks = []
    for token in spec.split(","):
        token = token.strip()
        if not token:
            continue
        if token in MASK_NAMES:
            masks.append(MASK_NAMES[token])
        else:
            try:
                masks.append(int(token))
            except ValueError:
                raise ValueError(f"Unknown mask: {token!r}")
    return masks


def collect(args) -> int:
    masks = parse_masks(args.masks)
    if args.no_reset and len(masks) != 1:
        print(
            "--no-reset cannot restore the anchor between branches; "
            "use a single --masks value or drop --no-reset.",
            flush=True,
        )
        return 1
    state_path = common.resolve_state_path(args.state)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = args.run_id or f"pairs_{stamp}"
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    reader = common.open_bridge(state_path=state_path, port=args.port)
    saved = []
    try:
        if not args.no_wait:
            input("Press Enter here, then keep the mGBA window focused: ")
        common.automatic.focus_mgba()
        for index, mask in enumerate(masks, start=1):
            if not args.no_reset:
                state = common.load_start_state(reader)
            else:
                state = reader.read()
            image_t = common.capture_observation(reader)
            frame_t = int(reader.read().get("frame", state.get("frame", -1)))
            frame_start, after = reader.step_keys(
                mask, args.horizon, start_frame=frame_t
            )
            image_target = common.capture_observation(reader)
            frame_target = int(after.get("frame", frame_start))
            branch_id = common.mask_label(mask).replace("+", "_") or "Release"
            path = output_dir / f"{run_id}_{branch_id}_{index:02d}.npz"
            np.savez_compressed(
                path,
                image_t=image_t,
                image_target=image_target,
                mask=np.asarray(mask, dtype=np.int64),
                frame_t=np.asarray(frame_t, dtype=np.int64),
                frame_target=np.asarray(frame_target, dtype=np.int64),
                held_updates=np.asarray(frame_target - frame_t, dtype=np.int64),
                run_id=np.asarray(run_id),
                anchor_id=np.asarray(f"{run_id}_anchor_{index:02d}"),
                branch_id=np.asarray(branch_id),
                generation=np.asarray(int(after.get("generation", 0)),
                                      dtype=np.int64),
                segment=np.asarray(""),
            )
            saved.append(path)
            print(
                f"Saved {path}  mask={common.mask_label(mask)} "
                f"frames={frame_t}->{frame_target} "
                f"held={frame_target - frame_t}",
                flush=True,
            )
            time.sleep(0.1)
    finally:
        reader.close()
    print(f"Collected {len(saved)} pair(s) into {output_dir}", flush=True)
    return 0


def main() -> int:
    return collect(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
