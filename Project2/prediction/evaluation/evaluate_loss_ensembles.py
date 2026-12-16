"""Secondary fit-only check of fixed ensembles from a completed loss study.

Uses saved native predictions; component images have already been inferred from
the current frame and action. Targets participate only in scoring, never blending.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse
import copy
import shutil
import numpy as np
import torch

from Project2.SupervisedLearning.src import model as policy_model
from Project2.prediction.src.predictor_training import read_json, write_json, sha256, load_pairs
from Project2.prediction.src.predictor_evaluation import audit_pairs, uint8_metrics, summarize, figures, write_report
from Project2.prediction.src.prediction_ensemble import combine_uint8_predictions


@torch.inference_mode()
def run(root):
    root = root.resolve()
    experiment, plan = read_json(root/'experiment.json'), read_json(root/'ensemble_plan.json')
    if experiment['status'] != 'complete': raise ValueError('Complete all registered individual trials first')
    rows, _ = load_pairs([Path(experiment['data'])], fit_only=True)
    if {r['split'] for r in rows} != {'train'}: raise ValueError('This secondary study is train-only')
    audit_pairs([Path(experiment['data'])], rows)
    torch.set_num_threads(4)
    original = read_json(root/f"baseline_seed{plan['seeds'][0]}/premetrics/report.json")
    policy, masks, _ = policy_model.load_checkpoint(original['policy_checkpoint'], 'cpu')
    for p in policy.parameters(): p.requires_grad_(False)
    def actions(frames):
        return np.asarray(masks)[policy_model.logits_on_frames(policy, frames).argmax(1).numpy()].tolist()
    baseline_records = read_json(root/f"baseline_seed{plan['seeds'][0]}/premetrics/per_sample.json")
    expected_ids = [r['anchor_id'] for r in baseline_records]
    if expected_ids != [r['anchor_id'] for r in rows]: raise ValueError('Dataset order differs')
    reference = np.stack([r['y'] for r in rows])
    if actions(reference) != [r['v8_true_future'] for r in baseline_records]:
        raise ValueError('CPU real-frame policy actions differ; do not mix evaluator modes')
    if actions(np.stack([r['x'] for r in rows])) != [r['copy_current']['v8_action'] for r in baseline_records]:
        raise ValueError('CPU baseline actions differ')
    if sha256(original['policy_checkpoint']) != original['checkpoint_hashes']['policy']:
        raise ValueError('Frozen policy changed')
    output = root/'ensembles'
    output.mkdir(exist_ok=False)
    (output/'source').mkdir()
    for source in (Path(__file__), Path(__file__).parent.parent/'src/prediction_ensemble.py',
                   Path(__file__).parent.parent/'src/predictor_selection.py',
                   Path(__file__).parent.parent/'src/predictor_evaluation.py'):
        shutil.copy2(source,output/'source'/source.name)
    results=[]
    for name in plan['variants']:
        members, provenance = [], []
        for seed in plan['seeds']:
            directory=root/f'{name}_seed{seed}'
            source=directory/'premetrics/predictions.npz'
            with np.load(source, allow_pickle=False) as data:
                if data['anchor_id'].tolist()!=expected_ids: raise ValueError('Member sample mismatch')
                members.append(data['predicted'].copy())
            provenance.append(dict(checkpoint=str(directory/'best.pt'), checkpoint_sha256=sha256(directory/'best.pt'),
                                   predictions_sha256=sha256(source)))
        for rule in plan['rules']:
            images = combine_uint8_predictions(np.stack(members), rule)
            predicted_actions = actions(images)
            records = copy.deepcopy(baseline_records)
            for start in range(0,len(rows),8):
                metrics=uint8_metrics(torch.from_numpy(images[start:start+8]).float()[:,None],
                                      torch.from_numpy(reference[start:start+8]).float()[:,None])
                current=uint8_metrics(torch.from_numpy(np.stack([r['x'] for r in rows[start:start+8]])).float()[:,None],
                                      torch.from_numpy(reference[start:start+8]).float()[:,None])
                for i in range(start,min(start+8,len(rows))):
                    records[i]['predictor']={**{k:float(v[i-start]) for k,v in metrics.items()},'v8_action':predicted_actions[i]}
                    records[i]['copy_current'].update({k:float(v[i-start]) for k,v in current.items()})
            directory=output/f'{name}_{rule}'
            directory.mkdir()
            report=copy.deepcopy(original)
            report.update(mode=f'TRAIN diagnostic: three-model {rule} ensemble', held_out=False, acceptance_ready=False,
                          overall=summarize(records), per_race={'race01':summarize(records)},
                          ensemble=dict(rule=rule,members=provenance,inference_model_count=len(members)),
                          device='cpu', note='Same 56 training pairs, no generalization claim; three forward passes per input.')
            for key in ('predictor_checkpoint','training_run','fitting_races'): report.pop(key,None)
            report['checkpoint_hashes']={'policy':original['checkpoint_hashes']['policy']}
            report['cases']=figures(directory, rows, records, images)
            write_json(directory/'report.json',report)
            write_json(directory/'per_sample.json',records)
            np.savez_compressed(directory/'predictions.npz',predicted=images,anchor_id=np.asarray(expected_ids))
            write_report(directory,report)
            results.append(dict(variant=name, rule=rule, overall=report['overall']))
            print(name,rule,report['overall']['predictor']['policy'],flush=True)
    plan.update(status='complete',results=results)
    if sha256(original['policy_checkpoint']) != original['checkpoint_hashes']['policy']:
        raise ValueError('Policy checkpoint changed during ensemble evaluation')
    write_json(root/'ensemble_results.json',plan)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    run(parser.parse_args().directory)
