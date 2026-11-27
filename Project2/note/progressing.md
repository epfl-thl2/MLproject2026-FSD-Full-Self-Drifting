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

### 奖励函数讨论与已实施修改

1. 圈数奖励改为逐圈递增：

```text
lap 0 → 1：+5.25
lap 1 → 2：+5.50
lap 2 → 3：+5.75
```

实现中使用 `Σ(5.0 + 0.25 × k)`，支持比赛结束时一次跨越多圈时逐圈补发。

2. 新增金币奖励：

```text
coin_reward = 0.1 × max(0, coins_t - coins_{t-1})
```

金币减少时不额外处罚，避免和碰撞惩罚重复；reset 后重新建立金币 baseline。

3. `backwards` 暂不修改。当前只确认：
   - `isGoingBackwards` 的观测值为 0、8、16、24；
   - 十六进制为 `0x00/0x08/0x10/0x18`，更像两个布尔位而不是连续角度；
   - 论文只说明 16/24 表示方向错误，0/8 表示正常；
   - `0x10` 位对应方向错误，`0x08` 位在两组中都出现但语义未知；
   - 尚未证明 24 比 16 “更反向”，因此需要先确认这两个值是否只是分类代码。

4. `Reward.md`、`Presentation.md` 和 reward 测试已同步更新。

### backwards 高频日志分析

1. 使用 `backwards_test.py --seconds 120` 记录，实际获得 342 个样本，约 39.9 秒。
2. 用户前半段进行了左转 360° 和右转 360°。
3. `isGoingBackwards` 连续区段：
   - 0：约 0–13.0 秒；
   - 16：约 13.1–14.6 秒，左转并进入草地；
   - 8：约 14.7–18.1 秒，回到道路并继续行驶；
   - 24：约 18.2–19.8 秒，右转加速并进入草地；
   - 8/24 在右转大圈中交替；
   - 8：约 22.8–35.1 秒；
   - 24：约 35.3–39.9 秒，无按键并停在草地。
4. 截图结果：
   - `back=0` 没有 `REVERSE` 警告；
   - `back=8`、`16`、`24` 都可能显示 `REVERSE` 或 Lakitu 警告。
5. 结论：
   - 论文中“8 正常、16/24 错误”的分类不足以解释本次截图；
   - 0x00/0x08/0x10/0x18 更像两个布尔位而不是连续角度；
   - 初步假设 `0x10` 是逆向标志，`0x08` 可能与 Lakitu/警告显示有关，但尚未确认。
6. `backwards_test.py` 已增加 `place`、`lakituOnScreen`、`coins` 和 `hit` 字段，下一次记录可以验证该假设。
7. 项目决定当前仍按论文口径处理 reward：
   - 0/8 视为方向正常；
   - 16/24 视为方向错误；
   - 16/24 都使用 `-0.5 / 秒`，不做连续二次惩罚；
   - 截图中的异常提示保留为后续研究，不改变当前奖励。

### 奖励规则最终确认

本轮奖励函数最终采用：

1. 圈数奖励逐圈递增：

```text
lap 0 → 1：+5.25
lap 1 → 2：+5.50
lap 2 → 3：+5.75
```

2. 金币奖励：

```text
coin_reward = 0.1 × max(0, coins_t - coins_{t-1})
```

3. `backwards` 按原始论文处理：

```text
0/8   → 方向正常，0
16/24 → 方向错误，-0.5 / 秒
```

16 和 24 使用相同惩罚，不将 0→8→16→24 解释为连续反向程度，也不使用二次加权。

4. 已通过测试：

```text
back=0  → 0.0
back=8  → 0.0
back=16 → -0.5
back=24 → -0.5
lap 逐圈奖励分别为 5.25 / 5.50 / 5.75
金币增加 1 奖励 +0.1
```

5. 高频截图里 `back=8` 偶尔出现 `REVERSE`/Lakitu 提示的现象仍保留在 `progressing.md` 和 `backwards_test.py` 中，作为后续字段研究资料，但不改变当前奖励规则。

### Phase B：DQN 代码骨架

