"""Replay the *same* recorded relative map through the causal curve smoother.

Motion comes from recorded image-only estimates, never telemetry. The comparison
isolates curve smoothing, without rerunning or retuning road detection.
"""
from pathlib import Path
import argparse
import copy
import json
import os
import shutil
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
from PIL import Image
from Project2.prediction.src import road_curve as rc, road_dashboard, bev
from Project2.prediction.src.recording_archive import verify_archive, sha256


def relative_rows(p):
    return sorted(p.get('map_rows',p['rows']),key=lambda r:r['ground_fwd'])


def spatial(rows):
    errors=[]
    for group in np.split(np.arange(len(rows)),np.flatnonzero(np.diff([r['ground_fwd'] for r in rows])>4650)+1):
        if len(group)<4:continue
        f=np.array([rows[i]['ground_fwd'] for i in group])
        x=np.array([rows[i]['ground_lat'] for i in group])
        errors.extend(np.abs(rc.third_difference(f,1500)@x).tolist())
    return errors


def temporal(previous,rows,motion):
    if not previous or not rows or not motion.get('valid'):return np.full(len(rows),np.nan)
    x,f=bev.warp_points(np.array([r['ground_lat'] for r in previous]),
                        np.array([r['ground_fwd'] for r in previous]),
                        motion['d_lat'],motion['d_fwd'],motion['d_yaw'])
    ref=rc.supported_interpolation(f,x,np.array([r['ground_fwd'] for r in rows]),4650)
    delta=np.array([r['ground_lat'] for r in rows])-ref
    return np.abs(delta)


def stats(values):
    return dict(n=len(values),median=float(np.median(values)) if values else None,
                p95=float(np.percentile(values,95)) if values else None)


