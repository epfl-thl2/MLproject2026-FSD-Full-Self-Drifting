# Post-training Automation Pipeline 设计（待确认）

- 日期：2026-12-08
- 状态：**只完成盘点与设计，不实现、不训练、不运行闭环实验。等待确认后进入实现。**
- 范围：仅 `PostTraining.md` 内的 Collection / Data Selection / Post-training / Evaluation 四环节自动化。
- 当前正式交付模型（初始 Champion）：`checkpoints/bc_stage4_combined.pt`。
- 设计原则：优先复用已验收代码；不修改 CNN / Observation / Action Space；不覆盖 Combined；不扩大任务范围；全部规则与产物可追溯、可重复、可人工确认。

---

## 1. PostTraining.md 当前任务范围及完成状态

`PostTraining.md`（工作区根目录）定义的权威阶段顺序是 **Recovery 先行、Racing 后行**：Stage 1 Baseline、Stage 2 Perturbation、Stage 3A Controlled Recovery Collection、Stage 3B Policy Correction Collection、Stage 4 Correction Fine-tuning、Stage 5 Racing Demonstration、Stage 6 Racing Fine-tuning。

| 阶段 | 已有结果 | 当前状态 | 对自动化的含义 |
|---|---|---|---|
| Stage 1 v8 基础驾驶验证 | `log/drive_20261129_215925` 等历史闭环日志 | 已完成 | 作为历史基线来源，不重跑 |
| Stage 2 扰动恢复评估 | `stage4`/`stage6` 的 tuning 与 closed-loop 日志、`src/evaluation.py::RecoveryTracker` | 已完成 | 恢复判定逻辑可直接复用 |
| Stage 3A Controlled Recovery | 20 个 `controlled_recovery` 案例、`stage4/split_manifest.json` | 已完成 | 有效 Recovery 白名单模式可复用 |
| Stage 3B Policy Correction | `policy_correction` 接管采集、`src/control_source.py` | 已完成 | 控制来源语义可复用，但 Passive Recorder 尚未接入 |
| Stage 4 Correction Fine-tuning | Stage 4 Combined 已作为正式交付模型 | 已完成并采纳 | Combined = 初始 Champion |
| Stage 5 Racing Demonstration | Riverside / Peach Racing 原始采集与质量报告 | 已完成 | Racing 筛选规则可复用 |
| Stage 6 Racing Fine-tuning | Peach V / Peach C 训练与闭环评估完成，但未证明可靠提升 | 已完成但未采纳 | 归档为 Candidate/Archived，不继续调 Racing |
| Dual Policy Selector | 实现、功能测试、正式 ×3 闭环完成，但未证明优于单模型 | 已完成但未采纳 | 暂停，不纳入本 Pipeline 的训练或升级路径 |

**结论**：PostTraining.md 的实验任务已经完成到“Racing 候选未采纳、Combined 保留”的状态。本 Pipeline 不重开实验，只把这些已经存在的采集、筛选、训练、评估能力串成日常可重复流程。

---

## 2. 自动化 Pipeline 总体设计

### 2.1 两条统一入口

| 入口 | 命令形态 | 负责范围 | 不负责 |
|---|---|---|---|
| Play & Collect | `python -m automation.play_collect --output-root ... [--max-races N] [--port 0]` | 连接/启动 Passive Recorder；逐场切分；逐场识别地图；原始落盘；逐场质量检查与筛选；累积训练池；生成简洁摘要 | 不训练、不启动闭环评估、不替换模型 |
| Post-train & Evaluate | `python -m automation.posttrain_eval --track PeachCircuit --pool-version <v> --parent Champion --profile incremental_v1 --model-id <id>` | 组训练池；生成 Candidate；Offline Evaluation；按配置执行闭环 Evaluation；复用 Baseline；生成升级建议 | 不静默 Promote；不在人工游戏时抢占 mGBA |

两个入口完全独立。采集不因为数据不足而阻塞；训练与闭环评估只在明确配置后执行。

### 2.2 四个核心模块（薄封装，不造框架）