1. 新增 `agent.py`：
   - `QNetwork`：输入单通道原生 `240×160` 灰度图，数组形状为 `(160,240)`；
   - 三层卷积 + 全连接 Q 头；
   - `ReplayBuffer`：以 uint8 存储状态和下一状态；
   - `DQNAgent`：epsilon-greedy、目标网络、Huber loss、梯度裁剪、Adam 和 checkpoint；
   - `load_policy()`：供评估加载 greedy policy。

2. 新增 `train.py`：
   - 连接 mGBA 环境；
   - 每个 episode 使用 prestart state reset；
   - 记录 step/episode JSONL 日志；
   - 保存 `dqn_latest.pt` 和 `dqn_best.pt`；
   - 支持 resume、设备、buffer、batch、学习率、动作保持时间和 timesteps 配置。

3. 新增 `evaluate.py`：
   - 加载 checkpoint；
   - 使用 greedy action；
   - 输出 episode reward、步数、lap、cp、place；
   - 输出 evaluation JSONL 日志。

4. 配置更新：
   - `TRAINING["features_dim"]=512`；
   - `CONTROL_HZ=2`，`ACTION_SECONDS=0.5`，约等于 30 个60fps帧；`TRAINING["action_seconds"]` 使用同一值；
   - buffer 默认 `10000`，控制双份原生 240×160 状态的内存占用；
   - checkpoint 和 log 间隔进入配置。

5. 已完成测试：
   - CNN 前向输出形状正确；
   - ReplayBuffer 采样和 DQN 更新可执行；
   - CPU 和 CUDA 前向/训练均可运行；
   - checkpoint 保存/加载和 `load_policy()` 可运行；
   - 使用 FakeEnv 测试了 `train.py` 的 step/episode 循环、日志和 best/latest checkpoint；
   - 使用 FakeEnv 测试了 `evaluate.py` 的 greedy evaluation。

6. 当前尚未进行真实 mGBA 长时间训练；下一步先做短训练 smoke test。

### 训练配置和临时文件清理

1. 观测输入改为原生 `240×160`，网络数组形状为 `(160,240)`。
2. ReplayBuffer 暂时降为 `10000`，控制双份原生状态的内存占用。
3. 控制策略采用保守的 2 Hz：

```text
CONTROL_HZ = 2
ACTION_SECONDS = 0.5
ACTION_FRAMES = 30
```

4. `train.py` 和 `evaluate.py` 默认在结束后清理 `ReinforceLearning/tmp/mgba_frame*.png`。
5. 需要保留调试图像时可加 `--keep-temp-images`。

### 动作持续时间离散化与 speed reward

1. 控制频率改为 4 Hz：

```text
CONTROL_HZ = 4
CONTROL_SECONDS = 0.25
```

2. DQN 最终动作空间为 18 个离散动作，已移除 coast 和 brake：

```text
6 个动作组合 × 基础档位 (0.2, 0.4, 0.5) 秒
加速/倒车实际时长 = 基础档位 × 1.2
```

动作组合：

```text
accelerate
turn_left
turn_right
reverse
drift_left
drift_right
```

索引顺序为“动作组合优先、持续时间次之”。例如：

```text
0 accelerate/0.24
1 accelerate/0.48
2 accelerate/0.6
3 turn_left/0.2
4 turn_left/0.4
5 turn_left/0.5
```

3. 探索比例从 0.3 提高到 0.8，避免短训练中过早变成 greedy。

4. reward 新增方向速度项：

```text
normalized_speed = clamp(speed / 1200, 0, 2)
direction = +1 for isGoingBackwards 0/8
            -1 for isGoingBackwards 16/24
speed_reward = 0.1 × direction × normalized_speed × seconds
```

5. 网络和输入：

   - 输入原生 `240×160` 灰度帧；
   - 三层卷积后接 Flatten、Linear 512、Linear 18；
   - 无池化、无 Dropout；
   - 输出 18 个 Q-value。

6. 旧 8/24 动作 checkpoint 都不能继续用于新的 18 动作环境；评估脚本已增加动作数量、持续时间、倍率和动作组合检查。

