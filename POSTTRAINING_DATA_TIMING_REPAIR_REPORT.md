# Post-training 数据时序修复实施报告（2026-12-08）

本轮只完成 **数据构建** 与 **Pipeline 修复**。未启动 `candidate_002`，未追加人工采集，
未修改 Combined 模型、Promotion Rules、CNN 架构与 Dual Policy 设计，未扩大 PostTraining.md 范围。
Combined 仍是正式 Champion，`candidate_001` 不晋升。

---

## 0. 本轮结论摘要

| 项目 | 结果 |
| --- | --- |
| 独立审计统计复现 | Peach 299 / 119 / 0 / 334、Riverside 262 / 30 / 1 / 274 **全部一致** |
| Strict Legacy 复现历史数据集 | 1572 / 1749 / 975 **样本数与动作分布逐项一致** |
| 数据产品 | A/B/C 三版本（4 帧 cadence）+ 三个 6.3 帧 cadence 变体，均已落盘 |
| 默认 Normal 起点 | 仅 `standing_grid_a1`（`checkpoints/mgba_start.ss0`），A2 已排除出默认与 Promotion Evidence |
| 训练 / 闭环 | **未启动**。本轮无任何 candidate、无任何闭环运行 |
| 全量回归 | 318 tests / 0 failures / 0 errors（新增 20 项） |

---

## 1. Finding ↔ 修改对应表

| Finding | 结论 | 实现位置 | 验证证据 |
| --- | --- | --- | --- |
| **DT-001** 时序口径 | 已修复：Passive retrospective 与部署 prospective 分离表述；F+1 明确为**数据重建候选定义**而非已证明部署延迟；历史主动采集数据不统一平移标签 | `automation/data_builders.py` `BUILDER_VERSIONS` / `TIMING_MODE`；`automation/config/data_products_v1.json` `historical_components_excluded` | `tests/test_automation_phase_e.py::BuilderSemanticsTests` |
| **DT-002** 逐样本溯源 + 部署时序观测 | 已修复：逐样本 15 个溯源字段 + manifest（规则 / 各文件 SHA / Dataset SHA）；原始主动采集数据记 `unknown`；部署侧新增截图响应帧与首次 keysRead 生效帧记录 | `automation/data_builders.py` `build_samples` / `write_product`；`Project2/ReinforceLearning/src/observation.py`；`Project2/SupervisedLearning/src/common.py`；`Project2/SupervisedLearning/src/baseline_eval.py` | `test_per_sample_provenance_is_recorded` / `test_manifest_records_rules_and_hashes` |
| **DS-001** Transition-aware builder | 已修复：三个 builder 版本、显式 F 与 F+1 定义、保留 turn-start / turn-end-recenter / rapid-correction、不采用未来窗口多数票、不引入新 Action 类别、保留地图/来源隔离与质量判断 | `automation/data_builders.py` `classify_window` / `analyze_source` / `_quality_gate` / `build_samples` | `test_transition_builder_keeps_transition_samples`、`test_quality_gate_does_not_depend_on_the_label_rule`、`RealDataRegressionTests` |
| **RT-001** anchor thinning | 已修复：确定性时间域累加器，稳态间隔 6.31–6.35 帧；不改 CNN / Action Space / Real-time executor；不再系统性删除 transition samples；4 帧配置保留；Cadence Matching 独立且默认关闭 | `automation/data_builders.py` `cadence_selection` / `cadence_statistics`；`automation/config/data_products_v1.json` `cadence_matching` | `test_cadence_selection_realises_the_target_interval`、`test_transition_samples_are_not_systematically_removed` |
| **EV-001** 起点体系 | 已修复：默认 Normal = `normal_start_a1_only.json`；A2 仅显式 robustness 实验；Recovery 绑定 A1；复用既有 Combined A1 基线，未新增 Save State | `automation/config/pipeline_defaults_v1.json` `closed_loop.normal` | `test_default_normal_evaluation_uses_the_a1_start_state_only`、`automation/state/start_qualification.json` |
| **PL-001** 回归验收 | 已修复：验收清单 12 项逐条落地并有对应测试 | `tests/test_automation_phase_e.py`（20 项）+ 既有 Phase A–D 测试 | 见 §10 |

---

## 2. 修改文件与代码位置

**新增**

