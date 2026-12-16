"""Causal RGB-road history -> future command segments and steering duty.

No lap/checkpoint/speed RAM, teacher action, or future image enters the features.
Labels are demonstrations, not optimal commands. Time is in emulator frames.
"""
from collections import deque
from pathlib import Path
import json
import numpy as np
import torch
from torch import nn

ROWS=tuple(range(84,145,4))
HISTORY=(16,8,0)
HORIZONS=tuple(range(0,61,4))
NAMES=('straight','left','right')
FORMAT='visual_command_forecast_v1'


def features(perception):
    rows={r['y']:r for r in perception.get('rows',[])}
    values=[]
    for y in ROWS:
        r=rows.get(y)
        values.extend([np.clip((r['centre']-120)/120,-3,3),
                       np.clip(r['half_width']/120,0,2),
                       float('left' in r),float('right' in r)] if r else [0,0,0,0])
    return np.asarray(values,dtype=np.float32)


def turn_segments(records,max_gap=12,min_pulses=2):
    """Join same-direction pulses across short neutral gaps, never across opposites."""
    groups=[]
    for r in records:
        direction={33:1,17:2}.get(r['mask'],0)
        if not direction: continue
        frame=int(r['frame'])
        if groups and groups[-1]['direction']==direction and frame-groups[-1]['end_frame']<=max_gap:
            groups[-1]['end_frame']=frame+4;groups[-1]['pulses']+=1
        else:
            groups.append(dict(start_frame=frame,end_frame=frame+4,direction=direction,pulses=1))
    return [g for g in groups if g['pulses']>=min_pulses]


def load_demonstration(path):
    from .recording_archive import verify_archive,sha256
    path=Path(path)
    integrity=verify_archive(path)
    if not integrity['passed']: raise ValueError(f'Archive integrity failed: {integrity["failures"][:3]}')
    manifest=json.loads((path/'recording.json').read_text(encoding='utf-8'))
    if manifest.get('control_source',{}).get('split')=='test':
        raise ValueError('Reserved test recordings cannot be used for this development experiment')
    if manifest.get('control_source',{}).get('command_execute'):
        raise ValueError('Learned-policy rollouts are evaluations, not teacher demonstrations')
    if manifest.get('control_source',{}).get('road_tracker'):
        raise ValueError('Tracked-road features need their own model schema; legacy Command training expects raw image features')
    report=json.loads((path/'lap_report.json').read_text(encoding='utf-8'))
    if not (report.get('complete_lap') or report.get('complete_race')):
        raise ValueError(f'Incomplete demonstration: {path}')
    source=path/'provenance/road_decisions.jsonl'
    records=[json.loads(line) for line in source.read_text(encoding='utf-8').splitlines()]
    records=[r for r in records if report['start_frame']<=r['frame']<report['end_frame']]
    if not records or any(b['frame']-a['frame']!=4 for a,b in zip(records,records[1:])):
        raise ValueError('Demonstration decisions must be continuous at four-frame cadence')
    group=manifest.get('control_source',{}).get('split_group',manifest['parent_race_id'])
    return records,dict(path=str(path.resolve()),group=group,sha256=sha256(source),
                       complete=True,grass_fraction=report.get('grass_frame_fraction'))


