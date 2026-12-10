"""Ask the frozen v8 policy what it would press for any screenshot (diagnostic).

Usage (repo root, conda env fsd):
    python Project2/prediction/tools/v8_suggest.py --image a.png [b.png ...]

Screenshots may be native 240x160 or an integer multiple (e.g. 720x480); colour
images are converted with v8's own grayscale formula. v8 always answers one of
A / A+Left / A+Right: it has no "not a race" or "unsure" option, so a confident
answer on a menu screen or noise is still an answer.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse

import numpy as np
from PIL import Image
import torch

from Project2.SupervisedLearning.src import model as policy_model
from Project2.SupervisedLearning.src.common import observation
from Project2.prediction.src.predictor_selection import DEFAULT_POLICY, MASKS, LABELS


def load_gray(path):
    with Image.open(path) as image:
        rgb = image.convert('RGB')
    w, h = rgb.size
    if (w, h) != (240, 160):
        if w % 240 or h % 160 or w // 240 != h // 160:
            raise ValueError(f'{path}: expected 240x160 or an integer multiple, got {w}x{h}')
        rgb = rgb.resize((240, 160), Image.NEAREST)
    return observation.rgb_to_gray(np.asarray(rgb))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--image', type=Path, nargs='+', required=True)
    parser.add_argument('--policy', type=Path, default=DEFAULT_POLICY)
    args = parser.parse_args(argv)
    policy, masks, _ = policy_model.load_checkpoint(args.policy, 'cpu')
    policy.eval()
    order = [list(masks).index(m) for m in MASKS]
    for path in args.image:
        gray = load_gray(path)
        with torch.inference_mode():
            p = torch.softmax(policy_model.logits_on_frames(policy, gray), 1)[0, order].numpy()
        best = int(np.argmax(p))
        probs = '  '.join(f'{label} {100 * v:5.1f}%' for label, v in zip(LABELS, p))
        print(f'{Path(path).name:28s} -> {LABELS[best]:7s} | {probs}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
