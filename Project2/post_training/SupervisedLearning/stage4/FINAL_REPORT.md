# Stage 4 Correction Fine-tuning — 最终交付报告

> **重要更正（评估口径）**：初版报告把 Baseline 全 24 例报告的 50% 恢复率直接与候选 tuning/sealed 子集的 100% 比较，案例集与 scoreable 分母均不同，该比较不成立。详见 `stage4/COMPARABILITY_AUDIT.md`。已完成严格配对、12 例独立恢复回归与 20 起点无扰动回归；结论见第 4、5 节。

## 1. 数据清单与验收

### 正式来源（白名单 + manifest 双重筛选）

| 来源 | 范围 | Episode | Pairs | A / Right+A / Left+A |
|---|---|---|---|---|
| Original Demonstration | `demonstrations/collect_racing_20261202_220618.npz` | 1 | 592 | 318 / 108 / 166 |
| Controlled Recovery (3A) | `formal_stage3a_...batch01` + `batch02` 的 `success/` | 20 | 1225 | 514 / 310 / 401 |
| Policy Correction (3B) | `formal_stage3b_...batch01` 的 `success/` | 13 | 903 | 406 / 197 / 300 |

- 34 个正式 episode 核心字段/长度校验全部通过；3A/3B manifest 均为 `outcome=success` 且 `data_source` 正确。
- 排除 13 个非正式文件（3A archive 2、integration 3、stage2 smoke 2、验收/pilot/旧测试 6）；sealed/tuning 未进入训练。
- 分组划分（`stage4/split_manifest.json`）：train 22 eps/1947 pairs、val 8/458、test 4/315，parent-race 组原子隔离，无泄漏。

## 2. 训练配置

- 起点：`checkpoints/bc_model_v8.pt`，SHA-256 `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d`（未覆盖）。
- resume，LR `2e-4`，6 epochs，batch 64，`--correction-repeat 2`（仅过采样原示教），CPU，seed 2026。
- 四个候选独立 checkpoint：

| 候选 | 文件 | SHA-256 |
|---|---|---|
| Baseline | `checkpoints/bc_model_v8.pt` | `ed4c8257...` |
| Recovery-only | `checkpoints/bc_stage4_recovery.pt` | `1765051007fbc8aeb2d49950fa150e9d587dc7d96124143afa3f962048345a10` |
| Policy-only | `checkpoints/bc_stage4_policy.pt` | `a6b903207cdadfc624d2bf4997882f83cf479d537d1857ca2150806b4958df50` |
| Combined | `checkpoints/bc_stage4_combined.pt` | `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2` |

## 3. 离线指标（仅参考）

| 候选 | best epoch | val macro_recall | test macro_recall |
|---|---|---|---|
| Recovery-only | 2 | 0.575 | 0.629 |
| Policy-only | 3 | 0.580 | 0.631 |
| Combined | 3 | 0.600 | 0.668 |

## 4. 闭环评估（真实模拟器，统一配置）

Baseline 复用 Stage 1.4 已有报告（checkpoint SHA 一致，`log/baseline/stage1_4_A_normal_fair_report` 与 `stage1_4_C_perturbed_full_report`）：
- 无扰动：20/20 完赛，名次全 8，前四率 0。
- 扰动：24/24 完赛，可评分恢复 10/20=50%，恢复中位数 146.5 帧。

Tuning（6 个 tuning 扰动案例 + 1 正常，checkpoint 各自）：

| 候选 | 无扰动完赛 | 扰动完赛 | 可评分恢复 | 恢复中位数 | 名次 |
|---|---|---|---|---|---|
| Combined | 1/1 | 6/6 | 3/3 (100%) | 164 帧 | 8 |
| Recovery-only | 1/1 | 6/6 | 2/4 (50%) | 68 帧 | 8 |
| Policy-only | 1/1 | 6/8 (0.75) | 1/3 (33%) | 71 帧 | 8 |