- `automation/data_builders.py` — 三个 builder 版本、窗口分类、质量门控、cadence 选择、逐样本溯源、去重/split 审计、manifest 写出。
- `automation/build_datasets.py` — 产品构建 CLI（`--dry-run` 只统计不落盘）。
- `automation/verify_start_states.py` — 起点资格证据生成（不启动模拟器）。
- `automation/config/data_sources_v1.json` — Peach / Riverside / Peach-validation 三个被动来源定义。
- `automation/config/data_products_v1.json` — A/B/C + cadence matching 配置矩阵。
- `tests/test_automation_phase_e.py` — 20 项新增测试。
- `Project2/SupervisedLearning/stage7/data/` — 6 产品 × (NPZ + manifest) + `build_report.json`。

**修改**

- `automation/config/pipeline_defaults_v1.json` — `closed_loop.normal.state_manifest` → `normal_start_a1_only.json`，新增 `start_state_policy`。
- `Project2/ReinforceLearning/src/observation.py` — `SHOT` ACK 追加 emulator frame；新增 `EFFECTIVE` 命令；keysRead 回调记录 `appliedFrame`/`appliedMask`；新增 `screenshot_frame()` / `read_effective_frame()` / `capture_gray_timed()`。
- `Project2/SupervisedLearning/src/common.py` — 新增 `capture_observation_with_frame()`。
- `Project2/SupervisedLearning/src/baseline_eval.py` — 新增 `--timing-probe`，在 `control_step` 行写入 `screenshot_frame` / `action_effective_frame` 及其相对 `frame_now` 的 delta。
- `AUTOMATION_PIPELINE_USAGE.md` — 第 6/7/8 节改写。

**未修改**：`automation/train.py`、`automation/trainer.py`、`automation/evaluate.py`、`automation/closed_loop.py`、
`Project2/SupervisedLearning/src/trainer.py`、CNN / Action Space / Real-time executor、Promotion Rules、历史原始数据。

---

## 3. 数据构建规则与版本

### 3.1 Builder 版本定义

| 版本 | 标签定义 | 监督资格规则 | timing_mode | 用途 |
| --- | --- | --- | --- | --- |
| `strict_legacy_v1` | F 帧生效动作（retrospective） | 窗口 `[F, F+3]` 四帧全等且属支持动作 | `passive_retrospective` | 历史对照，复现 Stage 6 数据集 |
| `transition_f_v1` | F 帧生效动作（retrospective） | F 帧动作受支持即可；窗口内后续变化记录为切换类型，**不做未来窗口多数票** | `passive_retrospective` | 主候选标签定义 |
| `transition_f1_v1` | **F+1 帧**生效动作 | F+1 落在窗口内且动作受支持 | `passive_retrospective_f1_candidate` | prospective **候选**标签定义 |

`transition_f1_v1` 的 F+1 是**数据重建定义**，不是已证明的真实部署延迟；真实部署延迟在本轮仍未测出，
只由部署侧时序探针（§8）在下次显式测量运行中给出。

### 3.2 共同规则

- anchor lattice：4 帧（`frame % 4 == 0`），窗口 `[F, F+3]`。
- 质量门控常量沿用历史 Stage 6：`NORMAL_TERRAIN {0,1,2}`、`ABNORMAL_TERRAIN {3,4}`、`FORWARD_VALUES {0,8}`、
  `LOW_SPEED 100`、`START_GRACE_FRAMES 180`、`RECOVERY_STABLE_WINDOWS 8`。
- 门控模式：
  - `legacy_sequential`：只有通过动作规则的窗口才推进 recovery 状态机（= 历史行为，Peach）。
  - `time_ordered`：所有完整窗口都推进状态机（transition-aware builder 的正常驾驶质量判断，**与标签规则无关**）。
  - `none`：Riverside 历史构建无门控。
- 窗口完整性：Peach = `existence`（按存在性），Riverside / Peach-validation = `range_end`（不越出录制区间）。
- 不引入新 Action 类别；类别集合仍为 `{1 直行/回中, 17 右, 33 左}`。

### 3.3 来源定义（只读，绝不写回原始目录）

| 来源 | session_root | 区间 | track | 角色 |
| --- | --- | --- | --- | --- |
| `peach_human_racing` | `stage6/peach_racing_raw/formal_peach_racing_v1/session_20261208_001042` | race_002、race_003 | Peach Circuit | train |
| `riverside_human_racing` | `stage5_4/formal_output/formal_human_racing_v1/session_20261207_151036` | `[218616, 226780]` | Riverside Park | train |
| `peach_validation_racing` | `stage5_4/validation_output/recorder_validation_v2/session_20261207_153526` | `[305716, 310495]` | Peach Circuit | validation |

