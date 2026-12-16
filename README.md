# Full Self Drifting (FSD): Visual Imitation, Road-Geometry Feedback, and Audio Cues for Mario Kart

**EPFL CS-433 Machine Learning — Project 2 (ML4Science, Fall 2026)**

- **Authors:** Boheng Shang (`boheng.shang@epfl.ch`), Boyi Cui (`boyi.cui@epfl.ch`), Handong Ding (`handong.ding@epfl.ch`)
- **Final report (course template):** [`Project2/Report/Write_Course/main.pdf`](Project2/Report/Write_Course/main.pdf) (LaTeX source: [`Project2/Report/Write_Course/main.tex`](Project2/Report/Write_Course/main.tex))
- [Reproduction guide](Project2/README.md) · [Software and architecture citations](#7-third-party-libraries-and-software) · [Alternate IEEE PDF](Project2/Report/Write_IEEE/main.pdf)
- **Game & Environment:** *Mario Kart: Super Circuit* (USA, Peach Circuit, 50cc GP) on mGBA *(no game ROMs are distributed in this repository)*

---

## 1. Design Thinking & Engineering Evolution

Fast-paced arcade racing games pose severe accessibility barriers for visually impaired players because lane tracking and cornering rely on continuous visual feedback. Our long-term objective is a **non-invasive driving copilot** that converts real-time visual scene understanding into sparse, actionable audio directions while leaving button control entirely with the player.

Throughout development, we kept four scientific propositions strictly separate:
1. **Offline button imitation** (predicting human actions from held-out runs);
2. **Autonomous three-lap completion** (closed-loop stability under emulator execution and AI traffic);
3. **Cue–key temporal overlap** (alignment between spoken cues and player actions);
4. **Proven accessibility benefit** (which requires a controlled, ethically approved user study with visually impaired participants—left as future work).

### How Each Bottleneck Shaped the Final Architecture

1. **From-Scratch RL → Supervised Visual Behavior Cloning (BC):**
   Early model-free RL prototypes (PPO, Double DQN) suffered under slow real-time emulator sampling: in a 196-episode logged PPO run, 96% of episodes terminated wrong-way or stalled, collapsing to 426 straight accelerations among 453 non-forced, post-start decisions in the last 500 steps. Switching to single-frame **Visual BC** ([Atari-style CNN](#visual-architecture) with three ReLU convolutions, a $6\times 8$ adaptive average-pooling layer, and a two-layer fully connected classifier; 1.65M parameters) provided dense per-decision supervision over 12 whole-run standard demonstrations (9,883 decisions) plus 7 recovery runs.
2. **Whole-Run Splits & EDA-Driven Labels:**
   Splitting strictly by *whole run* prevented adjacent-frame leakage. EDA revealed three concrete properties:
   - *Action skew:* `A` (straight) comprises 59.6% of training frames and left turns outnumber right turns $1.80\times$ on counter-clockwise Peach Circuit, motivating inverse-frequency class weighting.
   - *Irregular capture spacing:* real-time capture stretches adjacent intervals to 6–9 frames (mostly 6–7), motivating frame-gap-scaled PD derivative gain ($k_d^{\text{eff}} = k_d \cdot 4 / \Delta f$).
   - *Low-speed separation:* past the 1.0 s standing start, `speed <= 250` occurs in 31.06% of recovery-run frames vs. 0.95% of standard runs ($32.7\times$ enrichment), justifying weak low-speed recovery supervision.
3. **Why Hybrid Road-PD + Visual BC + Recovery State Head:**
   - **Class-weighted Visual BC** learns track context and off-road recovery from pixels, yet over-steers on straights (327 straight-to-turn errors vs. only 10 Left↔Right reversals on `run_11--12`).
   - **Geometric RGB Road-PD** tracks road/grass edges smoothly on nominal segments, yet loses its error signal when off-road, wall-stuck, or spun out (timing out at lap 2 when terrain telemetry is turned off).
   - **Weakly Supervised Recovery State Head** (1.62M-parameter MLP on frozen BC features $[h_t, h_{t-1}]$) gates regime switching via a hysteresis state machine with a **1.0 s timeout cap**, combining Road-PD's sharper nominal tracking with Visual BC's singular-state recovery—enabling purely visual three-lap completion with half the off-road rate of pure BC.
4. **Why We Explicitly Omitted Lookahead:**
   We tested both unconditional residual **future-frame image prediction** (L1 + gradient loss) and **direct future-action prediction** ($k=63$ frames, $\approx 1.05$ s). Residual image prediction blurred road edges under trajectory uncertainty; direct action lookahead either missed 66/103 scorable turns or inflated straight-segment false positives to 54.7%–74.2%, causing wall crashes. Live human guidance therefore omits lookahead and uses rate-limited reactive consensus instead.
5. **Decoupled Audio & Modular Camera Vision:**
   Decoupling sensing, control, and audio lets us swap audio encodings (English speech $\le 1$ Hz vs. stereo tones $\le 3$ Hz) without retraining, and lets our standalone **physical camera-capture module** (`Project2/vedio_catch/`) be developed and evaluated independently prior to live integration.

---

## 2. System Architecture & Module Logic

The full pipeline follows a clean **three-layer decoupled flow** (matching Fig. 1 of the report):

```text
[ Layer 1: Sensing / Input ]
  mGBA Frame (Shared RGB 240x160, ~13-15 Hz + state telemetry)
       ^
       | (dashed: standalone module, not yet wired into live loop)
  Camera Capture (Project2/vedio_catch/: SIFT/YOLO screen corner rectification)
       |
       +--- RGB frame -------------------------------------+
       |                                                   v
       +--- Frozen features [h_t, h_{t-1}] ---> [ Layer 2: Regime Gate & Controllers ]
                                                Recovery State Head (1.62M MLP + Hysteresis + 1.0s cap)
                                                           |
                                              Choose:      |
                                         +-----------------+-----------------+
                                         | RECOVER                           | NORMAL
                                         v                                   v
                                Visual BC CNN (1.65M)               Geometric Road-PD
                             Grayscale -> 3 logits, h_t        RGB grass/road scan (y=84-144)
                               score s_t = p(R)-p(L)            frame-scaled PD u_t, fresh, conf.
                                         |                                   |
                                         +-----------------+-----------------+
                                                           |
                                                           v
                                        [ Layer 3: Execution & Rate-Limited Audio ]
                                        Autonomous Control (~13 Hz, Key-Write Loop)
                                          NORMAL: 0.25 s_t + 0.75 u_t (deadband +/-0.15)
                                          RECOVER / PD-lost: Visual BC override
                                          0.3s steering limiter -> write keys (4 frames)
                                          [terrainType==4 ablated on/off in PD]
                                                           |
                                                           | Rate-limit (~13 Hz -> <=1-3 Hz)
                                                           v
                                        Human Audio Output (Read-Only Bridge)
                                          No terrain telemetry; player keeps full key control
                                          BC/PD consensus + conflict suppression + dedup/busy/cooldown
                                          English Speech (<= 1 Hz) or Stereo Tones (<= 3 Hz)
```

---

## 3. Repository Contents & Key Quantitative Results

### Repository Layout

| Path | Description |
| :--- | :--- |
| `in_game_audio_demo.py` | Main **read-only** human-in-the-loop audio copilot entry point (speech & 3 Hz stereo-tone modes; generates read-only mGBA Lua bridge). |
| `audio_output.py` | Rate-limited audio scheduler (deduplication, busy gating, cooldown, cached TTS speech & stereo-tone playback). |
| `AudioOutput_Integration.md` | Integration notes for the audio output subsystem. |
| `Project2/SupervisedLearning/` | Core ML pipeline: Visual BC training (`train.py`, `src/`), Recovery State Head training (`state_train.py`), autonomous hybrid closed-loop controller (`v8_road_pd_drive.py`), evaluation & audit tools (`verify.py`, `state_checks.py`, `p2_audio_stats.py`). |
| `Project2/SupervisedLearning/checkpoints/` | Deployed pretrained checkpoints: `bc_model_v8.pt` (6.6 MB, SHA-256 `ed4c8257...`) and `state_head_v2.pt` (6.5 MB, SHA-256 `07c80d85...`). |
| `Project2/SupervisedLearning/log/exp1/` | Complete fixed-start Exp 1 closed-loop decision logs (`decisions.jsonl` & `summary.json`) for all 6 conditions in Table III. |
| `Project2/prediction/` | Geometric RGB Road-PD controller (`src/road_follow.py`, calibrated configs `examples/road_race_controller.json`, `road_follow_widths.json`) and calibration tools. |
| `Project2/vedio_catch/` | Standalone physical camera-capture & screen-rectification module (SIFT/YOLO corner detection, live camera tracker, V8 comparison). |
| `Project2/ReinforceLearning/` | Early from-scratch RL prototypes (PPO & Double DQN) and mGBA communication bridge (`src/observation.py`, `src/config.py`). |
| `Project2/Report/Write_Course/` | Course-template submission with seven research references. |
| `Project2/Report/Write_IEEE/` | Alternate IEEE layout and the figure generator shared by both layouts. |
| `Project2/Report/Write_EPFL/scripts/` | Automated offline reproducibility scripts (`run_offline_experiments.py`, `run_cnn_lr3e4_cv.py`, `audit_exp1.py`) and verified JSON outputs (`../experiments/`). |
| `tests/` & `Project2/Automatic_test/` | Unit tests for the audio scheduler and helper modules. |

*(Note: Raw `.npz` demonstration recordings and multi-GB early RL checkpoints are excluded via `.gitignore` to comply with GitHub's 100 MB file limit; game `.gba` ROMs and `.sav`/`.state` files are strictly excluded.)*

### Headline Verified Results

#### A. Offline Visual Imitation (6-Fold Whole-Run CV, $n=9{,}883$, Tuned $\text{LR}=3\times 10^{-4}$)
| Model / Evaluation Protocol | Exact Match (%) | Macro Recall (%) | Macro F1 (%) | `A` / Right / Left Recall (%) |
| :--- | :---: | :---: | :---: | :---: |
| Always-`A` baseline (6-fold CV) | $59.89 \pm 1.73$ | $33.33 \pm 0.00$ | $24.97 \pm 0.45$ | 100.0 / 0.0 / 0.0 |
| Weighted L2 Logistic Regression ($20\times 30$, 6-fold CV) | $72.51 \pm 1.41$ | $76.86 \pm 0.94$ | $70.83 \pm 1.56$ | 65.5 / 80.8 / 84.2 |
| Unweighted CNN BC (scratch, 6-fold CV) | **$76.84 \pm 1.61$** | $75.05 \pm 1.73$ | **$73.62 \pm 0.69$** | 77.8 / 67.8 / 79.6 |
| Weighted CNN BC (scratch, 6-fold CV) | $73.03 \pm 2.36$ | **$78.02 \pm 0.62$** | $71.46 \pm 1.83$ | 64.8 / 82.5 / 86.7 |
| Deployed Visual BC (`run_11--12`, $n=1{,}622$) | **71.64** | **74.85** | **69.95** | 66.0 / 76.2 / 82.4 |
| Silent aspect-ratio transposition (`run_09--10`, $n=1{,}634$ valid) | 53.98 vs. **71.60** | — | — | **+17.63 pp** (671 flips) |

#### B. Fixed-Start Closed-Loop Benchmark (Exp 1: 180 s Cap, 0.3 s Limiter, 50cc GP, $N=1$)
| Controller | Terrain Telemetry | Finished | Cross-Line (Wall) | Off-Road (`terrainType==4`) | Recovery (Ent/Ex/TO) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Pure Visual BC (`pure_bc`) | Off | 3 laps | **87.40** (92.67) s | 156/854 (18.3%) | — |
| Road-PD (`pd_vision_only`) | Off | Timeout (L2) | — (180.05 s) | 588/1,674 (35.1%) | — |
| Road-PD (`pd_terrain`) | On | 3 laps | 112.91 (117.58) s | 167/1,097 (15.2%) | — |
| Hybrid 25/75 (`fusion_2575_vision`) | Off | Timeout (L2) | — (180.08 s) | 421/1,665 (25.3%) | — |
| **Hybrid + Rec. Cap (`..._cap_vision`)** | **Off** | **3 laps** | **88.62** (93.81) s | **78/866 (9.0%)** | **1 / 0 / 1** |
| Hybrid + Rec. Cap (`..._cap_terrain`) | On | 3 laps | 99.79 (104.44) s | 140/971 (14.4%) | 9 / 2 / 6 |

#### C. Recovery Head Ablations & Audio Telemetry
- **Recovery Head (5-seed ablations):** Single-frame $[h_t]$ MLP outperforms 2-step $[h_t, h_{t-1}]$ concatenation on both Full Test (AP $0.389\pm 0.014$ vs. $0.333\pm 0.030$) and zero-overlap Clean Test (AP $0.282\pm 0.028$ vs. $0.240\pm 0.034$).
- **Read-Only Human Audio Sessions:** In the English-speech baseline (`all`, 126.58 s), 1,622 visual decisions were compressed into 121 utterances with **89.47%** 1 s directional overlap (**84.62%** excluding already-held keys); stereo tones (`tones`, turns-only, 1.79 cues/s) achieved **86.96%** 1 s overlap (**81.42%** new-key overlap).

---

## 4. Quick Start & Runnable CLI Commands

### Prerequisites & Installation
Tested environment: **Windows 10/11**, **Python 3.11.7**, **PyTorch 2.2.1 (CUDA, RTX 4060 Laptop GPU)**, **NumPy 1.26.4**, **scikit-learn 1.2.2**, **Matplotlib 3.8.0**, **mGBA 0.10.x**.

```bash
# 1. Install core Python dependencies
pip install -r Project2/requirements.txt
pip install torch numpy scikit-learn matplotlib pillow pytest

# (Optional) Dependencies for the standalone YOLO/SIFT camera-capture module
pip install -r Project2/vedio_catch/requirements-yolo.txt
```

---

### A. Instant Offline Verification & Figure Reproduction (No Emulator / No ROM Needed)
These commands run directly on the files included in this repository:

```bash
# 1. Verify hybrid audio scheduler, consensus rules, and busy/cooldown gating ("passed": true)
python Project2/SupervisedLearning/p2_checks.py

# 2. Re-audit all 6 fixed-start Exp 1 closed-loop logs -> verified Table III metrics
python Project2/Report/Write_EPFL/scripts/audit_exp1.py

# 3. Regenerate all IEEE vector PDF figures (Fig. 1, Fig. 3, Fig. 4) from verified logs & JSON
python Project2/Report/Write_IEEE/generate_ieee_figures.py
```

---

### B. Full Offline Training, 6-Fold CV & 5-Seed Ablations (Requires Local `.npz` Demonstrations)
Place recorded demonstrations (`run_01.npz`..`run_12.npz`, `recovery_01.npz`..`recovery_07.npz`) under `Project2/SupervisedLearning/demonstrations/`:

```bash
# 1. Train Visual BC CNN from scratch
python Project2/SupervisedLearning/train.py

# 2. Train Recovery State Head on frozen BC features
python Project2/SupervisedLearning/state_train.py \
  --v8 Project2/SupervisedLearning/checkpoints/bc_model_v8.pt \
  --output Project2/SupervisedLearning/checkpoints/state_head_v2.pt

# 3. Run full offline audit (deployed checkpoint verify, 6-fold CV, 5-seed recovery ablations, latency)
python Project2/Report/Write_EPFL/scripts/run_offline_experiments.py

# 4. Run LR-tuned (3e-4) 6-fold whole-run CNN CV
python Project2/Report/Write_EPFL/scripts/run_cnn_lr3e4_cv.py
```

---

### C. Live Closed-Loop Autonomous Driving (Requires mGBA + User-Supplied ROM)
1. Launch **mGBA**, load your own legal *Mario Kart: Super Circuit (USA)* ROM, and start Peach Circuit 50cc GP (or load a saved `.state` file).
2. In mGBA, open **Tools → Scripting** and load the bridge script (`Project2/SupervisedLearning/src/driver.py` generates/uses the local TCP socket bridge on default port `8888`).
3. Run one of the evaluated controllers:

```bash
# Vision-only Hybrid 25/75 + Recovery State Head (1.0s cap, NO terrain telemetry — best stability)
python Project2/SupervisedLearning/v8_road_pd_drive.py \
  --mode fusion \
  --v8 Project2/SupervisedLearning/checkpoints/bc_model_v8.pt \
  --state-head Project2/SupervisedLearning/checkpoints/state_head_v2.pt \
  --w-v8 0.25 --w-pd 0.75 --threshold 0.15 \
  --recover-enter-prob 0.8 --recover-max-seconds 1.0 \
  --max-steer-seconds 0.3 --no-pd-use-terrain --max-seconds 180

# Pure Visual BC baseline
python Project2/SupervisedLearning/v8_road_pd_drive.py \
  --mode v8 \
  --v8 Project2/SupervisedLearning/checkpoints/bc_model_v8.pt \
  --max-steer-seconds 0.3 --max-seconds 180

# Vision-only Geometric Road-PD baseline (add --pd-use-terrain to enable terrain telemetry)
python Project2/SupervisedLearning/v8_road_pd_drive.py \
  --mode pd \
  --v8 Project2/SupervisedLearning/checkpoints/bc_model_v8.pt \
  --max-steer-seconds 0.3 --no-pd-use-terrain --max-seconds 180
```
*(Add `--state path/to/mgba_start.state` to start reproducibly from a saved state; press `Q` at any time to stop.)*

---

### D. Live Human-in-the-Loop Read-Only Audio Copilot (Player Keeps Full Control)
The read-only bridge never injects keys or reads terrain telemetry—the player drives manually in mGBA while receiving rate-limited audio cues:

```bash
# English speech mode (<= 1 Hz, hybrid BC + Road-PD consensus + recovery state head)
python in_game_audio_demo.py \
  --advisor hybrid \
  --state-head Project2/SupervisedLearning/checkpoints/state_head_v2.pt \
  --speech-actions all \
  --speech-min-interval 1.0

# Stereo-tone mode (<= 3 Hz, turns-only: 660 Hz left / 880 Hz right)
python in_game_audio_demo.py \
  --advisor hybrid \
  --state-head Project2/SupervisedLearning/checkpoints/state_head_v2.pt \
  --tone-mode --speech-actions turns
```

---

### E. Standalone Physical Camera Capture Module (`Project2/vedio_catch/`)
```bash
# List available camera indices
python -m Project2.vedio_catch.src.live_camera --list

# Camera -> YOLOv8n-pose corners -> rectified 240x160 gray -> frozen V8 (action + class probabilities)
# (needs requirements-yolo.txt; weights are in Project2/vedio_catch/weights/)
# c=recalibrate, f=lock/free corners, s=save, q=quit; prints status and V8 action counts on exit
python -m Project2.vedio_catch.src.live_canvas --camera 0
# Same pipeline on a recorded camera video, without windows
python -m Project2.vedio_catch.src.live_canvas --video capture.mp4 --headless 100000

# Unit tests (homography, contrast, ECC refinement, tracker, video -> rectify -> V8 loop with the frozen checkpoint)
python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py"
```

The SIFT backend (`live_camera.py`, `auto_corners.py`, `live_canvas --backend sift`) matches the camera image against recorded native 240x160 frames. Those frames and the M1 photos are not in this repository, so pass your own frame folders with `--library <folder>`.

---

### F. Compile the course report
```bash
cd Project2/Report/Write_Course
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

---

## 5. Ethical Risks Analysis

This project investigates real-time auditory driving cues intended to help players who rely on audio feedback—including, in the long term, visually impaired gamers—play fast-paced racing games while keeping manual control.

- **Primary Risk & Affected Stakeholders:** **Misleading, delayed, or conflicting directional audio cues** can cause players to over-steer, collide repeatedly with walls, experience frustration or cognitive overload, or place misplaced trust in the assistant. For stereo-tone cues, additional equity risks arise from unilateral hearing differences, reversed headphone orientation, and masking by in-game audio. Within arcade gaming, physical safety severity is low, but usability harm and exclusionary experience are moderately severe, with non-negligible likelihood (blinded exploratory play exhibited over-steering and wall contact, while true incidence in the target visually impaired population remains unmeasured). **Findings from an emulator must never be extrapolated to real-world vehicle assistance or safety-critical navigation.**
- **Risk Evaluation:** Evaluated via system telemetry and offline error analysis—in our baseline speech session, the scheduler suppressed 787 duplicate and 371 busy-player candidates across 1,622 decisions, 24/76 directional cues overlapped an already-held key, offline lookahead missed 47–66 of 103 scorable turns while producing 39%–74% straight false positives, and blinded play resulted in wall crashes.
- **Mitigations & Barriers:** Current mitigations include a strictly **read-only** human-in-the-loop bridge (preserving full player agency and instant mute/stop), conflict suppression whenever visual and geometric branches disagree, rate-limiting via cooldown and busy gating, and withholding high-false-positive lookahead models from deployment. Remaining barriers within the course timeline include the absence of an ethically approved, counterbalanced user study with visually impaired participants, personalized mono/frequency profiles, formal misleading-cue metrics, and full path/log anonymization prior to public data release.

---

## 6. Author Contributions & AI Tool Usage Disclosure

### Author Contributions
- **Boheng Shang (`boheng.shang@epfl.ch`):** Designed the modular system architecture, trained the visual BC controller (and recovery state head integration), and led final joint integration and debugging.
- **Boyi Cui (`boyi.cui@epfl.ch`):** Trained the external camera-based vision capture model (acquiring screen images outside mGBA), designed the geometric Road-PD controller, and conducted joint integration testing.
- **Handong Ding (`handong.ding@epfl.ch`):** Sourced and configured the mGBA emulator and game environment, implemented the spoken/audio output module, and conducted code review and quality assurance.

### AI Tool Usage Disclosure
In accordance with EPFL CS-433 and ICLR transparency guidelines:
- **Code completion with human design and review:** All file specifications, modular architectural logic, and implementation logic were defined by the human authors. AI coding assistants were used solely for code completion, and every AI-completed segment was manually reviewed by the authors to minimize defects.
- **Verification, plotting, and manuscript editing:** AI assistants helped complete verification scripts, generate Matplotlib vector figures, and refine English prose and LaTeX typesetting.
- **Human verification and responsibility:** All experiments were executed locally on real project datasets, checkpoints, and logs; every reported count, hash, metric, citation, and limitation was verified directly against raw JSON/JSONL artifacts and source code by the authors, who take full responsibility for this submission.

---

## 7. Third-Party Libraries and Software

The table covers the evaluated pipeline and the report figures. Use [Project2/requirements.txt](Project2/requirements.txt) for the report pipeline. The root requirements file targets the earlier Stable-Retro setup. The [report bibliography](Project2/Report/Write_Course/references.bib) lists the seven research references cited in the paper.

| Software | Version | Use in this project | Citation |
| --- | --- | --- | --- |
| [mGBA](https://mgba.io/) | 0.10.5 | Emulation, Lua communication, frame capture, telemetry and controller input | V. Pfau, *mGBA: Game Boy Advance Emulator*. |
| [PyTorch](https://pytorch.org/) | 2.2.1 | CNN and recovery-head training, optimization and inference | A. Paszke et al., [PyTorch: An Imperative Style, High-Performance Deep Learning Library](https://papers.nips.cc/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html), NeurIPS 32, 2019. |
| [NumPy](https://numpy.org/) | 1.26.4 | Frame arrays, NPZ demonstrations and numerical processing | C. R. Harris et al., [Array programming with NumPy](https://doi.org/10.1038/s41586-020-2649-2), *Nature* 585, 357–362, 2020. |
| [scikit-learn](https://scikit-learn.org/) | 1.2.2 | Logistic regression, feature scaling, confusion matrices and classification metrics | F. Pedregosa et al., [Scikit-learn: Machine Learning in Python](https://jmlr.org/papers/v12/pedregosa11a.html), *JMLR* 12, 2825–2830, 2011. |
| [Matplotlib](https://matplotlib.org/) | 3.8.0 | Pipeline diagram, learning curves and diagnostic figures | Matplotlib Developers, *Matplotlib* 3.8.0. |
| [Pillow](https://python-pillow.org/) | 10.2.0 | Image loading, conversion, saving and evaluation panels | Pillow Contributors, *Pillow*, Python Imaging Library fork, 10.2.0. |
| [SciPy](https://scipy.org/) | 1.11.4 | Connected-component labeling with `scipy.ndimage.label` in `Project2/prediction/src/road_edges.py` | SciPy Developers, *SciPy* 1.11.4. |

### Visual architecture

The three convolutional layers of the V8 visual encoder follow the Atari network of V. Mnih et al., [Human-level control through deep reinforcement learning](https://doi.org/10.1038/nature14236), *Nature* 518, 529–533, 2015. Our implementation takes one grayscale frame, adds 6 × 8 adaptive average pooling and uses a supervised three-action classifier. V8 was trained from demonstrations without importing Atari weights.

### Environment and acknowledgments

We thank the EPFL CS-433 Machine Learning teaching team for course guidance and infrastructure. *Mario Kart: Super Circuit* is a trademark of Nintendo / Intelligent Systems. The project uses the game for academic research and does not distribute ROMs.

[Stable Retro](https://github.com/Farama-Foundation/stable-retro) 1.0.1 is optional for the historical integration test. The local Reference checkout of [MarioKartSuperCircuit-GbAdvance](https://github.com/LorenzoSimoncini2/MarioKartSuperCircuit-GbAdvance/tree/0e5c54ba0eb12e876eb2f2dd41fdeeb71946b8a6) served as a game-integration reference. We found no license file in that checkout and excluded it from the runtime bundle. [Section 2 of the reproduction guide](Project2/README.md#2-layout-and-versions) records the Road-PD and audio component revisions and the road detector's source of inspiration.