7. 已通过测试：
   - 18 个动作索引解码正确；
   - speed reward 正常方向为正、错误方向为负；
   - 原生 240×160 输入的网络前向和 GPU DQN 更新可用；
   - 训练/评估脚本通过编译。

### 奖励、evaluate 和初始 state 更新

1. 当前错误方向惩罚：

```text
backwards      -0.5 → -2.5 / 秒
wrong speed    -0.1 → -0.5 × normalized_speed / 秒
normal speed    保留 +0.1 × normalized_speed / 秒
```

2. `evaluate.py` 已更新：
   - 校验 checkpoint 的 action count 是否等于当前18；
   - 每一步写入 action_index、action、duration、reward、telemetry 和 loop_hz；
   - 每局统计 action distribution 和 max cp；
   - 默认评估后清理中间 PNG。

3. Reference 的 Gym Retro state 路线尝试后会导致崩溃，不采用：
   - 文件本身是 gzip 压缩状态；
   - 解压后头部看起来类似 mGBA state，但实际加载不可靠；
   - 不再使用 Reference 初始状态。

4. 最终不迁移到 Time Trial，继续使用现有 Race prestart state。

5. 新增重复动作惩罚：
   - 连续选择同一方向的转向或漂移动作时扣 `-0.2 / step`；
   - `turn_left → drift_left` 或 `turn_right → drift_right` 也会触发；
   - 连续加速不扣；
   - 动作持续时间变化不会绕过该惩罚。

6. 训练日志新增 `episode_return` 和累计 `episode_components`。碰撞仍然只在事件发生时扣一次 `-10`，但累计日志会持续显示碰撞总损失，避免把单步 reward 回到接近0误认为整体变好。

7. 旧的 8 动作 checkpoint 已移动到：

```text
checkpoints/legacy_8action/
```

保留用于回滚或对比，但新训练不会读取它们；下一次训练会生成 18 动作的新 `dqn_latest.pt` 和 `dqn_best.pt`。

8. 已删除生成的 `reference_peach_circuit.state`，Reference 初始状态路线不再使用。

9. 最终决定继续使用现有的 mGBA prestart state：

```text
checkpoints/mgba_start.state
checkpoints/mgba_start.json
```

该 state 对应 track 35 的 Race prestart 状态，暂不迁移到 Time Trial，也不使用 Reference state。

### Checkpoint 和续训语义

1. 旧模型是 8/24 动作输出，新模型是 18 个动作输出，彼此不能直接续训。
2. 旧 `dqn_latest.pt` 和 `dqn_best.pt` 已移动到：

```text
checkpoints/legacy_8action/
```

3. 新训练会从零初始化18动作网络，并生成新的 `dqn_latest.pt` 和 `dqn_best.pt`。
4. 续训使用 `--resume <checkpoint>`；`--timesteps` 表示累计总训练步数，不是本次新增步数。
5. checkpoint 保存网络、目标网络、优化器、steps_done 和 best reward；ReplayBuffer 不保存，续训后先用新样本重新填充。

6. 由于持续时间档位再次修改，旧 24 动作模型也已移动到：

```text
checkpoints/legacy_24action_old_durations/
```

当前不再使用 `0.2 / 0.4 / 0.6` 这组旧档位。

9. 随后又加入加速/倒车 `1.2` 倍时长缩放，因此 `0.2/0.4/0.6` 档位模型也已移动到：

```text
checkpoints/legacy_24action_02_04_06/
```

当前有效动作时长：

```text
其他动作：0.2 / 0.4 / 0.5 秒
加速/倒车：0.24 / 0.48 / 0.6 秒
```

10. 删除 coast 和 brake 后，动作空间从24降为18；删除前的24动作模型已归档到：

```text
checkpoints/legacy_24action_before_removing_coast_brake/
```

11. Epsilon 调度区分首次训练和续训：

```text
首次训练：1.0 → 0.2
续训：   0.6 → 0.2
exploration_fraction = 0.8
```

续训时 epsilon 周期从0.6重新开始，按本次剩余步数衰减，最低保持0.2。

12. DQN 终止语义修正：
   - 真正终止（finish/abort）：`done=True`，TD target 不 bootstrap；
   - 时间限制或 stuck 导致的 truncation：episode 会 reset，但 transition 的 `done=False`，TD target 继续使用 `next_state` 的折扣未来回报。