```
automation/
  cli.py          # 两个入口的参数解析与状态检查
  collect.py      # 包装 PassiveRecorder + 逐场地图解析
  select.py       # 包装现有筛选器，产出分类与数据池版本
  train.py        # 包装 src.trainer，产出 Candidate 与 manifest
  evaluate.py     # 包装 offline / realtime 分析与 Baseline Registry
  common.py       # 路径、ID、SHA、JSONL append、锁、摘要
  config/
    selection_rules_v1.json
    calibration/<track>.json
    training_profiles_v1.json
    promotion_rules_v1.json
  state/
    dataset_registry.jsonl
    model_registry.jsonl
    baseline_registry.jsonl
    simulator.lock
  models/candidates/<model_id>/
  reports/<model_id>/
```

这是**薄的编排层**：实际数据读写、CNN 训练、闭环执行、分析规则仍调用现有脚本/模块。不引入数据库、服务、消息队列或大量新依赖。

### 2.3 状态与幂等

- 所有 registry 为 **append-only JSONL**；同一 `event_id` 重复写入会被忽略。
- 每场 Race、每次筛选、每次训练、每次评估都有 `status`：`pending / running / completed / failed / skipped`。
- 中断后重跑同一命令时，读取已有状态产物继续，不覆盖已完成的原始数据和历史结果。
- 原始数据一旦写入永不修改；重新筛选只新增分类与分析产物。
- 模拟器控制权用 `state/simulator.lock`（PID + 时间戳 + 用途）做最小互斥；Play & Collect 持锁期间，闭环 Evaluation 拒绝启动；训练本身不占模拟器。

---

## 3. 四个核心模块的输入、输出及接口

| 模块 | 输入 | 输出 | 复用的现有实现 | 新增职责 |
|---|---|---|---|---|
| Collection | mGBA 画面与按键；Recorder 配置；session/race 边界；逐场地图证据 | `session_dir`（`frames.jsonl`、`screenshots/`、逐 race `frames.jsonl/events.jsonl/summary.json`、`session_summary.json`、`session_index.json`） | `src/passive_recorder.py`、`passive_bridge.py`、`PassiveRaceTracker`、`repair_trailing_jsonl()`、`--analyze` | 启动/连接；逐场地图解析；session 索引；逐场摘要触发 |
| Data Selection | `session_dir/race_00N`；`selection_rules_v1.json`；地图校准状态；已有 dataset registry | 逐样本 `selection.jsonl`（Racing/Recovery/Invalid/Uncertain）；`selection_summary.json`；版本化 NPZ；`dataset_registry.jsonl` 新条目 | `stage6_build_dataset.py::derive_racing()`、`stage6_peach_prepare.py`、`src/passive_recorder.py::compatible_action/decision_samples`、`src/evaluation.py::RecoveryTracker`、`src/dataset.py` | 四类统一分类；去重键；规则 SHA；数据池版本 |
| Post-training | `dataset_version`；`track_scope`；`training_profile`；`parent_model_id`；seed | `models/candidates/<id>/model.pt`、`manifest.json`、`train_log.json`、`model_registry.jsonl` 条目 | `src/trainer.py`、`src/model.py::build_checkpoint/load_weights_for_finetune`、`src/dataset.py::split_runs` | 候选路径隔离；parent/dataset/lineage 记录；训练配置版本化 |
| Evaluation | Candidate；`baseline_registry.jsonl`；起点清单；评估配置；冻结分析规则 | `reports/<id>/offline.json`、`closed_loop.json`、`analysis.json`、`recommendation.json` | `stage6_offline_eval.py`、`stage6_peach_offline_eval.py`、`src/evaluation.py::build_report`、`src/baseline_eval.py`、`stage6_normal_start_analysis.py`、`stage6_peach_closed_loop_analysis.py` | 统一入口；Baseline 复用判定；按地图/起点分桶；升级建议 |

### 3.1 Collection 接口细节

- 输入配置：`--output-root`、`--max-races`、`--port 0`、`--capture-every 4`、`--track-override '<race_id>=<track_id>'`（可选）、`--label human_passive_recording`。
- 输出 `session_index.json` 新增字段：`session_id`、`created_at`、`races[]`，每场含 `race_id`、`track_id`、`track_name`、`track_status`（confirmed/uncertain/unknown/user_confirmed）、`track_evidence`、`raw_sha256`、`frame_range`、`samples_written`、`selection_status`。
- Recorder 本体保持**纯被动**：Lua 模板明确不含 `setKeys / STEP / RELEASE / SAVE / LOAD`（`Project2/ReinforceLearning/src/passive_bridge.py:21-23`），已有测试 `tests/test_passive_recorder.py:41-79` 验证。Pipeline 不调用 `pause_game()` / `resume_game()` 等注入路径。
- 控制来源：会话级 `data_source=human_passive_recording` 已有；新增逐样本 `control_source=human` 由 Passive Recorder 的键来源直接写入，不读取任何模型输出。AI 驾驶输出不会进入 Passive JSONL，因此不会误当人工示教。

