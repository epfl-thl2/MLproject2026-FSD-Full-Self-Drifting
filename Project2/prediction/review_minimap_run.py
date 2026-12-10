"""Export an inspectable replay of actual minimap decisions, without rerunning control."""
from pathlib import Path
import argparse,json,os,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from Project2.prediction.src.recording_archive import verify_archive,sha256


def run(recording,output):
    verified=verify_archive(recording)
    if not verified['passed']:raise ValueError('Damaged source archive')
    output.mkdir(parents=True,exist_ok=False)
    summary=json.loads((recording/'provenance/autodrive_summary.json').read_text(encoding='utf-8'))
    course=json.loads((recording/'provenance/minimap_asset.json').read_text(encoding='utf-8'))
    intervals=[(r['start_frame'],r['end_frame']) for r in summary.get('lap_reports',[]) if r.get('complete_lap')]
    rows=[];preview=None
    for line in (recording/'provenance/road_decisions.jsonl').read_text(encoding='utf-8').splitlines():
        d=json.loads(line);image=recording/'frames'/f"frame_{d['frame']:09d}.png"
        if summary.get('status')=='complete' and intervals and not any(start<=d['frame']<end for start,end in intervals):continue
        if not image.exists():continue # Countdown/pre-roll is not in the lap image archive.
        mini=dict(d['minimap']);mini.pop('course_path',None)
        rows.append(dict(frame=d['frame'],image=Path(os.path.relpath(image,output)).as_posix(),
                         minimap=mini,mask=d['mask'],u=d['u'],lap=d['lap'],cp=d['cp'],
                         mode=d['mode'],pid=d.get('pid',{}),rate_control=d.get('rate_control',{}),terrain=d.get('terrainType'),
                         local_reference=d.get('fusion',{}).get('reference_reason'),
                         steering_error=d.get('error'),near_offset=d.get('e_lat'),target_offset=d.get('target_offset'),
                         road_points=[dict(x=r['centre'],y=r['y']) for r in d.get('perception',{}).get('rows',[])] if d.get('fusion') else [],
                         control_target=d.get('perception',{}).get('control_target') if d.get('fusion') else None))
        if preview is None and mini.get('valid') and .12<=mini['progress']<=.18:preview=(image,d)
    if not rows:raise ValueError('No archived decision images')
    report=dict(archive=verified,source_integrity_sha256=sha256(recording/'integrity.json'),
                decisions=len(rows),summary=summary,
                scope='Replay of logged causal decisions. Terrain/lap telemetry is evaluation only. Not a new controller run.')
    (output/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    page='''<!doctype html><html lang="zh"><meta charset="utf-8"><title>小地图驾驶实跑回放</title>
<style>body{background:#101827;color:#e5edf7;font:17px system-ui;max-width:1120px;margin:24px auto}canvas{background:#101827;border:1px solid #475569}#rgb{width:720px;height:480px;image-rendering:pixelated}input{width:100%}button{padding:10px 20px;cursor:pointer}#keys span{display:inline-block;margin:8px 10px 8px 0;padding:8px 25px;background:#334155;border-radius:6px}#keys .on{background:#34d399;color:#06271e}pre{white-space:pre-wrap;line-height:1.7}</style>
<h1>小地图驾驶 · 实际决策回放</h1><p id="result"></p>
<p>灰线：RGB 小地图赛道先验；黄线：前方参考路线；红点：玩家标记；青线：估计朝向；空心圆：小地图预瞄点。局部道路主控时，实际转向目标显示在主画面。</p>
<canvas id="rgb" width="240" height="160"></canvas> <canvas id="map" width="324" height="480"></canvas>
<div id="keys"><span data-key="1">A</span><span data-key="32">←</span><span data-key="16">→</span></div>
<button id="play">播放 / 暂停</button> <label>速度 <select id="speed"><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option></select></label>
<p><input id="slider" type="range" min="0" value="0"></p><pre id="info"></pre>
<p>按键为该画面计算出的后续 4 帧指令；比赛进度和草地统计来自评估记录，不参与转向控制。已知赛道、固定倒计时起点的开发试验，不是新赛道泛化验证。</p>
<script>const rows=@ROWS@,path=@PATH@,summary=@SUMMARY@;
const slider=document.getElementById('slider'),g=document.getElementById('rgb').getContext('2d'),m=document.getElementById('map').getContext('2d');slider.max=rows.length-1;
document.getElementById('result').textContent=`${summary.status==='complete'?'完成':'未完成'} ${summary.target_laps} 圈；游戏内耗时 ${summary.emulator_seconds?.toFixed(2)??'—'} 秒；草地帧 ${(100*summary.grass_frame_fraction).toFixed(2)}%。`;
let playing=false,serial=0;const xy=p=>[25+p[0]*5,45+p[1]*5];
function line(ps,color,width=3){m.strokeStyle=color;m.lineWidth=width;m.beginPath();ps.forEach((p,i)=>i?m.lineTo(...xy(p)):m.moveTo(...xy(p)));m.stroke()}
function dot(p,color,fill=true){m.beginPath();m.arc(...xy(p),5,0,Math.PI*2);m.fillStyle=color;m.strokeStyle=color;fill?m.fill():m.stroke()}
function render(){let r=rows[+slider.value],s=++serial,im=new Image;im.onload=()=>{if(s!==serial)return;g.drawImage(im,0,0);g.fillStyle='#fbbf24';(r.road_points??[]).forEach(p=>g.fillRect(p.x-1,p.y-1,2,2));let t=r.control_target;if(t){g.strokeStyle='#fff176';g.beginPath();g.moveTo(120,140);g.lineTo(t.centre,t.y);g.stroke()}};im.src=r.image;m.clearRect(0,0,324,480);line([...path,path[0]],'#64748b');let p=r.minimap;
if(p.valid){line(p.preview.map(x=>x.map),'#fbbf24');line([p.position,[p.position[0]+Math.cos(p.heading)*5,p.position[1]+Math.sin(p.heading)*5]],'#43e9ff');dot(p.position,'#fb7185');if(p.target)dot(p.target,'#fff176',false)}
document.querySelectorAll('[data-key]').forEach(e=>e.className=r.mask&+e.dataset.key?'on':'');
const rate=r.rate_control??{},deg=v=>v==null?'—':(v*59.7275*180/Math.PI).toFixed(1);
const control=rate.active?`目标 / 观测 / 估计转速 ${deg(rate.desired_rate)} / ${deg(rate.measured_rate)} / ${deg(rate.estimated_rate)} °/秒\n目标转速 / 上限 u=${r.u.toFixed(3)} ｜ 前瞻 ${rate.lookahead.toFixed(0)} SU`:`转向 u=${r.u.toFixed(3)} ｜ 实际控制误差 ${r.steering_error?.toFixed(3)??'—'}`;
document.getElementById('info').textContent=`帧 ${r.frame} ｜ 第 ${r.lap+1} 圈 / CP ${r.cp} ｜ ${r.mode}\n${control}\n小地图匹配进度 ${p.valid?(100*p.progress).toFixed(1)+'%':'不可用'} ｜ 近处偏移 ${r.near_offset?.toFixed(3)??'—'} ｜ 原固定前瞻偏移 ${r.target_offset?.toFixed(3)??'—'}\n道路参考 ${r.local_reference??'小地图'} ｜ 地图方位差（参考） ${p.target_bearing_error?.toFixed(3)??'—'} rad\n图像估计速度 ${r.pid.visual_speed_su_per_frame?.toFixed(0)??'—'} SU/帧 ｜ 目标 ${r.pid.target_speed_su_per_frame?.toFixed(0)??'—'} ｜ A 占空比 ${((r.pid.throttle_duty??0)*100).toFixed(0)}%\n草地评估：${r.terrain===4?'是':'否'}`}
slider.oninput=render;document.getElementById('play').onclick=()=>playing=!playing;
setInterval(()=>{if(playing){slider.value=(+slider.value+(+document.getElementById('speed').value))%rows.length;render()}},4000/59.7275);render();</script></html>'''
    replacements={'@ROWS@':rows,'@PATH@':course['path'],'@SUMMARY@':{k:v for k,v in summary.items() if k!='source'}}
    for key,value in replacements.items():page=page.replace(key,json.dumps(value,ensure_ascii=False).replace('</','<\\/'))
    (output/'viewer.html').write_text(page,encoding='utf-8')
    if preview:
        from PIL import Image,ImageDraw
        from Project2.prediction.src.road_dashboard import overlay
        path,d=preview;im=Image.new('RGB',(720,530),'#101827')
        im.paste(overlay(Image.open(path),d),(0,0));draw=ImageDraw.Draw(im)
        draw.text((12,488),f"RECORDED RGB + LOGGED DECISION / frame {d['frame']} / u={d['u']:+.3f}",fill='white')
        key_names='+'.join(name for name,bit in [('A',1),('LEFT',32),('RIGHT',16)] if d['mask']&bit) or 'NONE'
        draw.text((12,508),f"Keys: {key_names} / Map route: yellow / Estimated heading: cyan / Re-rendered overlay",fill='#cbd5e1')
        im.save(output/'preview.png')
    print(json.dumps(dict(archive=verified,replayed_decisions=len(rows),viewer=str(output/'viewer.html')),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--recording',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.recording,a.output)