例如 checkpoint 记录为 `steps_done=1000`，下一轮续训到2000步：

```text
remaining = 2000 - 1000 = 1000
epsilon horizon = floor(0.8 × 1000) = 800
epsilon start = 0.6
epsilon final = 0.2
```

续训命令不需要额外传 epsilon 参数，默认即上述规则。

### Checkpoint 保存损坏与恢复

1. 一次训练中断导致 `dqn_latest.pt` 损坏，`torch.load` 报：

```text
PytorchStreamReader failed locating file data/7: file not found
```

2. 检查发现 `dqn_best.pt` 仍可加载，且 steps_done=2331、18动作、持续时间和 reward metadata 都兼容。
3. 损坏文件已保留到 `checkpoints/corrupt/dqn_latest_corrupt_20261126_221101.pt`。
4. 已从有效 `dqn_best.pt` 恢复新的 `dqn_latest.pt`，可以继续训练。
5. `DQNAgent.save()` 已改为原子保存：
   - 先写 `.pt.tmp`；
   - 成功后用 `os.replace` 替换正式文件；
   - 以后训练中断不会直接破坏旧的 latest checkpoint。

### 奖励权重最终放大

本轮再次提高错误行为和碰撞惩罚：

```text
backwards       -1.25 → -2.5 / 秒
wrong speed     -0.25 → -0.5 × normalized_speed / 秒
correct speed    保持 +0.1 × normalized_speed / 秒
wall            -1.0 → -10.0 / collision
```

因此当前：

- 错误方向速度惩罚是正确方向速度奖励的5倍；
- 碰撞惩罚比初始版本高10倍；
- 重复转向惩罚当前为 `-0.2 / repeat step`，只针对连续同方向转向/漂移。

### 任意速度碰撞和反向

1. 碰撞检测改为只检测 `hit` 的上升沿：

```text
previous.hit != 1 and current.hit == 1
```

不再检查 `speed` 或 `boosting`，因此任何速度、任何 Boost 状态下的新碰撞都会扣 `-10`。

2. 训练和评估 step 日志新增：

```text
hit
boosting
```

便于核查碰撞事件是否被正确采样。

3. 反向惩罚本身与速度无关：只要 `isGoingBackwards=16/24`，就按时间累计 `-2.5 / 秒`；速度非零时再叠加错误方向速度惩罚。

4. 新增 reward 分量：

```text
start:       +2.0，从 prestart 进入 lap=0, cp=0
backtrack:   -1.0 × 丢失的 checkpoint progress
low_speed:   -0.2 × ((300 - abs(speed))/300)² / 秒
```

起跑奖励每个 episode 只发放一次；倒退 checkpoint 只在 progress 实际下降时扣一次；低速罚在 speed<300 时按时间累计：

```text
speed=0    → -0.2 / 秒
speed=150  → -0.05 / 秒
speed≥300  → 0
```

### isGoingBackwards=8 回调

根据论文和最新对照，最终恢复为：

```text
0/8     → 方向正常
16/24   → 方向错误
```

实现方式是恢复 `BACKWARDS_THRESHOLD = 15`。因此：

```text
backwards penalty: -2.5 / 秒   (16/24 或负 signed_speed)
wrong-speed penalty: -0.5 × normalized_speed / 秒
normal-speed reward: +0.1 × normalized_speed / 秒  (0/8 且速度非负)
```

同时，`start`、`progress`、`lap` 和 `finish` 奖励都增加了方向门控：方向错误时不再发放这些前进类奖励，避免车辆斜穿起跑线获得 `start=+2` 后继续错误转向。

### 倒车速度符号修正

训练日志中倒车时出现 `speed=65280/65296`。这些值按16位有符号整数解释后是：

```text
65280 → -256
65296 → -240
```

现在 `config.MEMORY_FIELDS["speed"]` 已从 `|u2` 改为 `|i2`，日志会直接显示负速度。reward 仍保留无符号输入的兼容转换。负的 `signed_speed` 会：

