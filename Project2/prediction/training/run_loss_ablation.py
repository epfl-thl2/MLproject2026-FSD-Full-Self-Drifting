"""Run a predefined equal-budget image-loss study, explicitly on training data.

This runner does not consume a test set or train against the v8 evaluator.
All trials, including unsuccessful ones, remain in the experiment directory.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse
import json
import subprocess
from Project2.prediction.src.predictor_training import read_json, write_json, sha256

ROOT = Path(__file__).resolve().parents[3]
VARIANTS = {
    'baseline': (1., 0.),
    'road4': (4., 0.),
    'gradient025': (1., .25),
    'road4_gradient025': (4., .25),
}


def run_command(command, log):
    with log.open('w', encoding='utf-8') as handle:
        result = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}); see {log}')


def compact(report):
    row = report['overall']['predictor']
    return dict(**row['image'], agreement=row['policy']['agreement'],
                left=row['policy']['by_target_action']['A+Left']['agreement'],
                right=row['policy']['by_target_action']['A+Right']['agreement'],
                missed_turns=row['policy']['missed_turns'], opposite_turns=row['policy']['opposite_turns'])


def run(args):
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    plan = dict(status='running', fit_only=True, independent_test_available=False, acceptance_ready=False,
                data=str(args.data.resolve()), seeds=args.seeds, epochs=args.epochs,
                batch_size=8, width=16, lr=.001, selection='minimum full-frame training MAE, every 10 epochs',
                variants={k: dict(road_weight=v[0], gradient_weight=v[1]) for k, v in VARIANTS.items()},
                policy_used_in_loss=False, experiment='loss-only change; no history or telemetry input',
                sources={str(p.relative_to(ROOT)): sha256(p) for p in
                         (Path(__file__), ROOT/'Project2/prediction/src/predictor_training.py',
                          ROOT/'Project2/prediction/src/predictor_losses.py', ROOT/'Project2/prediction/src/frame_predictor.py',
                          ROOT/'Project2/prediction/src/predictor_selection.py',
                          ROOT/'Project2/prediction/src/predictor_evaluation.py')},
                rows=[])
    write_json(output/'experiment.json', plan)
    write_json(output/'ensemble_plan.json', dict(
        status='planned', phase='secondary diagnostic after all registered individual models finish',
        variants=list(VARIANTS), seeds=args.seeds, rules=['mean','median'],
        quantization='Quantize each model to native uint8, combine per pixel, round the mean to uint8',
        future_images_used_to_choose_pixels=False, held_out=False, acceptance_ready=False,
        comparison='Equal number of models in each ensemble; report higher inference cost separately'))
    try:
        for seed in args.seeds:
            for name, (road, gradient) in VARIANTS.items():
                label = f'{name}_seed{seed}'
                directory = output/label
                print(f'START {label}', flush=True)
                train = [sys.executable, str(ROOT/'Project2/prediction/training/train_predictor.py'), '--data', str(args.data.resolve()),
                         '--output', str(directory), '--fit-only', '--epochs', str(args.epochs), '--seed', str(seed),
                         '--road-weight', str(road), '--gradient-weight', str(gradient)]
                run_command(train, output/(label+'_training.log'))
                evaluation = [sys.executable, str(ROOT/'Project2/prediction/evaluation/evaluate_predictor.py'), '--data', str(args.data.resolve()),
                              '--checkpoint', str(directory/'best.pt'), '--split', 'train', '--diagnostic', '--output', str(directory/'premetrics')]
                run_command(evaluation, output/(label+'_evaluation.log'))
                report = read_json(directory/'premetrics/report.json')
                run_metadata = read_json(directory/'run.json')
                entry = dict(variant=name, seed=seed, directory=label, metrics=compact(report),
                             checkpoint_sha256=sha256(directory/'best.pt'),
                             policy_sha256=report['checkpoint_hashes']['policy'],
                             best_epoch=read_json(directory/'metrics.json')['best_epoch'],
                             training_seconds=read_json(directory/'metrics.json')['training_seconds'],
                             training_races=run_metadata['provenance']['races'], samples=report['overall']['n'])
                if entry['samples'] != 56 or entry['training_races'] != {'race01': 'train'}:
                    raise ValueError('This registered study expects exactly the 56 race01 training pairs')
                plan['rows'].append(entry)
                write_json(output/'experiment.json', plan)
                print(json.dumps(entry, ensure_ascii=False), flush=True)
        plan['status'] = 'complete'
    except Exception as error:
        plan['status'], plan['error'] = 'failed', str(error)
        raise
    finally:
        write_json(output/'experiment.json', plan)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT/'Project2/prediction/prediction_data/lap01/a_only_retry01')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', default=[2026, 2027, 2028])
    parser.add_argument('--epochs', type=int, default=250)
    args = parser.parse_args()
    if args.epochs < 1 or len(set(args.seeds)) != len(args.seeds): parser.error('Invalid epochs or duplicate seeds')
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
