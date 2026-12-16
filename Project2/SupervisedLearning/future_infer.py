"""Offline inference for the future-action look-ahead model.

Examples (from the project root):
    python SupervisedLearning/future_infer.py --run run_11 --row 300
    python SupervisedLearning/future_infer.py --pairs <pairs.npz> --index 0
    python SupervisedLearning/future_infer.py --image frame.png --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, model  # noqa: E402
from src import future_action as fa  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint",
                        default=str(SUPERVISED_DIR / "future_action"
                                    / "checkpoints" / "future_action_k63.pt"))
    parser.add_argument("--pairs",
                        default=str(SUPERVISED_DIR / "future_action" / "data"
                                    / "pairs_k63.npz"))
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--index", type=int, default=0,
                        help="Pair index in --pairs")
    parser.add_argument("--run", default=None,
                        help="Run id for a direct NPZ frame")
    parser.add_argument("--row", type=int, default=0,
                        help="Row in the run NPZ for --run")
    parser.add_argument("--image", default=None,
                        help="Grayscale image path; resized to 240x160")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--json", action="store_true")
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def load_image(path: Path) -> np.ndarray:
    image = Image.open(path).convert("L").resize(
        (common.FRAME_SIZE[0], common.FRAME_SIZE[1]), Image.BILINEAR
    )
    return np.asarray(image, dtype=np.uint8)


def load_input(args) -> tuple[np.ndarray, int | None, int | None, dict]:
    if args.image:
        frame = load_image(Path(args.image))
        return frame, None, None, {
            "source": "image",
            "path": str(Path(args.image).resolve()),
        }
    if args.run:
        path = Path(args.data_dir) / f"{args.run}.npz"
        with np.load(path, allow_pickle=False) as data:
            row = int(args.row)
            frame = np.asarray(data["frames"][row], dtype=np.uint8)
            frame_number = int(data["frame_numbers"][row])
            mask = int(data["masks"][row])
        return frame, frame_number, None, {
            "source": "run",
            "run_id": args.run,
            "row": row,
            "current_mask": mask,
            "current_label": common.mask_label(mask),
        }
    pairs = fa.load_pairs(args.pairs)
    index = int(args.index) % len(pairs)
    pair = pairs[index]
    path = Path(args.data_dir) / f"{pair.run_id}.npz"
    with np.load(path, allow_pickle=False) as data:
        frame = np.asarray(data["frames"][pair.i], dtype=np.uint8)
    return frame, pair.frame_i, pair.frame_j, {
        "source": "pair",
        "pair_index": index,
        "run_id": pair.run_id,
        "i": pair.i,
        "j": pair.j,
        "current_mask": pair.current_mask,
        "current_label": common.mask_label(pair.current_mask),
        "target_mask": pair.target_mask,
        "target_label": common.mask_label(pair.target_mask),
    }


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    network, masks, payload = model.load_checkpoint(args.checkpoint, device)
    if payload.get("task") != "future_action":
        raise ValueError("This checkpoint is not a future-action model")
    if [int(mask) for mask in masks] != list(fa.TARGET_MASKS):
        raise ValueError("Unexpected class table")
    k = int(payload.get("horizon_frames", payload.get("horizon")))
    frame, frame_number, target_frame, source = load_input(args)
    if frame.shape != common.OBSERVATION_SHAPE:
        raise ValueError(f"Unexpected frame shape {frame.shape}")
    tensor = torch.from_numpy(frame).to(
        device=device, dtype=torch.float32
    ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
    with torch.no_grad():
        probabilities = torch.softmax(network(tensor), dim=1).squeeze(0).cpu()
    index = int(probabilities.argmax().item())
    result = {
        "checkpoint": str(Path(args.checkpoint).resolve()),
        "checkpoint_sha256": fa.sha256_file(args.checkpoint),
        "horizon_frames": k,
        "horizon_seconds": k / common.FPS,
        "horizon_text": f"~{k / common.FPS:.2f} s ahead",
        "input": source,
        "input_frame": frame_number,
        "target_frame": (
            target_frame if target_frame is not None
            else (None if frame_number is None else frame_number + k)
        ),
        "predicted_action": fa.TARGET_LABELS[index],
        "predicted_mask": int(masks[index]),
        "probabilities": {
            label: float(probabilities[position])
            for position, label in enumerate(fa.TARGET_LABELS)
        },
        "note": (
            "Prediction is the human key at the target frame for a spoken "
            "look-ahead; it is not an immediate simulator command."
        ),
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"checkpoint: {result['checkpoint']}")
        print(f"horizon: {k} frames ({result['horizon_text']})")
        print(f"input: {source}")
        print(f"target frame: {result['target_frame']}")
        print(f"predicted: {result['predicted_action']} "
              f"(mask={result['predicted_mask']})")
        print("probabilities: " + ", ".join(
            f"{label}={value:.3f}"
            for label, value in result["probabilities"].items()
        ))
        print(result["note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