- 触发 `backwards` 惩罚；
- 进入错误方向速度惩罚；
- 不再被 `max(0, speed)` 截成0而漏奖。

随后重新生成了 Lua bridge，当前 schema 为 `08a888fb86e5`。合成遥测测试确认：

```text
00ff -> -256
f0ff -> -16
```

`RewardCalculator` 在负速度输入下同时产生负的 `backwards` 和 `speed` 分量；同一速度大小按正常方向输入时，`speed` 分量为正。所有 `ReinforceLearning/src` 下的 Python 文件已重新通过 `py_compile`。

### 首动作固定为加速

环境现在在每次 `reset()` 后的第一个决策强制执行：

```text
accelerate / 0.6 s
```

对应动作索引 `2`。环境始终返回实际执行的动作索引，训练 replay 使用 `info["action_index"]`，避免把网络请求但未执行的动作写入经验。训练和评估日志新增：

```text
forced_action
requested_action_index
```

合成环境测试确认：第一次请求 reverse 时实际执行 accelerate/0.6；第二次请求 reverse 时正常执行 reverse/0.24。所有相关 Python 文件已通过 `py_compile`。

### 起跑课程与奖励修复

本轮根据训练诊断完成四项修改：

1. `isGoingBackwards` 恢复论文口径：`0/8` 正常，`16/24` 错误；`BACKWARDS_THRESHOLD=15`。
2. `start`、`progress`、`lap`、`finish` 奖励增加方向门控，只有方向正常且 `signed_speed>=0` 时发放。
3. 训练改为累计里程碑：第一轮 1000 步，之后 2000、3000、4000……每次增加 1000 步；默认 `total_timesteps=1000`，非 1000 倍数会打印警告。
4. `lap` 未初始化时启用起跑动作 mask，只保留 `accelerate/turn_left/turn_right` 的 9 个动作；进入 `lap=0` 后恢复全部 18 个动作。

合成测试已验证 `flag8` 为正常、`flag16` 不获得起跑奖励、起跑阶段 reverse 被阻止；所有相关 Python 文件通过 `py_compile`。

### 加权探索

为避免 epsilon 随机阶段大量选择无意义的反向和连续漂移，新增动作组探索权重：

```text
accelerate       50%
turn_left        10%
turn_right       10%
drift_left       10%
drift_right      10%
reverse          10%
```

同一动作组的三个持续时间权重相同。prestart action mask 会先过滤不可用动作，再对剩余权重归一化；进入 `lap=0` 后恢复完整分布。该策略只作用于训练探索，greedy 评估不受影响。

时间惩罚已从 `-0.05 / 秒` 提高到 `-0.25 / 秒`，强度为原来的 5 倍；这会降低原地等待和无效率动作的长期回报。

### 最新1000步诊断

训练日志 `train_20261126_232853.jsonl`：

- 1000步，epsilon 从0.999降到0.2，平均约0.52；
- 动作分布为 accelerate 219、drift_left 207、drift_right 195、turn_left 145、turn_right 135、reverse 99；
- 两个 episode 都在 time limit 截断，reward 分别约 -955.9 和 -824.6，`wall` 与 `backwards` 是主要负项。

评估日志 `evaluate_20261126_233748.jsonl`：

- greedy 评估中只有 accelerate 48 次、turn_left 3 次；
- 第4步后多次出现 `isGoingBackwards=16`，到第51步累计 reward 约 -195.7，仍未通过 prestart。

这说明评估阶段已经完全绕过 epsilon，问题不是“随机探索太多”，而是当前 Q 网络已经形成了错误策略。加权探索用于下一轮训练改善随机样本，不应把当前坏 checkpoint 继续当作可靠起点。

路径检查发现：2026-11-27 08:59 的加权探索训练保存在 `checkpoints/weighted_exploration/dqn_latest.pt`，但 09:00 的评估加载的是旧的 `checkpoints/dqn_latest.pt`。两次文件的哈希不同，因此该评估不是最新训练的直接结果。后续评估必须使用训练命令中同一个 `--save-dir` 下的 checkpoint。

### PPO 独立版本

新增独立 PPO 实现，不修改 DQN 的 checkpoint 格式：