def run(args):
    if args.replay:
        report=json.loads((args.replay/'report.json').read_text(encoding='utf-8'))
        recording=Path(report['recording'])
        if sha256(recording/'integrity.json')!=report['source_integrity_sha256']:
            raise ValueError('Replay source integrity mismatch')
        items=[]
        for r in json.loads((args.replay/'replay.json').read_text(encoding='utf-8')):
            items.append(dict(frame=r['frame'],perception=r['tracked'],image=(args.replay/r['image']).resolve()))
    else:
        recording=args.recording
        items=[]
        for line in (recording/'provenance/road_decisions.jsonl').read_text(encoding='utf-8').splitlines():
            r=json.loads(line)
            image=recording/'frames'/f"frame_{r['frame']:09d}.png"
            items.append(dict(frame=r['frame'],perception=r['perception'],image=image.resolve()))
    verified=verify_archive(recording)
    if not verified['passed']:raise ValueError('Damaged source archive')
    args.output.mkdir(parents=True,exist_ok=False)
    for p in (Path(__file__),Path(rc.__file__),Path(road_dashboard.__file__)):
        shutil.copyfile(p,args.output/p.name)
    curve=rc.TemporalRoadCurve()
    measurements={key:{name:[] for name in ('before','after')} for key in ('temporal_residual_su','turn_temporal_residual_su','spatial_third_difference_su')}
    previous={'before':[],'after':[]};last_frame=None;times=[];frames=[];max_corrections=[];deviations=[];changes=[]
    for item in items:
        p=copy.deepcopy(item['perception']);motion=dict(p['tracking']['motion'])
        if last_frame is None or item['frame']-last_frame!=4:curve.reset();previous={'before':[],'after':[]}
        last_frame=item['frame'];original=relative_rows(p)
        start=time.perf_counter()
        smoothed,info=curve.update(original,motion,p['tracking']['normal_half_width_su'],4,p['tracking'].get('reinitialized',False))
        times.append((time.perf_counter()-start)*1000)
        max_corrections.append(info['max_correction_su'])
        residuals={name:temporal(previous[name],rows,motion) for name,rows in [('before',original),('after',smoothed)]}
        paired=np.isfinite(residuals['before']) & np.isfinite(residuals['after'])
        for name,rows in [('before',original),('after',smoothed)]:
            residual=residuals[name][paired].tolist()
            measurements['temporal_residual_su'][name].extend(residual)
            if abs(motion.get('d_yaw',0))>=.04:measurements['turn_temporal_residual_su'][name].extend(residual)
            measurements['spatial_third_difference_su'][name].extend(spatial(rows))
            previous[name]=rows
        for a,b in zip(original,smoothed):
            changes.append(abs(a['ground_lat']-b['ground_lat']))
            if a['visibility']=='both' and a['age_frames']==0:
                deviations.append(abs(a['ground_lat']-b['ground_lat']))
        p['map_rows']=smoothed;p['tracking']['curve']=info
        frames.append(dict(frame=item['frame'],image=Path(os.path.relpath(item['image'],args.output)).as_posix(),
                           before=original,after=smoothed,motion=motion,curve=info,perception=p))
    summary=dict(source=str(recording.resolve()),source_integrity_sha256=sha256(recording/'integrity.json'),
                 input_sha256=sha256(args.replay/'replay.json' if args.replay else recording/'provenance/road_decisions.jsonl'),
                 temporal_comparison='Paired points supported in both curves; turning subset uses image-estimated |yaw| >= 0.04 radians per four frames.',
                 frames=len(frames),metrics={k:{n:stats(v) for n,v in pairs.items()} for k,pairs in measurements.items()},
                 curve_latency_ms=stats(times),correction_su=stats(changes),
                 current_double_edge_displacement_su=stats(deviations),
                 scope='Same recorded relative maps and image-only motion; development replay. Lower residual is continuity, NOT accuracy or closed-loop benefit. Double-edge displacement is a change from the old estimate, not error against truth.')
    (args.output/'report.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (args.output/'curves.json').write_text(json.dumps(frames),encoding='utf-8')
    # Select visible examples, including the largest correction for honest review.
    ordered=np.argsort(max_corrections)[::-1]
    rendered=0
    for index in ordered:
        r=frames[int(index)];path=args.output/r['image']
        if not path.exists():continue
        im=road_dashboard.overlay(Image.open(path),dict(perception=r['perception']))
        im.save(args.output/f"example_{r['frame']}.png")
        rendered+=1
        if rendered==3:break
    data=json.dumps(frames).replace('</','<\\/')
    page='''<!doctype html><meta charset="utf-8"><title>Relative road: temporal curve</title>
<style>body{background:#101827;color:#e5edf7;font:16px system-ui;margin:24px}canvas{border:1px solid #475569}#rgb{width:480px;height:320px;image-rendering:pixelated}input{width:820px}pre{white-space:pre-wrap}</style>
<h1>Relative 道路：运动对齐后的曲线平滑</h1>
<p>左：原图与采用的控制目标。右：灰色为原始 relative 点，黄色为当前曲线，紫色为带历史的曲线；暗蓝线为路宽推断带，并非真实边界。</p>
<canvas id="rgb" width="240" height="160"></canvas> <canvas id="map" width="340" height="320"></canvas>
<p><button id="play">播放 / 暂停</button> <span id="status"></span></p><input id="slider" type="range" min="0" value="0"><pre id="info"></pre>
<script>const frames=@DATA@,slider=document.getElementById('slider'),g=document.getElementById('rgb').getContext('2d'),m=document.getElementById('map').getContext('2d');slider.max=frames.length-1;let playing=false,serial=0;
const xy=p=>[170+p[0]*.004,302-p[1]*.004];const dot=(p,color,r=2)=>{let [x,y]=xy(p);m.fillStyle=color;m.beginPath();m.arc(x,y,r,0,7);m.fill()};
function render(){let r=frames[+slider.value],s=++serial,im=new Image;im.onload=()=>{if(s!==serial)return;g.drawImage(im,0,0);g.fillStyle='#fbbf24';for(let p of r.perception.rows)g.fillRect(p.centre-1,p.y-1,2,2)};im.src=r.image;
m.fillStyle='#101827';m.fillRect(0,0,340,320);m.strokeStyle='#334155';m.beginPath();m.moveTo(170,0);m.lineTo(170,302);m.stroke();
for(let p of r.before)dot([p.ground_lat,p.ground_fwd],'#64748b');let prev=null;
for(let p of r.after){let c=p.age_frames>0?'#c084fc':'#fbbf24';if(prev&&prev.curve_segment===p.curve_segment){for(let key of ['curve_left','curve_right','centre']){let a=key==='centre'?[prev.ground_lat,prev.ground_fwd]:prev[key],b=key==='centre'?[p.ground_lat,p.ground_fwd]:p[key];m.strokeStyle=key==='centre'?c:'#365a72';m.beginPath();m.moveTo(...xy(a));m.lineTo(...xy(b));m.stroke()}}dot([p.ground_lat,p.ground_fwd],c);prev=p}dot([0,0],'#fb7185',5);
document.getElementById('status').textContent='帧 '+r.frame;document.getElementById('info').textContent=JSON.stringify({curve:r.curve,motion:r.motion},null,2)}
slider.oninput=render;document.getElementById('play').onclick=()=>playing=!playing;setInterval(()=>{if(playing){slider.value=(+slider.value+1)%frames.length;render()}},67);render();</script>'''
    (args.output/'viewer.html').write_text(page.replace('@DATA@',data),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument('--replay',type=Path);source.add_argument('--recording',type=Path)
    p.add_argument('--output',type=Path,required=True)
    run(p.parse_args())
