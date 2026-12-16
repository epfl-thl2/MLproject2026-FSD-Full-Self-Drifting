"""Fast 6-fold whole-run CV for CNN BC at tuned lr=3e-4 (paired with the lr=1e-3 sweep)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[3]
SUP_DIR = ROOT / "SupervisedLearning"
OUT_DIR = ROOT / "artifacts" / "experiments"
sys.path.insert(0, str(SUP_DIR))

from src import dataset  # noqa: E402
from run_offline_experiments import normalize_masks, train_cnn_fold, summarize_folds, whole_run_folds  # noqa: E402


def main() -> None:
    t0 = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    runs = []
    for i in range(1, 13):
        r = dataset.load_run(SUP_DIR / "demonstrations" / f"run_{i:02d}.npz")
        runs.append({"id": f"run_{i:02d}", "frames": r.frames, "masks": normalize_masks(r.masks)})

    def concat(idxs):
        return (
            np.concatenate([runs[i]["frames"] for i in idxs], axis=0),
            np.concatenate([runs[i]["masks"] for i in idxs], axis=0),
        )

    folds = []
    for f, tr_idx, va_idx, te_idx in whole_run_folds():
        x_tr, m_tr = concat(tr_idx)
        x_va, m_va = concat(va_idx)
        x_te, m_te = concat(te_idx)
        unw = train_cnn_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted=False, seed=2026 + f, device=device, lr=3e-4, epochs=20)
        w = train_cnn_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted=True, seed=2026 + f, device=device, lr=3e-4, epochs=20)
        print(
            f"Fold {f}: CNN-Unw={unw['test']['exact_match']*100:.2f}/{unw['test']['macro_recall']*100:.2f}/{unw['test']['macro_f1']*100:.2f} | "
            f"CNN-W={w['test']['exact_match']*100:.2f}/{w['test']['macro_recall']*100:.2f}/{w['test']['macro_f1']*100:.2f}",
            flush=True,
        )
        folds.append({"fold": f, "test_runs": [runs[i]["id"] for i in te_idx], "cnn_unweighted": unw, "cnn_weighted": w})

    out = {
        "lr": 3e-4,
        "runtime_seconds": round(time.perf_counter() - t0, 2),
        "summary": {"cnn_unweighted": summarize_folds(folds, "cnn_unweighted"), "cnn_weighted": summarize_folds(folds, "cnn_weighted")},
        "folds": folds,
    }
    p = OUT_DIR / "cnn_lr3e4_cv.json"
    p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("SUMMARY:", json.dumps(out["summary"], indent=2), flush=True)


if __name__ == "__main__":
    main()
