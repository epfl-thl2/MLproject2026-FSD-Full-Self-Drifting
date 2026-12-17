# Full Self Drifting (FSD): Visual Imitation, Road-Geometry Feedback, and Audio Cues for Mario Kart

**EPFL CS-433 Machine Learning — Project 2 (ML4Science, Fall 2026)**

- **Authors:** Boheng Shang (`boheng.shang@epfl.ch`), Boyi Cui (`boyi.cui@epfl.ch`), Handong Ding (`handong.ding@epfl.ch`)
- **Final report (course template):** [`Project2/Report/Write_Course/main.pdf`](Project2/Report/Write_Course/main.pdf) (LaTeX source: [`Project2/Report/Write_Course/main.tex`](Project2/Report/Write_Course/main.tex))
- [Reproduction guide](Project2/README.md) · [Software and architecture citations](#7-third-party-libraries-and-software) · [Alternate IEEE PDF](Project2/Report/Write_IEEE/main.pdf)
- **Training data and checkpoints:** [Download fsd-inputs-20261216.zip from Google Drive](https://drive.google.com/file/d/1Fnl5ywE1K3MSkmcD-_R9n10tx0xfoGxX/view?usp=sharing) (116.4 MiB). See the [installation and verification steps](Project2/README.md#3-installation-and-inputs).
- **Table III closed-loop runs:** [Download the main start state](https://drive.google.com/file/d/1cimXrUmAw90fKRtIqKNOL1VpvGF1DwVf/view?usp=sharing) separately from the training ZIP. [Check its SHA-256 and run the controller](Project2/README.md#table-iii-fixed-start). Stage 4 uses a different state.
- **Game & Environment:** *Mario Kart: Super Circuit* (USA, Peach Circuit, 50cc GP) on mGBA *(no game ROMs are distributed in this repository)*

---

## 1. What the system does

The project studies how to convert game frames into occasional steering cues while the player keeps control. We evaluated three different tasks on *Mario Kart: Super Circuit* (USA), Peach Circuit.

- **Offline imitation.** A single grayscale frame goes into a CNN that predicts A, A+Right or A+Left. Class weighting changed six-fold mean macro recall from 75.05% to 78.02% while increasing false turns on straights. This comparison uses models fitted from scratch. The deployed V8 was trained separately in five stages.
- **Autonomous driving.** A separate RGB road detector estimates lateral error for PD steering. In fusion mode the normal weights are 0.25 BC and 0.75 PD with a 0.15 deadband. A separate head uses two consecutive frozen CNN features to estimate recovery probability. When enabled, it can temporarily switch control to BC. One run per setting in 50cc GP gave 87.40 s and 156/854 off-road decisions for BC, versus 88.62 s and 78/866 for the vision-only hybrid with recovery. Traffic and contacts varied. These observations cannot establish a speed ranking or an independent effect of PD.
- **Read-only audio.** The advisor checks BC and road directions for conflicts and schedules occasional cues. The player drives. In the recorded speech baseline 68/76 directional cues overlapped a matching key within one second, or 44/52 after removing keys already held. This measures alignment. It does not establish accessibility benefits.

Earlier work explored PPO, Double DQN, pixel prediction and direct future-action prediction. The current advisor uses the current frame. At a 63-frame offset, hard-example training detected 56 of 103 scorable turns but misclassified 74.2% of straight targets. We kept the latency-sensitive audio path separate from autonomous evaluation.

## 2. System architecture

The two operating modes share perception and keep separate control paths.

```text
mGBA frame
  |-- grayscale --> V8 CNN --> action probabilities and features
  |-- RGB --------> Road-PD --> steering and road confidence
  |-- consecutive CNN features --> recovery head
               |
               +-- autonomous experiment --> steering fusion or recovery --> emulator keys
               +-- player guidance -------> agreement and cue scheduling --> speech or tones
```

The [component guide](Project2/README.md#2-layout-and-versions) records the source revisions and calibration files. The [camera prototype](Project2/vedio_catch/README.md) runs separately.

## 3. Repository Contents & Key Quantitative Results

### Repository layout

[Project2/](Project2/) contains the implementation. The two Python scripts at the repository root delegate to the corresponding modules there. The root [requirements.txt](requirements.txt) includes the [project dependency pins](Project2/requirements.txt).

| Path | Purpose |
| --- | --- |
| [Project2/SupervisedLearning/](Project2/SupervisedLearning/) | Training, deployed checkpoints, driving controllers and offline checks |
| [Project2/post_training/](Project2/post_training/README.md) | Appendix B experiment with the Stage 4 Combined checkpoint, trainer, evaluation tools and original reports. The deployed system still uses V8. |
| [Project2/prediction/](Project2/prediction/) | Road-PD controller and calibration |
| [Project2/ReinforceLearning/](Project2/ReinforceLearning/) | Shared mGBA bridge and early PPO and Double DQN experiments |
| [AudioOutput_Integration.md](AudioOutput_Integration.md) | Audio API, standalone checks and read-only player guidance |
| [Project2/Automatic_test/](Project2/Automatic_test/) | Manual Windows keyboard checks for mGBA |
| [Project2/Report/evidence/](Project2/Report/evidence/) | Archived driving and audio logs, input manifest and auxiliary results |
| [Project2/Report/Write_EPFL/](Project2/Report/Write_EPFL/) | Evaluation scripts and reference results |
| [Project2/Report/Write_Course/](Project2/Report/Write_Course/) | Submission PDF, figures, bibliography and sources |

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

## 4. Run the submission

Start in the repository root with PowerShell and Python 3.11.7. These checks use the tracked files and need no emulator, ROM, physical audio device or separate training data.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python audio_output.py --self-test
python in_game_audio_demo.py --self-test
python Project2/SupervisedLearning/p2_checks.py
python Project2/Report/Write_EPFL/scripts/audit_exp1.py
python Project2/Report/Write_EPFL/scripts/check_report_evidence.py
```

For the following workflows, run `cd Project2` once and use the commands in the [project guide](Project2/README.md).

- [Restore and verify the inputs](Project2/README.md#3-installation-and-inputs). Git includes both deployed checkpoints. For full verification and retraining, download the ZIP above and save it in `Project2/`. It contains 12 standard and 7 recovery demonstrations plus both checkpoints. Check their hashes against the [manifest](Project2/Report/evidence/inputs.json).
- [Retrain, run cross-validation and rebuild the report](Project2/README.md#4-reproduction). The five-stage recipe writes new weights separately from the originals.
- [Drive autonomously](Project2/README.md#d-record-new-data-or-drive-autonomously) or [run player guidance](Project2/README.md#e-read-only-player-guidance). Live runs require mGBA 0.10.5 with Lua scripting and a user-supplied game. Only the autonomous controller writes button inputs.

### Optional camera demo

Follow the [isolated camera setup](Project2/vedio_catch/README.md#setup) for Windows, macOS or Linux first. Use a separate Python 3.11 environment (`.venv-camera`) with the [pinned camera dependencies](Project2/vedio_catch/requirements-yolo.txt). Run these commands at the repository root with that environment active. The demo passes the rectified image to frozen V8 and displays its action probabilities. Supply your own `capture.mp4` for video input.

```powershell
# List available camera indices
python -m Project2.vedio_catch.src.live_camera --list

# Camera -> YOLOv8n-pose corners -> rectified 240x160 gray -> frozen V8 (action + class probabilities)
# The detector weights are in Project2/vedio_catch/weights/
# c=recalibrate, f=lock/free corners, s=save, q=quit; prints status and V8 action counts on exit
python -m Project2.vedio_catch.src.live_canvas --camera 0
# Same pipeline on a recorded camera video, without windows
python -m Project2.vedio_catch.src.live_canvas --video capture.mp4 --headless 100000

# Unit tests (homography, contrast, ECC refinement, tracker, video -> rectify -> V8 loop with the frozen checkpoint)
python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py"
```

The SIFT backend (`live_camera.py`, `auto_corners.py`, `live_canvas --backend sift`) matches the camera image against recorded native 240x160 frames. Those frames and the M1 photos are not in this repository, so pass your own frame folders with `--library <folder>`.

---

## 5. Ethical Risks Analysis

This project investigates real-time auditory driving cues intended to help players who rely on audio feedback—including, in the long term, visually impaired gamers—play fast-paced racing games while keeping manual control.

- **Primary Risk & Affected Stakeholders:** **Misleading, delayed, or conflicting directional audio cues** can cause players to over-steer, collide repeatedly with walls, experience frustration or cognitive overload, or place misplaced trust in the assistant. For stereo-tone cues, additional equity risks arise from unilateral hearing differences, reversed headphone orientation, and masking by in-game audio. Within arcade gaming, physical safety severity is low, but usability harm and exclusionary experience are moderately severe, with non-negligible likelihood (blinded exploratory play exhibited over-steering and wall contact, while true incidence in the target visually impaired population remains unmeasured). **Findings from an emulator must never be extrapolated to real-world vehicle assistance or safety-critical navigation.**
- **Risk Evaluation:** Evaluated via system telemetry and offline error analysis—in our baseline speech session, the scheduler suppressed 787 duplicate and 371 busy-player candidates across 1,622 decisions, 24/76 directional cues overlapped an already-held key, offline lookahead missed 47–66 of 103 scorable turns while producing 39%–74% straight false positives, and blinded play resulted in wall crashes.
- **Mitigations & Barriers:** Current mitigations include a strictly **read-only** human-in-the-loop bridge (preserving full player agency and instant mute/stop), conflict suppression whenever visual and geometric branches disagree, rate-limiting via cooldown and busy gating, and withholding high-false-positive lookahead models from deployment. Remaining barriers within the course timeline include the absence of an ethically approved, counterbalanced user study with visually impaired participants, personalized mono/frequency profiles, formal misleading-cue metrics, and full path/log anonymization prior to public data release.

---

## 6. Author Contributions & AI Tool Usage Disclosure

### Author Contributions
- **Boheng Shang (`boheng.shang@epfl.ch`):** Designed the modular system architecture, trained the visual BC controller (and recovery state head integration), and led final joint integration and debugging. Tested audio guidance with Boyi Cui.
- **Boyi Cui (`boyi.cui@epfl.ch`):** Trained the external camera-based vision capture model (acquiring screen images outside mGBA), designed the geometric Road-PD controller, and conducted joint integration testing. Tested audio guidance with Boheng Shang.
- **Handong Ding (`handong.ding@epfl.ch`):** Sourced and configured the mGBA emulator and game environment, implemented the audio output module, and conducted the independent Stage 4 fine-tuning experiments.

### AI Tool Usage Disclosure
We used ChatGPT and OpenAI Codex to assist with three aspects of the project.

- **Methods and experimental design.** We used these tools to review the network architectures we selected, identify limitations of our methods, and check our experimental protocols for potential problems.
- **Implementation and analysis.** Within the software architecture we defined, AI tools helped complete, debug, and refactor code, automate tests, and check reproducibility. They also helped process experimental logs, compute evaluation metrics, and generate figures.
- **Report preparation.** AI tools helped us organize the report, revise technical descriptions, improve the English, and typeset the manuscript in LaTeX.

We take full responsibility for the submitted code, results, interpretations, and conclusions.

---

## 7. Third-Party Libraries and Software

The table covers the evaluated pipeline and the report figures. Install the Python dependencies from [requirements.txt](requirements.txt). The [report bibliography](Project2/Report/Write_Course/references.bib) lists the seven research references cited in the paper.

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

The legacy RL backend and its `ReinforceLearning/src/retro_test.py` use [Stable Retro](https://github.com/Farama-Foundation/stable-retro). The evaluated pipeline uses mGBA. The local Reference checkout of [MarioKartSuperCircuit-GbAdvance](https://github.com/LorenzoSimoncini2/MarioKartSuperCircuit-GbAdvance/tree/0e5c54ba0eb12e876eb2f2dd41fdeeb71946b8a6) served as a game-integration reference. We found no license file in that checkout and excluded it from the runtime bundle. [Section 2 of the project guide](Project2/README.md#2-layout-and-versions) records the Road-PD and audio component revisions and the road detector's source of inspiration.
