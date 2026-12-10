# Post-training Automation Pipeline 使用说明

当前状态：Phase D 已实现。Combined 仍是唯一正式 Champion，权重为
`20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2`。

本 Pipeline 只包含两个日常入口：

1. `play_collect`：人工游戏、被动采集、逐场筛选、数据池累积。
2. `posttrain_eval`：训练 Candidate、Offline Evaluation、自动闭环 Evaluation、Recovery 回归、Baseline 复用、生成升级建议、状态查询、人工晋升和回滚。

不修改 CNN Architecture、Observation `(160,240)`、Action Space `{A, Left+A, Right+A}`；
不启用 Dual Policy；不覆盖 Combined。

本机同时加载多份 OpenMP 运行时，所有 Python 命令建议加环境变量：

```bash
export KMP_DUPLICATE_LIB_OK=TRUE
```

---

## 1. Play & Collect

沿用已实机验收的 Phase A 实现，不重复开发 Recorder。

```bash
cd MLproject2026-FSD-Full-Self-Drifting
python3 -m automation.play_collect
```

常用显式参数：

```bash
python3 -m automation.play_collect \
  --max-races 0 \
  --port 0 \
  --track-override 'race_002=Riverside Park'
```

行为：

- 获取 `automation/state/simulator.lock`。
- 连接 Passive Recorder，全程只读，不注入按键。
- 每场结束写 Session / Race / selection / Registry。
- 更新 `automation/state/dataset_state.json`。
- 退出或 Ctrl+C 后释放锁。

不训练、不启动闭环评估。

---

## 2. Post-train & Evaluate

### 2.1 Dry-run（默认数据、不训练、不碰 mGBA）

```bash
python3 -m automation.posttrain_eval --model-id dryrun_YYYYMMDD_01 --dry-run
```

默认来自 `automation/config/pipeline_defaults_v1.json` 与
`automation/config/training_profiles_v1.json`：

- Champion：动态读取 Registry 中当前 active Champion。
- Dataset Version：当前最新 `dataset_state.json`。
- Track：`Peach Circuit`。
- Profile：`single_track_v1`。
- Validation：`racing_validation_975.npz`。
- 默认历史回放：
  - `legacy_train_1947.npz`
  - `peach_racing_train_pool.npz`
- Offline Evaluation：正式模式自动执行；dry-run 跳过。
- Real-time Evaluation：正式模式自动执行；dry-run 跳过。

当前 dry-run 组成：

- Phase A 新增 Racing：166。
- Legacy 去重后：1562（原始示教 207 + controlled recovery 767 + policy correction 588）。
- Peach Racing Pool：1957。
- 去重移除：385（Legacy 与 Pool 共有的 v8 原始示教）。
- 训练集总计：3685，全部 Peach Circuit。
- Validation：975。
- Test/sealed：不进入训练与调参。

### 2.2 正式运行

```bash
python3 -m automation.posttrain_eval --model-id candidate_YYYYMMDD_01
```

正式模式自动执行：

1. 动态解析当前 Champion。
2. 读取默认或指定 Dataset Version。
3. 构建去重训练池。
4. 调用现有 Trainer 生成 Candidate。
5. 执行 Candidate Offline Evaluation。
6. 通过现有 `baseline_eval.py` 执行 Peach Normal Driving 闭环。
7. 通过现有 `baseline_eval.py` 执行 Recovery 闭环。
8. 复用有效历史 Champion Baseline，不重跑历史基线。
9. 生成 `automation/reports/<model_id>/evaluation.json`。
10. 按 `promotion_rules_v1.json` 给出 Promote / Retain / Inconclusive 建议。

正式模式在闭环执行期间持有 `simulator.lock`；Training 本身不持锁。

### 2.3 显式实验参数

```bash
python3 -m automation.posttrain_eval \
  --model-id candidate_experiment_01 \
  --profile single_track_v1 \
  --parent Champion \
  --track 'Peach Circuit' \
  --pool-version <dataset_version> \
  --replay <extra.npz> \
  --replay-track <extra.npz>=Peach\ Circuit \
  --val-data <validation.npz> \
  --repeat-source <npz>=2
```

可以跳过单个评估层：

```bash
--skip-offline
--skip-closed-loop
--skip-evaluate
```

不建议日常使用这些跳过参数。

---

## 3. 中断与恢复

每个模型在 `automation/state/jobs/<model_id>.json` 保存任务状态与原始请求。
已完成步骤不会重复执行。

查询状态：

```bash
python3 -m automation.posttrain_eval --action status
python3 -m automation.posttrain_eval --action status --model-id candidate_01
```

恢复全流程：

```bash
python3 -m automation.posttrain_eval --action resume --model-id candidate_01
```

仅恢复未完成的 Evaluation，不重新训练：

```bash
python3 -m automation.posttrain_eval --action resume-evaluation --model-id candidate_01
```

如果 mGBA、Lua Bridge、ROM、state manifest 或 cases 未就绪：

- 任务状态为 `blocked`。
- 已完成的 Training / Offline 结果保留。
- 建议为 `Inconclusive`。
- 修正条件后用 `--action resume-evaluation` 继续，不会重新训练 Candidate。

---

## 4. 晋升与回滚

晋升建议不会自动改变 Champion。只有显式人工确认才写入 Registry。

