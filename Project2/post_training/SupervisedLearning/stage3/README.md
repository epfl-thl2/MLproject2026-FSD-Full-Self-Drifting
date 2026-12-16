# Stage 3A / 3B: Human Correction Data Collection（人工纠偏数据采集）

Stage 3A 采集**独立的局部扰动人工纠偏数据**，用于 Stage 4 对 v8 模型进行
Fine-tuning。它复用 Stage 2 的 `collect.py`，通过 `--stage3` profile 切换为
Stage 3 专用交互，**不重新开发采集器、不修改 v8 模型与 Action Space**。

## 1. 交互流程

### Stage 3A：Controlled Recovery

```
MODEL DRIVING → DISTURBANCE IN PROGRESS → READY FOR TEACHER → C → CORRECTION → E → Y/N/D
```

### Stage 3B：Policy Correction

```text
MODEL DRIVING → T → CORRECTION → E (pause) → Y/N/D → SAME RACE / MODEL DRIVING
```

3B 不施加扰动，不使用 C，一场 Race 可有多个独立 T–E Episode。Y 保存至
`success/`，N 归档至 `failure/`，D 丢弃；选择后均清空当前 Episode 并续赛，
不重载、不重放。T 所在 decision 的动作前画面对齐首个人工实际动作；
T 前 CNN 动作只作 audit。

Stage 3B 实机测试命令（使用独立输出目录）：

```bash
python collect.py \
  --stage3b --mode racing \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --collection-id policy_correction_pilot \
  --collection-intent append \
  --output-dir demonstrations/stage3b_integration \
  --state checkpoints/mgba_start.ss0
```

Stage 3B manifest 使用 `data_source=policy_correction`；Stage 3A 使用
`data_source=controlled_recovery`。两者复用分类目录、原子写入、Session summary 和不覆盖保护，
但 3B 不使用 Case ID 断点语义。

| 阶段 | 行为 |
|---|---|
| MODEL DRIVING | v8 自动驾驶 |
| DISTURBANCE | 自动触发并完整施加预设扰动 |
| READY FOR TEACHER | 扰动结束后暂停游戏，等待 C |
| C | 恢复游戏，人工接管，开始记录纠偏数据 |
| CORRECTION | 人工驾驶；**实际执行动作被硬限制为 A / A+Left / A+Right** |
| E | 立即暂停游戏，停止录制，进入 Y/N/D 评价 |
| Y/N/D | 见下表 |

### Y/N/D 语义（Stage 3）

| 键 | 含义 | 数据处理 | 后续 |
|---|---|---|---|
| Y | 成功 | 保存有效纠偏数据到 `success/`，标记进度 | 进入下一案例 |
| N | 失败 | 归档到 `failure/`（用于分析，**不混入训练**），标记进度 | 进入下一案例 |
| D | 废弃 | 丢弃当前样本，**不标记完成** | 重新加载当前案例 |

### 保护性终止（达到阶段上限 / 超时）

流程进入 `PROTECTION LIMIT` 时不再提供“成功”：

| 键 | 含义 | 数据处理 | 后续 |
|---|---|---|---|
| Y | ARCHIVE | 写入 `archive/`，不进有效训练集 | 进入下一案例 |
| N | ARCHIVE | 写入 `archive/`，不进有效训练集 | 进入下一案例 |
| D | 重试 | 丢弃内存样本 | 重新加载当前案例 |

保护状态只在当前 Episode 生效，下一 Episode 会重新创建状态机并复位。

## 2. 启动命令

所有命令都在 `Project2/post_training/SupervisedLearning` 目录下，用项目 venv 运行。

### New（首次采集）

```bash
cd Project2/post_training/SupervisedLearning

python collect.py \
  --stage3 \
  --mode recovery \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --session-file stage3/pilot_manifest.json \
  --collection-id my_task \
  --collection-intent new \
  --output-dir demonstrations/stage3_my_task \
  --state checkpoints/mgba_start.ss0
```

### Resume（断点续采，只采未完成案例）

```bash
python collect.py \
  --stage3 --mode recovery \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --session-file stage3/pilot_manifest.json \
  --collection-id my_task \
  --collection-intent resume \
  --output-dir demonstrations/stage3_my_task \
  --state checkpoints/mgba_start.ss0
```

### Append（追加采样，不受 Resume 过滤限制）

```bash
python collect.py \
  --stage3 --mode recovery \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --session-file stage3/pilot_manifest.json \
  --collection-id my_task \
  --collection-intent append \
  --output-dir demonstrations/stage3_my_task \
  --state checkpoints/mgba_start.ss0
```