### 3.2 Selection 接口细节

逐样本分类输出字段：`sample_key`、`session_id`、`race_id`、`frame_number`、`frame_end`、`screenshot_sha256`、`track_id`、`track_status`、`category`、`reasons[]`、`rule_version`、`split`、`npz_path`、`npz_sample_index`。

- `Racing`：四帧窗口一致 + 合法 Action + 正常地形/正向/速度条件满足；保留稳定直行、正常过弯、回正、轻微修正；不按最快圈筛选，不因整圈慢而丢弃。
- `Recovery`：异常区间后的有效纠偏；必须同时满足异常发生、人工接管、稳定恢复事件、重新建立正向进度；无效纠偏不进入 Recovery。
- `Invalid`：不兼容 Action、缺失截图/标签、重复或内容损坏。
- `Uncertain`：地图未确认、恢复有效性不足、遥测矛盾；保留但默认不进训练。

### 3.3 Training 接口细节

`training_profiles_v1.json` 示例逻辑（不是固定阈值）：

| profile | 数据组合 | 用途 |
|---|---|---|
| `single_track_v1` | 指定 track 的新增 Racing/Recovery + 明确声明的历史 replay | 单地图增量 |
| `multi_track_v1` | 明确列出多个 track 的数据池版本与比例 | 跨地图（当前默认不启用） |
| `full_replay_v1` | Champion 训练时的全部有效历史 + 新数据 | 防遗忘对照 |

每次训练写入 `manifest.json`：`model_id`、`parent_model_id`、`parent_model_sha256`、`dataset_version`、`dataset_sha256`、`composition`（按 track/category/source 计数）、`training_params`、`seed`、`train_log_path`、`best_checkpoint_path`、`candidate_model_sha256`、`created_at`。输出路径永远在 `automation/models/candidates/<id>/`，不会指向 Champion 文件。

### 3.4 Evaluation 接口细节

`recommendation.json` 字段：`model_id`、`baseline_ids`、`per_track_results`、`start_class_buckets`、`decision`（promote/retain/inconclusive）、`reasons[]`、`rule_version`、`needs_human_confirmation=true`。Upgrade 只生成建议；实际 Champion 指针变更必须人工执行显式命令。

---

## 4. 地图识别、地图校准及跨地图数据管理方案

### 4.1 现状

- 已有逐帧 `track` / `courseType` 证据字段：`src/passive_recorder.py:866-868` 通过 `poll()` 附加；来自 `Project2/ReinforceLearning/src/config.py::MEMORY_FIELDS`。
- 已有 checkpoint span 表：`config.py:277-284` `CHECKPOINT_SPANS`，14 个 track id。
- 已有 stale telemetry 交叉验证：`src/passive_recorder.py:128-172` 的 `checkpoint_span_from_telemetry()` / `resolve_checkpoint_span()`：explicit span 优先；track 表 span 与 observed cp 冲突时按精确 `cp+1` 覆盖；回绕事件写 `span_conflicts` / `checkpoint_span_recalibrated`。Riverside stale `track=35` 被覆盖到 span 49 已有验收。
- **缺口**：无截图自动地图识别；无法识别时回退固定 `DEFAULT_CHECKPOINT_SPAN=29`（Peach），对多地图不安全；`stage6_build_dataset.py` / `stage6_peach_prepare.py` 硬编码 `"Peach Circuit"`；训练入口 `src/dataset.py` / `src/trainer.py` 不读取 track。

### 4.2 设计方案

每场 Race 独立解析，不能在 Session 级假设同一地图：

