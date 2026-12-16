"""Pure-vision ego-motion between two RGB frames using the fixed ground-plane geometry in bev.py.

Between frames the visible ground undergoes a rigid motion of the kart frame:
(d_lat, d_fwd) SU and d_yaw radians (positive = turned right). For a candidate
motion every ground pixel of frame A is mapped to where that static ground
point appears in frame B, and the colours are compared. The motion with the
smallest trimmed colour difference wins. Sprites (other karts, items), HUD and
the player's kart do not follow the ground; the HUD/kart areas are masked and
the trimmed loss tolerates the rest.

No emulator memory is used, so this works on any video of the game. Telemetry
speed (SU/frame) and savestate camera poses only validate it offline.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage, optimize

from . import bev
from .boundary_supervision import gameplay_mask

SETTINGS = dict(version='bev_photometric_vo_v4', stride=2, blur_sigma=1.0, trim=0.8,
                fwd_step=20.0, yaw_step_deg=0.25, yaw_span_deg=6.0, max_speed_su=1100.0)


def ground_mask():
    mask = gameplay_mask().copy()
    mask[105:150, 102:139] = False          # player kart sprite
    ys = np.arange(mask.shape[0])[:, None]
    return mask & (ys > bev.HORIZON_Y + 2)


class MotionEstimator:
    """Photometric ground-plane registration with a joint (forward, yaw) search.

    With `prior` (the previous step's motion, scaled to this gap) only a small window
    around it is searched, which is how a live video tracker would run; without a
    prior, or when the tracked cost is poor, a global grid is used.
    """

    def __init__(self, stride=SETTINGS['stride'], blur_sigma=SETTINGS['blur_sigma'], trim=SETTINGS['trim']):
        self.mask = ground_mask()
        self.blur, self.trim = blur_sigma, trim
        self.fine = self._pixels(stride)
        self.coarse = self._pixels(stride * 2)

    def _pixels(self, stride):
        ys, xs = np.mgrid[0:160:stride, 0:240:stride]
        keep = self.mask[ys, xs]
        xs, ys = xs[keep].astype(float), ys[keep].astype(float)
        lat, fwd = bev.screen_to_ground(xs, ys)
        return dict(xs=xs, ys=ys, lat=lat, fwd=fwd)

    def prepare(self, rgb):
        image = np.asarray(rgb, dtype=float)
        if self.blur:
            image = ndimage.gaussian_filter(image, (self.blur, self.blur, 0))
        return image

    def cost(self, motion, a, b, dy=0.0, pixels=None):
        px = self.fine if pixels is None else pixels
        lat2, fwd2 = bev.warp_points(px['lat'], px['fwd'], *motion)
        x2, y2 = bev.ground_to_screen(lat2, fwd2)
        y2 = y2 + dy      # whole-screen vertical jitter (bumps on grass shift the picture by 1 px)
        ok = np.isfinite(x2) & (x2 >= 0) & (x2 <= 239) & (y2 >= 0) & (y2 <= 159)
        idx = np.flatnonzero(ok)
        if len(idx):
            idx = idx[self.mask[np.rint(y2[idx]).astype(int), np.rint(x2[idx]).astype(int)]]
        if len(idx) < (300 if pixels is None else 80):
            return 1e3
        coords = [y2[idx], x2[idx]]
        sampled = np.stack([ndimage.map_coordinates(b[..., c], coords, order=1) for c in range(3)], 1)
        ref = a[px['ys'][idx].astype(int), px['xs'][idx].astype(int)]
        err = np.abs(sampled - ref).mean(1)
        k = max(1, int(self.trim * len(err)))
        return float(np.partition(err, k - 1)[:k].mean())

    def _grid(self, a, b, fwds, yaws):
        best = (np.inf, 0.0, 0.0)
        for f in fwds:
            for y in yaws:
                c = self.cost((0.0, f, y), a, b, 0.0, self.coarse)
                if c < best[0]:
                    best = (c, f, y)
        return best

    def estimate(self, rgb_a, rgb_b, gap, fwd_range=None, prior=None, y_shifts=(0.0, -1.0, 1.0),
                 retrack_cost=None):
        """Motion of the kart from frame A to frame B (gap frames later).

        Returns dict d_lat, d_fwd (SU), d_yaw (rad, + = right), dy (px), cost, mode ('tracked'/'global').
        """
        a, b = self.prepare(rgb_a), self.prepare(rgb_b)
        mode = 'global'
        if prior is not None:
            fwds = np.arange(prior['d_fwd'] - 300, prior['d_fwd'] + 301, 25.0)
            yaws = prior['d_yaw'] + np.radians(np.arange(-1.5, 1.51, 0.25))
            c, f0, y0 = self._grid(a, b, fwds, yaws)
            mode = 'tracked'
            if retrack_cost is not None and c > retrack_cost:
                prior = None
        if prior is None:
            lo, hi = fwd_range if fwd_range else (-200.0, SETTINGS['max_speed_su'] * gap)
            fwds = np.arange(lo, hi + 1e-9, 40.0)
            yaws = np.radians(np.arange(-SETTINGS['yaw_span_deg'], SETTINGS['yaw_span_deg'] + 1e-9, 0.5))
            c, f0, y0 = self._grid(a, b, fwds, yaws)
            mode = 'global'
        step, ystep = SETTINGS['fwd_step'], math.radians(SETTINGS['yaw_step_deg'])
        best = None
        x0 = np.array([0.0, f0 / step, y0 / ystep])
        # Explicit initial simplex: scipy's default step for a zero component is 0.00025, which
        # left lateral motion stuck at 0 (yaw then absorbed sideways slip). Steps: 100 SU lateral,
        # 60 SU forward, 0.5 deg yaw.
        simplex = np.array([x0, x0 + [5, 0, 0], x0 + [0, 3, 0], x0 + [0, 0, 2]])
        for dy in y_shifts:
            result = optimize.minimize(lambda m: self.cost((m[0] * step, m[1] * step, m[2] * ystep), a, b, dy),
                                       x0=x0, method='Nelder-Mead',
                                       options=dict(xatol=0.02, fatol=1e-3, maxiter=300, initial_simplex=simplex))
            if best is None or result.fun < best[0]:
                best = (float(result.fun), result.x, dy)
        cost, x, dy = best
        return dict(d_lat=float(x[0] * step), d_fwd=float(x[1] * step), d_yaw=float(x[2] * ystep), dy=float(dy),
                    cost=cost, mode=mode, cost_static=self.cost((0.0, 0.0, 0.0), a, b))


def ground_update_parity(images_by_frame, mask=None):
    """The Mode 7 ground is redrawn at 30 Hz: return the parity of frames that show a new ground image.

    images_by_frame: dict frame -> RGB array for a run of consecutive frames.
    """
    mask = ground_mask() if mask is None else mask
    diffs = {0: [], 1: []}
    frames = sorted(images_by_frame)
    for f in frames[1:]:
        if f - 1 in images_by_frame:
            diffs[f % 2].append(np.abs(images_by_frame[f].astype(int) - images_by_frame[f - 1])[mask].mean())
    return max((0, 1), key=lambda p: np.median(diffs[p]) if diffs[p] else -1)
