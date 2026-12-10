import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

from Project2.prediction.src import image_quality as iq
from Project2.prediction.src.curb_labels import (COORDINATE, FORMAT, labeler_html, load_labels,
                                                propose_curb_points, target_digest)
from Project2.prediction.src.predictor_training import enable_determinism


def textured_scene(seed=0):
    """Flat 'road' band in the middle, textured 'grass' outside, as in the gray frames."""
    rng = np.random.default_rng(seed)
    image = np.full((160, 240), 166, dtype=np.uint8)
    grass = rng.integers(130, 200, size=(160, 240)).astype(np.uint8)
    image[:, :60] = grass[:, :60]
    image[:, 180:] = grass[:, 180:]
    return image


class SigmaInversionTests(unittest.TestCase):
    def test_decreasing_curve_interpolation_and_caps(self):
        grid = (0.0, 1.0, 2.0)
        curve = [10.0, 6.0, 2.0]
        self.assertEqual(iq.interpolate_sigma(12, curve, grid), 0.0)
        self.assertEqual(iq.interpolate_sigma(1, curve, grid), 2.0)
        self.assertAlmostEqual(iq.interpolate_sigma(8, curve, grid), 0.5)
        self.assertAlmostEqual(iq.interpolate_sigma(4, curve, grid), 1.5)

    def test_increasing_curve_via_negation(self):
        grid, curve = (0.0, 1.0, 2.0), np.array([0.0, 1.0, 1.5])
        self.assertAlmostEqual(iq.interpolate_sigma(-1.25, -curve, grid), 1.5)


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.targets = np.stack([textured_scene(0), textured_scene(1)])
        candidates = np.zeros(cls.targets.shape, dtype=bool)
        candidates[:, 90:130, 60] = candidates[:, 90:130, 179] = True
        cls.reference = iq.TargetReference(cls.targets, candidates)

    def test_blur_zero_is_identity_and_uint8(self):
        self.assertTrue(np.array_equal(iq.gaussian_blur(self.targets, 0), self.targets))
        self.assertEqual(iq.gaussian_blur(self.targets, 1).dtype, np.uint8)

    def test_blurred_truth_recovers_its_sigma(self):
        for sigma in (1.0, 2.0):
            _, summary = iq.score_images(self.reference.blurred[sigma], self.reference)
            self.assertAlmostEqual(summary['blur_equivalent_sigma'], sigma, delta=0.05)
            self.assertAlmostEqual(summary['edge_proxy_equivalent_sigma'], sigma, delta=0.05)
        _, perfect = iq.score_images(self.targets, self.reference)
        self.assertEqual(perfect['mae_255'], 0)
        self.assertEqual(perfect['blur_equivalent_sigma'], 0)

    def test_float_predictions_are_rounded_like_uint8(self):
        _, a = iq.score_images(self.targets.astype(np.float32) / 255, self.reference)
        self.assertEqual(a['mae_255'], 0)


class CurbErrorTests(unittest.TestCase):
    def setUp(self):
        self.target = textured_scene(3)
        # White curb lines at both boundaries, as on Peach Circuit; iid noise alone
        # is far more blur-sensitive than real grass texture.
        self.target[:, 57:60] = self.target[:, 180:183] = 235
        self.ids = ['a0']
        self.labels = dict(frames={'a0': dict(verified=True, points=[
            dict(y=100, side='left', x=59.5, status='edge'),
            dict(y=100, side='right', x=179.5, status='edge'),
            dict(y=100, side='right', x=None, status='not_visible')]),
            'a1': dict(verified=False, points=[dict(y=100, side='left', x=10.5, status='edge')])})

    def score(self, image):
        return iq.curb_scanline_errors(image[None], self.labels, self.ids, self.target[None])

    def test_exact_shift_and_blur_preserve_position(self):
        self.assertAlmostEqual(self.score(self.target)['summary']['curb_error_px'], 0, places=3)
        shifted = self.score(np.roll(self.target, 3, axis=1))
        self.assertEqual(shifted['summary']['curb_points'], 2)  # unverified / not_visible ignored
        for point in shifted['points']:
            self.assertAlmostEqual(point['shift_px'], 3, delta=0.2)
        blurred = self.score(iq.gaussian_blur(self.target[None], 0.7)[0])
        self.assertLess(blurred['summary']['curb_found_error_px'], 0.5)

    def test_flat_prediction_is_missing_with_capped_error(self):
        flat = np.full_like(self.target, 166)
        summary = self.score(flat)['summary']
        self.assertEqual(summary['curb_missing_rate'], 1.0)
        self.assertEqual(summary['curb_error_px'], iq.CURB_WINDOW)


