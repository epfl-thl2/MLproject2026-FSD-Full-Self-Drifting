"""Classical road-edge detector for Peach Circuit RGB frames (no learning).

Idea borrowed from lane-detection pipelines (e.g. jey7800/GTA-V-Autonomous-Driving-AI):
find the left/right road boundary on a few fixed image rows, then reduce them
to a lateral offset and a heading proxy. Unlike GTA there are no painted lane
lines here; the boundary is where the drivable surface (road, curbs, white
lines) meets grass, which RGB separates easily and grayscale does not.

Steps: drivable = gameplay area that is not grass and not the player's kart;
drop small blobs; label connected regions; pick the road region around the
kart; on each scanline take that region's run nearest the kart column. An end
is reported only when grass lies just beyond it; HUD, kart sprite or frame
border beyond it means the boundary is not visible.

Points use the curb-label convention: pixel-center x, an edge between pixels
j and j+1 is j + 0.5.
"""
from __future__ import annotations

import numpy as np

from .boundary_supervision import gameplay_mask
# Same three validation rows as prediction/src/image_quality.py in bab1c9d.
CURB_SCANLINES = (88, 104, 120)

KART_BOX = (105, 150, 102, 139)  # y0, y1, x0, x1 of the player's kart sprite (fixed screen position)
KART_X = 120.0                   # kart centre column
SETTINGS = dict(version='peach_road_edges_v2', kart_box=list(KART_BOX), min_blob=40, grass_gap=2,
                selection_box=[90, 150, 60, 180],
                grass_rule='G-R>=20 and G-B>=40 and G>=90')


def grass_mask(rgb):
    """Saturated green only. The pale teal shading inside white curb lines, e.g.
    (148,189,173) with G-B=16, is drivable; real grass has G-B > 100."""
    v = np.asarray(rgb).astype(np.int16)
    return (v[..., 1] - v[..., 0] >= 20) & (v[..., 1] - v[..., 2] >= 40) & (v[..., 1] >= 90)


def label_components(mask):
    """8-connected labels, 0 = background. SciPy when installed, numpy fallback otherwise."""
    try:
        from scipy import ndimage
    except ImportError:
        return _label_numpy(mask)
    return ndimage.label(mask, structure=np.ones((3, 3), dtype=bool))[0]


