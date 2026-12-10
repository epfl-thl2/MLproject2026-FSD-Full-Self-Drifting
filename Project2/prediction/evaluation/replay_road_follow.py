"""Open-loop RGB controller replay; coverage is not proof of closed-loop driving."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import argparse
from collections import Counter
from dataclasses import asdict
import json
import shutil
import numpy as np
from PIL import Image, ImageDraw
from Project2.prediction.src import road_edges
from Project2.prediction.src.road_follow import RoadFollower, RoadFollowConfig
from Project2.prediction.src.branch_probe import decode_snapshot
from Project2.prediction.src.recording_archive import sha256


def frames(root):
    previous = None
    with (Path(root)/'raw_stream.jsonl').open(encoding='utf-8') as handle:
        for line in handle:
            row = json.loads(line)
            if row['type'] != 'frame':
                continue
            if previous is not None and row['frame'] != previous+1:
                raise ValueError('Nonconsecutive source frames')
            previous = row['frame']
            row['telemetry'] = decode_snapshot(row)['telemetry']
            path = (Path(root)/row['image_path']).resolve()
            if not path.is_relative_to(Path(root).resolve()):
                raise ValueError('Image escapes archive')
            row['absolute_image'] = path
            yield row


def load_rgb(path):
    with Image.open(path) as im:
        if im.mode not in ('RGB','RGBA','P'):
            raise ValueError('RGB source required')
        rgb = np.array(im.convert('RGB'))
    if rgb.shape != (160,240,3):
        raise ValueError('Native frame required')
    return rgb


def calibrate_widths(root):
    lines = tuple(range(84,145,4))
    values = {str(y): [] for y in lines}
    for i,row in enumerate(frames(root)):
        if i%16:
            continue
        points = road_edges.detect_edges(load_rgb(row['absolute_image']), lines)
        for y in lines:
            edges = [p['x'] for p in points if p['y']==y and p['status']=='edge']
            if len(edges)==2 and edges[1]-edges[0]>=24:
                values[str(y)].append((edges[1]-edges[0])/2)
    widths = [float(np.median(values[str(y)])) if len(values[str(y)])>=5 else 15+1.8*(y-75) for y in lines]
    widths = np.maximum.accumulate(widths).clip(12,180).tolist()
    return dict(source=str(Path(root).resolve()), source_sha256=sha256(Path(root)/'raw_stream.jsonl'),
                method='Median visible two-edge half-width every 16 source frames; monotonic perspective prior; no action labels',
                half_widths=dict(zip(map(str,lines),widths)), samples={k:len(v) for k,v in values.items()})


def direction(mask):
    return 1 if mask&16 and not mask&32 else (-1 if mask&32 and not mask&16 else 0)


def summary(logs):
    n=len(logs)
    lost=sum(not r['fresh'] for r in logs)
    turning=[r for r in logs if r['actual_direction']]
    return dict(decisions=n, fresh_perception_coverage=sum(r['fresh'] for r in logs)/n if n else None,
                usable_with_bounded_hold=sum(r['usable'] for r in logs)/n if n else None,
                lost_decisions=lost, longest_consecutive_lost=max((r['consecutive_lost'] for r in logs),default=0),
                direction_agreement=sum(direction(r['mask'])==r['actual_direction'] for r in logs)/n if n else None,
                recorded_turn_decisions=len(turning), turn_direction_agreement=sum(direction(r['mask'])==r['actual_direction'] for r in turning)/len(turning) if turning else None,
                actions=dict(Counter(str(r['mask']) for r in logs)),
                modes=dict(Counter(r['mode'] for r in logs)),
                examples_lost=[r['frame'] for r in logs if not r['fresh']][:12],
                examples_disagree=[r['frame'] for r in logs if direction(r['mask'])!=r['actual_direction']][:12])


def draw_overlay(rgb, result, frame):
    im=Image.fromarray(rgb).resize((720,480),Image.Resampling.NEAREST)
    d=ImageDraw.Draw(im)
    for p in result['perception']['points']:
        if p['status']=='edge':
            x,y=(p['x']+.5)*3,(p['y']+.5)*3
            d.ellipse((x-3,y-3,x+3,y+3),fill='cyan')
    for r in result['perception']['rows']:
        x,y=r['centre']*3,r['y']*3
        d.ellipse((x-2,y-2,x+2,y+2),fill='white' if r['visibility']=='both' else 'orange')
    d.line((360,450,360,479),fill='red',width=3)
    d.rectangle((0,0,720,24),fill='black')
    d.text((4,5),f"frame={frame} {result['mode']} u={result['u']:+.3f} mask={result['mask']} confidence={result['confidence']:.2f}",fill='white')
    return im


def run(args):
    cfg=RoadFollowConfig(**(json.loads(args.config.read_text()) if args.config else {}))
    output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    calibration=calibrate_widths(args.calibrate_widths_from) if args.calibrate_widths_from else (json.loads(args.widths.read_text()) if args.widths else {})
    (output/'widths.json').write_text(json.dumps(calibration,indent=2),encoding='utf-8')
    (output/'config.json').write_text(json.dumps(asdict(cfg),indent=2),encoding='utf-8')
    provenance=output/'source'; provenance.mkdir()
    for path in (Path(__file__),Path(road_edges.__file__),Path(__file__).parent.parent/'src/road_follow.py'):
        shutil.copy2(path,provenance/path.name)
    reports=[]
    for root in args.recording:
        dest=output/f'{len(reports)+1:02d}_{root.name}'; dest.mkdir()
        follower=RoadFollower(cfg,calibration.get('half_widths'))
        rows=list(frames(root)); logs=[]; images=[]
        with (dest/'decisions.jsonl').open('w',encoding='utf-8') as handle:
            for i in range(0,len(rows),cfg.decision_frames):
                row=rows[i]; rgb=load_rgb(row['absolute_image'])
                result=follower.update(rgb,row['telemetry'])
                upcoming=rows[i+1:i+1+cfg.decision_frames] or [row]
                actual=Counter(direction(r['keys']) for r in upcoming).most_common(1)[0][0]
                result.update(frame=row['frame'], actual_direction=actual, recorded_keys=row['keys'],
                              image_path=row['image_path'],terrainType=row['telemetry']['terrainType'])
                handle.write(json.dumps(result,allow_nan=False)+'\n'); logs.append(result)
                if i%80==0 or (not result['fresh'] and len(images)<80):
                    im=draw_overlay(rgb,result,row['frame'])
                    im.save(dest/f"frame_{row['frame']:09d}.png")
                    images.append(im)
        if images:
            images[0].save(dest/'preview.gif',save_all=True,append_images=images[1:],duration=180,loop=0)
        report=dict(recording=str(root.resolve()),source_sha256=sha256(root/'raw_stream.jsonl'),
                    archive_complete_lap=json.loads((root/'lap_report.json').read_text())['complete_lap'],
                    frames=len(rows), grass_frame_fraction=sum(r['telemetry']['terrainType']==4 for r in rows)/len(rows),
                    actual_direction_definition='majority next 4 recorded frames; ties use first occurrence',
                    **summary(logs),open_loop=True,closed_loop_verified=False)
        report['coverage_passed']=report['fresh_perception_coverage']>=.9
        (dest/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        reports.append(report); print(json.dumps(report),flush=True)
    (output/'report.json').write_text(json.dumps(dict(reports=reports,config=asdict(cfg),widths=calibration),indent=2),encoding='utf-8')
    return 0 if all(r['coverage_passed'] for r in reports) else 1


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recording',type=Path,nargs='+',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--config',type=Path)
    g=p.add_mutually_exclusive_group(); g.add_argument('--widths',type=Path); g.add_argument('--calibrate-widths-from',type=Path)
    raise SystemExit(run(p.parse_args()))
