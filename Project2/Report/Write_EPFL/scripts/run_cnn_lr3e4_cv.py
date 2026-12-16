"""Fast 6-fold whole-run CV for CNN BC at tuned lr=3e-4 (fixing lr=1e-3 dying-ReLU collapse)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[3]
SUP_DIR = ROOT / "SupervisedLearning"
OUT_DIR = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(SUP_DIR))

from src import dataset, model as bc_model  # noqa: E402
from run_offline_experiments import CLASS_MASKS, compute_bc_metrics, normalize_masks, set_seed  # noqa: E402


def main() -> None:
    t0 = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    runs = []
    for i in range(1, 13):
        r = dataset.load_run(SUP_DIR / "demonstrations" / f"run_{i:02d}.npz")
        runs.append({"id": f"run_{i:02d}", "frames": r.frames, "masks": normalize_masks(r.masks)})
    mask_to_idx = {m: i for i, m in enumerate(CLASS_MASKS)}

    def concat(idxs):
        return (
            np.concatenate([runs[i]["frames"] for i in idxs], axis=0),
            np.concatenate([runs[i]["masks"] for i in idxs], axis=0),
        )

    def train_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted: bool, seed: int, lr: float = 3e-4, epochs: int = 20):
        set_seed(seed)
        in_tr = np.isin(m_tr, CLASS_MASKS)
        y_tr = np.array([mask_to_idx[int(v)] for v in m_tr[in_tr]], dtype=np.int64)
        X_tr_t = torch.from_numpy(x_tr[in_tr])
        in_va = np.isin(m_va, CLASS_MASKS)
        y_va = np.array([mask_to_idx[int(v)] for v in m_va[in_va]], dtype=np.int64)
        X_va_t = torch.from_numpy(x_va[in_va])

        counts = np.bincount(y_tr, minlength=3).astype(np.float64)
        inv = 1.0 / counts
        w_t = torch.tensor(inv / np.mean(inv), dtype=torch.float32, device=device) if weighted else None

        net = bc_model.BehaviorCloningCNN(n_classes=3, dropout=0.05).to(device)
        opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-4)
        crit_tr = nn.CrossEntropyLoss(weight=w_t)
        crit_ev = nn.CrossEntropyLoss()
        loader = DataLoader(TensorDataset(X_tr_t, torch.from_numpy(y_tr)), batch_size=64, shuffle=True)

        best_score, best_state, best_ep = -1.0, None, 0
        history = []
        for ep in range(1, epochs + 1):
            net.train()
            lsum, n = 0.0, 0
            for bx, by in loader:
                bx = bx.to(device=device, dtype=torch.float32).div_(255.0).unsqueeze(1)
                by = by.to(device)
                opt.zero_grad(set_to_none=True)
                loss = crit_tr(net(bx), by)
                loss.backward()
                opt.step()
                lsum += float(loss.item()) * len(by)
                n += len(by)
            net.eval()
            va_logits = []
            with torch.inference_mode():
                for i in range(0, len(X_va_t), 128):
                    bx = X_va_t[i:i + 128].to(device=device, dtype=torch.float32).div_(255.0).unsqueeze(1)
                    va_logits.append(net(bx))
                va_t = torch.cat(va_logits, dim=0)
                va_loss = float(crit_ev(va_t, torch.from_numpy(y_va).to(device)).item())
                va_p = np.array(CLASS_MASKS)[va_t.argmax(1).cpu().numpy()]
            va_m = compute_bc_metrics(m_va[in_va], va_p)
            history.append({
                "epoch": ep,
                "train_loss": lsum / n,
                "val_loss": va_loss,
                "val_exact": va_m["exact_match"],
                "val_macro_recall": va_m["macro_recall"],
            })
            if va_m["macro_recall"] > best_score:
                best_score, best_ep = va_m["macro_recall"], ep
                best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}

        net.load_state_dict(best_state)
        net.eval()
        te_logits = []
        X_te_t = torch.from_numpy(x_te)
        with torch.inference_mode():
            for i in range(0, len(X_te_t), 128):
                bx = X_te_t[i:i + 128].to(device=device, dtype=torch.float32).div_(255.0).unsqueeze(1)
                te_logits.append(net(bx))
            te_p = np.array(CLASS_MASKS)[torch.cat(te_logits, dim=0).argmax(1).cpu().numpy()]
        return {"best_epoch": best_ep, "test": compute_bc_metrics(m_te, te_p), "history": history}

    folds = []
    for f in range(6):
        te_idx = [2 * f, 2 * f + 1]
        va_idx = [(2 * f + 2) % 12, (2 * f + 3) % 12]
        tr_idx = [i for i in range(12) if i not in te_idx and i not in va_idx]
        x_tr, m_tr = concat(tr_idx)
        x_va, m_va = concat(va_idx)
        x_te, m_te = concat(te_idx)
        unw = train_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted=False, seed=2026 + f, lr=3e-4, epochs=20)
        w = train_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted=True, seed=2026 + f, lr=3e-4, epochs=20)
        print(
            f"Fold {f}: CNN-Unw={unw['test']['exact_match']*100:.2f}/{unw['test']['macro_recall']*100:.2f}/{unw['test']['macro_f1']*100:.2f} | "
            f"CNN-W={w['test']['exact_match']*100:.2f}/{w['test']['macro_recall']*100:.2f}/{w['test']['macro_f1']*100:.2f}",
            flush=True,
        )
        folds.append({"fold": f, "test_runs": [runs[i]["id"] for i in te_idx], "cnn_unweighted": unw, "cnn_weighted": w})

    def summ(key):
        ex = [f[key]["test"]["exact_match"] for f in folds]
        mr = [f[key]["test"]["macro_recall"] for f in folds]
        mf = [f[key]["test"]["macro_f1"] for f in folds]
        ra = [f[key]["test"]["per_class_recall"]["1"] for f in folds]
        rr = [f[key]["test"]["per_class_recall"]["17"] for f in folds]
        rl = [f[key]["test"]["per_class_recall"]["33"] for f in folds]
        return {
            "exact_mean": float(np.mean(ex)), "exact_std": float(np.std(ex, ddof=1)),
            "macro_recall_mean": float(np.mean(mr)), "macro_recall_std": float(np.std(mr, ddof=1)),
            "macro_f1_mean": float(np.mean(mf)), "macro_f1_std": float(np.std(mf, ddof=1)),
            "recall_A_mean": float(np.mean(ra)), "recall_A_std": float(np.std(ra, ddof=1)),
            "recall_R_mean": float(np.mean(rr)), "recall_R_std": float(np.std(rr, ddof=1)),
            "recall_L_mean": float(np.mean(rl)), "recall_L_std": float(np.std(rl, ddof=1)),
        }

    out = {
        "lr": 3e-4,
        "runtime_seconds": round(time.perf_counter() - t0, 2),
        "summary": {"cnn_unweighted": summ("cnn_unweighted"), "cnn_weighted": summ("cnn_weighted")},
        "folds": folds,
    }
    p = OUT_DIR / "cnn_lr3e4_cv.json"
    p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("SUMMARY:", json.dumps(out["summary"], indent=2), flush=True)


if __name__ == "__main__":
    main()
