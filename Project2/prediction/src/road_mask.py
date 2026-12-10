"""Peach Circuit color candidates, not ground-truth drivable-space labels.

Extract from native target RGB before grayscale conversion. Excluded/occluded
pixels remain unknown; no hole filling, inferred road, or inference-time target.
"""
import numpy as np

SETTINGS = dict(version='peach_rgb_candidates_v1', brightness=[120, 205],
                max_channel_spread=40,
                excluded_yx=[[0, 75, 0, 240], [75, 118, 0, 30],
                             [125, 160, 0, 45], [100, 160, 180, 240]],
                meaning='Color candidates only; false means unselected, not non-road',
                source='true future RGB; training supervision only')


def color_road_mask(rgb):
    rgb = np.asarray(rgb)
    if rgb.dtype != np.uint8 or rgb.shape != (160, 240, 3):
        raise ValueError('Road mask requires native uint8 RGB [160,240,3]')
    values = rgb.astype(np.int16)
    brightness = values.mean(axis=2)
    mask = ((brightness >= SETTINGS['brightness'][0])
            & (brightness <= SETTINGS['brightness'][1])
            & (values.max(axis=2) - values.min(axis=2) <= SETTINGS['max_channel_spread']))
    for y0, y1, x0, x1 in SETTINGS['excluded_yx']:
        mask[y0:y1, x0:x1] = False
    return mask
