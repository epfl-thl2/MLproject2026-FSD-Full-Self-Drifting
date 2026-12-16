"""Run the trained predictor on one image and save the predicted frame.

    python predict_demo.py --checkpoint checkpoints\\frame_predictor.pt \
        --image log\\drive_xxx\\decision_00015_....bmp --mask A+Left \
        --output tmp\\predicted.bmp
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from src import common, predictor


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--image", required=True,
                        help="Source frame (BMP/PNG), grayscaled and resized")
    parser.add_argument("--mask", default="A",
                        help="Action name: A / A+Left / A+Right / Left / Right")
    parser.add_argument("--output", default="tmp/predicted_frame.bmp")
    parser.add_argument("--device", default="auto")
    return parser


def resolve_device(name: str):
    if name == "auto":
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    return name


def load_gray(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        gray = image.convert("L").resize(
            (common.FRAME_SIZE[0], common.FRAME_SIZE[1]),
            Image.NEAREST,
        )
    return np.asarray(gray, dtype=np.uint8)


def main() -> int:
    args = build_parser().parse_args()
    masks = {
        "A": 1 << common.KEY_BITS["a"],
        "A+Left": (1 << common.KEY_BITS["a"]) | (1 << common.KEY_BITS["left"]),
        "A+Right": (1 << common.KEY_BITS["a"]) | (1 << common.KEY_BITS["right"]),
        "Left": 1 << common.KEY_BITS["left"],
        "Right": 1 << common.KEY_BITS["right"],
    }
    if args.mask not in masks:
        print(f"Unknown mask {args.mask!r}; choose from {sorted(masks)}",
              flush=True)
        return 1
    mask = masks[args.mask]

    network, payload = predictor.load_checkpoint(args.checkpoint, args.device)
    image_t = load_gray(Path(args.image))
    predicted = predictor.predict_1s(network, image_t, mask, args.device)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    rgb = np.repeat(predicted[:, :, None], 3, axis=2)
    common.observation.save_bmp(output, rgb)
    print(f"Predicted t+{predictor.HORIZON} frame: {output}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
