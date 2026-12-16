"""Exact bird's-eye view (inverse perspective mapping) for Mario Kart: Super Circuit (USA, AMKE).

The road is a flat Mode 7 plane seen by a camera whose intrinsics never change.
The camera block at IWRAM 0x03003668 (layout from tmp/mksc-recomp-reference,
mksc_margin_objects.cpp) was read from 1941 savestates across human, v8 and
rule-driven races. All had height 3578496, lens 2^24, optical centre (120, 140),
pitch asin(18638/65536) = 16.5 deg and no roll. In 20% of them the vertical
offset at +0x380 was 1 px instead of 0, a bump jitter. Rotation columns are
right = (r, 0), down = (-sin p * f, -cos p), axis = (-cos p * f, sin p), where f
is the ground heading. So screen <-> ground relative to the camera is one fixed
mapping: no per-frame memory read is needed, which suits a pure-vision app.

Units: SU ("speed units"), world units / 256. Telemetry speed is SU per frame:
on straights the camera moved exactly speed * 256 * 30 world units per 30
frames. Ground coordinates are kart-relative: `lat` is to the right and `fwd`
ahead, with the origin on the ground below the kart sprite's base (screen
row KART_BASE_Y, an approximation of the kart position).
"""
from __future__ import annotations

import math
import struct
import zlib

import numpy as np

FOCAL = 256.0                      # px
CX, CY = 120.0, 140.0              # optical centre (px)
LENS = float(1 << 24)              # world units, eye distance behind the reference point
HEIGHT = 3578496.0                 # world units (memory stores -HEIGHT)
SIN_P, COS_P = 18638 / 65536, 62828 / 65536
WORLD_PER_SU = 256.0
KART_BASE_Y = 148.0                # screen row of the kart sprite's ground contact
HORIZON_Y = CY - FOCAL * SIN_P / COS_P   # ~64.06; rows above it are sky
CAMERA_BLOCK = 0x03003668
IWRAM_OFFSET = 0x19000             # IWRAM inside mGBA's GBASerializedState (0x61000 bytes)


def _ref_t_from_y(y):
    """Forward distance (world units) from the camera reference point to the ground seen on row y."""
    y = np.asarray(y, dtype=float)
    a = y - CY
    with np.errstate(divide='ignore', invalid='ignore'):
        return -(FOCAL * COS_P * HEIGHT + a * (LENS - SIN_P * HEIGHT)) / (a * COS_P + FOCAL * SIN_P)


KART_T_WORLD = float(_ref_t_from_y(KART_BASE_Y))


