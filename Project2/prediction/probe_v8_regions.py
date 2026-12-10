"""Black-box probes of the frozen v8 policy on true future frames (diagnostic only).

A. Blur one screen region (Gaussian sigma) and count changed v8 actions.
B. Replace one region with the CURRENT frame's pixels (still a normal game
   image) and count changed actions; also the minimap set to black.
C. How often the player's kart sits next to grass in current vs true future
   frames, and v8's actions/confidence there.

Nothing is trained; v8 is loaded read-only and its hash is recorded.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import argparse

import numpy as np
from PIL import Image
import torch

from Project2.SupervisedLearning.src import model as policy_model
from Project2.prediction.src import image_quality as iq
from Project2.prediction.src.curb_labels import grass_mask
from Project2.prediction.src.predictor_selection import DEFAULT_POLICY, MASKS
from Project2.prediction.src.predictor_training import load_pairs, sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
REGIONS = {
    'road_roi': [(64, 140, 32, 176)],
    'top_sky_hud_horizon': [(0, 75, 0, 240)],
    'minimap': [(100, 160, 180, 240)],
    'left_icons_and_rank': [(75, 118, 0, 30), (125, 160, 0, 45)],
    'whole_frame': [(0, 160, 0, 240)],
}
KART_SIDES = dict(left=(135, 150, 92, 102), right=(135, 150, 138, 148))  # strips beside the player's kart


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'Project2/prediction/prediction_data/lap01/a_only_retry01')
    parser.add_argument('--policy', type=Path, default=DEFAULT_POLICY)
    parser.add_argument('--sigma', type=float, default=2.0)
    parser.add_argument('--output', type=Path, required=True, help='JSON result path (must not exist)')
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error('Output exists')
    torch.set_num_threads(4)
    root = args.data.resolve()
    rows, _ = load_pairs([root], fit_only=True, require_train=False, allowed_splits={'train', 'val'})
    rows = sorted(rows, key=lambda r: r['anchor_id'])
    X, Y = np.stack([r['x'] for r in rows]), np.stack([r['y'] for r in rows])
    policy, masks, _ = policy_model.load_checkpoint(args.policy, 'cpu')
    policy.eval()
    order = [list(masks).index(m) for m in MASKS]

    @torch.inference_mode()
    def probs(frames):
        return np.concatenate([torch.softmax(policy_model.logits_on_frames(policy, frames[s:s + 8]), 1).numpy()
                               for s in range(0, len(frames), 8)])[:, order]

    truth = probs(Y)
    labels = truth.argmax(1)
    changed = lambda frames: int((probs(frames).argmax(1) != labels).sum())
    blurred = iq.gaussian_blur(Y, args.sigma)
    result = dict(n=len(rows), policy=str(args.policy.resolve()), policy_sha256=sha256(args.policy),
                  labels_A_L_R=np.bincount(labels, minlength=3).tolist(), sigma=args.sigma,
                  blur_one_region={}, current_pixels_one_region={})
    for name, boxes in REGIONS.items():
        blur, current = Y.copy(), Y.copy()
        for y0, y1, x0, x1 in boxes:
            blur[:, y0:y1, x0:x1] = blurred[:, y0:y1, x0:x1]
            current[:, y0:y1, x0:x1] = X[:, y0:y1, x0:x1]
        result['blur_one_region'][name] = changed(blur)
        result['current_pixels_one_region'][name] = changed(current)
    outside = blurred.copy()
    outside[:, 64:140, 32:176] = Y[:, 64:140, 32:176]
    result['blur_one_region']['everything_except_road_roi'] = changed(outside)
    black = Y.copy()
    black[:, 100:160, 180:240] = 0
    result['minimap_black'] = changed(black)

    def beside_grass(kind):
        sides = []
        for r in rows:
            with Image.open(root / 'raw' / r['anchor_id'] / f"{r['branch_id']}_{kind}.png") as image:
                g = grass_mask(np.array(image.convert('RGB')))
            sides.append([g[y0:y1, x0:x1].mean() > .5 for y0, y1, x0, x1 in KART_SIDES.values()])
        return np.array(sides)
    start, future = beside_grass('start'), beside_grass('target')
    edge = future.any(1)
    result['kart_beside_grass'] = dict(
        rule='grass on >50% of a 15x10 strip beside the kart (rows 135-149)',
        current_any=int(start.any(1).sum()), future_any=int(edge.sum()), future_both=int(future.all(1).sum()),
        v8_labels_future_beside_grass=np.bincount(labels[edge], minlength=3).tolist(),
        v8_labels_future_on_road=np.bincount(labels[~edge], minlength=3).tolist(),
        v8_top_prob_beside_grass=float(truth.max(1)[edge].mean()) if edge.any() else None,
        v8_top_prob_on_road=float(truth.max(1)[~edge].mean()) if (~edge).any() else None,
        grass_left_v8_right=[int((labels[future[:, 0]] == 2).sum()), int(future[:, 0].sum())],
        grass_right_v8_left=[int((labels[future[:, 1]] == 1).sum()), int(future[:, 1].sum())])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.output, result)
    print(result, flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
