# 双策略原型整合：最小设计方案（v1，已批准）

- 日期：2026-12-08
- 状态：**设计已批准，进入实现**。实现前须冻结 `dual_policy_config_v1.json`；参数冻结后不得按单个案例调参，任何改动必须新建 v2 配置。
- 定位：Peach C + Combined 是**待验证的系统组合**，不是已证明最优的最终架构。上一轮只证明 Peach C 在**整场动作稳定性**与离线分类上占优；**未**证明其正常驾驶速度或首次异常前驾驶质量优于 Combined（见 `NORMAL_START_RACING_REPORT.md` §4.4 / §9）。
- 本版已纳入用户批准的 7 条调整，落实对照见 §8。

---

## 0. 冻结范围

| 项 | 冻结内容 |
|---|---|
| Racing Policy | Peach Racing C — `stage6/checkpoints/bc_stage6_peach_racing_c.pt`，SHA `2930da5d2a6d7c376c5ed8a5bd0dc8f34b05a37298c37eb30f863ef885611d3d` |
| Recovery Policy | Stage 4 Combined — `checkpoints/bc_stage4_combined.pt`，SHA `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2` |
| 历史候选 | Peach Racing V 保留，不参与整合 |
| 不改动 | 权重、CNN Architecture、Action Space `{1, 17, 33}`、数据筛选规则、冻结异常评估规则、Passive Recorder、Frame-lock、Autonomous Decision Exploration |
| 不新增 | 起步模型、第三策略、Information Selection、Voice Guidance、新采集数据、新起始 State |

单模型运行方式保持可用且行为不变；双策略仅由**独立运行配置**启用。

---

## 1. 可复用模块盘点（只读核对结果）

| 模块 | 位置 | 复用方式 |
|---|---|---|
| 遥测快照 | `src/common.py:703-721` `telemetry_snapshot()` | 9 个键：`speed, lap, cp, place, time, isGoingBackwards, race_state, terrainType, frame`。Selector 只读这些键，不新增遥测字段 |
| 阈值常量 | `Project2/ReinforceLearning/src/config.py:254-296` | `BACKWARDS_THRESHOLD=15`、`ACTIVE_RACE_STATES=(115,113,81)`、`FINISH_RACE_STATES=(117,4)`；terrain 取值语义 |
| 恢复稳定性判据 | `src/evaluation.py:252-354` `RecoveryTracker` | **不复用、不修改**：它属于冻结的扰动恢复报告路径。Selector 的"可行驶地形 + 朝前 + 有效正向推进"是独立实时判据（用户调整 3），两者不得互相调用或共享函数，避免实时调参污染历史报告语义 |
| 模型加载 | `src/model.py:145-165` `load_checkpoint()` | 加载两次；断言两个 checkpoint 的 `class_masks / class_labels / decision_frames / observation_shape` 完全一致 |
| 转向限制器 | `src/steering.py:14-65` `SteeringLimiter` | **单一实例跨两策略共享**，切换时不 reset（见 §3.4） |
| 决策循环 | `src/baseline_eval.py:459-566` | 插入点在 461（读遥测）与 471（limiter）之间 |
| 日志 | `src/baseline_eval.py:400-410` `emit()` / `capture_event()` | 新增独立 `type` 的 `policy_switch` 事件；向 `control_step` 增加字段 |
| 起点校验 | `src/baseline_eval.py:423-444` | 完全不变；双策略仍使用 `mgba_start.ss0` 与既有 manifest |
| 测试 | `tests/test_baseline_evaluation.py`（26 个测试）、仓库根 `.venv/bin/python -m unittest discover -s tests`（223 项） | 新增 Selector 单测后全量回归 |

**当前代码中没有任何 `PolicySelector` / `policy_switch` / `active_policy` 实现**，所有实时入口都是单 checkpoint 加载。位置/朝向字段不存在（`observation.py` 明确说明只读 track ID / progress / terrain），因此本轮**只能基于 Telemetry 做切换**，不描述为纯视觉状态检测。

---

## 2. 状态机

两个状态，无第三状态：