- `ppo_agent.py`：CNN actor-critic、masked Categorical policy、GAE、PPO clipped objective、value loss 和 entropy regularization；
- `train_ppo.py`：128-step rollout、多 epoch 更新、JSONL 日志和独立 checkpoint；
- `evaluate_ppo.py`：确定性的 PPO policy 评估；
- actor 初始 bias 使用 50% accelerate、20% turn、20% drift、10% reverse 的先验；
- checkpoint 默认保存在 `ReinforceLearning/checkpoints/ppo/ppo_latest.pt`；
- `ppo_test.py` 已在 CPU 上完成一次前向、采样、GAE、参数更新和 checkpoint I/O smoke test。

### PPO 首次600步诊断

`ppo_train_20261127_090514.jsonl` 的诊断显示：

- 第一步强制 `accelerate/0.6s` 后 `speed=-240`、`direction_forward=False`，说明 reset 接受了一个未恢复成静止起点的状态；
- 该异常 episode 的前半段持续产生 `backwards` 和 `wall` 大罚；
- 随后 PPO 的 entropy 快速从约1.57降到约0.13，策略塌缩到 `drift_left`，共出现433次；
- 因此这次训练的左 drift 不能只解释为策略选择，起点状态错误也污染了训练数据。

环境已增加 prestart 校验：只要 `abs(speed)>=100` 或 `time>500`，就判定 state 加载失败并重试，不再把倒车中的状态当作合法起点。

### 速度正奖励降低

正常方向速度奖励从 `+0.1` 降为 `+0.02`（5倍降低）；错误方向速度惩罚仍保持 `-0.5`，不随本次调整降低。时间惩罚仍为 `-0.25 / 秒`。

### 速度奖励和长期无进展惩罚更新

速度奖励现在只对：

```text
isGoingBackwards == 8
且 signed speed >= 300
```

发放 `+0.02 × normalized_speed × seconds`。其余方向或低速情况使用 `-2.5 × normalized_speed × seconds` 的大罚项。

新增事件型 `no_progress`：在有效比赛状态下连续20秒没有正常方向的新 checkpoint 进度时扣 `-10.0`，随后重新计时；高速绕圈也会受到该惩罚。

碰撞即时罚 `wall` 已从 `-10.0` 降为 `0.0`，即删除即时碰撞 reward 惩罚；碰撞统计和连续7次碰撞的 earlyStop 仍保留。

逆向罚 `backwards` 已从 `-2.5 / 秒` 提高到 `-25.0 / 秒`，即原来的10倍；`0/8` 正常方向的判定不变。

### 持续时间改为 1/2/3 挡位

策略仍然输出18个离散动作，但每个动作组合现在使用三个持续时间挡位：

```text
accelerate/reverse: 0.5 + 挡位*0.15 = 0.65 / 0.80 / 0.95 秒
turn_left/turn_right: 0.3 + 挡位*0.10 = 0.40 / 0.50 / 0.60 秒
drift_left/drift_right: 暂按转向公式处理 = 0.40 / 0.50 / 0.60 秒
```

强制首动作改为 `accelerate / 挡位1`，实际持续时间为0.65秒。日志新增 `duration_level`，旧基于0.2/0.4/0.5的 checkpoint 不再与当前持续时间语义兼容。

### PPO 续训到4000步的倒车诊断

`ppo_train_20261127_093835.jsonl` 从 `ppo_clean2/ppo_latest.pt` 的1000步续训到4000步。续训段动作统计：

```text
reverse      963
turn_left    721
turn_right   614
accelerate   269
drift_left   248
drift_right  185
```

`reverse` 的原始 reward 平均约 `-2.33`，963次中有693次速度为负、815次方向错误；各 episode 的 `backwards` 和 `no_progress` 也都是很大的负项。因此倒车不是被奖励函数直接奖励，而是策略在坏方向和碰撞后的本地恢复状态中形成了局部最优。后续考虑把 reverse 限制在低速/卡住恢复窗口，而不是无条件允许。

### Reference reward 模式

默认 `REWARD_MODE` 已切换为 `reference`：