```bash
python3 -m automation.posttrain_eval \
  --action promote --model-id candidate_01 --confirm
```

晋升门槛：

- Candidate 必须处于 `evaluated`。
- 评估报告必须存在。
- 建议必须是 `promote`。
- 必须显式 `--confirm`。
- dry-run Candidate 不可晋升。
- 未完成评估的 Candidate 不可晋升。
- 决策为 `retain` 或 `inconclusive` 的 Candidate 不可晋升。

回滚到历史模型：

```bash
python3 -m automation.posttrain_eval \
  --action rollback --model-id stage4_combined --confirm
```

回滚只追加 Registry 记录，不覆盖任何权重文件。

晋升后下一轮 `posttrain_eval` 会自动使用新 Champion 作为 parent。

---

## 5. 产物位置

- 数据池：`automation/state/dataset_registry.jsonl`、`dataset_state.json`
- 模型版本：`automation/state/model_registry.jsonl`
- Baseline：`automation/state/baseline_registry.jsonl`
- 任务状态：`automation/state/jobs/<model_id>.json`
- Candidate：`automation/models/candidates/<model_id>/`
- 报告：`automation/reports/<model_id>/evaluation.json`
- 建议：`automation/reports/<model_id>/recommendation.json`
- 闭环原始日志：`automation/evaluation/<model_id>/normal`、`/recovery`
- 最近结果：`automation/state/last_pipeline_result.json`

---

## 6. 起点与训练口径（2026-12-08 审计修复后）

- 默认正常驾驶起点：`stage6/evaluation/cases/normal_start_a1_only.json`
  - 仅 `standing_grid_a1` = `checkpoints/mgba_start.ss0`。
  - 候选侧重复 3 次（3 次），基线侧复用历史 Combined A1 基线。
- `standing_grid_a2`（`checkpoints/mgba_countdown_native_v2.state`，同起跑线不同倒计时）
  **不进入默认 Normal Evaluation，也不进入 Promotion Evidence**；
  仅用于显式 start-state robustness 实验，manifest 为 `normal_start_2.json`。
- Recovery 起点：`stage6/evaluation/cases/normal_start_a1_only.json`（`mgba_start.ss0`）
  与 `tuning_3.json` 一起使用，每个扰动 case 携带声明的 expected start telemetry。
- **评估前起点资格校验**：存档存在 + SHA 一致 + start_class 受支持 + expected telemetry 通过
  driving-state fitness；不合格则整个闭环 `blocked`，不会产出无效实验。
  证据生成（不启动模拟器）：`python3 -m automation.verify_start_states`。
- 训练配方：6 epochs、LR 2e-4、batch 64、`--correction-repeat 2`（对齐 Stage 4 已验证配方），
  独立 Validation 进入 Trainer split 并参与 checkpoint 选择，逐 epoch checkpoint 保留。
- 审计详情见 `AUTOMATION_PIPELINE_AUDIT_REPORT.md`。

## 7. 数据产品（2026-12-08 数据时序修复后）

- 构建命令：`python3 -m automation.build_datasets`（`--dry-run` 只统计不落盘）。
- 配置：`automation/config/data_sources_v1.json`（来源）、`automation/config/data_products_v1.json`（产品矩阵）。
- 产物目录：`Project2/SupervisedLearning/stage7/data/`，每个产品一个 `.npz` + 一个 `.manifest.json`，
  外加汇总 `build_report.json`。
- 三个 builder 版本（标签定义互相独立，不对历史数据统一平移标签）：
  - A `strict_legacy_v1`：历史监督定义（窗口四帧全等），用于对照。
  - B `transition_f_v1`：F 帧 retrospective 标签，保留 turn-start / turn-end / rapid-correction。
  - C `transition_f1_v1`：F+1 帧 prospective **候选**标签定义（F+1 不是已证明的部署延迟）。
- Cadence Matching 约 6.3 帧为独立实验项（`cadence_matching.enabled = false`），
  标签定义与采样节奏互不绑定；4 帧 anchor cadence 保留为默认。
- 逐样本溯源字段：`observation_frame`、`label_frame`、`source_timing_mode`、`anchor_gap_frames`、
  `source_session`、`source_race`、`source_sample_identity`、`builder_version` 等；
  历史主动采集数据（v8 replay、Stage 3A/3B、Stage 4 legacy）的 `observation_frame` 记为 `unknown`。
- 部署侧时序观测（只增观测，不改 Real-time 执行、不启动闭环）：
  `python3 .../baseline_eval.py --timing-probe` 会记录真实截图响应帧
  （`screenshot_frame`）与新动作首次 keysRead 生效帧（`action_effective_frame`）。

## 8. 当前限制

- 默认闭环只使用现有 Peach 合法起点 A1 与 `tuning_3.json`，不新增起点 State。
- `normal_3.json` 的 `start_delay_*` 属撞墙/脱轨起点，已被资格校验拒绝，不再用于正常驾驶评价。
- 精确部署延迟仍未测出；`transition_f1_v1` 的 F+1 只是数据重建定义。
- 默认多地图训练未启用；跨地图候选必须显式配置。
- 自动闭环需要 mGBA、Lua Bridge、Accessibility 权限和 ROM 就绪。
- 不自动晋升；建议只供人工确认后使用。
