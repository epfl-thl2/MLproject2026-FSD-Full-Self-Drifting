"""Build a self-contained page for verifying curb positions on true future frames.

Open the generated curb_labeler.html in a browser, correct/confirm the automatic
proposals, export curb_labels.json, then pass it to evaluate_image_quality.py
with --curb-labels. Proposals are heuristics until a person confirms a frame.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse

import numpy as np
from PIL import Image

from Project2.prediction.src.curb_labels import labeler_html
from Project2.prediction.src.predictor_training import load_pairs, sha256

ROOT = Path(__file__).resolve().parents[3]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'Project2/prediction/prediction_data/lap01/a_only_retry01')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--split', choices=('train', 'val'), default='train')
    args = parser.parse_args(argv)
    root = args.data.resolve()
    rows, _ = load_pairs([root], fit_only=True, require_train=False, allowed_splits={'train', 'val'})
    rows = sorted((r for r in rows if r['split'] == args.split), key=lambda r: r['anchor_id'])
    if not rows:
        parser.error(f'No {args.split} rows')
    frames = []
    for r in rows:
        path = root / 'raw' / r['anchor_id'] / (r['branch_id'] + '_target.png')
        with Image.open(path) as image:
            frames.append(dict(anchor_id=r['anchor_id'], rgb=np.array(image.convert('RGB')), gray=r['y']))
    source = dict(collection=str(root), split=args.split, manifest_sha256=sha256(root / 'manifest.json'))
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output / 'curb_labeler.html').write_text(labeler_html(frames, source), encoding='utf-8')
    print(f'Open {output / "curb_labeler.html"}; {len(frames)} frames', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