def _label_numpy(mask):
    """Iterative min-propagation; label ids differ from SciPy's but regions are identical."""
    h, w = mask.shape
    big = h * w + 1
    labels = np.where(mask, np.arange(1, h * w + 1).reshape(h, w), big)
    while True:
        padded = np.pad(labels, 1, constant_values=big)
        neighbours = [padded[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
                      for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        updated = np.where(mask, np.minimum.reduce(neighbours), big)
        if np.array_equal(updated, labels):
            break
        labels = updated
    labels[~mask] = 0
    return labels


def drop_small(mask, min_area):
    labels = label_components(mask)
    ids, counts = np.unique(labels[labels > 0], return_counts=True)
    keep = np.isin(labels, ids[counts >= min_area])
    return keep, labels


def road_region(rgb):
    """Boolean mask of the road region the kart is on or nearest to, plus helpers."""
    valid = gameplay_mask().copy()
    y0, y1, x0, x1 = KART_BOX
    kart = np.zeros_like(valid)
    kart[y0:y1, x0:x1] = True
    valid &= ~kart
    grass = grass_mask(rgb) & valid
    # Tiny grass blobs inside the road (a green kart, an item) are not road edges.
    small_grass = grass & ~drop_small(grass, SETTINGS['min_blob'])[0]
    grass &= ~small_grass
    drivable, _ = drop_small(valid & ~grass, SETTINGS['min_blob'])
    labels = label_components(drivable)
    if not labels.any():
        return np.zeros_like(drivable), grass, valid
    sy0, sy1, sx0, sx1 = SETTINGS['selection_box']
    window = labels[sy0:sy1, sx0:sx1]
    ids, counts = np.unique(window[window > 0], return_counts=True)
    if len(ids):
        chosen = ids[np.argmax(counts)]
    else:  # kart far off-road: fall back to the largest region
        ids, counts = np.unique(labels[labels > 0], return_counts=True)
        chosen = ids[np.argmax(counts)]
    return labels == chosen, grass, valid


def runs(row):
    padded = np.concatenate(([False], row, [False])).astype(np.int8)
    change = np.flatnonzero(np.diff(padded))
    return list(zip(change[::2], change[1::2] - 1))


def detect_edges(rgb, scanlines=CURB_SCANLINES):
    road, grass, valid = road_region(np.asarray(rgb))
    y0, y1, x0, x1 = KART_BOX
    gap = SETTINGS['grass_gap']
    points = []
    for y in scanlines:
        row = road[y].copy()
        if y0 <= y < y1:  # let the road continue underneath the kart sprite
            row[x0:x1] |= row[x0 - 1] or row[x1]
        segments = [(s, e) for s, e in runs(row) if road[y, s:e + 1].any()]
        if not segments:
            points += [dict(y=y, side=s, x=None, status='not_visible') for s in ('left', 'right')]
            continue
        start, end = min(segments, key=lambda r: 0 if r[0] <= KART_X <= r[1] else min(abs(r[0] - KART_X), abs(r[1] - KART_X)))
        left_ok = start > 0 and valid[y, start - 1] and grass[y, max(start - 1 - gap, 0):start].any()
        right_ok = end < row.size - 1 and valid[y, end + 1] and grass[y, end + 1:end + 2 + gap].any()
        points.append(dict(y=y, side='left', x=float(start) - .5 if left_ok else None,
                           status='edge' if left_ok else 'not_visible'))
        points.append(dict(y=y, side='right', x=float(end) + .5 if right_ok else None,
                           status='edge' if right_ok else 'not_visible'))
    return points


def lane_errors(points, near=120, far=88):
    """Lateral offset at the nearest row with both edges (|e|>1 = outside the road) and a heading proxy.

    e_lat = (kart x - road centre) / road half-width: positive when the kart is right of centre.
    e_head = image-space angle (radians) of the road centre line from the near to the far row:
    positive when the road ahead drifts to the right. Perspective makes it a proxy, not a true yaw.
    """
    by_row = {}
    for p in points:
        if p['status'] == 'edge':
            by_row.setdefault(p['y'], {})[p['side']] = float(p['x'])
    both = {y: v for y, v in by_row.items() if len(v) == 2}
    centre = {y: (v['left'] + v['right']) / 2 for y, v in both.items()}
    result = dict(e_lat=None, e_lat_row=None, e_head=None)
    for y in sorted(both, reverse=True):
        half = (both[y]['right'] - both[y]['left']) / 2
        if half > 0:
            result.update(e_lat=(KART_X - centre[y]) / half, e_lat_row=y)
            break
    if near in centre and far in centre:
        result['e_head'] = float(np.arctan2(centre[far] - centre[near], near - far))
    return result


def control_observation(rgb, half_widths=None, scanlines=tuple(range(84, 145, 4)), lookahead_row=100):
    """Additional control-facing API; legacy detector/label semantics unchanged.

    Single edges infer a centre using a declared width prior, never masquerade
    as two visible edges. A completely invisible road returns None errors.
    Positive target_offset/e_head asks for right; positive e_lat asks for left.
    """
    rgb = np.asarray(rgb)
    if rgb.dtype != np.uint8 or rgb.shape != (160, 240, 3):
        raise ValueError('Control perception requires native uint8 RGB [160,240,3]')
    points = detect_edges(rgb, scanlines)
    rows = []
    for y in scanlines:
        # The legacy detector can bridge across the kart mask. An endpoint
        # there is an occlusion boundary, not evidence of the road edge.
        y0,y1,x0,x1=KART_BOX
        edges = {p['side']: p['x'] for p in points if p['y'] == y and p['status'] == 'edge'
                 and not (y0 <= y < y1 and x0-1 <= p['x'] <= x1)}
        prior = float((half_widths or {}).get(str(y), (half_widths or {}).get(y, 15 + 1.8*(y-75))))
        prior = float(np.clip(prior, 12, 180))
        if len(edges) == 2:
            half = (edges['right'] - edges['left']) / 2
            if half < 8:
                continue
            centre = (edges['right'] + edges['left']) / 2
            confidence, visibility = 1., 'both'
        elif edges:
            half = prior
            centre = edges['left'] + half if 'left' in edges else edges['right'] - half
            confidence, visibility = .55, next(iter(edges))
        else:
            continue
        rows.append(dict(y=int(y), centre=float(centre), half_width=float(half),
                         confidence=confidence, visibility=visibility, **edges))
    result = dict(points=points, rows=rows, e_lat=None, e_head=None, target_offset=None,
                  recovery_direction=None, confidence=0., fresh=False)
    ahead = [r for r in rows if r['y'] <= 104]
    if not ahead:
        result['rows'] = rows
        return result
    # Prefer the rows ahead of the kart: near rows crossing the sprite tend
    # to truncate the visible road. Dense near rows remain available for recovery.
    forward = [r for r in ahead if 88 <= r['y'] <= 104] or ahead
    target = min(ahead, key=lambda r: abs(r['y']-lookahead_row))
    near = min(rows, key=lambda r: abs(r['y']-104))
    far = min(rows, key=lambda r: abs(r['y']-88))
    head = float(np.arctan2(far['centre']-near['centre'], near['y']-far['y'])) if near['y'] > far['y'] else 0.
    # Visual off-road evidence requires a visible edge on the wrong side of
    # the kart. Choose the closest usable row to the kart, not a far bend.
    recovery = None
    for r in sorted(rows, key=lambda r: abs(r['y']-120)):
        if r.get('left', -1e6) > KART_X:
            recovery = 1; break
        if r.get('right', 1e6) < KART_X:
            recovery = -1; break
        if r['y'] >= 104:
            break
    result.update(e_lat=float((KART_X-near['centre'])/near['half_width']), e_head=head,
                  target_offset=float((target['centre']-KART_X)/target['half_width']),
                  recovery_direction=recovery, confidence=float(np.mean([r['confidence'] for r in forward])),
                  fresh=True, target_row=target['y'])
    return result
