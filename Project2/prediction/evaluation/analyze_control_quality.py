"""Compare completed recorded driving ranges; controls and motion are separate."""
import argparse,json,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import numpy as np
from Project2.prediction.src.recording_archive import verify_archive,sha256


def measure(root):
    verified=verify_archive(root)
    if not verified['passed']:raise ValueError('Damaged archive')
    summary=json.loads((root/'provenance/autodrive_summary.json').read_text())
    intervals=[(r['start_frame'],r['end_frame']) for r in summary['lap_reports'] if r['complete_lap']]
    rows=[json.loads(s) for s in (root/'provenance/road_decisions.jsonl').read_text().splitlines()]
    rows=[r for r in rows if any(start<=r['frame']<end for start,end in intervals)]
    if not rows:return dict(recording=str(root),complete=False,failure=summary['failure'],archive=verified)
    previous=0;last_nonzero=None;direct=rapid=0
    for r in rows:
        action=1 if r['mask']&16 else -1 if r['mask']&32 else 0
        direct+=action*previous==-1
        if action:
            if last_nonzero and action*last_nonzero[1]==-1 and r['frame']-last_nonzero[0]<=12:rapid+=1
            last_nonzero=(r['frame'],action)
        previous=action
    straight=[r for r in rows if abs(r.get('minimap',{}).get('preview_turn',10))<.15 and r['terrainType']!=4 and r['perception']['tracking']['motion'].get('valid')]
    yaw=[abs(math.degrees(r['perception']['tracking']['motion']['d_yaw'])*59.7275/4) for r in straight]
    return dict(recording=str(root),complete=True,archive=verified,source_integrity_sha256=sha256(root/'integrity.json'),
                seconds=summary['emulator_seconds'],frames=summary['recorded_frames'],grass_fraction=summary['grass_frame_fraction'],
                decisions=len(rows),speed_median=float(np.median([r['speed_raw'] for r in rows])),
                direct_command_reversals=direct,rapid_command_reversals=rapid,
                rapid_reversals_per_1000_frames=rapid*1000/summary['recorded_frames'],
                straight_samples=len(straight),straight_visual_abs_yaw_deg_per_second_p90=float(np.percentile(yaw,90)) if yaw else None,
                scope='Command reversal != vehicle oscillation. Straight subset is a minimap heuristic; yaw is image estimated. Telemetry speed/grass are evaluation only.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--recording',type=Path,nargs='+',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('Output already exists')
    report=[measure(r) for r in a.recording];a.output.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
