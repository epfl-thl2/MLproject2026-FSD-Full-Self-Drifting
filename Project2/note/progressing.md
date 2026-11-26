# 24-11-26
1. 原子操作完成测试

# 25-11-26

## 今日编写的代码

1. 修正 `ReinforceLearning/src/automatic.py` 的赛车动作：
   - 左转、右转恢复为“加速 + 方向键”。
   - 左漂移、右漂移恢复为“加速 + R + 方向键”。
   - 倒车恢复为“下 + 刹车”。
   - 跳、道具、喇叭、暂停恢复为按指定时长按住。
   - `confirm()` 按默认键位保留 Enter（GBA Start）。
   - 新增公开的 `focus_mgba()`，供加载状态前将模拟器切回前台。

2. 更新 `ReinforceLearning/src/test2.py`：
   - 终端输出同步写入 `ReinforceLearning/log/telemetry_时间戳.log`。
   - 每次启动新建独立日志文件，并打印本次日志路径。
   - 人工遥测校准的默认读取间隔改为 2 秒，即 0.5 Hz。

3. 更新 `ReinforceLearning/src/config.py`：
   - 增加日志目录、checkpoint 目录和 mGBA 起始状态路径。
   - 增加画面观测参数：`FRAME_SIZE = (100, 100)`、`FRAME_SKIP = 4`。
   - 增加 mGBA 游戏窗口标题匹配条件。

4. 扩展 `ReinforceLearning/src/state_reader.lua` 和 `observation.py` 的通信协议：
   - `READ`：读取完整遥测快照。
   - `PING`：检查 Lua 桥是否仍能处理命令。
   - `SAVE`：将当前 mGBA 状态保存到 `checkpoints/mgba_start.state`。
   - `LOAD`：重新加载该状态，用于后续快速 reset。
   - 增加 `MKSC_ACK` 和 `MKSC_ERR` 响应格式。
   - `ObservationReader` 新增 `ping()`、`save_state()`、`load_state()`。

5. 在 `observation.py` 中增加画面采集与预处理：
   - `ScreenCapture`：通过 Windows GDI 截取 mGBA 客户区，优先尝试 `PrintWindow`，失败时回退到屏幕 DC。
   - 自动裁掉黑边并保持 GBA 的 3:2 画面比例。
   - `rgb_to_gray()`、`resize_nearest()`、`max_frames()`。
   - `save_bmp()`：不依赖 OpenCV/Pillow，直接保存 BMP 供人工检查。

6. 新增 `ReinforceLearning/src/bridge_test.py`：
   - 用于验证 PING、遥测读取、状态保存、画面抓取和状态加载。
   - 默认抓图到 `ReinforceLearning/log/capture_test.bmp`。

## 今日进行的测试

1. 完成 `automatic.py` 动作组合修正；`test.py` 的自动按键复核尚未重新执行。

2. 使用 `test2.py` 多轮记录遥测并对照游戏画面：
   - 观察日志记录到加速、左右转、漂移输入、撞墙/障碍物、草地和多人比赛碰撞。
   - 0.5 Hz 采样下能够从 `keys` 位掩码识别 A、A+左、A+右、A+R、A+R+左。
   - 通过 `speed`、`cp`、`lap`、`hit`、`terrainType`、`place`、`race_state` 等字段验证状态变化。

3. 查阅原始 Gym Retro 集成、作者论文和游戏数据类型说明，确认字段含义：
   - `place` 为 0–7，0 表示第一名，7 表示第八名/最后一名。
   - `cp` 从 0 开始，每个 checkpoint 增加 4，最大值随赛道变化。
   - `isGoingBackwards` 为 16 或 24 时表示方向错误，0 或 8 表示正常。
   - `race_state`：113 为多人比赛、115 为 Time Trial、117 为 Time Trial 结束、4 为多人比赛结束或非比赛状态、81 为玩家最后且其他对手均已完赛。
   - `terrainType` 必须结合 `courseType` 判断；7 表示跳跃、刹车或漂移动作，不是普通地面。

