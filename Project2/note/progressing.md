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
