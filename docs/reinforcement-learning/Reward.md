# Mario Kart 强化学习奖励规则

本文档对应当前代码：

- `ReinforceLearning/src/config.py`
- `ReinforceLearning/src/reward.py`
- `ReinforceLearning/src/observation.py`
- `ReinforceLearning/src/enviroment.py`

当前 telemetry 已做过人工校准，但 `TELEMETRY_VERIFIED` 仍保持 `False`，因此 reward 中的 `info["provisional"]` 目前仍表示“奖励尚未完成整场比赛级别的最终验证”。

## 1. 当前模式

当前默认为：

```text
REWARD_MODE = "reference"
```

Reference 模式每步只计算以下核心项：

```text
reward =
    checkpoint_reward
  + wall_event
  + terrain_event
  + backwards_event
  + time_event
```

这些事件都按游戏内 `time` 计时器触发，不使用 wall-clock 秒数。`repeat_action` 作为额外的决策级行为惩罚在 reference 模式下同样生效；其余 progress/start/lap/coin/speed/low_speed/no_progress/stuck 自定义项在 reference 模式下为 0。

## 2. Reference 权重与触发

| 分量 | 数值 | 触发方式 |
| --- | ---: | --- |
| `checkpoint` | `checkpointValue × (1.4 - place/10)` | 新的 checkpoint；Time Trial 不乘 place |
| `wall` | `-2.0` | 每个新的碰撞上升沿扣一次；事件仍用于统计和 earlyStop |
| `terrain` | `-15.0` | 不安全地形且 `time` 跨越 50 的边界 |
| `backwards` | `-20.0` | （`isGoingBackwards>15` 或 signed speed<0）且 `time` 跨越 10 的边界 |
| `time` | `-1.0`，速度 >1080 时 `-0.5` | `race_state=115` 且 `time` 跨越 50 的边界 |

checkpoint 的基准值为：

```text
checkpointValue = floor(8700 / ((lapsize / 4) * 3))
```

Peach Circuit 的 `lapsize=29` 时为 `400`。比赛最后一名 `place=7` 时每个 checkpoint 约 `280`，因此进度奖励远大于单次 wall/backwards 事件。

如果 `time` 的轮询跳过了精确的 `%10`/`%50` 时刻，代码用“相邻两个采样跨过边界”触发，避免因为控制频率较低而漏掉事件。

## 3. 圈数和 checkpoint

`lap` 是 0-based：

```text
lap = 0  → 第 1 圈
lap = 1  → 第 2 圈
lap = 2  → 第 3 圈
lap = 3  → 完赛
```

起跑线前 `lap` 可能是未初始化的无效值，例如 `2005`；只有进入有效比赛后才参与 progress 和 lap reward。

`cp` 是当前 checkpoint，从 0 开始，每个 checkpoint 增加 4，最大值取决于赛道。当前进度计算为：

```text
progress = lap * checkpoint_span + cp
```

当前已知赛道 checkpoint span：

| track | span |
| ---: | ---: |
| 35 | 29 |
| 11 | 13 |
| 23 | 49 |
| 73 | 29 |
| 63 | 41 |
| 27 | 29 |
| 37 | 37 |
| 26 | 45 |
| 70 | 41 |
| 69 | 37 |
| 4 | 41 |
| 36 | 53 |
| 12 | 41 |
| 51 | 49 |

当前训练起点使用 `track=35`，所以 `checkpoint_span=29`。

进度奖励只奖励“超过历史最大进度”的部分：

```text
progress_reward = 1.0 * max(0, current_progress - best_progress)
```

因此来回穿越同一个 checkpoint 不会反复得到正奖励。

### 起跑过线奖励

从起跑线前的无效 `lap`（例如 `2005`）进入：

```text
lap = 0
cp = 0
```

时奖励：

```text
+2.0
```

每个 episode 只触发一次。如果 reset 点已经是 `lap=0, cp=0`，视为比赛已经开始，不重复奖励。

### 倒退 checkpoint 惩罚

```text
backtrack_penalty =
    -1.0 × max(0, previous_progress - current_progress)
```

例如从 `cp=8` 回到 `cp=4`，progress 减少4，扣 `-4`。如果只是停在较低的 checkpoint 不再继续倒退，不会每一步重复扣。

## 4. 圈数与金币奖励

### 4.1 圈数奖励

```text
lap_reward =
    Σ (5.0 + 0.25 × k)
    for k = best_lap + 1 ... current_lap
```

例如：

```text
lap 0 → 1：+5.25
lap 1 → 2：+5.50
lap 2 → 3：+5.75
```

如果比赛结束时一次性从较低圈数跳到 `lap=3`，代码会逐圈累加中间缺失的圈数奖励。

### 4.2 金币奖励

```text
coin_reward = 0.1 × max(0, coins_t - coins_{t-1})
```

- 金币每增加 1，奖励 `+0.1`。
- 一次增加多个金币，按增量累加。
- 金币减少时奖励为 0，不额外惩罚；碰撞已经由 wall penalty 处理。
- reset 后以加载状态中的金币数作为新 baseline。