4. 完成以下自动检查：
   - `py_compile` 编译 `observation.py`、`config.py`、`automatic.py`、`test2.py`、`enviroment.py`、`reward.py`。
   - `python test2.py --prepare-only` 可正常重新生成 `state_reader.lua`。
   - 使用模拟 TCP 对端测试 `PING / SAVE / LOAD / READ`，请求编号、ACK 和错误响应解析正常。
   - 使用合成图像测试灰度转换、100×100 缩放、两帧 max 和 BMP 写图。
   - `ScreenCapture` 能枚举 mGBA 窗口并走通截图代码路径；当前自动测试环境是非交互桌面，抓到的是空白画面，真实游戏画面仍需在用户桌面验证。

## 今日完成的内容

1. 人工遥测观测链路已经验证可用，现有 RAM 字段足以支持 reward、done 和调试。
2. mGBA ↔ Python 通信从“只读遥测”扩展为“遥测 + 状态保存/加载”。
3. 已具备 100×100 灰度画面采集和预处理的代码基础。
4. 确认后续 DQN 采用画面输入，遥测只用于 reward、done 和日志。

## 尚未完成

1. 尚未在真实交互桌面完成 `bridge_test.py` 的 SAVE、LOAD 和 BMP 画面验证。
2. 尚未实际生成有效的 `checkpoints/mgba_start.state`。
3. 尚未把画面观测、reward 和 done 接进 `environment.step`。
4. 尚未开始编写 DQN 的 `agent.py`、`train.py` 和 `evaluate.py`。

## 下一步

1. 在 mGBA 中把卡丁车放在训练起点，运行 `bridge_test.py`。
2. 检查 `capture_test.bmp` 是否为真实游戏画面，确认 state 保存和加载成功。
3. preflight 通过后，修改 `enviroment.py`，实现完整的 `reset/step` 接口。

# 26-11-26

## mGBA 状态和画面 preflight

1. 实际运行 `bridge_test.py`，验证 mGBA ↔ Python 命令链路：
   - `PING` 成功。
   - `SAVE` 成功，生成 `checkpoints/mgba_start.state`。
   - `LOAD` 成功，加载后 `frame` 和 `time` 都从保存点继续变化。
   - `generation` 始终为 0，因为 `loadStateFile()` 不触发 reset callback；后续 reset 必须显式调用 `reward.reset()`，不能依赖 generation。

2. 第一次保存时车还没有越过起跑线：
   - HUD 显示 `Lap 1/3`，但内存 `lap=2005`。
   - 说明 `lap` 在越过起跑线前尚未初始化。
   - 这个 state 不能作为训练起点。

3. 越过起跑线后重新保存：
   - `lap=0`、`cp=0`、`race_state=113`、`place=7`。
   - state 大小为 `78322` 字节，SAVE/LOAD 均正常。
   - 这证明 `lap=0` 才表示第一圈正在进行。

4. 确认 Windows GDI 截取 mGBA 客户区时只得到左上角局部画面。
   - 改用 mGBA 原生 `emu:screenshot()`，截图尺寸为 `240×160`。
   - 原生画面再缩放到 `100×100`，完整 HUD、赛道和小地图都能保留。

## 本轮新增和修改的代码

1. `state_reader.lua` / `observation.py`：
   - 新增 `SHOT` 命令，调用 `emu:screenshot()`。
   - `ObservationReader` 新增 `read_screenshot()`、`capture_rgb()`、`capture_gray()`。
   - 保留 GDI `ScreenCapture` 作为后续可能的快速截图方案，但训练默认使用原生截图保证正确性。
   - 设置截图临时路径 `ReinforceLearning/tmp/mgba_frame.png`。

2. `bridge_test.py`：
   - 新增有效的 active 起跑状态检查：`lap=0, cp=0, race_state=113/115`。
   - 新增 `--prestart` 模式，用于倒计时亮灯前保存公平起跑状态。
   - prestart 判定使用 `race_state=117, speed<100, time<500`。
   - 保存前可等待最多 `--wait-start` 秒；不满足条件时默认拒绝覆盖 state。

