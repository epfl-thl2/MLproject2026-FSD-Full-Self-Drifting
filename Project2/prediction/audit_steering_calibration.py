"""Audit pulse timing, effective steering keys, speed bands and source files."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from Project2.prediction.src.recording_archive import sha256,verify_archive


def main():
    p=argparse.ArgumentParser();p.add_argument('recording',type=Path);a=p.parse_args();root=a.recording
    if (root/'integrity.json').exists():print(json.dumps(verify_archive(root),indent=2));return
    rows=[json.loads(s) for s in (root/'samples.jsonl').read_text().splitlines()]
    starts=[r for r in rows if r['type']=='start'];failures=[]
    for start in starts:
        spec=start['spec'];steps=[r for r in rows if r.get('case')==start['case'] and r['type']=='step']
        if len(steps)!=48:failures.append([start['case'],'step_count'])
        for i,r in enumerate(steps,1):
            s=r['sample'];expected=(16 if spec['direction']==1 else 32 if spec['direction']==-1 else 0) if i<=spec['frames'] else 0
            if s['frame']!=start['sample']['frame']+i:failures.append([start['case'],i,'frame_gap'])
            if not s['reads'] or any((q['mask']&48)!=expected for q in s['reads']):failures.append([start['case'],i,'input_reads'])
            if s['keys']&48!=expected:failures.append([start['case'],i,'effective_keys'])
            if s['terrain']==4:failures.append([start['case'],i,'grass'])
            if abs(s['speed']-spec['speed'])>60:failures.append([start['case'],i,'speed_band'])
    if len(starts)!=28 or not any(r['type']=='done' for r in rows):failures.append('incomplete')
    audit=dict(passed=not failures,cases=len(starts),steps=sum(r['type']=='step' for r in rows),failures=failures)
    (root/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    (root/'audit_steering_calibration.py').write_text(Path(__file__).read_text(encoding='utf-8'),encoding='utf-8')
    files={p.name:dict(sha256=sha256(p),bytes=p.stat().st_size) for p in sorted(root.iterdir()) if p.is_file() and p.name!='emulator.log'}
    (root/'integrity.json').write_text(json.dumps(dict(format='recording_integrity_v1',files=files,total_bytes=sum(r['bytes'] for r in files.values())),indent=2))
    print(json.dumps(dict(**audit,integrity=verify_archive(root)),indent=2))
    if failures:raise SystemExit(1)


if __name__=='__main__':main()
