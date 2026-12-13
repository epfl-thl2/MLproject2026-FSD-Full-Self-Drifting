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

#### 碰撞奖励最终小幅恢复（2026-11-27）

- `REFERENCE_REWARD["wall"]` 和兼容配置 `REWARD_WEIGHTS["wall"]` 最终确定为 `-0.5`。
- 当前每个新的碰撞上升沿扣 `-0.5`；`hit` 仍用于碰撞统计、日志和连续 7 次碰撞后的 earlyStop。
- 持续接触不会逐帧触发事件，重新松开后再次发生 `非1→1` 才记录为新碰撞。

#### PPO 转向探索与动作历史（2026-11-27）

- 将组合动作先验调整为 `accelerate=0.50, turn_left=0.20, turn_right=0.10, drift_left=0.10, drift_right=0.05, reverse=0.05`，每个组合的三个持续时间档位等概率。
- actor 新增 18 维上一动作 one-hot 输入：`CNN(image) -> cat(features, previous_action) -> shared MLP`。
- PPO rollout buffer、参数更新、确定性评估和 DAgger 均保存/传递动作历史。
- 增加硬性左右互斥掩码：左转或左漂移后的下一决策不能右转或右漂移；右侧同理。作用是消除左右动作一步一换的震荡。
- 新增 checkpoint v2；旧 image-only checkpoint 会把新增历史输入权重补零后加载。旧 checkpoint 升级和 BC 初始化时 actor 会按新先验重新初始化，之后训练可继续学习状态相关概率。
- 验证通过：`ppo_test.py`、实际 64 步旧 checkpoint 升级、1 epoch BC fixed-frame 输入 smoke test、全部相关文件 `py_compile`。

#### 连续同方向行为惩罚（2026-11-27）

- 修复了 Reference 模式此前没有接入 `repeat_action` 的问题。
- `turn_left`/`drift_left` 连续选择，或 `turn_right`/`drift_right` 连续选择时，每个后续决策扣 `-100.0`。
- 加速或倒车会重置连续方向，因此正常直线行驶不受罚；左右方向之间的硬性互斥掩码继续生效。
- fixed-mGBA、旧 mGBA 和 Retro 三个环境均已接入 `repeat_action`，日志中的 `components.repeat_action` 可直接核查。

#### 固定转向持续时间（2026-11-27）

- 有效动作由 18 个缩减为 10 个：accelerate/reverse 各保留 3 个持续时间，四种 turn/drift 只保留固定 `0.5 s`。
- 有效索引为 `0,1,2,4,7,9,10,11,13,16`；其中 `4/7/13/16` 分别对应左转、右转、左漂移、右漂移的固定 0.5 秒。
- fixed-mGBA、旧 mGBA、Retro、PPO 训练/评估和 DQN 探索权重全部使用该有效掩码。
- 动作先验在掩码后仍满足 `accelerate=0.5, turn_left=0.2, turn_right=0.1, drift_left=0.1, drift_right=0.05, reverse=0.05`。
- `ppo_test.py` 和动作解码 smoke test 已通过。

#### 反向惩罚提高（2026-11-27）

- Reference 反向事件由 `-2.0` 提高为 `-10.0`。
- 触发条件修正为“`isGoingBackwards > 15` 或 signed speed < 0”，且游戏内 `time` 跨越 10 单位。
- 修复了部分倒车步骤 `isGoingBackwards` 仍为 0/8、但实际速度为 `-240/-256` 时没有反向惩罚的漏洞。

#### 禁用漂移动作（2026-11-27）

- 有效动作空间从 10 个进一步缩减为 8 个，只保留 accelerate、turn_left、turn_right、reverse。
- 有效索引为 `0,1,2,4,7,9,10,11`；`turn_left` 和 `turn_right` 固定 `0.5 s`，accelerate/reverse 保持三档持续时间。
- fixed-mGBA、旧 mGBA、Retro、PPO 训练/评估与 DQN 探索分布均禁止 drift。
- checkpoint 升级为 v4；加载 v3 及更早 checkpoint 时会保留视觉主干和 critic，但 actor 按无 drift 的 8 动作先验重新初始化。

#### 同方向惩罚宽限（2026-11-27）

- 保留 `repeat_action=-100`，但从“第二次立即处罚”调整为“连续同方向第 3 次开始处罚”。
- 同方向第 1、2 次均不罚；第 3 次及以后每个决策扣 `-100`。
- 加速或倒车会把连续计数清零；切换到反方向时从新方向的第 1 次重新计数。

#### 禁用倒车动作（2026-11-27）

- 有效动作空间从 8 个缩减为 5 个，只保留 accelerate、turn_left、turn_right。
- 有效索引为 `0,1,2,4,7`；左右转固定 `0.5 s`，加速保留 `0.65/0.8/0.95 s`。
- reverse 和 drift 均被 action mask 永久禁止；checkpoint 升级为 v5，旧 checkpoint 首次续训时 actor 按新的 5 动作先验重新初始化。

#### 三动作固定时长与概率上限（2026-11-27）

- 有效动作从 5 个缩减为 3 个：accelerate 固定 `0.8 s`，turn_left/turn_right 固定 `0.5 s`。
- 有效索引为 `1,4,7`；`reverse`、`drift_left`、`drift_right` 全部禁用。
- 三个动作的初始概率最终调整为 `accelerate=0.60, turn_left=0.25, turn_right=0.15`，总和为 1。
- 每个合法动作的最终策略概率硬性限制在 `[0.20, 0.60]`；上下限在 softmax 掩码后执行，并同时用于采样和 PPO 更新。
- checkpoint 升级为 v7；加载更早 checkpoint 时保留视觉主干和 critic，但 actor 按三动作先验重新初始化。

#### 转向后强制加速（2026-11-27）

- 为解决高额 checkpoint 奖励导致“转弯后继续转弯”的动作自相关，新增转向上限。
- 任意一次转向后的下一步都只能是 accelerate；执行加速后才重新开放五个动作。
- 该规则直接作用于 action mask，不依赖 `repeat_action` 数值大小，并同时用于训练、评估和 DAgger。
- 该硬规则会阻止连续转向，因此急弯或掉头必须通过“转向 → 加速 → 转向”逐步完成。

#### 起跑后立即开放全部动作（2026-11-27）

- 修复了 `lap=2005` 持续存在时，概率日志长期只显示 3 个动作的问题。
- 每轮 reset 后第一步仍强制且只允许 `accelerate`。
- 第一步执行后立即开放全部 5 个动作，`prestart` 遥测不再长期屏蔽倒车反打动作。

#### 坏起步与持续反向早停（2026-11-27）

- 强制起跑动作后，如果 signed speed 低于 100 或方向未向前，立即截断 episode，reason=`launch_failed`。
- 任意连续 20 个决策 `direction_forward=False` 时立即截断，reason=`too_many_backwards_decisions`。
- 早停后正常 reset，避免一次坏起步或卡墙产生数百个相同的 `-25` 样本。

#### Checkpoint 课程训练（2026-11-27）

- PPO 训练和评估新增 `--target-cp`，默认第一阶段目标为 `progress>=4`（第一个实际 checkpoint `cp=4`）。
- 到达目标时 episode 成功终止，reason=`target_cp_reached`，并额外获得 `+20` 目标奖励。
- 训练中完成目标后自动前进到下一个 checkpoint（`4 → 8 → 12…`），不需要重启。
- 晋级条件改为同一目标连续成功 3 次，避免一次侥幸通过就过早提高难度。
- 任何失败都会清零连续成功次数。
- 每次到达目标都会原子覆盖 `ppo_latest.pt`；目标晋级或回退时同样只更新该文件。
- 修复 PPO rollout 边界：terminated 和 truncated 均终止 GAE 的跨 episode 递推，失败 episode 的样本仍正常参与参数更新。
- 新增自适应目标回退：如果 episode 连上一 checkpoint 都没达到，立即回退一级；如果连续 3 次失败，也回退一级。
- 回退只改变课程目标和保存策略，不恢复旧权重，也不降低到初始 `cp=4` 以下。
- 后台脚本新增 `-TargetCp` 参数，默认从第一个门 `4` 开始。
- 成功标准改为确定性评估通过当前 checkpoint，而不是训练随机采样偶尔过弯。

#### 纯转向动作与统一时长（2026-11-27）

- 三个有效动作统一为 `0.8 s`。
- turn_left/turn_right 改为只按方向键，不再同时按 A；accelerate 仍为 A-only。
- 该改动用于解决卡墙时“转向同时加速”持续把车辆推向障碍的问题，并为纯转向提供自然减速恢复窗口。
- checkpoint 升级为 v8，旧 checkpoint 首次续训时 actor 按三动作先验重新初始化。

#### 倒车反打转向（2026-11-27）

- 实测纯 `Left/Right` 在低速和卡墙时不足以改变方向，因此替换左右转的按键语义。
- `turn_left = Down+B+Right`，`turn_right = Down+B+Left`，利用倒车时相反的转向关系完成掉头。
- 动作维度仍为 3，避免概率下限 `20% × 5 = 100%` 导致所有动作被强制为均匀分布。
- checkpoint 升级为 v9，旧 checkpoint 首次续训时 actor 按三动作先验重新初始化。

#### 前进速度奖励与 0.4 秒倒车反打（2026-11-27）

- Reference 速度项改为纯正向奖励：正常方向且 signed speed≥300 时，按 `1.0 × normalized_speed × seconds` 连续奖励。
- 反向不再与速度项重复罚，仍由独立的 `backwards=-10` 事件处理。
- accelerate 保持 `0.8 s`，turn_left/turn_right 的倒车反打缩短为 `0.4 s`。
- checkpoint 升级为 v10；旧 checkpoint 首次续训时 actor 按三动作先验重新初始化。

#### 前进转向与倒车反打拆分（2026-11-27）

- 将前进转向与倒车反打拆成不同动作，避免把相反按键语义混成一个策略动作。
- 有效动作 5 个：accelerate、turn_left、turn_right、reverse_left_turn、reverse_right_turn。
- accelerate 为 `A, 0.8 s`；turn_left/turn_right 为 `A+Left`/`A+Right, 0.4 s`；reverse_left_turn/reverse_right_turn 为 `Down+B+Right`/`Down+B+Left, 0.4 s`。
- 初始概率为 accelerate `0.40`，其余四个动作各 `0.15`；合法动作概率区间为 `[0.10, 0.60]`。
- checkpoint 升级为 v11；加载 v1–v10 checkpoint 时会保留视觉主干和 critic，但 actor 按五动作先验重新初始化。

#### 模型输出与探索概率混合（2026-11-27）

- 修复了硬概率投影导致所有状态都输出固定 `0.60/0.10...` 概率的梯度饱和问题。
- 训练行为分布改为 `50% × model_probability + 50% × uniform_probability`。
- 五个动作全部可用时概率自然位于 `[0.10, 0.60]`，同时保留网络输出梯度。
- 采样和 PPO 更新使用同一个混合行为分布；确定性评估使用该分布的 argmax。
- checkpoint 升级为 v13，旧 checkpoint 首次续训时 actor 按当前先验重新初始化。

#### 修复动作先验初始化（2026-11-27）

- 修复 reset 前临时“仅首动作加速”掩码被错误用于初始化动作先验的问题。
- 500 步实验的 checkpoint 先验实际为 `accelerate=1.0`，不能用于评价正常五动作训练。
- 新增独立的 `racing_action_indices()`，动作先验始终覆盖全部 5 个启用动作。
- checkpoint 升级为 v14；后续训练从正确先验开始。

#### 转向时间调整为 0.6 秒（2026-11-27）

- 四种转向动作统一从 `0.4 s` 延长到 `0.6 s`，accelerate 保持 `0.8 s`。
- 连续两次转向上限仍保留，因此一次恢复窗口总转向时间为 `1.2 s`。
- checkpoint 升级为 v12；旧 checkpoint 首次续训时 actor 按五动作先验重新初始化。

#### 恢复前进速度奖励（2026-11-27）

- 修复 Reference 模式漏接 `speed` 分量的问题。
- 当前只有 `isGoingBackwards=8` 且 signed speed≥300 时产生正速度奖励；其他状态继续使用速度罚项。
- 速度分量按每一步对应的模拟时间连续计算，不再只计算 checkpoint、地形和反向事件。

#### 反向惩罚再次提高（2026-11-27）

- Reference 反向事件由 `-10.0` 提高为 `-20.0`。
- 触发条件保持为实际方向错误或 signed speed 为负，并且游戏内 `time` 跨越 10 单位。

#### 倒车反打豁免负速度罚（2026-11-27）

- `reverse_left_turn` 和 `reverse_right_turn` 执行期间不触发 `backwards=-20`。
- 原因是这两个恢复动作必须短暂产生负速度才能完成掉头。
- 非法反向状态仍会处罚；实际动作不属于倒车反打时，负速度照常触发反向罚。
- 碰撞、地形、重复方向和前进速度奖励逻辑不变。

#### 碰撞惩罚适度提高（2026-11-27）

- 碰撞即时惩罚从 `-0.5` 提高到 `-2.0`。
- 仍然只在 `hit` 的非1→1上升沿触发一次，持续接触不会逐帧重复扣分。

#### DQN v2（2026-11-28）

- QNetwork 输入新增 18 维上一动作 one-hot，checkpoint 升级为 `DQN_CHECKPOINT_VERSION=2`。
- DQNAgent 保存 `previous_action` 和连续转向计数，并生成与 PPO 相同的左右互斥、转向后加速冷却掩码。
- ReplayBuffer 新增当前/下一动作历史、下一状态合法动作掩码，以及 terminated+truncated 边界。
- DQN 更新改为 Double DQN：online network 选择下一动作，target network 计算该动作的目标 Q。
- 下一状态 argmax 严格受 `next_action_mask` 限制。
- 课程目标支持 cp4 起始、连续成功 3 次自动晋级、连续失败或明显回退时目标降级。
- 每次成功、晋级和回退都覆盖同一个 `dqn_latest.pt`。
- 新增 `dqn_test.py`，验证冷却掩码、ReplayBuffer、训练、checkpoint 保存和旧网络历史输入扩维；CPU smoke test 已通过。

#### 写入权限验证（2026-11-28）

- 本次仅追加该小节，用于确认 `note/` 目录写入权限可用，不修改任何既有内容。
- 写入成功后，开始按 `note/RL_Algorithm_Review.md` 修复 PPO 相关代码。

#### 按 `RL_Algorithm_Review.md` 的修复：结果记录（2026-11-28）

**状态：代码已改，但全部未经运行验证。** 本轮在写完代码后没有执行任何测试，也没有 `git init`。以下内容必须按“待验证”理解，不能当作已修好。

**未执行的验证**

1. `git init` 与基线提交：未执行。
2. `python rl_review_test.py`：未执行。
3. `python ppo_test.py`、`python dqn_test.py`：未执行。
4. 任一文件的 `py_compile`：未执行。

**已写入的改动**

1. 跨圈进度（文档 2.1）
   - `observation.py` 新增 `RaceProgressTracker` 和 `progress_report()`；`race_progress()` 保留但在 docstring 标注不可用于计分。
   - 圈数变化时置 `_stale_cp`，直到读到明显更小的 cp 才解除，覆盖 `(0,28)→(1,28)→(1,0)` 和跳帧两种情形。
   - `fixed_mgba_env.py`、`enviroment.py`、`retro_env.py` 的课程判定统一改读 `reward.progress_tracker.progress`。

2. 奖励（文档 2.2）
   - `reward.py` 的 `_baseline()` 不再把 prestart 读数（如 `lap=2005`）当作有效进度，改为 `saw_prestart=True`。
   - 首次进入 `lap=0, cp=0` 通过 `_consume_start_reward()` 只发一次 start 奖励；两个分支都让 lap=0 首步返回 0 奖励。
   - `reference` 分支完赛由 `return 0.0` 改为发放 `REFERENCE_REWARD["lap"]=800` 与 `["finish"]=12000`。
   - 门奖励改按 `best_progress` 判定防重复得分，圈奖励改按 tracker 确认的 lap。

3. PPO rollout 错位（文档 3.1）
   - `act()` 决策前快照历史存入 `_pending_history`，`store()` 使用该快照而非 `_last_history`。
   - `behavior_logits` / `evaluate_actions` 新增 `mix` 参数；`train_ppo.py` 每个 rollout 开头用 `config.exploration_mix(steps)` 冻结一次。
   - `compute_gae` 新增独立的 `episode_ends`：`dones` 只控制 TD 目标，`ends` 控制递归截断。
   - 该 GAE 泄漏问题文档未列出，是本次额外发现。

4. 探索比例（文档 3.2）
   - `POLICY_EXPLORATION_MIX` 0.50 → 0.02，新增 0.10 → 0.02 的 10000 步退火。
   - 确定性评估改读 `model_logits`，不再读混合后的分布。

5. BC 初始化（文档 3.3）
   - 新增 `policy_reset_required(args, checkpoint)`，`--bc-init` 时返回 False，不再清零动作头。
   - `demonstration.py` 录制时写入 `action_names`；训练时丢弃越界索引并统计可映射动作。

6. DQN 入口（文档 4.1 / 4.2）
   - `train.py` 两处和 `evaluate.py` 一处改为 `agent.online.action_history_size`。
   - `train.py` 引入 `bootstrap`：真实终止或外部重置置 done，时限/卡住截断继续 bootstrap。
   - 新增 `ReplayBuffer.clear()`，课程晋级和回退时清空回放。

7. 动作掩码（文档未列出的耦合问题）
   - `MAX_CONSECUTIVE_STEERING` 1 → 3，`repeat_action` -100.0 → -0.5。
   - 原状态是死锁：掩码 1 次后封死转向，导致 streak>2 的罚分永不触发；一旦放宽掩码，-100 立刻压过单次过门 +400。两处必须同时改。

8. 全程评估（文档 2.2 要求）
   - `evaluate.py`、`evaluate_ppo.py` 新增 `--full-race`，关闭课程早停。
   - episode 日志新增 `max_lap`、`max_progress`、`finished`、`game_time`。

9. 帧边界（文档 2.3）
   - `fixed_mgba_env.py` 记录 `frame_start`、`frame_end`、`frames_executed`；课程奖励单独记为 `curriculum_reward`。

10. 新增 `rl_review_test.py`
    - 10 个离线测试，不启动模拟器：进度表、跳帧、prestart/倒车、三份教师轨迹回放、GAE 边界、退火曲线、PPO 冻结网络概率比、DQN 入口、先验重置、奖励基线与完赛。

**已知风险（未验证）**

1. `train_ppo.py` 中途出现过 `agent.exploration_mix,,` 双逗号，已修正为单逗号，但该文件从未编译，是最可能的第一个报错点。
2. `ppo_test.py`、`dqn_test.py` 的断言已按新掩码语义改写（允许连续 3 次同向转向），未运行，可能与 `racing_action_indices()` 实际只启用 5 个动作组合冲突。
3. `RaceProgressTracker` 对“lap 变小”（倒车跨线）按重置于新圈起点实现，教师轨迹未必覆盖该样本，属推断逻辑。
4. `enviroment.py` 的 reset 路径是否也重建 `RewardCalculator`（从而重建 tracker）未逐行核对。

**下一步**

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
python ppo_test.py
python dqn_test.py
```

先过 `py_compile`，再跑 `rl_review_test.py`，然后补 `git init` 与基线提交。第 3、4 条风险需要真实 mGBA 联调才能确认。

#### 第一批（第 1、2 项）：终点帧计分与 PPO 课程恢复（2026-11-28）

**执行能力说明：本环境没有 shell/执行工具，无法运行 Python。** 因此本批次只交付代码与测试，**没有任何运行结果**。所有结论均为阅读代码后的人工推演，不是实测。

**第 1 项：终点帧的进度与重复圈奖励**

`reward.py` 两个奖励分支的完赛块都做了三处修改：

1. 完赛帧现在调用 `self.progress_tracker.update(state)` 并把结果写入 `info["progress"]`。原来完赛块直接返回，进度停在上一道门（86），现应为 87。
2. reference 分支的圈奖励由无条件 `800` 改为 `800 × max(0, TOTAL_LAPS - best_lap)`，并置 `best_lap = TOTAL_LAPS`。已在比赛中读过 lap=3 的情况下 `remaining=0`，不再重复发 800。
3. `self.ended` 的早退分支也写入 `info["progress"]`，因此重复读取终点帧返回 0 奖励但进度仍可记录。

custom 分支的圈奖励原本就按 `lap_reward(lap, best_lap)` 只发未计奖的圈，本次只补了进度更新。

人工推演的两种帧序结果：

- 帧序 A：`(2,28) → 完赛(3,28)`。完赛帧 tracker 判 lap 2→3，进度 87，`remaining=1`，第三圈 800，完赛 12000。
- 帧序 B：`(2,28) → 比赛中(3,28) → 完赛(3,28)`。比赛中那帧进度已是 87 并发 800，`best_lap=3`；完赛帧 `remaining=0`，第三圈仍只 800。

**第 2 项：PPO 续训时课程目标退回 cp=4**

`train_ppo.py`：

1. 新增模块级 `restore_curriculum(extra, default_floor)`，从 checkpoint extra 读取 `target_progress`（兼容旧的 `target_cp`）、`curriculum_floor`、`curriculum_successes`、`curriculum_failures`。旧 checkpoint 缺计数时从 0 开始，但保留已有目标。
2. 新增 `sync_curriculum_extra()` 与 `save_checkpoint(path)`，四处 `agent.save(...)` 全部改为 `save_checkpoint(...)`，保证目标、下限和两个计数随 checkpoint 保存。
3. 续训时用 `restore_curriculum` 覆盖 `env.target_progress` / `env.target_cp` 和三个计数器，并打印 `Resumed curriculum: ...`。

**顺带发现的第三个问题（原需求未列）**

原代码在晋级和回退时都是**先保存、后清零计数器**：晋级时 checkpoint 里存的是 `successes=3`，续训后一次成功就会立刻再晋级；回退时存的是 `failures≥3`，续训后一次失败就会立刻再回退。已改为保存前归零，并把当时的值单独传给日志字段 `success_number` / `consecutive_successes`。

**新增回归测试（`rl_review_test.py`，均未运行）**

- `test_finish_frame_direct_jump`：帧序 A，断言 progress=87、圈奖励合计 2400（每圈 800）、rewards finish=12000、重复终点帧 reward=0。
- `test_finish_frame_after_lap3`：帧序 B，同上断言，重点验证第三圈只计 800。
- `test_finish_frame_custom_mode`：custom 模式下同样 progress=87 且 finish 分量 > 0。
- `test_curriculum_checkpoint_round_trip`：真实保存并加载 PPO checkpoint，断言 target=8 / floor=4 / successes=2；旧格式 `{"target_progress": 8}` 保留目标但计数归零；空 extra 时 `target=None`、`floor=4`；并断言续训后再成功一次可达到晋级阈值。

**未完成的外部验收**

需求中的两项外部验收本次**未能执行**，因为没有执行工具：

1. `evaluate_ppo.py --full-race` 与 `evaluate.py --full-race` 的日志检查。
2. 正式训练入口的“晋级到 8 → 保存 → 默认续训”端到端验证。

启动前请先跑：

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
```