3. `config.py`：
   - `ACTION_FRAMES` 从 12 改为 4，动作决策频率约 15 Hz。
   - `MODE` 改为 `Race`。
   - `FINISH_RACE_STATES=(117,4)`，`ABORT_RACE_STATES=()`。
   - 注释明确 `lap` 和 `place` 都是 0-based。
   - 注释明确 `terrainType=7` 可能表示跳跃、刹车或漂移。

4. `observation.py`：
   - `race_progress()` 改为 `lap * checkpoint_span + cp`。
   - 支持 `lap=0/1/2/3`，不再错误地要求 `lap>=1`。

5. `reward.py`：
   - `best_lap` 初始值改为 0。
   - `lap_reward()` 支持 0-based 圈数。
   - 完赛时会计入最后一次过线的 lap reward，再叠加 finish reward。

6. `enviroment.py`：
   - 新增 `connect()`：启动监听、生成 Lua 脚本并等待 mGBA 连接。
   - `reset()` 改为加载 `mgba_start.state`，等待有效比赛状态，抓取两帧并返回 `100×100` 灰度观测。
   - `step(action_index)` 执行 4 帧动作，读取遥测，计算 reward/done，抓取画面，并返回：

```text
observation, reward, terminated, truncated, info
```

   - `info` 中包含完整遥测、动作名和 reward components。
   - 原暂停菜单 TRY AGAIN 逻辑保留为 `reset_via_menu()`。
   - 新增 `close()`。

7. `test.py`：
   - 自动菜单测试改用 `reset_via_menu()`。
   - 手动动作测试改用 `hold()`，避免误调用新的训练 `step()`。

8. 新增 `environment_test.py`：
   - 用于真实测试 `reset()`、`step()`、reward、画面观测和 done。
   - 默认执行 5 次加速动作。

## 本轮测试结果

1. Python 静态检查：
   - `config.py`、`observation.py`、`reward.py`、`enviroment.py`、`test.py`、`environment_test.py`、`bridge_test.py` 全部通过 `py_compile`。

2. 使用模拟 reader 测试 `reset/step`：
   - reset 返回 `(100,100)` 观测。
   - step 返回 `(100,100)` 观测、reward 和完整 info。
   - 动作持续时间约为 `4 / 59.7275 = 0.067 s`。

3. 使用合成遥测测试 reward：
   - lap 0 → cp 4：progress reward 为 4，时间惩罚约 -0.05，总 reward 约 3.95。
   - 进入下一圈：progress +25、lap +5，总 reward 约 29.95。
   - 完赛：lap reward + finish reward，总 reward 为 35.0。

4. 实际运行 `environment_test.py --steps 5 --action 1`：
   - `Initial observation` 为 `(100,100)`，像素范围 0–255。
   - 5 步均成功返回新观测和 reward。
   - `speed` 从 363 上升到 405。
   - 5 步 reward 约为 -0.055 到 -0.023，`done/trunc=False`。
   - reward 为负的原因是这一段还没有通过 checkpoint，主要只有时间惩罚。

## 当前已知问题

1. 当前 `mgba_start.state` 是第一圈已经跑了约 31 秒、`place=7`（第八名）的状态。
   - 可以复现，但不适合作为公平训练起点。
   - 需要改用 `--prestart` 在倒计时亮灯前重新保存。

2. prestart state 每次 reset 都会等待倒计时结束，训练速度会比 active state 慢。
   - 这是公平起跑和训练效率之间的取舍。
   - 后续可以同时保留 active 与 prestart 两份 state，按实验需要选择。

3. 新的 `prestart` 模式尚未完成真实保存验证。

4. 当前 DQN 还没有开始实现。

## GitHub 仓库同步

1. 已将 `Project2` 中除 ROM、模拟器、`.sav`、`Windows.zip`、缓存、日志、调试截图、checkpoint 和参考 save data 外的 29 个文件上传到课程仓库的 `Project2/` 目录。
2. 对应提交为 `2018a4c Add Mario Kart mGBA RL development files`。
3. 26 日新增的 `enviroment.py`、`reward.py`、`bridge_test.py`、`environment_test.py` 等改动目前还没有再次提交和推送。