- checkpoint 奖励按 `floor(8700 / ((lapsize/4)*3))` 动态计算；
- wall 即时 reward 当前为 `0`；Reference 的 hit 条件仍用于碰撞统计和 earlyStop；
- terrain 每跨过50个游戏时间单位触发 `-15`；
- backwards 每跨过10个游戏时间单位且 `isGoingBackwards>15` 触发 `-2`；
- time 在 `race_state=115` 且跨过50个游戏时间单位时触发 `-1`，速度>1080时为 `-0.5`；
- 连续7次 wall hit 会提前结束 episode。

原来的自定义 reward 仍保留在代码中，但 reference 模式下 speed、no_progress、repeat、low_speed 等额外项为0。合成状态测试已验证 checkpoint、timer、wall 和 backwards 事件。

### PPO Reference 1000 步塌缩到 accelerate

最新 `ppo_train_20261127_112042.jsonl` 的训练动作仍有转向和 drift：

```text
accelerate 387
turn_right 193
drift_left 151
turn_left 133
drift_right 106
reverse 30
```

但确定性评估 `ppo_evaluate_20261127_113808.jsonl` 为 `accelerate=49/49`。评估轨迹第3步拿到一次 checkpoint `+280`，之后 `lap=0, cp=0` 一直不推进，持续受到 `terrain=-15` 和 `wall=-10` 等事件罚。训练仍有动作探索，但 greedy policy 已经选择了一个“向前加速但不推进”的安全动作。

这说明 Reference reward 本身没有计算错误；下一步应先用固定转向 baseline 或 curriculum 验证道路方向，而不是只继续增加训练步数。

### 新增 Teacher Demonstration / Behavior Cloning

新增 `demonstration.py`：

- `record` 读取真实 Windows 键盘状态和 mGBA 画面，不注入动作；
- `train` 用双头交叉熵训练 PPO actor：6 类动作组合 + 3 类持续时间，并默认使用逆频率 class weights 降低 accelerate/level1 偏置；
- 支持当前 1/2/3 持续时间挡位，并根据 teacher 连续按住动作的时间选择最接近挡位；
- 录制按键为 X、方向键、S（GBA R）、Z（GBA B），Q 停止录制；
- CPU 合成数据已通过 behavior-cloning、checkpoint 保存和 `PPOAgent.load_policy` smoke test。

旧的 flat-18 BC checkpoint 与新双头 actor 不兼容，需要用同一个 `teacher.npz` 重新训练 BC。

另外发现并修复了示教 observation 预处理不一致：旧 `demonstration.py` 保存原始单帧，而环境 `step()` 使用 `max_frames(previous, current)`。现在录制脚本已改为相同的 max-frame observation；修复前生成的 `teacher.npz` 需要重新录制，否则 BC 训练输入与闭环评估输入分布不同。

### BC 闭环撞墙诊断

使用修复后的 `teacher_maxframe.npz` 重新训练得到 `bc_initial_split_v2.pt`。最新评估中动作分布为：

```text
accelerate 22
turn_left  11
turn_right  8
```

右转并不是随机消失或凭空产生；教师数据中仍有76个right样本。问题是 BC 在离线示教帧上准确率很高，但闭环时会因为一次轻微偏差进入教师没有覆盖的视觉状态，随后连续误判并撞墙。这是 behavior cloning 的 covariate shift/compounding error，不是单纯动作分类头错误。

后续需要 DAgger 或按 PPO 决策边界录制纠错数据；继续只用离线 teacher.npz 训练，闭环表现不会自动接近教师。

### DAgger 脚本与模型清理

新增 `dagger.py`：student 从 PPO/BC checkpoint 驾驶，teacher 按键接管下一个决策，并记录 `teacher_mask`。`demonstration.py train` 会过滤 DAgger 文件中的 student 自主样本，只使用 teacher 纠正样本。

已删除 `ReinforceLearning/checkpoints` 下所有 `.pt/.pth` 旧模型文件；`mgba_start.state/json`、日志和 `teacher_*.npz` 示教数据保留。当前需要先用教师数据重建 `bc_dagger_init.pt`，再进行 DAgger 采集。

