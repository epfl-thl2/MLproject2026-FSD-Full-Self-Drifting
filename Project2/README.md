# Full Self Drifting (FSD): Visual Imitation, Road-Geometry Feedback, and Audio Cues for Mario Kart

**EPFL CS-433 Machine Learning — Project 2 (ML4Science, Fall 2026)**

- **Authors:** Boheng Shang (`boheng.shang@epfl.ch`), Boyi Cui (`boyi.cui@epfl.ch`), Handong Ding (`handong.ding@epfl.ch`)

[Report PDF](Report/Write_Course/main.pdf) · [LaTeX](Report/Write_Course/main.tex) · [Input manifest](Report/evidence/inputs.json) · [Local audit](Report/review.md)

## 1. What the system does

The project studies how to convert game frames into occasional steering cues while the player keeps control. We evaluated three different tasks on *Mario Kart: Super Circuit* (USA), Peach Circuit.

- **Offline imitation.** A single grayscale frame goes into a CNN that predicts A, A+Right or A+Left. Class weighting changed six-fold mean macro recall from 75.05% to 78.02% while increasing false turns on straights. This comparison uses models fitted from scratch. The deployed V8 was trained separately in five stages.
- **Autonomous driving.** A separate RGB road detector estimates lateral error for PD steering. In fusion mode the normal weights are 0.25 BC and 0.75 PD with a 0.15 deadband. A separate head uses two consecutive frozen CNN features to estimate recovery probability. When enabled, it can temporarily switch control to BC. One run per setting in 50cc GP gave 87.40 s and 156/854 off-road decisions for BC, versus 88.62 s and 78/866 for the vision-only hybrid with recovery. Traffic and contacts varied. These observations cannot establish a speed ranking or an independent effect of PD.
- **Read-only audio.** The advisor checks BC and road directions for conflicts and schedules occasional cues. The player drives. In the recorded speech baseline 68/76 directional cues overlapped a matching key within one second, or 44/52 after removing keys already held. This measures alignment. It does not establish accessibility benefits.

Earlier work explored PPO, Double DQN, pixel prediction and direct future-action prediction. The current advisor uses the current frame. At a 63-frame offset, hard-example training detected 56 of 103 scorable turns but misclassified 74.2% of straight targets. We kept the latency-sensitive audio path separate from autonomous evaluation.

## 2. Layout and versions

Run **all** commands below from the directory containing `reproduce.py` and `SupervisedLearning/`. In the upstream layout this is `Project2/`. Historical notes and old READMEs may assume different branches or working directories. For a release checkout, record `git rev-parse HEAD` in the enclosing repository. The component revisions below identify sources, not a published commit for the local edits.