## 下一步

1. 运行 `bridge_test.py --prestart`，在亮灯前保存新的公平起跑 state。
2. 重新运行 `environment_test.py`，确认 prestart state 能经过倒计时并进入有效比赛。
3. prestart 验证通过后，更新 GitHub 仓库。
4. 开始实现 `agent.py`、`train.py` 和 `evaluate.py`，先训练单赛道基线 DQN。

## 阶段 A 收尾总结

### prestart 判定调试

1. 第一次使用 GDI 抓图时只得到游戏左上角局部，已改为 mGBA 原生 `emu:screenshot()`，现在稳定得到完整 `240×160` 画面。

2. 前几次 prestart 保存误把暂停菜单存进去，原因是暂停菜单和倒计时阶段的部分遥测值非常相似：
   - 暂停和倒计时都可能出现 `speed=0`；
   - `lap` 在越过起跑线前都可能是 `2005`；
   - `race_state` 可能为 113 或 117；
   - 暂停时 `terrainType` 可能已经是 2；
   - 因此只看单帧遥测无法可靠区分。

3. 最终采用连续帧判断：
   - 暂停菜单的 `time` 保持不变；
   - 选择 `TRY AGAIN` 后 `time` 开始增长；
   - prestart 判定要求 `speed<100`、`0<time<500`、`lap=0/未初始化`，且当前 `time > previous.time`。

4. `bridge_test.py` 现在会把整个等待过程写入 `ReinforceLearning/log/bridge_*.log`，包括：
   - Pause/menu baseline；
   - 每次 Waiting 样本；
   - Before；
   - SAVE、SHOT、LOAD；
   - After。

5. 成功保存的公平起跑 state：

```text
frame=20570
speed=0
cp=0
lap=2005
place=7
race_state=113
terrainType=2
time=5
track=35
```

对应的 `capture_test.bmp` 显示的是起跑格和倒计时画面，HUD 为 `Lap 1/3`、`Time 0'00"16`，不是暂停菜单。

6. 当前 `mgba_start.state` 大小约为 `78965` 字节，是新的 prestart state。

### environment reset/step 修正

1. 最初 `reset()` 会等待 `lap=0`，但 prestart state 的 `lap=2005`，并且 reset 不会主动踩油门，所以车永远停在起跑线后，最终超时。

2. 现在 `reset()` 的行为改为：
   - 加载 `mgba_start.state`；
   - 读取 prestart 遥测；
   - 返回起跑前/倒计时画面观测；
   - 不要求在 reset 内完成起步；
   - 真正起步由后续 `step()` 执行。

3. `step()` 现在使用可配置的 `action_seconds`：
   - 默认 `config.ACTION_SECONDS=0.2`；
   - 可通过 `MarioKartEnvironment(action_seconds=...)` 设置；
   - `environment_test.py` 支持 `--hold-seconds`。

4. 5 步短测试曾出现：

```text
time=36 → 121
speed=4 → 20
lap=2005
```

这并不是环境失败，而是倒计时尚未结束。增加动作保持时间后，用户实测确认车辆能够明显起步。

5. 当前 `environment_test.py` 已验证：

```text
observation shape=(100,100)
reward 可返回
terminated / truncated 可返回
speed / lap / cp / time 可读取
```

### 当前阶段 A 结论

阶段 A 的底层链路已经基本完成：

1. mGBA ↔ Python 的连接、遥测读取和命令响应可用；
2. state 保存/加载可用；
3. 原生画面截图和 `100×100` 灰度观测可用；
4. prestart 公平起跑状态可用；
5. `reset` 能回到起跑前状态；
6. `step` 能执行动作并返回 `observation/reward/terminated/truncated/info`；
7. reward 的 progress、lap、finish、wall、terrain、backwards、time、stuck 分量已经接入；
8. 动作保持时间已可按测试需要调整。

阶段 A 仍未完成的内容：

1. 还没有完成整场比赛级别的长时间稳定性测试；
2. 还没有完成多圈 finish、stuck、外部 reset 和异常状态的系统性测试；
3. 当前截图使用 PNG 文件，通信和 I/O 开销较大，控制频率仍受限制；
4. DQN、训练循环和评估程序尚未开始。

