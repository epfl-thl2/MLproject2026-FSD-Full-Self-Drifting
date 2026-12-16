"""Register or execute a train/validation-only direct/residual gradient study.

Default: write a plan without training. --execute requires >=2 train and >=2
validation races, raw per-update evidence, and both validation turn classes.
Test collections are rejected before their image arrays are opened.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse
import json
import subprocess

import numpy as np
import torch

from Project2.prediction.src.predictor_training import load_pairs, read_json, write_json, sha256
from Project2.prediction.src.predictor_evaluation import audit_pairs
from Project2.prediction.src.predictor_selection import DEFAULT_POLICY, TurnValidator

ROOT = Path(__file__).resolve().parents[3]
PREDICTION = ROOT / 'Project2/prediction'
GRADIENTS = (0., .1, .25, .5)
MODES = ('direct', 'residual')


def trials(seeds):
    return [dict(name=f'{mode}_g{gradient:g}_seed{seed}', output_mode=mode,
                 gradient_weight=gradient, seed=seed)
            for mode in MODES for gradient in GRADIENTS for seed in seeds]


def summarize(entries, seeds):
    expected = {(t['output_mode'], t['gradient_weight'], t['seed']) for t in trials(seeds)}
    actual = [(e['output_mode'], e['gradient_weight'], e['seed']) for e in entries]
    if len(actual) != len(expected) or set(actual) != expected:
        raise ValueError('Incomplete/duplicate trials: do not select a recipe from partial results')
    recipes = []
    for mode in MODES:
        for gradient in GRADIENTS:
            group = [e for e in entries if e['output_mode'] == mode and e['gradient_weight'] == gradient]
            rows = [e['validation'] for e in group]
            fields = ('balanced_turn_agreement', 'missed_turn_rate', 'road_mae_255')
            values = {k: [r[k] for r in rows] for k in fields}
            if any(v is None or not np.isfinite(v) for values_ in values.values() for v in values_):
                raise ValueError('Missing/non-finite validation metrics')
            recipes.append(dict(output_mode=mode, gradient_weight=gradient,
                                eligible_all_seeds=all(e['selection_status'] == 'eligible' for e in group),
                                mean={k: float(np.mean(v)) for k, v in values.items()},
                                range={k: [float(min(v)), float(max(v))] for k, v in values.items()},
                                trials=[e['name'] for e in group],
                                checkpoints=[e['checkpoint'] for e in group]))
    eligible = [r for r in recipes if r['eligible_all_seeds']]
    winner = max(eligible, key=lambda r: (r['mean']['balanced_turn_agreement'],
                 -r['mean']['missed_turn_rate'], -r['mean']['road_mae_255']), default=None)
    return dict(status='recipe_selected' if winner else 'no_eligible_recipe', recipes=recipes, winner=winner,
                independent_test_evaluated=False, acceptance_ready=False,
                note='Recipe uses all registered seeds; test all three locked checkpoints, never choose a seed on test scores.')


def run(args):
    # Reject test paths/metadata and failures before creating a training directory.
    provenance = audit = None
    if args.execute:
        rows, provenance = load_pairs(args.data, allowed_splits={'train', 'val'},
                                      allow_unreviewed=args.diagnostic_unreviewed)
        for split in ('train', 'val'):
            if len({r['parent_race_id'] for r in rows if r['split'] == split}) < 2:
                raise ValueError(f'Grid requires at least two independent {split} races')
        if any(r['mask'] != 1 for r in rows):
            raise ValueError('This first-round grid accepts only A branches')
        evidence, reviews = audit_pairs(args.data, rows)
        audit = dict(raw_evidence=evidence, collections=reviews)
        torch.set_num_threads(4)
        validator = TurnValidator([r for r in rows if r['split'] == 'val'], args.policy_checkpoint, 'cpu')
        policy_digest = validator.provenance['sha256']
        del validator
    else:
        policy_digest = sha256(args.policy_checkpoint)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = output / 'source'
    source.mkdir()
    source_hashes = {}
    source_paths = {}
    # Store every prediction source plus shared policy source, not only mutable paths.
    for path in [Path(__file__), *sorted((PREDICTION / 'src').glob('*.py')),
                 ROOT / 'Project2/SupervisedLearning/src/model.py']:
        name = 'policy_model.py' if path.name == 'model.py' else path.name
        (source / name).write_bytes(path.read_bytes())
        source_hashes[name] = sha256(path)
        source_paths[name] = path
    entries = trials(args.seeds)
    for entry in entries:
        command = [sys.executable, str(PREDICTION / 'training/train_predictor.py'), '--data',
                   *[str(p.resolve()) for p in args.data], '--output', str(output / entry['name']),
                   '--select-by', 'val-turn-agreement', '--output-mode', entry['output_mode'],
                   '--road-weight', '1', '--gradient-weight', str(entry['gradient_weight']),
                   '--seed', str(entry['seed']), '--epochs', str(args.epochs), '--batch-size', '8',
                   '--width', '16', '--lr', '0.001', '--evaluate-every', '10',
                   '--policy-checkpoint', str(args.policy_checkpoint.resolve()), '--device', args.device]
        if args.diagnostic_unreviewed:
            command.append('--diagnostic-unreviewed')
        entry['command'] = command
    plan = dict(status='running' if args.execute else 'prepared_only', trials=entries,
                data=[str(p.resolve()) for p in args.data], seeds=args.seeds, epochs=args.epochs,
                road_weight=1, policy_sha256=policy_digest, policy_used_in_loss=False,
                provenance=provenance, raw_audit=audit, sources=source_hashes,
                diagnostic_unreviewed=args.diagnostic_unreviewed,
                independent_test_evaluated=False, acceptance_ready=False, results=[])
    write_json(output / 'experiment.json', plan)
    if not args.execute:
        print(f'Prepared {len(entries)} trials only (no data loaded / no training): {output / "experiment.json"}')
        return 0
    try:
        for entry in entries:
            if any(sha256(path) != source_hashes[name] for name, path in source_paths.items()):
                raise ValueError('Source code changed during the registered grid; preserve this run and register a new one')
            if sha256(args.policy_checkpoint) != policy_digest:
                raise ValueError('Policy changed since experiment registration')
            print(f'START {entry["name"]}', flush=True)
            with (output / (entry['name'] + '.log')).open('w', encoding='utf-8') as log:
                result = subprocess.run(entry['command'], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(f'Training failed; inspect {entry["name"]}.log')
            directory = output / entry['name']
            run_config = read_json(directory / 'run.json')
            if run_config['provenance'] != provenance or run_config['selection_policy']['sha256'] != policy_digest:
                raise ValueError('Training data or policy changed during the registered grid')
            metrics = read_json(directory / 'metrics.json')
            checkpoint = directory / metrics['evaluated_checkpoint']
            plan['results'].append(dict(**{k: entry[k] for k in ('name', 'output_mode', 'gradient_weight', 'seed')},
                                        selection_status=metrics['selection_status'],
                                        validation=metrics['validation_turn_selection'],
                                        best_epoch=metrics['best_epoch'], checkpoint=str(checkpoint),
                                        checkpoint_sha256=sha256(checkpoint)))
            write_json(output / 'experiment.json', plan)
        summary = summarize(plan['results'], args.seeds)
        write_json(output / 'summary.json', summary)
        plan['status'] = 'complete'
        write_json(output / 'experiment.json', plan)
        if summary['winner']:
            write_json(output / 'locked_recipe.json', dict(**summary['winner'],
                       policy_sha256=policy_digest, experiment_sha256=sha256(output / 'experiment.json'),
                       checkpoints_sha256={p: sha256(p) for p in summary['winner']['checkpoints']}))
        print(json.dumps(summary, indent=2), flush=True)
    except Exception as error:
        plan['status'], plan['error'] = 'failed', str(error)
        raise
    finally:
        write_json(output / 'experiment.json', plan)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, nargs='+', required=True, help='Train/val collections only')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--diagnostic-unreviewed', action='store_true')
    parser.add_argument('--seeds', type=int, nargs='+', default=[2026, 2027, 2028])
    parser.add_argument('--epochs', type=int, default=250)
    parser.add_argument('--policy-checkpoint', type=Path, default=DEFAULT_POLICY)
    parser.add_argument('--device', choices=('auto', 'cpu', 'cuda'), default='auto')
    args = parser.parse_args(argv)
    if args.epochs < 1 or len(set(args.seeds)) != len(args.seeds) or len(args.seeds) < 3:
        parser.error('Positive epochs and at least three distinct seeds required')
    try:
        return run(args)
    except (ValueError, OSError, RuntimeError, KeyError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    raise SystemExit(main())