```
          NORMAL (Peach C)
             │  │
   E1/E2/E3/E4│  │ 退出条件全部满足且持续 12 决策
             ▼  │
        RECOVERY (Combined)
```

### 2.1 正常状态判定

`NORMAL` 是默认状态，也是每次运行的初始状态（起点必须已通过 `start_state_validation` + `start_state_fitness` 双重校验）。除入口规则触发外，不改变状态。

**不发附加动作**：切换本身不产生任何按键事件。下一决策由选中策略给出预测，经过同一个 `SteeringLimiter` 与同一个扰动调度器后执行。

### 2.2 实时入口规则（NORMAL → RECOVERY）

在**每个决策的 `before` 遥测**上判定。遥测边界与 `src/baseline_eval.py:461` 一致。

| 编号 | 实时规则（v1） | 触发后的策略 | 对应报告规则 | 差异说明 |
|---|---|---|---|---|
| E1 | `terrainType ∈ {3,4}` 连续 **3** 决策 | Recovery | 连续 4 决策 | 报告可事后等待，实时需更早介入；仍保留"连续"以滤掉单帧抖动 |
| E2 | `isGoingBackwards ∈ {16,24}` 连续 **2** 决策 | Recovery | 连续 2 决策 | 已足够快，保持不变 |
| E3 | `speed < 100` 连续 **6** 决策 | Recovery | 连续 15 决策（且 grace 180 帧后） | 更快识别停滞 |
| E4（可选，默认启用） | 归一化进度连续 **90** 决策无增长且 `speed < 300` | Recovery | 连续 150 决策 | 150 决策≈15.7 s 对实时过慢；90 决策≈9.4 s。Peach 正常 cp 每约 35–45 决策推进一次，90 可避免误判 |

**共同的起步保护**：`frame < start_frame + 180` 期间不评估 E3/E4（与冻结报告规则同一 180 帧 grace）。实测静止发车只需 5 个决策完成起步、其中仅 4 个决策 `speed < 100`，故 180 帧充分覆盖，**正常起跑不会被误判**。E1/E2 不受 grace 限制（起跑阶段实测 terrain 恒为 2、back 恒为 0，不会误触发）。

**prestart 哨兵**：所有"进度"计算必须先做 `lap == 2005 → lap 0` 归一化（与 `stage6_normal_start_analysis.py:normalised_progress()` 同一处理）。否则 2005 会被读成 16040，进度闸门永久失效。哨兵语义保留：仍表示"圈尚未确立"。

> **重要区分**：上表是**新的实时切换规则**，不是冻结的异常评估规则。冻结规则（`stage6_peach_closed_loop_analysis.py:first_abnormal()`）**保持原样，不用于实时控制，也不对历史结果重新评分**。二者阈值不同是设计意图：报告追求稳定归因，实时追求及时介入。

### 2.3 恢复完成判定（RECOVERY → NORMAL）

必须**同时**满足以下条件并**连续保持 12 决策**（≈1.26 s）：

1. `terrainType ∈ {0,1,2}`（可行驶路面）
2. `isGoingBackwards ∈ {0,8}`（朝前）
3. `speed ≥ 100`（已脱离静止）
4. **有效正向推进**（进度闸门，见下文）
5. 最短驻留：进入 Recovery 后至少 **8 决策**（≈0.85 s）才允许考虑退出

**进度闸门语义（按用户调整 1 修订）**：不使用"必须超过进入 Recovery 时的绝对进度"这一机械条件。

- 进度单位：`progress_unit = lap_norm * 8 + cp // 4`，其中 `lap == 2005` 先归一化为 0；一个单位 = 4 个 checkpoint，避免单帧 cp 抖动被当作推进。
- 记录进入 Recovery 时的 `entry_progress`，以及进入后观测到的 `min_progress`。
- 有效正向推进成立当且仅当：
  - `current_progress - min_progress ≥ 1`（从回退后的最低点真的向前推进了至少一个 checkpoint 粒度）；**并且**
  - `current_progress ≥ entry_progress - max_rollback_units`（默认 `max_rollback_units = 2`，即允许脱轨后从最多 8 个 checkpoint 之前重新上路）。
