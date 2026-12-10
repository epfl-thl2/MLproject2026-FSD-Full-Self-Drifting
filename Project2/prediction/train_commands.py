"""Train a small visual-road-history command forecaster with separate recording groups."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import argparse
import json
import random
import shutil
import numpy as np
import torch
from Project2.prediction.src import command_forecast as cf
from Project2.prediction.src.recording_archive import sha256


def dataset(paths):
    arrays=[];sources=[];segments={}
    for path in paths:
        records,source=cf.load_demonstration(path)
        x,y,u,frames,groups=cf.examples(records)
        arrays.append((x,y,u));sources.append(source);segments[str(path)]=groups
    return tuple(np.concatenate([a[i] for a in arrays]) for i in range(3)),sources,segments


def validate_split(sources,validation):
    if {r['group'] for r in sources}&{r['group'] for r in validation}:
        raise ValueError('Train/validation share an initial-state/race group')
    if {r['sha256'] for r in sources}&{r['sha256'] for r in validation}:
        raise ValueError('Train/validation reuse identical decisions')


def train(args):
    torch.set_num_threads(2);torch.manual_seed(args.seed);np.random.seed(args.seed);random.seed(args.seed)
    (x,y,u),sources,segments=dataset(args.train)
    (vx,vy,vu),validation,vsegments=dataset(args.val)
    validate_split(sources,validation)
    args.output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(__file__,args.output/'train_source.py')
    shutil.copyfile(cf.__file__,args.output/'forecast_source.py')
    (args.output/'arguments.json').write_text(json.dumps(vars(args),default=str,indent=2))
    mean=x.mean(0);scale=np.maximum(x.std(0),.05)
    tx=torch.from_numpy((x-mean)/scale);tv=torch.from_numpy((vx-mean)/scale)
    ty=torch.from_numpy(y);tu=torch.from_numpy(u)
    counts=np.bincount(y.ravel(),minlength=3)
    weight=torch.tensor(np.clip(counts.sum()/np.maximum(counts,1)/3,.5,4),dtype=torch.float32)
    net=cf.CommandNet();optimizer=torch.optim.AdamW(net.parameters(),lr=.001,weight_decay=.01)
    criterion=torch.nn.CrossEntropyLoss(weight=weight)
    best=-1;history=[]
    for epoch in range(args.epochs):
        net.train();order=torch.randperm(len(x));losses=[]
        for ix in order.split(128):
            logits,duty=net(tx[ix]);loss=criterion(logits.reshape(-1,3),ty[ix].reshape(-1))+.5*torch.nn.functional.smooth_l1_loss(duty,tu[ix])
            optimizer.zero_grad();loss.backward();optimizer.step();losses.append(float(loss.detach()))
        if epoch%5==0 or epoch==args.epochs-1:
            net.eval()
            with torch.no_grad():
                logits,du=net(tv);prob=logits.softmax(-1).numpy();pred_u=du.numpy()
            result=cf.metrics(vy,prob,vu,pred_u);score=result['mean_balanced_accuracy']
            history.append(dict(epoch=epoch+1,loss=float(np.mean(losses)),validation=score))
            if score>best:
                best=score
                torch.save(dict(format=cf.FORMAT,weights=net.state_dict(),mean=mean.tolist(),scale=scale.tolist(),
                    history=list(cf.HISTORY),horizons=list(cf.HORIZONS),epoch=epoch+1),args.output/'model.pt')
                best_metrics=result
            if epoch%25==0: print(f'epoch={epoch+1} validation balanced accuracy={score:.3f}',flush=True)
    persistence=np.eye(3,dtype=np.float32)[np.repeat(vy[:,:1],len(cf.HORIZONS),axis=1)]
    report=dict(format=cf.FORMAT,train_samples=len(x),validation_samples=len(vx),train_sources=sources,
                validation_sources=validation,seed=args.seed,epochs=args.epochs,selected_validation=best_metrics,
                oracle_current_command_persistence=cf.metrics(vy,persistence,vu,np.repeat(vu[:,:1],len(cf.HORIZONS),axis=1)),
                scope='Development validation; demonstration imitation, not optimal policy or final independent test',
                inputs='Only current/past RGB-derived boundary centres, widths and visibility; no game RAM or action history',
                model_sha256=sha256(args.output/'model.pt'),history=history)
    (args.output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (args.output/'segments.json').write_text(json.dumps(dict(train=segments,validation=vsegments),indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('train_samples','validation_samples','selected_validation')},indent=2),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train',type=Path,nargs='+',required=True);p.add_argument('--val',type=Path,nargs='+',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--epochs',type=int,default=150);p.add_argument('--seed',type=int,default=2026)
    a=p.parse_args()
    if a.epochs<1: p.error('--epochs must be positive')
    train(a)


if __name__=='__main__': main()
