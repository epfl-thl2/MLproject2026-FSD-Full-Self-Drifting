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