第二批（第 3、4 项）需要真实 mGBA，同样依赖具备执行能力的环境。

#### 本次改进总览（2026-11-28）

本节把本轮所有改动按文件汇总，便于一次看全。前面两个小节是详细记录，本节只列清单和验证状态。

**验证状态：全部改动均未运行验证。** 本环境没有 shell 或 Python 执行入口，`py_compile`、单元测试和模拟器联调都未能执行。下文所有预期结果都是读代码推演，不是实测。

**按文件汇总**

1. `config.py`
   - `MAX_CONSECUTIVE_STEERING` 1 → 3（原来 1 次转向后封死转向，弯道基本无法通过）。
   - `REWARD_WEIGHTS["repeat_action"]` -100.0 → -0.5（原来一次重复转向罚分压过整道门的 +400）。
   - `POLICY_EXPLORATION_MIX` 0.50 → 0.02；新增 0.10 → 0.02 的 10000 步退火和 `exploration_mix()` 函数。
   - `REFERENCE_REWARD` 新增 `lap=800`、`finish=12000`（原来 reference 模式完赛返回 0，策略没有冲线动机）。

2. `observation.py`
   - 新增 `RaceProgressTracker`：按圈数和过门顺序累计进度，解决 `(lap=1, cp=28)` 被算成 57 的虚假跳升，并覆盖跳帧与倒车跨线。
   - 新增 `progress_report()`；`race_progress()` 保留为原始诊断函数并在 docstring 标注不可用于计分。

3. `reward.py`
   - `_baseline()` 不再把 prestart 读数（如 `lap=2005`）当有效进度。
   - 新增 `_consume_start_reward()`，start 奖励只发一次。
   - 完赛帧现在也更新进度并写入 `info["progress"]`（修 86 → 87）。
   - reference 分支圈奖励改为只发未计奖的圈数，完赛另发 12000。
   - `self.ended` 早退时仍返回 `info["progress"]`，重复终点帧不加分。

4. `ppo_agent.py`
   - `act()` 决策前快照动作历史到 `_pending_history`，`store()` 使用该快照，修复 rollout 中上一动作错位。
   - `behavior_logits` / `evaluate_actions` 新增 `mix` 参数，`set_exploration_mix()` 支持按 rollout 冻结探索比例。
   - 确定性评估改读 `model_logits`。
   - `compute_gae` 新增独立的 `episode_ends`：`dones` 只控制 TD 目标，`ends` 控制递归截断，避免截断 episode 的优势值泄漏到下一局。

5. `train_ppo.py`
   - 新增 `policy_reset_required()`：`--bc-init` 时不再用动作先验覆盖教师动作头。
   - 新增 `restore_curriculum()` 与 `save_checkpoint()`，课程目标、下限、连续成功/失败计数随 checkpoint 保存和恢复，修复续训退回 cp=4。
   - 晋级与回退改为保存前归零计数器，避免续训后一步就再次晋级或回退。
   - 每个 rollout 开头冻结一次探索比例；截断与真实终止区分 bootstrap；日志新增 `progress`、`frame_start`、`frame_end`、`curriculum_reward`。

6. `train.py` / `evaluate.py`（DQN）
   - 三处 `agent.network.action_history_size` 改为 `agent.online.action_history_size`，修复正式入口 `AttributeError`。
   - 引入 `bootstrap` 变量，区分真实终止与时限/卡住截断。
   - 课程晋级与回退时清空 replay，避免混合不同阶段的终止语义。
   - `evaluate.py` 新增 `--full-race`，日志新增 `max_lap`、`max_progress`、`finished`、`game_time`。

7. `agent.py`
   - `ReplayBuffer.clear()`。

8. `evaluate_ppo.py`
   - 新增 `--full-race`；日志新增 `max_lap`、`max_progress`、`finished`、`game_time`。
   - 探索比例不再作为加载兼容性硬校验（确定性评估不使用它）。

9. `fixed_mgba_env.py` / `enviroment.py` / `retro_env.py`
   - 课程判定统一改读 `reward.progress_tracker.progress`，三个后端共用同一套进度。
   - `info` 新增 `progress`、`lap`、`cp`；fixedmgba 额外记录 `frame_start`、`frame_end`、`frames_executed`、`curriculum_reward`。

10. `demonstration.py`
    - 录制时写入 `action_names`，便于按语义映射而不是按编号。
    - 训练时丢弃越界索引并统计可映射动作数量。

11. 新增 `rl_review_test.py`
    - 14 个离线测试，不启动模拟器：进度表、跳帧、prestart/倒车、教师轨迹回放、GAE 边界、探索退火、PPO 冻结网络概率比、DQN 入口、动作先验重置、奖励基线、终点帧两种帧序、custom 模式、课程 checkpoint 往返。

**优先处理的两项（本次需求第 1、2 项）**

1. 终点帧进度与重复圈奖励：完赛帧更新进度（87），圈奖励只发未计奖的圈数（第三圈合计 800），完赛奖励单独发一次（12000），重复终点帧不加分。
2. PPO 课程目标：保存并恢复目标、下限和两个计数；旧 checkpoint 缺计数时从 0 开始但保留已有目标；从零训练仍从 cp=4 开始。

**已知未验证风险**

1. `rl_review_test.py`、`ppo_test.py`、`dqn_test.py` 均未运行。
2. 测试断言按新掩码语义（允许连续 3 次同向转向）改写，可能与 `racing_action_indices()` 实际只启用部分动作组合不一致。
3. 倒车跨线的 tracker 语义属推断，教师轨迹未必覆盖。
4. 终点帧计分与课程恢复的外部验收（`--full-race` 日志检查、晋级→保存→续训端到端）未执行。

