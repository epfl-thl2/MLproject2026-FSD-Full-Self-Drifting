"""v8-independent quality of predicted future frames (primary development metrics).

Every metric compares a rounded uint8 prediction with the true future frame;
none uses a driving policy. Raw numbers are hard to read on their own, so each
report also scores fixed references (copy current frame; true future blurred
by sigma=1/2/3) and translates sharpness and edge error into an equivalent
Gaussian blur of the true future.

* Pixel fidelity: full-frame and fixed road-ROI MAE/SSIM.
* Sharpness: ROI gradient energy relative to the truth, and the blur sigma at
  which the truth would have the same energy. Dominated by pixel-level road
  texture (sigma=1 already removes ~2/3 of it); says nothing about placement,
  and added noise would inflate it, so it is a diagnostic, not a target.
* Edge proxy: local gradient-position distance near automatic road/grass
  candidates (boundary_supervision). Automatic, not human-verified.
* Curb scanline error: horizontal shift that best aligns the prediction with
  the true frame around human-verified drivable/grass boundary points on fixed
  scanlines (see label_curbs.py); flat predictions count as missing edges.
"""
from __future__ import annotations

import numpy as np
import torch
from torch.nn import functional as F

from .boundary_supervision import gradient_position_terms
from .predictor_losses import ROAD_ROI

SIGMA_GRID = tuple(float(s) for s in np.round(np.arange(0, 4.001, 0.25), 2))
REFERENCE_SIGMAS = (1.0, 2.0, 3.0)
CURB_SCANLINES = (88, 104, 120)
CURB_WINDOW = 10          # +/- pixels of horizontal shift searched
CURB_TEMPLATE_RADIUS = 8  # template spans x-8..x+7 on rows y-1..y+1 of the true frame
CURB_MIN_CONTRAST = 4.0   # mean |horizontal step| in gray levels; below = flat (missing)
DIRECTIONS = dict(mae_255=-1, roi_mae_255=-1, ssim=1, roi_ssim=1, sharpness_ratio=0,
                  blur_equivalent_sigma=-1, edge_proxy_px=-1,
                  curb_error_px=-1, curb_found_error_px=-1, curb_missing_rate=-1)


def as_float(images):
    images = np.asarray(images)
    if images.dtype != np.uint8 or images.ndim != 3 or images.shape[1:] != (160, 240):
        raise ValueError('Expected uint8 frames [N,160,240]')
    return torch.from_numpy(images).float()[:, None]


def to_uint8(predictions):
    """Model outputs in [0,1] -> the rounded native frames v8 and all metrics see."""
    predictions = np.asarray(predictions)
    if predictions.dtype == np.uint8:
        return predictions
    if not np.isfinite(predictions).all():
        raise ValueError('Non-finite prediction')
    return np.clip(np.rint(predictions * 255), 0, 255).astype(np.uint8)


def gaussian_blur(images, sigma):
    """Separable Gaussian, reflect padding, rounded back to uint8."""
    if sigma == 0:
        return np.asarray(images).copy()
    radius = int(np.ceil(4 * sigma))
    k = torch.exp(-0.5 * (torch.arange(-radius, radius + 1, dtype=torch.float64) / sigma) ** 2)
    k = (k / k.sum()).float()
    x = F.pad(as_float(images), (radius,) * 4, mode='reflect')
    x = F.conv2d(F.conv2d(x, k.view(1, 1, 1, -1)), k.view(1, 1, -1, 1))
    return x[:, 0].round().clamp(0, 255).byte().numpy()


def roi(t):
    y0, y1, x0, x1 = ROAD_ROI
    return t[..., y0:y1, x0:x1]


def gradient_energy(images):
    """Mean |horizontal| + |vertical| first difference in the road ROI, per image."""
    t = roi(as_float(images))
    return (torch.diff(t, dim=-1).abs().mean((1, 2, 3)) + torch.diff(t, dim=-2).abs().mean((1, 2, 3))).numpy()


def interpolate_sigma(value, curve, grid=SIGMA_GRID):
    """Sigma whose blurred-truth score equals value on a decreasing curve.

    Values at least as sharp as the truth map to 0; values beyond the grid are
    capped at its last sigma (counted separately as capped)."""
    curve = np.minimum.accumulate(np.asarray(curve, dtype=float))
    if value >= curve[0]:
        return 0.0
    if value <= curve[-1]:
        return float(grid[-1])
    k = int(np.argmax(curve <= value))
    lo, hi = curve[k - 1], curve[k]
    return float(grid[k - 1] + (grid[k] - grid[k - 1]) * (lo - value) / max(lo - hi, 1e-12))


def ssim_255(pred, target):
    from .predictor_training import ssim_per_image
    return ssim_per_image(pred, target, data_range=255).numpy()


def edge_proxy(images, targets, candidates):
    """Per-image local gradient-position distance (px) near candidate edges."""
    distance, _, counts = gradient_position_terms(as_float(images) / 255, as_float(targets) / 255,
                                                  torch.from_numpy(np.asarray(candidates, dtype=bool))[:, None])
    return distance.numpy(), counts.numpy()


class TargetReference:
    """Truth-only quantities shared by every scored image set."""

    def __init__(self, targets, candidates=None):
        self.targets = np.asarray(targets)
        self.candidates = None if candidates is None else np.asarray(candidates, dtype=bool)
        self.target_float = as_float(self.targets)
        blurred = {s: gaussian_blur(self.targets, s) for s in SIGMA_GRID}
        self.energy_curve = np.stack([gradient_energy(blurred[s]) for s in SIGMA_GRID])  # [grid, N]
        self.edge_curve = (np.array([edge_proxy(blurred[s], self.targets, self.candidates)[0].mean()
                                     for s in SIGMA_GRID]) if self.candidates is not None else None)
        self.blurred = {s: blurred[s] for s in REFERENCE_SIGMAS}