## 5. 完赛奖励

当前完赛状态：

```text
race_state = 4   多人比赛结束
race_state = 117 Time Trial 结束
```

检测到完赛时：

- 先计算本次新增圈数奖励；
- 再额外加上 `finish=+25`；
- 返回 `terminated=True`；
- 不把同一状态继续当作普通比赛状态更新。

## 6. 碰撞惩罚

碰撞使用 `hit` 字段：

```text
wall_penalty = -2.0
```

触发条件需要同时满足：

- 上一帧 `hit != 1`；
- 当前帧 `hit == 1`；
- 不再检查速度和 Boost 状态。

当前每次新的碰撞扣 `-2.0`。连续接触如果 `hit` 一直保持为 1 只记录一次；重新松开后再次触发 `0→1` 才视为新的碰撞。

碰撞即时惩罚当前为 `wall_penalty=-2.0`。碰撞事件仍会被检测并记录，连续7次碰撞仍可触发 reference 的 earlyStop。训练日志仍记录：

```text
episode_return
episode_components.wall
```

因此可以同时查看单步 reward 和累计回报，而不会把历史碰撞罚在每一步重复加入。

## 7. 地形惩罚

默认安全地形：

```text
terrainType ∈ {2, 7}
```

其中 `terrainType=7` 常用于跳跃、刹车或漂移动作，因此被视为安全状态。

某些赛道需要按 `courseType` 放宽：

```text
courseType 4, 22, 56 → terrainType 3 也安全
courseType 30, 11     → terrainType 4 也安全
courseType 20         → terrainType 5 也安全
```

如果卡丁车正在 Boost：

```text
boosting == 80 且 speed > 700
```

此时所有地形都视为安全。

非安全地形的惩罚：

```text
terrain_penalty = -0.25 * seconds
```

`seconds` 由遥测 `frame` 差除以 `FPS` 得到，不使用固定的时间取模刷新。

## 8. 逆行惩罚

当：

```text
signed_speed < 0
或者 isGoingBackwards > 15
```

视为方向错误或逆向行驶：

```text
backwards_penalty = -25.0 * seconds
```

倒车时 `speed` 现在按有符号16位整数解码。例如：

```text
65280 → -256
65296 → -240
```

`config.MEMORY_FIELDS["speed"]` 已从 `|u2` 改为 `|i2`，所以日志会直接显示：

```text
-256
-240
```

reward 内部仍保留兼容转换：如果旧数据传入无符号值，会先转换为有符号速度。负的速度会被视为反向。

### 有符号速度验证

本次已重新生成 `state_reader.lua`，其 schema 为 `08a888fb86e5`。验证结果：

```text
00ff -> -256
f0ff -> -16
```

在 `seconds=0.24`、`speed=-256`、`isGoingBackwards=0` 的测试中：

```text
backwards = -6.0000
speed     = -0.0256
low_speed = -0.0010
```

同一速度大小但方向为正常前进时，`speed` 分量为正。因此负速度现在既会触发反向累计罚，也会进入错误方向速度罚，不会被当成一个很大的无符号正速度。

当前配置按论文口径处理方向：

| `isGoingBackwards` | 分类 |
| ---: | --- |
| 0 | 方向正常 |
| 8 | 方向正常 |
| 16 | 方向错误 |
| 24 | 方向错误 |

因此只有 16 和 24 使用二值惩罚：

```text
0  → 0
8  → 0
16 → -25.0 / 秒
24 → -25.0 / 秒
```

不把 `0→8→16→24` 解释为连续的反向程度，也不使用二次加权。

### 方向门控奖励

`start`、`progress`、`lap` 和 `finish` 奖励现在只在 `is_direction_forward=True` 时发放。该条件要求：

```text
isGoingBackwards <= 15
且 signed_speed >= 0
```

这样可以避免车辆横向或逆向穿过起跑线时仍然获得 `start=+2`。如果方向错误，`backtrack`、`backwards` 和速度惩罚仍会正常计算；恢复到正常方向后，才重新允许前进类奖励。

## 9. 时间惩罚

比赛处于有效状态时：

```text
time_penalty = -0.25 * seconds
```

每次更新只对实际经过的比赛时间惩罚，不使用 `time % 50 == 0` 这种采样窗口写法。

### 速度方向奖励

```text
normalized_speed = clamp(abs(signed_speed) / 1200, 0, 2)

forward_speed =
    direction_forward and signed_speed >= 300

speed_reward =
    +1.0 × normalized_speed × seconds  (forward_speed = True)
    0                                  (otherwise)
```

正常方向且 signed speed 至少为 300 时连续奖励前进速度，速度奖励系数为 `1.0`。反向、错误方向和低于300的速度不再额外叠加一次速度罚，反向由 `backwards=-10` 单独处理。

该 `speed` 分量当前已接入 Reference 模式，按每个决策对应的模拟时间计算；之前 Reference 重写期间只计算事件奖励，曾漏掉这一项。

