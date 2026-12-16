"""Selection cannot hide missing turn classes, regressions, or test leakage."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import torch

from Project2.prediction.src.frame_predictor import (
    BUTTON_BITS, RESIDUAL_MODEL_VERSION, FramePredictor, encode_mask, load_predictor)
from Project2.prediction.src.predictor_selection import TurnValidator, selection_summary, selection_rank
from Project2.prediction.src.predictor_training import load_pairs, main, read_json
from Project2.prediction.tests.test_frame_predictor import collection
from Project2.prediction.training.run_validation_grid import summarize, trials


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def test_residual_starts_as_copy_learns_and_roundtrips(self):
        torch.manual_seed(6)
        model = FramePredictor(2, output_mode='residual')
        x = torch.rand(1, 1, 160, 240) * .6 + .2
        a = torch.from_numpy(encode_mask(1))[None]
        self.assertTrue(torch.equal(model(x, a), x))
        optimizer = torch.optim.Adam(model.parameters(), lr=.001)
        for _ in range(2):
            optimizer.zero_grad()
            (model(x, a) - (x + .1)).abs().mean().backward()
            self.assertGreater(model.output.bias.grad.abs().sum().item(), 0)
            optimizer.step()
        self.assertFalse(torch.equal(model(x, a), x))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'residual.pt'
            payload = dict(model_version=RESIDUAL_MODEL_VERSION, output_mode='residual', width=2,
                           image_shape=[160, 240], horizon=60, button_bits=BUTTON_BITS,
                           supported_masks=[1], state_dict=model.state_dict())
            torch.save(payload, path)
            loaded, _ = load_predictor(path)
            self.assertTrue(torch.equal(model(x, a), loaded(x, a)))
            payload.pop('output_mode')
            torch.save(payload, path)
            with self.assertRaisesRegex(ValueError, 'Incompatible'):
                load_predictor(path)
        with torch.no_grad():
            model.output.bias.fill_(10)
        self.assertTrue(torch.equal(model(x, a), torch.ones_like(x)))

    def test_balance_guards_ties_and_per_race_missing_classes(self):
        truth = [1, 1, 1, 1, 33, 17]
        races = ['straight'] * 4 + ['left', 'right']
        summary = selection_summary(truth, [1, 1, 1, 1, 33, 1], [1] * 6, [8] * 6, races)
        self.assertEqual(summary['predictor']['agreement'], 5/6)
        self.assertEqual(summary['balanced_turn_agreement'], .5)
        self.assertEqual(selection_rank(summary), (.5, -.5, -8))
        self.assertTrue(summary['eligible'])
        self.assertIsNone(summary['per_race']['left']['balanced_turn_agreement'])
        self.assertIsNone(summary['per_race']['straight']['missed_turn_rate'])
        worse_direction = selection_summary([33, 17], [33, 33], [1, 17], [5, 5], ['r', 'r'])
        self.assertFalse(worse_direction['eligible'])
        lower_miss = dict(summary, missed_turn_rate=0)
        self.assertGreater(selection_rank(lower_miss), selection_rank(summary))
        self.assertGreater(selection_rank(dict(lower_miss, road_mae_255=7)), selection_rank(lower_miss))

    def test_missing_turn_cannot_become_best(self):
        summary = selection_summary([1, 33], [1, 33], [1, 1], [0, 0], ['r', 'r'])
        self.assertEqual(summary['missing_turn_classes'], ['A+Right'])
        self.assertFalse(summary['eligible'])
        with self.assertRaisesRegex(ValueError, 'both left and right'):
            selection_rank(summary)

    def test_test_collection_rejected_before_arrays_opened(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'test'
            collection(root, split='test')
            with patch('numpy.load', side_effect=AssertionError('Test pixels were accessed')):
                with self.assertRaisesRegex(ValueError, 'Forbidden split'):
                    load_pairs([root], fit_only=True, allowed_splits={'train', 'val'})

    def test_validator_mapping_freezing_and_quantization(self):
        class Policy(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.dummy = torch.nn.Parameter(torch.tensor(0.))

            def forward(self, x):
                value = (x[:, 0, 0, 0] * 255).round()
                return torch.stack((-(value-0).abs(), -(value-200).abs(), -(value-100).abs()), 1)

        rows = [dict(split='val', mask=1, parent_race_id='val1',
                     x=np.zeros((160, 240), np.uint8), y=np.full((160, 240), value, np.uint8))
                for value in (100, 200)]
        network = Policy()
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / 'unit_test_policy.pt'
            checkpoint.write_bytes(b'unit test fixture, not an actual model')
            with patch('Project2.prediction.src.predictor_selection.policy_model.load_checkpoint',
                       return_value=(network, [1, 17, 33], {'normalization': 'uint8_div_255'})):
                validator = TurnValidator(rows, checkpoint)
                result = validator.score(np.stack([r['y'] for r in rows]).astype(np.float32) / 255)
                self.assertEqual(result['balanced_turn_agreement'], 1)
                self.assertEqual(result['road_mae_255'], 0)
                self.assertFalse(network.training)
                self.assertFalse(network.dummy.requires_grad)
                self.assertIsNone(network.dummy.grad)
                checkpoint.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'changed'):
                    validator.verify_policy()
        with self.assertRaisesRegex(ValueError, 'validation rows only'):
            TurnValidator([dict(rows[0], split='train')])

    def test_checkpoint_outputs_when_no_eligible_epoch(self):
        summary = selection_summary([33, 17], [33, 1], [33, 17], [10, 10], ['v', 'v'])
        class Validator:
            provenance = dict(sha256='unit_test_mock')
            def __init__(self, *args): pass
            def score(self, predictions): return summary
            def verify_policy(self): pass
        with tempfile.TemporaryDirectory() as tmp:
            train, val, output = [Path(tmp)/s for s in ('train', 'val', 'run')]
            collection(train, offset=30)
            collection(val, race='race02', split='val', state_hash='different', offset=60)
            # Only this synthetic integration test bypasses raw emulator evidence.
            with patch('Project2.prediction.src.predictor_evaluation.audit_pairs', return_value=([], [])), \
                 patch('Project2.prediction.src.predictor_training.TurnValidator', Validator), redirect_stdout(io.StringIO()):
                code = main(['--data', str(train), str(val), '--output', str(output), '--epochs', '2',
                             '--evaluate-every', '1', '--width', '1', '--device', 'cpu',
                             '--diagnostic-unreviewed', '--select-by', 'val-turn-agreement', '--output-mode', 'residual'])
            self.assertEqual(code, 0)
            self.assertFalse((output/'best.pt').exists())
            self.assertTrue((output/'candidate.pt').exists())
            self.assertTrue((output/'last.pt').exists())
            metrics = read_json(output/'metrics.json')
            self.assertEqual(metrics['selection_status'], 'no_eligible_checkpoint')
            self.assertFalse(metrics['independent_test_evaluated'])
            self.assertFalse(metrics['data_certified'])
            self.assertEqual(set(metrics['splits']), {'train', 'val'})

    def test_grid_requires_every_seed_and_does_not_pick_lucky_seed(self):
        seeds = [2026, 2027, 2028]
        rows = []
        for trial in trials(seeds):
            rows.append(dict(**trial, checkpoint=trial['name'], selection_status='eligible',
                             validation=dict(balanced_turn_agreement=.5, missed_turn_rate=.4, road_mae_255=10)))
        rows[-1]['validation']['balanced_turn_agreement'] = 1.0
        rows[-2]['selection_status'] = 'no_eligible_checkpoint'
        result = summarize(rows, seeds)
        self.assertEqual(result['winner']['output_mode'], 'direct')
        self.assertEqual(result['winner']['gradient_weight'], 0)
        self.assertEqual(len(result['winner']['checkpoints']), 3)
        with self.assertRaisesRegex(ValueError, 'Incomplete/duplicate'):
            summarize(rows[:-1], seeds)
        for row in rows: row['selection_status'] = 'no_eligible_checkpoint'
        self.assertIsNone(summarize(rows, seeds)['winner'])

    def test_turn_selection_chooses_better_turns_despite_worse_mae(self):
        from Project2.prediction.src import predictor_training
        real_evaluate = predictor_training.evaluate
        summaries = [selection_summary([33, 17], pred, [1, 1], [5, 5], ['v', 'v'])
                     for pred in ([33, 1], [33, 17])]
        class Validator:
            provenance = dict(sha256='unit_test_mock')
            def __init__(self, *args): self.calls = 0
            def score(self, predictions):
                self.calls += 1
                return summaries[min(self.calls - 1, 1)]
            def verify_policy(self): pass
        calls = 0
        def evaluate_with_increasing_mae(*args):
            nonlocal calls
            calls += 1
            metrics, per_sample, predictions = real_evaluate(*args)
            metrics['predictor']['mae_255'] = float(calls * 10)
            return metrics, per_sample, predictions
        with tempfile.TemporaryDirectory() as tmp:
            train, val, output = [Path(tmp)/s for s in ('train', 'val', 'run')]
            collection(train, offset=20)
            collection(val, race='race02', split='val', state_hash='different', offset=60)
            with patch('Project2.prediction.src.predictor_evaluation.audit_pairs', return_value=([], [])), \
                 patch.object(predictor_training, 'TurnValidator', Validator), \
                 patch.object(predictor_training, 'evaluate', evaluate_with_increasing_mae), redirect_stdout(io.StringIO()):
                main(['--data', str(train), str(val), '--output', str(output), '--epochs', '2',
                      '--evaluate-every', '1', '--width', '1', '--device', 'cpu',
                      '--diagnostic-unreviewed', '--select-by', 'val-turn-agreement'])
            metrics = read_json(output/'metrics.json')
            self.assertEqual(metrics['selection_status'], 'eligible')
            self.assertEqual(metrics['best_epoch'], 2)
            self.assertEqual(metrics['best_turn_selection']['balanced_turn_agreement'], 1.)


if __name__ == '__main__':
    unittest.main()