### 3.4 逐样本溯源字段

`observation_frame`、`label_frame`、`label_offset_frames`、`source_timing_mode`、`anchor_gap_frames`、
`anchor_interval_frames`、`source_session`、`source_collection`、`source_race`、`source_track`、`splits`、
`switch_types`、`window_kind`、`switch_frame`、`action_duration_frames`、`source_sample_identity`、
`screenshot_sha256`，以及 `builder_version` / `run_id` / `class_masks` / `fps` 等常量。

`source_sample_identity = sha256(session_id, race_id, anchor_frame, label_frame, label_mask, builder_version)`。

### 3.5 Manifest

每个产品一个 `*.manifest.json`，含 `build_rules`（builder 规则、cadence、门控常量、逐来源规则、时序语义）、
`statistics`、`sources`（含各来源 `frames.jsonl` 的 SHA-256）、`files`（产物 NPZ 的 SHA-256）、
`dataset_sha256`（= 各文件 SHA 的再哈希）、`provenance_fields`。

### 3.6 历史主动采集数据的处理

`v8_normal_replay`、`stage4_legacy_train`（1947）、Stage 3A / 3B 主动采集数据**未被本轮任何 builder 触碰**，
在 `data_products_v1.json` 中以 `observation_frame: "unknown"` 显式记录，并说明理由：
主动采集有自己的帧编号与时序语义，不得套用 Passive 标签平移规则。本轮产品只由被动采集来源构成。

---

## 4. 各版本样本组成 / 动作分布 / 切换统计

> 下列“纳入训练样本数”是**最终实际落盘**的样本数；独立审计的候选上限（334 / 274）**不是**训练样本数。

### 4.1 A `strict_legacy_v1`（4 帧 cadence，历史对照）

| split | 来源 | 纳入样本 | 动作 1 / 17 / 33 | 排除原因 |
| --- | --- | --- | --- | --- |
| train | Peach | 1572 | 734 / 332 / 506 | mixed_action_window 418、quality_abnormal_deviation 472、quality_post_abnormal_recovery 212、quality_low_speed_anomaly 11 |
| train | Riverside | 1749 | 785 / 480 / 484 | mixed_action_window 292、incomplete_window 1 |
| **train 合计** | — | **3321** | 1519 / 812 / 990 | 切换类型：steady 3321（100%） |
| validation | Peach-validation | 975 | 522 / 164 / 289 | mixed_action_window 220 |

**历史一致性**：1572 / 1749 / 975 的样本数与动作分布与
`peach_racing_filtered.npz`、`racing_train_1749.npz`、`racing_validation_975.npz` **逐项一致**
（`build_report.json` → `legacy_reproduction`，三个 split 的 `samples_match` 与 `actions_match` 均为 true）。

### 4.2 B `transition_f_v1`（4 帧 cadence）

| split | 来源 | 纳入样本 | 动作 1 / 17 / 33 | 切换类型 | 排除原因 |
| --- | --- | --- | --- | --- | --- |
| train | Peach | 1842 | 850 / 396 / 596 | steady 1594、turn_end_recenter 108、turn_start 99、unsupported 27、rapid_correction 5、other_transition 9 | unsupported_action_at_anchor 83、quality_abnormal_deviation 527、quality_post_abnormal_recovery 221、quality_low_speed_anomaly 12 |
| train | Riverside | 1440 | 661 / 363 / 416 | steady 1246、turn_start 91、turn_end_recenter 93、unsupported 8、rapid_correction 2 | quality_abnormal_deviation 327、quality_post_abnormal_recovery 232、quality_low_speed_anomaly 23、unsupported_action_at_anchor 19、incomplete_window 1 |
| **train 合计** | — | **3282** | 1511 / 759 / 1012 | steady 2840、turn_end_recenter 201、turn_start 190、unsupported 35、rapid_correction 7、other_transition 9 | — |
| validation | Peach-validation | 1081 | 578 / 188 / 315 | steady 975、turn_start 52、turn_end_recenter 46、unsupported 5、other_transition 3 | unsupported_action_at_anchor 114 |