| Path | Purpose |
| --- | --- |
| `SupervisedLearning/src/` | Recording, dataset and whole-run split, CNN, trainer, state head, steering and recovery state machine |
| `SupervisedLearning/` | Training and driving entry points, future-action and frame prediction experiments |
| `ReinforceLearning/src/` | Shared Lua bridge and telemetry, plus historical RL. `enviroment.py` is the legacy environment and `test2.py` is a manual telemetry probe. Retain the original names for imports and previous commands. |
| `prediction/src/` and `prediction/examples/` | Local Road-PD runtime and two JSON calibration files. No separate checkout required. |
| `audio_output.py` and `in_game_audio_demo.py` | Speech adapter, stereo tones, scheduler and read-only mGBA bridge |
| `Report/Write_EPFL/scripts/` and `experiments/` inside `Write_EPFL/` | Evaluation scripts and frozen reference JSON files |
| `Report/evidence/` | Input hashes, selected driving/audio records and lookahead metrics. Logs retain fields used in the calculations, with local paths removed and audio times shifted to a common origin per session. |
| `Report/Write_Course/` | Submission PDF, LaTeX source, figures and bibliography using the [course template](https://github.com/epfml/ML_course/tree/main/projects/project1/latex-example-paper) |
| `Report/Write_IEEE/` | Alternate IEEE layout and common figure generator |
| `artifacts/` | Local, ignored output. Keep fresh fits and downloaded archives out of the reference directories. |

The project repository is [Full Self Drifting](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting). Local copies use the following source revisions.

- [Road-PD](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b/Project2/prediction) supplies road edges, masks, boundary helpers, controller and calibration. The local runtime keeps the scanlines (88, 104, 120) without importing the image-training pipeline. The edge module credits [GTA-V-Autonomous-Driving-AI](https://github.com/jey7800/GTA-V-Autonomous-Driving-AI) as inspiration.
- [Dual-mode audio and deployment weights](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/7c66c5965678547d96d3202a920ccf6124ec1619/Project2) supply the speech and tone code, adapted here for local paths. Both weight hashes match the local Git objects at that revision. Separate speech and tone worktrees are unnecessary.
- [Stage 4 Combined](post_training/README.md) is a separate fine-tuning experiment from [post-train @ a8a6b9a](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/a8a6b9a1a1b2cffd83550d3870b7801361daf1c9). The submission includes its trained Combined checkpoint, training and evaluation code, tests, original reports, reviewed English translations and two supplementary archives. Run `python post_training/SupervisedLearning/stage4.py` to verify both weights and inspect the stored split. The 34 training and evaluation recordings, training logs and other candidate checkpoints are preserved in the supplementary archives; closed-loop reruns require mGBA and a legally obtained game ROM. Keep these results separate from Table III. The physical camera prototype also lies outside the evaluated pipeline.

## 3. Installation and inputs

Use Windows PowerShell and Python 3.11.7 for the recorded setup. The historical GPU was an RTX 4060 Laptop. CPU works for offline checks. Install a compatible CUDA build of the pinned PyTorch version separately if needed. Real-time runs use [mGBA](https://mgba.io/) 0.10.5 with Lua scripting, an independently supplied compatible game, and Windows keyboard support. Cached speech uses Windows PowerShell, System.Speech, an English voice and winsound. Stereo tones need winsound and a stereo output. The offline checks need no ROM, GUI or physical audio output.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The Git checkout includes both deployed checkpoints. For a quick check without training data, run the first block in Section 4A.

### Download the inputs for full verification and retraining

1. [Download fsd-inputs-20261216.zip from Google Drive](https://drive.google.com/file/d/1Fnl5ywE1K3MSkmcD-_R9n10tx0xfoGxX/view?usp=sharing) in a browser. Drive may ask for confirmation because of the file size. Save the ZIP next to `reproduce.py` in `Project2/`. Keep it compressed.
2. Run the following commands from `Project2/` in PowerShell. Use the local ZIP path for `--source` because the Drive link opens a web page.

```powershell
$zip = ".\fsd-inputs-20261216.zip"
$expected = "687f2ac0be96f1c1ddf2493caa03cfd7b6ecc0bc9b6fd89b283aa22ce1e90649"
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw "Unexpected archive checksum. Check the download."
}
python reproduce.py install --source $zip
python reproduce.py verify
```

The archive is 122,030,707 bytes (116.4 MiB). It contains 12 standard and 7 recovery recordings in `SupervisedLearning/demonstrations/` and two weights, `bc_model_v8.pt` and `state_head_v2.pt`, in `SupervisedLearning/checkpoints/`. It contains no game ROM, battery save or emulator state.

The installer checks each file against the [input manifest](Report/evidence/inputs.json) and refuses to overwrite files with different hashes. A successful check prints `Verified 21 files by size and SHA-256.` If the ZIP is already in `artifacts/`, set `$zip = ".\artifacts\fsd-inputs-20261216.zip"` instead.

### Other input options

- To restore only the two deployed weights, run `python reproduce.py install --source models`. This downloads them from a pinned GitHub revision.
- To rebuild a local archive from verified inputs, run `python reproduce.py pack`. It creates `artifacts/fsd-inputs-20261216.zip` and refuses to replace an existing archive. ZIP timestamps can change the archive checksum on repacking. Use the manifest to verify individual files.

## 4. Reproduction

### A. Fast checks using the original models

```powershell
python audio_output.py --self-test
python in_game_audio_demo.py --self-test
python SupervisedLearning/p2_checks.py
python Report/Write_EPFL/scripts/audit_exp1.py
python Report/Write_EPFL/scripts/check_report_evidence.py
```

With the 19 demonstration files and both checkpoints in place, run the full verification.

```powershell
python reproduce.py verify
python SupervisedLearning/p0_checks.py
python SupervisedLearning/state_checks.py
python Report/Write_EPFL/scripts/run_offline_experiments.py --verify-only
```

The offline verification writes `artifacts/experiments/verification.json`. Compare against `part1` of the frozen `offline_results.json`. The stored V8 gets 1,162/1,622 exact matches on CUDA and 1,163/1,622 on CPU. Macro metrics use the three supported classes. The confusion matrix covers 1,619 in-vocabulary labels. The recovery reference used CUDA. Ranking metrics can vary slightly on CPU. The script prints differing values and skips unavailable hardware. Timings are hardware-dependent. The audio self-tests exercise synthetic decisions and bridge generation. They do not test live playback.

### B. Rebuild models and run cross-validation

```powershell
python reproduce.py train --dry-run
python reproduce.py train
python Report/Write_EPFL/scripts/run_offline_experiments.py
python Report/Write_EPFL/scripts/run_cnn_lr3e4_cv.py
```

The first command prints the exact five BC stages and head command. The second creates `artifacts/retrain/`. It never replaces the reference weights. After interruption, restart at the first missing stage, for example `python reproduce.py train --from-stage bc_model_v6 --device cpu` if V5 is complete. The last two commands run separate evaluation studies using the original inputs and write fresh JSON under `artifacts/experiments/`. They do not select newly trained weights automatically.

| Stage | Additional recovery runs | Epochs | Adam learning rate |
| --- | --- | ---: | ---: |
| Initial, four classes | none | 30 | 0.001 |
| V4 | 01–03 twice | 20 | 0.0001 |
| V5 | 01–05 twice | 10 | 0.0001 |
| V6 | 01–07 twice | 10 | 0.0001 |
| V8 | none | 5 | 0.0001 |

Standard runs 01–08 train, 09–10 validate, 11–12 test. Choose by validation macro recall and inherit each best checkpoint. All stages use seed 2026, batch 64, weight decay 0.0001 and dropout 0.05. Later stages use `--drop-release --require-accelerate`. Grayscale is (77R + 150G + 29B) shifted right eight bits and divided by 255 at inference. Add A to eligible masks without B, Down or L. The final classes are A, A+Right, A+Left.

The recovery head uses frozen V8 features from two consecutive decisions, duplicating the first feature at each run start. Use post-action speed ≤250, suppress triggers during the first second of normal runs and extend positives by four decisions on either side. Add recovery 01–05 to training, 06 to validation and 07 to Full Test. Clean Test uses only normal runs 11–12, since V8 previously saw recovery 06–07. Normal runs 11–12 were inspected during development. Select by validation AP with patience 25 and at most 120 epochs. Table IV gives head settings and the online hysteresis thresholds.

For the six-fold experiment, test pairs are 01–02 through 11–12. Validate on the next cyclic pair and train on the other eight runs. The balanced logistic baseline averages 8×8 blocks, then standardizes 600 features using training statistics. Select C from 0.005, 0.02, 0.1 and 0.5 by validation macro recall. Fold four chose 0.02 and all other folds chose 0.005. The two CNN sweeps use 20 epochs per fold and seed 2026 plus the zero-based fold index.

**Reproduction limits.** A local replay using the same 19 input files and stage settings completed on 16 December 2026. The initial, V4 and V5 fits ran on CUDA. After interruption, V6, V8 and the head ran on CPU. The fresh V8 achieved 1,163/1,622 exact matches. Its head selected a 0.05 validation threshold and obtained 0.3645 Full Test F1, versus 0.42 and 0.3757 for the original. The fits already differed at the initial CUDA stage (best epoch 30 vs. 29). We cannot attribute the change solely to switching devices. Keep the original checkpoints for report verification. The retraining recipe reproduces the procedure without guaranteeing identical parameters.

### C. Evidence and report generation

| Result | Source and check |
| --- | --- |
| Table I and Fig. 3a–b | `offline_results.json` parts 1–2 and `cnn_lr3e4_cv.json`. Compare weighted and unweighted fits on identical folds. The resize check uses 1,634 valid labels among 1,662 frames in runs 09–10. |
| Table II and Fig. 4a | Part 3 has four variants, seeds 2026–2030. Average each seed's own validation-selected test F1 and use sample SD. The deployed row is a separate fit. |
| Fig. 3c | `Report/evidence/lookahead.json`. At k=63, score exact frame offsets within continuous segments. Use the earliest eligible target per turn and count a hit for the correct direction. The false-positive denominator is straight targets. |
| Table III and Fig. 4b | `audit_exp1.py` writes `artifacts/experiments/exp1_verified.json` from the six GP logs and a separate Time Trial. The figure uses a distinct 92.79 s run in `v8_state_recover_2575_cap`. |
| Table IV and V | Table IV lists training and control settings. Part 1 recomputes Table V from the four read-only sessions in `Report/evidence/audio/`. Retain end-censored windows and exclude already-held directions only for the new-key metric. |
| Appendix B | `ReinforceLearning/src/train.py` and `train_ppo.py` document early RL. `check_report_evidence.py` checks the 24 ablation cells in Table II against seed records and recounts PPO from `Report/evidence/ppo_20261128_173605.jsonl`. It also prints the four model/copy MAEs from `Report/evidence/frame_prediction.json` and the event counts in Fig. 3c. `SupervisedLearning/predict_train.py` uses an action condition, while `predict_train_frames.py` trains the image-only alternative. `future_build.py`, `future_train.py` and `future_eval.py` implement action lookahead. The original auxiliary recordings and independent Stage 4 training set are outside the 21-file bundle. |

Figures 1, 3 and 4 read the frozen JSON and curated evidence. Fig. 2 is the original `figures/Screenshot.png`. Use a TeX installation with IEEEtran, BibTeX and latexmk.

```powershell
python Report/Write_IEEE/generate_ieee_figures.py
Copy-Item Report/Write_IEEE/figures/fig*.pdf Report/Write_Course/figures/
Push-Location Report/Write_Course
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
Pop-Location
```

### D. Record new data or drive autonomously

Use one Python client at a time. Open Peach Circuit, 50cc GP, in mGBA. Start Python first and load the printed `SupervisedLearning/tmp/state_reader.lua` through **Tools → Scripting** for each invocation. Close stale scripts. The supervised bridge defaults to localhost port 8766. Save a state at the start, or manually drive to a recovery situation before saving a separate state.

```powershell
New-Item -ItemType Directory -Force artifacts/new
python SupervisedLearning/save_state.py --output artifacts/start.state
python SupervisedLearning/record.py --state artifacts/start.state --run-id run_01 --output artifacts/new/run_01.npz --seconds 180
```

Use X for A, arrows for steering and Q to finish and save. Use distinct IDs and paths for each run. Record standard races as `run_01` through `run_12` and targeted corrections as `recovery_01` through `recovery_07`. Keep new recordings separate from the hash-locked dataset. For a new dataset use `SupervisedLearning/train.py --data` with explicit files and a fresh `--output`. New human driving cannot reconstruct the original trajectories.

#### Table III fixed start

For a Table III rerun, skip the recording commands above. [Download the archived main-system mgba_start.state from Google Drive](https://drive.google.com/file/d/1cimXrUmAw90fKRtIqKNOL1VpvGF1DwVf/view?usp=sharing) (78,965 bytes) and save it as `ReinforceLearning/checkpoints/mgba_start.state` relative to `Project2/`. Create the directory if needed. The offline input ZIP omits this file. Keep the Stage 4 copy (SHA-256 prefix `8ebd91a0`) separate. Both files have the same name, so pass the verified path explicitly on every run.

From `Project2/`, check the full SHA-256 before starting the vision-only hybrid. Follow the mGBA scripting steps above and keep reset enabled. The archived six trials lack individual state hashes, so the matching file verifies the documented start but cannot independently establish which bytes each trial loaded. For new trials, check `reset_requested` and `state_sha256` in `summary.json`.

```powershell
$start = 'ReinforceLearning/checkpoints/mgba_start.state'
$expected = 'a1d532bb88a45db71981f751734fa6823b575262fb7ce2a2ab34b25f279ec5db'
if ((Get-FileHash -LiteralPath $start -Algorithm SHA256 -ErrorAction Stop).Hash -ne $expected) {
    throw 'Wrong Table III start state. Check the download and keep the Stage 4 state separate.'
}
python SupervisedLearning/v8_road_pd_drive.py --state $start --mode fusion --state-head SupervisedLearning/checkpoints/state_head_v2.pt --no-pd-use-terrain --max-seconds 180 --max-steer-seconds 0.3
```

For Table III keep the same state, time and steering limits. Use `--mode v8` without a head for BC. For `--mode pd` omit the head and run once each with `--pd-use-terrain` and `--no-pd-use-terrain`. PD can fall back to BC on road loss. Run `--mode fusion` without a head and without terrain, then with the head for each terrain setting. Terrain is irrelevant to the BC action. Off-road share counts post-decision terrain code 4 over all decisions. Cross-line time divides the difference between the first lap-3 and lap-0 frame readings by 59.7275. Wall time includes overhead.

### E. Read-only player guidance

Start one command, then load its printed `read_only_audio_bridge.lua` in mGBA. This bridge uses its own dynamically allocated port. Wear stereo headphones for the tone condition and verify channel orientation. The player supplies every button press.

```powershell
python in_game_audio_demo.py --advisor hybrid --state-head SupervisedLearning/checkpoints/state_head_v2.pt --scheduler p2 --player-feedback off --speech-actions all --speech-min-interval 1.0 --speech-repeat-seconds 0.8 --rate 300
python in_game_audio_demo.py --advisor hybrid --state-head SupervisedLearning/checkpoints/state_head_v2.pt --scheduler p2 --player-feedback off --tone-mode --speech-actions turns --speech-min-interval 0.33 --speech-repeat-seconds 0.33
```

The speech interval limits cue starts. Visual inference continues between cues. Live sessions will differ from the archived logs.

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

The table covers the evaluated pipeline and the report figures. Install the Python dependencies from [requirements.txt](requirements.txt). The [report bibliography](Report/Write_Course/references.bib) lists the seven research references cited in the paper.

| Software | Version | Use in this project | Citation |
| --- | --- | --- | --- |
| [mGBA](https://mgba.io/) | 0.10.5 | Emulation, Lua communication, frame capture, telemetry and controller input | V. Pfau, *mGBA: Game Boy Advance Emulator*. |
| [PyTorch](https://pytorch.org/) | 2.2.1 | CNN and recovery-head training, optimization and inference | A. Paszke et al., [PyTorch: An Imperative Style, High-Performance Deep Learning Library](https://papers.nips.cc/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html), NeurIPS 32, 2019. |
| [NumPy](https://numpy.org/) | 1.26.4 | Frame arrays, NPZ demonstrations and numerical processing | C. R. Harris et al., [Array programming with NumPy](https://doi.org/10.1038/s41586-020-2649-2), *Nature* 585, 357–362, 2020. |
| [scikit-learn](https://scikit-learn.org/) | 1.2.2 | Logistic regression, feature scaling, confusion matrices and classification metrics | F. Pedregosa et al., [Scikit-learn: Machine Learning in Python](https://jmlr.org/papers/v12/pedregosa11a.html), *JMLR* 12, 2825–2830, 2011. |
| [Matplotlib](https://matplotlib.org/) | 3.8.0 | Pipeline diagram, learning curves and diagnostic figures | Matplotlib Developers, *Matplotlib* 3.8.0. |
| [Pillow](https://python-pillow.org/) | 10.2.0 | Image loading, conversion, saving and evaluation panels | Pillow Contributors, *Pillow*, Python Imaging Library fork, 10.2.0. |
| [SciPy](https://scipy.org/) | 1.11.4 | Connected-component labeling with `scipy.ndimage.label` in `prediction/src/road_edges.py` | SciPy Developers, *SciPy* 1.11.4. |

### Visual architecture

The three convolutional layers of the V8 visual encoder follow the Atari network of V. Mnih et al., [Human-level control through deep reinforcement learning](https://doi.org/10.1038/nature14236), *Nature* 518, 529–533, 2015. Our implementation takes one grayscale frame, adds 6 × 8 adaptive average pooling and uses a supervised three-action classifier. V8 was trained from demonstrations without importing Atari weights.

### Environment and acknowledgments

We thank the EPFL CS-433 Machine Learning teaching team for course guidance and infrastructure. *Mario Kart: Super Circuit* is a trademark of Nintendo / Intelligent Systems. The project uses the game for academic research and does not distribute ROMs.

The legacy RL backend and its `ReinforceLearning/src/retro_test.py` use [Stable Retro](https://github.com/Farama-Foundation/stable-retro). The evaluated pipeline uses mGBA. The local Reference checkout of [MarioKartSuperCircuit-GbAdvance](https://github.com/LorenzoSimoncini2/MarioKartSuperCircuit-GbAdvance/tree/0e5c54ba0eb12e876eb2f2dd41fdeeb71946b8a6) served as a game-integration reference. We found no license file in that checkout and excluded it from the runtime bundle. Section 2 records the Road-PD and audio component revisions and the road detector's source of inspiration.