| 证据 | 来源 | 权重 |
|---|---|---|
| 显式逐场覆盖 | `--track-override race_002=RiversidePark` | 最高，记 `user_confirmed` |
| telemetry `track/courseType` | Passive JSONL 每帧 | 与 span 表一致时可作为 `confirmed` |
| checkpoint span 交叉验证 | `CHECKPOINT_SPANS` + observed cp/wrap | 可纠正 stale telemetry；冲突时记录证据，不静默覆盖 |
| Race 状态/起终点序列 | `PassiveRaceTracker` 事件 | 辅助判断换场，不单独定地图 |
| 截图人工确认 | `screenshots/` | 当前唯一可靠视觉证据；用于 uncertain 的最终确认 |

判定规则：

- 至少两类独立证据一致 → `confirmed`；用户显式指定 → `user_confirmed`。
- 证据冲突或只有单一不可靠证据 → `uncertain`：保留全部原始数据，不进任何已知地图训练池，等待人工确认。
- 无任何证据 → `unknown`：同样保留原始数据，标记 Unknown Track，不自动归类。
- 不得因无法识别地图而删除整场数据；不得把 Peach 的默认 span 套给其他地图。

地图校准按 `automation/config/calibration/<track>.json` 管理，字段包括 `checkpoint_span`、`segment_size`、`drivable_terrain`、`forward_values`、`speed_thresholds`、`start_grace`、`abnormal_rules_version`、`evaluation_states`、`calibration_status`。Peach 可直接引用既有 `evaluation_calibration.json` 和 `stage6/evaluation/peach_racing_protocol.json`。`calibration_status != verified` 的地图只允许采集与保留原始数据，不自动生成正式训练数据、不自动进入训练配置。

---

## 5. 数据筛选、累积、去重及版本管理方案

### 5.1 规则版本化

`selection_rules_v1.json` 分两层：

- 跨地图通用：文件完整性、截图可读、Frame 连续性、`frame % 4 == 0` anchor、`[F,F+3]` 四帧按键一致、合法 Action `{1,17,33}`、Observation–Action 对齐、重复检测、来源与 split 合法性。
- 地图专用：由 `calibration/<track>.json` 提供，覆盖地形语义、正向值、速度阈值、grace、segment 定义、合理通过时间、起跑/结算机制。

规则 SHA 写入每个 `selection_summary.json` 和每条样本记录。规则只能在**看到候选训练结果之前**冻结；任何修改必须新建 `selection_rules_v2.json`，v1 产物保持只读，历史数据不自动重新评分（除非显式发起 `--reanalyze` 并要求新版本）。

### 5.2 累积与去重

- 唯一键：`sha256(session_id | race_id | frame_number | screenshot_sha256)`。重复运行筛选不产生重复样本；同一来源内容变化会生成新键并保留旧键审计。
- 内容去重：对 screenshot hash 做跨数据集检查，重复内容只保留首次入库样本，但需要保留“重复出现”的审计记录，避免静默丢失。
- 按父 Race 分组切分 Train / Validation / Test；禁止同一 Race 的相邻帧随机分到不同 split；已有独立 validation/test（如 `racing_validation_975.npz`、Stage4 test）默认 sealed，不自动进训练。
- 每个 NPZ 附带 `dataset_version = sha256(rule_version + ordered sample_keys + split_manifest)`；registry 记录 `npz_path`、`npz_sha256`、样本数、按 track/category/source 的组成。
- `src/dataset.py::Run` 目前丢弃 track/session 等溯源字段；Pipeline 在 NPZ 层保留完整字段，训练加载只读取所需字段，不改变模型输入 shape。

---

## 6. Post-training 触发及训练配置方案

### 6.1 触发机制

Collection 和 Selection 在每场结束后自动执行；**训练不自动启动**。系统只生成 `training_suggestion.json`，依据：

- 新增有效样本数及类别（Racing / Recovery）；
- 新增独立场景数（不同 Race、不同 track、不同 segment）；
- 与现有训练池的覆盖差异；
- 数据质量和 uncertain 比例；
- 当前 Champion 在该地图的已有基线是否充分。

不设置“每 N 场训练一次”或“每 M 样本训练一次”的固定规则，避免缺乏依据的触发。用户显式运行 `posttrain_eval` 才训练。

### 6.2 训练配置

配置与 Recorder 解耦，由用户在命令中指定：

```
--track PeachCircuit
--pool-version <dataset_version>
--parent Champion|<model_id>
--profile single_track_v1|multi_track_v1|full_replay_v1
--model-id <new_id>
--seed 2026
```

