# Experiment Results

## Exp 1: Fixed-Start Closed-Loop Comparison

### Setting

- Track: Peach Circuit, Race/GP with AI opponents.
- Start state: fixed `mgba_start.state`  
  SHA-256 `A1D532BB88A45DB71981F751734FA6823B575262FB7CE2A2AB34B25F279EC5DB`.
- Control cadence: 4 emulator frames per decision, about 15 Hz.
- Steering limit: `max-steer-seconds=0.3`.
- Timeout: 180 seconds per run.
- Each condition is evaluated once (`r1`). No repeated-run averaging is performed because AI-opponent collisions are highly random in this environment.

Only the four conditions that completed three laps are reported in the main table. The other two configurations timed out before finishing three laps and are not included in the comparison. The single-run times below are descriptive; they are not treated as a clean ranking of model capability.

### Results

| Condition | Model / controller | Finished | Time (s) | Decisions | Sources | State recover |
|---|---|---:|---:|---:|---|---:|
| `pure_bc` | V8 only | Yes, 3 laps | **92.67** | 854 | `v8=854` | 0 |
| `fusion_state_cap_vision` | V8 + PD 25/75 + State Head v2 | Yes, 3 laps | **93.81** | 866 | `fusion=847`, `v8_fallback=9`, `state_recover_v8=10` | 1 entry, 10 decisions |
| `fusion_state_cap_terrain` | V8 + PD 25/75 + State Head v2 + terrain | Yes, 3 laps | **104.44** | 971 | `fusion=854`, `v8_fallback=35`, `state_recover_v8=82` | 9 entries, 82 decisions |
| `pd_terrain` | PD + terrain, V8 fallback | Yes, 3 laps | **117.58** | 1097 | `pd=1091`, `v8_fallback=6` | 0 |

### Analysis

1. **PD and V8 can both complete the course independently.**  
   `pure_bc` uses only the V8 visual policy and finishes three laps in 92.67 seconds.  
   `pd_terrain` is PD-primary (`pd=1091/1097` decisions) and also finishes three laps in 117.58 seconds; V8 fallback is used only six times. This shows that the road-following PD controller and the visual BC model are each capable of completing the full race under their respective conditions.

2. **PD provides short-horizon preview and is suitable as a predictive guidance source.**  
   The PD controller uses a lookahead road row (`lookahead_row`), target offset, heading error, and a derivative term (`k_d * derivative`). These give it short-term trend information about how the road/error is evolving, not just the instantaneous road position. It is therefore a useful source of short-horizon candidate guidance for a later blind-assistant interface. Its lap time is slower than pure V8, so its value is not raw speed: PD offers a stable, interpretable control signal for normal road following and for early trend cues.

3. **Pure V8 is effective on this track.**  
   `pure_bc` completes three laps in 92.67 seconds and needs 854 decisions. Because the environment has random AI-opponent collisions, this single-run time is not a strict measure of model capability; its main significance is that the V8 behavior-cloning model can complete the full race on the training distribution.

4. **Both completed state-aware fusion conditions recover from errors.**  
   In `fusion_state_cap_vision`, the state head triggers once and keeps V8 recovery active for 10 decisions before returning to fusion. In `fusion_state_cap_terrain`, it triggers 9 times (82 recovery decisions total) and still completes three laps. The state machine therefore switches from normal fusion to V8 recovery when the visual state indicates a recoverable error, and returns to the normal controller afterward. This provides evidence that the fusion + recovery strategy improves robustness rather than simply following a fixed controller.

5. **The Race/GP environment contains real disturbance from AI opponents.**  
   The game has built-in robot racers, so collisions and traffic are unavoidable. Lap time is therefore not a clean measure of model superiority: a faster run may benefit from fewer collisions. The more meaningful binary criterion in this noisy environment is whether the system still finishes three laps. Completing the race despite opponent-induced disturbances is evidence of robustness and is relevant to a blind-player assistance setting, where external disturbances and imperfect execution are also present.

### Limitation

The table contains one run per condition. Because AI opponents introduce random collisions and traffic, completion time is not a clean measure of model capability and should not be interpreted as a precise ranking. The single-run results support the weaker claim that each reported condition is capable of completing the race in the noisy Race/GP environment. No repeated runs are planned unless the task is changed to a deterministic environment; the fixed-start Race/GP protocol is used because the current V8 and state-head models were trained on that visual distribution, while Time Trial images are out of distribution for the current models.

---

## Exp 2: Singular / Off-Road Recovery Benchmark

### Goal

Test whether the controllers can recover from singular states where road-edge geometry is unreliable: deep grass, wall/guardrail stuck, and large heading error / wrong way.

### What the teammate needs to do

1. Save fixed singular states in `SupervisedLearning/eval_states/`.
2. Run four controllers on every saved state for 10 seconds (about 600 game frames = 150 decisions).
3. Parse each `decisions.jsonl` with the pre-registered success criterion below.
4. Write the summary to `Report/Write/experiments/exp2_singular_recovery.json`.

#### Number of states

- **Minimum K=3**: one deep grass, one wall-stuck, one yaw/wrong-way state. This is a qualitative case study only; do not report it as a recovery rate.
- **Recommended K=6**: two states per category; then report both per-category rates and overall `k/K`.

