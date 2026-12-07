# Stage 4 评估口径核对与更正

## 1. 核对结论：原 FINAL_REPORT.md 的比较口径不一致

经逐案例核对，`FINAL_REPORT.md` 中 baseline 与候选**并非使用完全相同的案例和统计口径**：

| 项目 | Baseline（Stage 1.4 历史报告） | 候选 tuning/sealed 报告 | 问题 |
|---|---|---|---|
| 扰动案例集 | 24 例：12 training + 6 tuning + 6 sealed | tuning 仅 6 例、sealed 仅 6 例 | 案例集不同，不可直接对比 |
| 恢复率分母 | 24 例中 20 例 scoreable（4 例未触发/超时），10/20=50% | tuning 6 例中 3 例 scoreable，3/3=100%；sealed 6 例中 3 例 scoreable，3/3=100% | 分母不同，100% vs 50% 被高估 |
| 无扰动 | 20 个受控起点（`eval_states_manifest.json`） | 1 个正常起点 | 样本量完全不同 |

原报告 "baseline 50% → combined 100%，+50pp 超过放行线" 的说法**不成立**，特此更正。

## 2. 严格配对比较（同一案例、双方均 scoreable）

| 案例集 | 配对数 | Baseline | Combined |
|---|---|---|---|
| tuning | 3 | 1/3 (33%) | 3/3 (100%) |
| sealed_test | 3 | 0/3 (0%) | 3/3 (100%) |

严格配对下 Combined 仍明显优于 baseline，但样本很小。

## 3. 扩大独立回归（与 baseline 相同 12 例 training_candidate 案例）

使用与 baseline `stage1_4_C_perturbed_full_*` 完全相同的 12 个 training_candidate 案例、相同 checkpoint 起点与配置，对 Combined 重跑：

| 案例集 | Baseline | Combined |
|---|---|---|
| training_candidate 12 例 | 7/11 scoreable (63.6%) | **10/10 scoreable (100%)**，恢复中位 89 帧 |

Combined 在 tuning 阶段**未使用过的 12 个训练候选案例**上达到 100% 可评分恢复，说明提升不是 tuning 小样本偶然结果。

逐例（Combined）：`train_left_a_06_f0300` 317 帧、`train_left_a_18_f4200` 50 帧、`train_left_only_12_f2400` 195 帧、`train_left_only_24_f7200` 174 帧、`train_release_12_f1500` 52 帧、`train_release_24_f6000` 60 帧、`train_right_a_06_f0900` 95 帧、`train_right_a_18_f5100` 208 帧、`train_right_only_12_f3300` 83 帧、`train_right_only_24_f8400` 50 帧成功；`train_left_a_30_f9600`、`train_right_a_30_f10800` 未触发评分。

## 4. 无扰动扩大回归：已完成（20 起点逐项配对）

重新加载 mGBA Lua 脚本后，用与 baseline A_normal_fair 完全相同的 20 个受控起点（`log/baseline/eval_states_manifest.json`）对 Combined 重跑成功，20/20 正式完赛，名次显示均为 8。逐起点配对结果：

| 指标 | Baseline | Combined |
|---|---|---|
| 正式完赛 | 20/20 | 20/20 |
| 用时中位数 | 235.5 秒 | 158.1 秒 |
| 平均用时比（Combined/Baseline） | — | 0.685（快 31.5%） |
| Combined 更快的起点 | — | 19/20 |

这推翻了此前"名次未提升、无扰动不退化仅为单起点观察"的保守结论：在相同 20 起点上 Combined 完赛率不降，且实际完赛用时显著缩短（19/20 更快）。注意名次显示仍为 8（游戏内 place_display_candidate），与用时改善并存，可能是终点名次计算与用时解耦；不把它表述为"名次提升"。

## 5. 当前结论

- 纠正后的严格配对 + 独立 12 例恢复回归 + 20 起点无扰动回归，三者一致支持 Combined 作为最佳候选。
- 恢复能力：tuning 3/3 vs base 1/3；sealed 3/3 vs base 0/3；独立训练候选 10/10 vs base 7/11。
- 无扰动：20/20 完赛，用时中位 158.1s vs baseline 235.5s，19/20 起点更快。
- 原始报告的高估来自案例集/分母不一致，已更正；扩大回归结果不依赖 tuning 小样本。
