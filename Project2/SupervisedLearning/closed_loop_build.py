"""Build closed-loop V8 distillation pairs from drive_* logs.

Each BMP is an input frame; the label is V8's predicted_mask at the decision
closest to frame_i + k. Drive logs are split by whole drive.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common  # noqa: E402
from src import future_action as fa  # noqa: E402

TARGET_MASKS = {1, 17, 33}
FRAME_RE = re.compile(r"frame_(\d+)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log-root", default=str(common.LOG_DIR))
    parser.add_argument("--output-dir",
                        default=str(SUPERVISED_DIR / "closed_loop" / "data"))
    parser.add_argument("--k", type=int, default=63)
    parser.add_argument("--tolerance", type=int, default=7)
    parser.add_argument("--test-drive", default="drive_20261204_122356")
    parser.add_argument("--val-drive", default="drive_20261129_215925")
    return parser


def load_decisions(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("type") == "decision":
                rows.append(row)
    rows.sort(key=lambda row: int(row["observation_frame"]))
    return rows


def load_bmp(path: Path) -> np.ndarray:
    image = Image.open(path).convert("L").resize(
        (common.FRAME_SIZE[0], common.FRAME_SIZE[1]), Image.BILINEAR
    )
    return np.asarray(image, dtype=np.uint8)


def main() -> int:
    args = build_parser().parse_args()
    log_root = Path(args.log_root)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    drive_dirs = sorted(
        path for path in log_root.glob("drive_*")
        if (path / "decisions.jsonl").is_file()
    )
    if not drive_dirs:
        raise FileNotFoundError(f"No drive_* logs under {log_root}")

    frames = []
    labels = []
    current_masks = []
    drive_ids = []
    frame_is = []
    frame_js = []
    bmp_paths = []
    drive_rows = []
    excluded = {}

    for drive_dir in drive_dirs:
        decisions = load_decisions(drive_dir / "decisions.jsonl")
        if not decisions:
            continue
        decision_frames = np.asarray(
            [int(row["observation_frame"]) for row in decisions],
            dtype=np.int64,
        )
        decision_masks = np.asarray(
            [int(row["predicted_mask"]) for row in decisions],
            dtype=np.int64,
        )
        bmp_files = sorted(drive_dir.glob("*.bmp"))
        kept = 0
        excluded[drive_dir.name] = {
            "no_frame": 0,
            "target_out_of_range": 0,
            "label_not_three": 0,
            "kept": 0,
        }
        for bmp in bmp_files:
            match = FRAME_RE.search(bmp.name)
            if match is None:
                excluded[drive_dir.name]["no_frame"] += 1
                continue
            frame_i = int(match.group(1))
            target = frame_i + args.k
            position = int(np.searchsorted(decision_frames, target))
            candidates = []
            for offset in (-1, 0, 1):
                index = position + offset
                if 0 <= index < len(decision_frames):
                    candidates.append(index)
            if not candidates:
                excluded[drive_dir.name]["target_out_of_range"] += 1
                continue
            nearest = min(
                candidates,
                key=lambda index: abs(int(decision_frames[index]) - target),
            )
            if abs(int(decision_frames[nearest]) - target) > args.tolerance:
                excluded[drive_dir.name]["target_out_of_range"] += 1
                continue
            label = int(decision_masks[nearest])
            if label not in TARGET_MASKS:
                excluded[drive_dir.name]["label_not_three"] += 1
                continue
            frames.append(load_bmp(bmp))
            labels.append(label)
            current_masks.append(int(decisions[nearest].get("predicted_mask", 0)))
            drive_ids.append(drive_dir.name)
            frame_is.append(frame_i)
            frame_js.append(int(decision_frames[nearest]))
            bmp_paths.append(str(bmp.resolve()))
            kept += 1
        excluded[drive_dir.name]["kept"] = kept
        drive_rows.append({
            "drive": drive_dir.name,
            "bmp_files": len(bmp_files),
            "kept": kept,
            "first_frame": int(decision_frames[0]),
            "last_frame": int(decision_frames[-1]),
            "checkpoint": decisions[0].get("checkpoint"),
        })

    if not frames:
        raise ValueError("No closed-loop pairs built")
    frames_array = np.stack(frames).astype(np.uint8)
    labels_array = np.asarray(labels, dtype=np.int64)
    drive_array = np.asarray(drive_ids)
    split = np.empty(len(labels_array), dtype=object)
    split[:] = "train"
    if args.val_drive in drive_ids:
        split[drive_array == args.val_drive] = "val"
    if args.test_drive in drive_ids:
        split[drive_array == args.test_drive] = "test"
    split = np.asarray(split.astype(str))

    pair_path = output_dir / f"closed_loop_pairs_k{args.k}.npz"
    temporary = pair_path.with_name(pair_path.name + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(
            handle,
            frames=frames_array,
            labels=labels_array,
            current_masks=np.asarray(current_masks, dtype=np.int64),
            drive_ids=drive_array,
            frame_i=np.asarray(frame_is, dtype=np.int64),
            frame_j=np.asarray(frame_js, dtype=np.int64),
            split=split,
            bmp_paths=np.asarray(bmp_paths),
        )
    temporary.replace(pair_path)

    summary = {
        "created_at": datetime.now().isoformat(),
        "k": args.k,
        "tolerance": args.tolerance,
        "fps": float(common.FPS),
        "horizon_seconds": args.k / common.FPS,
        "source": "V8 drive_* logs; label = V8 predicted_mask near frame_i + k",
        "pair_file": str(pair_path.resolve()),
        "pair_sha256": fa.sha256_file(pair_path),
        "pairs": int(len(labels_array)),
        "splits": {
            name: int(np.sum(split == name)) for name in ("train", "val", "test")
        },
        "label_counts": {
            common.mask_label(mask): int(np.sum(labels_array == mask))
            for mask in sorted(TARGET_MASKS)
        },
        "drives": drive_rows,
        "excluded": excluded,
        "test_drive": args.test_drive,
        "val_drive": args.val_drive,
    }
    manifest_path = fa.write_json(output_dir / "manifest.json", summary)
    print(f"pairs={len(labels_array)} splits={summary['splits']}")
    print(f"labels={summary['label_counts']}")
    print(f"pair_file={pair_path}")
    print(f"manifest={manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
