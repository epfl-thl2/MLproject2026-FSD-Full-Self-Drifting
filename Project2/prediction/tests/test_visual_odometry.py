import math
import unittest

import numpy as np

from Project2.prediction.src import bev
from Project2.prediction.src.visual_odometry import MotionEstimator, ground_update_parity


def texture(lat, fwd):
    """Non-periodic ground texture with structure in both directions (avoids aperture/aliasing)."""
    v = (np.sin(lat / 310.0) + np.sin(fwd / 470.0 + 0.7) + np.sin((lat + fwd) / 830.0)
         + 0.6 * np.sin((lat - 0.6 * fwd) / 190.0))
    return np.clip(128 + 40 * v, 0, 255)


def render(motion=(0.0, 0.0, 0.0)):
    """Synthetic Mode 7 frame: the camera moved by `motion` relative to the texture frame."""
    d_lat, d_fwd, d_yaw = motion
    ys, xs = np.mgrid[0:160, 0:240]
    lat_b, fwd_b = bev.screen_to_ground(xs.astype(float), ys.astype(float))
    c, s = math.cos(d_yaw), math.sin(d_yaw)
    lat_a = lat_b * c + fwd_b * s + d_lat          # inverse of bev.warp_points
    fwd_a = -lat_b * s + fwd_b * c + d_fwd
    g = np.where(np.isfinite(lat_a), texture(np.nan_to_num(lat_a), np.nan_to_num(fwd_a)), 200.0)
    return np.repeat(g[..., None], 3, axis=2).astype(np.uint8)


class VisualOdometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.estimator = MotionEstimator()
        cls.base = render()

    def test_recovers_forward_motion(self):
        m = self.estimator.estimate(self.base, render((0.0, 1600.0, 0.0)), 2, fwd_range=(-100, 2200), y_shifts=(0.0,))
        self.assertAlmostEqual(m['d_fwd'], 1600.0, delta=80)
        self.assertLess(abs(math.degrees(m['d_yaw'])), 0.3)

    def test_recovers_turn_and_lateral_motion(self):
        truth = (150.0, 1500.0, math.radians(2.5))
        m = self.estimator.estimate(self.base, render(truth), 2, fwd_range=(-100, 2200), y_shifts=(0.0,))
        self.assertAlmostEqual(math.degrees(m['d_yaw']), 2.5, delta=0.3)
        self.assertAlmostEqual(m['d_fwd'], 1500.0, delta=100)

    def test_tracking_prior_matches_global(self):
        truth = (0.0, 1550.0, math.radians(-1.5))
        frame = render(truth)
        prior = dict(d_fwd=1450.0, d_yaw=math.radians(-1.0))
        m = self.estimator.estimate(self.base, frame, 2, prior=prior, y_shifts=(0.0,))
        self.assertEqual(m['mode'], 'tracked')
        self.assertAlmostEqual(m['d_fwd'], 1550.0, delta=80)
        self.assertAlmostEqual(math.degrees(m['d_yaw']), -1.5, delta=0.3)

    def test_ground_update_parity(self):
        frames, image = {}, self.base
        for f in range(10, 30):
            if f % 2 == 1:   # ground redrawn on odd frames
                image = render((0.0, 800.0 * (f - 9), 0.0))
            frames[f] = image
        self.assertEqual(ground_update_parity(frames), 1)


if __name__ == '__main__':
    unittest.main()