- 这既阻止"回到路面但原地打转/持续倒退"被误判为恢复，也允许"脱轨导致进度回退后重新推进"正常退出。

若进入 Recovery 后 **120 决策**（≈12.6 s）仍无有效正向推进，保持 Recovery 并发出一次 `recovery_stalled` 诊断事件（不强制退出，也不切换到第三策略）。

### 2.4 避免高频切换（Hysteresis）

| 机制 | 参数 | 作用 |
|---|---|---|
| 非对称阈值 | 入口 2–3 决策，退出 12 决策 | 进入快、退出慢 |
| 退出合取 | 4 个条件 AND，不是 OR | 任一条件不满足即重置连续计数 |
| 最短驻留 | 8 决策 | 防止瞬时抖动导致来回切换 |
| 进度闸门 | 从进入后最低点推进 ≥ 1 单位，且允许 ≤ 2 单位回退 | 防止"在可行驶路面上原地打转"被误判为已恢复，同时不机械要求超过入场绝对进度 |
| **无 E1 冷却** | 退出 Recovery 后 E1 离道检测**立即恢复生效**，不设置任何屏蔽窗口（用户调整 2） | 不掩盖退出后的真实离道；防抖只依赖 E1 自身的"连续 3 决策"和非对称驻留 |
| 限制器共享 | 切换时**不** `limiter.reset()` | `SteeringLimiter` 的 `direction/start_frame` 描述"按键已保持多久"，与策略无关；reset 会在切换瞬间多打一次方向，构成控制冲突 |
| 单推断/决策 | 一个决策只对选中网络做一次 forward | 切换不叠加推断，不引入额外控制 |

**验收判据（功能测试）**：不存在间隔 < 2 秒且连续 3 次以上的来回切换；每次切换均有完整事件记录。若退出后再次真实离道，E1 必须能够重新触发，不得因"刚退出"而被静默屏蔽。

---

## 3. 运行机制

- 保持 Real-time、`decision_frames = 4`、0.3 s Steering Limiter、三类别 `{1,17,33}` 不变。
- 新增可选 CLI `--policy-config <json>`：
  - **不传**：完全沿用现有单模型路径（`model.load_checkpoint()` 一次），行为与产物结构不变；
  - **传入**：加载两个 checkpoint，断言二者元信息一致，构造 `PolicySelector`，进入双策略模式。
- 新增双策略配置 `stage6/evaluation/cases/dual_policy_config_v1.json`：两个 checkpoint 路径与 SHA、§2 的全部阈值、`frozen: true` 与冻结时间。配置在功能测试/回放/冒烟/正式闭环之前冻结（用户调整 4）；读取时校验 `frozen` 与两个 SHA，不一致直接失败。回放只允许读配置，不允许写回。若参数确需改动，新建 `dual_policy_config_v2.json`，v1 文件与既有结果保持只读。
- 入口点由配置决定，不使用文件名约定、不自动探测。

### 3.1 决策边界

在 `src/baseline_eval.py` 的 461–471 之间插入：

```
before = reader.read()                       # 既有，461
policy_id, events = selector.choose(before)  # 新增：返回 (policy_id, event_list)
network = networks[policy_id]                # 新增：替换原单一 network
step_masks = masks[policy_id]                # 新增
probabilities = softmax(network(tensor))     # 既有，467：仍只做一次 forward
limited_mask = limiter.apply(...)            # 既有，471：共享 limiter，切换不 reset
```

`event_list` 为 0 或 1 个 `policy_switch`，另可能含 1 个 `recovery_stalled` 诊断事件；Selector 不产生按键事件。`class_labels` / `confidence` / `control_step` 记录选中策略的标签，保持下游分析器可读。

### 3.2 日志（每次切换必须可追责）

新增独立 `type`，不改动单模型 `control_step` 字段集合，保证既有分析器兼容：

```json
{
  "type": "policy_switch",
  "frame": <int>,
  "game_time_raw": <int>,
  "from_policy": "racing" | "recovery",
  "to_policy": "racing" | "recovery",
  "reason": "E1_off_course | E2_wrong_way | E3_low_speed | E4_no_progress | exit_stable",
  "state": { ...9 项遥测... },
  "normalized_progress": <int>,
  "consecutive_decisions": <int>,
  "dwell_decisions": <int>,
  "wall_time": <float>
}
```