def examples(records):
    groups=turn_segments(records)
    frames=np.asarray([r['frame'] for r in records])
    labels=np.zeros(len(records),dtype=np.int64)
    for g in groups: labels[(frames>=g['start_frame'])&(frames<g['end_frame'])]=g['direction']
    x=np.stack([features(r['perception']) for r in records])
    u=np.asarray([r['u'] for r in records],dtype=np.float32)
    indices=np.arange(max(HISTORY)//4,len(records)-max(HORIZONS)//4)
    if not len(indices): raise ValueError('Too few frames for causal history and future targets')
    inputs=np.stack([np.concatenate([x[i-h//4] for h in HISTORY]) for i in indices])
    targets=np.stack([labels[i+np.asarray(HORIZONS)//4] for i in indices])
    duties=np.stack([u[i+np.asarray(HORIZONS)//4] for i in indices])
    return inputs,targets,duties,frames[indices],groups


class CommandNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.body=nn.Sequential(nn.Linear(len(ROWS)*4*len(HISTORY),96),nn.ReLU(),
                                nn.Linear(96,64),nn.ReLU())
        self.direction=nn.Linear(64,len(HORIZONS)*3)
        self.duty=nn.Linear(64,len(HORIZONS))

    def forward(self,x):
        h=self.body(x)
        return self.direction(h).reshape(-1,len(HORIZONS),3),torch.tanh(self.duty(h))


def classification_metrics(target,pred):
    matrix=np.zeros((3,3),dtype=int)
    np.add.at(matrix,(target.ravel(),pred.ravel()),1)
    recall=np.divide(matrix.diagonal(),matrix.sum(1),out=np.zeros(3,dtype=float),where=matrix.sum(1)>0)
    present=matrix.sum(1)>0
    return dict(accuracy=float(np.mean(target==pred)),balanced_accuracy=float(recall[present].mean()),
                recall=dict(zip(NAMES,recall.tolist())),confusion=matrix.tolist())


def metrics(y,prob,u,pred_u):
    pred=prob.argmax(-1)
    return dict(by_horizon={str(h):classification_metrics(y[:,i],pred[:,i]) for i,h in enumerate(HORIZONS)},
                mean_balanced_accuracy=float(np.mean([classification_metrics(y[:,i],pred[:,i])['balanced_accuracy'] for i in range(len(HORIZONS))])),
                duty_mae=float(np.abs(u-pred_u).mean()))


def describe(prob,duties,fps=59.7275,threshold=.55):
    labels=np.asarray(prob).argmax(-1)
    best=np.asarray(prob).max(-1)
    current=int(labels[0])
    result=dict(current=NAMES[current],current_confidence=float(best[0]),
                current_u=float(duties[0]),horizon_frames=60,forecast=None,
                probabilities=np.asarray(prob).tolist(),steering_duties=np.asarray(duties).tolist())
    for i in range(len(HORIZONS)-1):
        if labels[i] and labels[i]==labels[i+1] and min(best[i:i+2])>=threshold:
            j=i+2
            while j<len(HORIZONS) and labels[j]==labels[i] and best[j]>=threshold: j+=1
            end=HORIZONS[j] if j<len(HORIZONS) else HORIZONS[-1]
            result['forecast']=dict(command=NAMES[int(labels[i])],in_frames=HORIZONS[i],
                in_seconds=HORIZONS[i]/fps,duration_seconds=(end-HORIZONS[i])/fps,
                duration_censored=j==len(HORIZONS),confidence=float(best[i:j].mean()))
            break
    return result


class Forecaster:
    def __init__(self,path):
        state=torch.load(path,map_location='cpu',weights_only=True)
        if state['format']!=FORMAT: raise ValueError('Unsupported command model')
        if state['history']!=list(HISTORY) or state['horizons']!=list(HORIZONS): raise ValueError('Model timing mismatch')
        self.net=CommandNet();self.net.load_state_dict(state['weights']);self.net.eval()
        torch.set_num_threads(2)
        self.mean=np.asarray(state['mean'],np.float32);self.scale=np.asarray(state['scale'],np.float32)
        self.history=deque(maxlen=max(HISTORY)//4+1)
        self.previous_frame=None

    def update(self,perception,frame):
        if self.previous_frame is not None and frame-self.previous_frame!=4: self.history.clear()
        self.previous_frame=frame;self.history.append(features(perception))
        if len(self.history)<self.history.maxlen or not perception.get('fresh'):
            return dict(ready=False,reason='history_warmup_or_road_missing')
        x=np.concatenate([self.history[-1-h//4] for h in HISTORY])
        with torch.no_grad():
            logits,duty=self.net(torch.from_numpy((x-self.mean)/self.scale)[None])
            prob=logits.softmax(-1)[0].numpy();u=duty[0].numpy()
        return dict(ready=True,**describe(prob,u))
