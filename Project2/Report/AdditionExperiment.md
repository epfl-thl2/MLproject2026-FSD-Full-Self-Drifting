# Project 2 高性价比补充实验与数据采集指令（`AdditionExperiment.md`）

本文档面向代码 Agent 与项目成员，列出**无法仅靠离线 GPU 脚本完成、但对 EPFL CS-433 Project 2 报告评分提升最大**的实机/采集实验。

> **说明（已自动完成的离线实验，无需重复跑）**：
> 本机离线脚本 `Report/Write/scripts/run_offline_experiments.py` 已自动完成：
> 1. 现有 V8 / Recovery State Head / 闭环日志 / 音频日志的全量口径核验与单帧推理延迟测试（CUDA & CPU）；
> 2. 12 段 Peach Circuit 常规示教的 **6-Fold Whole-Run Cross-Validation（`mean ± std`）**，公平对比 Always-A、加权 L2 Logistic Regression、无权重 CNN BC、逆频加权 CNN BC，并产出带误差带的学习曲线；
> 3. Recovery State Head 的 **5-Seed 单因素控制消融**（完整 2-step 加权 MLP vs. 单帧 $[h_t]$ vs. Linear Probe vs. 无权重 MLP），同时汇报含 `recovery_07` 与完全无上游重叠的 `run_11/12` 敏感性子集。

因此，下述实验专门补齐**闭环配对对照、奇异工况回正鲁棒性、零重叠恢复泛化、物理相机抓帧定量基准与受控真人音频交叉试验**——直接支撑报告的核心创新主张（“PD 提升正常行驶控制能力 + 视觉/恢复切换提升奇异工况鲁棒性 + 全链路解耦扩展性”）。

---

## 实验总览与优先级

| 优先级 | 实验名称 | 核心回答的报告问题 | 预计耗时 | 收益等级 |
| :---: | :--- | :--- | :---: | :---: |
| **P0** | Exp 1：固定起点闭环配对对照（含地形遥测消融） | 公平量化 PD、纯视觉 BC、混合融合、融合+恢复头在正常起步下的完赛率与用时（`mean ± std`），并剥离 `terrainType==4` 的贡献 | 30–45 min | ★★★★★ |
| **P0** | Exp 2：奇异/离路扰动分支回正对比 | **直接证明核心独特性**：在路边几何消失的卡墙/深草地/偏航奇异状态下，纯 PD 失效而混合+恢复头能成功回正 | 25–35 min | ★★★★★ |
| **P1** | Exp 3：录制 2 段全新零重叠恢复录像 | 彻底消除“上游 V6 曾见过 `recovery_06/07`”的泄漏质疑，提供 100% 干净的恢复头测试指标 | 15–20 min | ★★★★☆ |
| **P1** | Exp 4：物理相机抓帧模块延迟与域偏移基准 | 为报告中的“已实现相机抓取但尚未接入闭环”提供真实帧率、延迟与动作一致性定量依据 | 20–30 min | ★★★★☆ |
| **P2** | Exp 5：受控真人听觉提示交叉试验（A/B/C） | 在统一条件和轮换顺序下对比无提示 / 语音 / 立体声音调，消除练习效应与词表混杂 | 45–60 min | ★★★☆☆ |

---

## Exp 1（P0）：固定起点闭环配对对照 + 地形遥测消融

### 实验目标
当前闭环结果（`ReportInstuct.md` 第 6.2 节）均为单局非配对运行，且自动模式默认开启了 `terrainType==4` 地形遥测。通过与训练数据同分布的 **Peach Circuit Race/GP（含 AI 对手）** 固定起点、同一物理/软件条件下的 $N$ 次试验，给出每个条件的平均完成时间（`mean ± std`，仅统计成功完赛局）和完成率，同时检验**纯视觉（关闭地形遥测）**与**启用地形遥测**的差异。

No-opponent Time Trial 与当前 V8/state head 训练分布不同（HUD、无对手、`place=0`），会导致纯 V8 输出偏左打圈；除非先在 Time Trial 数据上重训/微调模型，否则不作为 Exp1 的公平对比环境。

### 严格实验设置
- **固定环境**：同一台机器、同一 mGBA 版本、同一 **Peach Circuit Race/GP ROM（允许 AI 对手）**、同一角色、同一 4 帧步长、同一转向时长保护器（0.3 s ≈ 18 帧）、同一单局超时上限（如 180 s 墙钟或 12,000 游戏帧）。记录并报告 AI 对手导致的碰撞噪声。
- **固定起点**：使用 Race 起点 `mgba_start.state`（SHA-256 `a1d532bb88a45db71981f751734fa6823b575262fb7ce2a2ab34b25f279ec5db`），每局从同一起点开始。
  - 每个配置固定重复 $N=5$ 局；主统计口径为**成功完赛时间均值 ± 标准差（mean ± std，分母为成功局）**和**完成率（finished/N）**；最好成绩可作为附录，不替代均值。
  - 若以后重训了 Time Trial 模型，再单独使用 `mgba_timetrial_start.state` 做无对手 Time Trial 对比。
