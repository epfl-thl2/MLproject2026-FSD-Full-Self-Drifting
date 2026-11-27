# 阶段 A 验收与代码审查说明

本文档记录阶段 A 当前已经达到的目标，以及交给另一个模型进行代码审查时的重点。这里的“审查重点”只说明需要检查哪里，不代表已经完成外部审查。

## 1. 阶段 A 目前达到的目标

阶段 A 的核心目标是：建立一个能从 mGBA 读取游戏状态、加载起跑状态、执行动作、获取画面、计算奖励并返回标准强化学习接口的环境。

目前已经达到：

1. **mGBA 控制链路可用**
   - Python 可以向 mGBA 发送按键。
   - 左转、右转、漂移、倒车等动作组合已与已验证版本对齐。
   - `confirm()` 按默认键位使用 Enter。

2. **Lua ↔ Python 遥测链路可用**
   - 支持 `READ / PING / SAVE / LOAD / SHOT`。
   - 可以读取 `speed / cp / lap / place / race_state / terrainType / hit / isGoingBackwards / time / track` 等字段。
   - 已结合原始 Gym Retro 集成和论文核对主要字段：
     - `lap` 是 0-based。
     - `place` 是 0–7。
     - `cp` 从 0 开始，每个 checkpoint 增加 4。
     - `isGoingBackwards > 15` 表示逆向或方向错误。
     - `terrainType` 必须结合 `courseType` 解释。

3. **公平起跑状态可用**
   - 已解决暂停菜单和倒计时阶段遥测值相似的问题。
   - 通过连续帧的 `time` 是否增长来区分暂停与倒计时。
   - 已保存亮灯前的 prestart state。
   - 截图确认是起跑格/倒计时画面，而不是暂停菜单。

4. **reset 可用**
   - `environment.reset()` 加载 `mgba_start.state`。
   - 返回起跑前的原生 `240×160` 灰度观测，数组形状为 `(160, 240)`。
   - 不再错误地在 reset 内等待 `lap=0`；真正起跑由后续动作完成。

5. **step 可用**
   - 支持 6 个动作组合 × 3 个持续时间，共 18 个离散动作：

```text
accelerate
turn_left
turn_right
reverse
drift_left
drift_right
```

   - 当前持续时间档位为 `1 / 2 / 3`；turn/drift 为 `0.4 / 0.5 / 0.6` 秒，accelerate/reverse 为 `0.65 / 0.8 / 0.95` 秒。
   - 返回标准接口：

```text
observation, reward, terminated, truncated, info
```

   - 动作索引按“动作组合优先、持续时间次之”解码。
   - 用户实测确认增加保持时间后车辆能够明显起步。

6. **画面观测可用**
   - 使用 mGBA 原生 `emu:screenshot()`。
   - 原始画面为 `240×160`。
   - 保留原生 `240×160` 灰度帧，网络数组形状为 `(160, 240)`。
   - GDI 截图保留为辅助方案，但不再作为训练默认路径。

7. **奖励和终止逻辑已接入**
   - progress、lap、coin、finish、wall、terrain、backwards、time、speed、repeat_action、stuck 分量均已实现。
   - 使用 `lap * checkpoint_span + cp` 计算 0-based 进度。
   - 已通过合成遥测测试 reward 计算。

当前还没有完成：

- 整场比赛级别的长时间稳定性测试。
- 多圈 finish、stuck、外部 reset 的系统性验证。
- PNG 截图性能优化。
- DQN 网络、训练循环和评估程序。

因此，阶段 A 可以认为已经完成：环境底层、观测、reset、step 和 reward 均已跑通；阶段 B 的 DQN 训练尚未开始。

## 2. 供另一个模型审查的重点

审查范围主要是：

```text
Project2/ReinforceLearning/src/
```

建议检查以下文件：

- `automatic.py`
- `config.py`
- `observation.py`
- `reward.py`
- `enviroment.py`
- `bridge_test.py`
- `test.py`
- `test2.py`
- `environment_test.py`
- 以及自动生成的 `state_reader.lua`

需要重点审查：

1. `enviroment.py` 的文件名拼写是否符合团队约定。
2. `reset()` 对 `mgba_start.json` 元数据的校验是否完整，能否阻止暂停菜单 state 被误加载。
3. `reset()` 接受 prestart `lap=2005` 是否符合设计。
4. `race_state=4/117` 在暂停和完赛时可能重叠，终止判断是否可靠。
5. 当前 `CONTROL_HZ=2`、`ACTION_SECONDS=0.5` 的控制步长是否与实际 loop 耗时和驾驶响应匹配。
6. `reward.py` 中 `lap=0`、`lap=3` 和 finish reward 是否可能重复计算。
7. `TELEMETRY_VERIFIED=False` 是否应在多圈验证后改为 `True`。
8. `ScreenCapture` 的 GDI 方案是否保留，还是只保留原生 `SHOT` 路径。
9. 正常 `step()` 的 `info["reason"]` 目前大多为 `None`，是否需要增加 `"racing"` 等原因。
10. `state_reader.lua` 由 Python 自动生成，需确认生成模板与实际加载文件的绝对路径、命令协议和错误处理是否一致。
11. `reset/step` 与 reward 的调用顺序是否正确，尤其是加载 state 后是否显式重置 reward、抓帧后是否使用最新遥测。
12. 当前基于 PNG 文件的截图方式是否会造成控制频率、遥测与画面时间对齐或磁盘 I/O 问题。
13. 异常和边界情况是否处理完整，包括：
   - state 文件不存在或损坏；
   - mGBA 暂停；
   - socket 断开；
   - 截图超时；
   - `lap=2005`；
   - 比赛结束状态；
   - 达到 stuck/timeout 后的返回语义。

14. finish 判定现在要求 `lap == TOTAL_LAPS` 且 `race_state` 属于结束状态，需确认不会漏掉正常完赛或重复发放 lap/finish reward。

审查时请优先报告：

1. 会导致训练错误或数据错位的问题；
2. 会导致 reward 重复计算或漏算的问题；
3. 会导致 reset/step 接口不稳定的问题；
4. 与论文或 Gym Retro 字段语义不一致的地方；
5. 可以延后处理的性能问题和代码风格问题。
