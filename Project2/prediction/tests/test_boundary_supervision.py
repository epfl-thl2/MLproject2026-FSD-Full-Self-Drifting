import unittest
import numpy as np
import torch
from Project2.prediction.src.boundary_supervision import (
    gameplay_mask, boundary_candidates, gradient_position_terms, supervised_image_loss)


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def test_shift_cost_and_missing_edge_not_zero(self):
        target = torch.zeros(1,1,160,240)
        target[:,:,:,100:] = 1
        points = torch.zeros_like(target, dtype=torch.bool)
        points[:,:,90,99] = True
        distances = []
        for offset in (0,1,3):
            pred = torch.zeros_like(target, requires_grad=True)
            with torch.no_grad(): pred[:,:,:,100+offset:] = 1
            position, strength, count = gradient_position_terms(pred, target, points)
            distances.append(position.item())
            self.assertEqual(count.item(), 1)
            self.assertTrue(torch.isfinite(torch.autograd.grad(position.sum()+strength.sum(), pred)[0]).all())
        self.assertEqual(distances[0], 0)
        self.assertGreater(distances[1], .9)
        self.assertGreater(distances[2], distances[1])
        flat = torch.zeros_like(target)
        _, strength, _ = gradient_position_terms(flat, target, points)
        self.assertEqual(strength.item(), 1)

    def test_hud_has_no_pixel_gradient_and_empty_candidates_are_safe(self):
        target = torch.zeros(1,1,160,240)
        pred = torch.ones_like(target, requires_grad=True)
        points = torch.zeros_like(target, dtype=torch.bool)
        loss = supervised_image_loss(pred,target,points,area='gameplay',boundary_weight=.1)
        self.assertEqual(loss.item(), 1.)
        grad = torch.autograd.grad(loss,pred)[0]
        valid = torch.from_numpy(gameplay_mask())
        self.assertTrue((grad[0,0][~valid] == 0).all())
        self.assertTrue((grad[0,0][valid] > 0).all())

    def test_road_grass_candidates_exclude_cutout_edges(self):
        rgb = np.full((160,240,3), [165,165,181], dtype=np.uint8)
        rgb[:,100:] = [50,200,20]
        points = boundary_candidates(rgb)
        self.assertTrue(points[90,99])
        self.assertFalse(points[:80].any())
        self.assertFalse(points[:,175:].any())
        uniform = np.full_like(rgb,[165,165,181])
        self.assertFalse(boundary_candidates(uniform).any())


if __name__ == '__main__': unittest.main()
