"""Generate crisp vector PDF figures for the EPFL CS-433 Project 2 report.

Reads verified results from Report/Write/experiments/offline_results.json and
SupervisedLearning/ logs, and writes PDFs into Report/Write/figures/.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WRITE_DIR = Path(__file__).resolve().parents[1]
EXP_PATH = WRITE_DIR / "experiments" / "offline_results.json"
FIG_DIR = WRITE_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8.0,
    "axes.titlesize": 8.5,
    "axes.labelsize": 8.0,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "legend.fontsize": 6.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

# Colorblind-safe Okabe-Ito palette
BLUE = "#0072B2"
ORANGE = "#D55E00"
GREEN = "#009E73"
PURPLE = "#CC79A7"
YELLOW = "#E69F00"
SKY = "#56B4E9"
GRAY = "#555555"
LIGHT_BG = "#F5F7FA"


def draw_box(ax, x, y, w, h, title, body="", fc="#FFFFFF", ec=GRAY, lw=1.0, ls="-", title_color="#111111"):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.015,rounding_size=0.025",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
    )
    ax.add_patch(box)
    if body:
        ax.text(x + w / 2, y + h * 0.67, title, ha="center", va="center",
                fontsize=7.3, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center",
                fontsize=6.3, color="#333333", linespacing=1.18)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=7.2, fontweight="bold", color=title_color)


def arrow(ax, x1, y1, x2, y2, color="#333333", lw=0.95, ls="-", rad=0.0):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.35,head_width=0.22",
            color=color, lw=lw, ls=ls,
            connectionstyle=f"arc3,rad={rad}",
        ),
    )


def make_fig1_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(5.5, 1.92))
    ax.set_xlim(-0.02, 1.03)
    ax.set_ylim(-0.02, 1.02)
    ax.axis("off")

    # Left: Input sources
    draw_box(ax, 0.00, 0.45, 0.175, 0.35, "mGBA Frame",
             "Shared RGB\n240x160 (~13-15 Hz)\n+ state telemetry",
             fc="#EEF4FB", ec=BLUE, lw=1.1)
    draw_box(ax, 0.00, 0.06, 0.175, 0.27, "Camera Capture",
             "Standalone module\n(not yet wired\ninto live loop)",
             fc="#F8F8F8", ec=GRAY, lw=0.9, ls="--", title_color="#555555")
    arrow(ax, 0.088, 0.345, 0.088, 0.435, color=GRAY, lw=0.85, ls="--")

    # Middle column: 3 Perception / Monitoring Branches
    draw_box(ax, 0.245, 0.72, 0.275, 0.25, "Visual BC CNN (1.65M)",
             "Grayscale frame -> 3 logits\nscore $s_t=p(R)-p(L)$, feat $h_t$",
             fc="#FFF6ED", ec=ORANGE, lw=1.0)
    draw_box(ax, 0.245, 0.39, 0.275, 0.26, "Geometric Road-PD",
             "RGB grass/road scan ($y=84..144$)\nframe-scaled PD $u_t$, fresh, conf.",
             fc="#EDF9F4", ec=GREEN, lw=1.0)
    draw_box(ax, 0.245, 0.04, 0.275, 0.28, "Recovery State Head (1.62M)",
             "Frozen $[h_t, h_{t-1}]$ (6144-d) -> MLP\nHysteresis + 1.0s cap (NORM/REC)",
             fc="#FBF0F6", ec=PURPLE, lw=1.0)

    # Arrows from Input to branches
    arrow(ax, 0.19, 0.67, 0.232, 0.83, color=BLUE)
    arrow(ax, 0.19, 0.59, 0.232, 0.53, color=BLUE)
    # Shared frozen feature h_t routed cleanly on the left side of middle column
    arrow(ax, 0.232, 0.77, 0.232, 0.23, color=PURPLE, lw=0.95, ls=":", rad=0.22)
    ax.text(0.205, 0.38, "frozen\n$h_t$", fontsize=5.9, color=PURPLE, ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))

    # Right column: Two decoupled execution modes
    draw_box(ax, 0.60, 0.54, 0.41, 0.43, "Autonomous Mode (Key-Write Loop)",
             "NORMAL: $c_t = 0.25 s_t + 0.75 u_t$ ($|c_t|>0.15$)\n"
             "RECOVER / PD-lost: Visual BC override\n"
             "0.3s steering limiter -> write keys (4 frames)\n"
             "[terrainType==4 ablated on/off in PD]",
             fc="#F2F7FC", ec=BLUE, lw=1.1, title_color=BLUE)

    draw_box(ax, 0.60, 0.04, 0.41, 0.43, "Human Audio Mode (Read-Only Bridge)",
             "Rule-based consensus + conflict suppression\n"
             "[no terrain telemetry; player keeps keys]\n"
             "Scheduler (dedup / busy / cooldown):\n"
             "Speech ($\\leq 1$ Hz) or Stereo Tones ($\\leq 3$ Hz)",
             fc="#FFFBF0", ec=YELLOW, lw=1.1, title_color="#996300")

    # Arrows from middle branches to right modes
    arrow(ax, 0.535, 0.86, 0.585, 0.84, color=ORANGE)
    arrow(ax, 0.535, 0.54, 0.585, 0.69, color=GREEN)
    arrow(ax, 0.535, 0.22, 0.585, 0.60, color=PURPLE)

    arrow(ax, 0.535, 0.80, 0.585, 0.37, color=ORANGE, ls="--", lw=0.8)
    arrow(ax, 0.535, 0.47, 0.585, 0.26, color=GREEN, ls="--", lw=0.8)
    arrow(ax, 0.535, 0.16, 0.585, 0.16, color=PURPLE, ls="--", lw=0.8)

    fig.tight_layout(pad=0.08)
    out = FIG_DIR / "fig1_pipeline.pdf"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Wrote", out)


def make_fig2_bc_diagnostics(res: dict, lr3e4: dict) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(5.5, 1.72), gridspec_kw={"width_ratios": [1.18, 1.0, 1.15]})

    # Panel (a): 6-fold CV learning curves (Val Macro Recall mean ± std across epochs, tuned lr=3e-4)
    ax = axes[0]
    folds = lr3e4["folds"]
    epochs = np.arange(1, len(folds[0]["cnn_weighted"]["history"]) + 1)

    for key, label, color, ls in [
        ("cnn_weighted", "Weighted CNN", BLUE, "-"),
        ("cnn_unweighted", "Unweighted CNN", ORANGE, "--"),
    ]:
        mat = np.array([[h["val_macro_recall"] * 100.0 for h in f[key]["history"]] for f in folds])
        mu = mat.mean(axis=0)
        sd = mat.std(axis=0, ddof=1)
        ax.plot(epochs, mu, color=color, ls=ls, lw=1.4, label=label)
        ax.fill_between(epochs, mu - sd, mu + sd, color=color, alpha=0.16, lw=0)

    lr_mr = res["part2_bc_6fold_cv"]["summary"]["logreg_weighted"]["macro_recall_mean"] * 100.0
    ax.axhline(lr_mr, color=GREEN, ls=":", lw=1.1, label=f"Weighted LR ({lr_mr:.1f}%)")
    ax.set_title("(a) 6-Fold CV Learning Curve", pad=4)
    ax.set_xlabel("Training Epoch")
    ax.set_ylabel("Val Macro Recall (%)")
    ax.set_xlim(1, epochs[-1])
    ax.set_ylim(55, 84)
    ax.grid(True, alpha=0.25, lw=0.5)
    ax.legend(loc="lower right", frameon=True, framealpha=0.9, borderpad=0.3)

    # Panel (b): Row-normalized confusion matrix of deployed V8 (CUDA test run_11-12)
    ax = axes[1]
    cm = np.array(res["part1"]["v8_verify"]["cuda"]["confusion_matrix"], dtype=float)
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_norm = 100.0 * cm / row_sums
    im = ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    labels = ["A", "Right", "Left"]
    ax.set_xticks(range(3))
    ax.set_yticks(range(3))
    ax.set_xticklabels(labels)
    ax.set_yticklabels([f"{lbl}\n(n={int(s)})" for lbl, s in zip(labels, row_sums[:, 0])], fontsize=6.6)
    ax.set_xlabel("Predicted Action")
    ax.set_ylabel("Demonstrated")
    ax.set_title("(b) Visual BC Confusion (%)", pad=4)
    for i in range(3):
        for j in range(3):
            val = cm_norm[i, j]
            cnt = int(cm[i, j])
            txt_color = "white" if val > 55 else "#111111"
            ax.text(j, i, f"{val:.1f}%\n({cnt})", ha="center", va="center",
                    fontsize=6.3, color=txt_color, fontweight="bold" if i == j else "normal")

    # Panel (c): Lookahead action prediction trade-off (k=63 frames = 1.05s)
    ax = axes[2]
    lookahead_pts = [
        ("Majority A", 0.0, 0 / 103 * 100.0, GRAY, "s", (6, 2)),
        ("Reactive BC", 52.76, 19 / 103 * 100.0, PURPLE, "v", (-8, -13)),
        ("Lookahead\n(Init)", 39.12, 37 / 103 * 100.0, BLUE, "o", (-32, 6)),
        ("Lookahead\n(Cont.)", 54.71, 43 / 103 * 100.0, GREEN, "^", (6, -10)),
        ("Lookahead\n(Hard)", 74.19, 56 / 103 * 100.0, ORANGE, "D", (-48, 3)),
    ]
    for name, fp, hit, col, mk, offset in lookahead_pts:
        ax.scatter(fp, hit, color=col, marker=mk, s=34, zorder=4, edgecolors="white", linewidths=0.5)
        ax.annotate(name, (fp, hit), xytext=offset, textcoords="offset points",
                    fontsize=6.0, color=col, fontweight="bold" if "Init" in name else "normal")
    ax.set_title("(c) Lookahead Trade-off (k=63)", pad=4)
    ax.set_xlabel("Future Straight FP Rate (%)")
    ax.set_ylabel("Turn-Event Hit Rate (%)")
    ax.set_xlim(-5, 90)
    ax.set_ylim(-5, 68)
    ax.grid(True, alpha=0.25, lw=0.5)

    fig.tight_layout(w_pad=1.0)
    out = FIG_DIR / "fig2_bc_diagnostics.pdf"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Wrote", out)


def make_fig3_recovery_diagnostics(res: dict) -> None:
    fig = plt.figure(figsize=(5.5, 1.98))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.38], height_ratios=[1.05, 0.95], hspace=0.12, wspace=0.28)

    # Left spans both rows: Recovery Head Threshold Curve (Full Test vs Leak-Free Clean Test)
    ax_th = fig.add_subplot(gs[:, 0])
    full_sw = res["part1"]["state_verify"]["test_full"]["threshold_sweep"]
    clean_sw = res["part1"]["state_verify"]["test_clean"]["threshold_sweep"]
    ths = [r["th"] for r in full_sw]

    ax_th.plot(ths, [r["f1"] for r in full_sw], color=BLUE, lw=1.5, label="F1 (Full test)")
    ax_th.plot(ths, [r["precision"] for r in full_sw], color=GREEN, lw=1.0, ls="--", label="Prec (Full)")
    ax_th.plot(ths, [r["recall"] for r in full_sw], color=ORANGE, lw=1.0, ls=":", label="Rec (Full)")
    ax_th.plot(ths, [r["f1"] for r in clean_sw], color=PURPLE, lw=1.3, ls="-.", label="F1 (Clean run11-12)")

    ax_th.axvline(0.42, color="#333333", ls="--", lw=0.9)
    ax_th.text(0.435, 0.62, "Val F1\n0.42", fontsize=6.2, color="#222222")
    ax_th.axvline(0.80, color=ORANGE, ls="--", lw=0.9)
    ax_th.text(0.65, 0.50, "Online\n0.80", fontsize=6.2, color=ORANGE)

    ax_th.set_title("(a) Recovery Head vs. Threshold", pad=4)
    ax_th.set_xlabel("Probability Threshold")
    ax_th.set_ylabel("Score")
    ax_th.set_xlim(0.05, 0.95)
    ax_th.set_ylim(0.0, 0.72)
    ax_th.grid(True, alpha=0.25, lw=0.5)
    ax_th.legend(loc="lower left", frameon=True, framealpha=0.9, borderpad=0.28, ncol=1)

    # Right top & bottom: Closed-loop recovery episode timeline (decisions 595..695 of _cap run)
    log_path = ROOT / "SupervisedLearning" / "log" / "v8_state_recover_2575_cap" / "decisions.jsonl"
    rows = [json.loads(l) for l in log_path.open(encoding="utf-8-sig") if l.strip()]
    d = [r for r in rows if r.get("type") == "decision"]
    seg = d[595:696]
    t0 = seg[0]["frame_end"]
    ts = np.array([(r["frame_end"] - t0) / 59.7275 for r in seg])
    probs = np.array([r.get("recover_prob", 0.0) for r in seg])
    speeds = np.array([r.get("speed", 0.0) for r in seg])
    active = np.array([bool(r.get("state_active", False)) for r in seg])
    sources = [r.get("source", "") for r in seg]
    trans = [r.get("state_transition") for r in seg]

    ax_p = fig.add_subplot(gs[0, 1])
    ax_s = fig.add_subplot(gs[1, 1], sharex=ax_p)

    # Shade RECOVER intervals
    in_seg = False
    start_t = 0.0
    for k in range(len(ts)):
        if active[k] and not in_seg:
            in_seg = True
            start_t = ts[k]
        elif not active[k] and in_seg:
            in_seg = False
            ax_p.axvspan(start_t, ts[k], color=PURPLE, alpha=0.16, lw=0)
            ax_s.axvspan(start_t, ts[k], color=PURPLE, alpha=0.16, lw=0)
    if in_seg:
        ax_p.axvspan(start_t, ts[-1], color=PURPLE, alpha=0.16, lw=0)
        ax_s.axvspan(start_t, ts[-1], color=PURPLE, alpha=0.16, lw=0)

    ax_p.plot(ts, probs, color=BLUE, lw=1.25, label="p_recover")
    ax_p.axhline(0.80, color=ORANGE, ls="--", lw=0.8)
    ax_p.axhline(0.05, color=GRAY, ls=":", lw=0.7)
    for k, tr in enumerate(trans):
        if tr == "timeout":
            ax_p.plot(ts[k], probs[k], marker="x", color=ORANGE, ms=4.5, mew=1.2)
        elif tr == "exit":
            ax_p.plot(ts[k], probs[k], marker="o", color=GREEN, ms=4.5)
    # Compact annotations
    ax_p.text(0.18, 0.85, "0.80", fontsize=6.0, color=ORANGE)
    ax_p.text(8.18, 0.16, "exit", fontsize=6.1, color=GREEN, fontweight="bold",
              bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    ax_p.text(1.30, 0.34, "x = 1.0s timeout", fontsize=5.9, color=ORANGE,
              bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
    ax_p.set_title("(b) Closed-Loop Recovery Window (Run total: 6 timeouts, 1 exit)", pad=4)
    ax_p.set_ylabel(r"$p_{\mathrm{recover}}$")
    ax_p.set_ylim(-0.06, 1.12)
    ax_p.tick_params(labelbottom=False)
    ax_p.grid(True, alpha=0.22, lw=0.5)

    # Bottom right: Speed + Source strip
    ax_s.plot(ts, speeds, color="#222222", lw=1.15, label="Speed")
    ax_s.axhline(250.0, color=ORANGE, ls="--", lw=0.8, label="Label <=250")
    ax_s.text(9.65, 285, "250", fontsize=5.9, color=ORANGE)
    src_colors = {"fusion": GREEN, "state_recover_v8": PURPLE, "v8_fallback": ORANGE}
    for k in range(len(ts) - 1):
        c = src_colors.get(sources[k], GRAY)
        ax_s.hlines(-65, ts[k], ts[k + 1], colors=c, lw=4.0)
    ax_s.set_ylabel("Speed (raw)")
    ax_s.set_xlabel("Relative Game Time (s)")
    ax_s.set_ylim(-130, 960)
    ax_s.grid(True, alpha=0.22, lw=0.5)
    # Tiny custom legend for source bar
    handles = [
        patches.Patch(color=GREEN, label="Fusion"),
        patches.Patch(color=PURPLE, label="Recover BC"),
        patches.Patch(color=ORANGE, label="PD-lost BC"),
    ]
    ax_s.legend(handles=handles, loc="upper left", frameon=True, framealpha=0.88,
                fontsize=5.8, ncol=3, handlelength=0.8, columnspacing=0.6, borderpad=0.22)

    out = FIG_DIR / "fig3_recovery_diagnostics.pdf"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Wrote", out)


def main() -> None:
    res = json.loads(EXP_PATH.read_text(encoding="utf-8"))
    lr3e4 = json.loads((WRITE_DIR / "experiments" / "cnn_lr3e4_cv.json").read_text(encoding="utf-8"))
    make_fig1_pipeline()
    make_fig2_bc_diagnostics(res, lr3e4)
    make_fig3_recovery_diagnostics(res)


if __name__ == "__main__":
    main()