### 代码审查提示

后续外部模型审查 `ReinforceLearning/src` 时，建议重点检查：

1. `enviroment.py` 的文件名拼写和 `_wait_for_active()` 遗留方法；
2. `reset()` 接受 prestart `lap=2005` 的边界是否为预期；
3. `race_state=4/117` 在暂停和完赛时可能重叠；
4. `ACTION_SECONDS=0.2` 与论文目标 4 帧 `≈0.067s` 的权衡；
5. `reward.py` 的 lap=3 完赛、lap=0 起始和 finish reward 是否重复；
6. `ScreenCapture` GDI 已不是训练默认路径，是否需要保留；
7. `TELEMETRY_VERIFIED=False` 是否应在本轮多圈测试后改为 True；
8. `info["reason"]` 在正常 step 中通常为 None，是否需要增加 `"racing"` 原因。

### 新增文档

已新增 `note/Reward.md`，记录当前奖励函数的总公式、权重、checkpoint、lap、finish、碰撞、地形、逆行、时间、卡住、超时和已知限制。

### 下一阶段

阶段 A 完成后进入阶段 B：

1. 实现 `agent.py` 的 DQN 网络、经验回放和目标网络；
2. 实现 `train.py` 的 episode 循环、epsilon 探索、日志和 checkpoint；
3. 实现 `evaluate.py` 的独立评估；
4. 先训练 Peach Circuit 单赛道；
5. 训练输入使用 100×100 灰度画面，遥测只用于 reward、done 和调试。

### 阶段 A 审查修复

本轮进一步检查了 `ReinforceLearning/src`，完成以下修复：

1. `reward.py` 的 finished 判定增加 `lap == TOTAL_LAPS` 条件，避免暂停菜单的 `race_state=117` 被误判为完赛。
2. `bridge_test.py` 在保存 prestart/active state 时同时写入 `mgba_start.json` 元数据。
3. `enviroment.py` 在加载 state 后检查元数据中的 `track/lap/cp/place/race_state`，状态不匹配时拒绝 reset。
4. 删除已经不再使用且会错误等待 `lap=0` 的 `_wait_for_active()` 和相关常量。
5. 修正 `config.py` 顶部仍写着 Time Trial 的旧说明。
6. `test2.py` 的简洁日志行增加 `courseType` 和零基 `place`，便于后续校准。
7. 检查时发现 `test2.py` 格式修改引入缩进错误，已修复。
8. `automatic.py`、`bridge_test.py`、`config.py`、`enviroment.py`、`environment_test.py`、`observation.py`、`reward.py`、`test.py`、`test2.py` 全部重新通过 `py_compile`。
9. 使用合成遥测验证：
   - `lap=2005, race_state=117` 不会再触发 finish；
   - `lap=3, race_state=4` 会正常返回 terminated；
   - 元数据匹配时 reset 成功，元数据不匹配时抛出错误。
10. `start_time_trial()` 未实现时改为明确抛出 `NotImplementedError`，避免调用后静默无动作。

当前 `checkpoints/mgba_start.json` 已根据成功保存的 prestart 数据创建，记录：

```text
kind=prestart
track=35
lap=2005
cp=0
place=7
race_state=113
terrainType=2
time=5
```

### 阶段 A smoke test 完成

1. 使用参数：

```text
python environment_test.py --steps 60 --action 1 --hold-seconds 0.25
```

2. 测试结果：
   - 成功加载 prestart state；
   - state 元数据校验通过；
   - 倒计时正常结束；
   - 车辆能够向前起步并持续行驶；
   - observation、telemetry、reward 和 done 接口均保持正常；
   - 用户确认本轮 smoke test 没有发现问题。

3. 阶段 A 至此完成，当前环境可以作为 DQN 训练的基础接口。

4. 下一阶段为阶段 B：
   - 实现 `agent.py` 的 DQN；
   - 实现 `train.py`；
   - 实现 `evaluate.py`；
   - 首先在 Peach Circuit 单赛道训练基线模型。
