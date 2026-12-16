"""Image-only losses for controlled future-frame ablations.

Gradient difference follows the alpha=1 magnitude-difference idea from
Mathieu et al., https://arxiv.org/abs/1511.05440, restricted to the fixed road ROI.
Neither v8 actions nor v8 gradients are used to train the predictor.
"""
import math

import torch
from torch.nn import functional as F

# Fixed before new experiments; also used by the frozen-policy evaluator.
ROAD_ROI = (64, 140, 32, 176)


def prediction_loss(prediction, target, road_weight=1.0, gradient_weight=0.0, *, road_mask=None):
    """Normalized weighted L1 plus optional mean road gradient difference.

The average pixel weight is normalized to one, so increasing ROI importance
does not simply scale the global learning rate. Default is exactly old L1.
"""
    if (not math.isfinite(road_weight) or not math.isfinite(gradient_weight)
            or road_weight < 1 or gradient_weight < 0):
        raise ValueError('Loss weights must be finite; road >= 1 and gradient >= 0')
    if prediction.shape != target.shape or prediction.ndim != 4 or prediction.shape[-2:] != (160, 240):
        raise ValueError('Loss expects paired native [N,C,160,240] frames')
    if road_mask is not None:
        if road_mask.shape != target.shape or road_mask.dtype != torch.bool or road_mask.device != target.device:
            raise ValueError('Road mask must be boolean with the same shape/device as target')
        weights = 1 + (road_weight - 1) * road_mask.to(target.dtype)
        pixel = (((prediction - target).abs() * weights).sum((-2, -1))
                 / weights.sum((-2, -1))).mean()
        if gradient_weight == 0:
            return pixel
        # Include edges incident on a selected pixel; never invent masked targets.
        terms = []
        for axis in (-2, -1):
            edges = (road_mask.narrow(axis, 0, road_mask.shape[axis] - 1)
                     | road_mask.narrow(axis, 1, road_mask.shape[axis] - 1))
            error = (torch.diff(prediction, dim=axis).abs() - torch.diff(target, dim=axis).abs()).abs()
            terms.append(((error * edges).sum((-2, -1)) / edges.sum((-2, -1)).clamp_min(1)).mean())
        return pixel + gradient_weight * sum(terms) / 2
    y0, y1, x0, x1 = ROAD_ROI
    road_p = prediction[:, :, y0:y1, x0:x1]
    road_t = target[:, :, y0:y1, x0:x1]
    if road_weight == 1:
        pixel = F.l1_loss(prediction, target)
    else:
        error = (prediction - target).abs()
        road_error = error[:, :, y0:y1, x0:x1]
        area = prediction.shape[-2] * prediction.shape[-1]
        road_area = (y1 - y0) * (x1 - x0)
        pixel = ((error.sum((-2, -1)) + (road_weight - 1) * road_error.sum((-2, -1)))
                 / (area + (road_weight - 1) * road_area)).mean()
    if gradient_weight == 0:
        return pixel
    gradient = sum(F.l1_loss(torch.diff(road_p, dim=axis).abs(), torch.diff(road_t, dim=axis).abs())
                   for axis in (-2, -1)) / 2
    return pixel + gradient_weight * gradient