`recovery_stalled` 使用相同的事件骨架，`from_policy = to_policy = "recovery"`，`reason = "recovery_stalled"`，每次进入 Recovery 最多发一次，不是策略切换。

双策略模式下 `control_step` 增加两个字段：`active_policy`、`policy_reason`（不删除既有字段；单模型模式下不增加）。
`summary.json` 增加 `policy` 块：`switches`、`switch_reasons`、`racing_decisions`、`recovery_decisions`、`racing_seconds`、`recovery_seconds`、`stalled_events`、`load_seconds`、`mean_inference_ms`、`mean_decision_cycle_ms`、`max_decision_cycle_ms`、`frames_per_decision`。

### 3.3 延迟检查

- 启动时记录 `dual_model_load_seconds`（一次性成本，与每决策无关）。
- 每决策用 `time.perf_counter()` 记录推断耗时与完整决策周期；与单模型基线（实测 6.16–6.42 帧/决策、4.005–4.073 按键帧/决策）对比。
- 预期每决策额外开销只有计数器与字典查询（< 0.1 ms），**零额外 forward**；验收要求额外延迟 < 单模型周期的 5 %。
- 若超出，回退方案是把两个网络合并为一个按 policy id 索引的容器，避免重复预处理（不改变权重）。

---

## 4. 需要新增 / 修改的代码

### 新增

| 文件 | 内容 |
|---|---|
| `src/policy_selector.py` | `PolicySelectorConfig` dataclass、`PolicySelector`、`POLICY_RACING/POLICY_RECOVERY`、入口/退出状态机、hysteresis 计数、`switch_event()` |
| `stage6/evaluation/cases/dual_policy_config_v1.json` | 冻结的双策略配置（两权重路径 + SHA + 全部阈值） |
| `tests/test_policy_selector.py` | 状态机单测：E1/E2/E3/E4 触发、起跑 grace 不误判、2005 哨兵、退出需 AND + 12 决策、最短驻留、回退容差下的有效正向推进、退出后 E1 立即重新触发、无高频切换、切换不产生按键 |
| `stage6/run_eval_dual_policy.sh` | 独立运行脚本（与单模型脚本分离） |
| `stage6/evaluation/DUAL_POLICY_DESIGN.md` | 本设计文档 |

### 修改

| 文件 | 改动 | 兼容性保障 |
|---|---|---|
| `src/baseline_eval.py` | 可选 `--policy-config`；双模型加载与元信息断言；461–471 插入 selector；新增两类日志字段；延迟计时；summary 增加 `policy` 块 | 不传参时走原路径，单模型 `control_step` 字段集合不变 |

不修改：`src/evaluation.py`、`src/model.py`、`src/steering.py`、`src/common.py`、任何 checkpoint、任何数据筛选脚本、任何历史评估 JSON。

---

## 5. 最小验证顺序

### A. 功能测试 → 回归测试（不启动 mGBA，严格按此顺序）

1. `tests/test_policy_selector.py` 全绿（功能测试）。
2. 全量回归：`.venv/bin/python -m unittest discover -s tests`；确认单模型路径与既有 223 项测试不受影响。
3. **离线日志回放（仅功能验证，不是实验结果）**：把已有 12 次运行的 `events.jsonl` 中 `control_step` 遥测逐条喂给冻结的 Selector，统计每次运行会触发多少次切换、首次切换位置、退出耗时。只用于发现崩溃/字段缺失/明显误触发；**不据此调参、不据此声称双策略有效**（用户调整 3、4）。

### B. Real-time 冒烟（1 次，短预算）

- 进入条件：A 阶段全部通过、`dual_policy_config_v1.json` 已冻结。
- 起点 `mgba_start.ss0`，预算 60 s 游戏时间 / 180 s 墙钟，标记为技术验证，**不计入性能对照**。
- 验证：起跑时 `active_policy == racing`；自然发生的离道能触发 `policy_switch → recovery`；稳定后能切回 racing；退出后若再次离道 E1 仍能触发；无 `error` 事件、无按键冲突；事件字段完整。
- 若该短跑未自然出现离道，才考虑复用既有扰动用例做受控功能验证；优先依靠自然异常，避免新增 Recovery 实验。