B 的 train 样本比 A 少 39 个，**不是因为标签规则更严**，而是 `time_ordered` 门控把 Riverside 的
异常驾驶窗口（327 + 232 + 23）判掉了，而历史 Riverside 构建根本没有门控；这是 §12 明确披露的口径差异。

### 4.3 C `transition_f1_v1`（4 帧 cadence）

| split | 纳入样本 | 动作 1 / 17 / 33 | 切换类型 | 与 B 的差异 |
| --- | --- | --- | --- | --- |
| train | **3284** | 1515 / 763 / 1006 | steady 2841、turn_end_recenter 201、turn_start 190、unsupported 36、rapid_correction 7、other_transition 9 | 标签从 F 改为 F+1，仅 F+1 动作受支持时才能纳入 |
| validation | **1083** | 581 / 189 / 313 | steady 975、turn_start 52、turn_end_recenter 46、unsupported 7、other_transition 3 | validation 多 2 个样本（F 动作不支持但 F+1 支持的窗口） |

### 4.4 6.3 帧 cadence 变体（独立实验项，未训练）

| 产品 | train | validation | 稳态 anchor gap 均值 | gap 直方图 | 动作持续时间 mean / median |
| --- | --- | --- | --- | --- | --- |
| A + cadence | 2115 | 617 | 6.82–7.13 | 4/8/12/16 | 20.3–36.9 / 15–22 帧 |
| B + cadence | 2076 | 685 | **6.31–6.35** | 4/8/12/16 | 17.8–33.8 / 12–19 帧 |
| C + cadence | 2078 | 687 | **6.33–6.35** | 4/8/12/16 | 17.8–33.4 / 13–19 帧 |

> “动作持续时间”= 该样本标签动作在真实逐帧 key 序列上的连续保持帧数（不是 4 帧窗口内的截断值）。

### 4.5 Cadence 对 transition sample 的影响（RT-001 关键检查）

thinning 决策**只看 anchor 位置**，不看标签、不看切换类型、不看 telemetry，因此不会用标签规则再删一次 transition sample。
以 B + cadence 的 Riverside 为例（kept / dropped）：

| 切换类型 | kept | dropped | 保留率 |
| --- | --- | --- | --- |
| steady | 787 | 460 | 63.1% |
| turn_start | 57 | 34 | 62.6% |
| turn_end_recenter | 65 | 28 | 69.9% |
| rapid_correction | 1 | 1 | 50%（样本极少） |
| unsupported | 4 | 5 | 44%（短动作，样本极少） |

transition 保留率与 steady 处于同一量级，**不存在系统性剔除**；`unsupported` 类保留率偏低是样本量过小所致，已如实记录。

---

## 5. 独立审计统计复现

| 来源 | 指标 | 独立审计参照 | 本轮复现 | 一致 |
| --- | --- | --- | --- | --- |
| Peach | true valid mixed | 299 | 299 | ✅ |
| Peach | unsupported | 119 | 119 | ✅ |
| Peach | incomplete | 0 | 0 | ✅ |
| Peach | F+1 三分类候选上限 | 334 | 334 | ✅ |
| Riverside | true valid mixed | 262 | 262 | ✅ |
| Riverside | unsupported | 30 | 30 | ✅ |
| Riverside | incomplete | 1 | 1 | ✅ |
| Riverside | F+1 三分类候选上限 | 274 | 274 | ✅ |

复现定义与本轮实现一致：

- **true valid mixed**：四帧窗口内动作全部受支持，但窗口内存在动作变化（可被 transition-aware builder 监督）。
- **unsupported**：窗口内出现不支持的动作（无法映射到 `{1,17,33}`）。
- **incomplete**：窗口不完整（Riverside 区间末帧越界 1 例）。
- **F+1 三分类候选上限**：F+1 动作受支持的窗口数（Peach = 299 + 35；Riverside = 262 + 12），
  其中包含 F 帧动作不支持、但 F+1 支持的窗口。**该上限不等于训练样本数**：
  C 产品实际纳入 train 3284 / validation 1083。

---

## 6. 去重、地图隔离与 split 审计

- **去重**：全部 6 个产品的 `dedup_audit` 均为 `duplicate_identities = 0`、`duplicate_observation_frames = 0`；
  `unique_identities == samples`。
- **来源隔离**：`source_sample_identity` 含 session_id / race_id，任何跨来源重用都会改变 identity。
  `source_session` 与 `source_collection` 逐样本可查。
