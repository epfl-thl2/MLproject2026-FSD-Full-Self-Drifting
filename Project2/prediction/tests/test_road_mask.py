"""Color supervision provenance and per-sample loss weighting contracts."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
from PIL import Image
import torch
from Project2.prediction.src.road_mask import color_road_mask
from Project2.prediction.src.predictor_losses import prediction_loss
from Project2.prediction.src.predictor_training import load_pairs
from Project2.prediction.tests.test_frame_predictor import collection


class RoadMaskTests(unittest.TestCase):
    def test_color_and_screen_exclusions_without_filling_occluders(self):
        rgb = np.full((160, 240, 3), [165, 165, 181], dtype=np.uint8)
        rgb[90, 90] = [60, 240, 30]  # Grass is not road.
        rgb[91, 90] = [255, 80, 90]  # Vehicle stays unselected.
        mask = color_road_mask(rgb)
        self.assertTrue(mask[90, 91])
        for y, x in [(90, 90), (91, 90), (20, 100), (130, 200), (130, 10)]:
            self.assertFalse(mask[y, x])
        with self.assertRaises(ValueError): color_road_mask(rgb[:, :, 0])

    def test_moving_masks_normalize_each_image_and_focus_gradient(self):
        pred = torch.ones(2, 1, 160, 240, requires_grad=True)
        target = torch.zeros_like(pred)
        mask = torch.zeros_like(pred, dtype=torch.bool)
        mask[0, 0, 80, 80] = True
        mask[1, 0, 90:100, 190:200] = True  # Outside old rectangle.
        loss = prediction_loss(pred, target, 4, road_mask=mask)
        self.assertEqual(loss.item(), 1.)
        grad = torch.autograd.grad(loss, pred)[0]
        for n, y, x in [(0, 80, 80), (1, 95, 195)]:
            self.assertAlmostEqual((grad[n, 0, y, x] / grad[n, 0, 0, 0]).item(), 4.)
        empty = torch.zeros_like(mask)
        self.assertEqual(prediction_loss(pred, target, 4, 1, road_mask=empty).item(), 1.)
        self.assertEqual(prediction_loss(target, target, 4, 1, road_mask=mask).item(), 0.)
        with self.assertRaises(ValueError): prediction_loss(pred, target, road_mask=mask.float())

    def test_loader_uses_verified_future_rgb_and_keeps_default_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'data'
            collection(root)
            # Old fixtures have no RGB at all; original loading must still work.
            self.assertEqual(len(load_pairs([root], fit_only=True)[0]), 1)
            folder = root / 'raw/anchor1'
            folder.mkdir(parents=True)
            target = folder / 'mask_1_target.png'
            Image.fromarray(np.full((160, 240, 3), 120, np.uint8)).save(target)
            # Deliberately different current PNG must not define supervision.
            Image.fromarray(np.zeros((160, 240, 3), np.uint8)).save(folder / 'mask_1_start.png')
            rows, provenance = load_pairs([root], fit_only=True, road_region='color')
            self.assertTrue(rows[0]['road_mask'][90, 90])
            self.assertEqual(len(rows), 1)  # Diagnostic repeat still excluded.
            self.assertIn('target_rgb_sha256', provenance['collections'][0]['samples'][0])
            Image.fromarray(np.full((160, 240, 3), 121, np.uint8)).save(target)
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                load_pairs([root], fit_only=True, road_region='color')
            Image.fromarray(np.full((160, 240), 120, np.uint8)).save(target)
            with self.assertRaisesRegex(ValueError, 'original RGB'):
                load_pairs([root], fit_only=True, road_region='color')


if __name__ == '__main__':
    unittest.main()