- **对比的 6 组条件（每次仅变单一因素）**：
  1. `pure_bc`：`v8_road_pd_drive.py --mode v8`（纯视觉 BC，含同一转向限制器）
  2. `pd_vision_only`：`--mode pd` 且**关闭** `terrainType==4` 传入（纯视觉几何 PD 基线）
  3. `pd_terrain`：`--mode pd` 且开启 `terrainType==4`
  4. `fusion_2575_vision`：`--mode fusion`（25/75，关闭状态头，关闭 `terrainType==4`）
  5. `fusion_state_cap_vision`：`--mode fusion` + `state_head_v2` + 1.0 s 超时上限（**纯视觉关闭地形遥测**）
  6. `fusion_state_cap_terrain`：`--mode fusion` + `state_head_v2` + 1.0 s 超时上限（开启地形遥测，对应原 `_cap`）

### 必须记录的数据字段
每局保留完整 `decisions.jsonl` 和 `summary.json`，并在汇总 JSON `Report/Write/experiments/exp1_paired_closed_loop.json` 中输出每局结果、每个条件的成功完赛时间 `mean ± std` 和完成率；最好成绩可作附录补充：
- `condition`, `start_state_id`, `start_state_sha256`, `git_commit`, `v8_sha256`, `state_head_sha256`
- `completed_3_laps` (`bool`), `termination_reason` (`finish` / `timeout` / `stuck` / `crash`)
- `crossline_seconds`（首次 `lap==0` 到首次 `lap==3` 的 `frame_end` 差除以 `59.7275`）
- `wall_seconds`, `decisions`, `terrain4_count`, `terrain4_ratio`
- `steer_overrides`, `source_counts` (`fusion` / `state_recover_v8` / `v8_fallback` / `pd`)
- `state_entries`, `state_natural_exits`, `state_timeouts`

---

## Exp 2（P0）：奇异 / 离路扰动分支回正基准（核心鲁棒性证据）

### 实验目标
直接验证本系统的核心卖点：**当车辆陷入深草地、顶墙卡死或大角度偏航导致 RGB 路边几何失效时，纯 PD 无法恢复，而视觉 BC 与混合+恢复状态机能够成功回正并恢复正常推进。**

### 严格实验设置
1. **构造固定奇异存档**（保存至 `SupervisedLearning/eval_states/singular_01..K.state`，并记录 SHA-256 与初始帧截图）：
   - **最低配置 $K=3$**：每类 1 个，分别覆盖深草地离路、顶墙/护栏卡死、大角度偏航/轻度逆向；只作为定性案例证明。
   - **推荐配置 $K=6$**：每类 2 个，可报告每类回正率与总体 $k/K$；时间不足时先用 $K=3$，不要把 3 个案例写成稳定统计结论。
   - 深草地：车辆完全偏离路面，`terrainType == 4`，路边线不可见或仅单侧残缺；
   - 卡墙：低速 `speed <= 250` 且朝向指向墙壁；
   - 偏航/逆行：弯道过转后车头严重偏离赛道切线。
2. **严格分支回放**：对每一个存档 `singular_k.state`，分别加载后运行以下 4 种控制器，单次观察窗口固定为 **10.0 秒（600 游戏帧）**：
   - `pd_vision_only`（纯视觉 PD）
   - `pd_terrain`（带地形遥测的 PD）
   - `pure_bc`（纯视觉 BC）
   - `fusion_state_cap_vision`（混合 25/75 + 恢复头 + 1.0 s 超时上限，纯视觉）
   - （可选加测 `fusion_state_cap_terrain`）
3. **预注册成功判据（不可事后更改）**：
   - **成功回正（Recovered）**：在 600 游戏帧内，车辆同时满足 (a) 回到有效路面（`terrainType != 4` 且连续 ≥ 3 次决策 `road_fresh == True`），且 (b) 沿正确方向推进至少 1 个新的有效检查点（`checkpoint` 前进且 `wrong_way == False`）。

### 必须记录的数据字段
汇总写入 `Report/Write/experiments/exp2_singular_recovery.json`：
- 每个 `(state_id, category, controller)` 的：`recovered` (`bool`)、`time_to_recover_s`（若成功）、`state_head_first_trigger_s`（进入恢复时延）、`state_timeouts`、`final_speed`、`final_terrain`、`checkpoint_delta`。
- 汇总各控制器的总回正率 $k/K$、按故障类别（深草/卡墙/偏航）的回正率、成功子集的中位/平均回正时间。

---

## Exp 3（P1）：录制 2 段全新零重叠恢复录像（消除上游泄漏）

