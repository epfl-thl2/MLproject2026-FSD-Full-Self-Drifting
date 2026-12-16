"""Predeclared TRAIN-fit study: HUD exclusion and local boundary-position proxy."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import argparse
import shutil
import numpy as np
from PIL import Image, ImageDraw
import torch
from Project2.prediction.src.predictor_training import load_pairs, read_json, write_json, sha256
from Project2.prediction.src.predictor_evaluation import audit_pairs
from Project2.prediction.src.boundary_supervision import SETTINGS, gameplay_mask, gradient_position_terms
from Project2.prediction.src.predictor_selection import policy_metrics, DEFAULT_POLICY
from Project2.SupervisedLearning.src import model as policy_model
from Project2.prediction.training.run_loss_ablation import ROOT, run_command, compact

VARIANTS = {'full_l1': ('full', 0), 'gameplay_l1': ('gameplay', 0),
            'gameplay_position': ('gameplay', .1)}


def run(args):
    torch.set_num_threads(4)
    rows, provenance = load_pairs([args.data], fit_only=True, allowed_splits={'train'}, boundary_supervision=True)
    evidence, reviews = audit_pairs([args.data], rows)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(__file__, output / Path(__file__).name)
    valid = gameplay_mask()
    targets = np.stack([r['y'] for r in rows])
    current = np.stack([r['x'] for r in rows])
    candidate = torch.from_numpy(np.stack([r['boundary_candidates'] for r in rows]))[:,None]
    target_tensor = torch.from_numpy(targets).float()[:,None] / 255
    counts = candidate.sum((1,2,3)).tolist()
    plan = dict(status='running', fit_only=True, held_out=False, acceptance_ready=False,
                seed=args.seed, epochs=args.epochs, variants=VARIANTS, settings=SETTINGS,
                selection='same valid-area training MAE every 10 epochs for all variants',
                supervision='True future RGB candidates; no semantic/manual boundary labels',
                candidate_pixels=dict(min=min(counts),max=max(counts),empty=sum(c==0 for c in counts)),
                provenance=provenance, raw_evidence=evidence, reviews=reviews, rows=[])
    write_json(output/'experiment.json', plan)
    selected = np.linspace(0,len(rows)-1,min(12,len(rows)),dtype=int).tolist()
    review = Image.new('RGB',(960,190*((len(selected)+1)//2)),'white')
    draw = ImageDraw.Draw(review)
    for k,i in enumerate(selected):
        r=rows[i]
        with Image.open(args.data/'raw'/r['anchor_id']/(r['branch_id']+'_target.png')) as im:
            rgb=np.array(im.convert('RGB'))
        overlay=rgb.copy()
        overlay[~valid] //= 4
        overlay[r['boundary_candidates']]=[255,0,255]
        x,y=k%2*480,k//2*190
        draw.text((x+3,y+3),r['anchor_id']+' | target / candidate boundaries',fill='black')
        review.paste(Image.fromarray(rgb),(x,y+24))
        review.paste(Image.fromarray(overlay),(x+240,y+24))
    review.save(output/'boundary_review.png')
    Image.fromarray(valid.astype(np.uint8)*255).save(output/'valid_area.png')
    np.savez_compressed(output/'boundary_candidates.npz', candidates=candidate[:,0].numpy(),
                        anchor_id=np.array([r['anchor_id'] for r in rows]))
    policy,masks,_=policy_model.load_checkpoint(DEFAULT_POLICY,'cpu')
    policy_hash=sha256(DEFAULT_POLICY)
    # Same outside-region current pixels for predicted AND true images. This
    # controls for arbitrary untrained HUD output, but is not a true future HUD.
    truth_composite=np.where(valid[None],targets,current)
    truth_actions=np.asarray(masks)[policy_model.logits_on_frames(policy,truth_composite).argmax(1).numpy()].tolist()
    raw_truth_actions=np.asarray(masks)[policy_model.logits_on_frames(policy,targets).argmax(1).numpy()].tolist()
    current_actions=np.asarray(masks)[policy_model.logits_on_frames(policy,current).argmax(1).numpy()].tolist()
    copy_raw_agreement=policy_metrics(raw_truth_actions,current_actions)['agreement']
    def measured(pred):
        pt=torch.from_numpy(pred.copy()).float()[:,None]/255
        position,strength,eligible=gradient_position_terms(pt,target_tensor,candidate)
        keep=eligible>0
        composite=np.where(valid[None],pred,current)
        actions=np.asarray(masks)[policy_model.logits_on_frames(policy,composite).argmax(1).numpy()].tolist()
        return dict(valid_mae_255=float(np.abs(pred.astype(float)-targets)[:,valid].mean()),
                    local_edge_position_proxy_px=float(position[keep].mean()) if keep.any() else None,
                    local_edge_strength_error=float(strength[keep].mean()) if keep.any() else None,
                    eligible_images=int(keep.sum()), eligible_profiles=int(eligible.sum()),
                    composite_policy=policy_metrics(truth_actions,actions)), composite
    plan['copy_current'],_=measured(current)
    predictions={}
    try:
        for name,(area,weight) in VARIANTS.items():
            directory=output/name
            print('START '+name,flush=True)
            run_command([sys.executable,str(ROOT/'Project2/prediction/training/train_predictor.py'),'--data',str(args.data.resolve()),
                         '--output',str(directory),'--fit-only','--epochs',str(args.epochs),'--seed',str(args.seed),
                         '--device',args.device,'--loss-area',area,'--boundary-weight',str(weight),
                         '--select-by','valid-mae'],output/(name+'_training.log'))
            run_command([sys.executable,str(ROOT/'Project2/prediction/evaluation/evaluate_predictor.py'),'--data',str(args.data.resolve()),
                         '--checkpoint',str(directory/'best.pt'),'--split','train','--diagnostic',
                         '--output',str(directory/'premetrics')],output/(name+'_evaluation.log'))
            with np.load(directory/'train/predictions.npz',allow_pickle=False) as data:
                if list(data['anchor_id']) != [r['anchor_id'] for r in rows] or list(data['masks']) != [r['mask'] for r in rows]:
                    raise ValueError('Prediction order mismatch')
                pred=np.clip(np.rint(data['predicted']*255),0,255).astype(np.uint8)
            metrics,composite=measured(pred)
            predictions[name]=composite
            report=read_json(directory/'premetrics/report.json')
            entry=dict(variant=name,**metrics,raw_full_frame=compact(report),
                       checkpoint_sha256=sha256(directory/'best.pt'),policy_sha256=report['checkpoint_hashes']['policy'],
                       best_epoch=read_json(directory/'metrics.json')['best_epoch'])
            np.savez_compressed(directory/'composite_predictions.npz',predicted=composite,
                                true_future=truth_composite,anchor_id=np.array([r['anchor_id'] for r in rows]))
            if sha256(DEFAULT_POLICY)!=policy_hash or entry['policy_sha256']!=policy_hash:
                raise ValueError('Frozen policy changed')
            plan['rows'].append(entry)
            write_json(output/'experiment.json',plan)
            print(entry,flush=True)
        lines=['# HUD exclusion and boundary-position proxy: TRAIN-fit diagnostic','',
               f'{len(rows)} pairs; one seed {args.seed}; {args.epochs} epochs; same valid-MAE selection.',
               'The local edge-distance proxy measures gradient distribution alignment near heuristic candidates, not semantic road-boundary accuracy.',
               'Composite policy protocol: both true and predicted images retain CURRENT pixels outside the valid region. Raw outputs are separately evaluated in experiment.json.', '',
               '| Variant | Valid MAE | Local edge proxy px | Composite agreement | Left | Right | Missed | Raw agreement |',
               '|---|---:|---:|---:|---:|---:|---:|---:|']
        for r in [dict(variant='copy_current',**plan['copy_current'],raw_full_frame=dict(agreement=copy_raw_agreement)),*plan['rows']]:
            p=r['composite_policy']
            lines.append(f"| {r['variant']} | {r['valid_mae_255']:.3f} | {r['local_edge_position_proxy_px']:.3f} | {p['agreement']:.2%} | "
                         f"{p['by_target_action']['A+Left']['agreement']:.2%} | {p['by_target_action']['A+Right']['agreement']:.2%} | {p['missed_turns']} | {r['raw_full_frame']['agreement']:.2%} |")
        (output/'comparison.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        canvas=Image.new('RGB',(1200,190*len(selected)),'white')
        draw=ImageDraw.Draw(canvas)
        for k,i in enumerate(selected):
            for j,(label,arr) in enumerate(zip(['Current','Future*',*VARIANTS],[current[i],truth_composite[i],*[predictions[n][i] for n in VARIANTS]])):
                draw.text((j*240+3,k*190+3),label+' | '+rows[i]['anchor_id'],fill='black')
                canvas.paste(Image.fromarray(arr).convert('RGB'),(j*240,k*190+24))
        canvas.save(output/'comparison.png')
        plan['status']='complete'
    except Exception as error:
        plan.update(status='failed',error=str(error))
        raise
    finally:
        write_json(output/'experiment.json',plan)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=ROOT/'Project2/prediction/prediction_data/lap01/a_only_retry01')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--seed',type=int,default=2026)
    parser.add_argument('--epochs',type=int,default=250)
    parser.add_argument('--device',choices=['cpu','cuda','auto'],default='auto')
    args=parser.parse_args()
    if args.epochs<=0: parser.error('epochs must be positive')
    run(args)