Sealed_test（仅对 tuning 选出的最佳候选 Combined，6 个 sealed 扰动案例 + 1 正常）：
- 无扰动完赛 1/1，名次 8。
- 扰动完赛 6/6，可评分恢复 3/3 (100%)，恢复中位数 113 帧，P90 185 帧。
- 逐例：`tune_left_a_18_f2100` 185 帧、`test_left_only_45_f11400` 62 帧、`test_right_a_18_f5400` 113 帧成功；3 例恢复超时但仍完赛。

### 口径纠错与扩大回归

- 初版把 baseline 全 24 例（恢复 10/20=50%）与候选 subsets 的 3/3=100% 直接比较，案例集和 scoreable 分母均不同，不成立；完整核对见 `stage4/COMPARABILITY_AUDIT.md`。
- 严格配对（同一案例、双方均 scoreable）：tuning 3 例 baseline 1/3 vs Combined 3/3；sealed 3 例 baseline 0/3 vs Combined 3/3。
- 扩大独立回归：用与 baseline 完全相同的 12 个 training_candidate 案例（tuning 阶段未使用），Combined 10/10 scoreable 恢复成功，中位 89 帧；baseline 同集 7/11（63.6%）。这支持提升不是 tuning 小样本偶然结果。
- 无扰动 20 个受控起点回归（与 baseline A_normal_fair 相同 manifest）已完成：Combined 20/20 正式完赛，用时中位 158.1 秒；baseline 同集 20/20，用时中位 235.5 秒；逐起点 19/20 Combined 更快，平均用时比 0.685。名次显示仍为 8，不表述为名次提升。

## 5. 最佳模型选择依据

**选择 Combined（`bc_stage4_combined.pt`）**。理由：
1. 严格配对下 tuning 3 例（1/3→3/3）、sealed 3 例（0/3→3/3）均优于 baseline；扩大独立回归 12 例 training_candidate 达到 10/10，而 baseline 同集 7/11，支持恢复提升非偶然。
2. 无扰动相同 20 起点回归：完赛率 20/20 不降，用时中位 158.1 秒 vs baseline 235.5 秒，19/20 起点更快，平均用时比 0.685，支持正常驾驶能力未退化且有明显用时改善。
3. 离线 val/test macro_recall 也是三个候选最高（0.600 / 0.668）。
4. Sealed_test 最终验收：扰动完赛 100%、可评分恢复 3/3、恢复中位数 113 帧。
5. Policy-only 单独使用会损害扰动恢复（tuning 恢复仅 1/3、扰动完赛 0.75），说明必须保留 Stage 3A 恢复数据与原始示教共同训练。
6. 游戏内显示名次仍为 8；不把它表述为名次提升。不进入 Stage 5/Racing 采集。

## 6. 交付物路径

- 方案：`stage4/PLAN.md`
- 数据划分：`stage4/split_manifest.json`、`stage4/{train,val,test}_run_ids.txt`
- 训练结果：`stage4/TRAINING_RESULTS.md`、`stage4/train_logs/`
- 候选 checkpoint：`checkpoints/bc_stage4_recovery.pt`、`bc_stage4_policy.pt`、`bc_stage4_combined.pt`
- 评估案例：`stage4/cases/stage4_tuning_cases.json`、`stage4_sealed_cases.json`
- 评估脚本：`stage4/run_eval_tuning.sh`、`stage4/run_eval_sealed.sh`
- Tuning 评估：`log/stage4_tuning/{combined,policy,recovery}/`、汇总 `log/stage4_tuning/report/`
- Sealed 评估：`log/stage4_sealed/combined/`、汇总 `log/stage4_sealed/report/`
- 日志：`stage4/eval_tuning.log`、`stage4/eval_sealed.log`

## 7. 约束遵守

- 未修改/删除原始采集文件，未覆盖 v8 checkpoint。
- 未修改采集器、未做无关重构、未进行 Stage 5 Racing 数据采集。
- sealed_test 仅用于最终候选验收；tuning 仅用于候选选择；训练数据按 parent-race 分组隔离。
- 未仅凭离线 Accuracy/Loss 选择模型；最终依据真实闭环完赛率、恢复率、恢复时长与名次。
