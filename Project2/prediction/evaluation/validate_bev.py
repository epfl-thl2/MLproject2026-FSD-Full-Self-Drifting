"""Validate the fixed bird's-eye geometry and pure-vision ego-motion against privileged ground truth.

A. Exactness: for every savestate camera in the recordings, the game's own projection of
   random ground points must equal bev.ground_to_screen (fixed mapping).
B. Speed: frame-to-frame forward motion estimated from pixels only vs telemetry speed (SU/frame).
C. Heading/position: motion summed over each 30-frame interval between savestates vs the
   camera's actual heading change and displacement.

Usage: python Project2/prediction/evaluation/validate_bev.py --recording <dir> [...] --output <new dir>
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse
import json
import math
import time

import numpy as np
from PIL import Image, ImageDraw

from Project2.prediction.src import bev
from Project2.prediction.src.visual_odometry import MotionEstimator, SETTINGS as VO_SETTINGS, ground_update_parity
from Project2.prediction.src.predictor_training import write_json


def read_recording(root):
    frames = {}
    with open(root / 'raw_stream.jsonl', encoding='utf-8') as handle:
        for line in handle:
            d = json.loads(line)
            if d.get('type') == 'frame':
                frames[d['frame']] = dict(keys=d['keys'], image=root / d['image_path'],
                                          speed=int.from_bytes(bytes.fromhex(d['raw']['speed']), 'little', signed=True))
    anchors = json.loads((root / 'anchors_all.json').read_text(encoding='utf-8'))['anchors']
    poses = {}
    for a in anchors:
        if a.get('source_frame') in frames:
            poses[a['source_frame']] = bev.camera_pose(bev.load_savestate(root / a['state_path']))
    return frames, poses


def exactness(poses, rng):
    worst = 0.0
    for pose in poses.values():
        lat = rng.uniform(-8000, 8000, 64); fwd = rng.uniform(0, 30000, 64)
        world = pose['position'] + lat[:, None] * pose['right'] + (fwd + bev.KART_T_WORLD / bev.WORLD_PER_SU)[:, None] * pose['heading']
        d = np.column_stack([(world - pose['position']) * bev.WORLD_PER_SU, np.full(len(world), float(pose['height']))])
        v = d @ pose['rotation']
        den = pose['lens'] - v[:, 2]
        gx = pose['centre'][0] + bev.FOCAL * v[:, 0] / den
        gy = pose['centre'][1] + bev.FOCAL * v[:, 1] / den + pose['y_offset']
        x, y = bev.ground_to_screen(lat, fwd)
        worst = max(worst, float(np.max(np.abs(x - gx))), float(np.max(np.abs(y - gy)) - abs(pose['y_offset'])))
    return worst


def heading_intervals(steps, poses, frames, span=30):
    """Compose per-step motions over each savestate interval and compare with the saved camera poses.

    Steps start on ground-update frames. A savestate on the other parity shows the same ground
    image as the frame before it, so its interval is matched from the preceding frame; this is a
    one-frame approximation, flagged per interval as `shifted`.
    """
    by_frame = {s['frame']: s for s in steps}
    anchors = sorted(poses)
    out = []
    for f0, f1 in zip(anchors, anchors[1:]):
        if f1 - f0 != span:
            continue
        shift = 0 if f0 in by_frame else (1 if f0 - 1 in by_frame else None)
        if shift is None:
            continue
        chain, f = [], f0 - shift
        while f < f1 - shift and f in by_frame:
            chain.append(by_frame[f]); f = by_frame[f]['frame_end']
        if f != f1 - shift:
            continue
        lat, fwd, yaw = 0.0, 0.0, 0.0                       # compose motions in the f0 kart frame
        for c in chain:
            cy, sy = math.cos(yaw), math.sin(yaw)
            lat += c['d_lat'] * cy + c['d_fwd'] * sy
            fwd += -c['d_lat'] * sy + c['d_fwd'] * cy
            yaw += c['d_yaw']
        p0, p1 = poses[f0], poses[f1]
        kart = lambda p: p['position'] + p['heading'] * (bev.KART_T_WORLD / bev.WORLD_PER_SU)
        disp = kart(p1) - kart(p0)            # kart (not camera reference point) displacement
        out.append(dict(frame=f0, shifted=bool(shift), vo_yaw_deg=math.degrees(yaw),
                        cam_yaw_deg=math.degrees(bev.heading_change(p0, p1)),
                        vo_fwd=fwd, cam_fwd=float(disp @ p0['heading']), vo_lat=lat, cam_lat=float(disp @ p0['right']),
                        telemetry_dist=float(sum(frames[f]['speed'] for f in range(f0, f1)))))
    return out


def summarize_intervals(intervals):
    if not intervals:
        return dict(intervals=0)
    vo = np.array([i['vo_yaw_deg'] for i in intervals]); cam = np.array([i['cam_yaw_deg'] for i in intervals])
    big = np.abs(cam) >= 20
    err = np.abs(vo - cam)
    return dict(intervals=len(intervals), shifted=int(sum(i['shifted'] for i in intervals)),
                yaw_corr=float(np.corrcoef(vo, cam)[0, 1]) if len(intervals) > 2 else None,
                yaw_median_abs_error_deg=float(np.median(err)),
                yaw_median_abs_error_deg_small_turns=float(np.median(err[~big])) if (~big).any() else None,
                yaw_median_abs_error_deg_turns_over_20=float(np.median(err[big])) if big.any() else None,
                cam_yaw_abs_median_deg=float(np.median(np.abs(cam))),
                fwd_median_rel_error=float(np.median([abs(i['vo_fwd'] - i['cam_fwd']) / max(abs(i['cam_fwd']), 1) for i in intervals])),
                lat_median_abs_error_su=float(np.median([abs(i['vo_lat'] - i['cam_lat']) for i in intervals])),
                telemetry_vs_kart_dist_ratio=float(np.median([i['telemetry_dist'] / max(np.hypot(i['cam_fwd'], i['cam_lat']), 1) for i in intervals])))


def line_chart(series, path, title, ylabel, width=1000, height=320):
    """Minimal PIL chart: series = [(label, colour, xs, ys)]."""
    image = Image.new('RGB', (width, height), 'white'); draw = ImageDraw.Draw(image)
    xs_all = np.concatenate([np.asarray(s[2], float) for s in series]); ys_all = np.concatenate([np.asarray(s[3], float) for s in series])
    x0, x1 = xs_all.min(), xs_all.max(); y0, y1 = min(0.0, np.nanmin(ys_all)), np.nanmax(ys_all) * 1.05
    L, R, T, B = 60, width - 10, 30, height - 30
    sx = lambda v: L + (v - x0) / max(x1 - x0, 1e-9) * (R - L)
    sy = lambda v: B - (v - y0) / max(y1 - y0, 1e-9) * (B - T)
    draw.rectangle([L, T, R, B], outline=(180, 180, 180))
    for k in range(5):
        val = y0 + (y1 - y0) * k / 4; draw.text((4, sy(val) - 6), f'{val:.0f}', fill=(90, 90, 90))
        draw.line([(L, sy(val)), (R, sy(val))], fill=(235, 235, 235))
    draw.text((L, 8), title, fill='black'); draw.text((L, height - 20), ylabel, fill=(90, 90, 90))
    for i, (label, colour, xs, ys) in enumerate(series):
        pts = [(sx(a), sy(b)) for a, b in zip(xs, ys) if np.isfinite(b)]
        if len(pts) > 1:
            draw.line(pts, fill=colour, width=2)
        draw.text((R - 260, T + 6 + 14 * i), label, fill=colour)
    image.save(path)


def run(args):
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(0)
    estimator = MotionEstimator()
    report = dict(settings=dict(pairing='consecutive 30 Hz ground updates (fixed parity)', vo=VO_SETTINGS, horizon_y=bev.HORIZON_Y, kart_base_y=bev.KART_BASE_Y),
                  recordings={})
    for root in args.recording:
        root = root.resolve()
        frames, poses = read_recording(root)
        exact = exactness(poses, rng)
        anchor_frames = sorted(poses)
        # The Mode 7 ground is redrawn every other frame (30 Hz). Estimate motion only between
        # consecutive ground updates, so each step spans a known number of frames.
        ordered = sorted(frames)
        cache = {}
        def image(f):
            if f not in cache:
                cache.clear() if len(cache) > 8 else None
                cache[f] = np.asarray(Image.open(frames[f]['image']).convert('RGB'))
            return cache[f]
        sample = {f: image(f) for f in ordered[:200]}
        parity = ground_update_parity(sample)
        updates = [f for f in ordered if f % 2 == parity]
        steps, t0 = [], time.perf_counter()
        for f0, f1 in zip(updates, updates[1:]):
            if len(steps) >= args.max_steps:
                break
            gap = f1 - f0
            if gap != 2:
                continue
            prior = steps[-1] if steps and steps[-1]['frame_end'] == f0 else None
            m = estimator.estimate(image(f0), image(f1), gap, fwd_range=(-100.0, VO_SETTINGS['max_speed_su'] * gap),
                                   prior=prior, retrack_cost=args.retrack_cost)
            speed = float(np.mean([frames[f0 + i]['speed'] for i in range(gap)]))
            keys = [frames[f0 + i]['keys'] for i in range(gap)]
            steps.append(dict(frame=f0, frame_end=f1, gap=gap, telemetry_speed=speed, vo_speed=m['d_fwd'] / gap, keys=keys, **m))
        est = np.array([s['vo_speed'] for s in steps]); tel = np.array([s['telemetry_speed'] for s in steps])
        moving = tel > 100
        slope = float((est[moving] * tel[moving]).sum() / (tel[moving] ** 2).sum()) if moving.any() else None
        rel = np.abs(est[moving] - tel[moving]) / tel[moving]
        speed_summary = dict(steps=len(steps), corr=float(np.corrcoef(est, tel)[0, 1]) if len(steps) > 2 else None,
                             slope_vo_over_telemetry=slope, median_abs_error=float(np.median(np.abs(est - tel))),
                             within_10pct=float(np.mean(rel <= 0.10)) if moving.any() else None,
                             within_20pct=float(np.mean(rel <= 0.20)) if moving.any() else None,
                             seconds=time.perf_counter() - t0)
        intervals = heading_intervals(steps, poses, frames)
        heading_summary = summarize_intervals(intervals)
        name = root.name if root.name != 'v8_train01' else root.parent.name + '_' + root.name
        report['recordings'][name] = dict(root=str(root), frames=len(frames), savestates=len(poses),
                                          exactness_max_px_error=exact, speed=speed_summary, heading=heading_summary)
        write_json(out / f'{name}_steps.json', dict(steps=steps, intervals=intervals))
        xs = [s['frame'] for s in steps]
        speed_summary['ground_update_parity'] = parity
        line_chart([('telemetry speed (SU/frame)', (40, 90, 200), xs, tel), ('vision estimate', (220, 80, 40), xs, est)],
                   out / f'{name}_speed.png', f'{name}: speed from pixels vs telemetry', 'frame')
        if intervals:
            ix = [i['frame'] for i in intervals]
            line_chart([('camera heading change (deg / 30 frames)', (40, 90, 200), ix, [i['cam_yaw_deg'] for i in intervals]),
                        ('vision estimate', (220, 80, 40), ix, [i['vo_yaw_deg'] for i in intervals])],
                       out / f'{name}_heading.png', f'{name}: heading change from pixels vs savestate camera', 'frame')
        print(name, json.dumps(report['recordings'][name], indent=1, default=float), flush=True)
    write_json(out / 'report.json', report)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--recording', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--max-steps', type=int, default=100000)
    parser.add_argument('--retrack-cost', type=float, default=6.0, help='fall back to a global search above this tracked cost')
    parser.add_argument('--update-threshold', type=float, default=2.0,
                        help='mean abs change of ground rows that marks a new Mode 7 frame (30 Hz)')
    args = parser.parse_args(argv)
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