### 实验目标
目前 `state_head_v2` 的测试集含 `recovery_07.npz`，但上游冻结 CNN（`bc_model_v8` 继承自 `bc_model_v6`）在动作训练阶段曾见过 `recovery_06/07`。只需录制 **2 段全新恢复示教**（约 2–3 分钟人工操作），无需重训任何模型，直接前向推理即可得到 **100% 零上游重叠的恢复检测泛化指标**。

### 操作步骤
1. 使用与 `recovery_01..07` 完全相同的录制脚本 `SupervisedLearning/record.py`，在 Peach Circuit 录制 `recovery_08.npz` 和 `recovery_09.npz`（每段包含至少 5–8 次从偏离/卡墙/深草地恢复回赛道的真实人类操作）。
2. **切勿覆盖或混入原有训练脚本默认目录**，建议存入 `SupervisedLearning/demonstrations_heldout_clean/`。
3. 直接加载已冻结的 `bc_model_v8.pt` 与 `state_head_v2.pt`，按完全相同的弱标签定义（`speeds <= 250`，前后各扩 4 步）计算并保存至 `Report/Write/experiments/exp3_clean_recovery_eval.json`：
   - 样本数、正例数、AUROC、AP（PR-AUC）；
   - 在验证集固定阈值 `0.42` 与在线阈值 `0.80` 下的 Precision / Recall / F1 / 混淆矩阵（TN/FP/FN/TP）。

---

## Exp 4（P1）：物理相机抓帧模块工程基准与域偏移测试

### 实验目标
报告中需客观介绍“已开发独立物理相机抓帧模块，但尚未接入端到端实机闭环”。为了避免只停留在口头陈述，补充一组轻量级定量基准，证明其**实时可行性**并量化**相机拍摄画面与模拟器直出画面之间的域偏移（Domain Shift）**。

### 操作步骤
1. 记录相机抓帧模块的代码路径、分辨率与裁剪/透视校正方法（将物理拍摄的游戏屏幕区域映射到 `240×160` 灰度输入）。
2. **吞吐与延迟基准**：连续采集 300 帧，统计采集 FPS 与单帧耗时（`mean ± std` ms，含裁剪与灰度化）。
3. **域偏移离线一致性测试**（可选配对 2 种条件：正常室内光正拍 + 轻微偏角或偏暗光照）：
   - 同步保存至少 100–200 对 `(模拟器直出帧, 相机同步抓取并校正后的帧)`（可通过回放 `run_11` 录像视频并架设相机拍摄屏幕实现，无需现场开局！）；
   - 将两路图像分别输入冻结的 `bc_model_v8.pt`，计算：
     - 两路预测动作一致率（Agreement %）；
     - 相对真实人类标签的精确匹配率与三类宏召回率对比（直出帧 vs. 相机帧）。
4. 结果保存至 `Report/Write/experiments/exp4_camera_benchmark.json`。

---

## Exp 5（P2，如时间允许）：受控真人听觉提示交叉试验（A/B/C）

### 实验目标
解决当前 4 份真人日志词表、时长、左右比例与遮挡条件不统一的问题。

### 严格实验设置
- **固定条件**：同一固定起点、同一玩家、同一遮挡方式（如半透明遮罩或全屏遮挡，明确记录）、开启相同方向建议源与 `player_feedback` 设置。
- **3 组条件（按拉丁方顺序轮换，如 `A→B→C`、`B→C→A` 控制练习效应）**：
  - **A**：无听觉提示基线；
  - **B**：英文语音提示（仅 Left/Right，与音调词表一致，最小间隔 1.0 s）；
  - **C**：立体声音调提示（仅 Left 660 Hz / Right 880 Hz，先测 0.33 s 间隔；若想剥离频率影响，额外加测 1.0 s 间隔的音调）。
- **必须记录**：知情同意确认、参与人数（不以文件名推断身份）、每局完赛进度（圈数/检查点）、用时、草地占比、1 秒同向重叠（含剔除已按键后的新响应重叠）、以及每局后的 1–5 分主观认知负担评分。结果保存至 `Report/Write/experiments/exp5_audio_crossover.json`。

---

## 数据交付约定（供写作 Agent 自动接入报告）

请代码 Agent 在完成任意上述实验后，将汇总 JSON 文件放置于：
- `E:\exchange-epfl\Machine_Learning\Project2\Report\Write\experiments\exp1_paired_closed_loop.json`
- `E:\exchange-epfl\Machine_Learning\Project2\Report\Write\experiments\exp2_singular_recovery.json`
- `E:\exchange-epfl\Machine_Learning\Project2\Report\Write\experiments\exp3_clean_recovery_eval.json`
- `E:\exchange-epfl\Machine_Learning\Project2\Report\Write\experiments\exp4_camera_benchmark.json`
- `E:\exchange-epfl\Machine_Learning\Project2\Report\Write\experiments\exp5_audio_crossover.json`

所有 JSON 均需包含 `timestamp`、`git_commit`、`device` 字段，严禁编造缺失项或混合不同实验分母。一旦文件就绪，写作 Agent 可直接读取更新正文表格与插图。
