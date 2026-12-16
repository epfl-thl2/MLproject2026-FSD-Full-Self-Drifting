"""Generate crisp IEEE two-column (7.0in full-width) vector PDF figures."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = ROOT / "Report" / "Write_EPFL" / "experiments"
FIG_DIR = ROOT / "Report" / "Write_IEEE" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.4,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

BLUE = "#0072B2"
ORANGE = "#D55E00"
GREEN = "#009E73"
PURPLE = "#CC79A7"
YELLOW = "#E69F00"
GRAY = "#555555"


def draw_box(ax, x, y, w, h, title, body="", fc="#FFFFFF", ec=GRAY, lw=1.05, ls="-", title_color="#111111", title_y=0.72, body_y=0.31):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.024",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
    )
    ax.add_patch(box)
    if body:
        ax.text(x + w / 2, y + h * title_y, title, ha="center", va="center",
                fontsize=8.0, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * body_y, body, ha="center", va="center",
                fontsize=6.9, color="#2B2B2B", linespacing=1.18)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=8.0, fontweight="bold", color=title_color)


def arrow(ax, x1, y1, x2, y2, color="#2C5D7C", lw=1.05, ls="-", rad=0.0):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.36,head_width=0.22",
            color=color, lw=lw, ls=ls,
            connectionstyle=f"arc3,rad={rad}",
            shrinkA=0, shrinkB=0,
        ),
    )


def poly_arrow(ax, pts, color="#2C5D7C", lw=1.05, ls="-"):
    """Draw a clean orthogonal polyline ending with an arrowhead at the last segment."""
    xs = [p[0] for p in pts[:-1]]
    ys = [p[1] for p in pts[:-1]]
    if len(pts) > 2:
        ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_joinstyle="miter", solid_capstyle="butt")
    arrow(ax, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], color=color, lw=lw, ls=ls)


def make_fig1_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(7.0, 2.90))
    ax.set_xlim(-0.01, 1.01)
    ax.set_ylim(-0.02, 1.02)
    ax.axis("off")

    # Color tiers requested: Layer 1 light yellow, Layer 2 light blue, Layer 3 light green
    YEL_FC, YEL_EC, YEL_TX = "#FFF8DC", "#C8960C", "#7A5700"
    BLU_FC, BLU_EC, BLU_TX = "#E8F4FC", "#1F6AA5", "#0E4B7A"
    GRN_FC, GRN_EC, GRN_TX = "#E8F7EE", "#1E8449", "#145A32"
    LINE_C = "#1E587A"

    # Layer 1 (Light Yellow): Sensing / Input
    draw_box(ax, 0.01, 0.48, 0.19, 0.34, "mGBA Frame",
             "Shared RGB $240\\times 160$\n(~13–15 Hz)\n+ state telemetry",
             fc=YEL_FC, ec=YEL_EC, lw=1.15, title_color=YEL_TX, title_y=0.76, body_y=0.35)
    draw_box(ax, 0.01, 0.10, 0.19, 0.22, "Camera Capture",
             "Standalone module\n(not yet wired live)",
             fc=YEL_FC, ec=YEL_EC, lw=1.0, ls="-.", title_color="#6E5A1E", title_y=0.70, body_y=0.28)
    arrow(ax, 0.105, 0.334, 0.105, 0.466, color=YEL_EC, lw=1.05, ls="--")

    # Layer 2 (Light Blue): State Head Gate + Visual BC & Road-PD Controllers
    # Align Recovery State Head vertical center (y=0.73) dead-level with the midpoint between BC (0.81..0.99) and Road-PD (0.47..0.65)!
    draw_box(ax, 0.275, 0.635, 0.23, 0.19, "Recovery State Head (1.62M)",
             "Frozen $[h_t, h_{t-1}]$ (6144-d) $\\rightarrow$ MLP\nHysteresis + 1.0s cap (NORM/REC)",
             fc=BLU_FC, ec=BLU_EC, lw=1.1, title_color=BLU_TX, title_y=0.72, body_y=0.28)

    draw_box(ax, 0.59, 0.81, 0.32, 0.18, "Visual BC CNN (1.65M)",
             "Grayscale $\\rightarrow$ 3 logits, feat $h_t$\nscore $s_t = p(R) - p(L)$",
             fc=BLU_FC, ec=BLU_EC, lw=1.1, title_color=BLU_TX, title_y=0.72, body_y=0.28)

    draw_box(ax, 0.59, 0.47, 0.32, 0.18, "Geometric Road-PD",
             "RGB grass/road scan ($y=84\\text{–}144$)\nframe-scaled PD $u_t$, fresh, conf.",
             fc=BLU_FC, ec=BLU_EC, lw=1.1, title_color=BLU_TX, title_y=0.72, body_y=0.28)

    # Layer 3 (Light Green): Autonomous Control -> Human Audio Output
    draw_box(ax, 0.54, 0.23, 0.37, 0.155, "Autonomous Control (~13 Hz)",
             "NORMAL: $0.25 s_t + 0.75 u_t$; RECOVER/PD-lost: BC\n0.3s limiter $\\rightarrow$ write keys [terrain ablated on/off]",
             fc=GRN_FC, ec=GRN_EC, lw=1.15, title_color=GRN_TX, title_y=0.73, body_y=0.28)

    draw_box(ax, 0.54, 0.015, 0.37, 0.135, "Human Audio Output (Read-Only)",
             "No terrain; player keeps keys; consensus + scheduler\nSpeech ($\\leq 1$ Hz) or Stereo Tones ($\\leq 3$ Hz)",
             fc=GRN_FC, ec=GRN_EC, lw=1.15, title_color=GRN_TX, title_y=0.72, body_y=0.27)

    # --- Clean orthogonal arrows (zero crossings, zero overlaps) ---
    # 1) mGBA Frame (top) -> RGB frame -> Visual BC CNN (left)
    poly_arrow(ax, [(0.105, 0.834), (0.105, 0.905), (0.576, 0.905)], color=LINE_C, lw=1.05)
    ax.text(0.34, 0.922, "RGB frame", fontsize=7.3, color=LINE_C, ha="center", va="bottom")

    # 2) mGBA Frame (right) -> Frozen features -> Recovery State Head (left)
    arrow(ax, 0.214, 0.730, 0.261, 0.730, color=LINE_C, lw=1.05)
    ax.text(0.2375, 0.752, "Frozen\nfeatures", fontsize=6.5, color=LINE_C, ha="center", va="bottom", linespacing=1.05)

    # 3) Recovery State Head (right, y=0.730) -> Straight horizontal Choose line -> T-junction UP (RECOVER) & DOWN (NORMAL)
    x_split = 0.750
    ax.plot([0.519, x_split], [0.730, 0.730], color=LINE_C, lw=1.05)
    arrow(ax, x_split, 0.730, x_split, 0.796, color=LINE_C, lw=1.05)
    arrow(ax, x_split, 0.730, x_split, 0.664, color=LINE_C, lw=1.05)
    ax.text(0.625, 0.742, "Choose", fontsize=7.0, fontweight="bold", color=LINE_C, ha="center", va="bottom")
    ax.text(x_split + 0.012, 0.768, "RECOVER", fontsize=6.4, color=LINE_C, ha="left", va="center")
    ax.text(x_split + 0.012, 0.692, "NORMAL", fontsize=6.4, color=LINE_C, ha="left", va="center")

    # 4) Right-hand collector bus from Visual BC CNN & Geometric Road-PD -> Autonomous Control (right side)
    y_auto_mid = 0.3075
    ax.plot([0.924, 0.985, 0.985], [0.900, 0.900, y_auto_mid], color=LINE_C, lw=1.05)
    ax.plot([0.924, 0.955, 0.955], [0.560, 0.560, y_auto_mid], color=LINE_C, lw=1.05)
    arrow(ax, 0.985, y_auto_mid, 0.924, y_auto_mid, color=LINE_C, lw=1.05)

    # 5) Autonomous Control -> Human Audio Output (clean vertical gap 0.216 -> 0.164)
    x_audio = 0.725
    arrow(ax, x_audio, 0.216, x_audio, 0.164, color=GRN_EC, lw=1.1)
    ax.text(x_audio + 0.014, 0.190, "Rate-limit (~13 Hz $\\rightarrow$ 1–3 Hz)", fontsize=6.6, color=GRN_TX, ha="left", va="center")

    fig.tight_layout(pad=0.05)
    out = FIG_DIR / "fig1_pipeline.pdf"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Wrote", out)


def make_fig2_bc_diagnostics(res: dict, lr3e4: dict) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.05), gridspec_kw={"width_ratios": [1.18, 1.0, 1.15]})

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
        ax.plot(epochs, mu, color=color, ls=ls, lw=1.5, label=label)
        ax.fill_between(epochs, mu - sd, mu + sd, color=color, alpha=0.16, lw=0)

    lr_mr = res["part2_bc_6fold_cv"]["summary"]["logreg_weighted"]["macro_recall_mean"] * 100.0
    ax.axhline(lr_mr, color=GREEN, ls=":", lw=1.2, label=f"Weighted LR ({lr_mr:.1f}%)")
    ax.set_title("(a) 6-Fold CV Learning Curve", pad=4)
    ax.set_xlabel("Training Epoch")
    ax.set_ylabel("Val Macro Recall (%)")
    ax.set_xlim(1, epochs[-1])
    ax.set_ylim(55, 84)
    ax.grid(True, alpha=0.25, lw=0.5)
    ax.legend(loc="lower right", frameon=True, framealpha=0.92, borderpad=0.3)

    ax = axes[1]
    cm = np.array(res["part1"]["v8_verify"]["cuda"]["confusion_matrix"], dtype=float)
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_norm = 100.0 * cm / row_sums
    ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    labels = ["A", "Right", "Left"]
    ax.set_xticks(range(3))
    ax.set_yticks(range(3))
    ax.set_xticklabels(labels)
    ax.set_yticklabels([f"{lbl}\n(n={int(s)})" for lbl, s in zip(labels, row_sums[:, 0])], fontsize=7.2)
    ax.set_xlabel("Predicted Action")
    ax.set_ylabel("Demonstrated")
    ax.set_title("(b) Visual BC Confusion (%)", pad=4)
    for i in range(3):
        for j in range(3):
            val = cm_norm[i, j]
            cnt = int(cm[i, j])
            txt_color = "white" if val > 55 else "#111111"
            ax.text(j, i, f"{val:.1f}%\n({cnt})", ha="center", va="center",
                    fontsize=7.0, color=txt_color, fontweight="bold" if i == j else "normal")

    ax = axes[2]
    lookahead_pts = [
        ("Majority A", 0.0, 0 / 103 * 100.0, GRAY, "s", (6, 2)),
        ("Reactive BC", 52.76, 19 / 103 * 100.0, PURPLE, "v", (-12, -14)),
        ("Lookahead\n(Init)", 39.12, 37 / 103 * 100.0, BLUE, "o", (-36, 6)),
        ("Lookahead\n(Cont.)", 54.71, 43 / 103 * 100.0, GREEN, "^", (6, -10)),
        ("Lookahead\n(Hard)", 74.19, 56 / 103 * 100.0, ORANGE, "D", (-52, 2)),
    ]
    for name, fp, hit, col, mk, offset in lookahead_pts:
        ax.scatter(fp, hit, color=col, marker=mk, s=40, zorder=4, edgecolors="white", linewidths=0.6)
        ax.annotate(name, (fp, hit), xytext=offset, textcoords="offset points",
                    fontsize=6.8, color=col, fontweight="bold" if "Init" in name else "normal")
    ax.set_title("(c) Lookahead Trade-off (k=63)", pad=4)
    ax.set_xlabel("Future Straight FP Rate (%)")
    ax.set_ylabel("Turn-Event Hit Rate (%)")
    ax.set_xlim(-5, 92)
    ax.set_ylim(-6, 68)
    ax.grid(True, alpha=0.25, lw=0.5)

    fig.tight_layout(w_pad=1.2)
    out = FIG_DIR / "fig2_bc_diagnostics.pdf"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Wrote", out)


def make_fig3_recovery_diagnostics(res: dict) -> None:
    fig = plt.figure(figsize=(7.0, 2.20))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.42], height_ratios=[1.05, 0.95], hspace=0.14, wspace=0.26)

    ax_th = fig.add_subplot(gs[:, 0])
    full_sw = res["part1"]["state_verify"]["test_full"]["threshold_sweep"]
    clean_sw = res["part1"]["state_verify"]["test_clean"]["threshold_sweep"]
    ths = [r["th"] for r in full_sw]

    ax_th.plot(ths, [r["f1"] for r in full_sw], color=BLUE, lw=1.6, label="F1 (Full test)")
    ax_th.plot(ths, [r["precision"] for r in full_sw], color=GREEN, lw=1.1, ls="--", label="Prec (Full)")
    ax_th.plot(ths, [r["recall"] for r in full_sw], color=ORANGE, lw=1.1, ls=":", label="Rec (Full)")
    ax_th.plot(ths, [r["f1"] for r in clean_sw], color=PURPLE, lw=1.4, ls="-.", label="F1 (Clean run11-12)")

    ax_th.axvline(0.42, color="#333333", ls="--", lw=0.95)
    ax_th.text(0.44, 0.61, "Val F1\n0.42", fontsize=6.9, color="#222222")
    ax_th.axvline(0.80, color=ORANGE, ls="--", lw=0.95)
    ax_th.text(0.66, 0.50, "Online\n0.80", fontsize=6.9, color=ORANGE)

    ax_th.set_title("(a) Recovery Head vs. Threshold", pad=4)
    ax_th.set_xlabel("Probability Threshold")
    ax_th.set_ylabel("Score")
    ax_th.set_xlim(0.05, 0.95)
    ax_th.set_ylim(0.0, 0.72)
    ax_th.grid(True, alpha=0.25, lw=0.5)
    ax_th.legend(loc="lower left", frameon=True, framealpha=0.92, borderpad=0.3)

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

    ax_p.plot(ts, probs, color=BLUE, lw=1.35)
    ax_p.axhline(0.80, color=ORANGE, ls="--", lw=0.85)
    ax_p.axhline(0.05, color=GRAY, ls=":", lw=0.75)
    for k, tr in enumerate(trans):
        if tr == "timeout":
            ax_p.plot(ts[k], probs[k], marker="x", color=ORANGE, ms=5.0, mew=1.3)
        elif tr == "exit":
            ax_p.plot(ts[k], probs[k], marker="o", color=GREEN, ms=5.0)
    ax_p.text(0.18, 0.85, "0.80", fontsize=6.6, color=ORANGE)
    ax_p.text(8.18, 0.16, "exit", fontsize=6.8, color=GREEN, fontweight="bold",
              bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
    ax_p.text(1.30, 0.34, "x = 1.0s timeout", fontsize=6.6, color=ORANGE,
              bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.88))
    ax_p.set_title("(b) Closed-Loop Recovery Window (Run total: 6 timeouts, 1 exit)", pad=4)
    ax_p.set_ylabel(r"$p_{\mathrm{recover}}$")
    ax_p.set_ylim(-0.06, 1.12)
    ax_p.tick_params(labelbottom=False)
    ax_p.grid(True, alpha=0.22, lw=0.5)

    ax_s.plot(ts, speeds, color="#222222", lw=1.2)
    ax_s.axhline(250.0, color=ORANGE, ls="--", lw=0.85)
    ax_s.text(9.65, 290, "250", fontsize=6.6, color=ORANGE)
    src_colors = {"fusion": GREEN, "state_recover_v8": PURPLE, "v8_fallback": ORANGE}
    for k in range(len(ts) - 1):
        ax_s.hlines(-65, ts[k], ts[k + 1], colors=src_colors.get(sources[k], GRAY), lw=4.5)
    ax_s.set_ylabel("Speed (raw)")
    ax_s.set_xlabel("Relative Game Time (s)")
    ax_s.set_ylim(-135, 960)
    ax_s.grid(True, alpha=0.22, lw=0.5)
    handles = [
        patches.Patch(color=GREEN, label="Fusion"),
        patches.Patch(color=PURPLE, label="Recover BC"),
        patches.Patch(color=ORANGE, label="PD-lost BC"),
    ]
    ax_s.legend(handles=handles, loc="upper left", frameon=True, framealpha=0.9,
                fontsize=6.5, ncol=3, handlelength=0.9, columnspacing=0.7, borderpad=0.25)

    out = FIG_DIR / "fig3_recovery_diagnostics.pdf"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Wrote", out)


def main() -> None:
    res = json.loads((EXP_DIR / "offline_results.json").read_text(encoding="utf-8"))
    lr3e4 = json.loads((EXP_DIR / "cnn_lr3e4_cv.json").read_text(encoding="utf-8"))
    make_fig1_pipeline()
    make_fig2_bc_diagnostics(res, lr3e4)
    make_fig3_recovery_diagnostics(res)


if __name__ == "__main__":
    main()
