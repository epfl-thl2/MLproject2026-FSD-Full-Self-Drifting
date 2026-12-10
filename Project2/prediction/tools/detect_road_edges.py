"""Detect road edges on Peach Circuit screenshots and report lateral / heading errors.

Usage (repository root, conda env fsd):
    python Project2/prediction/tools/detect_road_edges.py --image frame.png [more.png ...] --output out_dir

Input: native 240x160 RGB frames, or integer-scaled screenshots (e.g. 720x480
from mGBA at 3x), which are reduced back to 240x160. Grayscale images are
refused: road and grass have the same gray level.

Output per image: printed JSON (edge points on y=88/104/120, e_lat, e_head) and
<out_dir>/<name>_edges.png, a 3x overlay. Development version: on the curb
labels' dev split it finds 33% of human edges within 2 px (46% within 3 px).
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse
import json
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from Project2.prediction.src import road_edges

SCALE = 3


def load_frame(path):
    with Image.open(path) as image:
        if image.mode in ('L', 'LA', 'I', 'I;16', 'F'):
            raise ValueError(f'{path}: grayscale image; the detector needs RGB (road and grass share a gray level)')
        rgb = image.convert('RGB')
    w, h = rgb.size
    if (w, h) != (240, 160):
        if w % 240 or h % 160 or w // 240 != h // 160:
            raise ValueError(f'{path}: expected 240x160 or an integer multiple, got {w}x{h}')
        rgb = rgb.resize((240, 160), Image.NEAREST)
    return np.array(rgb)


def overlay(rgb, road, points, errors, path):
    tinted = rgb.astype(float)
    tinted[road] = tinted[road] * 0.55 + np.array([255, 0, 255]) * 0.45
    image = Image.fromarray(tinted.astype(np.uint8)).resize((240 * SCALE, 160 * SCALE), Image.NEAREST)
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
    except OSError:
        font = ImageFont.load_default()
    centres = {}
    for p in points:
        y = (p['y'] + .5) * SCALE
        draw.line([(0, y), (240 * SCALE, y)], fill=(255, 230, 0), width=1)
        if p['status'] == 'edge':
            x = (p['x'] + .5) * SCALE
            draw.line([(x, y - 14), (x, y + 14)], fill=(0, 255, 255), width=4)
            centres.setdefault(p['y'], []).append(p['x'])
    for y, xs in centres.items():
        if len(xs) == 2:
            cx = (sum(xs) / 2 + .5) * SCALE
            draw.ellipse([cx - 5, (y + .5) * SCALE - 5, cx + 5, (y + .5) * SCALE + 5], outline=(255, 255, 255), width=2)
    kx = (road_edges.KART_X + .5) * SCALE
    draw.line([(kx, 140 * SCALE), (kx, 158 * SCALE)], fill=(255, 0, 0), width=3)
    lat = 'n/a' if errors['e_lat'] is None else f"{errors['e_lat']:+.2f}（y={errors['e_lat_row']}）"
    head = 'n/a' if errors['e_head'] is None else f"{math.degrees(errors['e_head']):+.1f}°"
    draw.rectangle([0, 0, 470, 30], fill=(0, 0, 0))
    draw.text((6, 4), f'横向偏差 {lat}   航向偏差 {head}', fill=(255, 255, 255), font=font)
    image.save(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--image', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True, help='Directory for overlay PNGs')
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=True)
    for path in args.image:
        try:
            rgb = load_frame(path)
        except (OSError, ValueError) as error:
            print(json.dumps(dict(image=str(path), error=str(error)), ensure_ascii=False), flush=True)
            continue
        road, _, _ = road_edges.road_region(rgb)
        points = road_edges.detect_edges(rgb)
        errors = road_edges.lane_errors(points)
        out = args.output / f'{path.stem}_edges.png'
        overlay(rgb, road, points, errors, out)
        print(json.dumps(dict(image=str(path), overlay=str(out), detector=road_edges.SETTINGS['version'],
                              edges=points, **errors), ensure_ascii=False), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
