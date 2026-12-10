"""Audit visible RGB edges against the supplied dev/test scanline labels.

Do not tune on test. The controller's inferred centre is not an observed edge.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import argparse
import json
import numpy as np
from Project2.prediction.evaluation.replay_road_follow import load_rgb
from Project2.prediction.src import curb_labels, road_edges
from Project2.prediction.src.boundary_supervision import gameplay_mask
from Project2.prediction.src.recording_archive import sha256
from Project2.SupervisedLearning.src import common


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--labels',type=Path,default=Path('Project2/prediction/prediction_data/curb_labels01/curb_labels.json'))
    p.add_argument('--raw',type=Path,default=Path('Project2/prediction/prediction_data/lap01/a_only_retry01/raw'))
    p.add_argument('--split',choices=['dev','test'],required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    output=args.output; output.mkdir(parents=True,exist_ok=False)
    data=json.loads(args.labels.read_text(encoding='utf-8-sig'))
    data['frames']={k:v for k,v in data['frames'].items() if (int(k.rsplit('a',1)[1])<=28)==(args.split=='dev')}
    rows=[]; rgbs={}
    for key in data['frames']:
        rgb=load_rgb(args.raw/key/'mask_1_target.png'); rgbs[key]=rgb
        rows.append(dict(anchor_id=key,y=common.observation.rgb_to_gray(rgb)))
    snapshot=output/'labels_subset.json'; snapshot.write_text(json.dumps(data),encoding='utf-8')
    labels=curb_labels.load_labels(snapshot,rows)
    valid=gameplay_mask(); matches=[]; skipped=0
    for key,f in labels['frames'].items():
        if not f.get('verified'): continue
        predictions=road_edges.control_observation(rgbs[key])['points']
        for point in f['points']:
            if point['status']!='edge': continue
            x,y=float(point['x']),int(point['y'])
            if (y==120 and 99<=x<=142) or not valid[y,min(239,max(0,int(round(x))))]:
                skipped+=1; continue
            pred=next((r for r in predictions if r['side']==point['side'] and r['y']==y),None)
            px=pred['x'] if pred and pred['status']=='edge' else None
            matches.append(dict(anchor=key,y=y,side=point['side'],actual=x,predicted=px,
                                error=abs(px-x) if px is not None else None))
    errors=[r['error'] for r in matches if r['error'] is not None]
    report=dict(split=args.split,eligible_points=len(matches),excluded_points=skipped,detected=len(errors),
                recall_2px=sum(e<=2 for e in errors)/len(matches) if matches else None,
                recall_3px=sum(e<=3 for e in errors)/len(matches) if matches else None,
                detected_mae_px=float(np.mean(errors)) if errors else None,
                source_sha256=sha256(args.labels),detector_sha256=sha256(Path(road_edges.__file__)),
                note='Visible raw edges only; centre inferred from a single edge is not scored as a visible boundary.',points=matches)
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='points'}))


if __name__=='__main__': main()
