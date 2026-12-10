#!/bin/zsh
cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
set -u
PY=../../.venv/bin/python
CKPT=checkpoints/bc_stage4_combined.pt
MANIFEST=log/baseline/eval_states_manifest.json

# 20 controlled normal-start conditions, split into 4 segments of 5.
for seg in 0 1 2 3; do
  echo "=== START normal seg $seg $(date) ==="
  $PY - <<PYEOF
import json
from pathlib import Path
m=json.loads(Path('$MANIFEST').read_text())
conds=m['conditions'][$seg*5:($seg+1)*5]
out={'schema':m['schema'],'base_state':m['base_state'],'base_state_sha256':m['base_state_sha256'],
     'condition_count':len(conds),'conditions':conds}
Path('stage4/cases/normal_seg_$seg.json').write_text(json.dumps(out,indent=2))
print('segment', $seg, [c['condition_id'] for c in conds])
PYEOF
  $PY baseline_eval.py --checkpoint $CKPT --run-id stage4_normal_seg_$seg \
    --output-root log/stage4_regression/normal_seg_$seg \
    --no-reset --state-manifest stage4/cases/normal_seg_$seg.json \
    --batch-states-only --no-batch-normal \
    --auto-load-lua --no-wait --max-game-seconds 600 --max-wall-seconds 900
  echo "=== END normal seg $seg rc=$? $(date) ==="
done

$PY baseline_eval.py --report-only log/stage4_regression \
  --output-root log/stage4_regression/report
echo "=== ALL DONE $(date) ==="
