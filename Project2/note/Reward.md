# Mario Kart 强化学习奖励规则

本文档对应当前代码：

- `ReinforceLearning/src/config.py`
- `ReinforceLearning/src/reward.py`
- `ReinforceLearning/src/observation.py`
- `ReinforceLearning/src/enviroment.py`

当前 telemetry 已做过人工校准，但 `TELEMETRY_VERIFIED` 仍保持 `False`，因此 reward 中的 `info["provisional"]` 目前仍表示“奖励尚未完成整场比赛级别的最终验证”。

## 1. 总奖励公式

每一步的奖励是各分量之和：

```text
reward =
    progress_reward
  + lap_reward
  + finish_reward
  + wall_penalty
  + terrain_penalty
  + backwards_penalty
  + time_penalty
  + stuck_penalty
```

没有触发的分量值为 0。

## 2. 当前权重

| 分量 | 权重 | 触发方式 |
| --- | ---: | --- |
| `progress` | `+1.0` | 每达到一个新的最大 checkpoint 进度 |
| `lap` | `+5.0` | 每完成一圈，按新圈数增量计算 |
| `finish` | `+25.0` | 比赛或 Time Trial 完成一次 |
| `wall` | `-1.0` | 检测到一次新的碰撞 |
| `terrain` | `-0.25 / 秒` | 在非安全地形上行驶 |
| `backwards` | `-0.5 / 秒` | 逆行或车头方向错误 |
| `time` | `-0.05 / 秒` | 比赛进行中的时间惩罚 |
| `stuck` | `-2.0` | 连续卡住达到阈值，只触发一次 |

权重定义在 `config.REWARD_WEIGHTS`。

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

## 4. 圈数奖励

```text
lap_reward = 5.0 * max(0, current_lap - best_lap)
```

例如：

```text
lap 0 → 1：+5
lap 1 → 2：+5
lap 2 → 3：+5
```

如果比赛结束时一次性从较低圈数跳到 `lap=3`，代码会补发中间增加的圈数奖励。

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
wall_penalty = -1.0
```

触发条件需要同时满足：

- 上一帧 `hit != 1`；
- 当前帧 `hit == 1`；
- `boosting == 0`；
- `speed < 600`。

其中 `speed < 600` 用来避免把高速 Boost 状态误判为撞墙。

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
isGoingBackwards > 15
```

视为方向错误或逆向行驶：

```text
backwards_penalty = -0.5 * seconds
```

已观察到方向正常时通常为 0 或 8，方向错误时为 16 或 24。

## 9. 时间惩罚

比赛处于有效状态时：

```text
time_penalty = -0.05 * seconds
```

每次更新只对实际经过的比赛时间惩罚，不使用 `time % 50 == 0` 这种采样窗口写法。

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
6. 当前训练使用 `100×100` 灰度画面作为网络输入，遥测只用于 reward、done 和调试。
7. 当前动作保持时间初始为 `0.2–0.25 秒`；这是为了补偿 PNG 截图和通信开销。后续优化截图后应重新评估这个时间。
