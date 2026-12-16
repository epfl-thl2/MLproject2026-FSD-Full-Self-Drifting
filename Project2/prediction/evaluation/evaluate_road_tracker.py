"""Causal replay, explicit boundary-dropout tests and local visual comparison."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import argparse,json,os,time
import numpy as np
from PIL import Image
from Project2.prediction.src import road_tracker as rt,road_edges,bev
from Project2.prediction.src.recording_archive import verify_archive,sha256


def evaluate(args):
    verified=verify_archive(args.recording)
    if not verified['passed']:raise ValueError('Damaged source archive')
    args.output.mkdir(parents=True,exist_ok=False)
    width=json.loads(args.widths.read_text())['half_widths']
    config=rt.TrackerConfig(**(json.loads(args.config.read_text()) if args.config else {}))
    cache=None
    if args.motion_cache:
        cached_report=json.loads((args.motion_cache/'report.json').read_text())
        if cached_report['source_integrity_sha256']!=sha256(args.recording/'integrity.json'):
            raise ValueError('Motion cache belongs to another archive')
        for key in ('fast_motion','motion_cost_limit'):
            if cached_report['config'].get(key,getattr(rt.TrackerConfig(),key))!=getattr(config,key):
                raise ValueError('Motion cache uses different motion settings')
        cache={r['frame']:r['tracked']['tracking']['motion'] for r in json.loads((args.motion_cache/'replay.json').read_text())}
    normal=rt.RoadTracker(config,width,84);drop=rt.RoadTracker(config,width,84)
    files=sorted((args.recording/'frames').glob('frame_*.png'))
    files=[p for p in files if int(p.stem.split('_')[-1])>=args.start][::4][:args.decisions]
    rows=[];previous=None;motion_estimator=rt.VisualMotion(config.motion_cost_limit,config.fast_motion);errors=[]
    for index,path in enumerate(files):
        frame=int(path.stem.split('_')[-1]);rgb=np.asarray(Image.open(path).convert('RGB'))
        motion=cache[frame] if cache is not None else (motion_estimator.estimate(previous,rgb,4) if previous is not None else dict(valid=False,mode='reset',d_lat=0.,d_fwd=0.,d_yaw=0.))
        previous=rgb
        raw=road_edges.control_observation(rgb,width,lookahead_row=84)
        tracked=normal.update(rgb,frame,observation=raw,motion=motion)
        hidden=index%16 in (8,9,10,11)
        masked=dict(raw,rows=[],points=[],fresh=False,recovery_direction=None) if hidden else raw
        recovered=drop.update(rgb,frame,observation=masked,motion=motion)
        if hidden and recovered['fresh']:
            pts=[r for r in raw['rows'] if 'left' in r and 'right' in r]
            if len(pts)>=2:
                f=[];x=[]
                for r in pts:
                    a,b=bev.screen_to_ground((r['left']+r['right'])/2,r['y']);x.append(a);f.append(b)
                target_x,target_f=recovered['tracking']['target_ground']
                ref=rt.interpolate(f,x,np.array([target_f]))[0]
                if np.isfinite(ref):errors.append(abs(float(target_x-ref)))
        image=Path(os.path.relpath(path,args.output)).as_posix()
        rows.append(dict(frame=frame,image=image,raw=raw,tracked=tracked,dropout=hidden,recovered=recovered))
        if index%20==0:print(f'replayed {index+1}/{len(files)} frame={frame}',flush=True)
    def jumps(name):
        vals=[r[name]['target_offset'] if r[name]['fresh'] else None for r in rows]
        return [abs(b-a) for a,b in zip(vals,vals[1:]) if a is not None and b is not None]
    def percentile(values,q):return float(np.percentile(values,q)) if values else None
    hidden=[r for r in rows if r['dropout']]
    times=[r['tracked']['tracking']['motion'].get('elapsed_ms',0) for r in rows[1:]]
    report=dict(recording=str(args.recording.resolve()),source_integrity_sha256=sha256(args.recording/'integrity.json'),
        config=vars(config),decisions=len(rows),raw_available=sum(r['raw']['fresh'] for r in rows),
        tracked_available=sum(r['tracked']['fresh'] for r in rows),motion_valid=sum(r['tracked']['tracking']['motion'].get('valid',False) for r in rows),
        offset_jump_p95=dict(raw=percentile(jumps('raw'),95),tracked=percentile(jumps('tracked'),95)),
        synthetic_dropout=dict(hidden_decisions=len(hidden),hidden_emulator_frames=len(hidden)*4,
             recovered_decisions=sum(r['recovered']['fresh'] for r in hidden),
             compared_double_edge_targets=len(errors),median_error_su=percentile(errors,50),p95_error_su=percentile(errors,95),
             method='Hide boundary observations for 16 frames every 64; original RGB remains available to visual motion. Reference is withheld two-edge detector, not human truth.'),
        motion_latency_ms=dict(median=percentile(times,50),p95=percentile(times,95),cached=cache is not None),
        scope='Development clips; continuity/availability proxies do not prove accurate boundaries or successful closed-loop driving')
    (args.output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (args.output/'replay.json').write_text(json.dumps(rows),encoding='utf-8')
    data=json.dumps(rows).replace('</','<\\/')
    html='''<!doctype html><meta charset="utf-8"><title>Temporal road tracking</title><style>
body{font:18px system-ui;color:#e5edf7;background:#101827;margin:24px}canvas{width:720px;height:480px;image-rendering:pixelated}input{width:720px}pre{white-space:pre-wrap}</style>
<h1>车周围道路跟踪</h1><p>青色：当前检测中点　黄色：融合后的道路　紫色：人为隐藏观测后的道路</p>
<canvas id="view" width="240" height="160"></canvas><p><button id="play">播放 / 暂停</button></p><input id="slider" type="range" min="0" value="0"><pre id="info"></pre>
<script>const rows=@DATA@,slider=document.getElementById('slider'),ctx=document.getElementById('view').getContext('2d');slider.max=rows.length-1;let playing=false,serial=0;
function render(){let n=++serial,r=rows[+slider.value],im=new Image;im.onload=()=>{if(n!==serial)return;ctx.drawImage(im,0,0);
for(const [key,color] of [['raw','#43e9ff'],['tracked','#fbbf24'],['recovered','#d946ef']]){ctx.fillStyle=color;for(const p of r[key].rows){ctx.fillRect(p.centre-1,p.y-1,2,2)}}};im.src=r.image;
document.getElementById('info').textContent='帧 '+r.frame+'　隐藏观测：'+r.dropout+'\\n跟踪：'+r.tracked.tracking.mode+'　运动可靠：'+r.tracked.tracking.motion.valid+'\\n历史年龄：'+(r.tracked.tracking.target_age_frames??'—')+' 帧';}
slider.oninput=render;document.getElementById('play').onclick=()=>playing=!playing;setInterval(()=>{if(playing){slider.value=(+slider.value+1)%rows.length;render()}},67);render();</script>'''
    (args.output/'viewer.html').write_text(html.replace('@DATA@',data),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recording',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--start',type=int,default=0);p.add_argument('--decisions',type=int,default=80);p.add_argument('--config',type=Path)
    p.add_argument('--motion-cache',type=Path,help='Reuse image-only motion from the same verified archive/frame range')
    p.add_argument('--widths',type=Path,default=Path(__file__).parent.parent/'examples/road_follow_widths.json')
    a=p.parse_args()
    if a.decisions<1:p.error('decisions must be positive')
    evaluate(a)
