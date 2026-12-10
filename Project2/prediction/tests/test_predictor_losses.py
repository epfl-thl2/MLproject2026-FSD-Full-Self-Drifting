"""Check loss scaling and which pixels receive extra supervision."""
import unittest
import torch
from Project2.prediction.src.predictor_losses import ROAD_ROI, prediction_loss


class LossTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def test_default_preserves_original_loss_and_gradients(self):
        a = torch.rand(2, 1, 160, 240, requires_grad=True)
        b = torch.rand_like(a)
        original = torch.nn.functional.l1_loss(a, b)
        new = prediction_loss(a, b)
        self.assertTrue(torch.equal(original, new))
        self.assertTrue(torch.equal(torch.autograd.grad(original, a)[0], torch.autograd.grad(new, a)[0]))

    def test_normalized_weight_and_exact_gradient_ratio(self):
        a = torch.ones(1, 1, 160, 240, requires_grad=True)
        b = torch.zeros_like(a)
        loss = prediction_loss(a, b, road_weight=4)
        self.assertEqual(loss.item(), 1.)
        gradient = torch.autograd.grad(loss, a)[0]
        self.assertAlmostEqual((gradient[0, 0, 80, 80] / gradient[0, 0, 0, 0]).item(), 4.)

    def test_gradient_loss_detects_missing_edges_without_policy(self):
        target = torch.zeros(1, 1, 160, 240)
        target[:, :, :, 100:] = 1
        blurred = torch.full_like(target, .5, requires_grad=True)
        loss = prediction_loss(blurred, target, gradient_weight=1)
        self.assertGreater(loss.item(), prediction_loss(blurred, target).item())
        self.assertEqual(prediction_loss(target, target, 4, 1).item(), 0.)
        self.assertTrue(torch.isfinite(torch.autograd.grad(loss, blurred)[0]).all())
        # Extra gradient term is confined to road ROI; uniform errors have no edge penalty.
        uniform = torch.ones_like(target)
        self.assertEqual(prediction_loss(uniform, torch.zeros_like(target), 1, 1).item(), 1.)

    def test_invalid_weights_rejected(self):
        a = torch.zeros(1, 1, 160, 240)
        for road, grad in ((0, 0), (1, -1), (float('nan'), 0), (1, float('inf'))):
            with self.assertRaises(ValueError): prediction_loss(a, a, road, grad)


if __name__ == '__main__':
    unittest.main()