**启动检查顺序**

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
```

全绿后再进第二批（第 3、4 项），那两项需要真实 mGBA。

#### 转向后短加速与课程全程阶段（2026-11-28，新一轮）

**验证状态：代码与离线测试已写入，但没有执行任何命令。** 本环境仍无 shell/Python 入口。下面所有结论来自阅读代码推演。你邮件中“上轮已实测通过”的是你那侧的运行结果，我无法复现。

**一、转向后加速 0.2 秒**

1. `config.py`
   - 新增 `POST_TURN_ACCEL_SECONDS = 0.2`、`TURN_ACTIONS`（四种转向）、`ACTION_DURATION_RULE_VERSION = 2`。
   - `FIXED_ACTION_DURATIONS["accelerate"]` 仍为 0.8。
   - 新增共享函数 `resolve_action_duration(action, previous_action)` 与 `action_frames(duration)`。
2. 三个后端（`fixed_mgba_env.py`、`enviroment.py`、`retro_env.py`）
   - 新增 `self._last_executed_action`，在 `__init__` 与 `reset()` 里清空。
   - 时长在强制起步替换**之后**才解析，只在实际执行加速且上一实际动作为转向时取 0.2 秒。
   - 成功执行后才写入历史；`info` 新增 `requested_frames`、`previous_action`，fixedmgba 另有 `frames_executed`。
3. 日志
   - `train_ppo.py` 的动作名标签改为只含动作名，不再拼 `:0.80s`，实际时长单列记录；否则每步加速都会显示成 0.8 秒。
   - PPO 训练与评估日志新增 `requested_frames`、`frames_executed`、`previous_action`。
4. checkpoint
   - PPO 与 DQN 的元数据写入 `action_duration_rule_version` 和 `post_turn_accel_seconds`。
   - PPO 正式续训与 `evaluate_ppo.py` 发现规则版本不同时直接报错，而不是拿旧时长规则去评分。

帧数推演：`round(0.2 × 59.7275) = 12`、`round(0.6 × 59.7275) = 36`、`round(0.8 × 59.7275) = 48`。这是纯算术，**实际按键是否真的保持了 12 帧需要在 mGBA 上验证**。

**二、三圈完赛被课程记成失败**

新增模块 `curriculum.py`，PPO 与 DQN 共用：

1. `phase` 分为 `checkpoint` 与 `full_race`。掌握 84 后进入全程阶段，`target` 变为 `None`，环境据此关闭检查点提前终止。
2. `is_success()`：`reason == "finish"` 直接计成功；全程阶段其他情况一律不算；检查点阶段只有`终止且达标`才算成功，截断永不算（即使同一步进度越过了阈值）。
3. `record()` 负责连续成功/失败计数、晋级、回退；全程阶段只计数，不产生新数值目标。
4. `to_extra()` / `restore()`：保存和恢复 `curriculum_phase`、target、floor、两个计数。旧 checkpoint 缺计数从 0 开始；目标 88 映射为全程阶段。
5. `train_ppo.py` 与 `train.py` 的课程分支全部改调该模块，删掉了原来内联的晋级/回退代码。

同时修复了原实现的一个顺序错误：晋级和回退都是先保存、后清零计数，导致 checkpoint 里存的是刚满的 3。现在先归零再保存。

**三、入口补齐（部分完成）**

- PPO `--episodes`：达到上限时不再直接 break，改为先对非空缓冲区做 GAE 与更新，再保存并退出。
- DQN：日志新增 `grad_updates`（累计梯度更新次数）与 `replay_size`（回放池大小），因为课程切换会清空回放池。

**未完成的部分（需要如实说明）**

1. 示教语义映射**未做**。`demonstration.py` 仍只检查编号是否落在 0–17，无法发现“编号合法但动作含义已变”。按动作名与按键语义重映射、旧编号单独统计、BC 移交前后输出一致性验证都没有实现。
2. DAgger 每步只提交一次历史的改动**未做**。
3. `evaluate.py`（DQN）尚未加入动作时长规则版本校验，只有 PPO 侧加了。

**新增离线测试（均未运行）**

- `test_post_turn_accel_duration`：验收你给的五种序列，以及 12/36/48 帧。
- `test_curriculum_full_race_phase`：掌握 84 → 全程阶段 → 三次 finish 全计成功；进度 87 但无 finish 信号时不计成功；截断即使越阈也不算；重启后仍在全程；旧 88 映射为全程。
- `test_curriculum_streak_resume`：目标 8、两次成功后保存，恢复再成功一次升到 12。
- 修正了 `test_curriculum_checkpoint_round_trip`：新行为下从零训练的目标是 4 而不是 None。

**最先要验证的三个结果**

1. 转向后第一次加速请求 **12 帧**，下一次直线加速恢复 **48 帧**。
2. 正式完赛在课程中**一定计为成功**，不再回退到 84。
3. 这两种情况在“进度 87、finish 尚未出现”时**不提前计成功**。

命令：

```powershell
cd ReinforceLearning\src
python -m py_compile config.py curriculum.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py agent.py rl_review_test.py
python rl_review_test.py
python ppo_test.py
python dqn_test.py
```

**需要真实 mGBA 才能做的部分**（本次未交付）

1. 按键开始帧/释放帧/遥测帧/截图帧四者对同一决策边界的验证，以及 12 帧是否真保持了 12 帧。
2. 同一存档重放与人为延迟重放的对比日志。
3. 受限人工驾驶入口与三圈可达性结论。
4. PPO/DQN 各 1,000 步真实短训练、真实 checkpoint 评估与后续长训练。

#### 反向即终止与全正奖励（2026-11-28）

**背景**：500 步 PPO 确定性策略塔缩到只会倒车反打。原因是 `reward.py` 的旧豁免：车头反向时，只有 `reverse_left_turn` / `reverse_right_turn` 不扣 -20，其他动作都扣。于是“倒车反打”成了唯一不挨罚的动作，而 `MAX_BACKWARDS_DECISIONS=20` 又让它能很快结束回合。

**先纠正一个事实**：`isGoingBackwards` 的正常值是 **0/8**，反向值是 **16/24**（`BACKWARDS_THRESHOLD=15`），不是“8 或 16”。把 8 当反向、24 当正常两个都错。

**改动**

1. `config.py`
   - `TERMINATE_ON_BACKWARDS=True`、`BACKWARDS_TERMINATION_GRACE=1`、`BACKWARDS_TERMINATION_PENALTY=0.0`。
   - `REWARD_STEP_OFFSET=16.0`：每次决策奖励加该常量。-15 是单步最大罚项，所以 16 是保证非负的最小值。
2. `reward.py`（reference 分支）
   - 新增 `backwards_streak`，`reset()` 清零。
   - 反向连续到达 `GRACE` 次时直接 `terminated`，`reason="backwards_terminated"`，奖励为 0 + offset。原按动作豁免的代码不再决定成败。
   - 所有普通步和完赛步的返回值都加上 `REWARD_STEP_OFFSET`。
   - `info` 新增 `isGoingBackwards`（原始值）与 `backwards_streak`，便于对照屏幕警告复核 8 的含义。
3. `rl_review_test.py` 新增两个用例
   - `test_backwards_termination`：0/8 不终止；16/24 终止且奖励等于 offset。
   - `test_reward_steps_are_non_negative`：地形 + 撞墙同一情况下仍 ≥ 0。

**我主动指出的两个副作用**

1. ~~`GRACE=1` 时，两个倒车反打动作变成自杀键~~ —— **这条已被纠正，不成立**。倒车反打是 `down+B+左/右`（刹车倒车 + 转向），车头仍朝前，只是速度变负。终止只看朝向标志，所以倒车不会被终止。
2. 每步固定加分也会奖励“原地磨蹭”。一局约 430 次决策 × 16 ≈ 6900，而完赛 12000、三圈合计约 17000。若策略学会磨蹭而不是推进，先降 `REWARD_STEP_OFFSET`。

**本次修正（同日，用户指出）**

1. 我最初用 `is_direction_forward()` 判反向终止，但该函数包含 `signed_speed >= 0`，会把正常倒车（车头朝前、速度为负）当成反向并立即终止。已改为只看 `isGoingBackwards > BACKWARDS_THRESHOLD`。
2. 测试新增一例：`isGoingBackwards` 为 0/8 但 `speed=-240` 时**不得终止**，且反向罚仍照常发放。
3. 旧的按动作豁免（`action not in REVERSE_TURN_ACTIONS`）已彻底删除，即倒车也不再免罚。500 步塔缩的真正原因是“倒车反打能避开 -20 且能快速结束回合”。

**未执行**：本环境仍无执行入口，新增测试未运行。

#### 按“全正 + 朝向错误即终止”重调奖励尺度（2026-11-28）

**核对结果**：上一步的两条要求都只完成了一半。

1. offset 只加在两条返回路径上，`finished/aborted` 与 `too_many_wall_hits` 两条仍是原始和值。
2. 罚项仍为 `terrain=-15`、`backwards=-20`、`wall=-2`，同一帧叠加后 `16-35=-19`，不保证为正。
3. 时间罚 `-1.0/-0.5` 只在 `race_state==115`（Time Trial）触发，Race 模式报告 `113`，**从未生效过**。

**本次调整**

1. 罚项整体缩小：`wall=-0.5`、`terrain=-0.5`、`backwards=-0.5`、`time=-0.01`、`time_fast=-0.005`。
2. `REWARD_STEP_OFFSET` 16.0 → 2.0。最坏同时罚 `0.5+0.5+0.5+0.01=1.51`，`2.0-1.51=0.49>0`。
3. offset 补齐到 `finished/aborted` 与撞墙提前终止两条路径，现在四条返回路径一致。
4. 磨蹭风险大幅下降：430 次决策 × 2 = 860，远低于完赛 12000（旧值 16 时为 6900，危险）。
5. `test_reward_steps_are_non_negative` 改为从配置推导最坏情况，并断言 `offset × 430 < finish`。

**保留不变**：`TERMINATE_ON_BACKWARDS=True` + `GRACE=1`，只看 `isGoingBackwards > 15`，倒车反打不会被误杀；终止步只发 offset。

#### 改为纯正向奖励（2026-11-28）

**动机**：只要 return 里存在负项，就会产生“反正也拿不到更高奖励，不如掉头自杀”的局部最优。只要还有减法，“继续玩”就可能比“结束回合”更亏。

**改法**：罚分不再是减法，而是“拿不到奖励”。

1. `REFERENCE_REWARD` 的 `wall` / `terrain` / `time` / `time_fast` / `backwards` 全部设为 `0.0`（保留键名，日志仍会输出分量）。
2. `REWARD_STEP_OFFSET = 2.0` 保留，但含义变成“存活基础奖励”：让“继续驾驶”严格优于“结束回合”。全局约 860，远低于完赛 12000。
3. 好坏的区分完全靠正向奖励：只有真正推进（过门 +280、过圈 +800、完赛 +12000）才能拿到。
4. `test_reward_steps_are_non_negative` 升级为：
   - 断言 `REFERENCE_REWARD` 里没有任何负值；
   - 断言 `offset × 430 < finish`；
   - 遍历每步的每个 component，均 >= 0。
5. `test_backwards_termination` 更新：倒车不再扣分，但也拿不到任何前进奖励。

**副作用（需观察）**：失去撞墙/地形塑形后，策略可能长期在草地上慢慢蹭。它拿不到过门奖励，所以不会是最优解，但会在早期大量出现。若 500 步后确认，可选做法是把“安全行驶”改为**正向小奖励**（如每步 +0.05 奖励未撞墙），而不是恢复负罚。

**未执行**：全部改动仍未运行。

#### 罚项改为“拿不到正奖励”，并抬高原有正奖励（2026-11-28）

**问题**：上一版把罚项直接设为 `0.0`。这消除了自杀动机，但也失去了“差行为 vs 好行为”的区分度——撞墙和干净行驶拿到的奖励完全一样。

**改法**：罚项保留为 0，新增一个与之互补的**正值奖励**，同时把原有正奖励成倍抬高。

1. `REFERENCE_REWARD` 新增 `clean_step = 1.0`：同时满足“未撞墙 + 地形安全 + 朝向正常 + 非负速度”时发放。差行为不是被扣分，而是拿不到这份奖励。
2. 原有正奖励统一翻倍：
   - `checkpoint_numerator` 8700 → 17400（单门 400 → **800**）
   - `lap` 800 → **1600**
   - `finish` 12000 → **24000**
3. `REWARD_STEP_OFFSET` 保持 2.0。于是：
   - 干净步 = `2 + 1 = 3`
   - 撞墙/草地步 = `2`
   - 两者都是正，但差距 50%
4. `reward.py` 在撞墙检测之后计算 `clean_step`，并写入 `info["clean_step"]` 便于日志核查。
5. 测试新增两条不变式：
   - `REFERENCE_REWARD` 中不得出现负值；
   - `lap > 430 × (offset + clean_step)`，防止“磨蹭式干净圈”胜过“快速脏圈”。

**现在的量级**

| 事件 | 数值 |
|---|---|
| 每步存活 | +2.0 |
| 干净一步 | 额外 +1.0 |
| 过一个门 | +800 |
| 过一圈 | +1600 |
| 完赛 | +24000 |
| 撞墙 / 草地 / 倒车 / 时间 | 0（不扣，也拿不到 clean_step） |

整局干净步收益上限 `430 × 3 = 1290`，仍远低于单圈奖励 1600 与完赛 24000。

**未执行**：配置与测试已改，但无执行入口验证。

#### 罚项清零核对（2026-11-28）

**核对结论**：`REFERENCE_REWARD` 里 `wall` / `time` 已经是 `0.0`，但 `REWARD_WEIGHTS` 里还留着负值，其中 **`repeat_action = -0.5` 在 reference 模式下照样生效**——它在 `fixed_mgba_env.step()` 里被直接加到 reward，不经过奖励模式分支。这是唯一还在扣分的项。

**改动**：`REWARD_WEIGHTS` 全部负值归零。

| 键 | 旧 | 新 |
|---|---|---|
| `wall` | -2.0 | 0.0 |
| `terrain` | -0.25 | 0.0 |
| `time` | -0.25 | 0.0 |
| `backwards` | -25.0 | 0.0 |
| `backtrack` | -1.0 | 0.0 |
| `low_speed` | -0.2 | 0.0 |
| `repeat_action` | -0.5 | 0.0 |
| `no_progress` | -10.0 | 0.0 |
| `stuck` | -2.0 | 0.0 |

`test_reward_steps_are_non_negative` 新增断言：`REWARD_WEIGHTS` 不得含负值，防止切回 custom 模式时静默恢复自杀动机。

**副作用**：`repeat_action` 归零后，“连续同方向转向”不再受惩罚，只剩下动作掩码的硬限制（最多连续 3 次）。

#### 逆行检查提前到基线之前（2026-11-28）

**问题**：原来逆行检查放在 `if not self.seen_active:` 之后，而起跑前 `lap=2005` 让 progress 为 `None`，那一分支直接 `return`，于是停在起跑线前面朝反的车会先拿到一次 `race_started`，检查晚一步才生效。

**改动**：`_update_reference` 的执行顺序改为：

1. `ended` 早退
2. `previous is None` → baseline
3. 外部重置（generation / frame 倒退 / track / time 倒退）
4. 同一帧
5. 正式完赛 / abort
6. `race_state` 有效且 `time` 前进（否则 `not_racing_or_timer_stopped`）
7. **逆行检查（只看 `isGoingBackwards > 15`）** ← 提前到此处
8. `progress is None` 与首次基线建立
9. 其余奖励计算

**日志**：PPO 逐步日志新增 `isGoingBackwards` 与 `backwards_streak`，值取自 `info`，即奖励函数实际看到的值；另加 `clean_step`。

**新增测试** `test_backwards_before_baseline`：

- `lap=2005`、`time` 前进、`isGoingBackwards=16`、`speed=300` → 本步 `terminated=True`、`reason="backwards_terminated"`、奖励等于 offset。
- 同条件改为 `isGoingBackwards=8`、`speed=-240` → 不终止，`backwards_streak=0`（走 `not_racing_or_timer_stopped`，因为 prestart 无进度）。
- 已建立比赛的同一对情况行为一致。

**未执行**：本环境仍无执行入口。

#### 逆行漏判与“只会加速”修复（2026-11-28）

**一、起跑前逆行判定**

顺序已经是：早退 → baseline → 外部重置 → 同帧 → 完赛/abort → 比赛状态与计时前进 → **逆行检查** → 进度与基线。逆行检查现在覆盖 `lap=2005` 与首次读到 `lap=0` 的决策步，`backwards_streak` 只在此处累加一次。

新增记录：

1. “计时停止”仍记 `not_racing_or_timer_stopped`。
2. **“比赛已运行但仍在等起跑线”改记 `waiting_for_start_line`**，不再与前者混淆。
3. 固定帧环境的 20 步兜底改名 `backwards_decision_budget`，并加 `fallback_truncation=True`，与奖励层的 `backwards_terminated` 区分。

**二、取消无进度得分来源**

1. `REWARD_STEP_OFFSET` 2.0 → **0.0**：没有推进的一步得 0 分。
2. `REFERENCE_REWARD["clean_step"]` 1.0 → **0.0**：“未撞墙 + 朝向正常 + 速度非负”在 cp=0 爬行时也成立，不能作为得分来源。保留键名以便后续开关。
3. `REWARD_WEIGHTS["speed"]` 1.0 → **0.0**：速度正奖励同样可被直线爬行持续领取。
4. 新增 `REFERENCE_REWARD["no_progress_seconds"] = 20.0`：reference 模式接入长期无新进度截断。
   - 按模拟帧差累计，不按决策数（0.2 s 与 0.8 s 不等长）。
   - 每次超过本局历史最高有效进度就清零。
   - 超时返回 `truncated=True`、`reason="no_progress_timeout"`，沿用现有末状态 bootstrap。
5. 未加入“连续加速 N 次扣分”之类的规则。

**三、日志**

PPO 与评估逐步日志新增：`isGoingBackwards`、`backwards_streak`、`race_state`、`components`（全部分量，含终止步）、`fallback_truncation`、`legal_actions`、`free_decision`、`model_top_action`。

PPO 每局汇总新增：`free_decisions`、`free_accel_top`、`free_accel_top_ratio`、`reached_cp4`、`first_cp4_step`。`free_decision` 定义为“非强制起步且合法动作多于一个”，只有这些决策能反映真实选择。

**四、测试**

1. `test_backwards_before_baseline` 扩展：`lap=2005` + 方向 16/24 → 均立即终止；首次 `lap=0` 即逆行 → 终止且不是 `race_started`；方向 8 + 负速度 → 不终止，reason 为 `waiting_for_start_line`。
2. 新增 `test_reward_has_no_free_income`：安全、cp=0、速度波动地爬行若干步，每步奖励恒为 0，并在约 20 秒模拟时间后以 `no_progress_timeout` 截断。
3. 新增 `test_gate_credit_paid_once`：首次过 cp=4 只在那一笔得分，停留与反复进出均为 0。
4. 原跨圈、完赛、课程晋级、PPO 概率比测试保留。

**五、未完成（需真实环境）**

1. 用固定“全程只加速”基线回放，确认累计进度奖励为 0。
2. 受限人工驾驶回放通过 cp=4。
3. 以新目录从零训练 500 / 1,000 / 5,000 步并做确定性评估。

#### 起跑线奖励漏发（2026-11-28）

**问题**：`_consume_start_reward()` 只在 custom 分支被调用，默认的 `_update_reference` 从未调用它。过起跑线时 `progress` 从 `None` 变成 `0`，而 `reference_checkpoint_reward` 在 `progress <= best_progress` 时返回 0，所以**过线得 0 分**。这是 agent 必须学会的第一个动作，却没有任何梯度。

**改动**

1. `REFERENCE_REWARD` 新增 `"start": 200.0`：从 prestart 读数变为有效 `lap=0, cp=0` 时一次性发放。小于单门 800，重复过线无法刷分。
2. `_consume_start_reward(forward, amount=None)` 支持传入数值，custom 仍用 `REWARD_WEIGHTS["start"]`。
3. `_update_reference` 在计算进度奖励之前消费它，并清零 `no_progress_seconds`（过线属于真正的进度事件）。
4. 仍需方向正常才发放，`pending_start` 只在存在 prestart 读数时置位，直接从 `lap=0` 开始的回合不发放。

**测试**

- `test_reward_has_no_free_income`：过线第一步得 200，第二次过线得 0，之后爬行每步仍是 0 并 20 秒超时。
- `test_gate_credit_paid_once`：先消费起跑奖励，再单独验证 cp=4 只计一次。

**注意**：`start=200` 与单门 800 的比例是我选的，不是测出来的。若发现策略只反复冲线不走远，降低该值。

#### 反向惩罚 -100 与时间罚 -0.01（2026-11-28）

**改动**

1. `BACKWARDS_TERMINATION_PENALTY` 0.0 → **-100.0**。方向错误终止时，除了终止本身，再扣 100。这是唯一足够大的负值：让“掉头自杀”成为最坏结果，而不是逃避惩罚的出口。
2. `REFERENCE_REWARD["time"]` 0.0 → **-0.01**，`time_fast` → **-0.005**。

**顺带修复**：时间罚原本只在 `race_state == 115`（Time Trial）触发。当前任务是 Race 模式 `113`，所以这项从未生效，只改数值等于没改。已改为 `race_state in ACTIVE_RACE_STATES`，覆盖 113/115/81。

**测试调整**

1. `test_backwards_termination` / `test_backwards_before_baseline`：终止奖励期望改为 `-100 + offset = -100`。
2. `test_reward_has_no_free_income`：不再要求“无任何负值”，改为“只有时间项可以为负，且大于 -0.1”；爬行步断言 `reward <= 0`，累计 `total` 在 `(-5, 0]` 内。
3. `test_gate_credit_paid_once`：重复进出只断言“不再有正收益”，允许极小时间负值。

**现在的得分表**

| 事件 | 分数 |
|---|---|
| 过起跑线（一次性） | +200 |
| 过一个门 | +800 |
| 过一圈 | +1600 |
| 完赛 | +24000 |
| 每 50 游戏时间单位 | -0.01 |
| 方向错误终止 | **-100** |
| 其他 | 0 |

**未执行**：本环境仍无执行入口。

#### 课程达标奖励与日志一致性（2026-11-28）

**问题（两层）**

1. 过 cp=4 立即终止是对的（课程设计），但那一步只把 `CURRICULUM_TARGET_REWARD` 加进了 `reward`，**没有加进 `components`**，所以按 components 核对时看不到这笔分。
2. 原值 `20.0` 相对单门 800 太小，策略无法区分它与噪声。

**改动**

1. `CURRICULUM_TARGET_REWARD` 20.0 → **500.0**。达标是整阶段的目标，量级取单门的一半以上。
2. 三个后端（`fixed_mgba_env.py`、`enviroment.py`、`retro_env.py`）在达标分支都把该值写入 `components["curriculum"]`，并保留 `curriculum_reward`。
3. 恢复“终止步 component 之和 == reward”这个不变式。

**现在过 cp=4 那一步的得分**

| 分量 | 值 |
|---|---|
| `progress`（门奖励） | 800 |
| `curriculum`（达标） | 500 |
| 合计 | 1300 |

**未执行**：无执行入口，未运行。`curriculum` 是环境层加的，现有离线测试不覆盖环境层，需用真实日志核对 `sum(components) == reward`。

#### 转向时长减半 0.6 → 0.3（2026-11-28）

**实测依据**（`ppo_train` 日志，43 局 `backwards_terminated` 中可回期的 18 次）：

- 前一步动作：`turn_left` / `turn_right` 共 11 次，`accelerate` 2 次，`reverse_left_turn` 2 次。
- 前一步 `isGoingBackwards` 全部为 **0**（朝向仍正常）。
- 前一步速度分布 92–442。

结论：不是撞墙打转，是**一次 0.6 秒转向直接转过头**，把车开成反向。

**改动**

1. `FIXED_ACTION_DURATIONS` 四种转向 0.6 → **0.3**（`ACCELERATE` 仍 0.8，转向后加速仍 0.2）。
2. `ACTION_DURATION_RULE_VERSION` 2 → **3**，旧 checkpoint 在续训和评估时会被拒绝。
3. 帧数：转向 `18`，加速 `48`，转向后加速 `12`。
4. `rl_review_test.py` 的时长用例改为从配置推导，不再硬编码 0.6/36。

**双动作混合评估：已按用户要求撤回**

曾短暂实现 `--blend-top2` / `--blend-coeff` 以及三个后端的 `duration_scale` 参数，已全部删除，评估回到纯 argmax。

**未执行**：无执行入口。

#### `BACKWARDS_TERMINATION_GRACE` 1 → 3（2026-11-28）

**依据**：18 次可回溯的 `backwards_terminated` 中，前一步是普通转向的 11 次、倒车反打 2 次（其中一次速度已为 -240），而前一步 `isGoingBackwards` **全部为 0**。说明 `isGoingBackwards` 在急转和倒车时会瞬时跳到 16/24，单帧不足以证明车真的开反了。

**改动**

1. `BACKWARDS_TERMINATION_GRACE` 1 → **3**。连续 3 次决策（约 1–2 秒）为反向才终止；单帧抖动不再致死。
2. 终止条件本身不变：只看 `isGoingBackwards > 15`，不看速度。
3. `-100` 终止惩罚不变，只在真正终止那步发放一次。
4. 测试改为按 `grace` 循环：前置的 `grace-1` 步必须存活且 `backwards_streak` 递增，第 `grace` 步才终止；新增“单帧反向不终止”与“恢复正向清零 streak”两例。

**预期**：倒车动作不再必定自杀，普通转向的瞬时抖动不再结束回合，回合步数应明显变长。

**仍待解决**：`free_accel_ratio = 1.0` 的根因是训练中几乎没有过门样本，需等反向致死率降下来后重测。

#### 观测增加标量输入（2026-11-28）

**依据**：用户人工验证确认，用 agent 同样的五个动作、0.3 秒转向可以正常过弯。所以动作接口没问题，瓶颈在**模型看不到速度和进度**：单帧灰度图里静止和 800 速度几乎一样，`max_frames` 还丢掉了帧间顺序。

**新增 6 维标量**（`config.OBSERVATION_FEATURE_NAMES`）

| 维度 | 归一化 |
|---|---|
| `speed` | 有符号速度 / 1200，截到 [-1, 2] |
| `heading` | `isGoingBackwards` / 24 |
| `progress` | 门进度 / 87 |
| `lap` | 圈数 / 3（prestart 的 2005 视为 0） |
| `time` | 游戏计时 / 18000 |
| `no_progress` | 停滞秒数 / 20 |

**改动**

1. `config.py`：`OBSERVATION_FEATURE_NAMES`、`OBSERVATION_FEATURE_DIM = 6`、`SPEED_NORM`、`TIME_NORM`、`MAX_RACE_PROGRESS = 87`。
2. `observation.py`：`observation_features(state, progress, no_progress_seconds)`。
3. `reward.py`：`RewardCalculator.features(state)`，直接读自己的 tracker 与停滞计时。
4. `ppo_agent.py`：
   - `PPOActorCritic` 新增 `feature_dim`，`shared` 第一层输入宽度 = 视觉 + 动作历史 + 6。
   - `forward` / `separate_logits` / `evaluate_actions` 新增 `features` 参数。
   - `PPORolloutBuffer` 存 `features`，`tensors()` 一并返回。
   - `act` / `value` / `store` 新增 `features`。
   - checkpoint 写入 `observation_feature_dim` 与名称；尺寸不匹配时报错而非静默运行。
5. 三个后端 `reset()` 设置 `last_features`，`step()` 写入 `info["features"]`。
6. `train_ppo.py` / `evaluate_ppo.py` 在每个决策传 `features`；续训与评估校验特征维度。
7. `ppo_test.py` 的旧 checkpoint 扩维切片同步减去 `feature_dim`。

**新增测试**

- `test_observation_features`：速度、朝向、进度、prestart 圈数、停滞分均正确编码。
- `test_ppo_uses_features`：不同标量输入会改变动作分布；缓冲区能存回同一向量。

**影响**：网络首层宽度变化，**所有旧 PPO checkpoint 不可续训**，必须从零。DQN 的 `QNetwork` 本次未改。

#### 撞墙改为 -5（2026-11-28）

**诊断数据**：16 次 `backwards_terminated` 中，前 3 步内发生过撞墙的有 **13 次**，峰值速度集中在 80–400（仅一次 554）。低速贴墙 → 撞墙 → 打滑掉头 → 反向终止。

**根因**：为“全正奖励”把 `wall` 和 `clean_step` 都设成 0 后，撞墙完全免费。策略只知道“别反向”，不知道“撞墙会导向反向”。

**改动**

- `REFERENCE_REWARD["wall"]` 0.0 → **-5.0**。每发生一次新的碰撞上升沿扣 5 分，**不终止回合**。
- 保留 `clean_step = 0.0`：改为正值会让原地爬行也得分，违背“无进度不得分”原则。
- 曾短暂考虑 `TERMINATE_ON_WALL`，已撤回。

**量级关系**：撞墙 -5，反向终止 -100，单门 +560。所以“撞墙”比“反向”轻得多，不会诱导策略主动撞墙了结回合——撞墙本来就不结束回合。

**新增测试** `test_wall_costs_five_per_collision`：首次上升沿 -5，持续接触不再扣，`terminated=False`。

**已知限制**：`reference_wall_event` 仍要求 `boosting == 0` 且速度 < 600，两者同时成立才计为一次碰撞。高速撞墙可能漏计。

#### `GRACE` 3 → 10，并停止 500 步循环（2026-11-28）

**数据**：撞墙扣分生效后（`wall_events = 49`，约 2.5 次/局），`backwards_terminated` 仍为 20/21，`max_progress = 0`，`mean_steps = 23.8`。

**两个结论**

1. **扣分不是瓶颈，恢复时间才是。** 16 次反向终止中 13 次前 3 步内撞墙。撞墙后车会打滑，把车头转回赛道需要多于 3 个决策，而 `grace=3` 在恢复完成前就结束了回合。
2. **500 步不足以判断学习。** 500 步 = 4 次 rollout 更新 ≈ 64 个梯度步。训练日志 `entropy=1.055`（五个合法动作最大熵 `ln(5)=1.61`），策略仍接近均匀随机。

**改动**

- `BACKWARDS_TERMINATION_GRACE` 3 → **10**（约 3–6 秒连续反向）。仍只看 `isGoingBackwards > 15`，不看速度。
- 撞墙 -5 保留不变。

**下一轮训练改用 5,000 步**，而不是 500。理由：5,000 步 ≈ 39 次 rollout 更新 ≈ 620 个梯度步，才刚进入能看出趋势的量级。

#### 5000 步结果与网络容量诊断（2026-11-28）

**5,000 步结果**（`ppo_grace10_5k`）

| 指标 | 500 步 | 5,000 步 |
|---|---|---|
| episodes | 20 | 171 |
| `target_cp_reached` | 1 | **11** |
| `no_progress_timeout` | 1–3 | 57 |
| `backwards_terminated` | 20/21 | 102/171 |
| entropy | 1.055 平 | 1.163 → **0.919** |
| `max_progress` | 4 | 4 |

entropy 下降、cp=4 达成次数上升，说明梯度确实在推策略。

**但确定性策略仍 100% 加速。**

**根因：参数量与样本量错配**

```
Conv(1→32,8,4)  160×240 → 39×59×32
Conv(32→64,4,2)         → 18×28×64
Conv(64→64,3,1)         → 16×26×64
Flatten                 → 26,624
Linear(26624+18+6 → 512) → 13.6M 参数
```

**1360 万参数，5000 个 transition。** 在这个比例下网络只能拟合一个与状态无关的动作偏置，argmax 永远不会换动作。这解释了为什么加速度输入、改六轮奖励都没有改变 “永远加速”。

**改动**

`PPOActorCritic.features` 在 Flatten 前加 `AdaptiveAvgPool2d((6, 8))`：

- 展平维度 26,624 → **3,072**
- 首层参数 13.6M → **约 1.6M**（降 8.5 倍）
- 保留粗粒度空间布局

**影响**：所有旧 checkpoint 不可加载（尺寸校验会报错），必须从零。

**未改**：DQN 的 `QNetwork` 是同样的结构，存在同样问题，待确认后再改。

**吞吐限制**：`loop_hz ≈ 1.05`，即每决策约 1 秒。30,000 步约需 8 小时。主因是每步都要 mGBA 写一张 PNG 截图。

## 2026-12-09｜Workspace agent 交接：在第二台电脑复�?v8 �?Stage 4 Combined

**状态：已本机执行（替代起点）�?* 本轮交付�?Windows/mGBA 的两组配对回放，共四局：① 同一起点的正常三圈，�?同一自动扰动案例。每组都�?v8 �?Combined。原机受控起点存档与逐局日志不可得，本机使用本地 `mgba_start.state`（SHA-256 `a1d532bb88a45db71981f751734fa6823b575262fb7ce2a2ab34b25f279ec5db`）作为替代起点，结论限定为本机同起点对比。证据根目录：`E:\exchange-epfl\Machine_Learning\cross_pc_repro\Project2\SupervisedLearning\log\cross_pc\20261209_181656`�?

### 1. 用哪份代码、哪两个模型

- 评估入口�?`Project2/SupervisedLearning/baseline_eval.py`。使用组内仓�?`post-train` 分支的固定提�?`0e96bf8e33749433b88550903620fd87976540dd`。当前项目如缺该入口，另建独立检出目录，从固定提交运行。保留原工作区的笔记、存档和 v8。已�?`drive.py` 适合观看驾驶；配对评分使用上述评估入口�?
- 在独立检出的 `Project2/SupervisedLearning/` 中运�?`python baseline_eval.py --help`，并�?`Get-FileHash -Algorithm SHA256 .\checkpoints\bc_model_v8.pt, .\checkpoints\bc_stage4_combined.pt` 核对下表。如检出文件为 LFS 指针或校验不符，先取得实际权重�?
- [固定提交](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/0e96bf8e33749433b88550903620fd87976540dd) · [Stage 4 最终报告](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/0e96bf8e33749433b88550903620fd87976540dd/Project2/SupervisedLearning/stage4/FINAL_REPORT.md) · [配对口径室��](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/0e96bf8e33749433b88550903620fd87976540dd/Project2/SupervisedLearning/stage4/COMPARABILITY_AUDIT.md)

| 模型 | 文件�?| SHA-256 |
|---|---|---|
| 基线 | `bc_model_v8.pt` | `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d` |
| 纠偏候�?| `bc_stage4_combined.pt` | `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2` |

**组员报告，仅供对照�?* 相同 20 个无扰动起点，两模型�?20/20 正式完赛，用时中位数分别�?235.5 秒和 158.1 秒，Combined �?19 个起点更快，两者名次均显示�?8。封存测试中双方均可评分�?3 例，v8 恢复 0/3，Combined 恢复 3/3。单机四局只检验指定案例能否重现；不要求正常单局跑出上述中位数�?

### 2. 开跑前锁定起点和案�?

- **正常�?*：�?Peach Circuit、Race 模式、三圈、固定起点。优先采用组员原始正常评估的一份起点存档及�?SHA-256。若只能使用本机标准存档，记录其哈希，结论限定为“本机同起点对比”�?
- **扰动�?*：优先核�?`test_right_a_18_f5400`。固定提交自带的 `evaluation_cases_stage1_4.json` 将其定义为相对恢复存档的�?5400 帧注�?`Right+A`（mask 17），持续 18 帧。请从组员原始逐局 manifest、summary 或日志找�?*该例两模型各自结果、实际起点存档及哈希、案例配置、校准文件及运行参数**。报告中给出�?Combined 恢复时间�?113 帧，可作核对。若实际封存配置与仓库示例不同，使用原评估配置�?
- 固定提交可见案例定义及校准文件；受控起点的二进制存档和逐局原始日志需在本地或组内取得。缺原始材料时，先完成正常组；扰动组也可在同一本地存档做两模型配对，但应标记为“替代起点”，保留精�复现的缺项。若改选别例，应先根据原始日志确认它属于“v8 失败�?Combined 成功”，并记录选例依据�?
- 记录 Windows、Python/PyTorch、mGBA 版本、设备、代码提交、赛�?模式、存档哈希及案例/校准文件哈希。统一解码�?.3 秒转向限制、桥接端口和终止/评分配置。使用项目已有可�?ROM �?mGBA；每局重新加载该组同一存档，从相同边界开始，两模型顺序运行。扰动通过案例脚本注入�?

### 3. 执行四局（PowerShell�?

从固定提交的 `Project2/SupervisedLearning/` 运行。先把下面两条存档路径改成第 2 节核实的实际位置；若有原始案�?校准文件，同样替换对应路径。示例使�?CUDA，若本机�?CPU，两模型都用 CPU 并记录。每次重新执行这一批时使用新的批次目录，保留此前失败的尝试�?

```powershell
$normalState = (Resolve-Path '正常组实际起�?state' -ErrorAction Stop).Path
$caseState = (Resolve-Path '扰动组实际起�?state' -ErrorAction Stop).Path
$caseFile = (Resolve-Path '.\evaluation_cases_stage1_4.json' -ErrorAction Stop).Path
$calibration = (Resolve-Path '.\evaluation_calibration.json' -ErrorAction Stop).Path
$caseId = 'test_right_a_18_f5400'
$outputRoot = Join-Path '.\log\cross_pc' (Get-Date -Format 'yyyyMMdd_HHmmss')
$shared = @('--device','cuda','--max-steer-seconds','0.3','--calibration',$calibration,'--output-root',$outputRoot)
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_model_v8.pt --state $normalState --run-id normal_v8
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_stage4_combined.pt --state $normalState --run-id normal_combined
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_model_v8.pt --state $caseState --cases $caseFile --case-id $caseId --run-id perturb_v8
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_stage4_combined.pt --state $caseState --cases $caseFile --case-id $caseId --run-id perturb_combined
```

逐条运行并检查输出。Windows 按入口提示加载本次生成的 mGBA Lua 桥接，�认模拟器在运行、可以从指定存档复位；若案例 JSON 自带 `state_path`，入口会优先使用它，须核�?*最终运�?manifest 的存档哈�?*。桥接中断或复位失败时，保留错误日志，修复后以新 run ID 重跑受影响局�?

### 4. 如何验收和回�?

- **正常驾驶**：保存每局 summary、事件日志和结算画面；记录正式完赛信号、游戏内用时、原始名欰��换算名次和 HUD/结算名次。将 `lap=3` 与正式结算分开记录。过去人工看到的第五名与报告的第八名均需用本次画面核对；若读数不一致，同时保留两种读数。游戏计时和程序墙钟时间分列�?
- **纠偏**：记录案�?ID、请�?实际注入帧、实际持续帧数、释放帧、是否可评分、恢复判定与恢复耗时（帧）、下一道门和最终完赛。沿用原案例的判定窗口、地形及过门规则。保留从注入前到恢复/超时的截图或片段。未触发、已触发但不可评分、可评分失败、成功分别记录；最终完赛不能替代恢复成功�?
- **交付**：在本节表内填四行本机结果，链接到每局 manifest、summary、事件日志与截图所在目录；另记执行日期、设备、实际命令、存档是否与原机同哈希及任何配置差异。两模型起点不同或只有一方可评分时，该组比较记为“无法判定”。若双方均可评分而结果不同于原报告，填写“未复现”及两机首次可�认的差异，不筛掉失败重试�?

| 本机运行 | 存档哈希 / 案例 | 正式完赛 / 游戏用时 | 结算名次 / 遥测名次 | 注入、可评分、恢复结果及帧数 | 证据目录 |
|---|---|---|---|---|---|
| 正常 · v8 | `a1d532bb…ec5db`（本地替代） | �?/ 282.1 s | 8 / 7 | 无扰�?| `log\cross_pc\20261209_181656\normal_v8` |
| 正常 · Combined | `a1d532bb…ec5db`（本地替代） | �?/ 114.8 s | 8 / 7 | 无扰�?| `log\cross_pc\20261209_181656\normal_combined` |
| 扰动 · v8 | `a1d532bb…ec5db` / `test_right_a_18_f5400` | �?/ 158.8 s | 8 / 7 | 已触发、可评分、恢复成�?360 �?| `log\cross_pc\20261209_181656\perturb_v8` |
| 扰动 · Combined | `a1d532bb…ec5db` / `test_right_a_18_f5400` | �?/ 116.0 s | 8 / 7 | 已触发、可评分、恢复成�?161 �?| `log\cross_pc\20261209_181656\perturb_combined` |

**本机结论（已执行�?*：两模型在本地替代起点均正式完赛，名次均为第 8，Combined 正常用时更短�?14.8 s vs 282.1 s）。指定扰�?`test_right_a_18_f5400` 下双方均可评分且都恢复成功（v8 360 帧、Combined 161 帧），因�?*未复�?*原报告“v8 失败、Combined 成功”；原因是替代起点与原机恢复存档不同，注入落点不同。名次与画面一致。本机替代起点下 Combined 仍优�?v8（恢复更快、完赛更快），但不构成对原结论的精�复现，需原机恢复存档后才能验证；当前不足以据此否决保�?Combined �?V9 恢复候选，也未证实�?

本机环境与命令：commit `0e96bf8e33749433b88550903620fd87976540dd`；Windows-10-10.0.26300；统一解码�?.3 s 转向限制、端�?8765；正常组与扰动组均用同一 `mgba_start.state`；案例与校准来自固定提交。命令与逐局 manifest/summary/events/screenshots 见批目录 `log\cross_pc\20261209_181656`�?

另：已尝试“不使用本机存档”，当前无法完成——固定提交仓库未提交任何 `.state`/`.ss0` 文件，原机的父起�?`mgba_race8_native.state`（或 `mgba_start.ss0`）、`test_right_a_18_f5400` 对应受控起点�?`eval_states_race8_manifest.json` 均需向组员索取。故本机结论为“替代起点、未复现”；待取得原存档后按同一命令重跑四局，再作最终判定�?

## 2026-12-10???????????PreMetrics ???

?? `PreMetrics.md` ? `PredictionModel.md` ????????? + ?? ? ? 1 ??????????1 ?????? 59.7275 FPS ?? `H = 60` ??? 1.005 s??

### ????

- `SupervisedLearning/src/predictor.py`?`FramePredictor`????? U-Net???????????????`encode_mask`?`predict_1s`?checkpoint ???
- `SupervisedLearning/src/predict_dataset.py`??????????????
- `SupervisedLearning/predict_collect.py`?????????? A / A+Left / A+Right ? 60 ??????????????
- `SupervisedLearning/predict_train.py`???? L1 + ?? L1 ?????? MAE ?????
- `SupervisedLearning/predict_demo.py`??? + ?? ? ??? BMP?
- `SupervisedLearning/predict_extract.py`?????????? 1 ?????? `approx=1`??

### ?? v8 ?????????

`predict_extract.py` ? `demonstrations/` ????????????? ? [60, 70]???? 1 s?????

- ? 284 ??`run_01?12` ? `recovery_01?07`???? `demonstrations/pairs_approx`?
- ????? `held_updates` ? `approx=1`??????? t?t+60????? PreMetrics ?????

### ????sigmoid ???????

- 8 ??284 ???? MAE 23.6??? 24.0?0?255 ???????????? 18.1?
- ????????????L1 ????????????????????????????
- ????? `tmp/predictor_demo.bmp`????????? v2 ????????

### ???????? + ????

- ?? `FramePredictor`?`prediction = clamp(image_t + delta)`?`delta = (sigmoid(out) - 0.5)`????????????????? = L1 + 0.2 ? ?????? L1?
- ???? 8 ???? MAE 17.84??? 18.15????? 18.14????? ?? 32.41??? 32.41????? 32.62?
- ???????????????????????????????????????MAE ???????????????????
- ???`tmp/predictor_demo_v2.bmp`?checkpoint `checkpoints/frame_predictor.pt`??? `log/predict_train_20261210_115839.json`?

### ????????

- ????? 8 ???????`held_updates` ???? 60?70????? 60?????????????????
- ?? MAE ??????????????????????????PreMetrics ??????? V8 ????/??????????????????
- ????? `predict_collect.py` ????????? A / A+Left / A+Right ???? t?t+60 ???????????????????? PreMetrics ????/?? MAE?SSIM?V8 ????????????????????????? GAN?

## 2026-12-11｜下�?agent 执行任务：精�?60 帧预测与独立比赛验收

**状态：待执行�?* 本轮要回答一个问题：给定一张当前灰度图和一个持续按键，预测出的�?60 帧画面，能否比直接复制当前画面更早给出与真实未来画面一致的 V8 转向建议？使用本地已有的采集、训练代码和冻结�?V8。旧实验�?284 组样本是近似配对�?4 条测试样本上模型全图 MAE �?18.15，复制当前帧�?18.14。这个数字只作旧实验记录。[旧训练日志](../SupervisedLearning/log/predict_train_20261210_115839.json)

1. **建立本轮实验目录�?* �?`SupervisedLearning/` 下为本轮样本、权重和日志选择新路径。记录代码版本、模拟器版本、存档哈希、V8 权重哈希和随机种子。保留旧�?`frame_predictor.pt`；训练时显式指定新数据目录与输出文件。先确认 mGBA 能从一份正在驾驶的 Peach Circuit 存档复位�?

2. **核实并修正采集时序�?* 本地 `predict_collect.py` 分开读取截图和帧号，当前 `held_updates` 来自两次帧号相减，且同一存档的各动作被写成不�?`anchor_id`。优先复�?`prediction` 分支已有的精确采集桥接与校验。由模拟器在起点和终点各自的帧边界缓存截图和帧号，记录这 60 次更新实际生效的按键。为同一存档的分支共�?`parent_race_id` �?`anchor_id`，以动作及重复编号区分记录。剔除中途换键、跨复位、提前完赛、帧差异常或缺图的配对，并记录原因�?

3. **先交一个可重放的小样�?* 从同一入弯存档分别�?`A`、`A+Left`、`A+Right` �?60 帧，再从相同存档重复一�?`A`，这次人为延�?Python 读取。保存起点图、三张真实未来图、重复分支的终点图和帧日志。通过条件：各分支起点图一致，每条记录的目标帧恰为 `t+60`，实际按键覆盖全�?60 次更新，重复分支的终点图一致。失败时先定位复位、按键或截图的首个差异，再重跑本步�?

4. **按整场比赛划分，再扩采�?* 建议首轮�?6 场独立比赛，预先分为 2 场训练�? 场验证�? 场测试；每场先以�?40 个不同起点为采集目标，覆盖直道、左弯、右弯和偏航。每个起点生成三个动作分支，重复校验分支只计一欰��输出比赛、存档、分支和集合清单，核查重复轨迹与存档；同一比赛的各圈、同一存档派生的全部分支均进入同一集合。旧�?`approx=1` 样本单独存放�?

5. **训练一个预先�定的模型�?* �?`predict_train.py` 和现有残差预测器，沿用像�?L1 �?0.2 倍梯度损失，建议固定 seed 2026、batch 16、学习率 0.0002，上�?40 epochs。�认训练器读取步骤 4 的整场划分；若当前按采集批次�?`run_id` 自动拆分，先接入已保存的比赛清单。用验证集选定 checkpoint 后锁定权重和配置，记录实际命令、最佳轮次和训练日志�?

6. **在留出比赛验收�?* 对同一条样本，把当前图、预测未来图和真实未来图送入同一个冻�?V8，以最后一个输出作参照。逐场列出复制当前帧与预测器的左转一致率、右转一致率、各自正确数/总数、漏转数，以及固定赛道区�?MAE�?�?55）。某方向无样本时�?N/A。再对每个起点，用同一区域 MAE 将每张预测图与三张真实分支图匹配，报告正确数、总数和平局数；需要判断按键带来的增益时，增加同结构、同预算、只看图的对照。测试结果只作最终评分。[完整指标与混淆矩阵口径](PreMetrics.md)

7. **回填结果，结束本轮�?* 在本节下追加执行日期、代码版本、运行命令、数据划分清单、checkpoint、三分支对照图、逐样本表及逐场汇总的路径。分别说明预测图比复制当前帧多判对或少判对了多少次左转和右转，以及三种按键的未来能否被区分。若只完成采集或结果持平，照实写明已验证到哪一步；测试集上的结果无论正负都要保留�?

## 2026-12-12｜开源仓库调研：视觉识别 + 语音播报

**目的�?* 对比四个 EPFL Mario Kart 开源仓库，回答哪个完成了完整视觉识别与语音播报，并记录其实现方式。仓库克隆在 `C:\Users\43057\AppData\Local\Temp\opencode\mariorepos\`（临时目录，不随项目提交）�?

### 结论

- **`mario-KaRRt`**：四个中最完整，端到端实现“视觉识�?�?规则决策 �?语音播报”，并包含闭环评估�?
- **`Squad1`**：也实现了“截�?�?方向分类 �?语音提示”，链路完整但模型和规则更简单�?
- **`AutoMario`**：NES《Super Mario Bros》的 A3C/A3G 强化学习，不�?Mario Kart，也没有语音�?
- **`BlindKart`**：N64《Mario Kart 64》的 TensorKart 式模仿学习，画面 �?�?�?右，无语音�?

### mario-KaRRt 的实�?

1. **模拟器与采集**：stable-retro �?SNES《Super Mario Kart》，模拟器�定性可回放。录制只存每帧按键、RAM 变量和校验和，不存视频；之后�?15 Hz（每 4 帧）用�定性模拟器重新渲染画面。提�?15 杤���?Time Trial 起点，人类和 bot 均可采集�?
2. **标签�?RAM 生成**：每杤��道先�?RAM 自动驾驶生成参考线，把卡丁车投影到参考线，计�?8/16/32 格后的转弯类别�?�? 秒内是否有弯、是否逆行、路缘距离、回线方向、下一弯方向和角度等。HUD 计时区域遮掉；左右镜像增强；按整杤��道划分训�?验证/测试�?
3. **视觉模型**：M0 常量基线；M1 单帧�?CNN；M2 4 帧堆�?CNN；M3 CNN + GRU�? 帧历史）；M4 冻结 ImageNet ResNet18/MobileNetV3 编码器。多任务头分别预测转弯分类、角度、warning、逆行、路缘、回线方向、行为克隆等；类别加权、摄像头劣化增强；主指标�?`turn_class_16` macro-F1，并做留一赛道交叉验证�?
4. **规则决策**：模型或 RAM oracle 产生 `Perception`，`GuidancePolicy` 用显式规则处理优先级、连�?2 帧�认、冷却、避免左右冲突、每弯只报一次；输出固定词表 `WRONG_WAY`、`BACK_LEFT/RIGHT`、`NUDGE_LEFT/RIGHT`、`LEFT/RIGHT_NOW`、`LEFT/RIGHT_SOON`、`STRAIGHT`、`NICE`。NOW 约提�?1.3 秒（32 格视野）�?
5. **语音播报**：`smk/speech.py` �?token 转短语，�?macOS `say` �?Piper 预生成并缓存 WAV，`pygame` 播放；支持左右声像提示音，语音与提示音分通道。`scripts/live.py` 实时循环�?4 帧推理一次并播报，另有起跑、圈数、完赛时间播报；`scripts/benchmark_speech.py` 测合成延迟�?
6. **验收**：用只听语音、不看画面的模拟盲人驾驶员闭环测试，统计圈数、出界比例、逆行比例、每分钟语句数和语音延迟；对�?oracle 感知与视觉模型，量化识别误差对驾驶的影响�?

关键文件：`mario-KaRRt/README.md`、`docs/07_guidance.md`、`docs/08_live_copilot.md`、`docs/05_training.md`、`docs/03_labels.md`、`docs/04_dataset.md`、`smk/guidance.py`、`smk/speech.py`、`smk/oracle.py`、`smk/blind_driver.py`、`scripts/live.py`、`smk/models.py`、`smk/inference.py`�?

### Squad1 的实现（更简单）

- BizHawk �?SNES Mario Kart，Lua 把当前截图写�?`latest.txt`；Python �?ResNet18 读“当前帧 + 8 帧前的一帧”（6 通道），输出 5 类方�?`HARD_LEFT / LEFT / STRAIGHT / RIGHT / HARD_RIGHT`，外加转向角辅助任务�?
- 对连�?3 帧概率取平均，`Cues` 规则决定何时报、同一弯只报一欰��隔一段时间提醒；`make_voices.py` �?Windows 系统语音预生成每个角色的 WAV 并做左右声像，`assist.py` �?`winsound` 播放�?
- 相比 `mario-KaRRt`，缺少逆行/路缘/回线方向等多任务感知、显式规则层和闭环评估；但“截�?�?方向 �?语音”链路完整�?
- 关键文件：`Squad1/python/assist.py`、`Squad1/python/make_voices.py`、`Squad1/python/direction_model.py`、`Squad1/lua/assist.lua`、`Squad1/scripts/assist.ps1`�?

### 另外两个仓库

- `AutoMario`：A3C/A3G 强化学习，输�?NES《Super Mario Bros》画面直接学按键；不�?Mario Kart，无语音/TTS�?
- `BlindKart`：TensorKart 风格模仿学习，N64《Mario Kart 64》画�?�?�?�?右；重点是数据增强、手机拍摄鲁棒性和模型对比；无语音/TTS�?

**对本项目可借鉴的点�?* 若后续要在视觉预�?控制上加语音提示，可复用 `mario-KaRRt` 的分层结构（感知输出结构�?`Perception`，规则层单独负责“何时说、说什么”，TTS 只负责把 token 变语音），便于把冻结 V8 的转向输出映射成固定提示词；`Squad1` 的“当前帧 + 历史帧”输入和概率平滑/冷却逻辑可直接用于减少提示抖动�?

## 2026-12-12｜下�?agent 任务：单帧预测约一秒后的驾驶指�?

**目标与状态�?* 输入一张当前灰度图，输出人类示教者在约一秒后实际选择的三类指令：A、A+左、A+右。用途是提前语音提示，原 V8 继续承担当前动作控制。全程使用已经录好的数据。本节已完成源文件和训练组帧间隔初查；建集、训练、验收已完成，结果见本节末尾 [2026-12-12 执行结果](#2026-12-12执行结果单帧预测约一秒后的驾驶指令已完成)。本任务可以独立�?12 �?11 日的未来画面预测实验开展�?

### 1. 锁定数据与划�?

沿用 V8 checkpoint 记录的整场划分：训练 `run_01�?8`，验�?`run_09�?0`，最终评�?`run_11�?2`。从 `SupervisedLearning/demonstrations/` 读取原始 NPZ。首轮只用这 12 个常规驾驶文件；纠偏片段与近似图像配对单独存放。记录源文件�?V8 权重哈希、父比赛、帧号范围和每类数量。核查不同文件是否源自相同轨迹或复用了同一存档片段。另�?V8 及其初始化权�?V6 的数据来源；无法确认未见过时，将结论标为“既有记录留出评估”，说明可能重叠�?

### 2. 只在训练组选择全局 k

预设候选为整数 54�?6 帧（按项�?59.7275 FPS �?0.90�?.11 秒）。主实验使用可逐条核对的记录对：在同一杤��续轨迹中，若 `frame_numbers[j] - frame_numbers[i] == k`，且 j 的动作区间非空、`masks[j]` 属于三类，生�?`frames[i] �?masks[j]`。允许这段自然驾驶中途换键。起点图�?recorder 在登记动作起始帧前采集，因此 k �?*两条动作记录起始帧的间隔**，实际截图至目标按键的时间可能有偏差。保留此限制；不以固定数组行数、近邻补齐或复制标签凑样本�?

初查用的�?`run_01�?8`。下表是时间戳和目标按键滤��规则的候选数，尚未逐段剔除复位、完赛和重复轨迹�?

| k（帧�?| 54 | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 训练候选对 | 5 | 2 | 3,532 | 2,620 | 130 | 115 | 4 | 4 | 1,871 | **4,245** | 66 | 207 | 2 |

**首�?k=63，约 1.055 秒�?* 其中直行 2,504、左�?1,114、右�?627。执行步�?3 后在训练组重算上表，从三类均有覆盖的 k 中取有效对数最多者；平局时取�?60 最近者，再平局取较�?k。锁定一�?k 后对所有比赛统一应用，不根据测试准�率改 k。若研究“某帧持续生效的按键”，可另用区间覆盖定义；例如 k=59 �?6,397 个覆盖候选，而精确记录对只有 115 个。两种计数回答不同问题，分开报告�?

### 3. 建集与验�?

逐文件检查图像、按键、帧号数组长度，识别非单调帧号、复位、正式结束和记录中断，按连续比赛段配对。先用动作位表核实方向，当前文件�?1=A�?3=A+左�?7=A+右。目标不在三类的样本按原因计数。输出每对的比赛、行�?i/j、起止帧、k、当前及未来动作、集合；同一起点的重复记录只计一欰��每类抽 10 例，优先核查从直行开始转、换向、出弯回正时的起点图、目标图及邻近按键记录。若只有记录时序可验证，在报告中注明截图的实际曝光时刻未知�?

### 4. 跑基线，再训练一个候�?

对同一批当前图像，用冻�?V8 的当前动作输出预测人类未来动作，得到主要对照；另报总猜训练组多数类的成绩。复�?V8 权重，在新目录训练单独的前瞻分类器。输入仍�?`uint8[160,240]` 单帧，复用原有归一化、五个可训练层和三类动作映射。建议首轮用 Adam、学习率 0.0001、batch 64、按训练标签频次加权的交叉熵、seed 2026、上�?10 epochs。每轮记录验证集 macro-F1 和三类召回率，以验证 macro-F1 �?checkpoint，同分选较早轮欰��记录训练命令、权重来源、k 和实际配置。只分析未来指令，预测输出接语音预告，不立即作为自动驾驶按键执行�?

### 5. 在留出比赛判断它是否真正“提前�?

锁定权重后一欤���?`run_11�?2`，三个方法使用相同输入、标签和分母。逐场及汇总报告混淆矩阵、macro-F1、未来左�?右转召回率（正��?总数），以及未来为直行时误报转弯的比例。单�?*当前人类�?A、未来实际转�?*的样本，统计两种模型各自判对左、右的数量，以及新模型修正和新增的错误。画面相邻、窗口重叠，报告比赛数及独立入弯事件数；同一个弯的连续命中只算一次事件。若某场缺少一类，写明分母为零。回放叠加当前图、预测目标时间、当�?V8 输出、前瞻模型输出和未来真人按键�?

### 6. 交付与决�?

下游 agent 执行首轮训练及后续微调时，以[前瞻视觉模型训练与后训练目标书](FutureAction_Goal.md)为完整流程。新增普通续训对照与困难事件后训练，两轮候选锁定后共用一次最终��评�?

回填清洗�?k 扫描表、最�?k 及秒数、各集合/动作数量、数据清单、两个模型的标识、可复现命令、逐样本评估表和至少一组判�?判错的入弯片段。若前瞻模型在左右转入弯事件上均比当�?V8 多判对，且未来直行的误报率不升，可进入语音预告联调。若方向收益不一致或误报增加，列出交换了多少正�提示与误报，再决定是否接入。样本不足时报告证据边界；本轮不追加录制，也不以测试结果反复选择 k�?

## 2026-12-12｜执行结果：单帧预测约一秒后的驾驶指令（已完成）

**状态：** 已按 [FutureAction_Goal.md](FutureAction_Goal.md) 完成建集、第一轮前瞻模型、普通续训、困难事件后训练和一次封存测试。未新增录制；测试集只在全部 checkpoint 冻结后查看一次，没有用测试结果�?k、调阈值或重训。新增代码位�?`SupervisedLearning/future_build.py`、`future_train.py`、`future_eval.py`、`future_infer.py`、`src/future_action.py`�?

**环境与版本�?* 项目�?`E:\exchange-epfl\Machine_Learning\Project2`；训练环�?`D:\Anaconda\python.exe`，PyTorch 2.2.1，CUDA 可用；V8 权重 SHA256 `ed4c8257�?14726d`。数据清�?SHA256 `d7e07ee1�?5365f`，配对文�?SHA256 `6646daae�?54c6b`�?

### 1. 数据、划分与最�?k

沿用 V8 checkpoint 的整场划分：训练 `run_01�?8`、验�?`run_09�?0`、测�?`run_11�?2`。只�?12 个常规驾�?NPZ；`recovery_*`、`pairs_approx*` �?`old_corrections` 未进入监督数据。NPZ 没有父比赛字段，`run_id` 即录制标识；未发现重复轨迹组。V8 的初始化来源 V6 未能独立核实，因此本轮结论按“既有记录留出评估”报告，不宣称新玩家或新赛道泛化�?

清洗后只在训练组�?k：按同一连续段内 `frame_numbers[j] = frame_numbers[i] + k` 且目标动作属�?`{A, Right+A, Left+A}` 配对。结果如下：

| k | 54 | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 有效�?| 5 | 2 | 3,532 | 2,620 | 130 | 115 | 4 | 4 | 1,871 | **4,245** | 66 | 207 | 2 |
| A | 0 | 0 | 2,052 | 1,550 | 72 | 66 | 0 | 0 | 1,071 | **2,504** | 37 | 121 | 0 |
| Right+A | 0 | 0 | 525 | 393 | 21 | 14 | 0 | 0 | 288 | **627** | 12 | 26 | 0 |
| Left+A | 5 | 2 | 955 | 677 | 37 | 35 | 4 | 4 | 512 | **1,114** | 17 | 60 | 2 |
| 当前 A→左 | 4 | 1 | 559 | 386 | 20 | 20 | 3 | 3 | 309 | **673** | 10 | 34 | 1 |
| 当前 A→右 | 0 | 0 | 298 | 212 | 10 | 6 | 0 | 0 | 171 | **340** | 4 | 12 | 0 |
| 覆盖训练�?| 1 | 1 | 8 | 8 | 7 | 7 | 1 | 1 | 8 | **8** | 7 | 7 | 1 |

**锁定 k=63�?.055 s）�?* 三类都有样本的候选中它有效对最多；�?12 �?12 日初查排名一致，清洗未改变选择。集合数量：

| 集合 | �?| A | Right+A | Left+A | 当前 A→左 | 当前 A→右 |
|---|---:|---:|---:|---:|---:|---:|
| 训练 | 4,245 | 2,504 | 627 | 1,114 | 673 | 340 |
| 验证 | 1,096 | 659 | 148 | 289 | 188 | 74 |
| 测试 | 1,056 | 616 | 154 | 286 | 181 | 69 |

**建集校验�?* 重复 `(run,i,j)` 0，帧差不�?k 0，跨�?0，非法目�?0；不规则帧间隔、跨段拒绝、A→左标签三个单测通过。每类抽 10 对共 30 行见 `future_action/data/spot_check.csv`。所有训练对滤�� `frame_j - frame_i = 63`，输入只�?`frames[i]`，标签只�?`masks[j]`。截图曝光到按键的真实延迟仍未知，k 是两条动作记录起始帧的间隔�?

### 2. 训练配置与权�?

第一轮从 V8 克隆，五个可训练层全部微调；训练前同图比对克隆与�?V8，最�?logit �?0.0。加权交叉熵的三类权重为 `[A 0.4143, Right+A 1.6545, Left+A 0.9312]`，由干净训练组目标频数计算。Adam，lr 1e-4，batch 64，weight decay 1e-4，dropout 0.05，seed 2026�?0 epochs，共 670 次更新；按验�?macro-F1 选模，最佳第 7 轮，验证 macro-F1 0.5157�?

后训练均从第一轮最佳权重出发，lr 2e-5，batch 64�? epochs，共 335 次更新，沿用首轮类别权重和验证选模。普通续训最佳第 4 轮，验证 macro-F1 0.4839。困难事件后训练使用 1,612 个困�?关键对�?14 个事件（漏报入弯 239 个、报�?45 个、正确关键弯 165 个；样本类型�?825 个直道误报对）；每批 75% 常规 + 25% 困难，每事件每轮最多重�?3 次；最佳第 1 轮，验证 macro-F1 0.4308。困难池与逐轮日志�?`future_action/log/hard_pool_20261212_103402.csv` 和同目录训练日志中�?

| 权重 | 文件 | 最佳轮 | 验证 macro-F1 | SHA256 |
|---|---|---:|---:|---|
| 第一轮前�?| `future_action/checkpoints/future_action_k63.pt` | 7 | 0.5157 | `eea187ca�?1f1f0c8` |
| 普通续�?| `future_action/checkpoints/future_action_k63_normal.pt` | 4 | 0.4839 | `55331cb0…e1d69e` |
| 困难事件后训�?| `future_action/checkpoints/future_action_k63_hard.pt` | 1 | 0.4308 | `19a62cf8…a2c96286` |

### 3. 封存测试（run_11�?2，一欤��估）

所有方法共�?1,056 个测试对、同一 k、同一输入和真实未来动作。事件口径：从连续示教中�?A→左/右切换定义事件；每个事件只取目标行距切换开始最近、且当前仍为 A 的一对作为锚点，每事件评分一次；未覆盖事件另报�?

| 模型 | 测试�?| macro-F1 | 左召�?| 右召�?| 直行误报�?| 左弯事件命中/可评�?| 右弯事件命中/可评�?|
|---|---:|---:|---:|---:|---:|---:|---:|
| 多数类（A�?| 1,056 | 0.2456 | 0.0 | 0.0 | 0.0 | 0/63 | 0/40 |
| 冻结 V8 | 1,056 | 0.3418 | 0.3566 | 0.2143 | 0.5276 | 12/63 | 7/40 |
| 第一轮前�?| 1,056 | **0.4948** | 0.4371 | 0.4805 | **0.3912** | **18/63** | **19/40** |
| 普通续�?| 1,056 | 0.4849 | 0.5699 | 0.5844 | 0.5471 | 22/63 | 21/40 |
| 困难事件后训�?| 1,056 | 0.4279 | 0.6399 | 0.7143 | 0.7419 | 30/63 | 26/40 |

**三个最有意义的数字�?* 第一轮测�?macro-F1 0.4948，高于冻�?V8 �?0.3418 和多数类�?0.2456；左右入弯事件命�?18/63 �?19/40，高�?V8 �?12/63 �?7/40；直道误报率 39.1%，低�?V8 �?52.8%。但第一轮仍漏掉大部分入弯，直道�?5 次约�?2 欤��报，不能当作可靠预告�?

**未覆盖事件�?* 左弯事件总数 87，可评分 63，未覆盖 24；右弯事件总数 70，可评分 40，未覆盖 30。未覆盖不等于预测错，而是没有“当前仍�?A、目标行在弯内”的合格锚点�?

**实际提前量（仅命中事件）�?* 第一轮左弯中位数 1.055 s�?.519�?.055 s），右弯中位�?0.938 s�?.636�?.055 s）；这是从输入记录帧到真实转向起始帧的距离，不是统一宣称提前�?k 帧�?

**逐场一致性�?* `run_11`：第一�?macro-F1 0.4889、左/右事�?10/30 �?9/19、直道误�?0.400；V8 �?0.3115�?/30 �?2/19�?.529。`run_12`：第一�?0.5008�?/33 �?10/21�?.383；V8 �?0.3707�?/33 �?5/21�?.526。第一轮在两场都优�?V8。普通续训和困难后训练在两场都提高了事件命中，但也都在两场提高了直道误报�?

**逐例变化�?* 第一轮相�?V8�?13 个错误变正��?65 个正确变错误�?2 个左右报反；按真实类，A �?+195/�?11，右�?+48/�?，左�?+70/�?7。普通续训相对第一轮：+54/�?6�? 个左右报反，96 个“对变错”全部是未来直行。困难后训练相对第一轮：+94/�?16�? 个左右报反，216 个“对变错”全部是未来直行；事件命中净�?19 个，但多�?216 个直道误报样本。困难后训练相对普通续训：+42/�?22�? 个左右报反。原始逐样本表�?`future_action/eval/per_sample.csv`�?

**成功/失败回放�?* 成功例：`run_12` 输入�?368、目标行 378，真实未�?`Right+A`；V8 和第一轮报 `A`，困难后训练�?`Right+A`。失败例：`run_12` 输入�?365、目标行 375，真实未�?`A`；第一轮报 `A`，V8、普通续训和困难后训练都�?`Left+A`。图�?`future_action/eval/panels/success_run_12_i368_j378_trueRight+A.bmp` �?`future_action/eval/panels/failure_run_12_i365_j375_trueA.bmp`�?

### 4. 结论、决策与证据边界

**当前画面是否包含足以提前判断转向的信息？** 部分包含：第一轮显著优于冻�?V8 和多数类，说明画面有可用信号；但左右入弯只命中约 29% �?48% 的可评分事件，直道误�?39%，还不足以单独支撑可靠的语音预告�?

**针对性后训练具体多救回了哪几个弯、付出了多少次直道误报？** 困难后训练把左弯命中�?18 提到 30�?12）、右弯从 19 提到 26�?7），代价是直道误报率�?39.1% 升到 74.2%�?35.1 个百分点），216 个未来直行样本被改报成转弯；macro-F1 反而从 0.4948 降到 0.4279。普通续训少一些：�?22、右 21，直道误�?54.7%，macro-F1 0.4849�?

**现有证据支持保留哪个权重做下一次演示？** 保留 `future_action_k63.pt`。它是唯一在左右入弯命中上都高�?V8 且直道误报不升的候选；两条后训练都没有通过“左右命中不降且直道误报不升”的晋级门槛。它可以接入语音预告的离�?联调接口，但必须限定为“预告”而非即时控制，并在真实语音用户实验中继续验证�?

**未执�?待测�?* 未做真实语音合成、闭眼玩家闭环或用户研究；未新增录制；未测摄像头到按键的真实延迟；未验证 V6 是否曾见过这些记录。上述均保留为后续工作。测试集只在冻结后查看一次，结果无论正负均保留�?

### 5. 复现命令（从项目根目录）

```powershell
D:\Anaconda\python.exe SupervisedLearning/future_build.py
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode first
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode normal --init SupervisedLearning/future_action/checkpoints/future_action_k63.pt
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode hard --init SupervisedLearning/future_action/checkpoints/future_action_k63.pt
D:\Anaconda\python.exe SupervisedLearning/future_eval.py
D:\Anaconda\python.exe SupervisedLearning/future_infer.py --pairs SupervisedLearning/future_action/data/pairs_k63.npz --index 0 --json
```

`future_infer.py` 输出动作、三类概率、输�?目标帧和按实�?k 生成�?`~1.05 s ahead` 语义说明；`driver.py` 会拒绝加�?`task=future_action` 的权重，避免把预告模型误用于即时控制�?

### 6. 产物索引

- 数据：`SupervisedLearning/future_action/data/{manifest.json,k_scan.json,pairs_k63.npz,pairs_k63.csv,events.csv,spot_check.csv,build_checks.json}`
- 权重：`SupervisedLearning/future_action/checkpoints/{future_action_k63.pt,future_action_k63_normal.pt,future_action_k63_hard.pt}`
- 训练日志：`SupervisedLearning/future_action/log/future_train_first_20261212_103322.json`、`future_train_normal_20261212_103350.json`、`future_train_hard_20261212_103402.json`、`hard_pool_20261212_103402.csv`
- 评估：`SupervisedLearning/future_action/eval/{summary.json,per_run.csv,per_sample.csv,events.csv,panels.json,panels/*.bmp}`

## 2026-12-12｜语音分支交接：先测现有播报，再接前瞻提�?

**�?Coding agent 的任务：** 用同一�?60 秒决策流比较默认播报与聚合播报，�?Boheng 一份在自己电脑上可照做的测试说明。第一轮回答三个问题：左右方向是否播对、快速变化时能否听完整个方向词、真正需要转弯前还能提前多久听到。使用现成权重和已有录像/日志即可�?

### 1. 已核实的版本与待测边�?

- 已从远端核实 `audio-output`，本次检查固定在 `545e4d849dc3446b4034df2b5fc79a9696734209`。仓库根目录有模块、实时演示和接入说明。[接入说明](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/AudioOutput_Integration.md) · [语音模块](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/audio_output.py) · [游戏演示](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/in_game_audio_demo.py)
- **平台状态�?* 组员报告�?macOS 实际接入游戏。该提交还实现了 Windows PowerShell/System.Speech 后端，文档标为待 Windows 实机验证。本地此前用独立脚本生成过英�?WAV，只证明单帧到音频文件这杤��径可用�?
- **指令与播放�?* 默认 baseline 对连续相�?mask 去重，方向变化时新请求可替换正在播的短语�?�?7�?3 分别对应 Accelerate、Turn right、Turn left。若传入类别索引，需要同时传 checkpoint �?`class_masks`。组员观察到�?9 次决�?秒；游戏入口默认请求 15 Hz，测试应按时间戳报告实际频率�?
- **已有聚合原型�?* 模块内已实现 `StatefulSpeechMapper`、稳定时�?`debounce` �?full/short 两套词表，日志回放可开启；当前游戏演示启动时仍使用 baseline，CLI 没有暴露 `--policy`。先比较已有原型，�认有收益后再把策略选择接到实时入口�?
- **模型分工�?* 分支默认读取即时驾驶�?`bc_model_v8.pt`；本地首轮前瞻权�?`future_action_k63.pt` 输出�?1.055 秒后的动作。分别标�?`current` �?`ahead`，实时预告用 “Left turn ahead�?等明确词语。原�?stateful 词表里有 “Straighten up”“Keep turning left”，直接用于未来动作可能让玩家误以为要立即操作。新训练结果不阻塞本轮联调�?

### 2. 测试顺序及通过条件

1. **独立检出�?* 在单独目录克�?`audio-output` 并核对提交；下列命令从含 `audio_output.py` 的仓库根目录执行。选用安装了该项目依赖�?Python。记�?OS、Python、语音名称、语速、输出设备、模型哈希。Mac 记录 `say`，Windows 记录 PowerShell 与可用的英语语音�?
2. **先测映射，再开声音�?* 运行下方自测；按顺序试听 1/17/33，记下听到的原话并检查左右没有互捃6�9��对一段持续左转，baseline 应只提交首次变化。再试“左→右→左”的短间隔序列，区分请求被替换与实际听到半句。通过条件是动作映射全部正确、测试完成后无残�?TTS 进程；没有音频设备的运行只标为逻辑测试�?
3. **复现原问题�?* 先用默认 V8、baseline 及只�?mGBA 演示运行至少 60 秒，在同一段日志里保留持续同向、短暂反向与真实换向。�保玩家保有按键控制权。实测决�?Hz、动作变化次数、请求与取消次数；同步录制系统音频并标记方向词听全、听一半、完全没听到三种结果。游戏画面和录音用同一时间基准对齐�?
4. **对同一输入�?A/B�?* 固定相同的时间、动作序列、音色和语速，分别回放 baseline、stateful（先用默�?0.35 秒）及相�?stateful 配置下的短词表，�?dry-run 再试听。若漏掉短弯，在开发录像额外比�?0.20 秒并记录代价。选定后用另一段录像�认。比较漏掉的真实换向，避免把“提示全静音”误算成改进�?
5. **接首轮前瞻模型�?* 先用本地已有 `run_09/10` 连续帧生成原时间顺序的预告流；模型只加载一次，�?checkpoint 解码并带上源帧、时间、目标帧与过期时间。分开运行即时与预告两个模式。目标过期、预测被新方向取代或跟踪丢失时，撤销未播预告。验证后再把策略、词表与模型来源作为实时入口参数。摄像头与自定义音色可独立验收�?
6. **交回证据和一页操作卡�?* 给出 Mac �?Windows 的运行目录、真实执行命令、如何选语音、在哪里加载 Lua、如何开�?结束录制、正常时该看�?听到什么。每个平台分别填“本机通过 / 组员报告 / 未测”。附 60 秒配对日志、系统音频、汇总表，以及一个截断案例与一个正确提前播报案例的时间戳�?

### 3. Coding agent 可直接使用的入口

以下是固定提交已有的命令。先执行自测，再在交互式桌面试听。实�?Python 启动器可按环境替捃6�9�?

```text
python audio_output.py --self-test
python -c "from audio_output import available_voices; print(available_voices())"
python audio_output.py --self-test --speak --wait-for-speech --voice auto --rate 220
python audio_output.py --lifecycle-test --rate 220
python in_game_audio_demo.py --self-test
python in_game_audio_demo.py --duration 60 --voice auto --rate 220
```

**回放前检查日志格式�?* 游戏演示�?`type=decision`；`--replay-log` �?`--evaluate-log` 的加载器读取 `type=control_step`。若输入是演示日志，生成派生文件 `replay_control_steps.jsonl`，按原顺序拷贝决策行�?`wall_time` �?`predicted_mask` 并设置对�?type，保留原日志与行号。检查原决策数、转换数、有�?mask 数、时间跨度，避免回放到空文件。前瞻离线流以源帧差/59.7275 构造以秒计的回放时间，并明确标为模拟器时间�?

```text
python audio_output.py --evaluate-log replay_control_steps.jsonl
python audio_output.py --replay-log replay_control_steps.jsonl --policy baseline --limit-seconds 60 --dry-run
python audio_output.py --replay-log replay_control_steps.jsonl --policy stateful --debounce 0.35 --vocabulary full --limit-seconds 60 --dry-run
python audio_output.py --replay-log replay_control_steps.jsonl --policy stateful --debounce 0.35 --vocabulary short --limit-seconds 60 --dry-run
```

去掉 `--dry-run` 并固定相同的 `--voice auto --rate 220` 做三个有声回放。实时入口启动后按终端提示在 mGBA 加载该次生成的只�?Lua。将实测得到的具体操作补进操作卡�?

### 4. 比较与取�?

| 指标 | 同一时间窗的统计方法 |
|---|---|
| 播报负担 | 决策�?秒、实际新启动短语/分钟、完整方向词数；请求数单列，`announce() == True` 仅代表已提交�?|
| 中断代价 | 被中断且方向词未听全的条�?/ 已开始的方向提示数；提前取消的过时方向另外统记�?|
| 入弯提示效果 | 对有真人动作标签的回放，按真实左右入弯事件计“转向前已听清正确方向”数 / 可评分事件数，逐方向报告。另报直行时实际误播次数/分钟。没有真值的游戏演示只评播放质量�?|
| 延迟与可用提前量 | 记录模型输出、聚合�认、播放请求、实际发声、方向词结束与真实入弯时刻；报告请求至发�?P50/P95，以及入弯时刻减方向词结束的提前量。用音频回环或同步录音核实实际发声�?|

**本轮决策规则�?* 左右映射正�是前提。聚合后若方向词截断减少、且入弯前听清的左右事件数均未下降，保留聚合方案进入实时联调。若更安静却漏弯，列出减少几次截断、漏掉几个弯及对应时间戳，再调整稳定时间或缩短提示词。Windows 实机播放、前瞻语音回放和 A/B 数字本节均为待测�?

## 2026-12-12｜语音节奏离线对照与转向优先 gate

**状态：** 已用 Boheng �?60 �?baseline 日志完成离线诊断�?A/B；已实现可实时测试的 `priority` 策略，等待实机反馈。未新增游戏录制；本机未�?mGBA 实机语音回放，只做了脚本自测和合成事件单测�?

### 1. 诊断：�实是指令间隔太短

日志 `audio_eval/20261212_baseline_60s/events.jsonl`（SHA256 `30da566e�?a1252`）：

- 1,370 次决策，实际 106.9 秒，�?**12.8 �?�?*；预测动作变�?**362 次（3.4 �?秒）**�?
- baseline 播出 **363 杤���?*，约 **203.7 �?分钟**；请求间隔中位数 **0.140 �?*�?
- **350/362 次间隔小�?1.5 �?*，而实测完整短语约 **1.62�?.95 �?*（full 词表），short 词表�?**1.30�?.62 �?*�?
- 因此 baseline 大多数方向词会被下一条替换；用户听到的“还行”来自极高频提示中的少量完整片段�?

### 2. 已实现的两个改动

1. **`in_game_audio_demo.py` 本地补丁**（固定提�?`545e4d8` 之外的本地改动，补丁 `audio_eval/audio_branch_local.patch`）：
   - `--state`：连接后自动 `emu:loadStateFile` 一次，仍不注入按键、不 STEP、不 RELEASE�?
   - `--policy {baseline,stateful,priority}`、`--debounce`、`--vocabulary`�?
   - `priority` gate：转向立即播；非转向在转向后静默 0.5 秒、且距上次非转向至少 1 秒；同一方向 1 秒内不重复；语音未结束时来电方向先排队，超过 0.9 秒过期。参�?`--min-gap/--straight-hold/--same-lock/--phrase-seconds/--queue-expiry`�?
2. **`SupervisedLearning/audio_policy_eval.py`**：读�?`events.jsonl`，离线重�?baseline/stateful，再�?drop/queue/priority gate，按真人 `player_mask` 统计左右入弯覆盖、直行误播和截断�?

### 3. 同一�?60 秒日志的离线 A/B

真实入弯事件 45 个（真人 A→左/右）。`hits` 口径：正确方向词必须在入弯前开始、在入弯前播完，且没有被下一条截断；窗口为入弯前 2.5 秒�?

| 策略 | 播报�?| 方向播报 | 方向/分钟 | 估算截断 | 间隔中位�?| <1.5s | 完整命中/45 | 直行误播 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline raw | 363 | 248 | 139.2 | 355 | 0.140s | 350/362 | 0/45 | 36�?0.2/min�?|
| stateful 0.35 full | 52 | 40 | 22.4 | 34 | 1.502s | 25/51 | 5/45 | 2�?.1/min�?|
| stateful 0.75 full | 26 | 20 | 11.2 | 13 | 1.634s | 12/25 | 2/45 | 0 |
| baseline + queue_dir 1.5 | 32 | 28 | 15.7 | 0 | 3.200s | 0/31 | 8/45 | 2�?.1/min�?|
| **priority hold0.5 lock1.0 gap1.0** | **56** | **53** | **29.7** | **0** | **1.700s** | **0/55** | **14/45** | **5�?.8/min�?* |

**结论�?* baseline 按“完整播完”口径实际是 **0/45**，因为几乎每条都被后续请求截断；priority 把截断从 355 降到 0，完整命中从 0 提到 14/45，直行误播从 20.2 降到 2.8 �?分钟。它仍会漏掉大部分入弯，说明下一瓶颈�?V8 当前动作输出与真实入弯的对齐，而不是单纯语速；这留给前瞻模�?预测层。按本轮规则，priority 通过“截断减少且完整命中不下降”，可进入实机联调�?

### 4. 下一步测试（实机 priority�?

先打开 mGBA/ROM，开始系统录音；命令会自动加载固定存档，**不要**再手动载入存档�?

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\priority_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --policy priority `
  --min-gap 1.0 `
  --straight-hold 0.5 `
  --same-lock 1.0 `
  --phrase-seconds 1.7 `
  --queue-expiry 0.9 `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 220
```

看到 `Loaded fixed start state` 后再开�?60 秒计时，结束输入 `end`。然后离线复核：

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\audio_policy_eval.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --output (Join-Path $OUT "policy_eval.json")
```

**反馈时请给：** `priority_60s` 目录、录音、`summary.json`、`policy_eval.json`，以及主观感受：方向词是否还会被截断、左右是否报错、直行时是否还频繁误报、真实入弯前是否能听到完整方向。若 priority 仍漏弯，下一轮再�?`min-gap`/`same-lock`，或改用 `future_action_k63.pt` 的预告流�?

**产物�?*
- 离线脚本：`SupervisedLearning/audio_policy_eval.py`，SHA256 `1624a1c3…eb3a5b`
- 基线日志副本：`SupervisedLearning/audio_eval/20261212_baseline_60s/{events.jsonl,summary.json,speech_events.jsonl}`
- 离线结果：`SupervisedLearning/audio_eval/20261212_baseline_policy_eval.json`
- 实机 priority 评分：`SupervisedLearning/audio_eval/20261212_priority_60s/actual_policy_eval.json`
- 本地补丁：`SupervisedLearning/audio_eval/audio_branch_local.patch`
- 当前 `in_game_audio_demo.py` SHA256 `cbcadbb5�?f371f`

### 5. 实机 priority 首轮结果�?026-12-12�?

**运行�?* 218.3 秒�?,795 次决策、实际播�?109 条（方向 91、Accelerate 18）。播报间隔中位数 **1.775 �?*，最�?**1.698 �?*�?*0 次间�?<1.5 �?*；按 1.7 秒短语估算只�?**4 次临界截断（3.7%�?*，priority gate 已把“说话太密”问题基本解决�?

**但方向提示质量仍然不足：**

- 真实真人入弯事件 102 个；按“正确方向词在入弯前开始并播完”口径，只命�?**3/102**�?
- 91 条方向播报中，只�?**31 �?*与最近真实入弯方向一致；**18 �?*真实入弯�?2.5 秒内出现了反方向播报�?
- 对每个真实入弯找最近的“正确方向”语音，时间差中位数 **�?.95 �?*（即平均只在入弯前不�?1 秒才开口），而短语约 1.6�?.9 秒，来不及在入弯前播完�?
- 直行误播只有 **1 次（0.3 �?分钟�?*；漏弯主要不是误播太多，而是**开口太�?方向不对**�?

**诊断�?* 现在瓶颈已从“语音节奏”转到“V8 当前动作输出与真实入弯的时间对齐”。V8 是即时控制模型，本身在入弯开始后才给出方向；priority gate 只能避免截断，不能把提示提前。下一轮应把播报源换成 `future_action_k63.pt`（约 1.055 秒后的动作），保�?priority gate，并考虑�?ahead 模式只播左右、不�?Accelerate。`future_action` 的首轮验证已�?18/63 左弯�?9/40 右弯完整命中，优�?V8 �?12/63�?/40，值得先做离线 ahead 流再接实时�?

**本轮脚本更新�?* `in_game_audio_demo.py` 现在�?`policy/debounce/min_gap/...` �?`spoken_requests` 写入 `summary.json`，并在结束时用最终事件回�?`speech_events.jsonl` �?outcome/duration；当�?SHA256 `cbcadbb5�?f371f`�?

### 6. Ahead 离线对照与短提示词（2026-12-12�?

**目的�?* 在不动实机的情况下，确认 `future_action_k63.pt` 是否�?V8 当前动作更适合做播报源�?

**做法�?* 新增 `SupervisedLearning/audio_stream_export.py`，从 `run_09/10` 逐帧导出时间有序决策流；模型只读 `frames[i]`，导出同时保留真�?`player_mask` 供评分。两段流�?1,662 次决策�?55 个真人入弯。当前权�?`bc_model_v8.pt`，前瞻权�?`future_action_k63.pt`（k=63）。用同一 `priority` gate 对两条流做离�?A/B�?

| 播报�?| 短语时长 | 播出 | 方向 | 截断 | 完整命中/155 | 反方�?| 直行误播 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V8 当前 | 1.7s | 92 | 90 | 0 | 28 | 80 | 3 |
| Ahead k63 | 1.7s | 89 | 85 | 0 | 24 | 63 | 1 |
| V8 当前 | 1.5s | 103 | 102 | 0 | 37 | 91 | 2 |
| **Ahead k63** | **1.5s** | **100** | **97** | **0** | **44** | **77** | **1** |
| V8 当前 | 1.3s | 117 | 115 | 0 | 54 | 100 | 3 |
| Ahead k63 | 1.3s | 112 | 108 | 0 | 62 | 89 | 1 |

**结论�?* 用完�?“Turn left ahead�?这类 1.7 秒短语时，ahead 并不能提高“播完再入弯”的命中；但把提示缩�?**“Left�?“Right�?*、按 **1.5 �?* 计，ahead 的完整命�?**44/155**，高�?V8 当前�?**37/155**，同时反方向�?91 降到 77、直行误播从 2 降到 1�?.3 秒更短时 ahead 也更好，但实际短词耗时�?1.42�?.54 秒，因此首轮�?**1.5 �?+ “Left�?“Right�?*，不�?Accelerate。复�?1.5 秒行时给 `audio_policy_eval.py` �?`--full-seconds 1.5`�?

**已实现：** `in_game_audio_demo.py` 新增 `--ahead-checkpoint`。指定后模型换成前瞻权重，提示词自动变为短词 “Left�?“Right”（A 不播），`--phrase-seconds` 默认 1.5；仍使用同一�?priority gate。当前脚�?SHA256 `cbcadbb5�?f371f`，补丁已更新�?

### 7. 下一轮实机测试（ahead + short�?

打开 mGBA/ROM 并开始录音，命令会自动加载存档：

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$AHEAD = "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\future_action\checkpoints\future_action_k63.pt"
$OUT   = Join-Path $REPO "logs\in_game_audio\ahead_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --ahead-checkpoint $AHEAD `
  --policy priority `
  --min-gap 1.0 `
  --straight-hold 0.5 `
  --same-lock 1.0 `
  --phrase-seconds 1.5 `
  --queue-expiry 0.9 `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 220
```

看到 `Loaded fixed start state` 后跑 60 秒，输入 `end`。然后同时评实际播报与模拟策略：

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\audio_policy_eval.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --speech-events (Join-Path $OUT "speech_events.jsonl") `
  --output (Join-Path $OUT "policy_eval.json")
```

**�?`priority_60s` 对比看：** 已播方向词是否仍然完整、完整命中是否从 3/102 明显上升、反方向和直行误播是否没有恶化、只�?Left/Right 后是否更容易听清�?*产物�?* `SupervisedLearning/audio_eval/{current_run0910,ahead_run0910}` 及各�?`policy_eval.json`；`audio_stream_export.py` SHA256 `bb45473a…cd38e06`�?

### 8. 延迟前瞻驾驶实验�?026-12-12�?

**目的�?* 用户观察�?ahead 语音测试中经常撞墙卡死，先验证一个最小闭环假设：把前瞻模型在 t 时刻预测�?t+k 动作排队，等模拟器到达目标帧再执行；V8 只负责队列填充前�?warmup 和队列为空时�?fallback。这样可判断“延迟后的前瞻动作”本身能否完成一局，而不是把未来动作立即当当前控制�?

**实现�?* `SupervisedLearning/future_delayed_drive.py`（SHA256 `6799b7e9�?36cc8`）�?
- 每个决策读当前帧，前瞻模型和 V8 各推理一次；前瞻动作�?`target_frame = frame_now + delay_frames` 入队�?
- 队列�?`target_frame <= frame_now` 的动作被取出，取最新的一条执行；队列未就绪则�?V8 动作�?
- 默认 `delay_frames = checkpoint �?k = 63`；可�?`--delay-frames 0/16/32` 做对照�?
- 保留 0.3 秒转向限制；日志逐决策记�?`source`（predictor / v8_warmup / v8_fallback）、predictor/V8 动作、目标帧、队列长度和遥测�?

**测试命令（从 `SupervisedLearning` 目录）：**

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_delayed_drive.py `
  --predictor .\future_action\checkpoints\future_action_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --delay-frames 63 `
  --max-seconds 600 `
  --max-decisions 4000 `
  --max-steer-seconds 0.3 `
  --log-dir .\log\future_delayed_k63
```

运行后按提示�?mGBA �?**Tools > Scripting** 加载 Lua；脚本会自动加载存档并开始驾驶。结束后检查：

- `log\future_delayed_k63\summary.json` �?`finished`、`max_lap/max_cp`、`source_counts`、`action_counts`�?
- `decisions.jsonl` 中最后一�?`source=predictor` 的位置，以及卡住前后�?`predictor_mask`/`v8_mask`/`speed`/`lap`�?

**判读�?* �?`finished=true`，说明延迟前瞻动作至少能跑完一局；若卡住且卡住前已大�?`source=predictor`，问题在该延迟策�?前瞻模型；若一直停�?`v8_warmup`，说明队�?帧号逻辑有误。若 63 帧失败，再跑 `--delay-frames 32` �?`--delay-frames 0` 区分“延迟长度”与“前瞻模型本身”。这是探索性闭环，不等于原 V8 控制或语音预告方案的成功�?

### 9. 延迟前瞻驾驶结果�?delayed-V8 对照

**实机结果�?* 用户运行 `--delay-frames 63` 后，车辆经常撞墙卡死，明显不�?V8。该欤��行没有正常收尾：`log\future_delayed_k63\summary.json` 不存在，`decisions.jsonl` �?0 字节，但留下�?70 张每 15 步截图。按截图文件名统计：`predictor` 触发 42 张、`v8_fallback` 触发 28 张。fallback 很多，说明这次不是干净的“纯预测器闭环”�?

**关键区分：预测器延迟 �?V8 延迟�?*
- 真正�?delayed V8 是：�?t �?`frame_t` �?V8，把 `V8(frame_t)` 的结果排队到 t+k 再执行；模型仍是同一个当前动作函数，只是动作晚了 k 帧�?
- 现在的预测器不是 delayed V8：它训练目标�?`frame_t �?human_action_{t+k}`，是一�?*未来动作分类�?*。把它延�?k 帧执行，等于�?t 时刻的旧画面预测 t+k 的动作，而且车辆在这 k 帧里�?V8/自身动作驱动，状态分布已经偏离示教�?
- 因此“应该和 V8 大致相当”只�?delayed V8 成立，对预测器不成立；要验证这个假设，必须单独跑 `--source v8`�?

**已加入对照开关：** `future_delayed_drive.py --source {predictor,v8}`。`--source v8 --delay-frames 63` 才是“把 V8 输出延迟�?1 秒”的干净实验；该模式**完全不加载、不运行预测�?*，只�?V8 动作排队，避免前瞻推理拖慢循环。`--source predictor` 是未来动作模型的延迟实验。两者队列、warmup、fallback 和转向限制完全相同�?

**下一步先�?delayed V8�?*

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_delayed_drive.py `
  --source v8 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --delay-frames 63 `
  --max-seconds 600 `
  --max-decisions 4000 `
  --log-dir .\log\future_delayed_v8_k63
```

判读�?
- �?delayed V8 完成比赛/接近 V8，说�?*延迟本身可接�?*，问题在预测器这个未来动作模型，不应直接当控制器�?
- �?delayed V8 也撞墙卡死，说明 1 秒开环延迟本身会破坏控制，预测器只是表现更差�?
- 只有�?delayed V8 通过后，才值得继续讨论预测器如何补偿延迟（例如更短 delay、闭环训练、或只在 V8 同向时使用）�?

**结论边界�?* 目前只能确定“预测器延迟 63 帧实机驾驶失败”；不能据此断言“任何延迟都不行”。失败样本保留，不写成预测器可完赛�?

### 10. 闭环蒸馏预测�?v1�?026-12-12�?

**目标书：** [ClosedLoopPrediction.md](ClosedLoopPrediction.md)。用 V8 实际驾驶日志构造“闭环状�?�?V8 未来动作”数据，训练一个延迟预测器，验证是否比人类示教训练的开环预测器更稳�?

**实现�?*
- `SupervisedLearning/closed_loop_build.py`：扫�?`log/drive_*` �?BMP �?`decisions.jsonl`，每�?BMP 作为输入，取 `frame_i + 63` 附近最近决策的 V8 `predicted_mask` 作为标签；按整盘日志划分。得�?**915 �?*：训�?784、验�?59、测�?72；标�?A 349、Right+A 205、Left+A 361�?
- `SupervisedLearning/closed_loop_train.py`：复�?`BehaviorCloningCNN`，从 V8 初始化，20 epochs，按验证 macro-F1 选模。主权重 `closed_loop/checkpoints/closed_loop_k63.pt`，SHA256 `cf2b95da�?4119c2`�?

**离线结果�?*

| 模型 | 验证 macro-F1 | 测试 macro-F1 | 左召�?| 右召�?| 直行误报 |
|---|---:|---:|---:|---:|---:|
| closed_loop_k63（V8 初始化） | 0.4766 | 0.4687 | 0.577 | 0.5625 | 0.667 |
| closed_loop_k63_scratch（从零） | 0.4774 | 0.4397 | 0.5 | 0.3125 | 0.5 |
| closed_loop_k63_unbalanced | 0.4088 | 0.3810 | 0.308 | 0.25 | 0.4 |

离线指标不高，且主模型直行误报偏高；它只作为筛选，最终看闭环驾驶�?

**实机测试（主模型）：**

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_delayed_drive.py `
  --source predictor `
  --predictor .\closed_loop\checkpoints\closed_loop_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --delay-frames 63 `
  --max-seconds 600 `
  --max-decisions 4000 `
  --log-dir .\log\closed_loop_k63
```

若直道误转明显，再把 `--predictor` 换成 `.\closed_loop\checkpoints\closed_loop_k63_scratch.pt`，日志目录换�?`.\log\closed_loop_scratch`。反馈时�?`summary.json`、`decisions.jsonl` 和卡住位置的截图�?

**判读�?* 若闭环蒸馏模型完成比�?接近 V8，保留；若仍撞墙�?delayed V8 正常，说明仅换训练分布不够，下一步需要真�?DAgger；若 delayed V8 也失败，问题在延迟本身。产物：`closed_loop/data/closed_loop_pairs_k63.npz`、`closed_loop/log/*.json`、`closed_loop/checkpoints/*.pt`�?

### 11. PD 闭环预测控制�?026-12-12�?

**用户澄清�?* “闭环”指预测器给出未来参考，PD 控制器用当前反馈去追这个参考，而不是把预测动作排队�?

**信号定义（动作分数上�?PD）：**
- `s_future = P_future(left) - P_future(right)`，来自前瞻模型；
- `s_v8 = P_v8(left) - P_v8(right)`，来�?V8 当前反馈�?
- `error = s_future - s_v8`�?
- `command = s_v8 + Kp*error + Kd*(error - previous_error)`�?
- `command > threshold` �?Left+A，`< -threshold` �?Right+A，否�?A�?
- 默认 `Kp=1.0, Kd=0.25, threshold=0.15`，动作分数先 EMA 平滑�?

**边界�?* 当前遥测没有横向位置/航向角，所以这不是物理横向 PD；这是动作概率上的前�?PD 反馈。真正的横向 PD 需要先做车�?参考线检测。这个版本不需要重新训练，可直接用 `future_action_k63.pt` �?`closed_loop_k63.pt`�?

**实现�?* `SupervisedLearning/future_pd_drive.py`（SHA256 `8ed8d564…c05c84`）�?

**测试命令�?*

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_pd_drive.py `
  --predictor .\future_action\checkpoints\future_action_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --kp 1.0 --kd 0.25 --threshold 0.15 --ema 0.5 `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\future_pd_k63
```

换闭环蒸馏权重时只改�?

```text
--predictor .\closed_loop\checkpoints\closed_loop_k63.pt
--log-dir .\log\closed_loop_pd_k63
```

**调参入口�?* 直道误转 �?提高 `threshold` 或降�?`kp`；反应太�?�?提高 `kp`；左右抖�?�?提高 `ema` 或降�?`kd`。反馈时�?`summary.json`、`decisions.jsonl` 和卡住截图�?

### 12. 路线 1 目标书：V8 + PD + 人（�?1 Hz 语音建议�?

**状态更新（2026-12-13�?*　下游 Agent 先读 **12.9**，按其中的次序执行�?2.8 保留为真人对照实验规范�?2.1�?2.7 是早期设想，其中的动作差�?PD、固定整秒播报和缺按键时用建议代替反馈均不进入默认实现�?

#### 12.1 一句话

V8 继续作为“想怎么开”的参考；PD 控制器把 V8 的期望动作和玩家当前实际按键做比较，生成一个稳定的建议；每�?60 帧（�?1 秒）向玩家播�?**Left / Right / Straight**，玩家执行后，下一帧重新计算，形成人在环里的闭环�?

#### 12.2 数据�?

```text
frame_t
  -> V8 -> p_v8(left/right) -> r_t = P(left) - P(right)
player_mask_t（mGBA 当前按键�?
  -> y_t = +1 (left) / -1 (right) / 0 (straight)
error_t = r_t - y_t
command_t = y_t + Kp * error_t + Kd * (error_t - error_{t-1})
command_t > threshold  -> 播报 "Left"
command_t < -threshold -> 播报 "Right"
否则                    -> 播报 "Straight"
玩家�?-> 按键 -> �?1 秒后重复
```

- V8 仍以�?15 Hz 推理，但**播报每约 60 帧一�?*；两次播报之间只更新内部分数，不连续说话�?
- 指令词只保留三个短词，避免语音截断：`Left`、`Right`、`Straight`�?
- `player_mask` 从只�?mGBA 桥接读取；没有玩家按键时 `y_t=0`。若桥接读不到按键，则用上一条建议作�?feedback，并在日志标 `feedback_fallback=true`�?
- PD 参数默认先取 `Kp=1.0, Kd=0.25, threshold=0.2`；动作分数做 EMA 平滑。积分项暂时不加，避免直道累积误转�?

#### 12.3 为什么选路�?1

- V8 已经被验证能完成比赛；路�?2 的预测器离线只有�?0.47 macro-F1，实机延迟驾驶失败�?
- 1 秒一次更新符合人的反应和短语音时长，不会出现 15 Hz 播报被连续截断的问题�?
- PD 能抑�?V8 输出的抖动，并利用玩家当前按键做反馈；预测器没有反馈，错了无法纠正�?
- 人的执行延迟是路�?1 的主要不确定性；PD �?D 项可以部分补偿，但需要在实机中量测�?
- 路线 2 保留为对�?可选提前预警，不作为主方案�?

#### 12.4 与旧实验的区�?

- �?`priority` 语音：每 ~1.7 秒一条，但内容来�?V8 当前动作，没�?PD，也没有玩家按键 feedback；实机完整命中仍低�?
- �?`future_action` / `closed_loop` 延迟驾驶：把预测动作排队后执行，开环延迟，分布漂移，已失败�?
- 路线 1：不排队未来动作；每次播报是根据当前 V8 + 当前玩家按键算出�?*当前/下一窗口建议**，播报后立刻进入下一�?feedback�?

#### 12.5 实现计划

1. 新增 `SupervisedLearning/v8_pd_advisor.py`，复�?`common.open_bridge`、只�?Lua、`bc_model_v8.pt`�?
2. �?15 Hz 读帧�?`player_mask`，V8 �?`r_t`；内部按 `--advice-frames 60` 聚合（例如取最�?8 个决策的中位�?EMA）后�?PD�?
3. �?`audio_output.AudioOutput` + 短词 `Left/Right/Straight`；保证两次播报不重叠�?
4. 日志逐决策记�?`frame, r_t, y_t, error, derivative, command, advice, spoken, player_mask`；每 1 秒窗口记录是否执行了建议、下一窗口�?V8 方向�?
5. 一�?60 秒人工驾驶测试，同步录音；与�?`priority_60s`、ahead 方案对比�?

#### 12.6 验收指标

- 左右映射正�，语音不截断；建议频率约 1 �?秒，不超�?1.2 �?秒�?
- 玩家在听到建议后的下一窗口内实际按键与建议同向的比例（follow rate）�?
- 真实入弯前是否给出正确方向；直道误报次数/分钟�?
- 60 秒内是否卡墙、逆行、圈�?检查点是否正常推进�?
- 主观：是否比�?priority / ahead 更清楚、更可执行�?

#### 12.7 边界

- 这是**动作分数上的 PD**，不是��向位�?航向角的物理 PD；当前遥测没有��向误差�?
- V8 冻结，不重新训练；PD 只调 `Kp/Kd/threshold/EMA`�?
- 人的反应延迟和是否听从建议只能实机测量，不能由离线日志代替�?
- �?PD 在直道反复误转，先提�?`threshold`；若入弯反应慢，先提�?`Kp` 或缩�?`advice-frames`�?

#### 12.8 方案复核与下游交接（2026-12-13，待实测�?

**执行建议优先�?12.2�?2.7 的默认参数�?* 第一版做冻结 V8 的语音副驾，玩家始终掌握按键。每欤��察最新画面，判断玩家是否还需要提示。原 PD 保留为离线对照。要验证的问题是，加入玩家按键反馈后，能否减少重复和错误提示，同时保持或提高实际驾驶表现�?

**为什么先改默认方�?*

- 代入 `Kp=1`，得�?`u_t = r_t + 0.25 × (Δr_t �?Δy_t)`。按键保持不变时，按键值对输出没有影响。若平滑后的 `r=0.35` 保持不变，玩家从直行按下左键，`u` 会从 0.35 降至 0.10。按原阈值，此时若恰逢播报就会喊 Straight，下一步又回到 Left。把它写成回归用例。D 项不能保证补偿人的反应延迟�?
- �?`priority_60s` �?`actual_run` �?102 次玩家转向事件中估计�?3 次同向语音提前播完。这里用固定 1.7 秒估算时长，事件也由玩家按键定义。它提示需要测量时机，不能当成真实弯道识别率或新方案的对照成绩�?

**按以下顺序执�?*

1. **只读接入�?* 参�?`external/audio-output-test/in_game_audio_demo.py` 的只�?Lua �?V8 预处理。禁止写键、接箰��自动步进。对 logits �?softmax，按 checkpoint �?`class_masks` 映射 33 左�?7 右�? 直行。玩家方向按位解码，区分松键、仅 A、方向键和反馈缺失。缺失、左右同时按、帧过期或暂停时静默并记录原因。禁止用上次建议代替玩家输入�?
2. **实时判断，按需发声�?* 目标�?15 Hz，记录实测频率。先用连续两个不同的新帧方向一致、最高概率和领先第二名的差值均过阈值来确认意图。阈值在开发日志上选定并冻结。玩家已同向就静默。左右概率接近且直行证据不足时也静默。仅当先前在转向、玩家仍按方向键�?V8 稳定支持直行时说 Straight。玩家松键后不补播。首版只提示转向，油门由玩家管理�?
3. **语音按事件触发�?* 预缓�?Left、Right、Straight。方向变化稳定后尽快播报，不�?60 帧整点。约 1 �?秒作为平均频率上限，直道允许长时间安静。同一事件只提示一次，播前复查最新帧和按键。播放期间不叠音、不排队，空闲后重新判断。记录采帧、推理、候选、抑制原因、请求及实际出声和结束时间。用同步录音核验，无法测到的字段留空�?
4. **先离线验逻辑�?* 同一组画面与按键回放比较�?PD、仅 V8 事件提示、V8 加按键反馈。至少覆盖刚按对方向、一直按对、真实回正、左右低置信度、丢包和播报期间换向。验收要求为零写键、零同向重复提醒、零因刚刚照做而触发的反向或回正提示、零过期补播。回放只能验证提示逻辑�?
5. **再做真人对照�?* 先跑 60 秒检查映射、按键读取和录音同步。通过后，同一玩家、存档、游戏速度、画面可见条件和设备，分别跑 A 无语音、B �?V8 事件语音、C 同样语音加按键反馈。建议按 ABC、BCA、CAB 各跑一轮，每局固定 60 秒游戏时间，保留卡死和失败局。B、C 仅改变是否依据按键抑制提示。用独立标注的入弯地标判定方向和提前量，避免拿受提示影响的玩家按键作为道路真值�?
6. **验收与决策�?* 逐局报告检查点净进度、卡墙和逆行时长、草地时间占比（可测时）、误�?分钟、正确方向词在入弯前播完的比例及提前量。另报实际出声后 1 秒内新增同向按键的比例，排除已按对的事件并列出分母。比较各组中位数、范围和逐轮差异。C �?B 少误报且驾驶表现不退步，再看 C 相对 A 是否有驾驶收益。少量试跑只作初筛。若仍普遍喊晚，先分解采集、判断、出声与反应延迟，必要时再单测前瞻预警�?

**首批交付** 为只读入口、离线回归结果、一�?60 秒真人操作说明和可复制命令。真人测试后补交逐局 `decisions.jsonl`、`summary.json`、同步录音和 A/B/C 对比表。未实测项明确标为待测。此轮不重训 V8，不将语音建议接入自动按键�?

#### 12.9 当前执行任务书｜冻结 V8、RGB 道路 PD 与真人语音辅助（2026-12-13�?

**已�认的目标**　玩家全程驾驶。V8 读画面判断动作，队友的道�?PD 独立估计车辆相对道路的位置与转向需求，玩家按键反馈用于判断是否还需要提醒。视觉持续运行，语音最多每秒启动一欰��先跑通离线和只读测试，再�?12.8 做三组真人对照。融合规则为待验证方案，尚无真人收益结论�?

##### 12.9.1 已查证的分支与试�?

- 已核�?[prediction 分支固定版本](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b/Project2/prediction)。本地可�?`git -C external/audio-output-test show origin/prediction:Project2/prediction/src/road_follow.py` 查看。接入时固定提交 `bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b` 并使用独立目录，保留现有语音工作区和未提交改动�?
- 首�?GP �?`src/road_edges.py` �?`src/road_follow.py`。按 `examples/road_race_controller.json` 覆盖 `RoadFollowConfig`，传�?`examples/road_follow_widths.json` �?`half_widths` 字段。三圈预�?`k_d=6`、`max_hold_decisions=40`、`recovery_u=0.85`。依据该分支 `docs/control/road_autopilot.md`，第三次整场尝试首次成功，三圈跨线计�?78.9251 秒、第一名、草地帧占比 1.46%。前两次在第二圈丢失道路，期间调整过控制器。此记录不能推算同一配置的成功率�?
- **GP 模式 RGB 道路 PD 的本机复现测试已完成（项目负责人确认）�?* 下游无需重复单独�?PD，直接从 P0 开始。上�?78.9251 秒、第一名和 1.46% 为组员分支记录，本机具体成绩未在此登记。V8 �?PD 融合后的真人语音效果仍需单独验证�?
- `docs/control/speed_control.md` �?120.26 秒�?/7183 草地帧来�?Time Trial 的速度协调方案，另存为对照材料。本次本机复测�认仅涉及 GP 道路 PD�?
- **本机离线检查已完成�?* 从该提交临时加载道路模块，使用本�?V8。在 14 张原�?RGB 散图上分别初始化并运行两路，5 张得到新鲜道路观测，其中 3 张一方直行一方转向�? 张左右相反。其�?9 张无新鲜道路观测。样本含逆行、异常场景和临时截图，逐张重置�?D 项没有连续历史，仅证明接口可运行。另�?`SupervisedLearning/log` �?1,039 �?BMP 全部三通道相同，不能恢复草地颜色，不可用作道路 PD 验收集�?
- **合成道路实测�?* 左偏、居中、右偏三组道路各连续输入 6 次，首步 `u` 分别�?�?.52�?0.02�?0.87。左偏组输出的按键序列是 `1,33,1,33,1,33`，但连续转向量始终约 �?.52。语音若读取脉冲按键，会把转向中的松键间隔误判为回正�?

##### 12.9.2 P0　修正语音入口的宽高并建立可复测基�?

1. `external/audio-output-test/in_game_audio_demo.py` �?619 行使�?`capture_gray(size=(160,240))`，`observation.resize_nearest` 接受的是宽、高，该调用实际生成�?240、宽 160 的图。V8 �?`frame_size=[240,160]`，`observation_shape=[160,240]`。现�?CNN 的自适应池化允许错误形状通过，必须显式断言。修正进入新入口，旧结果保留原版本标记�?
2. 每次仅采一张原�?RGB，断言 `rgb.shape == (160,240,3)`，直接传给道�?PD。由该数组调用项目的 `observation.rgb_to_gray`，断言灰度�?`(160,240)`，除�?255 后构�?V8 张量 `[1,1,160,240]`。不转置，不重复截图。保留真�?RGB、帧号、按键、代次和单调时钟时间戳。当前入口分开�?READ �?SHOT，改为同一只读 Lua 回调返回截图对应的快照，或验证取图前后帧号与代次相同，错位样本丢弃并计数�?
3. **离线尺寸回归的参照�?*　已用相同权重 `bc_model_v8.pt`（SHA256 前缀 `ed4c825717eb`）、CPU、eval 模式，在 `run_09.npz` �?`run_10.npz` 上比较旧尺寸重采样与原生灰度�?,662 帧中 671 帧动作改变（40.37%）。仅计真�?mask 属于 1/17/33 �?1,634 帧，与同帧真人按键一致的数量�?883�?4.04%）上升至 1,170�?1.60%）。这是离线动作一致率，不能推断完赛率或语音命中率。修正后重测 B �?C，历�?3/102 只作诊断参考�?
4. 先交付宽高、左右符号、同帧、缺数据测试及修正后�?V8 单路只读入口。连�?RGB 可在 60 秒真人试跑中同步留存，不需要新增训练数据�?

##### 12.9.3 P1　双路并行判断，先记录再启�?

建议提供 `--advisor v8|road-pd|hybrid`、`--shadow-pd`、`--player-feedback on|off` �?`--mute`。默认用 V8 发出候选建议，PD 在后台记录，不影响玩家。复用感知与计算模块，禁止启动队友的自动驾驶入口、锁步桥接、菜单脚本、写键或自动接管�?

| 模块 | 实现及验�?|
|---|---|
| V8 | 固定权重并调�?eval，按 checkpoint 中的 `class_masks` 映射 1 直行�?7 右�?3 左。保留三类概率和第一、第二名差值。统一采用右正左负，`s_v8=P(17)-P(33)`，与 12.2 的旧符号相反。直行须有独立证据�?|
| 道路 PD | 每局创建一个持久的 `RoadFollower(config, half_widths)`，连续调�?`update(rgb, {})`。首版只用视觉感知，`terrainType` 等遥测仅作评估，注明与组员启用草地遥测恢复的版本有差异。记�?`u, fresh, mode, confidence, e_lat, target_offset, derivative, recovery, mask`。语音读取连续的 `u`，右正左负�?|
| 时间对齐 | 道路 PD 原始差分�?4 游戏帧为一步。按帧号采样，记录实际间隔。重复帧跳过，跨局、倒退、暂停后重置。首版当间隔偏离 4 帧时重置差分历史并标记，等待连续有效帧后再让 PD 参与判断。若覆盖太低，先改进采样或离线验证按实际帧差归一化的差分。不可在丢帧时直接复用原增益�?|
| 有效�?| 仅允许连续新鲜、置信度合格的观测参与。原控制器可沿用旧方�?40 次，语音禁止�?`held` �?`lost_straight` 发新建议，立即退�?V8 判断。反馈缺失与真实松键分开处理�?|

**第一版融合逻辑**　先在同一段连�?RGB 上记�?V8、道�?PD 与融合三个候选。V8 概率�?PD 转向量单位不同，避免直接求平均。开发阶段先试下列规则，用独立片段�定并冻结阈值�?

1. 两路稳定同向时�认该方向。PD 证据不足时沿用修正后�?V8 规则�?
2. 两路明�左右相反时暂缓发声，下一有效帧重判并记录冲突。若一方明确直行、另一方明确转向，单独记录此类分歧，首版亦暂缓。持续冲突不积压消息�?
3. V8 不�定时，仅�?PD 连续可靠、转向量超过开发集确定的强转阈值、且 V8 未明确支持反向或直行时允�?PD 补充转向候选。单帧尖峰、失去道路或脉冲间隙不得触发 Straight�?
4. 最后按玩家反馈决定是否开口。已经同向就静默。稳定回正且玩家仍在转向才说 Straight。若输入缺失，启用反馈的模式静默并记录。语音启动前复核当前候选，取消已失效的请求�?

##### 12.9.4 P2　视觉与语音分开调度

- 视觉目标�?15 Hz，每 4 个游戏帧更新一欰��语音播放、冷却和静音期间照常更新。使用非阻塞音频工作线程，仅保留最新有效状态，禁止在视觉循环内等待 TTS�?
- **1 秒是相邻两次实际语音起播的最小间隔�?* 使用单调墙钟，不按整秒轮诃6�9��空闲且冷却结束时可立即播报有效新事件。前一条尚未结束时不得叠播或截断。已过期建议不补播，长直道可以全程安静。以此替�?12.8 的平均频率限制�?
- 记录采样、两路推理、候选、抑制原因、实际起止声及玩家按键变化。分别报告有声和静音时的推理 Hz、帧间隔分布、PD 有效覆盖率、候选至出声延迟中位数与 P95。按同步录音核实起播间隔，不用请求时间冒充声音。回归测试须覆盖播音中变向、玩家已响应和语音阻塞时视觉仍持续更新�?

##### 12.9.5 P3　保留三组真人实验，单独判断融合价�?

| 组别 | 真人条件 | 目的 |
|---|---|---|
| A | 真人独立驾驶，全程静音，后台采样 | 建立个人基线 |
| B | 修正尺寸�?V8 事件语音，不依据玩家按键抑制 | 测量常规语音辅助效果 |
| C | �?B 相同�?V8 事件语音，加玩家按键反馈 | 隔离反馈带来的增�?|

三组均可后台运行 PD 并记录，不改变主实验提示。B、C �?Straight 候选均由同一套模型转向到直行的状态转换产生，�?C 依据实际按键决定是否抑制。遵�?12.8 �?60 秒试跑、ABC/BCA/CAB 轮换、相同起点及独立地标标注。报告逐局结果、误报、漏报、提前量和进度，不能靠全程静默获得低误报�?

**融合单独验收�?* 离线在同一批连�?RGB、同一标注和相同限频下比较 V8、PD、融合的方向命中、反向误报、漏弯、过晚提示、冲突和降级次数。若融合减少误报且没有增加漏弯或恶化提前量，再安�?C 的配对复测，只切�?`v8` �?`hybrid`，保持按键反馈开启、调换先后顺序。只有实际驾驶进度与恢复表现不退步且提示质量改善时才考虑改默认值。未做配对复测前，不能用 A/B/C 声称 PD 提升了驾驶表现�?

**下游交付顺序**　先提�?P0 回归结果及适用于本�?PowerShell 的只读试跑命令，再交 P1/P2 的双路回放和真人操作卡，最后整�?P3 的逐局日志、录音、指标表与是否启用融合的结论。现阶段没有改动运行代码或权重，真人测试和融合收益均待验证�?

#### 12.9.6 P0 执行结果�?026-12-13�?

**已修正宽高�?* `external/audio-output-test/in_game_audio_demo.py` 不再调用 `capture_gray(size=(160,240))`；改为每次只取一张原�?RGB `(160,240,3)`，用 `observation.rgb_to_gray` 得到 `(160,240)`，直接做 V8 张量。`predict()` 现在显式拒绝 `(240,160)` 或其它非 `OBSERVATION_SHAPE` 输入。旧结果目录保留，统一视为 **pre-P0**；新日志�?`entry_version=p0_gray240x160_single_capture`�?

**同帧与缺数据�?* 每次取图前后各读一次状态；`capture_reason()` 检�?RGB 形状、代次变化、帧号倒退/偏差、状态缺失。默�?`--max-capture-frame-skew 0`；不合格样本�?`type=capture_mismatch` 并计数，不进�?V8 推理。新�?`--save-rgb-every N` 可在真人试跑时保存原�?RGB PNG�?

**离线尺寸回归�?* 新增 `SupervisedLearning/p0_size_regression.py`，在 `run_09/10` �?1,662 帧上比较旧尺寸（`resize_nearest(gray,(160,240))` �?240×160）与原生 160×240�?

- 动作改变 **671/1,662�?0.373%�?*�?
- 与真人按键一致：原生 **1,170/1,634�?1.603%�?*，旧尺寸 **882/1,634�?3.978%�?*�?
- 与上游参�?883 相差 1，来�?mask 边界处理；方向和量级一致�?
- 结果：`SupervisedLearning/audio_eval/p0_size_regression.json`�?

**单元测试�?* `SupervisedLearning/p0_checks.py` 覆盖左右映射、RGB/灰度形状、旧 bug 形状、缺 RGB、代次变化、帧偏、缺失状态和错误形状拒绝，全部通过。`in_game_audio_demo.py --self-test` 也通过，并新增 `left_right_mapping` �?`shape_checks`�?

**P0 首次烟测结果（失败，已修复入口）�?* 2026-12-13 �?`p0_smoke_60s` 运行 134 秒，`decisions=0`，`capture_mismatches=1381`：`frame_skew_2=1197`、`frame_skew_3=178`、`frame_skew_4=6`。原因是旧的 `SHOT` �?`READ` 是两次独立回调，截图和快照之间推进了 2�? 帧；严格 `--max-capture-frame-skew 0` 把所有样本都丢弃。该目录保留为失败记录，不作�?P0 数据�?

**修复�?* 只读 Lua 新增 `SHOTREAD` 命令，在同一�?frame 回调里先 `emu:screenshot`，再返回同一帧的 `snapshot(request)`；Python �?`capture_rgb_same_frame()` 等截图文件更新并读取�?RGB，不再分开�?`READ` �?`SHOT`。`capture_reason()` 仍保留，用于检�?RGB 形状、代欰��帧号缺失等�?

**当前哈希�?*
- `in_game_audio_demo.py` SHA256 `eb504e48�?ff72976`（P1�?
- `p0_checks.py` SHA256 `826bb948�?84e91`
- `p0_size_regression.py` SHA256 `9cf5632f…a897b4f`
- 本地补丁 `audio_eval/audio_branch_local.patch` 已更新�?

**P0 复测通过�?026-12-13）�?* `p0_smoke_60s_v2`�?,086 次决策�?4.76 秒、实�?12.81 Hz；`capture_mismatches=0`，全�?`capture_frame_skew=0`；RGB 形状全部 `(160,240,3)`，灰度全�?`(160,240)`，代次全�?0，`entry_version` 全部正�。保存了 73 张原�?RGB PNG。静音模�?`spoken_requests=0` 符合预期。V8 与同帧玩家按键（�?1/17/33）一�?**712/1,018�?9.94%�?*，与离线原生灰度 71.60% 同量级。日志副本：`SupervisedLearning/audio_eval/20261213_p0_smoke_v2/`。P0 通过，进�?P1 双路记录�?

#### 12.9.7 P1 双路记录已接入（2026-12-13�?

**独立道路 PD 工作区�?* 按上游固定提�?`bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b` 创建独立 worktree：`external/prediction-road-pd`。使�?`prediction/src/road_follow.RoadFollower`，配�?`examples/road_race_controller.json`（`k_d=6, max_hold_decisions=40, recovery_u=0.85`）和 `examples/road_follow_widths.json`。不改现有语音工作区和未提交改动�?

**新增入口参数�?*
- `--advisor v8|road-pd|hybrid`，默�?`v8`�?
- `--shadow-pd` / `--no-shadow-pd`，默认开启后�?PD�?
- `--player-feedback on|off`，默�?`off`�?
- `--mute`（等�?`--no-speech`）；
- `--speech-actions all|turns`，默�?`turns`（首版只提示左右）；
- `--pd-config`、`--pd-widths`、`--pd-direction-threshold`、`--pd-min-confidence`、`--pd-strong-threshold`、`--v8-margin-threshold`�?

**V8 候选：** softmax 后按 checkpoint �?`class_masks` 映射；统一右正左负 `s_v8=P(17)-P(33)`，同时记�?top1-top2 margin；margin 低于阈值时�?`uncertain`，不把低置信单帧当转向�?

**道路 PD�?* 每局持久一�?`RoadFollower`，以原生 RGB 调用 `update(rgb, {})`（不�?`terrainType`；首版只视觉）。记�?`u, fresh, mode, confidence, e_lat, target_offset, derivative, recovery, mask`。按帧号检查间隔：偏离 4 帧时重置 `filtered`/`previous_error`/`lost` 和导数历史，`pd_streak=0`，等连续两个 4 帧间隔后才允�?PD 参与；`fresh=False`、`held`、`lost_straight` 均不产生新候选�?

**融合记录�?* 同时�?`v8_direction`、`pd_direction`、`selected_direction`、`hybrid_conflict`、`suppressed_reason` �?`speech_mask`。首版规则按 12.9.3：同向�认；明�相反或一方直行一方转向暂缓；V8 不�定且 PD 连续可靠、`|u|>=strong` 时才�?PD；玩家反馈开启时，玩家已同向或按键缺失则静默。默�?`advisor=v8`，PD 只记录、不改变主提示�?

**P1 烟测命令（静音，只验证双路记录）�?*

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\p1_shadow_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --no-speech `
  --advisor v8 `
  --shadow-pd `
  --save-rgb-every 15 `
  --max-capture-frame-skew 0 `
  --duration 0 `
  --inference-hz 15
```

�?60 秒后输入 `end`，反�?`summary.json` �?`events.jsonl`。重点看 `v8_direction`、`pd_u/pd_fresh/pd_mode/pd_usable`、`pd_frame_delta` 分布、`pd_reset_count`、`hybrid_conflict`，以�?`pd_usable` 覆盖率是否足够。P1 只验证记录与时间对齐，不做语�?A/B�?

### 13. V8+PD 自动驾驶前置验收�?026-12-13�?

**原因�?* 如果 V8+PD 自己都不能稳定开车，就不能让盲人听它的语音建议。因此先做独立的写键控制实验，��?V8/道路 PD 闭环能力，再继续 P1 的人类在环记录。该实验**不属�?P1 只读入口**，两者日志分开�?

**新增入口�?* `SupervisedLearning/v8_road_pd_drive.py`（SHA256 `02cae83c�?5eab4`）�?
- `--mode pd`：只用道�?PD，失效时 V8 fallback�?
- `--mode fusion`：`command = w_v8*S_v8 + w_pd*u_pd`，默认改�?`0.6/0.4`，阈�?0.15�?
- `--mode v8`：V8 单独对照�?
- `--pd-scale` 默认 `1.0`，保�?`road_race_controller.json` 的分支参数不变；只有显式实验才缩放；
- `--pd-normalize-dt` 默认开启：帧间�?5�? 帧时�?`4/frame_delta` 缩放 `k_d`，不再每步清空导数；间隔 �? �?>8 才重置；
- 保留 0.3 秒转向限制；日志记录 `source`、`pd_u/pd_fresh/pd_mode`、`pd_scale`、`pd_effective_kd`、动作和遥测�?

**测试顺序�?*

1. **先跑 PD-only**，�认道路模块和起点正常�?

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode pd `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_pd_branchparams
```

2. �?PD-only 不再过度转向，再�?**fusion**�?

```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode fusion `
  --w-v8 0.6 --w-pd 0.4 --threshold 0.15 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_fusion_6040_branchparams
```

3. 只有 V8+PD 能稳定完�?接近 V8，才回到 P1 �?60 秒静音人类在环记录；否则先调 PD 权重/阈值或放弃融合，不用盲测语音�?

**判读�?* �?`finished`、`max_lap/max_cp`、`source_counts`、`pd_reset_count`，以�?`decisions.jsonl` 卡住前的 `source` �?`pd_u`。PD-only 失败说明道路模块/起点问题；PD-only 正常�?fusion 失败说明 V8 权重或融合阈值有问题；两者都正常才值得进入人类在环�?

#### 13.1 首轮控制结果与修正（2026-12-13）

- **PD-only（旧版，未传 terrainType）**：1,894 次决策，`pd=1,385`、`v8_fallback=509`；最后 lap=2、cp=16，`isGoingBackwards=24`，已经掉头/逆行，未完成。
- **Fusion 0.4 V8 / 0.6 PD（旧版）**：仅 236 次决策后卡死；129 次 `isGoingBackwards`，lap=0、cp=4。
- **关键发现：** 两个日志的 `pd_reset` 几乎每步都为真（PD-only 1,893/1,894，fusion 235/236），因为实际帧间隔是 5–7 帧而不是 4；道路 PD 的 D 项长期被清空，只剩饱和的 P 输出，`u` 经常 ±1。
- **用户判断成立：** PD 转向量太大；60% V8 + 40% PD 比原来的 40/60 合理。

**查到的分支参数：** `RoadFollowConfig` 默认 `lookahead_row=88, k_lat=.15, k_look=2, k_head=0, k_d=10, smoothing=.6, max_hold=4, deadband .08/.03, reversal .12, pulse 1, recovery .7, max_steer 5`；整场预设 `road_race_controller.json` 覆盖 `k_d=6, max_hold_decisions=40, recovery_u=.85`，其余沿用默认。`road_time_trial_controller.json` 是 Time Trial 的一圈参数，不用于 GP。

**时序问题：** 分支成功实机使用 `road_bridge` 锁步，STEP 恰好前进 4 帧；我们的 `v8_road_pd_drive.py` 用自由运行的 common bridge，实测间隔 5–7 帧，导致 `pd_reset` 每步触发、D 项被清空。先缩小 PD 增益是在补偿我们自己的时序问题，不是分支参数的问题。

**修正：** `--pd-scale` 默认改回 **1.0**；fusion 权重改为 `w_v8=0.6, w_pd=0.4`；`--pd-normalize-dt` 默认开启，按实际帧间隔缩放 `k_d`，只有间隔 ≤0 或 >8 才重置，以近似锁步行为。

#### 13.2 大弯卡死的原因与草地恢复修正（2026-12-13）

**复测结果：**
- `v8_road_pd_pd_branchparams`：1,176 次决策，567 次 `isGoingBackwards`；最后 lap=2、cp=0，`terrainType=4`，PD `held/lost_straight`，车辆在掉头。
- `v8_road_pd_fusion_6040_branchparams`：990 次决策，310 次 `isGoingBackwards`；最后 lap=2、cp=8，同样在草地上 PD 方向翻转。
- 两次首次 `isGoingBackwards=24` 都发生在 `terrainType=4` 附近；此前 PD `fresh` 丢失，进入 `held`，`u` 仍保持 / 跳到 ±0.85–1.0。

**原因：** 分支 `RoadFollower.control()` 在 `fresh` 时如果 `state['terrainType']==4`，会用可见路边/中心符号触发恢复（`recovery_u`）。我们的控制脚本一直传 `follower.update(rgb, {})`，把这条草地恢复关掉了；结果在终点后的大弯/草地上，PD 失路后只能保持旧方向或直行，V8 fallback 又已经来不及，车辆就掉头。

**修正：**
- `v8_road_pd_drive.py` 新增 `--pd-use-terrain`，默认 **开启**；控制实验把 `terrainType` 传给 `RoadFollower`，与分支 `autodrive_road` 一致。
- `--pd-scale` 保持 **1.0**，`road_race_controller.json` 参数不变；fusion 仍 `w_v8=0.6, w_pd=0.4`；`--pd-normalize-dt` 仍开启。
- 日志新增 `pd_terrain`、`pd_recovery`。

**PD-only 结果（成功）：** `v8_road_pd_pd_terrain`：836 次决策、92.80 秒、`finished=true`、`max_lap=3`、`max_cp=28`、0 次逆行，145 次 PD recovery。说明分支参数 + terrainType 恢复 + 60/40 前的 PD-only 已经能完成三圈。

#### 13.3 Fusion 恢复旁路失败：停止融合，保留 PD-only（2026-12-13）

**第二次恢复旁路结果（更差）：** `v8_road_pd_fusion_6040_recovery_held` 只跑了 362 次决策，254 次逆行，最后 lap=0、cp=16，未完成。`source_counts` 为 `pd_recovery=279`、`fusion=77`、`v8_fallback=6`。

**为什么更差：** 恢复旁路把绝大多数步都切成了 `pd_recovery`，但此时道路 PD 的 `u` 本身在 ±0.85/±1 之间来回翻；绕过 60/40 后，没有任何 V8 阻尼，车辆直接被 PD 的摆动带着掉头。最后 10 步 `pd_u` 从 −0.85 跳到 +1.0 又回 −1.0，`executed_label` 在 Left/A/Right 之间反复。恢复旁路不是稳定器，反而放大了 PD 在草地/逆行的振荡。

**结论：**
- **V8+PD fusion 不成立**：正常路段没有明显收益，撞墙后也没有继承 V8 的回正能力；两次恢复旁路都失败，第二次更差。
- **PD-only + terrainType 是当前唯一被实机证明能完赛的方案**：`v8_road_pd_pd_terrain` 836 次决策、92.80 秒、三圈、0 次逆行。
- 不再在 fusion 上继续调权重/旁路；这属于负结果。

**下一步：** 自动驾驶基线改用
```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py --mode pd --pd-use-terrain ...
```
若要继续路线 1 的语音辅助，应以 PD-only 作为参考控制源，或单独比较 V8-only；不再使用 V8+PD fusion。`fusion_recovery` 保留为实验开关，但不作为推荐配置。

#### 13.4 按用户方案改为 75% PD + 25% V8（2026-12-13）

**当前代码默认（本轮已改）：**
- `--mode fusion`：`command = 0.25 * S_v8 + 0.75 * u_pd`，阈值 0.15；
- `--fusion-recovery` 默认关闭（不再让 PD recovery 绕过融合）；
- 新增 `--wrongway-v8`，默认关闭；开启后 `isGoingBackwards != 0` 时直接使用 V8 mask，让 V8 负责撞墙/逆行回正，回到正常状态后再恢复 75/25。

**理由：** PD-only 已实机完成三圈（836 次决策、92.80 秒、0 次逆行），所以 PD 应为主；V8 只作为 25% 微调。之前 60/40 + PD recovery 旁路是在 PD 已摆动时进一步放大 PD，因此更差。现在先测纯 75/25，再测“75/25 + V8 逆行覆盖”。

**先测纯 75/25：**

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode fusion `
  --pd-use-terrain `
  --w-v8 0.25 --w-pd 0.75 --threshold 0.15 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_fusion_2575
```

若仍卡墙/逆行，再测 V8 回正覆盖：

```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode fusion `
  --pd-use-terrain --wrongway-v8 `
  --w-v8 0.25 --w-pd 0.75 --threshold 0.15 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_fusion_2575_v8rec
```

当前 `v8_road_pd_drive.py` SHA256 `2431967d…2d0890`。判读：纯 75/25 若能保持 PD-only 的稳定性，优先保留；若只在逆行时出问题，`v8_wrongway` 的步数和时机再单独调，不要同时改权重。

#### 13.5 纯 75/25 通过（2026-12-13）

`v8_road_pd_fusion_2575` 实机结果：

- **finished=true**，944 次决策、103.02 秒、`max_lap=3`、`max_cp=28`；
- `source_counts`：`fusion=855`、`v8_fallback=89`；
- `pd_reset_count=5`；
- 动作：Left 432 / Right 307 / A 205；
- `isGoingBackwards` 分布：0=130、8=748、16=34、24=32；真正逆行读数 66 次，但最终完成三圈。

**结论：** `w_v8=0.25, w_pd=0.75`、`fusion_recovery=false`、`wrongway_v8=false` 是当前可用的 V8+PD 自驾配置。`--wrongway-v8` 没有使用，说明纯 75/25 已能完成；自动驾驶基线保留这个配置，不再调 fusion 旁路。

**下一步：** 回到人类在环 P1 烟测（只读、静音、V8/PD 记录），确认实时采集和按键读取；随后进入 P2 语音调度和 P3 A/B/C。

#### 13.6 P1 人类在环烟测结果与 PD 覆盖修正（2026-12-13）

`p1_shadow_60s`（人类驾驶，静音）：

- 1,091 次决策、85.12 秒、12.82 Hz；`capture_mismatches=0`，所有 RGB `(160,240,3)`、灰度 `(160,240)`、`capture_frame_skew=0`；
- 玩家按键分布：A=691、Left=242、Right=92、Release=66；
- `v8_direction`：straight 576、left 273、uncertain 141、right 101；
- 道路 PD `pd_fresh=1083/1091`，但 `pd_usable` 只有 **318/1091（29.1%）**，`pd_reset_count=464`；
- `speech_requests=374` 只是候选记录，`spoken_requests=0` 符合静音预期。

**问题：** P1 入口仍按“帧间隔必须等于 4”重置 PD；实际间隔是 4/5/6/7（4=626、5=218、6=204、7=41），所以近一半步骤重置导数，`pd_streak` 很难到 2，PD `usable` 覆盖只有 29%。这不是 PD 感知丢失；`pd_fresh` 实际是 99.3%。

**修正：** `in_game_audio_demo.py` 增加 `--pd-normalize-dt`，默认开启：间隔 5–8 帧时把 `k_d` 按 `4/frame_delta` 缩放，并继续累计 streak；只有间隔 ≤0 或 >8 才重置。日志新增 `pd_effective_kd`。当前脚本 SHA256 `2abe5005…02cb57`。

**复测通过（2026-12-13）：** `p1_shadow_60s_v2` 1,136 次决策、88.61 秒、12.82 Hz；`capture_mismatches=0`，RGB/灰度形状和 `capture_frame_skew=0` 全部正常；`pd_fresh=1,100`、`pd_usable=1,097（96.6%）`、`pd_reset_count=1`；玩家按键分布 A=731、Left=248、Right=88、Release=57（另有 12 条同时按/异常键，已记录）；静音 `spoken=0`。P1 通过。

**PD 方向覆盖：** `pd_direction` left 565、right 444、straight 88、uncertain 39；V8 `uncertain` 160。P1 只验证记录，不评价提示优劣。

**下一步：P2 语音调度。** 视觉继续约 15 Hz；语音最快 1 秒启动一次，播放期间不叠音/不截断，只保留最新有效候选；记录候选→起播、起播间隔和玩家按键变化，再做 P3 A/B/C。

#### 13.7 P2 语音调度已实现（2026-12-13）

**实现：** `in_game_audio_demo.py` 新增 `--scheduler {legacy,p2}`，默认 `p2`；`AdviceScheduler` 做非阻塞调度：
- 相邻两次实际起播至少 `--speech-min-interval 1.0` 秒；
- 播放期间不叠音、不截断；新候选只覆盖 pending，不排队；
- 候选与上次已播相同则静默；无候选/静音/过期不补播；
- 使用短词 `Left / Right / Straight`，默认 `--speech-actions turns`，直道可长期安静；
- 视觉循环不等待 TTS；记录 `scheduler_reason`、`audio_active`、候选、起播和结束时间。
- `SupervisedLearning/p2_checks.py` 覆盖最短间隔、busy 阻塞、重复候选、无候选、播放中视觉继续更新，全部通过。
- `SupervisedLearning/p2_audio_stats.py` 统计推理 Hz、帧间隔、PD 覆盖率、起播间隔、候选→起播延迟、follow rate、播放中视觉是否继续。

当前 `in_game_audio_demo.py` SHA256 `18eb9762…93c32d`。

**P2 测试命令（B 组：V8 事件语音，不依据玩家按键抑制）：**

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\p2_v8_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --advisor v8 `
  --shadow-pd `
  --player-feedback off `
  --scheduler p2 `
  --speech-actions turns `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 220
```

跑完 60 秒输入 `end`，然后：

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\p2_audio_stats.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --speech-events (Join-Path $OUT "speech_events.jsonl") `
  --output (Join-Path $OUT "p2_stats.json")
```

重点看：`speech_intervals.min >= 1.0`、`speech_outcomes` 无 cancelled、`vision_during_speech.active_hz` 是否仍接近 12–13 Hz、`scheduler_reasons` 中 `busy/cooldown` 是否合理。P2 通过后再做 C 组：`--advisor hybrid --player-feedback on`。

#### 13.8 P2 B 结果与 WAV 预缓存/C 组配置（2026-12-13）

**P2 B 实测（`p2_v8_60s`）：**
- 937 次决策、73.08 秒、12.82 Hz；19 条播报（Left 10、Right 9）。
- `speech_intervals`：median 2.63 秒、min 1.50 秒、无 <1 秒。
- `scheduler_reasons`：`duplicate=511`、`no_candidate=393`、`busy=14`、`spoken=19`。
- `candidate_to_speech` median 5.7 ms、P95 19.6 ms：调度器不是延迟来源。
- 播放时视觉 `active_hz=5.26`，静音 `idle_hz=7.87`：PowerShell TTS 仍在抢资源。
- V8 方向 straight 296、uncertain 97；PD left 564、right 252。B 组只听 V8，所以 PD 已识别的转向没有播。

**诊断：**
- 1 秒是**最小起播间隔**，不是固定节拍；旧 PowerShell 语音本身 1.4–1.6 秒，不能叠音，间隔自然 1.5–2.6 秒。
- “要转了但没说话”主要是 B 组只信 V8；C 组必须用 `--advisor hybrid`。
- 播放时推理掉到 5.26 Hz 是每条语音启动一次 PowerShell 造成的。

**已实现：** `CachedWavSpeech` 预缓存 Left/Right/Straight 到 `output/tts_cache/*.wav`，用 `winsound` 异步播放；启动时预生成，之后播放不再启动 PowerShell。300 WPM 下实测 clip 时长约 Left 0.724 s、Right 0.644 s、Straight 0.764 s；scheduler 会自动用最长 clip 设置 busy 时间。新增 `--speech-repeat-seconds`，可选重复同一方向（默认 0，C 组用 1.2 秒加快播报频率）。当前脚本 SHA256 `67c7e030…6bb84e`。

**C 组测试命令（hybrid + 玩家反馈 + WAV 缓存）：**

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\p2_c_hybrid_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --advisor hybrid `
  --shadow-pd `
  --player-feedback on `
  --scheduler p2 `
  --speech-actions all `
  --speech-min-interval 1.0 `
  --speech-repeat-seconds 1.2 `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 300
```

跑 60 秒后 `end`，用同一 `p2_audio_stats.py` 统计。预期：起播间隔约 1.0–1.5 秒、播放时推理 Hz 接近静音、PD 的左右候选能进入提示；若直道误播 Straight 太多，再把 `--speech-actions` 改回 `turns`。

#### 13.9 C 组结果与“没有 Accelerate”修复（2026-12-13）

**C 组实测 `p2_c_hybrid_60s`：**
- 1,108 决策、86.46 秒、12.81 Hz；59 条播报，全部 completed。
- 语音：Left 33、Right 26、**Accelerate 0**。
- 起播间隔 median 1.344 秒、min 1.008 秒、<1 秒 0；WAV 时长 0.64–0.72 秒。
- 播放时视觉 6.05 Hz，静音 7.05 Hz；比 B 组 5.26 Hz 明显改善。
- `scheduler_reasons`：`no_candidate=667`、`duplicate=291`、`busy=72`、`spoken=59`、`cooldown=19`。
- `follow_rate=25/59=0.424`；PD usable 684/1108 (61.7%)。

**没有 Accelerate 的原因：**
- 旧 hybrid 规则把 `v8_direction == "straight"` 或 `pd_direction == "straight"` 一律改成 `uncertain`。
- 事件统计：`selected_direction` 只有 uncertain 498、left 361、right 249，**straight 0**；scheduler 永远拿不到 mask 1，所以不可能播报。
- 同时 mask 1 的文本原来叫 `Straight`，不是用户要的 `Accelerate`。

**已修复：**
- 抽出 `hybrid_direction()`：V8 直行且 PD 不是强转向 → `straight`；PD 强转向 → PD 方向；PD 直行且 V8 左右 → 保留 V8 转向；V8/PD 左右冲突 → `uncertain`。
- mask 1 文本改为 `Accelerate`，WAV 预缓存增加 `Accelerate`（300 WPM 下 0.824 秒）。
- 用 C 组历史事件回放新规则：1,108 次决策中 **124 次会选 straight/Accelerate**；selected 变为 left 482、right 313、uncertain 189、straight 124。
- `p2_checks.py` 增加 hybrid 方向测试，全部通过；当前 `in_game_audio_demo.py` SHA256 `67c7e030…6bb84e`。

**下一轮 C 组：** 用同一命令重跑，建议输出目录 `p2_c_hybrid_accel_60s`；重点看 `speech_texts` 是否出现 `Accelerate`，以及左右提示是否仍及时。

#### 13.10 新 C 组复测：Accelerate 仍偏少，继续修正（2026-12-13）

**`p2_c_hybrid_accel_60s` 结果：**
- 1,177 决策、91.83 秒、12.82 Hz；77 条播报，全部 completed。
- 语音：Left 36、Right 26、**Accelerate 15**（已从 0 变成 15，但只占 19%）。
- 起播间隔 median 1.094 秒、min 1.005 秒、<1 秒 0。
- 播放时视觉 7.40 Hz，静音 5.42 Hz；WAV 后端正常。
- `selected_direction`：left 521、right 323、uncertain 199、straight 134。
- `scheduler_reasons`：`duplicate=435`、`no_candidate=383`、`busy=238`、`spoken=77`、`cooldown=44`。
- `follow_rate=25/62=0.403`；PD usable 744/1,177 (63.2%)。

**为什么 Accelerate 仍少：**
- 新规则让 PD 强转向覆盖了 V8 直行：346 次 V8 straight 中，约 213 次 PD 强转向，最终只有 134 次选 straight。
- 这段日志里，V8 straight + PD 强转向时，玩家实际动作是 straight 163 次、left 17、right 19、release 14；**PD 强转向多数是误报**，把本该 Accelerate 的片段改成了转向提示。
- scheduler 的 busy/cooldown/duplicate 又挡掉一部分 straight 提示，所以只剩 15 次 Accelerate。

**再次修正：**
- hybrid 改为**优先信任 V8 的 straight**：V8 直行时直接选 `straight`，不再被 PD 强转向覆盖；PD 强转向只在 V8 为 `uncertain` 时接管。
- 保留：V8/PD 同为左右且同向 → 该方向；左右相反 → `uncertain`；PD straight + V8 左右 → 保留 V8 转向。
- 历史 C 日志回放：selected 变为 left 389、straight 347、right 242、uncertain 199；按 scheduler 模拟约 82 条播报，其中 **Accelerate 31**、Left 31、Right 20。
- `p2_checks.py` 全部通过；当前 `in_game_audio_demo.py` SHA256 `0938804b…f92973`。

**下一轮：** 仍用 C 命令重跑，新目录建议 `p2_c_hybrid_accel2_60s`；这次应该能明显听到 Accel，同时 PD 仍只在 V8 不确定时补转向。

#### 13.11 C 组第三轮：前进过多、右转误报修正（2026-12-13）

**`p2_c_hybrid_accel2_60s` 结果：**
- 1,486 决策、116.02 秒、12.81 Hz；94 条播报，全部 completed。
- 语音：Accelerate 33、Left 34、Right 27。
- 起播间隔 median 1.178 秒、min 1.005 秒、<1 秒 0。
- `follow_rate=37/61=0.607`；PD usable 1,022/1,486 (68.8%)。
- `selected_direction`：left 537、right 399、straight 369、uncertain 181。

**用户反馈：**
- Accelerate 仍然太多。
- 有时本来该左转，却报了 Right。

**日志原因：**
- 33 次 Accelerate 中，10 次玩家已经按着 A，10 次玩家正在左转，8 次正在右转，只有 5 次玩家处于 release；已经在前进或转弯时再报 Accelerate 很吵且容易误导。
- Right 播报 27 次中，24 次玩家当时在按 A，2 次玩家已经在左转；有 1 次 Right 后 1 秒玩家实际左转。
- V8 uncertain + PD 强右转时，V8 的 top class 其实是 A；PD 覆盖造成了“本该左转却报右转”的案例之一。

**本轮修正：**
- `player_feedback=on` 时，`straight` 候选在玩家已按 A 或正在左右转时静默，不再重复报 Accelerate。
- 玩家正在左/右转时，不再播报相反方向，避免“我在左转它却报右转”。
- `hybrid_direction()` 增加 V8 top class：V8 uncertain 且 top 是 straight 时，不让 PD 强转向覆盖；top 与 PD 相反时判冲突。
- 历史日志回放：约 82 条播报，**Accelerate 5**、Left 42、Right 35；Accelerate 只在玩家松开 A 时出现。
- `p2_checks.py` 全部通过；当前 `in_game_audio_demo.py` SHA256 `e19991cb…9fe3b`。

**下一轮：** 新目录用 `p2_c_hybrid_accel3_60s`。这次重点确认 Accelerate 明显减少、左转时不再报右转；若觉得 Accel 太少，可再单独放宽“已按 A 时静默”这一条。

#### 13.12 回滚玩家按键抑制（2026-12-13）

- 用户指出 13.11 的两条修正不成立：测试者是视力正常玩家，按键反映的是他看到赛道后的操作；盲人用户看不到赛道，不能用玩家实际按键去抑制语音。
- 已回滚：
  - 不再因为玩家已按 A 或正在转弯而静默 Accelerate；
  - 不再因为玩家正在左/右转而静默相反方向提示。
- 保留原有 `player_feedback=on` 行为：玩家已同向转弯时静默同一提示；`player_missing` 静默。
- 保留 `hybrid_direction()` 的 V8 top class 保护：V8 uncertain 且 top 是 straight 时不让 PD 强转向覆盖；top 与 PD 相反时判冲突。
- 当前 `in_game_audio_demo.py` SHA256 `7c0c6082…5a0893`；`p2_checks.py` 通过。
