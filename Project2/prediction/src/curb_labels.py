"""Human-verified drivable/off-road boundaries on fixed scanlines of true future frames.

A point is where the drivable surface (road, curb stripes, painted lines) meets
grass, in pixel-center x coordinates: the edge between pixels j and j+1 is
x = j + 0.5. Automatic proposals come from an RGB green test and are NOT labels
until a person marks the frame verified in curb_labeler.html.

Why RGB: in the grayscale frames the predictor and v8 use, road (median 166)
and grass (median 162) have almost the same brightness and differ mainly in
texture, so the boundary is located on the original RGB target.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .boundary_supervision import gameplay_mask
from .image_quality import CURB_SCANLINES

FORMAT = 'curb_scanline_labels_v1'
COORDINATE = 'pixel-center x; the edge between pixels j and j+1 is j+0.5'
TEMPLATE = Path(__file__).with_name('curb_labeler.html')


def target_digest(gray):
    return hashlib.sha256(np.ascontiguousarray(gray, dtype=np.uint8).tobytes()).hexdigest()


def grass_mask(rgb):
    v = np.asarray(rgb).astype(np.int16)
    return (v[..., 1] - v[..., 0] >= 20) & (v[..., 1] - v[..., 2] >= 15) & (v[..., 1] >= 90)


def propose_curb_points(rgb, scanlines=CURB_SCANLINES, center=120, min_run=3):
    """Walk outward from the kart column to the first grass run of >= min_run pixels.

    The player's kart (not green) sits at the center, so it never ends a walk.
    Reaching a HUD/minimap exclusion or the frame border first means the edge
    is not visible. If the center pixel itself is grass, nothing is proposed.
    """
    grass, valid = grass_mask(rgb), gameplay_mask()
    points = []
    for y in scanlines:
        row, ok = grass[y], valid[y]
        for side, step in (('left', -1), ('right', 1)):
            x, found = center, None
            if not row[center]:
                while 0 <= x + step < row.size and ok[x + step]:
                    x += step
                    run = row[x:x + step * min_run:step] if step > 0 else row[max(x - min_run + 1, 0):x + 1]
                    if len(run) == min_run and run.all():
                        found = x - 0.5 * step  # boundary between grass pixel x and drivable x - step
                        break
            points.append(dict(y=y, side=side, x=found, status='edge' if found is not None else 'not_visible'))
    return points


def png_base64(rgb):
    buffer = io.BytesIO()
    Image.fromarray(rgb).save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode('ascii')


def labeler_html(frames, source):
    """frames: [{anchor_id, rgb, gray}] -> self-contained annotation page."""
    data = dict(format=FORMAT, coordinate=COORDINATE, scanlines=list(CURB_SCANLINES), source=source,
                frames=[dict(anchor_id=f['anchor_id'], target_sha256=target_digest(f['gray']),
                             png=png_base64(f['rgb']), proposal=propose_curb_points(f['rgb'])) for f in frames])
    return TEMPLATE.read_text(encoding='utf-8').replace('/*DATA*/null', json.dumps(data))


def load_labels(path, rows):
    """Validate an exported label file against the exact target frames being scored."""
    labels = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if labels.get('format') != FORMAT or labels.get('coordinate') != COORDINATE:
        raise ValueError('Unknown curb label format')
    digests = {r['anchor_id']: target_digest(r['y']) for r in rows}
    for anchor, frame in labels['frames'].items():
        if not frame.get('verified'):
            continue
        if anchor not in digests:
            raise ValueError(f'Labeled frame not in evaluated rows: {anchor}')
        if frame.get('target_sha256') != digests[anchor]:
            raise ValueError(f'Label target image differs from evaluated target: {anchor}')
        for p in frame['points']:
            if p['side'] not in ('left', 'right') or p['status'] not in ('edge', 'not_visible'):
                raise ValueError(f'Invalid curb point in {anchor}')
            if p['status'] == 'edge' and not (0 <= float(p['x']) <= 239 and 0 <= int(p['y']) < 160):
                raise ValueError(f'Curb point outside frame in {anchor}')
    return labels
