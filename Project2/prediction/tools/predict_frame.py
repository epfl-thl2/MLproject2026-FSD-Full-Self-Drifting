"""Predict one future image from a saved PNG and a held action."""
import argparse
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import numpy as np
from PIL import Image
from Project2.SupervisedLearning.src.common import observation
from Project2.prediction.src.future_dataset import action_mask
from Project2.prediction.src.frame_predictor import load_predictor, predict_1s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--mask", default="A")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new path")
    model, metadata = load_predictor(args.checkpoint)
    with Image.open(args.image) as source:
        gray = observation.rgb_to_gray(np.asarray(source.convert("RGB")))
    prediction = predict_1s(model, metadata, gray, action_mask(args.mask))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.rint(prediction * 255).astype(np.uint8)).save(args.output)
    print(f"Saved {args.output}; horizon=60; fit_only={metadata['fit_only']}")


if __name__ == "__main__":
    main()
