"""Small reproducible parameter sweep from a fixed single-car Time Trial state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import argparse
import json
import subprocess
from Project2.prediction.control.launch_road import ROOT,PINNED

CONFIGS=[
    dict(lookahead_row=84,k_look=2.,k_d=2.,smoothing=.6),
    dict(lookahead_row=84,k_look=3.,k_d=2.,smoothing=.6),
    dict(lookahead_row=88,k_look=1.2,k_d=2.,smoothing=.6),
    dict(lookahead_row=84,k_look=2.,k_d=0.,smoothing=.6),
    dict(lookahead_row=88,k_look=2.,k_d=2.,smoothing=.4),
    dict(lookahead_row=84,k_look=1.2,k_d=4.,smoothing=.6),
]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path,default=ROOT/'Project2/prediction/examples/time_trial_start.json')
    p.add_argument('--trials',type=int,nargs='+',choices=range(1,len(CONFIGS)+1),default=list(range(1,len(CONFIGS)+1)))
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    results=[]
    for i,parameters in enumerate(CONFIGS,1):
        if i not in a.trials: continue
        config=dict(max_hold_decisions=12,recovery_u=.85,**parameters)
        path=a.output/f'config_{i:02d}.json';path.write_text(json.dumps(config,indent=2))
        run=a.output/f'trial_{i:02d}'
        cmd=[sys.executable,str(ROOT/'Project2/prediction/control/autodrive_road.py'),'--launch','--emulator',str(PINNED),
             '--checkpoint',str(a.checkpoint),'--output',str(run),'--race-id',f'{a.output.name}_{i}',
             '--config',str(path),'--widths',str(ROOT/'Project2/prediction/examples/road_follow_widths.json'),
             '--laps','1','--close-on-finish','--connect-timeout','45','--max-seconds','120']
        with (a.output/f'trial_{i:02d}.log').open('w',encoding='utf-8') as log:
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=False)
        report=run/'provenance/autodrive_summary.json'
        s=json.loads(report.read_text()) if report.exists() else dict(failure='No summary')
        result=dict(trial=i,config=config,recording=str(run.resolve()),
                    **{k:s.get(k) for k in ('complete_lap','emulator_seconds','grass_frame_fraction','failure')})
        boundary=run/'provenance/restore_boundary.json'
        result['restore_boundary']=json.loads(boundary.read_text()) if boundary.exists() else None
        results.append(result);print(json.dumps(result),flush=True)
        (a.output/'results.json').write_text(json.dumps(results,indent=2))
    good=[r for r in results if r['complete_lap']]
    if good:
        best=min(good,key=lambda r:(r['grass_frame_fraction'],r['emulator_seconds']))
        (a.output/'best_config.json').write_text(json.dumps(best['config'],indent=2))
        print('Selected best config: '+str(a.output/'best_config.json'),flush=True)
    return 0 if good else 1


if __name__=='__main__': raise SystemExit(main())