`reverse_left_turn` 和 `reverse_right_turn` 本身需要产生负速度改变车头，因此这两个动作执行时不触发 `backwards` 负速度罚。碰撞、地形和重复方向等其他惩罚仍然生效。

### 低速二次惩罚

```text
speed = abs(signed_speed)
deficit = max(0, 300 - speed) / 300

low_speed_penalty = -0.2 × deficit² × seconds
```

例如：

```text
speed=0    → -0.2 / 秒
speed=150  → -0.05 / 秒
speed≥300  → 0
```

### 无进展 checkpoint 惩罚

在有效比赛状态下，如果连续 20 秒没有在正常方向取得新的 checkpoint 进度，则扣：

```text
no_progress = -10.0
```

这是事件型惩罚，触发后重新开始计时；如果仍然高速绕圈但不推进 checkpoint，会继续周期性触发。普通的低速卡住仍由 `stuck` 处理。

### 重复转向惩罚

如果连续选择同一个转向方向：

```text
左：turn_left 或 drift_left
右：turn_right 或 drift_right
```

第 1 次和第 2 次同方向动作不罚；第 3 次及以后每次扣：

```text
repeat_action_penalty = -100.0
```

该规则给正常过弯保留两次连续转向的宽限，只惩罚真正持续绕一个方向。中间插入加速或倒车会清空连续计数；换到反方向则从第 1 次重新计数。当前训练已禁用 drift，只保留固定 0.5 秒的左右转。

## 10. 卡住和超时

卡住条件：

- `speed < 50`；
- 当前没有新的 progress 奖励。

连续卡住达到：

```text
15 秒
```

触发：

```text
stuck_penalty = -2.0
```

并结束当前 episode，返回 `truncated=True`。

每局最长有效比赛时间：

```text
180 秒
```

达到后同样返回 `truncated=True`。

## 11. 非比赛和异常状态

有效比赛状态：

```text
113：多人比赛进行中
115：Time Trial 进行中
81：玩家最后且其他对手已经完赛，但玩家仍在比赛
```

当状态不属于有效比赛、计时器停止或连续读取到同一帧时，当前 reward 为 0。

如果检测到以下情况，会视为外部 reset 或 episode 中断，返回 `truncated=True`：

- `generation` 改变；
- `frame` 回退；
- `track` 改变；
- `time` 回退。

注意：mGBA 的 `loadStateFile()` 不一定改变 `generation`，所以 environment 在加载起始状态后显式调用 `reward.reset()`，不依赖 generation。

## 12. 当前奖励设计的特点和限制

1. checkpoint 进度是最主要的正奖励来源。
2. 撞墙、坏地形、逆行和时间都会产生负奖励。
3. 反复穿越同一个 checkpoint 不会刷分。
4. 起跑线前 `lap=2005` 不参与 progress 和 lap reward。
5. 当前权重只是初始设计，尚未完成整场比赛级别的调参。
6. 当前训练使用原生 `240×160` 灰度画面作为网络输入，遥测只用于 reward、done 和调试。
7. 当前有效动作空间为 5 个：accelerate 只按 A，固定 `0.8 s`；turn_left/turn_right 分别为 `A+Left`/`A+Right`，reverse_left_turn/reverse_right_turn 分别为 `Down+B+Right`/`Down+B+Left`，四种转向均为 `0.6 s`。独立 reverse、drift_left、drift_right 已禁用。训练行为由 50% 模型概率和 50% 均匀探索概率混合；五个动作都可用时，最终单动作概率范围为 `[0.10, 0.60]`。实际 wall-clock 频率仍以训练日志的 `loop_hz` 为准。

## 13. Reference Lua 原始系数

本地 [script_race.lua](../../Project2/Reference/MarioKartSuperCircuit-GbAdvance/script_race.lua#L71) 和 [script_time_trial.lua](../../Project2/Reference/MarioKartSuperCircuit-GbAdvance/script_time_trial.lua#L71) 使用的是：

```text
wall_c      = -10
terrain_c   = -15
time_c      = -1
backwards_c = -2
```

其中：

- `backwards_c` 只在 `isGoingBackwards > 15` 且游戏 `time % 10 == 0` 时触发；
- `terrain_c` 和 `time_c` 只在 `time % 50 == 0` 时触发；
- 原始 Reference 的 `wall_c=-10` 只在新的 `hit` 事件、且 `boosting=0`、`speed<600` 时触发；本项目当前把该即时项覆盖为 `-2.0`，同时保留碰撞统计和 earlyStop。
- checkpoint 进度奖励不是固定 `+1`，而是：

```text
checkpointValue = floor(8700 / ((lapsize / 4) * 3))
```

Peach Circuit 的 `lapsize=29` 时，`checkpointValue=400`；race 模式下还会乘以 `(1.4 - place/10)`。

因此 Reference 的 checkpoint 奖励通常远大于单次墙/地形/逆向罚项。它的训练成功不能仅归因于罚函数系数，还依赖巨大的进度奖励、低频事件触发和 Gym Retro 的固定帧同步。直接把它的 `-2` 或用连续时间每秒罚移植到 mGBA 控制环，奖励尺度会完全不同。