DAgger 已增加后台键盘监控：teacher 在 student 动作持续期间按下的纠错键也会保留为下一决策的 pending correction，不会因轮询时序而丢失。起跑前被 action mask 禁止的 reverse/drift 仍不会接管。

同时移除了 `automatic.press_buttons()` 中每个动作重复执行 `_focus_mgba()` 的行为。现在环境只在 reset 时聚焦一次 mGBA，避免 student 持续抢占前台窗口和鼠标焦点。

录制 teacher demonstration：

```powershell
python demonstration.py record --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz
```

按键映射：

```text
X                         accelerate
X + Left/Right            turn_left/turn_right
X + S + Left/Right        drift_left/drift_right
Down + Z                  reverse
Q                         stop recording
```

训练 behavior-cloning student：

```powershell
python demonstration.py train --data E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --epochs 20 --device cuda
```

以 student baseline 初始化 PPO：

```powershell
python train_ppo.py --bc-init E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --timesteps 1000 --learning-rate 0.00005 --entropy-coef 0.01 --clip-ratio 0.1 --save-dir E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc_rl --device cuda
```

`--bc-init` 只加载 teacher 的 actor 网络，不继承旧 optimizer；因此这相当于在 behavior-cloning baseline 上进行轻微 PPO 微调。该流程不会自动发送教师动作；录制时只读取 mGBA 窗口中的真实键盘输入和当前画面。

### 方案 A：固定帧后端

新增 `fixed_mgba_env.py`，使用 mGBA Lua 的 `setKeys + runFrame` 替代 SendInput + sleep；`train_ppo.py` 和 `evaluate_ppo.py` 默认使用 `--backend fixedmgba`，旧 mGBA 仍可用 `--backend mgba` 对照。

`state_reader.lua` 的 Lua bridge 已增加 `STEP <request> <keymask> <frames>` 命令，并重新生成脚本；`fixed_mgba_test.py` 用于验证固定帧加速、遥测和 observation。

另外保留 `retro_env.py` 和 `retro_test.py` 作为 Stable-Retro 可选后端；在 `Reference/MarioKartSuperCircuit-GbAdvance` 中补齐了 `metadata.json`、`rom.sha`、`rom.gba` 和根目录 state，并将 scenario 指向实际存在的 `script_race.lua`。Stable-Retro Windows 源码构建已停止，当前不作为默认路径。

#### 方案 A 真实联调记录（2026-11-27）

- 当前 mGBA 为 `0.10.5`，高于修复阻塞式 `runFrame()` 问题的 `0.10.2`。
- 最初从 `frame` 回调内部循环调用 `runFrame()` 会阻塞，方案已改为真实输入帧协议。
- 联调时发现并修复协议参数顺序错误：Python 发送 `STEP <keymask> <frames> <request_id>`，Lua 现在按同一顺序解析。
- 当前 Lua 在 `keysRead` 回调中设置按键，输入投递不依赖鼠标、键盘注入或窗口聚焦。
- `python fixed_mgba_test.py --steps 5 --action 0` 已通过：5 次 `accelerate` 动作均正常结束，速度 `170 → 526 → 776 → 806`，第 4 步跨线并得到 checkpoint 奖励 `+320`。
- `python train_ppo.py --backend fixedmgba --bc-init .../bc_dagger_v1.pt --timesteps 64 --rollout-steps 64 --checkpoint-interval 64 --save-dir .../ppo_fixedmgba_smoke --device cuda` 已通过：完成 64 个固定帧动作、一次 PPO 更新并保存 checkpoint；运行速率约 `0.85–1.39 loop/s`。
- `python evaluate_ppo.py --backend fixedmgba --checkpoint .../ppo_fixedmgba_smoke/ppo_latest.pt --episodes 1 --max-steps 10 --device cuda` 已通过：10 步评估完成，动作统计为 `accelerate=8, reverse=2`，累计 reward `190`，日志已写入 `ReinforceLearning/log/ppo_evaluate_20261127_145801.jsonl`。
- 方案 A 的固定帧 smoke test、PPO 更新和 PPO 评估均已实际通过。Stable-Retro 仍未安装，不作为默认后端。
