"""Evaluation failure modes: class mapping, denominators and held-out leakage."""
import unittest

import numpy as np
import torch

from Project2.SupervisedLearning.src import model
from Project2.prediction.src.predictor_evaluation import policy_metrics, check_holdout
from Project2.prediction.src.predictor_training import ssim_per_image


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def test_driver_preprocessing_matches_original(self):
        torch.manual_seed(5)
        policy = model.BehaviorCloningCNN(n_classes=3, features_dim=16).eval()
        frames = np.random.default_rng(5).integers(0, 256, (2, 160, 240), dtype=np.uint8)
        with torch.inference_mode():
            old = policy(torch.from_numpy(frames).float().div(255).unsqueeze(1))
        self.assertTrue(torch.equal(old, model.logits_on_frames(policy, frames)))
        self.assertTrue(torch.allclose(old[:1], model.logits_on_frames(policy, frames[0]), atol=1e-7))
        with self.assertRaises(ValueError):
            model.logits_on_frames(policy, frames.astype(np.float32) / 255)

    def test_confusion_order_and_subgroup_denominators(self):
        result = policy_metrics([1, 33, 33, 17], [1, 1, 17, 17])
        self.assertEqual(result['confusion'], [[1, 0, 0], [1, 0, 1], [0, 0, 1]])
        self.assertEqual(result['by_target_action']['A+Right'], dict(n=1, correct=1, agreement=1.))
        self.assertEqual(result['by_target_action']['A+Left']['n'], 2)
        self.assertEqual(result['agreement'], .5)
        self.assertEqual(result['missed_turns'], 1)
        self.assertEqual(result['opposite_turns'], 1)

    def test_absent_subsets_are_not_zero(self):
        self.assertIsNone(policy_metrics([1], [1])['by_target_action']['A+Left']['agreement'])
        self.assertIsNone(policy_metrics([], [])['agreement'])
        with self.assertRaises(ValueError):
            policy_metrics([1], [2])

    def test_holdout_rejects_renamed_source_and_image(self):
        row = dict(parent_race_id='newrace', state_sha256='newstate', input_sha256='newimage')
        known = ({'trainrace'}, {'trainstate'}, {'trainimage'})
        check_holdout([row], known)
        for key, value in [('parent_race_id', 'trainrace'), ('state_sha256', 'trainstate'), ('input_sha256', 'trainimage')]:
            with self.assertRaisesRegex(ValueError, 'leakage'):
                check_holdout([{**row, key: value}], known)

    def test_ssim_data_range_scale_invariance(self):
        torch.manual_seed(4)
        a, b = torch.rand(2, 1, 30, 40), torch.rand(2, 1, 30, 40)
        self.assertTrue(torch.allclose(ssim_per_image(a, b), ssim_per_image(a * 255, b * 255, 255), atol=2e-6))


if __name__ == '__main__':
    unittest.main()