默认行为：Champion = Combined；主要优化地图 = Peach Circuit；其他地图只采集/筛选/累积，不混入 Peach 训练池；不自动启动跨地图训练。Multi-track 必须显式列出 track 与数据比例，并记录组成。Incremental 基于当前 Champion 与指定新增数据 + 必要历史 replay。

---

## 7. Evaluation、Baseline 复用及模型升级机制

### 7.1 Evaluation 分层

| 层级 | 指标 | 复用模块 |
|---|---|---|
| Offline | Accuracy、Macro Recall、Precision/Recall/F1、Confusion Matrix、逐 Action、动作偏置、预测切换率 | `stage6_offline_eval.py`、`stage6_peach_offline_eval.py` |
| Normal Driving | 正常起跑闭环、首次异常前驾驶质量、正向进度、Segment 效率、动作稳定性、离道/逆行、完赛与时间 | `src/baseline_eval.py`、`stage6_normal_start_analysis.py` |
| Recovery | 恢复成功率、恢复时间、异常持续时间、恢复后正常驾驶、已有能力是否退化 | `src/evaluation.py::RecoveryTracker`、`stage6_peach_closed_loop_analysis.py` |

不凭单次最快圈、平均时间或离线准确率判定提升。

### 7.2 起点与地图有效性

继承现有双重校验：运行时 `validate_expected_start_telemetry()` 保证加载 State 与 manifest 一致；分析期 `start_state_fitness()` 保证 State 适合该实验目的。`lap=2005` 必须归一化为 lap 0。严格分桶：standing_grid / rolling_start / local_segment / abnormal recovery；No Perturbation 不等于 Normal Driving。未建立有效起点与校准的地图标记为 `Not Evaluated`，不借其他地图成绩替代。多地图模型分地图报告。

### 7.3 Baseline Registry

新增 append-only `baseline_registry.jsonl`，字段：`baseline_id`、`model_sha256`、`track`、`state_sha256`、`start_validity`、`action_space`、`decision_interval`、`runtime_config_sha`、`steering_limiter`、`finish_rule`、`budget`、`anomaly_rule_version`、`log_paths`、`repeats`、`scope_note`。

复用规则：满足当前比较条件的历史 Baseline 直接复用；分析规则修复时优先用原始 `events.jsonl` 重新分析并新增 analysis version，不重跑游戏；只在缺少有效基线或结果实质不确定时补测；保留所有有效失败与离群值；不为扩样引入无价值起点。

### 7.4 升级机制

`promotion_rules_v1.json` 事先冻结，判定输出：

| Decision | 条件 |
|---|---|
| Promote | 在至少一个已校准地图上有可靠、配对的正向证据，且正常驾驶与 Recovery 关键能力无不可接受退化 |
| Retain | 无可靠改善，Champion 不变 |
| Inconclusive | 证据不足、基线不可比、起点/地图未校准或结果冲突，需进一步分析或必要补测 |

所有 decision 都带 `needs_human_confirmation=true`。只有用户显式确认后，才更新 `model_registry.jsonl` 的 Champion 指针；历史 Champion 转为 Archived，支持回滚。Candidate 训练失败或评估不通过不影响当前 Champion。

---

## 8. 建议的统一启动方式及日常使用

### Play & Collect

```
python -m automation.play_collect \
  --output-root automation/raw \
  --max-races 0 \
  --port 0 \
  --track-override 'race_002=RiversidePark'
```

流程：获取模拟器锁 → 启动/连接 Passive Recorder → 正常玩游戏 → 每场结束自动切 race、解析地图、原始落盘、质量检查、分类、数据池累积 → 输出 `daily_summary.md`（新增有效样本、Invalid/Uncertain 数、地图状态、数据池版本变化）→ 释放锁。**不训练。**

### Post-train & Evaluate

```
python -m automation.posttrain_eval \
  --track PeachCircuit \
  --pool-version <dataset_version> \
  --parent Champion \
  --profile single_track_v1 \
  --model-id candidate_20261208_01
```

流程：检查模拟器空闲 → 确认数据池与 replay 组成 → 训练 Candidate → Offline Evaluation → 按配置做 Normal Driving / Recovery 闭环（复用 Baseline）→ 生成 `recommendation.json` → 等待人工确认。不覆盖 Combined。