### C. 最小闭环对照

- 起点：`mgba_start.ss0`（唯一已确认标准起跑存档），A1 标准发车格。
- **复用基线，不重复运行**：Combined A1 ×3、Peach C A1 ×3，全部符合同一存档、同一预算与双重起点校验。
- **仅新增**：双策略 ×3 次完整运行（与基线 n 对齐）；冒烟运行单列，不进入统计分母。
- 对照实验数 = 3 次新增闭环；不因结果不理想追加实验、不扩大样本（用户调整 6）。

| 用户要求的重点 | 报告中的指标 |
|---|---|
| 异常持续时间是否缩短 | 冻结异常规则下每条异常 bout 的决策数/秒、离道 bout、逆行 bout、低停滞 bout；与两组单模型基线配对比较 |
| 恢复成功率是否提高 | `policy_switch → recovery` 次数、每次进入后是否切回 racing、入 Recovery 到切回的决策数/秒、`recovery_stalled` 次数；冻结报告口径的 recovery 结果单列，不混用 |
| 正常驾驶稳定性是否保留 | 首次异常前动作切换率、直左/右反转率、直行占比、SteeringLimiter override 率；两策略工作段分别统计 |
| 策略工作时间 | Racing / Recovery 各自决策数、秒数、占比与分段分布 |
| 切换原因与频率 | 按 `E1/E2/E3/E4/exit_stable` 统计次数、每千决策切换率、最短切换间隔、重复切换案例 |
| 决策延迟 | 双模型加载秒数、每决策推断耗时、完整决策周期、实际帧/决策、按键执行帧/决策，与单模型基线三口径对比 |

辅助指标仍记录完赛率、`elapsed_game_seconds`、逐圈用时、离道/逆行占比；**分桶**：静止发车 / 行进间 / 局部 Segment 分开统计，不合并为单一成绩。

---

## 6. 停止条件

- 若功能测试中无法在不误触发的前提下区分正常/异常，停止并报告，不强行上线；
- 若闭环中切换次数超过验收判据或出现控制冲突，停止并回退到单模型路径；
- 若双策略相对 Peach C 单模型无可测收益，如实报告"未证实"，不追加实验扩大样本。

---

## 7. 明确不做

不追加人工数据采集；不重新训练 CNN；不继续扩大单模型评估；不新增起始 State；不修改 Passive Recorder；不继续 Frame-lock 或 Autonomous Decision Exploration；不实现 Information Selection 与 Voice Guidance；不修改冻结异常评估规则；不对历史结果重新评分；不实现纯视觉状态检测。

---

## 8. 批准的 7 条调整落实对照

| # | 用户要求 | 落实位置 |
|---|---|---|
| 1 | 恢复进度闸门不机械要求超过入场绝对进度，按 checkpoint 粒度与回退判断 | §2.4：`progress_unit`、`min_progress`、`max_rollback_units = 2`，"有效正向推进" AND 条件 |
| 2 | 退出 Recovery 后不屏蔽 E1 | §2.4："无 E1 冷却"行；§3.1/§5.B 验收均要求退出后 E1 可立即重新触发 |
| 3 | 实时规则与冻结报告规则独立；回放仅功能验证 | §1 `RecoveryTracker` 行（不复用、不修改）；§2.2 重要区分；§5.A.3 回放仅功能验证、不调参 |
| 4 | 正式闭环前冻结 Selector v1 参数 | §3 配置冻结与 SHA 校验；任何改动新建 v2 |
| 5 | 顺序：功能测试 → 回归测试 → Real-time Smoke | §5 A/B，进入 B 的门槛写明 |
| 6 | 正式闭环仅新增 Dual ×3，复用 A1 基线 | §5.C：仅 3 次新增，冒烟单列 |
| 7 | 重点验证六类指标 | §5.C 表格逐项列明 |

---

**当前状态**：设计获批，进入实现与最小闭环验证。完成报告后停止，等待下一步确认。
