"""Check a trained frame-only predictor and save a 3-panel demo image.

    python predict_check.py --checkpoint checkpoints\\frame_predictor_k64.pt \
        --split test --index 0 --output tmp\\predictor_check.bmp

Prints test MAE vs copying the current frame, and saves
``current | predicted | real_future`` side by side.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.data import DataLoader

from src import common, predictor
from src.predict_dataset import FrameFutureDataset, split_future_runs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--data", nargs="*", default=None)
    parser.add_argument("--split", choices=("train", "val", "test"), default="test")
    parser.add_argument("--eval-stride", type=int, default=4,
                        help="Start-frame stride used for the MAE summary")
    parser.add_argument("--index", type=int, default=0,
                        help="Which pair to draw in the demo image")
    parser.add_argument("--output", default="tmp/predictor_check.bmp")
    parser.add_argument("--device", default="auto")
    return parser


def resolve_device(name):
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def to_uint8(tensor) -> np.ndarray:
    return (tensor.squeeze(0) * 255.0).round().clamp(0, 255).byte().numpy()


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    network, payload = predictor.load_checkpoint(args.checkpoint, device)
    horizon = int(payload.get("horizon", predictor.HORIZON))
    print(f"checkpoint={args.checkpoint} horizon={horizon} device={device}")

    runs, _ = split_future_runs(args.data, val_runs=2, test_runs=2)
    dataset = FrameFutureDataset(
        runs[args.split], horizon, tolerance=2, stride=args.eval_stride
    )
    loader = DataLoader(dataset, batch_size=16, shuffle=False, num_workers=0)

    model_mae = 0.0
    copy_mae = 0.0
    total = 0
    network.eval()
    with torch.no_grad():
        for image_t, image_target in loader:
            image_t = image_t.to(device)
            image_target = image_target.to(device)
            prediction = network(image_t, None)
            model_mae += float(
                (prediction - image_target).abs().mean().item()
            ) * 255.0 * len(image_t)
            copy_mae += float(
                (image_t - image_target).abs().mean().item()
            ) * 255.0 * len(image_t)
            total += len(image_t)
    print(f"{args.split}: samples={total} model_mae={model_mae / total:.3f} "
          f"copy_mae={copy_mae / total:.3f}")

    index = args.index % len(dataset)
    image_t, image_target = dataset[index]
    image_t_u8 = to_uint8(image_t)
    image_target_u8 = to_uint8(image_target)
    predicted_u8 = predictor.predict_1s(network, image_t_u8, 0, device)
    single_mae = float(np.abs(
        predicted_u8.astype(np.int16) - image_target_u8.astype(np.int16)
    ).mean())
    print(f"demo index={index} delta={dataset.samples[index][3]} "
          f"single_mae={single_mae:.3f}")

    canvas = np.concatenate([
        np.repeat(frame[:, :, None], 3, axis=2)
        for frame in (image_t_u8, predicted_u8, image_target_u8)
    ], axis=1)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).resize(
        (canvas.shape[1] * 2, canvas.shape[0] * 2), Image.NEAREST
    ).save(output)
    print(f"saved {output}  (left=current, middle=predicted, right=real future)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
