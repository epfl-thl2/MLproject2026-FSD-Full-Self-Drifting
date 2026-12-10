"""Equal-budget, single-seed TRAINING-FIT diagnostic of color-supervised loss.

No held-out or driving-performance claims; all three candidates are retained.
Color thresholds are fixed before training. Full-frame MAE selects checkpoints
for every variant. Frozen v8 only evaluates after training.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import argparse
import shutil
import numpy as np
from PIL import Image, ImageDraw
from Project2.prediction.src.predictor_training import load_pairs, read_json, write_json, sha256
from Project2.prediction.src.predictor_evaluation import audit_pairs
from Project2.prediction.src.road_mask import SETTINGS
from Project2.prediction.training.run_loss_ablation import ROOT, run_command, compact

VARIANTS = {'baseline': ('fixed', 1), 'fixed4': ('fixed', 4), 'color4': ('color', 4)}


def run(args):
    rows, provenance = load_pairs([args.data], fit_only=True, allowed_splits={'train'}, road_region='color')
    evidence, reviews = audit_pairs([args.data], rows)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(__file__, output / Path(__file__).name)
    counts = [int(r['road_mask'].sum()) for r in rows]
    plan = dict(status='running', fit_only=True, acceptance_ready=False, held_out=False,
                seed=args.seed, epochs=args.epochs, variants=VARIANTS, gradient_weight=0,
                selection='minimum full-frame train MAE every 10 epochs',
                input='single full grayscale frame plus held action; no mask at inference',
                mask=SETTINGS, mask_pixels=dict(min=min(counts), max=max(counts), mean=float(np.mean(counts)),
                empty=sum(c == 0 for c in counts)), provenance=provenance,
                raw_evidence=evidence, collection_reviews=reviews, rows=[])
    write_json(output / 'experiment.json', plan)
    masks = output / 'target_masks'
    masks.mkdir()
    for r in rows:
        Image.fromarray(r['road_mask'].astype(np.uint8) * 255).save(masks / (r['anchor_id'] + '_' + r['branch_id'] + '.png'))
    selected = np.linspace(0, len(rows) - 1, min(12, len(rows)), dtype=int).tolist()
    sheet = Image.new('RGB', (960, 190 * ((len(selected) + 1) // 2)), 'white')
    draw = ImageDraw.Draw(sheet)
    for k, i in enumerate(selected):
        r = rows[i]
        x, y = (k % 2) * 480, (k // 2) * 190
        draw.text((x + 3, y + 3), r['anchor_id'] + ' | target RGB / candidate mask', fill='black')
        with Image.open(args.data / 'raw' / r['anchor_id'] / (r['branch_id'] + '_target.png')) as im:
            sheet.paste(im.convert('RGB'), (x, y + 24))
        sheet.paste(Image.fromarray(r['road_mask'].astype(np.uint8) * 255).convert('RGB'), (x + 240, y + 24))
    sheet.save(output / 'mask_review.png')
    predictions = {}
    try:
        for name, (region, weight) in VARIANTS.items():
            directory = output / name
            print('START ' + name, flush=True)
            run_command([sys.executable, str(ROOT / 'Project2/prediction/training/train_predictor.py'),
                         '--data', str(args.data.resolve()), '--output', str(directory), '--fit-only',
                         '--epochs', str(args.epochs), '--seed', str(args.seed), '--device', args.device,
                         '--road-region', region, '--road-weight', str(weight), '--gradient-weight', '0'],
                        output / (name + '_training.log'))
            run_command([sys.executable, str(ROOT / 'Project2/prediction/evaluation/evaluate_predictor.py'),
                         '--data', str(args.data.resolve()), '--checkpoint', str(directory / 'best.pt'),
                         '--split', 'train', '--diagnostic', '--output', str(directory / 'premetrics')],
                        output / (name + '_evaluation.log'))
            report = read_json(directory / 'premetrics/report.json')
            with np.load(directory / 'train/predictions.npz', allow_pickle=False) as data:
                if list(data['anchor_id']) != [r['anchor_id'] for r in rows] or list(data['masks']) != [r['mask'] for r in rows]:
                    raise ValueError('Prediction/sample order mismatch')
                pred = np.clip(np.rint(data['predicted'] * 255), 0, 255).astype(np.uint8)
            predictions[name] = pred
            # Same target-derived candidates for every model; not segmentation accuracy.
            errors = [float(np.abs(p.astype(float) - r['y'])[r['road_mask']].mean())
                      for p, r in zip(pred, rows) if r['road_mask'].any()]
            result = dict(variant=name, **compact(report), color_candidate_mae_255=float(np.mean(errors)) if errors else None,
                          color_metric_samples=len(errors), checkpoint_sha256=sha256(directory / 'best.pt'),
                          best_epoch=read_json(directory / 'metrics.json')['best_epoch'],
                          policy_sha256=report['checkpoint_hashes']['policy'])
            plan['rows'].append(result)
            write_json(output / 'experiment.json', plan)
            print(result, flush=True)
        plan['status'] = 'complete'
        lines = ['# Color road-mask loss: training-fit diagnostic', '',
                 f"One seed ({args.seed}), {len(rows)} pairs, {len(provenance['races'])} race(s), {args.epochs} epochs per variant.",
                 'No independent validation/test. Candidate masks are heuristic, not ground-truth road labels.', '',
                 '| Variant | Full MAE | Fixed ROI MAE | Color candidate MAE | Agreement | Left | Right | Missed | Opposite |',
                 '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in plan['rows']:
            lines.append(f"| {r['variant']} | {r['mae_255']:.3f} | {r['road_mae_255']:.3f} | {r['color_candidate_mae_255']:.3f} | "
                         f"{r['agreement']:.2%} | {r['left']:.2%} | {r['right']:.2%} | {r['missed_turns']} | {r['opposite_turns']} |")
        lines += ['', 'v8 agreement measures fidelity to v8 on the true future image, not optimal driving.',
                  'All image errors use rounded uint8 predictions. No masking or painting is applied to model outputs.',
                  'Review mask_review.png and comparison.png; complete masks and all unsuccessful cases remain available.']
        (output / 'comparison.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        canvas = Image.new('RGB', (1200, 190 * len(selected)), 'white')
        draw = ImageDraw.Draw(canvas)
        for k, i in enumerate(selected):
            arrays = [rows[i]['x'], rows[i]['y']] + [predictions[name][i] for name in VARIANTS]
            for j, (label, arr) in enumerate(zip(['Current', 'True future', *VARIANTS], arrays)):
                draw.text((j * 240 + 3, k * 190 + 3), label + ' | ' + rows[i]['anchor_id'], fill='black')
                canvas.paste(Image.fromarray(arr).convert('RGB'), (j * 240, k * 190 + 24))
        canvas.save(output / 'comparison.png')
    except Exception as error:
        plan.update(status='failed', error=str(error))
        raise
    finally:
        write_json(output / 'experiment.json', plan)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'Project2/prediction/prediction_data/lap01/a_only_retry01')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--epochs', type=int, default=250)
    parser.add_argument('--device', choices=['cpu', 'cuda', 'auto'], default='auto')
    args = parser.parse_args()
    if args.epochs <= 0:
        parser.error('epochs must be positive')
    run(args)