- **split 隔离**（6 个产品一致）：
  - `session_overlap = []`、`race_overlap = []`、`identity_overlap = 0`；
  - train = Peach 训练 session + Riverside session；validation = Peach 验证 session（独立录制 session）。
  - race_id 已加 collection 前缀（`formal_peach_racing_v1:race_002` 等），避免跨来源同名 race 造成误判。
- **地图隔离**：train 独有 `Riverside Park`；`Peach Circuit` 在 train 与 validation 之间共享 ——
  这是历史 Stage 5.6 / Stage 6 的既有口径（Peach 训练 session 与 Peach 验证 session 同地图、不同录制 session），
  本轮**未更改**该口径，见 §12 限制 3。

---

## 7. 产物清单与校验值

目录：`Project2/SupervisedLearning/stage7/data/`

| 文件 | 样本 | 说明 |
| --- | --- | --- |
| `passive_A_strict_legacy_train.npz` / `.manifest.json` | 3321 | A 训练集 |
| `passive_A_strict_legacy_validation.npz` / `.manifest.json` | 975 | A 验证集 |
| `passive_B_transition_f_train.npz` / `.manifest.json` | 3282 | B 训练集 |
| `passive_B_transition_f_validation.npz` / `.manifest.json` | 1081 | B 验证集 |
| `passive_C_transition_f1_train.npz` / `.manifest.json` | 3284 | C 训练集 |
| `passive_C_transition_f1_validation.npz` / `.manifest.json` | 1083 | C 验证集 |
| `passive_A_strict_legacy_cadence_cadence_matching_v1_*.npz` | 2115 / 617 | 6.3 帧 cadence 变体 |
| `passive_B_transition_f_cadence_cadence_matching_v1_*.npz` | 2076 / 685 | 6.3 帧 cadence 变体 |
| `passive_C_transition_f1_cadence_cadence_matching_v1_*.npz` | 2078 / 687 | 6.3 帧 cadence 变体 |
| `build_report.json` | — | 全部统计、审计复现、legacy 复现、SHA |

每个 manifest 含 `dataset_sha256` 与产物 NPZ 的 `sha256`；来源 `frames.jsonl` 的 SHA-256 记录在 `sources` 段。
重建命令（幂等）：

```bash
export KMP_DUPLICATE_LIB_OK=TRUE
python3 -m automation.build_datasets            # 落盘
python3 -m automation.build_datasets --dry-run  # 只统计
```

---

## 8. 部署侧时序观测能力（DT-002）

只增观测，**不改 Real-time 执行机制，不启动闭环**：

| 能力 | 实现 | 产出字段 |
| --- | --- | --- |
| 真实截图响应帧 | Lua `SHOT` ACK 追加 `emu:currentFrame()`；Python `ObservationReader.screenshot_frame()` / `capture_gray_timed()` | `screenshot_frame`、`screenshot_frame_delta`（相对 `frame_now`） |
| 新动作首次 keysRead 生效帧 | Lua keysRead 回调记录 `appliedFrame` / `appliedMask`；新增 `EFFECTIVE` 命令；Python `read_effective_frame()` | `action_effective_frame`、`action_effective_mask`、`action_effective_frame_delta` |
| 触发方式 | `baseline_eval.py --timing-probe`（默认关闭） | `control_step` 事件行 |

约束与限制：

- 探针每次决策多一次 bridge 往返，会**改变闭环时序**，因此只用于显式测量运行，不得用于计分/计时敏感的评估。
- 旧 Lua bridge 不认识 `EFFECTIVE` 时，字段记为 unknown（不伪造）。
- 本轮**未运行**任何探针闭环；真实部署延迟仍然未知。

---

## 9. 起点体系与 A1-only dry-run 证据（EV-001）

默认配置（`automation/config/pipeline_defaults_v1.json`）：

- `closed_loop.normal.state_manifest = .../normal_start_a1_only.json`（仅 `standing_grid_a1` = `checkpoints/mgba_start.ss0`），`repeats = 3`。
- `closed_loop.recovery.state_manifest = .../normal_start_a1_only.json`（与历史 Combined A1 tuning 基线同存档、同 SHA）。
- `start_state_policy`：`default = a1_only`；`robustness_manifest = normal_start_2.json`，角色 `explicit_experiment_only`。
- A2 **不进入**默认 Normal Evaluation，**不进入** Promotion Evidence（默认 Normal 只有 1 个 condition，
  Promotion Evidence 由该 Normal 结果构成）；A2 仅供显式 start-state robustness 实验。