def score_images(images, reference, curb_labels=None, anchor_ids=None):
    """Per-sample metric arrays plus set-level summary for one image set."""
    images = to_uint8(images)
    if images.shape != reference.targets.shape:
        raise ValueError('Prediction/target shape mismatch')
    pred = as_float(images)
    target = reference.target_float
    per = dict(mae_255=(pred - target).abs().mean((1, 2, 3)).numpy(),
               roi_mae_255=(roi(pred) - roi(target)).abs().mean((1, 2, 3)).numpy(),
               ssim=ssim_255(pred, target), roi_ssim=ssim_255(roi(pred), roi(target)))
    energy = gradient_energy(images)
    per['sharpness_ratio'] = energy / np.maximum(reference.energy_curve[0], 1e-6)
    per['blur_equivalent_sigma'] = np.array([interpolate_sigma(e, reference.energy_curve[:, i])
                                             for i, e in enumerate(energy)])
    summary = {k: float(np.mean(v)) for k, v in per.items()}
    summary['blur_equivalent_sigma_median'] = float(np.median(per['blur_equivalent_sigma']))
    summary['blur_equivalent_sigma_capped'] = int((per['blur_equivalent_sigma'] >= SIGMA_GRID[-1]).sum())
    if reference.candidates is not None:
        per['edge_proxy_px'], counts = edge_proxy(images, reference.targets, reference.candidates)
        summary['edge_proxy_px'] = float(per['edge_proxy_px'].mean())
        # Edge distance grows with blur; negate to reuse the decreasing-curve inversion.
        summary['edge_proxy_equivalent_sigma'] = interpolate_sigma(-summary['edge_proxy_px'], -reference.edge_curve)
        summary['edge_proxy_windows'] = int(counts.sum())
    if curb_labels is not None:
        curb = curb_scanline_errors(images, curb_labels, anchor_ids, reference.targets)
        summary.update(curb['summary'])
        per['curb_points'] = curb['points']
    return per, summary


def local_shift(image, target, y, x, radius=CURB_TEMPLATE_RADIUS, search=CURB_WINDOW):
    """Horizontal shift aligning the prediction to the truth around a verified boundary.

    In grayscale the road/grass boundary may be a white line, a step or only a
    texture change, so the strongest-step detector misses it even on the true
    frame. Instead a 3-row template of the TRUE frame centered on the boundary
    is slid over the prediction; the L1-optimal integer shift is the position
    error (sub-pixel fits bias V-shaped L1 costs; averages over many points
    still resolve fractions). Blur alone barely moves the optimum.

    Returns (shift, prediction_contrast) or None when the template leaves the
    frame. Contrast is the mean |horizontal step| of the prediction window.
    """
    c = int(np.floor(x + 0.5))  # pixel just right of the boundary j + 0.5
    y0, y1, x0, x1 = y - 1, y + 2, c - radius, c + radius
    if y0 < 0 or y1 > image.shape[0] or x0 - search < 0 or x1 + search > image.shape[1]:
        return None
    t = target[y0:y1, x0:x1].astype(np.float32)
    p = image.astype(np.float32)
    shifts = np.arange(-search, search + 1)
    cost = np.array([np.abs(p[y0:y1, x0 + s:x1 + s] - t).mean() for s in shifts])
    # Ties resolve to the smallest |shift| (shifts are ordered, so prefer the center).
    k = min(np.flatnonzero(cost == cost.min()), key=lambda i: abs(shifts[i]))
    window = p[y0:y1, x0 + shifts[k]:x1 + shifts[k]]
    return float(shifts[k]), float(np.abs(np.diff(window, axis=1)).mean())


def curb_scanline_errors(images, labels, anchor_ids, targets, window=CURB_WINDOW, min_contrast=CURB_MIN_CONTRAST):
    """Position error of drivable/grass boundaries against verified scanline labels.

    Only frames marked verified and points with status 'edge' are scored.
    Where the TRUE template itself is flat (< min_contrast) the boundary is not
    measurable in grayscale and the point is excluded (counted). A flat
    prediction window is a missing edge; the capped error counts it as
    `window` pixels so that erasing a boundary is never rewarded.
    """
    if anchor_ids is None:
        raise ValueError('Curb labels require anchor ids')
    position = {a: i for i, a in enumerate(anchor_ids)}
    points, unmeasurable = [], 0
    for anchor, frame in labels['frames'].items():
        if not frame.get('verified') or anchor not in position:
            continue
        i = position[anchor]
        for p in frame['points']:
            if p.get('status') != 'edge':
                continue
            y, x = int(p['y']), float(p['x'])
            truth = local_shift(targets[i], targets[i], y, x, search=0)
            result = local_shift(images[i], targets[i], y, x, search=window)
            if truth is None or result is None or truth[1] < min_contrast:
                unmeasurable += 1
                continue
            shift, contrast = result
            missing = contrast < min_contrast
            points.append(dict(anchor_id=anchor, y=y, side=p['side'], x_true=x, shift_px=shift,
                               contrast=contrast, missing=bool(missing),
                               error_px=float(window if missing else abs(shift))))
    found = [p['error_px'] for p in points if not p['missing']]
    summary = dict(curb_points=len(points), curb_unmeasurable=unmeasurable,
                   curb_frames=len({p['anchor_id'] for p in points}),
                   curb_error_px=float(np.mean([p['error_px'] for p in points])) if points else None,
                   curb_found_error_px=float(np.mean(found)) if found else None,
                   curb_missing_rate=float(np.mean([p['missing'] for p in points])) if points else None)
    return dict(summary=summary, points=points)
