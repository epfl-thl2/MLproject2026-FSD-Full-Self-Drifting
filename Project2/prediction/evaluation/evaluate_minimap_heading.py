"""Offline camera-heading check. Privileged savestate poses never enter the controller."""
import argparse,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import numpy as np
from PIL import Image
from Project2.prediction.src import bev,minimap
from Project2.prediction.src.recording_archive import verify_archive,sha256


def run(root,output):
    verified=verify_archive(root)
    if not verified['passed']:raise ValueError('Damaged source archive')
    if output.exists():raise ValueError('Output already exists')
    rows=[json.loads(s) for s in (root/'provenance/road_decisions.jsonl').read_text(encoding='utf-8').splitlines()]
    old={r['frame']:r for r in rows}
    tracker=minimap.MinimapTracker(minimap.CourseMap(root/'provenance/minimap_asset.json'));new={}
    for frame,r in old.items():
        p=root/'frames'/f'frame_{frame:09d}.png'
        if p.exists():
            new[frame]=tracker.update(np.array(Image.open(p).convert('RGB')),frame,r['perception']['tracking']['motion'])
    if not new:raise ValueError('No archived decision images')
    initial=bev.camera_pose(bev.load_savestate(root/'provenance/countdown.state'))
    anchors=json.loads((root/'anchors_all.json').read_text(encoding='utf-8'))['anchors']
    comparison=[]
    for a in anchors:
        frame=a['source_frame'];nearest=min(new,key=lambda k:abs(k-frame))
        if abs(nearest-frame)>2 or not new[nearest]['valid'] or not old[nearest]['minimap']['valid']:continue
        pose=bev.camera_pose(bev.load_savestate(root/a['state_path']))
        # This experiment's known countdown points north in the HUD map.
        truth=minimap.wrap(-math.pi/2+bev.heading_change(initial,pose))
        comparison.append(dict(frame=frame,decision_frame=nearest,
            old_error_deg=math.degrees(minimap.wrap(old[nearest]['minimap']['heading']-truth)),
            new_error_deg=math.degrees(minimap.wrap(new[nearest]['heading']-truth))))
    report=dict(scope='OFFLINE privileged camera validation; <=2-frame anchor alignment; known north-facing countdown. '
                      'Current tracker replay starts at the first archived image, not pre-roll. Measures camera, not vehicle-body heading.',
                archive=verified,source_integrity_sha256=sha256(root/'integrity.json'),
                current_tracker_sha256=sha256(Path(minimap.__file__)),samples=len(comparison))
    if not comparison:raise ValueError('No matching anchors')
    for version in ('old','new'):
        error=np.abs([r[version+'_error_deg'] for r in comparison])
        report[version]=dict(median_abs_deg=float(np.median(error)),p90_abs_deg=float(np.percentile(error,90)),
                             mean_abs_deg=float(np.mean(error)),max_abs_deg=float(np.max(error)))
    report['comparison']=comparison
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='comparison'},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--recording',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.recording,a.output)