两个入口独立；采集数据不足时仍正常采集并输出摘要。

---

## 9. 现有代码复用清单与最小新增代码清单

### 9.1 直接复用（不重复开发）

| 能力 | 文件/模块 | 状态 |
|---|---|---|
| 被动录制、逐帧 JSONL、截图、异常中断修复 | `Project2/ReinforceLearning/src/passive_bridge.py`、`Project2/SupervisedLearning/src/passive_recorder.py` | 完整实现并验收 |
| 比赛开始/结束/暂停/重启/放弃识别 | `src/passive_recorder.py::PassiveRaceTracker` | 完整实现并验收（完赛候选仍需统一） |
| 多场连续采集与 race 切分 | `PassiveRecorder._new_race()/_persist_race()/_finish_current()` | 完整实现并验收 |
| Track span 表与 stale telemetry 交叉验证 | `src/passive_recorder.py:128-172`、`ReinforceLearning/src/config.py:277-284` | 完整实现并验收 |
| Racing strict 筛选、四帧窗口、NPZ 构建 | `stage6_build_dataset.py::derive_racing()`、`stage6_peach_prepare.py` | 完整实现并验收 |
| Recovery 成功判定 | `src/evaluation.py::RecoveryTracker` | 完整实现并验收 |
| 合法 Action 映射 | `src/passive_recorder.py::compatible_action()` | 完整实现并验收 |
| Dataset split / sealed 防护 | `src/dataset.py::split_runs()`、`src/dataset.py::assert_no_sealed_in_training()` | 完整实现并验收 |
| CNN Trainer / Checkpoint | `src/trainer.py`、`src/model.py` | 完整实现并验收 |
| Offline 指标 | `stage6_offline_eval.py`、`stage6_peach_offline_eval.py` | 完整实现并验收 |
| Real-time 运行与分析 | `src/baseline_eval.py`、`stage6/run_eval_*.sh`、`stage6_normal_start_analysis.py`、`stage6_peach_closed_loop_analysis.py` | 完整实现并验收，脚本未整合 |
| 起点双重校验与 2005 哨兵 | `src/baseline_eval.py::validate_expected_start_telemetry()`、`stage6_normal_start_analysis.py::start_state_fitness()/normalised_progress()` | 完整实现并验收 |
| 报告生成 | `src/evaluation.py::build_report()`、`baseline_eval.py --report-only` | 完整实现并验收 |

### 9.2 最小新增（建议）

| 新增文件 | 内容 | 为何必须新增 |
|---|---|---|
| `automation/cli.py` | 两个统一入口、状态检查、锁检查 | 目前无统一入口 |
| `automation/common.py` | ID、SHA、JSONL append、状态与摘要 | 跨模块共用 |
| `automation/collect.py` | Recorder 包装、逐场地图解析、session index | 逐场地图与编排缺失 |
| `automation/select.py` | 四类分类、规则版本、去重、数据池更新 | Invalid/Uncertain 与版本化缺失 |
| `automation/train.py` | 训练配置、Candidate 隔离、model registry | 训练触发与版本语义缺失 |
| `automation/evaluate.py` | Baseline Registry、评估编排、升级建议 | 统一评估与升级缺失 |
| `automation/config/*.json` | 4 份冻结配置（规则、校准、训练 profile、升级规则） | 规则必须先定义后使用 |
| `automation/state/*.jsonl` | 3 份 append-only registry + lock | 可追溯与幂等 |
| `tests/test_automation_pipeline.py` | 编排、去重、幂等、锁、分类单测 | 保证自动化可靠性 |

不新增：数据库、Web 服务、消息队列、外部训练框架、新的 CNN、新的 Action、新的 Frame Stacking。

---

## 10. 分阶段实施计划及各阶段验收标准

