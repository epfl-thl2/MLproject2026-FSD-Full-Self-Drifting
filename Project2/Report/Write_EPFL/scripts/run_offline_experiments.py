"""Automated offline verification and high-ROI experiments for the Project 2 report.

This script does NOT modify any existing checkpoints, logs, or datasets in
SupervisedLearning/. New results go to artifacts/experiments/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[3]
SUP_DIR = ROOT / "SupervisedLearning"
EVIDENCE = ROOT / "Report" / "evidence"
AUDIO_LOG_DIR = EVIDENCE / "audio"
OUT_DIR = ROOT / "artifacts" / "experiments"
OUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SUP_DIR))
from src import dataset, model as bc_model, state_head  # noqa: E402


CLASS_MASKS = [1, 17, 33]
PROTECT_BITS = 2 | 128 | 512  # B, Down, L


def normalize_masks(masks: np.ndarray) -> np.ndarray:
    return np.where((masks & PROTECT_BITS) != 0, masks, masks | 1)


def set_seed(seed: int) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def compute_bc_metrics(y_true_masks: np.ndarray, y_pred_masks: np.ndarray) -> dict:
    exact_match = float(np.mean(y_true_masks == y_pred_masks))
    in_vocab = np.isin(y_true_masks, CLASS_MASKS)
    yt = y_true_masks[in_vocab]
    yp = y_pred_masks[in_vocab]
    cm = confusion_matrix(yt, yp, labels=CLASS_MASKS)
    per_class_recall = []
    per_class_f1 = []
    for idx, m in enumerate(CLASS_MASKS):
        tp = int(cm[idx, idx])
        fn = int(cm[idx, :].sum() - tp)
        fp = int(cm[:, idx].sum() - tp)
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        per_class_recall.append(rec)
        per_class_f1.append(f1)
    return {
        "n_total": int(len(y_true_masks)),
        "n_in_vocab": int(in_vocab.sum()),
        "n_out_vocab": int((~in_vocab).sum()),
        "exact_match": exact_match,
        "exact_correct": int((y_true_masks == y_pred_masks).sum()),
        "macro_recall": float(np.mean(per_class_recall)),
        "macro_f1": float(np.mean(per_class_f1)),
        "per_class_recall": {str(m): r for m, r in zip(CLASS_MASKS, per_class_recall)},
        "per_class_f1": {str(m): f for m, f in zip(CLASS_MASKS, per_class_f1)},
        "confusion_matrix": cm.tolist(),
    }


def part1_eda_and_verification(device: torch.device) -> dict:
    print("[Part 1] EDA & canonical verification...")
    normal_paths = sorted((SUP_DIR / "demonstrations").glob("run_*.npz"))
    recovery_paths = sorted((SUP_DIR / "demonstrations").glob("recovery_*.npz"))

    # EDA on normal and recovery speeds + frame gaps + class distribution
    normal_speeds = []
    normal_speeds_after1s = []
    recovery_speeds = []
    frame_gaps_train = Counter()
    per_run_eda = []

    for p in normal_paths:
        with np.load(p, allow_pickle=False) as d:
            masks = normalize_masks(np.asarray(d["masks"], dtype=np.int64))
            speeds = np.asarray(d["speeds"], dtype=np.float32)
            ts = np.asarray(d["timestamps"], dtype=np.float32)
            fn = np.asarray(d["frame_numbers"], dtype=np.int64)
            normal_speeds.append(speeds)
            normal_speeds_after1s.append(speeds[ts >= 1.0])
            if p.stem in [f"run_{i:02d}" for i in range(1, 9)]:
                for g in np.diff(fn):
                    frame_gaps_train[int(g)] += 1
            counts = Counter(int(m) for m in masks)
            per_run_eda.append({
                "run": p.stem,
                "n": int(len(masks)),
                "A": counts.get(1, 0),
                "Right": counts.get(17, 0),
                "Left": counts.get(33, 0),
                "other": int(len(masks) - counts.get(1, 0) - counts.get(17, 0) - counts.get(33, 0)),
                "low_speed_pct_after1s": float(np.mean(speeds[ts >= 1.0] <= 250.0)),
            })

    for p in recovery_paths:
        with np.load(p, allow_pickle=False) as d:
            speeds = np.asarray(d["speeds"], dtype=np.float32)
            recovery_speeds.append(speeds)

    ns_after = np.concatenate(normal_speeds_after1s)
    rs_all = np.concatenate(recovery_speeds)
    eda = {
        "n_normal_runs": len(normal_paths),
        "n_recovery_runs": len(recovery_paths),
        "per_run": per_run_eda,
        "train_frame_gaps": {str(k): v for k, v in sorted(frame_gaps_train.items())},
        "speed_quantiles_normal_after1s": {
            "q05": float(np.quantile(ns_after, 0.05)),
            "q10": float(np.quantile(ns_after, 0.10)),
            "q25": float(np.quantile(ns_after, 0.25)),
            "median": float(np.quantile(ns_after, 0.50)),
            "q75": float(np.quantile(ns_after, 0.75)),
            "pct_le_250": float(np.mean(ns_after <= 250.0)),
        },
        "speed_quantiles_recovery": {
            "q05": float(np.quantile(rs_all, 0.05)),
            "q10": float(np.quantile(rs_all, 0.10)),
            "q25": float(np.quantile(rs_all, 0.25)),
            "median": float(np.quantile(rs_all, 0.50)),
            "q75": float(np.quantile(rs_all, 0.75)),
            "pct_le_250": float(np.mean(rs_all <= 250.0)),
        },
    }

    # Verify V8 on test runs (CUDA + CPU) and per-run breakdown
    test_runs = [dataset.load_run(SUP_DIR / "demonstrations" / f"run_{rid}.npz") for rid in ["11", "12"]]
    x_test = np.concatenate([r.frames for r in test_runs])
    m_test = normalize_masks(np.concatenate([r.masks for r in test_runs]))

    v8_verify = {}
    for dev_name in (["cuda", "cpu"] if torch.cuda.is_available() else ["cpu"]):
        v, masks_tbl, _ = bc_model.load_checkpoint(SUP_DIR / "checkpoints" / "bc_model_v8.pt", dev_name)
        v.eval()
        with torch.inference_mode():
            logits = torch.cat([
                v(b) for b in torch.tensor(x_test, dtype=torch.float32, device=dev_name).div(255.0)[:, None].split(64)
            ]).cpu().numpy()
        preds = np.array(masks_tbl)[logits.argmax(1)]
        v8_verify[dev_name] = compute_bc_metrics(m_test, preds)
        # per-run breakdown
        offset = 0
        v8_verify[dev_name]["per_run"] = {}
        for rid, r in zip(["run_11", "run_12"], test_runs):
            n = len(r.frames)
            v8_verify[dev_name]["per_run"][rid] = compute_bc_metrics(
                m_test[offset:offset + n], preds[offset:offset + n]
            )
            offset += n

    # Verify latency (single-frame inference)
    latency = {}
    for dev_name in (["cuda", "cpu"] if torch.cuda.is_available() else ["cpu"]):
        v, _, _ = bc_model.load_checkpoint(SUP_DIR / "checkpoints" / "bc_model_v8.pt", dev_name)
        v.eval()
        head, _ = state_head.load_state_head(SUP_DIR / "checkpoints" / "state_head_v2.pt", dev_name)
        head.eval()
        dummy = torch.rand(1, 1, 160, 240, device=dev_name)
        prev_feat = torch.zeros(1, 3072, device=dev_name)
        with torch.inference_mode():
            for _ in range(30):
                f = v.features(dummy)
                _ = v.classifier(f)
                _ = head(torch.cat([f, prev_feat], dim=1))
            if dev_name == "cuda":
                torch.cuda.synchronize()
            t_bc = []
            t_both = []
            for _ in range(200):
                t0 = time.perf_counter()
                f = v.features(dummy)
                _ = v.classifier(f)
                if dev_name == "cuda":
                    torch.cuda.synchronize()
                t1 = time.perf_counter()
                _ = head(torch.cat([f, prev_feat], dim=1))
                if dev_name == "cuda":
                    torch.cuda.synchronize()
                t2 = time.perf_counter()
                t_bc.append((t1 - t0) * 1000.0)
                t_both.append((t2 - t0) * 1000.0)
        latency[dev_name] = {
            "bc_ms_mean": float(np.mean(t_bc)),
            "bc_ms_std": float(np.std(t_bc)),
            "bc_plus_head_ms_mean": float(np.mean(t_both)),
            "bc_plus_head_ms_std": float(np.std(t_both)),
        }

    # Verify state_head_v2 threshold curve on val, full test, clean test
    v_cpu, _, _ = bc_model.load_checkpoint(SUP_DIR / "checkpoints" / "bc_model_v8.pt", device)
    v_cpu.eval()
    head_dev, _ = state_head.load_state_head(SUP_DIR / "checkpoints" / "state_head_v2.pt", device)
    head_dev.eval()

    def eval_state_runs(rids: list[str]) -> dict:
        ys_all, ps_all = [], []
        for rid in rids:
            with np.load(SUP_DIR / "demonstrations" / f"{rid}.npz", allow_pickle=False) as d:
                frames = np.asarray(d["frames"], dtype=np.uint8)
                speeds = np.asarray(d["speeds"], dtype=np.float32)
                ts = np.asarray(d["timestamps"], dtype=np.float32)
            core = speeds <= 250.0
            if not rid.startswith("recovery"):
                core &= ts >= 1.0
            y = np.convolve(core.astype(int), np.ones(9), mode="same") > 0
            feats = []
            with torch.inference_mode():
                for i in range(0, len(frames), 64):
                    b = torch.from_numpy(frames[i:i + 64]).to(device=device, dtype=torch.float32).div_(255.0)[:, None]
                    feats.append(v_cpu.features(b))
                f = torch.cat(feats, dim=0)
                f_prev = torch.cat([f[:1], f[:-1]], dim=0)
                # match float16 feature cache semantics
                x_pair = torch.cat([f, f_prev], dim=1).to(torch.float16).to(torch.float32)
                probs = head_dev(x_pair).softmax(1)[:, 1].cpu().numpy()
            ys_all.append(y.astype(int))
            ps_all.append(probs)
        y_vec = np.concatenate(ys_all)
        p_vec = np.concatenate(ps_all)
        ths = np.round(np.arange(0.05, 0.96, 0.05), 2)
        sweep = []
        for th in ths:
            pred = (p_vec >= th).astype(int)
            sweep.append({
                "th": float(th),
                "precision": float(precision_score(y_vec, pred, zero_division=0)),
                "recall": float(recall_score(y_vec, pred, zero_division=0)),
                "f1": float(f1_score(y_vec, pred, zero_division=0)),
            })
        pred_42 = (p_vec >= 0.42).astype(int)
        pred_80 = (p_vec >= 0.80).astype(int)
        return {
            "n": int(len(y_vec)),
            "positives": int(y_vec.sum()),
            "auroc": float(roc_auc_score(y_vec, p_vec)),
            "ap": float(average_precision_score(y_vec, p_vec)),
            "at_042": {
                "precision": float(precision_score(y_vec, pred_42, zero_division=0)),
                "recall": float(recall_score(y_vec, pred_42, zero_division=0)),
                "f1": float(f1_score(y_vec, pred_42, zero_division=0)),
            },
            "at_080": {
                "precision": float(precision_score(y_vec, pred_80, zero_division=0)),
                "recall": float(recall_score(y_vec, pred_80, zero_division=0)),
                "f1": float(f1_score(y_vec, pred_80, zero_division=0)),
            },
            "threshold_sweep": sweep,
        }

    state_verify = {
        "val": eval_state_runs(["run_09", "run_10", "recovery_06"]),
        "test_full": eval_state_runs(["run_11", "run_12", "recovery_07"]),
        "test_clean": eval_state_runs(["run_11", "run_12"]),
    }

    # Closed-loop & audio verification
    def read_jsonl(path: Path) -> list[dict]:
        with path.open(encoding="utf-8-sig") as f:
            return [json.loads(s) for s in f if s.strip()]

    closed_loop = {}
    for name in [
        "drive_20261129_215730", "drive_20261129_215925",
        "drive_20261204_122356", "v8_road_pd_pd_terrain",
        "v8_road_pd_fusion_2575", "v8_state_recover_2575",
        "v8_state_recover_2575_t90", "v8_state_recover_2575_cap",
    ]:
        rows = read_jsonl(EVIDENCE / "driving" / name / "decisions.jsonl")
        d = [r for r in rows if r.get("type") == "decision"]
        a = next(r for r in d if r["lap"] == 0)
        b = next(r for r in d if r["lap"] == 3)
        elapsed = (b["frame_end"] - a["frame_end"]) / 59.7275
        t4 = sum(r.get("terrainType") == 4 for r in d)
        closed_loop[name] = {
            "crossline_s": round(elapsed, 2),
            "terrain4": t4,
            "decisions": len(d),
            "last_place_zero_based": b["place"],
            "transitions": dict(Counter(r.get("state_transition") for r in d if r.get("state_transition"))),
        }

    audio_verify = {}
    for tag in ["all", "blind", "speech2", "tones"]:
        folder = AUDIO_LOG_DIR / f"p2_c_state_{tag}_60s"
        d = [r for r in read_jsonl(folder / "events.jsonl") if r.get("type") == "decision"]
        sp = [r for r in read_jsonl(folder / "speech_events.jsonl") if r.get("spoken")]
        total = hits = already = new = censored = 0
        for r in sp:
            key = {"Left": 32, "Right": 16}.get(r.get("text"))
            t = r.get("speech_start_wall_time")
            if key is None or t is None:
                continue
            before = [x for x in d if x["wall_time"] < t]
            after = [x for x in d if t <= x["wall_time"] <= t + 1.0]
            hit = any((int(x["player_mask"]) & 48) == key for x in after)
            held = (int(before[-1]["player_mask"]) & 48) == key if before else False
            total += 1
            hits += int(hit)
            already += int(held)
            new += int(hit and not held)
            censored += int(t + 1.0 > d[-1]["wall_time"])
        dur = d[-1]["wall_time"] - d[0]["wall_time"]
        audio_verify[tag] = {
            "duration_s": round(dur, 2),
            "decisions": len(d),
            "spoken": len(sp),
            "dir_total": total,
            "dir_hits": hits,
            "overlap_pct": round(100.0 * hits / total, 2) if total else 0.0,
            "already_held": already,
            "new_hits": new,
            "new_denom": total - already,
            "new_overlap_pct": round(100.0 * new / (total - already), 2) if (total - already) else 0.0,
            "censored": censored,
        }

    return {
        "eda": eda,
        "v8_verify": v8_verify,
        "latency": latency,
        "state_verify": state_verify,
        "closed_loop": closed_loop,
        "audio_verify": audio_verify,
    }


def whole_run_folds():
    """Test on each consecutive pair, validate on the next, train on the rest."""
    for f in range(6):
        te_idx = [2 * f, 2 * f + 1]
        va_idx = [(2 * f + 2) % 12, (2 * f + 3) % 12]
        tr_idx = [i for i in range(12) if i not in te_idx and i not in va_idx]
        yield f, tr_idx, va_idx, te_idx


def train_cnn_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted: bool, seed: int, *, device, lr=1e-3, epochs: int = 20):
    """Identical fold trainer for both learning rates. Select only by validation recall."""
    mask_to_idx = {m: i for i, m in enumerate(CLASS_MASKS)}
    set_seed(seed)
    in_tr = np.isin(m_tr, CLASS_MASKS)
    y_tr = np.array([mask_to_idx[int(v)] for v in m_tr[in_tr]], dtype=np.int64)
    X_tr_t = torch.from_numpy(x_tr[in_tr])  # uint8 to keep RAM light

    in_va = np.isin(m_va, CLASS_MASKS)
    y_va = np.array([mask_to_idx[int(v)] for v in m_va[in_va]], dtype=np.int64)
    X_va_t = torch.from_numpy(x_va[in_va])

    counts = np.bincount(y_tr, minlength=3).astype(np.float64)
    inv = 1.0 / counts
    weights_np = inv / np.mean(inv)
    weight_t = torch.tensor(weights_np, dtype=torch.float32, device=device) if weighted else None

    net = bc_model.BehaviorCloningCNN(n_classes=3, dropout=0.05).to(device)
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-4)
    crit_train = nn.CrossEntropyLoss(weight=weight_t)
    crit_eval = nn.CrossEntropyLoss()

    loader = DataLoader(TensorDataset(X_tr_t, torch.from_numpy(y_tr)), batch_size=64, shuffle=True)

    best_score = -1.0
    best_state = None
    best_epoch = 0
    history = []

    for ep in range(1, epochs + 1):
        net.train()
        tr_loss_sum, tr_n = 0.0, 0
        for bx, by in loader:
            bx = bx.to(device=device, dtype=torch.float32).div_(255.0).unsqueeze(1)
            by = by.to(device)
            opt.zero_grad(set_to_none=True)
            logits = net(bx)
            loss = crit_train(logits, by)
            loss.backward()
            opt.step()
            tr_loss_sum += float(loss.item()) * len(by)
            tr_n += len(by)

        # Eval on val
        net.eval()
        va_logits = []
        with torch.inference_mode():
            for i in range(0, len(X_va_t), 128):
                bx = X_va_t[i:i + 128].to(device=device, dtype=torch.float32).div_(255.0).unsqueeze(1)
                va_logits.append(net(bx))
            va_logits_t = torch.cat(va_logits, dim=0)
            va_loss = float(crit_eval(va_logits_t, torch.from_numpy(y_va).to(device)).item())
            va_pred_masks = np.array(CLASS_MASKS)[va_logits_t.argmax(1).cpu().numpy()]
        va_m = compute_bc_metrics(m_va[in_va], va_pred_masks)
        history.append({
            "epoch": ep,
            "train_loss": tr_loss_sum / tr_n,
            "val_loss": va_loss,
            "val_exact": va_m["exact_match"],
            "val_macro_recall": va_m["macro_recall"],
        })
        if va_m["macro_recall"] > best_score:
            best_score = va_m["macro_recall"]
            best_epoch = ep
            best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}

    net.load_state_dict(best_state)
    net.eval()
    te_logits = []
    X_te_t = torch.from_numpy(x_te)
    with torch.inference_mode():
        for i in range(0, len(X_te_t), 128):
            bx = X_te_t[i:i + 128].to(device=device, dtype=torch.float32).div_(255.0).unsqueeze(1)
            te_logits.append(net(bx))
        te_pred_masks = np.array(CLASS_MASKS)[torch.cat(te_logits, dim=0).argmax(1).cpu().numpy()]

    return {
        "best_epoch": best_epoch,
        "val_best_macro_recall": best_score,
        "test": compute_bc_metrics(m_te, te_pred_masks),
        "history": history,
    }

def summarize_folds(folds_out, key: str, nested_test: bool = True) -> dict:
    ex = [f[key]["test"]["exact_match"] if nested_test else f[key]["exact_match"] for f in folds_out]
    mr = [f[key]["test"]["macro_recall"] if nested_test else f[key]["macro_recall"] for f in folds_out]
    mf = [f[key]["test"]["macro_f1"] if nested_test else f[key]["macro_f1"] for f in folds_out]
    ra = [f[key]["test"]["per_class_recall"]["1"] if nested_test else f[key]["per_class_recall"]["1"] for f in folds_out]
    rr = [f[key]["test"]["per_class_recall"]["17"] if nested_test else f[key]["per_class_recall"]["17"] for f in folds_out]
    rl = [f[key]["test"]["per_class_recall"]["33"] if nested_test else f[key]["per_class_recall"]["33"] for f in folds_out]
    return {
        "exact_mean": float(np.mean(ex)), "exact_std": float(np.std(ex, ddof=1)),
        "macro_recall_mean": float(np.mean(mr)), "macro_recall_std": float(np.std(mr, ddof=1)),
        "macro_f1_mean": float(np.mean(mf)), "macro_f1_std": float(np.std(mf, ddof=1)),
        "recall_A_mean": float(np.mean(ra)), "recall_A_std": float(np.std(ra, ddof=1)),
        "recall_R_mean": float(np.mean(rr)), "recall_R_std": float(np.std(rr, ddof=1)),
        "recall_L_mean": float(np.mean(rl)), "recall_L_std": float(np.std(rl, ddof=1)),
    }

def part2_six_fold_bc_cv(device: torch.device) -> dict:
    print("[Part 2] Running 6-fold whole-run CV for Visual Imitation baselines & class-weight ablation...")
    t_start = time.perf_counter()
    runs = []
    for i in range(1, 13):
        r = dataset.load_run(SUP_DIR / "demonstrations" / f"run_{i:02d}.npz")
        runs.append({
            "id": f"run_{i:02d}",
            "frames": r.frames,
            "masks": normalize_masks(r.masks),
        })

    # Precompute downsampled 20x30 flat features for Logistic Regression baseline
    for r in runs:
        # 160x240 -> 20x30 by 8x8 block average (fast, antialiasing)
        f_small = r["frames"].reshape(-1, 20, 8, 30, 8).mean(axis=(2, 4)).reshape(-1, 600).astype(np.float32) / 255.0
        r["flat_600"] = f_small


    def concat_runs(idxs: list[int]):
        x = np.concatenate([runs[i]["frames"] for i in idxs], axis=0)
        x_flat = np.concatenate([runs[i]["flat_600"] for i in idxs], axis=0)
        m = np.concatenate([runs[i]["masks"] for i in idxs], axis=0)
        return x, x_flat, m

    folds_out = []
    for f, tr_idx, va_idx, te_idx in whole_run_folds():
        x_tr, xf_tr, m_tr = concat_runs(tr_idx)
        x_va, xf_va, m_va = concat_runs(va_idx)
        x_te, xf_te, m_te = concat_runs(te_idx)

        # 1. Always-A baseline
        always_a = compute_bc_metrics(m_te, np.ones_like(m_te))

        # 2. Class-weighted L2 Logistic Regression (select C on val macro recall)
        in_tr = np.isin(m_tr, CLASS_MASKS)
        in_va = np.isin(m_va, CLASS_MASKS)
        scaler = StandardScaler()
        Xtr_s = scaler.fit_transform(xf_tr[in_tr])
        Xva_s = scaler.transform(xf_va[in_va])
        Xte_s = scaler.transform(xf_te)
        best_c, best_lr_val, best_lr_clf = None, -1.0, None
        for C in [0.005, 0.02, 0.1, 0.5]:
            clf = LogisticRegression(
                C=C, class_weight="balanced", max_iter=500, random_state=2026 + f
            )
            clf.fit(Xtr_s, m_tr[in_tr])
            va_p = clf.predict(Xva_s)
            score = compute_bc_metrics(m_va[in_va], va_p)["macro_recall"]
            if score > best_lr_val:
                best_lr_val = score
                best_c = C
                best_lr_clf = clf
        lr_res = {
            "best_C": best_c,
            "test": compute_bc_metrics(m_te, best_lr_clf.predict(Xte_s)),
        }

        # 3. Unweighted CNN BC
        cnn_unw = train_cnn_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted=False, seed=2026 + f, device=device, epochs=20)
        # 4. Class-weighted CNN BC
        cnn_w = train_cnn_fold(x_tr, m_tr, x_va, m_va, x_te, m_te, weighted=True, seed=2026 + f, device=device, epochs=20)

        print(
            f"  Fold {f} (test {[runs[i]['id'] for i in te_idx]}): "
            f"A={always_a['exact_match']*100:.1f}/{always_a['macro_recall']*100:.1f} | "
            f"LR={lr_res['test']['exact_match']*100:.1f}/{lr_res['test']['macro_recall']*100:.1f} | "
            f"CNN-Unw={cnn_unw['test']['exact_match']*100:.1f}/{cnn_unw['test']['macro_recall']*100:.1f} | "
            f"CNN-W={cnn_w['test']['exact_match']*100:.1f}/{cnn_w['test']['macro_recall']*100:.1f}"
        )
        folds_out.append({
            "fold": f,
            "test_runs": [runs[i]["id"] for i in te_idx],
            "val_runs": [runs[i]["id"] for i in va_idx],
            "always_a": always_a,
            "logreg_weighted": lr_res,
            "cnn_unweighted": cnn_unw,
            "cnn_weighted": cnn_w,
        })

    return {
        "runtime_seconds": round(time.perf_counter() - t_start, 2),
        "summary": {
            "always_a": summarize_folds(folds_out, "always_a", nested_test=False),
            "logreg_weighted": summarize_folds(folds_out, "logreg_weighted"),
            "cnn_unweighted": summarize_folds(folds_out, "cnn_unweighted"),
            "cnn_weighted": summarize_folds(folds_out, "cnn_weighted"),
        },
        "folds": folds_out,
    }


def part3_state_head_ablations(device: torch.device) -> dict:
    print("[Part 3] Running 5-seed controlled ablations for Recovery State Head...")
    t_start = time.perf_counter()
    v8, _, _ = bc_model.load_checkpoint(SUP_DIR / "checkpoints" / "bc_model_v8.pt", device)
    v8.eval()

    def load_feats_and_targets(rids: list[str]):
        f_cur_list, f_pair_list, y_list = [], [], []
        for rid in rids:
            with np.load(SUP_DIR / "demonstrations" / f"{rid}.npz", allow_pickle=False) as d:
                frames = np.asarray(d["frames"], dtype=np.uint8)
                speeds = np.asarray(d["speeds"], dtype=np.float32)
                ts = np.asarray(d["timestamps"], dtype=np.float32)
            core = speeds <= 250.0
            if not rid.startswith("recovery"):
                core &= ts >= 1.0
            y = (np.convolve(core.astype(int), np.ones(9), mode="same") > 0).astype(np.int64)
            feats = []
            with torch.inference_mode():
                for i in range(0, len(frames), 64):
                    b = torch.from_numpy(frames[i:i + 64]).to(device=device, dtype=torch.float32).div_(255.0)[:, None]
                    feats.append(v8.features(b).cpu())
            cur = torch.cat(feats, dim=0)
            prev = torch.cat([cur[:1], cur[:-1]], dim=0)
            f_cur_list.append(cur.to(torch.float16).to(torch.float32).numpy())
            f_pair_list.append(torch.cat([cur, prev], dim=1).to(torch.float16).to(torch.float32).numpy())
            y_list.append(y)
        return (
            np.concatenate(f_cur_list, axis=0),
            np.concatenate(f_pair_list, axis=0),
            np.concatenate(y_list, axis=0),
        )

    tr_cur, tr_pair, y_tr = load_feats_and_targets([f"run_{i:02d}" for i in range(1, 9)] + [f"recovery_{i:02d}" for i in range(1, 6)])
    va_cur, va_pair, y_va = load_feats_and_targets(["run_09", "run_10", "recovery_06"])
    te_cur, te_pair, y_te = load_feats_and_targets(["run_11", "run_12", "recovery_07"])
    cl_cur, cl_pair, y_cl = load_feats_and_targets(["run_11", "run_12"])

    pos_weight = float(min(50.0, (y_tr == 0).sum() / max(1, (y_tr == 1).sum())))

    def make_head(kind: str, in_dim: int) -> nn.Module:
        if kind == "linear":
            return nn.Sequential(nn.LayerNorm(in_dim), nn.Linear(in_dim, 2))
        return nn.Sequential(
            nn.LayerNorm(in_dim),
            nn.Linear(in_dim, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(128, 2),
        )

    variants = [
        ("full_weighted_2step_mlp", "mlp", True, True),
        ("ablate_single_frame_mlp", "mlp", False, True),
        ("ablate_linear_probe_2step", "linear", True, True),
        ("ablate_unweighted_2step_mlp", "mlp", True, False),
    ]
    seeds = [2026, 2027, 2028, 2029, 2030]
    results = {}

    for name, arch, two_step, weighted in variants:
        Xtr = tr_pair if two_step else tr_cur
        Xva = va_pair if two_step else va_cur
        Xte = te_pair if two_step else te_cur
        Xcl = cl_pair if two_step else cl_cur

        Xva_t = torch.from_numpy(Xva).to(device)
        Xte_t = torch.from_numpy(Xte).to(device)
        Xcl_t = torch.from_numpy(Xcl).to(device)

        seed_runs = []
        for s in seeds:
            set_seed(s)
            net = make_head(arch, Xtr.shape[1]).to(device)
            opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4)
            w_t = torch.tensor([1.0, pos_weight], dtype=torch.float32, device=device) if weighted else None
            crit = nn.CrossEntropyLoss(weight=w_t)
            loader = DataLoader(TensorDataset(torch.from_numpy(Xtr), torch.from_numpy(y_tr)), batch_size=256, shuffle=True)

            best_ap, best_state, stale = -1.0, None, 0
            for ep in range(1, 101):
                net.train()
                for bx, by in loader:
                    bx, by = bx.to(device), by.to(device)
                    opt.zero_grad(set_to_none=True)
                    loss = crit(net(bx), by)
                    loss.backward()
                    opt.step()
                net.eval()
                with torch.inference_mode():
                    va_p = net(Xva_t).softmax(1)[:, 1].cpu().numpy()
                ap = float(average_precision_score(y_va, va_p))
                if ap > best_ap:
                    best_ap = ap
                    best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
                    stale = 0
                else:
                    stale += 1
                    if stale >= 25:
                        break

            net.load_state_dict(best_state)
            net.eval()
            with torch.inference_mode():
                va_p = net(Xva_t).softmax(1)[:, 1].cpu().numpy()
                te_p = net(Xte_t).softmax(1)[:, 1].cpu().numpy()
                cl_p = net(Xcl_t).softmax(1)[:, 1].cpu().numpy()

            # Pick F1-optimal threshold on validation set strictly
            best_th, best_f1 = 0.5, -1.0
            for th in np.arange(0.05, 0.96, 0.01):
                f1 = float(f1_score(y_va, va_p >= th, zero_division=0))
                if f1 > best_f1:
                    best_f1 = f1
                    best_th = float(th)

            seed_runs.append({
                "seed": s,
                "val_ap": float(average_precision_score(y_va, va_p)),
                "val_auroc": float(roc_auc_score(y_va, va_p)),
                "val_th": round(best_th, 2),
                "test_full_auroc": float(roc_auc_score(y_te, te_p)),
                "test_full_ap": float(average_precision_score(y_te, te_p)),
                "test_full_f1": float(f1_score(y_te, te_p >= best_th, zero_division=0)),
                "test_clean_auroc": float(roc_auc_score(y_cl, cl_p)),
                "test_clean_ap": float(average_precision_score(y_cl, cl_p)),
                "test_clean_f1": float(f1_score(y_cl, cl_p >= best_th, zero_division=0)),
            })

        summary = {}
        for metric in ["test_full_auroc", "test_full_ap", "test_full_f1", "test_clean_auroc", "test_clean_ap", "test_clean_f1"]:
            vals = [r[metric] for r in seed_runs]
            summary[metric + "_mean"] = float(np.mean(vals))
            summary[metric + "_std"] = float(np.std(vals, ddof=1))
        print(
            f"  {name:28s}: Full AUROC={summary['test_full_auroc_mean']:.3f}±{summary['test_full_auroc_std']:.3f}, "
            f"AP={summary['test_full_ap_mean']:.3f}±{summary['test_full_ap_std']:.3f}, "
            f"F1={summary['test_full_f1_mean']:.3f}±{summary['test_full_f1_std']:.3f} | "
            f"Clean AUROC={summary['test_clean_auroc_mean']:.3f}±{summary['test_clean_auroc_std']:.3f}, "
            f"AP={summary['test_clean_ap_mean']:.3f}±{summary['test_clean_ap_std']:.3f}"
        )
        results[name] = {"summary": summary, "seeds": seed_runs}

    return {
        "runtime_seconds": round(time.perf_counter() - t_start, 2),
        "pos_weight": pos_weight,
        "variants": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true",
                        help="Recompute Part 1 and compare to the frozen record without fitting any models.")
    args = parser.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Running on device:", device)
    if args.verify_only:
        data = part1_eda_and_verification(device)
        (OUT_DIR / "verification.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        frozen = Path(__file__).resolve().parents[1] / "experiments" / "offline_results.json"
        reference = json.loads(frozen.read_text(encoding="utf-8"))["part1"]
        # Inference is compared per backend. Never silently pass a differing metric.
        for key in ("eda", "closed_loop", "audio_verify"):
            print(key, "match" if data[key] == reference[key] else "DIFF: see verification.json")
        for backend, expected in reference["v8_verify"].items():
            actual = data["v8_verify"].get(backend)
            status = "unavailable" if actual is None else ("match" if actual == expected else "DIFF")
            print("v8_verify", backend, status)
        print("state_verify", device, "against saved CUDA run")
        for split, expected in reference["state_verify"].items():
            actual = data["state_verify"][split]
            if actual == expected:
                print(split, "match")
            for metric, value in expected.items():
                if actual.get(metric) != value:
                    print(split, metric, "observed", actual.get(metric), "reference", value)
        return
    out = {
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "part1": part1_eda_and_verification(device),
        "part2_bc_6fold_cv": part2_six_fold_bc_cv(device),
        "part3_state_head_ablations": part3_state_head_ablations(device),
    }
    out_path = OUT_DIR / "offline_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Saved all offline results to:", out_path)


if __name__ == "__main__":
    main()
