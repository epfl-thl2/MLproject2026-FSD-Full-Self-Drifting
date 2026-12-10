"""Causal minimap localisation/preview replay on a verified recording."""
from pathlib import Path
import argparse,json,sys,os
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import numpy as np
from PIL import Image,ImageDraw
from Project2.prediction.src.minimap import CourseMap,MinimapTracker,marker_candidates
from Project2.prediction.src.recording_archive import verify_archive,sha256


def run(a):
    if not verify_archive(a.recording)['passed']:raise ValueError('Damaged recording')
    a.output.mkdir(parents=True,exist_ok=False)
    course=CourseMap(a.map);tracker=MinimapTracker(course);motions={}
    log=a.recording/'provenance/road_decisions.jsonl'
    if log.exists():
        for line in log.read_text(encoding='utf-8').splitlines():
            r=json.loads(line);motions[r['frame']]=r['perception'].get('tracking',{}).get('motion',{})
    files=[p for p in sorted((a.recording/'frames').glob('frame_*.png')) if int(p.stem.split('_')[-1])%4==0]
    rows=[];distance=[];forward=0;valid=0;delta=[];previous=None
    for p in files:
        frame=int(p.stem.split('_')[-1]);rgb=np.array(Image.open(p).convert('RGB'))
        result=tracker.update(rgb,frame,motions.get(frame))
        if result['valid']:
            valid+=1;target=result['preview'][7];forward+=target['fwd']>0
            distance.append(abs(result['cross_track_pixels']))
            if previous is not None:delta.append((result['s']-previous+course.length/2)%course.length-course.length/2)
            previous=result['s']
        rows.append(dict(frame=frame,image=Path(os.path.relpath(p,a.output)).as_posix(),minimap=result))
    report=dict(recording=str(a.recording.resolve()),map_sha256=sha256(a.map),source_integrity_sha256=sha256(a.recording/'integrity.json'),
                frames=len(rows),valid=valid,valid_fraction=valid/len(rows),forward_preview_fraction=forward/valid if valid else None,
                matched_distance_pixels_p95=float(np.percentile(distance,95)) if distance else None,
                cumulative_progress_laps=sum(delta)/course.length,visual_motion_frames=len(motions),
                scope='Detection availability and self-consistency, not ground-truth localisation accuracy; known-course calibration is explicit')
    (a.output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (a.output/'replay.json').write_text(json.dumps(rows),encoding='utf-8')
    data=json.dumps(rows).replace('</','<\\/');path=json.dumps(course.path.tolist())
    page='''<!doctype html><meta charset="utf-8"><title>Peach minimap preview</title><style>body{background:#101827;color:#e5edf7;font:18px system-ui;margin:24px}canvas{border:1px solid #475569}#rgb{width:720px;height:480px;image-rendering:pixelated}input{width:1050px}pre{white-space:pre-wrap}</style>
<h1>小地图定位与前方参考路线</h1><p>灰线：赛道先验；红点：玩家标记；黄色：前方参考路径；青色箭头：估计运动朝向。地图像素不等于精确道路位置。</p>
<canvas id="rgb" width="240" height="160"></canvas> <canvas id="map" width="324" height="480"></canvas><p><button id="play">播放 / 暂停</button></p><input id="slider" type="range" min="0" value="0"><pre id="info"></pre>
<script>const rows=@DATA@,path=@PATH@,slider=document.getElementById('slider'),g=document.getElementById('rgb').getContext('2d'),m=document.getElementById('map').getContext('2d');slider.max=rows.length-1;let playing=false,serial=0;const xy=p=>[20+p[0]*5,35+p[1]*5];function line(ps,color){m.strokeStyle=color;m.lineWidth=3;m.beginPath();ps.forEach((p,i)=>i?m.lineTo(...xy(p)):m.moveTo(...xy(p)));m.stroke()}
function render(){let r=rows[+slider.value],s=++serial,im=new Image;im.onload=()=>{if(s!==serial)return;g.drawImage(im,0,0)};im.src=r.image;m.fillStyle='#101827';m.fillRect(0,0,324,480);line([...path,path[0]],'#64748b');let p=r.minimap;if(p.valid){line(p.preview.map(x=>x.map),'#fbbf24');line([p.position,[p.position[0]+Math.cos(p.heading)*5,p.position[1]+Math.sin(p.heading)*5]],'#43e9ff');m.fillStyle='#fb7185';m.beginPath();m.arc(...xy(p.position),5,0,7);m.fill()}document.getElementById('info').textContent=JSON.stringify({frame:r.frame,...p,preview:undefined},null,2)}slider.oninput=render;document.getElementById('play').onclick=()=>playing=!playing;setInterval(()=>{if(playing){slider.value=(+slider.value+1)%rows.length;render()}},67);render();</script>'''
    (a.output/'viewer.html').write_text(page.replace('@DATA@',data).replace('@PATH@',path),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--recording',type=Path,required=True)
    p.add_argument('--map',type=Path,default=Path(__file__).parent.parent/'examples/peach_minimap.json');p.add_argument('--output',type=Path,required=True)
    run(p.parse_args())