State categories:

- Deep grass/off-road: `terrainType == 4`, road edges invisible or severely incomplete.
- Wall/guardrail stuck: `speed <= 250` and kart heading points into the wall.
- Large yaw / mild wrong-way: kart heading is far from the track tangent after oversteering.

### Step 1: Save singular states

Use the fixed Race/GP environment and the original `mgba_start.state`; do not overwrite it.

```powershell
$PY = "D:\Anaconda\python.exe"
$SL = "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning"
$V8 = "$SL\checkpoints\bc_model_v8.pt"
$HEAD = "$SL\checkpoints\state_head_v2.pt"

New-Item -ItemType Directory -Force -Path "$SL\eval_states" | Out-Null
```

Manually drive into a singular state, stop or pause the game, then run:

```powershell
& $PY "$SL\save_state.py" `
  --output "$SL\eval_states\singular_01.state"
```

Repeat for `singular_01.state` through `singular_03.state` (or `singular_06.state`). Each state also creates a telemetry file with the same basename and `.json` suffix, e.g. `singular_01.json` (not `singular_01.state.json`).

Check the state:

```powershell
Get-Content "$SL\eval_states\singular_01.json"
Get-FileHash "$SL\eval_states\singular_01.state" -Algorithm SHA256
```

Confirm the state matches its category before running controllers. Do not change the category labels after seeing the results.

### Step 2: Run four controllers per state

For each state, set `$S` to that state path and rebuild `$EVAL` because it contains the state path:

```powershell
$S = "$SL\eval_states\singular_01.state"

$EVAL = @(
  '--state', $S,
  '--v8', $V8,
  '--max-seconds', '10',
  '--max-decisions', '150',
  '--frame-every', '0',
  '--progress-every', '15'
)

$STATEARGS = @(
  '--state-head', $HEAD,
  '--recover-enter-prob', '0.8',
  '--recover-enter-frames', '3',
  '--recover-exit-prob', '0.05',
  '--recover-exit-seconds', '0.5',
  '--recover-min-seconds', '0.5',
  '--recover-startup-grace', '0',
  '--recover-max-seconds', '1.0',
  '--recover-cooldown', '0.5'
)
```

Note: use `--recover-startup-grace 0` in Exp 2. The 2-second grace used in race-start experiments would prevent recovery from being evaluated at the beginning of the 10-second singular-state window.

Run the four required controllers:

```powershell
# 1. PD only, vision without terrain telemetry
& $PY "$SL\v8_road_pd_drive.py" @EVAL --mode pd --no-pd-use-terrain `
  --log-dir "$SL\log\exp2\singular_01_pd_vision"

# 2. PD with terrain telemetry
& $PY "$SL\v8_road_pd_drive.py" @EVAL --mode pd --pd-use-terrain `
  --log-dir "$SL\log\exp2\singular_01_pd_terrain"

# 3. Pure V8
& $PY "$SL\v8_road_pd_drive.py" @EVAL --mode v8 `
  --log-dir "$SL\log\exp2\singular_01_pure_bc"

# 4. Fusion 25/75 + state head, vision only
& $PY "$SL\v8_road_pd_drive.py" @EVAL @STATEARGS --mode fusion `
  --no-pd-use-terrain --w-v8 0.25 --w-pd 0.75 --threshold 0.15 `
  --log-dir "$SL\log\exp2\singular_01_fusion_state_vision"
```

Optional fifth controller:

```powershell
# 5. Fusion 25/75 + state head + terrain
& $PY "$SL\v8_road_pd_drive.py" @EVAL @STATEARGS --mode fusion `
  --pd-use-terrain --w-v8 0.25 --w-pd 0.75 --threshold 0.15 `
  --log-dir "$SL\log\exp2\singular_01_fusion_state_terrain"
```

Repeat for every `singular_XX.state`. Each run requires loading the Lua file printed by the script into mGBA.

### Step 3: Success criterion and summary

Pre-registered success criterion (do not change after inspecting results):

A controller is counted as `recovered = true` if, within the 10 seconds (600 game frames) after loading the singular state:

1. The kart returns to valid road: `terrainType != 4`, and at least 3 consecutive decisions have `pd_fresh == true` and `pd_usable == true`;
2. The kart advances at least one new checkpoint (`cp` increases / `checkpoint_delta >= 1`) while not driving backwards (`isGoingBackwards` is not wrong-way in those decisions).

For each `(state_id, category, controller)`, record:

- `recovered` (`bool`)
- `time_to_recover_s` (if recovered)
- `state_head_first_trigger_s` (if state head is used)
- `state_timeouts`
- `final_speed`
- `final_terrain`
- `checkpoint_delta`

Write the aggregate to `Report/Write/experiments/exp2_singular_recovery.json`, including:

- `timestamp`, `git_commit`, `device`
- per-state/per-controller results
- per-controller total recovery rate `k/K`
- per-category recovery rate (wall, grass, yaw)
- median/mean recovery time on the successful subset

The repository does not currently have an automatic Exp 2 aggregation script, so the teammate should parse the saved `decisions.jsonl` files and fill this JSON without changing the pre-registered success criterion.
