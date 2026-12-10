"""Multi-seed, deterministic TRAINING-FIT study of predictor recipes.

Earlier single-seed comparisons were below the run-to-run noise floor: the same
recipe and seed gave v8 agreement from 57% to 75% because CUDA training was not
bitwise repeatable. Training is now deterministic, so remaining spread is real
seed variance; every recipe uses the same seeds and is compared per seed.

This runner only trains. Score the result with evaluate_image_quality.py.
No validation/test data, and v8 is neither in the loss nor in selection.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse
from concurrent.futures import ThreadPoolExecutor
import shutil
import threading

from Project2.prediction.src.predictor_training import read_json, write_json, sha256
from Project2.prediction.training.run_loss_ablation import ROOT, run_command

# Fixed before training. Each recipe changes one thing relative to full_l1.
RECIPES = {
    'full_l1': [],
    'fixed4': ['--road-weight', '4'],
    'gradient025': ['--gradient-weight', '0.25'],
    'color4': ['--road-region', 'color', '--road-weight', '4'],
    'full_position': ['--loss-area', 'full', '--boundary-weight', '0.1'],
    'residual': ['--output-mode', 'residual'],
}
SEEDS = (2026, 2027, 2028, 2029, 2030)


def same_weights(a, b):
    import torch
    left, right = (torch.load(p, map_location='cpu', weights_only=True)['state_dict'] for p in (a, b))
    return left.keys() == right.keys() and all(torch.equal(left[k], right[k]) for k in left)


def run(args):
    unknown = set(args.recipes) - set(RECIPES)
    if unknown:
        raise ValueError(f'Unknown recipes: {sorted(unknown)}')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(__file__, output / Path(__file__).name)
    study = dict(format='seed_study_v1', status='running', fit_only=True, held_out=False, acceptance_ready=False,
                 data=[str(Path(d).resolve()) for d in args.data], epochs=args.epochs, seeds=list(args.seeds),
                 recipes={name: RECIPES[name] for name in args.recipes}, baseline='full_l1',
                 selection='minimum full-frame train MAE (valid-area MAE is not used); v8 not used',
                 deterministic_training=True, runs=[])
    lock = threading.Lock()
    write_json(output / 'study.json', study)

    def one(recipe, seed, suffix=''):
        name = f'{recipe}_seed{seed}{suffix}'
        directory = output / name
        command = [sys.executable, str(ROOT / 'Project2/prediction/training/train_predictor.py'), '--data',
                   *[str(Path(d).resolve()) for d in args.data], '--output', str(directory), '--fit-only',
                   '--epochs', str(args.epochs), '--seed', str(seed), '--device', args.device, *RECIPES[recipe]]
        entry = dict(name=name, recipe=recipe, seed=seed, directory=name, command=command[1:],
                     repeat_control=bool(suffix))
        try:
            run_command(command, output / f'{name}_training.log')
            run_json = read_json(directory / 'run.json')
            if not run_json.get('determinism', {}).get('use_deterministic_algorithms'):
                raise ValueError('Training did not record deterministic algorithms')
            entry.update(status='complete', checkpoint_sha256=sha256(directory / 'best.pt'),
                         best_epoch=read_json(directory / 'metrics.json')['best_epoch'])
        except Exception as error:  # Keep failures visible in the study record.
            entry.update(status='failed', error=str(error))
        with lock:
            study['runs'].append(entry)
            write_json(output / 'study.json', study)
        print(entry['status'].upper(), name, flush=True)

    jobs = [(recipe, seed, '') for seed in args.seeds for recipe in args.recipes]
    # Same recipe and seed trained again under parallel load: must be bitwise identical.
    control = (args.recipes[0], args.seeds[0], '_repeat')
    jobs.insert(1, control)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda job: one(*job), jobs))
    study['runs'].sort(key=lambda r: (r['recipe'], r['seed'], r['repeat_control']))
    first, repeat = (output / f'{control[0]}_seed{control[1]}{s}/best.pt' for s in ('', control[2]))
    study['repeat_control'] = dict(original=first.parent.name, repeat=repeat.parent.name,
                                   bitwise_identical_state_dict=same_weights(first, repeat)
                                   if first.exists() and repeat.exists() else None)
    study['status'] = ('complete' if all(r['status'] == 'complete' for r in study['runs'])
                       and study['repeat_control']['bitwise_identical_state_dict'] else 'partial')
    write_json(output / 'study.json', study)
    print(f"Study {study['status']}: {output}", flush=True)
    return 0 if study['status'] == 'complete' else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, nargs='+',
                        default=[ROOT / 'Project2/prediction/prediction_data/lap01/a_only_retry01'])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--recipes', nargs='+', default=list(RECIPES))
    parser.add_argument('--seeds', type=int, nargs='+', default=list(SEEDS))
    parser.add_argument('--epochs', type=int, default=250)
    parser.add_argument('--jobs', type=int, default=3, help='Parallel training processes; determinism is per process')
    parser.add_argument('--device', choices=['cpu', 'cuda', 'auto'], default='auto')
    args = parser.parse_args(argv)
    if args.epochs <= 0 or args.jobs <= 0 or len(set(args.seeds)) != len(args.seeds):
        parser.error('epochs/jobs must be positive and seeds unique')
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
