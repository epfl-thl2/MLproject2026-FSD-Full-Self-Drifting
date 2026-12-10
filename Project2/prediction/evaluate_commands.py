"""Replay causal Command forecasts; export timing metrics and a local visual review."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import argparse
import json
import os
import numpy as np
import torch
from Project2.prediction.src import command_forecast as cf
from Project2.prediction.src.recording_archive import sha256


def evaluate(model,recording,output):
    records,source=cf.load_demonstration(recording)
    x,y,u,frames,segments=cf.examples(records)
    forecaster=cf.Forecaster(model)
    with torch.no_grad():
        logits,duties=forecaster.net(torch.from_numpy((x-forecaster.mean)/forecaster.scale))
        probabilities=logits.softmax(-1).numpy();duties=duties.numpy()
    output.mkdir(parents=True,exist_ok=False)
    hints=[];false_alerts=0;alerts=0;matched={}
    for i,frame in enumerate(frames):
        command=cf.describe(probabilities[i],duties[i]);hint=command['forecast']
        if hint and hint['in_frames']>0:
            alerts+=1;onset=int(frame)+hint['in_frames']
            candidates=[(j,g) for j,g in enumerate(segments)
                        if cf.NAMES[g['direction']]==hint['command'] and frame<g['start_frame']<=frame+60
                        and abs(g['start_frame']-onset)<=12]
            if candidates:
                j,g=min(candidates,key=lambda p:abs(p[1]['start_frame']-onset))
                matched.setdefault(j,[]).append((g['start_frame']-int(frame))/59.7275)
            else: false_alerts+=1
        image=recording/'frames'/f'frame_{frame:09d}.png'
        hints.append(dict(frame=int(frame),image=Path(os.path.relpath(image,output)).as_posix(),
                          truth=cf.NAMES[int(y[i,0])],**command))
    eligible=[j for j,g in enumerate(segments) if frames[0]+60<=g['start_frame']<=frames[-1]]
    report=dict(source=source,model_sha256=sha256(model),metrics=cf.metrics(y,probabilities,u,duties),
                timing=dict(eligible_turns=len(eligible),turns_with_advance_hint=sum(j in matched for j in eligible),
                            onset_tolerance_frames=12,minimum_history_frames=16,maximum_horizon_frames=60,
                            mean_earliest_lead_seconds=float(np.mean([max(matched[j]) for j in eligible if j in matched])) if any(j in matched for j in eligible) else None,
                            advance_hint_frames=alerts,unmatched_advance_hint_frames=false_alerts),
                scope='Development replay against controller demonstration segments, not true optimal commands or independent final test')
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (output/'forecasts.json').write_text(json.dumps(hints),encoding='utf-8')
    payload=json.dumps(hints,ensure_ascii=False).replace('</','<\\/')
    html='''<!doctype html><meta charset="utf-8"><title>Command forecast review</title>
<style>body{background:#101827;color:#ecf2ff;font:18px system-ui;margin:28px}img{width:720px;image-rendering:pixelated}input{width:720px}pre{white-space:pre-wrap}button{font-size:18px}</style>
<h1>提前 Command · 离线回放</h1><p>模型只读取当前与过去的道路特征。示范标签仅用于对照；分数未经校准。</p>
<img id="scene"><p><button id="play">播放 / 暂停</button> <span id="position"></span></p><input id="slider" type="range" min="0" value="0"><pre id="info"></pre>
<script>const rows=@DATA@;const slider=document.getElementById('slider');slider.max=rows.length-1;
const names={left:'左转',right:'右转',straight:'直行'};let playing=false;
function render(){const r=rows[+slider.value],f=r.forecast;document.getElementById('scene').src=r.image;
document.getElementById('position').textContent='帧 '+r.frame;
document.getElementById('info').textContent='示范操作段：'+names[r.truth]+'\\n模型当前建议：'+names[r.current]+'（'+(100*r.current_confidence).toFixed(0)+'%）\\n'+
(f?'预告：'+f.in_seconds.toFixed(2)+' 秒后'+names[f.command]+'；持续 '+f.duration_seconds.toFixed(2)+' 秒'+(f.duration_censored?'以上（预测窗口截断）':''):'未来一秒暂无高分转向提示');}
slider.oninput=render;document.getElementById('play').onclick=()=>playing=!playing;
setInterval(()=>{if(playing){slider.value=(+slider.value+1)%rows.length;render()}},67);render();</script>'''
    (output/'viewer.html').write_text(html.replace('@DATA@',payload),encoding='utf-8')
    print(json.dumps(report['timing'],indent=2),flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,required=True);p.add_argument('--recording',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();evaluate(a.model,a.recording,a.output)