class CurbLabelTests(unittest.TestCase):
    def rgb(self):
        rgb = np.zeros((160, 240, 3), dtype=np.uint8)
        rgb[:] = (80, 200, 40)            # grass
        rgb[:, 60:180] = (150, 150, 150)  # drivable band
        return rgb

    def test_proposals_find_grass_boundary_and_respect_hud(self):
        points = {(p['y'], p['side']): p for p in propose_curb_points(self.rgb(), scanlines=(88, 104))}
        self.assertEqual(points[(88, 'left')]['x'], 59.5)
        self.assertEqual(points[(88, 'right')]['x'], 179.5)
        # Right boundary at y=104 lies against the minimap exclusion: not visible.
        self.assertEqual(points[(104, 'right')]['status'], 'not_visible')

    def test_labels_bound_to_exact_target(self):
        gray = textured_scene(4)
        rows = [dict(anchor_id='a0', y=gray)]
        frame = dict(verified=True, target_sha256=target_digest(gray),
                     points=[dict(y=88, side='left', x=59.5, status='edge')])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'labels.json'
            path.write_text(json.dumps(dict(format=FORMAT, coordinate=COORDINATE, frames={'a0': frame})))
            self.assertIn('a0', load_labels(path, rows)['frames'])
            frame['target_sha256'] = '0' * 64
            path.write_text(json.dumps(dict(format=FORMAT, coordinate=COORDINATE, frames={'a0': frame})))
            with self.assertRaises(ValueError):
                load_labels(path, rows)

    def test_labeler_page_embeds_data(self):
        page = labeler_html([dict(anchor_id='a0', rgb=self.rgb(), gray=textured_scene(5))], dict(note='test'))
        self.assertNotIn('/*DATA*/null', page)
        self.assertIn('"anchor_id": "a0"', page)


class DeterminismTests(unittest.TestCase):
    def tearDown(self):
        torch.use_deterministic_algorithms(False)

    def test_enable_determinism_sets_strict_mode(self):
        flags = enable_determinism()
        self.assertTrue(torch.are_deterministic_algorithms_enabled())
        self.assertTrue(flags['use_deterministic_algorithms'])
        self.assertTrue(torch.backends.cudnn.deterministic)


if __name__ == '__main__':
    unittest.main()


class UpsampleTests(unittest.TestCase):
    def test_matmul_bilinear_matches_interpolate_and_gradients(self):
        from torch.nn import functional as F
        from Project2.prediction.src.frame_predictor import bilinear_resize
        x = torch.randn(2, 3, 20, 30, dtype=torch.float64, requires_grad=True)
        for size in ((40, 60), (160, 240), (27, 45)):
            ref = F.interpolate(x, size=size, mode='bilinear', align_corners=False)
            new = bilinear_resize(x, size)
            self.assertLess((ref - new).abs().max().item(), 1e-12)
            g = torch.randn_like(ref)
            a, = torch.autograd.grad(ref, x, g)
            b, = torch.autograd.grad(new, x, g)
            self.assertLess((a - b).abs().max().item(), 1e-12)

    def test_matrix_cached_in_inference_mode_still_trains(self):
        from Project2.prediction.src import frame_predictor as fp
        fp._INTERPOLATION.clear()
        x = torch.randn(1, 2, 10, 15)
        with torch.inference_mode():
            fp.bilinear_resize(x, (20, 30))
        y = x.clone().requires_grad_(True)
        fp.bilinear_resize(y, (20, 30)).sum().backward()
        self.assertTrue(torch.isfinite(y.grad).all())
