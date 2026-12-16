# Stage 3 Recovery Pilot Plan

- Pilot cases: 3
- Selection: training candidates only; tuning and sealed-test excluded
- Teacher labels: A / A+Left / A+Right only

| Order | Case | Baseline | Release state | Evidence |
|---:|---|---|---|---|
| 1 | `train_right_only_12_f3300` (Right, 12f) | failed | lap=0, cp=16, speed=742, terrain=2 | wrong=28, low-speed=14, off-road=30 |
| 2 | `train_left_a_18_f4200` (Left+A, 18f) | failed | lap=0, cp=28, speed=442, terrain=2 | wrong=37, low-speed=2, off-road=9 |
| 3 | `train_release_12_f1500` (Release, 12f) | failed | lap=0, cp=28, speed=738, terrain=2 | wrong=21, low-speed=5, off-road=25 |