- 未新增 Save State，未重复有效基线运行。

证据生成（不启动模拟器、不执行评估）：

```bash
python3 -m automation.verify_start_states --out automation/state/start_qualification.json
```

输出（`automation/state/start_qualification.json`）：

```json
{
  "ready": true,
  "default_normal_conditions": ["standing_grid_a1"],
  "a2_excluded_from_default": true,
  "evaluation_executed": false
}
```

资格规则（评估前执行，不合格即 `blocked`）：存档存在 + SHA 一致 + start_class 受支持 +
expected telemetry 通过 driving-state fitness。

---

## 10. Pipeline 回归验收清单（PL-001）

| # | 验收项 | 状态 | 证据 |
| --- | --- | --- | --- |
| 1 | active Champion 保持 Combined，candidate_001 不晋升 | ✅ | 本轮无 candidate、无晋升动作；`pipeline.status` 仍为 `stage4_combined`（Phase D 测试覆盖） |
| 2 | Candidate 从 Champion 初始化 | ✅ | `train.resolve_parent` 未改动，Phase D 生命周期测试通过 |
| 3 | Validation 实际参与 checkpoint 选择 | ✅ | 上一轮已修：`automation/train.py` 传入真实 val/test 计数；Phase B 测试 + 实测 `val_acc` 输出 |
| 4 | 6 epochs + 逐 epoch checkpoint 留存 | ✅ | `training_profiles_v1.json` epochs=6；`--keep-epoch-checkpoints` 生成 `model_epochNN.pt` |
| 5 | `correction-repeat=2` 正确传递 | ✅ | profile `correction_repeat: 2` → `automation/train.py` 透传 |
| 6 | Train / Val / Test 严格隔离 | ✅ | 本轮产品：session/race/identity overlap 全为 0；legacy 数据集未改动 |
| 7 | 地图隔离与跨来源去重 | ⚠️ 部分 | 跨来源去重 0 重叠；**地图层面 train/validation 共享 Peach Circuit**（历史口径，见限制 3） |
| 8 | builder version 与 Dataset SHA 记录 | ✅ | 每个 manifest 含 `builder_version` / `dataset_sha256` / `files[].sha256` / `sources[].frames_jsonl_sha256` |
| 9 | 起点不合格提前 blocked | ✅ | `closed_loop.qualify_start_states` 在评估前执行；`test_unqualified_manifest_is_rejected` |
| 10 | 默认 Normal 仅 A1 | ✅ | `normal_start_a1_only.json`；`test_default_normal_evaluation_uses_the_a1_start_state_only` |
| 11 | Recovery 用已验证配对条件 | ✅ | Recovery manifest = A1；配对键 `(state_sha256, case_id)`（上一轮修复，Phase D 测试覆盖） |
| 12 | 历史有效 Combined 基线直接复用 | ✅ | 本轮未重跑基线、未新增 Save State；A1 存档 SHA 未变 |

---

## 11. 新增单元测试与全量回归

新增 `tests/test_automation_phase_e.py`（20 项）：

- `BuilderSemanticsTests`（3）：三版本时序语义自述、历史主动采集 `unknown`、所有 builder 均为 passive builder。
- `BuilderBehaviourTests`（7）：strict 保持历史规则、transition builder 保留三类切换、F+1 偏移恒为 1、
  逐样本溯源字段齐全且 identity 唯一、质量门控与标签规则无关、manifest 记录规则与哈希且哈希可复现、去重审计为 0。
- `CadenceTests`（4）：稳态间隔 ≈ 6.3 帧、确定性、transition 不被系统性剔除、4 帧不裁剪。
- `PipelineDefaultTests`（3）：默认 Normal 仅 A1、A2 仅属显式 robustness、cadence matching 独立且默认关闭。
- `RealDataRegressionTests`（3）：Peach / Riverside 审计数字逐项复现、候选上限 ≠ 训练样本数。

全量回归（19 个测试模块）：

```
Ran 318 tests in 34.064s
OK (skipped=5)
failures: 0  errors: 0  skipped: 5
```

---

## 12. 未解决限制

1. **真实部署延迟仍未测出**。F+1 只是数据重建候选定义；`--timing-probe` 已就绪但本轮未运行，
   因为用户要求不启动闭环。下一轮必须先做一次**不计入计分**的时序测量运行，才能判断 F 与 F+1 谁更接近部署。
