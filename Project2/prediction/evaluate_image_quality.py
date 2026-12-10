"""Score predicted future frames with v8-independent image metrics.

Primary: pixel fidelity, sharpness (equivalent blur sigma), automatic edge
proxy and, when given, human-verified curb scanline error. Every report
includes fixed references (copy current; true future blurred by sigma 1/2/3)
so numbers can be read on a common scale. Multi-seed runs are summarized per
recipe as mean +/- std and compared to the baseline seed by seed.

v8 agreement is optional (--v8) and reported only as a secondary, downstream
check; it is never used to rank recipes here.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import argparse
from collections import defaultdict
import shutil

import numpy as np
from PIL import Image, ImageDraw
import torch

from Project2.prediction.src import image_quality as iq
from Project2.prediction.src.curb_labels import load_labels
from Project2.prediction.src.predictor_training import load_pairs, read_json, write_json, sha256

ROOT = Path(__file__).resolve().parents[2]
PRIMARY = ('mae_255', 'roi_mae_255', 'roi_ssim', 'sharpness_ratio', 'blur_equivalent_sigma', 'edge_proxy_px',
           'edge_proxy_equivalent_sigma', 'curb_error_px', 'curb_missing_rate')
SECONDARY = ('v8_tv_distance', 'v8_agreement', 'v8_left', 'v8_right', 'v8_missed_turns',
             'v8road_tv_distance', 'v8road_agreement')
LOWER_BETTER = {'mae_255', 'roi_mae_255', 'blur_equivalent_sigma', 'edge_proxy_px', 'edge_proxy_equivalent_sigma',
                'curb_error_px', 'curb_missing_rate', 'v8_tv_distance', 'v8_missed_turns', 'v8road_tv_distance'}
HIGHER_BETTER = {'roi_ssim', 'v8_agreement', 'v8_left', 'v8_right', 'v8road_agreement'}


def load_predictions(path, anchor_ids, masks):
    path = Path(path)
    if path.is_dir():
        path = path / 'train' / 'predictions.npz'
    with np.load(path, allow_pickle=False) as data:
        order = {a: i for i, a in enumerate(data['anchor_id'].tolist())}
        if set(order) != set(anchor_ids):
            raise ValueError(f'Prediction anchors differ from evaluated rows: {path}')
        index = [order[a] for a in anchor_ids]
        if 'masks' in data.files and data['masks'][index].tolist() != masks:
            raise ValueError(f'Prediction actions differ from evaluated rows: {path}')
        return iq.to_uint8(data['predicted'][index]), sha256(path)


class V8Probe:
    """Secondary downstream check with the frozen policy (never used for ranking)."""

    def __init__(self, targets):
        from Project2.SupervisedLearning.src import model as policy_model
        from Project2.prediction.src.predictor_selection import DEFAULT_POLICY, MASKS
        self.pm, self.path = policy_model, DEFAULT_POLICY
        self.policy, masks, _ = policy_model.load_checkpoint(DEFAULT_POLICY, 'cpu')
        self.policy.eval()
        self.order = [list(masks).index(m) for m in MASKS]  # A, A+Left, A+Right
        self.targets = targets
        self.truth = self.probs(targets)
        self.labels = self.truth.argmax(1)

    @torch.inference_mode()
    def probs(self, frames):
        out = [torch.softmax(self.pm.logits_on_frames(self.policy, frames[s:s + 8]), 1).numpy()
               for s in range(0, len(frames), 8)]
        return np.concatenate(out)[:, self.order]

    def score(self, frames):
        p = self.probs(frames)
        guess, t = p.argmax(1), self.labels
        turn = t != 0
        # Road-only composite: true future everywhere except the road ROI, which
        # comes from the scored image. Isolates the road prediction from v8's
        # reliance on the minimap/HUD.
        composite = self.targets.copy()
        y0, y1, x0, x1 = iq.ROAD_ROI
        composite[:, y0:y1, x0:x1] = frames[:, y0:y1, x0:x1]
        r = self.probs(composite)
        return dict(v8_tv_distance=float((0.5 * np.abs(p - self.truth).sum(1)).mean()),
                    v8_agreement=float((guess == t).mean()),
                    v8_left=float((guess[t == 1] == 1).mean()) if (t == 1).any() else None,
                    v8_right=float((guess[t == 2] == 2).mean()) if (t == 2).any() else None,
                    v8_missed_turns=int((turn & (guess == 0)).sum()),
                    v8road_tv_distance=float((0.5 * np.abs(r - self.truth).sum(1)).mean()),
                    v8road_agreement=float((r.argmax(1) == t).mean()))


def runs_from_args(args):
    runs = []
    for study in args.study or []:
        record = read_json(Path(study) / 'study.json')
        for r in record['runs']:
            if r['status'] == 'complete':
                runs.append(dict(name=r['name'], recipe=r['recipe'], seed=r['seed'], repeat=r.get('repeat_control', False),
                                 path=Path(study) / r['directory']))
    for item in args.runs or []:
        name, _, path = item.partition('=')
        recipe, _, seed = name.partition('@')
        runs.append(dict(name=name, recipe=recipe, seed=int(seed) if seed else None, repeat=False, path=Path(path)))
    if not runs:
        raise ValueError('Nothing to evaluate; pass --study and/or --runs')
    return runs


def stats(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return dict(mean=float(np.mean(values)), std=float(np.std(values, ddof=1)) if len(values) > 1 else 0.0,
                min=float(np.min(values)), max=float(np.max(values)), n=len(values))


def better(metric, delta):
    if metric in LOWER_BETTER:
        return delta < 0
    if metric in HIGHER_BETTER:
        return delta > 0
    return None


def aggregate(results, baseline, metrics):
    by_recipe = defaultdict(dict)
    for r in results:
        if not r['repeat'] and r['seed'] is not None:
            by_recipe[r['recipe']][r['seed']] = r['summary']
    table, paired = {}, {}
    for recipe, seeds in by_recipe.items():
        table[recipe] = {m: stats([s.get(m) for s in seeds.values()]) for m in metrics}
        table[recipe]['seeds'] = sorted(seeds)
        if recipe == baseline or baseline not in by_recipe:
            continue
        common = sorted(set(seeds) & set(by_recipe[baseline]))
        paired[recipe] = {}
        for m in metrics:
            deltas = [seeds[s][m] - by_recipe[baseline][s][m] for s in common
                      if seeds[s].get(m) is not None and by_recipe[baseline][s].get(m) is not None]
            if deltas:
                wins = [better(m, d) for d in deltas]
                paired[recipe][m] = dict(**stats(deltas), seeds_better=None if wins[0] is None else int(sum(wins)))
    return table, paired


def fmt(s, digits=3, pct=False):
    if s is None:
        return 'n/a'
    scale = 100 if pct else 1
    return f"{s['mean'] * scale:.{digits}f} ± {s['std'] * scale:.{digits}f}"


def write_report(output, report):
    lines = ['# Predicted-frame image quality (v8-independent)', '',
             f"Mode: {report['mode']}. Samples: {report['n']} ({report['split']}), races: {report['races']}. "
             'Diagnostic on fitting/selection data, not a held-out result.', '',
             'Primary metrics compare rounded uint8 predictions with the true future frame. '
             'Sharpness and edge proxy are also expressed as the Gaussian blur sigma of the true future that scores the same. '
             'The edge proxy uses automatic road/grass candidates, not verified boundaries.', '',
             '## References (fixed scale)', '',
             '| Image set | Full MAE ↓ | ROI MAE ↓ | ROI SSIM ↑ | Sharpness ratio | Blur-equiv σ ↓ | Edge proxy px ↓ | Edge-equiv σ ↓ | Curb err px ↓ | Curb missing ↓ |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']

    def cells(s):
        g = lambda k, d=3: 'n/a' if s.get(k) is None else f'{s[k]:.{d}f}'
        miss = 'n/a' if s.get('curb_missing_rate') is None else f"{100 * s['curb_missing_rate']:.1f}%"
        return [g('mae_255'), g('roi_mae_255'), g('roi_ssim'), g('sharpness_ratio'), g('blur_equivalent_sigma', 2),
                g('edge_proxy_px'), g('edge_proxy_equivalent_sigma', 2), g('curb_error_px', 2), miss]
    for name, s in report['references'].items():
        lines.append(f'| {name} | ' + ' | '.join(cells(s)) + ' |')
    if report['recipes']:
        lines += ['', '## Recipes: mean ± std over seeds', '',
                  '| Recipe | Seeds | Full MAE ↓ | ROI MAE ↓ | ROI SSIM ↑ | Sharpness ratio | Blur-equiv σ ↓ | Edge proxy px ↓ | Edge-equiv σ ↓ | Curb err px ↓ |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for recipe, t in report['recipes'].items():
            lines.append(f"| {recipe} | {len(t['seeds'])} | " + ' | '.join(
                fmt(t[m], 2 if 'sigma' in m or 'curb' in m else 3) for m in
                ('mae_255', 'roi_mae_255', 'roi_ssim', 'sharpness_ratio', 'blur_equivalent_sigma',
                 'edge_proxy_px', 'edge_proxy_equivalent_sigma', 'curb_error_px')) + ' |')
        lines += ['', f"## Paired against `{report['baseline']}` (same seed): mean Δ ± std, seeds better", '',
                  '| Recipe | Δ Full MAE | Δ ROI MAE | Δ ROI SSIM | Δ Blur-equiv σ | Δ Edge proxy px | Δ Curb err px |',
                  '|---|---:|---:|---:|---:|---:|---:|']
        for recipe, p in report['paired'].items():
            def d(m):
                if m not in p:
                    return 'n/a'
                wins = '' if p[m]['seeds_better'] is None else f" ({p[m]['seeds_better']}/{p[m]['n']})"
                return f"{p[m]['mean']:+.3f} ± {p[m]['std']:.3f}{wins}"
            lines.append(f'| {recipe} | ' + ' | '.join(d(m) for m in ('mae_255', 'roi_mae_255', 'roi_ssim',
                                                                      'blur_equivalent_sigma', 'edge_proxy_px', 'curb_error_px')) + ' |')
        lines += ['', 'A recipe is a credible improvement only if the paired Δ is consistent in sign across seeds '
                  'and large relative to its std; one race and overlapping windows still limit any claim.']
    if report.get('v8'):
        lines += ['', '## Secondary: frozen v8 downstream check (not used for ranking)', '',
                  'TV distance = mean total-variation distance between v8 action probabilities on the image and on the true future (0 = identical). '
                  'Hard agreement on 56 overlapping samples is noisy; read it alongside TV. '
                  'Road-only columns: the true future with only the road ROI replaced by the scored image, '
                  'which removes v8\'s dependence on the predicted minimap/HUD.', '',
                  '| Image set / recipe | TV distance ↓ | Agreement ↑ | Left ↑ | Right ↑ | Missed turns ↓ | Road-only TV ↓ | Road-only agreement ↑ |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|']
        pct = lambda v: 'n/a' if v is None else f'{100 * v:.1f}%'
        for name, s in report['references'].items():
            if 'v8_tv_distance' in s:
                lines.append(f"| {name} | {s['v8_tv_distance']:.3f} | {pct(s['v8_agreement'])} | {pct(s['v8_left'])} | "
                             f"{pct(s['v8_right'])} | {s['v8_missed_turns']} | {s['v8road_tv_distance']:.3f} | "
                             f"{pct(s['v8road_agreement'])} |")
        for recipe, t in report['recipes'].items():
            if t.get('v8_tv_distance'):
                lines.append(f"| {recipe} (mean ± std) | {fmt(t['v8_tv_distance'])} | {fmt(t['v8_agreement'], 1, True)} | "
                             f"{fmt(t['v8_left'], 1, True)} | {fmt(t['v8_right'], 1, True)} | {fmt(t['v8_missed_turns'], 1)} | "
                             f"{fmt(t['v8road_tv_distance'])} | {fmt(t['v8road_agreement'], 1, True)} |")
    if report.get('repeat_controls'):
        lines += ['', '## Repeat controls', '']
        for c in report['repeat_controls']:
            lines.append(f"- `{c['repeat']}` vs `{c['original']}`: identical uint8 predictions = **{c['identical_predictions']}**")
    lines += ['', 'Per-run summaries: [metrics.json](metrics.json). Per-sample values: [per_sample.json](per_sample.json). '
              'Visual check: [comparison.png](comparison.png).']
    (output / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def comparison_figure(output, rows, columns):
    selected = np.linspace(0, len(rows) - 1, min(6, len(rows)), dtype=int).tolist()
    canvas = Image.new('RGB', (240 * len(columns), 184 * len(selected)), 'white')
    draw = ImageDraw.Draw(canvas)
    for k, i in enumerate(selected):
        for j, (label, images) in enumerate(columns):
            draw.text((j * 240 + 3, k * 184 + 3), f'{label} | {rows[i]["anchor_id"]}', fill='black')
            canvas.paste(Image.fromarray(images[i]).convert('RGB'), (j * 240, k * 184 + 22))
    canvas.save(output / 'comparison.png')


def evaluate(args):
    rows, provenance = load_pairs([args.data], fit_only=True, require_train=False, allowed_splits={'train', 'val'},
                                  road_region='color', boundary_supervision=True)
    rows = sorted((r for r in rows if r['split'] == args.split), key=lambda r: r['anchor_id'])
    if not rows:
        raise ValueError(f'No {args.split} rows')
    anchors, masks = [r['anchor_id'] for r in rows], [r['mask'] for r in rows]
    X, Y = np.stack([r['x'] for r in rows]), np.stack([r['y'] for r in rows])
    labels = load_labels(args.curb_labels, rows) if args.curb_labels else None
    reference = iq.TargetReference(Y, np.stack([r['boundary_candidates'] for r in rows]))
    probe = V8Probe(Y) if args.v8 else None

    def score(images):
        per, summary = iq.score_images(images, reference, labels, anchors)
        if probe:
            summary.update(probe.score(images))
        return per, summary

    references, per_sample = {}, {}
    sets = [('true_future (floor)', Y), ('copy_current', X)] + [(f'true_blur_sigma{s:g}', reference.blurred[s])
                                                               for s in iq.REFERENCE_SIGMAS]
    for name, images in sets:
        per, references[name] = score(images)
        per_sample[name] = per
    runs, results, predictions = runs_from_args(args), [], {}
    for run in runs:
        images, digest = load_predictions(run['path'], anchors, masks)
        per, summary = score(images)
        predictions[run['name']] = images
        per_sample[run['name']] = per
        results.append(dict(**{k: v for k, v in run.items() if k != 'path'}, path=str(run['path'].resolve()),
                            predictions_sha256=digest, summary=summary))
        print(run['name'], {k: round(v, 4) for k, v in summary.items() if isinstance(v, float)}, flush=True)
    metrics = list(PRIMARY) + (list(SECONDARY) if probe else [])
    recipes, paired = aggregate(results, args.baseline, metrics)
    controls = []
    for r in results:
        if r['repeat']:
            original = next((o for o in results if o['recipe'] == r['recipe'] and o['seed'] == r['seed'] and not o['repeat']), None)
            if original:
                controls.append(dict(original=original['name'], repeat=r['name'],
                                     identical_predictions=bool(np.array_equal(predictions[original['name']], predictions[r['name']]))))
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = dict(format='image_quality_v1', mode='training/validation diagnostic',
                  split=args.split, n=len(rows), races=len({r['parent_race_id'] for r in rows}),
                  data=str(Path(args.data).resolve()), baseline=args.baseline,
                  settings=dict(roi_yx=list(iq.ROAD_ROI), sigma_grid=list(iq.SIGMA_GRID), reference_sigmas=list(iq.REFERENCE_SIGMAS),
                                curb_scanlines=list(iq.CURB_SCANLINES), curb_window=iq.CURB_WINDOW,
                                curb_min_contrast=iq.CURB_MIN_CONTRAST, edge_proxy_curve=reference.edge_curve.tolist()),
                  curb_labels=None if not labels else dict(path=str(Path(args.curb_labels).resolve()),
                                                           sha256=sha256(args.curb_labels)),
                  v8=dict(policy=str(probe.path), sha256=sha256(probe.path), role='secondary; not used for ranking') if probe else None,
                  references=references, runs=results, recipes=recipes, paired=paired, repeat_controls=controls,
                  provenance=provenance)
    write_json(output / 'metrics.json', report)
    serial = {name: {k: (v if k == 'curb_points' else np.asarray(v).tolist()) for k, v in per.items()}
              for name, per in per_sample.items()}
    write_json(output / 'per_sample.json', dict(anchor_ids=anchors, values=serial))
    first = {}
    for r in results:
        if not r['repeat'] and r['recipe'] not in first:
            first[r['recipe']] = r['name']
    comparison_figure(output, rows, [('Current', X), ('True +60', Y)] + [(n, predictions[n]) for n in first.values()])
    source = output / 'source'
    source.mkdir()
    for path in (Path(__file__), Path(iq.__file__), Path(iq.__file__).with_name('curb_labels.py')):
        shutil.copy2(path, source / path.name)
    write_report(output, report)
    print(f"Saved {output / 'report.md'}", flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'Project2/prediction/prediction_data/lap01/a_only_retry01')
    parser.add_argument('--study', type=Path, nargs='+', help='run_seed_study.py output directories')
    parser.add_argument('--runs', nargs='+', help='NAME[@SEED]=RUN_DIR or predictions.npz')
    parser.add_argument('--split', choices=('train', 'val'), default='train',
                        help='Diagnostic splits only; held-out tests go through evaluate_predictor.py leakage checks')
    parser.add_argument('--baseline', default='full_l1')
    parser.add_argument('--curb-labels', type=Path, help='Exported curb_labels.json (verified frames only)')
    parser.add_argument('--v8', action='store_true', help='Add secondary frozen-v8 downstream check')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        return evaluate(args)
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    raise SystemExit(main())