| 阶段 | 内容 | 验收标准 |
|---|---|---|
| P0 配置冻结 | 整理 `selection_rules_v1.json`、训练 profiles、升级规则、registry schema | 规则文件 SHA 固定；Champion/Combined SHA 写入 registry；不触碰权重 |
| P1 Collection | Recorder 包装、逐场地图解析、session index、异常中断续存 | 重放已有 session 得出逐场 track 状态；Lua 无按键注入测试通过；中断后原始数据完整 |
| P2 Selection | 四类分类、规则版本、去重、数据池版本 | 同一 session 连续运行两次得到相同 dataset version；无重复样本；sealed split 不被污染；Uncertain 保留但不入库 |
| P3 Training | Candidate 隔离、manifest、model registry | Candidate 路径与 Combined 不同；manifest 含 parent SHA/dataset version/组成/seed；训练日志完整；回归测试通过 |
| P4 Offline & Baseline | Offline 指标、Baseline Registry、日志重分析 | 从已有 `events.jsonl` 重建报告；Baseline 字段完整；规则修复走 reanalysis 而非重跑 |
| P5 Realtime & 升级建议 | 闭环编排、起点双校验、分桶、promotion 建议 | 起点双校验 100% 通过；不同 start class 分桶；建议含规则版本且需人工确认 |
| P6 日常入口 | 两个入口、摘要、锁与恢复 | Play & Collect 不触发训练；Post-train & Evaluate 在采集持锁时拒绝启动；中途停止可续；仅本设计允许的模型变更需人工确认 |

---

## 11. Agent 可独立完成 vs 需要人工参与

| Agent 可独立完成 | 确实需要人工参与 |
|---|---|
| 编排脚本、配置 schema、registry 读写与幂等 | 启动/停止 mGBA 与日常正常游戏 |
| 从已有日志重建 Baseline Registry 和报告 | 对 uncertain / unknown track 做地图确认 |
| 四帧窗口、文件完整性、去重、split 防护 | 判断 Recovery 动作是否“有效纠偏”而非无效挣扎 |
| 训练配置组装、Candidate 隔离与 manifest | 决定何时触发训练、训练哪张地图、使用哪些 replay |
| Offline 指标、闭环结果汇总、升级建议生成 | 决定是否 Promote；显式确认 Champion 变更 |
| 单元测试、摘要与状态检查 | 审核边界案例与最终升级证据 |

---

## 12. 当前技术限制、不确定性及需要确认的设计决策

| 项 | 当前限制/不确定性 | 建议处理 / 需确认 |
|---|---|---|
| 截图自动地图识别 | 无自动视觉地图分类；仅 telemetry + span + 人工确认 | 第一版不开发视觉分类器；确认靠 `--track-override` 或人工标注后重新归类 |
| span 回退值 | `DEFAULT_CHECKPOINT_SPAN=29` 是 Peach 专属，多地图不安全 | 设计中禁止；需确认是否允许实现时把 unknown 的 span 置为 `null` |
| 两套完赛语义 | Passive Recorder 1200 帧候选确认 vs `evaluation.FinishTracker` 600 帧 | 建议统一以 `FinishTracker` + calibration 为权威；需确认是否影响历史 passive 摘要解释 |
| Recovery 训练白名单 | 现有训练数据来自 Stage3A outcome，不由 `RecoveryTracker` 自动生成 | 第一版沿用白名单；新增 Recovery 分类需人工确认有效性 |
| Invalid / Uncertain | 当前脚本直接 `continue`，未作为数据类别落盘 | 新增分类输出但默认不训练；需确认是否允许增加审计文件 |
| NPZ 溯源字段不一致 | 各 builder 字段交集不同，train pool 丢 `run_id` | 引入统一 `sample_key` 与 registry；不强制重写历史 NPZ |
| 模型版本状态 | 无 Champion/Candidate/Archived 代码状态机 | 新增 registry 状态；初始 Champion 固定 Combined，需确认 model_id 命名 |
| 训练触发 | 无数据门槛算法；固定阈值缺乏依据 | 只生成 suggestion，不自动训练；需确认 suggestion 是否只作为日志 |
| 模拟器控制权 | 无跨进程锁；靠顺序执行约定 | 新增最小 lock file；需确认锁路径与人工绕过方式 |
| 跨地图训练 | 当前默认不启用 | 需确认是否长期禁止自动 multi-track，必须每次显式配置 |
| Baseline 复用 | 事实上的 registry 分散在 manifest/分析 JSON/报告 | 第一版从现有产物生成 registry，不重跑；需确认是否允许新增只读转换脚本 |

---

## 13. 停止状态

设计完成。本轮未修改任何现有代码、权重、数据或历史结果；未训练、未运行闭环实验。等待确认后再进入实现阶段。
