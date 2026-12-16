"""Local gradient-position proxy near RGB road/grass candidates.

This is not semantic boundary ground truth or the segmentation boundary loss
from the literature. It matches 1-D gradient distributions in small windows.
"""
import numpy as np
import torch
from torch.nn import functional as F
from .road_mask import SETTINGS as COLOR_SETTINGS, color_road_mask

SETTINGS = dict(version='road_grass_gradient_position_v1', radius=4,
                grass_green_excess_rg=25, grass_green_excess_bg=15, grass_green_min=100,
                grass_proximity=3, minimum_target_gradient_mass=.05,
                gradient_floor=1/255, strength_coefficient=.25,
                description='Local gradient-distribution distance, not semantic boundary distance')


def gameplay_mask():
    result = np.ones((160, 240), dtype=bool)
    for y0, y1, x0, x1 in COLOR_SETTINGS['excluded_yx']:
        result[y0:y1, x0:x1] = False
    return result


def dilate(mask, radius):
    padded = np.pad(mask, radius, constant_values=False)
    return np.lib.stride_tricks.sliding_window_view(padded, (2*radius+1, 2*radius+1)).any((-1, -2))


def boundary_candidates(rgb):
    road = color_road_mask(rgb)
    v = rgb.astype(np.int16)
    grass = ((v[:, :, 1] - v[:, :, 0] >= 25) & (v[:, :, 1] - v[:, :, 2] >= 15)
             & (v[:, :, 1] >= 100) & gameplay_mask())
    # Only road-side contour pixels near green grass; car-shaped holes alone
    # do not qualify. Erode valid area so HUD/crop borders never become edges.
    valid = gameplay_mask()
    margin = SETTINGS['radius'] + 1
    safe = ~dilate(~valid, margin)
    safe[:margin] = safe[-margin:] = False
    safe[:, :margin] = safe[:, -margin:] = False
    return road & dilate(~road, 1) & dilate(grass, SETTINGS['grass_proximity']) & safe


def gradient_position_terms(prediction, target, candidates):
    """Per-image local W1 proxy in pixels and local gradient-mass discrepancy.

Normalized gradient profiles give positional sensitivity. The accompanying
strength penalty discourages flat outputs from hiding a missing edge.
Empty/no-contrast candidates contribute zero; counts are reported separately.
"""
    if prediction.shape != target.shape or prediction.ndim != 4 or prediction.shape[1:] != (1,160,240):
        raise ValueError('Boundary loss expects [N,1,160,240]')
    if candidates.dtype != torch.bool or candidates.shape != target.shape or candidates.device != target.device:
        raise ValueError('Boundary candidates must match target shape/device and be boolean')
    radius = SETTINGS['radius']
    distance = prediction.sum((1,2,3)) * 0
    strength, counts = distance.clone(), distance.clone()
    for axis in (-1, -2):
        padding = (0,1,0,0) if axis == -1 else (0,0,0,1)
        kernel = (1, 2*radius+1) if axis == -1 else (2*radius+1, 1)
        pad = (0,radius) if axis == -1 else (radius,0)
        # Each profile spans neighboring image derivatives at fixed coordinates.
        gp = F.pad(torch.diff(prediction, dim=axis).abs(), padding)
        gt = F.pad(torch.diff(target, dim=axis).abs(), padding)
        p = F.unfold(gp, kernel, padding=pad).transpose(1,2)
        t = F.unfold(gt, kernel, padding=pad).transpose(1,2)
        tm, pm = t.sum(-1), p.sum(-1)
        eligible = candidates.flatten(1) & (tm >= SETTINGS['minimum_target_gradient_mass'])
        floor = SETTINGS['gradient_floor']
        pd = (p + floor) / (pm[..., None] + floor * p.shape[-1])
        td = (t + floor) / (tm[..., None] + floor * t.shape[-1])
        w1 = (pd.cumsum(-1) - td.cumsum(-1)).abs()[..., :-1].sum(-1)
        distance = distance + (w1 * eligible).sum(-1)
        strength = strength + ((pm - tm).abs() * eligible).sum(-1)
        counts = counts + eligible.sum(-1)
    return distance / counts.clamp_min(1), strength / counts.clamp_min(1), counts


def supervised_image_loss(prediction, target, candidates, *, area='gameplay', boundary_weight=0.):
    if area not in ('full','gameplay') or not np.isfinite(boundary_weight) or boundary_weight < 0:
        raise ValueError('Invalid boundary supervision settings')
    valid = torch.as_tensor(gameplay_mask(), device=target.device)[None,None]
    pixel = ((prediction - target).abs() * valid).sum((-1,-2)) / valid.sum() if area == 'gameplay' else (prediction-target).abs().mean((-1,-2))
    loss = pixel.mean()
    if boundary_weight:
        position, strength, _ = gradient_position_terms(prediction, target, candidates)
        loss = loss + boundary_weight * (position.mean() / (2*SETTINGS['radius'])
                                         + SETTINGS['strength_coefficient'] * strength.mean())
    return loss