def screen_to_ground(x, y):
    """Screen pixel(s) -> kart-relative ground (lat, fwd) in SU. NaN at/above the horizon."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    t = _ref_t_from_y(y)
    s = (x - CX) * (LENS - SIN_P * HEIGHT + COS_P * t) / FOCAL
    below = y > HORIZON_Y + 1e-6
    lat = np.where(below, s / WORLD_PER_SU, np.nan)
    fwd = np.where(below, (t - KART_T_WORLD) / WORLD_PER_SU, np.nan)
    return lat, fwd


def ground_to_screen(lat, fwd):
    """Kart-relative ground (lat, fwd) in SU -> screen (x, y). NaN where behind the eye."""
    s = np.asarray(lat, dtype=float) * WORLD_PER_SU
    t = np.asarray(fwd, dtype=float) * WORLD_PER_SU + KART_T_WORLD
    den = LENS - SIN_P * HEIGHT + COS_P * t
    ok = den > 0
    with np.errstate(divide='ignore', invalid='ignore'):
        x = np.where(ok, CX + FOCAL * s / den, np.nan)
        y = np.where(ok, CY + FOCAL * (-SIN_P * t - COS_P * HEIGHT) / den, np.nan)
    return x, y


def bev_image(rgb, lat_range=(-6000.0, 6000.0), fwd_range=(-1000.0, 40000.0), cell=100.0,
              valid=None, order=1):
    """Resample a native RGB frame onto a top-down grid (rows: far -> near, cols: left -> right).

    Returns (image uint8 [H,W,3], mask bool [H,W], lat axis, fwd axis). `valid`
    is an optional boolean screen mask (e.g. gameplay area without the kart).
    """
    from scipy import ndimage
    rgb = np.asarray(rgb)
    lats = np.arange(lat_range[0], lat_range[1] + cell / 2, cell)
    fwds = np.arange(fwd_range[1], fwd_range[0] - cell / 2, -cell)
    L, F = np.meshgrid(lats, fwds)
    x, y = ground_to_screen(L, F)
    inside = np.isfinite(x) & (x >= 0) & (x <= rgb.shape[1] - 1) & (y >= 0) & (y <= rgb.shape[0] - 1)
    if valid is not None:
        xi = np.clip(np.rint(np.nan_to_num(x)).astype(int), 0, rgb.shape[1] - 1)
        yi = np.clip(np.rint(np.nan_to_num(y)).astype(int), 0, rgb.shape[0] - 1)
        inside &= valid[yi, xi]
    out = np.zeros(L.shape + (rgb.shape[2] if rgb.ndim == 3 else 1,), dtype=float)
    coords = [y[inside], x[inside]]
    channels = rgb[..., None] if rgb.ndim == 2 else rgb
    for c in range(channels.shape[2]):
        out[..., c][inside] = ndimage.map_coordinates(channels[..., c].astype(float), coords, order=order)
    out = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    return (out[..., 0] if rgb.ndim == 2 else out), inside, lats, fwds


def warp_points(lat, fwd, d_lat, d_fwd, d_yaw):
    """Ground points seen from frame t -> the same static points in frame t+k's kart frame.

    The kart moved (d_lat, d_fwd) SU in frame t's frame and turned d_yaw radians
    (positive = to the right) about its own origin.
    """
    qs, qt = np.asarray(lat) - d_lat, np.asarray(fwd) - d_fwd
    c, s = math.cos(d_yaw), math.sin(d_yaw)
    return qs * c - qt * s, qs * s + qt * c


# --- privileged ground truth (offline labels only; not available in a camera app) ---

def heading_change(pose_a, pose_b):
    """Signed turn from pose A to pose B in radians, positive toward A's right (handedness-free)."""
    h = pose_b['heading']
    return math.atan2(float(h @ pose_a['right']), float(h @ pose_a['heading']))


def to_kart_frame(pose, world_su):
    """World ground points (SU) -> (lat, fwd) relative to the kart for a savestate pose."""
    rel = np.asarray(world_su, float) - pose['position']
    return rel @ pose['right'], rel @ pose['heading'] - KART_T_WORLD / WORLD_PER_SU

def load_savestate(path):
    """Decompressed GBASerializedState from an mGBA PNG savestate (gbAs chunk)."""
    data = open(path, 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('Not an mGBA PNG savestate')
    i = 8
    while i < len(data):
        n = struct.unpack('>I', data[i:i + 4])[0]
        if data[i + 4:i + 8] == b'gbAs':
            state = zlib.decompress(data[i + 8:i + 8 + n])
            if len(state) < 0x61000:
                raise ValueError('Unexpected savestate size')
            return state
        i += 12 + n
    raise ValueError('No gbAs chunk')


def camera_pose(state):
    """Camera reference position (SU), heading unit vector and raw intrinsics from a savestate."""
    def s32(address):
        return struct.unpack_from('<i', state, IWRAM_OFFSET + address - 0x03000000)[0]
    R = np.array([[s32(CAMERA_BLOCK + 0x5C + r * 12 + c * 4) for c in range(3)] for r in range(3)], float) / 65536
    heading = -R[:2, 2] / np.linalg.norm(R[:2, 2])
    right = R[:2, 0] / np.linalg.norm(R[:2, 0])
    return dict(position=np.array([s32(CAMERA_BLOCK + 0x38), s32(CAMERA_BLOCK + 0x3C)], float) / WORLD_PER_SU,
                heading=heading, right=right,
                height=-s32(CAMERA_BLOCK + 0x40), lens=s32(CAMERA_BLOCK + 0x10),
                centre=(s32(CAMERA_BLOCK + 0x24), s32(CAMERA_BLOCK + 0x28)), y_offset=s32(CAMERA_BLOCK + 0x380),
                rotation=R)
