"""Causal curve regularization in the existing kart-relative ground frame.

This refines supported tracker points; it cannot create evidence, extend their
lifetimes, or fill an unsupported road segment. History is transformed before
comparison. Penalizing third differences preserves quadratic bends instead of
penalizing all curvature toward a straight line.
"""
import numpy as np
from . import bev


def supported_interpolation(f, x, query, max_gap):
    """Do not sort a folded curve into a fictitious single-valued road."""
    result = np.full(np.shape(query), np.nan)
    if len(f) < 2:
        return result
    f, x, query = np.asarray(f), np.asarray(x), np.asarray(query)
    ambiguous = np.zeros(query.shape, dtype=bool)
    cuts = np.flatnonzero((np.diff(f) <= 0) | (np.diff(f) > max_gap)) + 1
    for ids in np.split(np.arange(len(f)), cuts):
        if len(ids) < 2:
            continue
        inside = (query >= f[ids[0]]) & (query <= f[ids[-1]])
        candidate = np.interp(query, f[ids], x[ids])
        # A fold with overlapping branches is ambiguous: withdraw that depth.
        conflict = inside & (np.isfinite(result) | ambiguous)
        ambiguous |= conflict
        result[inside & ~ambiguous] = candidate[inside & ~ambiguous]
        result[conflict] = np.inf
    result[~np.isfinite(result)] = np.nan
    return result


def third_difference(f, step):
    """Nonuniform divided differences, equal to [ -1, 3, -3, 1 ] on a grid."""
    q = np.asarray(f) / step
    matrix = np.eye(len(q))
    for order in range(1, 4):
        matrix = order * np.diff(matrix, axis=0) / (q[order:] - q[:-order])[:, None]
    return matrix


def regularize(f, x, weights, prior, prior_weights, *, step, strength, scale):
    """Small robust least-squares fit; outputs positions, not confidence labels."""
    x = np.asarray(x) / scale
    prior = np.nan_to_num(prior) / scale
    d = third_difference(f, step) if len(f) >= 4 else np.zeros((0, len(f)))
    penalty = strength * d.T @ d
    fitted = x.copy()
    for _ in range(5):
        # Huber influence stops one corrupt centre from pulling the whole curve.
        robust = np.minimum(1., .12 / np.maximum(np.abs(fitted - x), 1e-9))
        w = weights * robust
        fitted = np.linalg.solve(np.diag(w + prior_weights + 1e-8) + penalty,
                                 w * x + prior_weights * prior)
    return fitted * scale


class TemporalRoadCurve:
    def __init__(self, step=1500., strength=8., temporal_weight=.6, max_age_frames=24):
        self.step = step
        self.strength = strength
        self.temporal_weight = temporal_weight
        self.max_age_frames = max_age_frames
        self.previous = []

    def reset(self):
        self.previous = []

    def update(self, rows, motion, half_width, gap=4, reinitialized=False):
        if not motion.get('valid') or reinitialized:
            self.reset()
        rows = [dict(r) for r in rows]
        rows.sort(key=lambda r: r['ground_fwd'])
        metadata = dict(enabled=True, temporal_points=0, segments=0,
                        coherent_release=False, max_correction_su=0.)
        if not rows:
            self.reset()
            return rows, metadata
        f = np.array([r['ground_fwd'] for r in rows])
        x = np.array([r['ground_lat'] for r in rows])
        age = np.array([r['age_frames'] for r in rows])
        sigma = np.array([r['sigma_su'] for r in rows])
        confidence = np.array([r['confidence'] for r in rows])
        weights = np.maximum(.04, confidence / (1 + (sigma / 1500.) ** 2))
        prior = np.full(x.shape, np.nan)
        prior_age = np.full(x.shape, np.nan)
        max_gap = self.step * 3.1
        if self.previous:
            old_x = np.array([r['ground_lat'] for r in self.previous])
            old_f = np.array([r['ground_fwd'] for r in self.previous])
            old_age = np.array([r['age_frames'] for r in self.previous]) + gap
            px, pf = bev.warp_points(old_x, old_f, motion['d_lat'], motion['d_fwd'], motion['d_yaw'])
            prior = supported_interpolation(pf, px, f, max_gap)
            prior_age = supported_interpolation(pf, old_age, f, max_gap)
        valid = np.isfinite(prior) & (prior_age <= self.max_age_frames)
        delta = x - prior
        # A consistent, reliable new corridor can correct a biased motion prior.
        reliable = valid & (age == 0) & np.array([r['visibility'] == 'both' for r in rows])
        release = False
        if reliable.sum() >= 3:
            shift = float(np.median(delta[reliable]))
            spread = float(np.median(np.abs(delta[reliable] - shift)))
            release = abs(shift) > .12 * half_width and spread < .35 * abs(shift)
        metadata['coherent_release'] = bool(release)
        pw = np.zeros(x.shape)
        if not release:
            # Do not force a grossly inconsistent history into the new road.
            valid &= np.abs(delta) < .6 * half_width + 2 * sigma
            pw[valid] = (self.temporal_weight * np.maximum(.05, 1 - prior_age[valid] / (self.max_age_frames + 4))
                         * np.minimum(1., .20 * half_width / np.maximum(np.abs(delta[valid]), 1.)))
        metadata['temporal_points'] = int(np.count_nonzero(pw))
        fitted = x.copy()
        cuts = np.flatnonzero(np.diff(f) > max_gap) + 1
        segments = np.split(np.arange(len(rows)), cuts)
        for segment, ids in enumerate(segments):
            fitted[ids] = regularize(f[ids], x[ids], weights[ids], prior[ids], pw[ids],
                                    step=self.step, strength=self.strength, scale=half_width)
            # Width ribbon is illustrative, offset along the curve normal.
            slope = np.gradient(fitted[ids], f[ids]) if len(ids) > 1 else np.zeros(1)
            for i, tangent in zip(ids, slope):
                row = rows[i]
                row['unsmoothed_ground_lat'] = float(x[i])
                row['ground_lat'] = float(fitted[i])
                row['centre'] = float(bev.ground_to_screen(fitted[i], f[i])[0])
                row['curve_segment'] = segment
                normal = half_width / np.sqrt(1 + tangent * tangent)
                row['curve_left'] = [float(fitted[i] - normal), float(f[i] + normal * tangent)]
                row['curve_right'] = [float(fitted[i] + normal), float(f[i] - normal * tangent)]
                # Keep measured bounds, age, width and confidence unchanged.
        metadata['segments'] = len(segments)
        metadata['max_correction_su'] = float(np.max(np.abs(fitted - x)))
        self.previous = rows
        return rows, metadata
