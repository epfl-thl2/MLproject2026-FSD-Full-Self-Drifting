import math
import unittest

import numpy as np

from Project2.prediction.src import bev


def game_projection(world_xy, pos, heading_angle, y_offset=0):
    """The game's own projection (mksc_margin_objects.cpp), float version, for an arbitrary camera pose."""
    f = np.array([math.cos(heading_angle), math.sin(heading_angle)])
    r = np.array([-f[1], f[0]])                    # right = heading rotated as in the savestates
    R = np.zeros((3, 3))
    R[:2, 0] = r
    R[:2, 1], R[2, 1] = -bev.SIN_P * f, -bev.COS_P
    R[:2, 2], R[2, 2] = -bev.COS_P * f, bev.SIN_P
    d = np.column_stack([world_xy - pos, np.full(len(world_xy), bev.HEIGHT)])
    v = d @ R
    den = bev.LENS - v[:, 2]
    return bev.CX + bev.FOCAL * v[:, 0] / den, bev.CY + bev.FOCAL * v[:, 1] / den + y_offset, f, r


class BevTests(unittest.TestCase):
    def test_matches_game_projection_for_any_pose(self):
        rng = np.random.default_rng(0)
        for heading in (0.3, 2.0, -1.2):
            pos = rng.uniform(-5e7, 5e7, 2)
            f = np.array([math.cos(heading), math.sin(heading)])
            r = np.array([-f[1], f[0]])
            lat = rng.uniform(-8000, 8000, 50)
            fwd = rng.uniform(0, 30000, 50)
            world = pos + (lat[:, None] * r + (fwd[:, None] * bev.WORLD_PER_SU + bev.KART_T_WORLD) / bev.WORLD_PER_SU * f) * bev.WORLD_PER_SU
            gx, gy, _, _ = game_projection(world, pos, heading)
            x, y = bev.ground_to_screen(lat, fwd)
            np.testing.assert_allclose(x, gx, atol=1e-6)
            np.testing.assert_allclose(y, gy, atol=1e-6)

    def test_round_trip_and_origin(self):
        ys, xs = np.mgrid[70:160, 0:240]
        lat, fwd = bev.screen_to_ground(xs, ys)
        x, y = bev.ground_to_screen(lat, fwd)
        np.testing.assert_allclose(x, xs, atol=1e-6)
        np.testing.assert_allclose(y, ys, atol=1e-6)
        lat0, fwd0 = bev.screen_to_ground(bev.CX, bev.KART_BASE_Y)
        self.assertAlmostEqual(float(lat0), 0.0, places=9)
        self.assertAlmostEqual(float(fwd0), 0.0, places=6)

    def test_horizon_and_monotonic_depth(self):
        self.assertAlmostEqual(bev.HORIZON_Y, 64.06, places=1)
        _, far_y = bev.ground_to_screen(0.0, 1e9)
        self.assertAlmostEqual(float(far_y), bev.HORIZON_Y, places=2)
        _, fwd = bev.screen_to_ground(np.full(5, 120.0), np.array([150.0, 130.0, 110.0, 90.0, 70.0]))
        self.assertTrue(np.all(np.diff(fwd) > 0))           # higher rows are farther
        self.assertTrue(np.isnan(bev.screen_to_ground(120.0, 60.0)[1]))

    def test_straight_road_edges_are_parallel_in_bev(self):
        # Two ground lines lat = +-3000 project to converging screen lines, then back to constant lat.
        fwd = np.linspace(0, 40000, 20)
        for side in (-3000.0, 3000.0):
            x, y = bev.ground_to_screen(np.full_like(fwd, side), fwd)
            lat, _ = bev.screen_to_ground(x, y)
            np.testing.assert_allclose(lat, side, atol=1e-6)
            self.assertGreater(abs(x[0] - bev.CX), abs(x[-1] - bev.CX))  # converge toward the vanishing point

    def test_warp_points(self):
        lat, fwd = np.array([100.0, -50.0]), np.array([2000.0, 500.0])
        same = bev.warp_points(lat, fwd, 0, 0, 0)
        np.testing.assert_allclose(same, (lat, fwd))
        _, ahead = bev.warp_points(lat, fwd, 0, 800, 0)
        np.testing.assert_allclose(ahead, fwd - 800)
        rl, _ = bev.warp_points(np.array([0.0]), np.array([1000.0]), 0, 0, math.radians(10))
        self.assertLess(rl[0], 0)   # after turning right, a point dead ahead appears to the left

    def test_bev_image_shape_and_mask(self):
        rgb = np.zeros((160, 240, 3), dtype=np.uint8)
        rgb[:, 120:] = 200
        image, mask, lats, fwds = bev.bev_image(rgb, lat_range=(-2000, 2000), fwd_range=(0, 10000), cell=200)
        self.assertEqual(image.shape, (len(fwds), len(lats), 3))
        self.assertTrue(mask.any())
        right = image[mask & (lats[None, :] > 100)]
        self.assertTrue((right == 200).all())


if __name__ == '__main__':
    unittest.main()