2. **transition sample 数量仍然偏少**（B 产品 train：turn_start 190、turn_end_recenter 201、rapid_correction 7）。
   严格规则把它们几乎全部剔除，transition-aware builder 恢复了大部分，但 rapid_correction 仍只有 7 例，
   不足以支撑“快速修正”能力的统计结论。
3. **地图隔离未完全达成**：train 与 validation 共享 Peach Circuit（不同录制 session）。这是历史口径，
   本轮未更改；若要达成地图级隔离，需要另采 Riverside 验证 session，超出本轮范围。
4. **A 与 B 的样本数差异来自门控口径**（Riverside 历史构建无质量门控，transition-aware builder 有），
   两个产品不是同一过滤口径下的严格 A/B 对照；若需要严格对照，需另建“带门控的 strict”变体。
5. **cadence 变体中 A 的稳态间隔为 6.8–7.1 帧而非 6.3**：因为 legacy 门控与 cadence 叠加后 anchor 被非均匀移除。
   B / C 的稳态间隔为 6.31–6.35 帧，符合目标。
6. **本轮没有跑过任何闭环**，因此所有闭环结论仍停留在上一轮口径；默认 Normal 现在只有 A1，
   历史 Combined 基线的 A2 证据**不进入**默认 Promotion Evidence，配对条件数从 2 降为 1，
   下一轮评估需要重新确认基线侧 A1 证据是否满足冻结规则的“每侧 ≥3 次、≥2 个配对条件”。
7. **探针会改变闭环时序**，因此带 `--timing-probe` 的运行结果不能用于计分。

---

## 13. 下一轮最小受控训练建议

**Step 0（必做，先于任何训练）**：一次性**不计入计分**的时序测量运行
（`baseline_eval.py --timing-probe`，Normal A1，1–2 分钟）。用 `action_effective_frame_delta` 测出
真实部署延迟，据此在 F 与 F+1 之间做**数据侧**决定（若实测延迟 ≥1 帧则 C 更贴近部署；
若接近 0 帧则 B）。测完再决定用 B 还是 C，**不要**用候选上限数字代替实测。

**Step 1（单变量对照训练）**：以 B（`transition_f_v1`，4 帧 cadence）为基线训练一次 candidate_002：

- 数据：`passive_B_transition_f_train.npz`（3282 样本，含 201 turn_end / 190 turn_start / 7 rapid_correction）
  + `passive_B_transition_f_validation.npz`（1081）。
- 配方沿用 Stage 4 已验证口径：6 epochs、LR 2e-4、batch 64、`--correction-repeat 2`、seed 2026、
  独立 Validation 参与 checkpoint 选择、逐 epoch checkpoint 留存。
- 起点：默认 Normal 仅 A1（`normal_start_a1_only.json`），Recovery 绑定同一 A1 存档。
- **不同时**改标签定义与 cadence：cadence 6.3 变体作为第二个独立实验，不与 Step 1 混跑。

**Step 2（可选第二个单变量）**：在 Step 1 结论基础上，再跑一次 `C_transition_f1`（若 Step 0 实测延迟 ≥1 帧）
或 `B + cadence 6.3`（若 Step 0 证明部署节奏而非标签偏移是主要失配源）。

**Step 3（评估）**：默认 Normal（A1，3 次）+ Recovery（`tuning_3.json` 配对条件），
基线复用历史 Combined A1 证据，不重跑有效基线。Promotion Rules 未改，结论仍需人工确认。

**禁止项保持不变**：不追加人工采集、不修改 Combined、不修改 Promotion Rules、不重新设计 CNN、
不继续 Dual Policy、不扩大 PostTraining.md 范围。

---

## 14. 交回 Codex 独立复核

本轮实现与产物已就绪，建议 Codex 独立复核以下要点：

1. `automation/data_builders.py` 的标签定义、门控口径与 cadence 选择是否与 DT-001/DS-001/RT-001 一致。
2. 审计数字复现是否成立（Peach 299/119/334、Riverside 262/30/1/274）与 legacy 数据集逐项一致性。
3. `automation/config/pipeline_defaults_v1.json` 的 A1-only 默认与 A2 排除是否彻底（默认与 Promotion Evidence）。
4. 部署侧时序探针是否真的只增观测、不改 Real-time 执行。
5. 交付文档中的数字是否与 `build_report.json`、manifest 一致。