- `--collection-intent resume`：读取 `progress_<collection_id>.json`，跳过已完成案例。
- `--collection-intent append`：不跳过，可对已有案例重新采样、或追加新案例。
- `--collection-id`：跨 Session 进度关联键，必须与案例清单一一对应，避免误读其他任务进度。

### 分阶段运行上限（可选，保护机制）

```bash
  --max-model-decisions 600 \
  --max-correction-decisions 300
```

分别限制自动驾驶阶段和人工纠偏阶段的决策数（1 决策 ≈ 4 帧）。暂停期间不消耗配额。

## 3. 按键说明

| 键 | 作用 |
|---|---|
| C | 扰动结束后确认接管（恢复游戏，进入人工纠偏） |
| E | 结束人工纠偏，立即暂停并进入 Y/N/D |
| Y | 成功（保存 + 下一案例） |
| N | 失败（归档 + 下一案例） |
| D | 废弃（重试当前案例） |
| T | 仅模型失效时的紧急接管 |
| Q | 请求停止 Session（不会把未完成案例判定为成功） |
| 驾驶键 | X=A、Z=B、S=R、方向键=转向、Down+Z=倒车（实际执行被规范化为 A/A+Left/A+Right） |

## 4. 数据目录结构与保存规则

```
demonstrations/stage3_my_task/        # --output-dir（collection 根目录）
├── progress_my_task.json             # 断点续采进度（原子写入，含分类计数）
├── success/                          # Y 成功数据（Stage 4 训练用）
│   ├── c01_xxx_<stamp>_a01.npz
│   └── c01_xxx_<stamp>_a01.manifest.json
├── failure/                          # N 失败归档（仅分析，不进训练）
│   └── c02_xxx_<stamp>_a01.npz
├── archive/                          # 保护性终止 Y/N 归档（仅分析，不进训练）
│   └── c03_xxx_<stamp>_a01.npz
└── session_summary_<session_id>.json # 每个 Session 独立报告，不互相覆盖
```

- 每个 Episode 确认（Y/N/保护性 Y/N）后**立即原子落盘**，不等待 Session 结束。
- 成功 / 失败 / 保护性归档分目录存放，D 废弃不落盘。
- 进度文件记录 `cases` 的 `status/outcome`，以及 `counts.processed/success/failure/archived/retried/discarded`。
- 写入顺序是先数据、再进度；单文件原子写无法保证跨文件一致。因此 `resume` 启动时会
  扫描三个数据目录及历史根目录：只有 manifest 与可加载的 NPZ 同时存在且 outcome 为
  `success/failure/archive` 时，才把案例补记为已完成；孤儿 manifest 不会被误判。
- `new` 会清空该 `collection_id` 的进度账本（不删除已落盘数据），`resume` 跳过所有已
  处理案例，`append` 不跳过并允许对同一案例额外采样。
- 不同 Session / Episode / Attempt 通过 `run_id`（含时间戳 + case 序号 + attempt）隔离，
  默认拒绝覆盖（`--force` 才允许）；每个 Session 使用独立的 `session_summary_<session_id>.json`。

## 5. Metadata（manifest 字段）

成功与失败 NPZ 的 manifest 均包含：

`collection_id`、`session_id`、`episode_id`、`attempt`、`case_id`、`state_path`、
`perturbation_mask/frames/trigger_after_frames`、`correction_steps`、
`correction_frames`、`outcome`（success/failure）、`termination_reason`、`recovery`。

## 6. Stage 4 数据加载

```python
from src import dataset

runs = dataset.discover_stage3_runs(["demonstrations/stage3_my_task"])
# 只发现 success/ 目录下的 NPZ；failure/、Stage 1/2 顶层 NPZ 均被排除
for path in runs:
    run = dataset.load_run(path)   # 内部用 supervisable 过滤 + 对齐/动作空间校验
```

`discover_stage3_runs` 递归扫描各 collection 根目录下的 `success/` 子目录，
`load_run` 沿用既有的 `supervisable` 过滤与 Observation–Action 对齐 / Action Space
校验。普通 `discover_runs` / `--data` 入口也会按 manifest 的 `outcome` 或目录名排除
`archive/`、`failure/` 样本；`--stage3-data` 追加后再次执行封存案例检查。

## 7. 与 Stage 2 的兼容性

- 不加 `--stage3` 时，`collect.py` 行为与 Stage 2 完全一致（E 交还模型、Y/N/D 语义、
  自动保存路径等均由 `human_correction=False` 门控，默认关闭）。
- `--max-decisions` / `--max-seconds` 仍作为 Stage 2 的既有保护机制保留。
