# Stage 5.5 前置：Frame-lock & Deterministic Snapshot Recovery

## 1. 调查结论

Stage 5.2 的 repeatability FAIL 不是 savestate 本身的问题，而是控制桥的时序问题：

- Lua 命令只在 `frame` callback 内的 `tick()` 中处理，且每次只解析一条换行命令。
- `LOAD`、`SHOT`、`READ`、`STEP` 是四次独立 TCP 往返；每次往返至少消耗一个 emulator 帧。
- `Stage5Snapshot.capture()` 原顺序是截图 → READ → SAVE，三个动作不在同一帧。
- `Stage5Snapshot.restore()` 原顺序是 copy → RELEASE → LOAD → `sleep(0.05)` → READ → 再截图；`sleep` 本身约等于 3 帧自由运行。
- 模型推理发生在截图/READ 之后、STEP 之前，模拟器在推理期间继续跑。
- 游戏内“暂停”只是菜单状态；frame callback 与 socket 仍在运行。仓库中没有任何 `emu:pause` / `emu:runFrames` / `callbacks:pause` 证据，不能假定 mGBA 0.10.5 支持“暂停中继续回调”。
- savestate 只含 emulator 内部状态；Lua 的 `stepKeys/stepFramesRemaining/releaseStepKeys/actionQueue` 与 Python 的 limiter/counters/time bases 不在其中。原 `current_keys` 只作为 metadata 返回，从未回注。

因此“放宽容差”不是方案；需要把 LOAD、观测捕获、按键武装和帧边界放进同一个 Lua 帧回调/回调队列。

## 2. 选定方案

不替换默认推进机制。新增一组可选原子命令，只有显式 `--frame-lock` / `frame_lock=True` 时启用：

| 命令 | 作用 |
|---|---|
| `ATOMIC_CAPTURE` | 在一个 `frame` callback 内 `saveStateFile` + 截图 + 返回该帧 telemetry，快照与 state、observation 同帧。 |
| `ATOMIC_LOAD` | 在一个 callback 内 `loadStateFile` + 武装 `mask` hold + 截图 + 返回 telemetry；不 RELEASE、不 sleep。 |
| `ATOMIC_STEP` | 在一个 callback 内武装精确 `frames` 帧按键，并在目标帧返回 telemetry + 截图；若 Python 错过启动边界则明确报错 `atomic_step_missed`，不静默漂移。 |
| `ATOMIC_SEQUENCE` | 完全在 Lua 侧执行“加载 + 多段精确帧动作 + 每边界截图/telemetry”，Python 推理时间不参与分支起点。动作切换在 `keysRead` callback 的队列里完成，不受 frame callback 抖动影响。 |

回复中同一输出缓冲携带 telemetry 行 + ACK，避免额外的 READ 往返。`snapshot()` 中的 `frame`、`keys`、telemetry 与截图在 callback 内同帧产生。

### 为什么不是“暂停 mGBA”

暂停后没有 frame callback，封装在 callback 里的 socket tick 也无法接收 UNPAUSE。仓库没有可用的暂停中单步 API 证据。因此采用“在 callback 内原子组合 + Lua 侧动作队列”，而不是假设暂停接口存在。

## 3. 独立、可选、向后兼容

- Stage 1–4、Stage 3A/3B、原 Racing Mode、Passive Recorder 的默认行为不变。
- `Stage5Snapshot.capture()/restore()` 默认 `frame_lock=False`；即使 reader 具备 atomic 方法，也走原 real-time 路径。
- `stage5_env` 与 `stage5_repeatability` 新增 `--frame-lock`，默认关闭。
- 默认 control loop 仍使用 `capture_observation()` → `READ` → `step_keys()`。
- 原有 `STEP`、`RELEASE`、socket 生命周期和 generation 校验语义保持；新命令只是附加分支。
- 未修改模型结构、权重、采集数据或 Passive Recorder。

## 4. 修改文件与函数

| 文件 | 修改 |
|---|---|
| `Project2/ReinforceLearning/src/observation.py` | `LUA_TEMPLATE` 增加 `respond_atomic`、`sequence_tick`、`exact_tick`、`ATOMIC_CAPTURE/LOAD/STEP/SEQUENCE` 分支、`actionQueue` 键切换；`ObservationReader` 增加 `_atomic_path`、`_send_atomic_line`、`_receive_atomic`、`atomic_capture`、`atomic_load`、`atomic_step`、`atomic_sequence`、`wait_for_screenshot`、`capture_rgb_from`、`capture_gray_from`。 |
| `Project2/SupervisedLearning/src/stage5_env.py` | `Stage5Snapshot.capture/restore` 增加 `frame_lock` 开关；`build_parser()` 增加 `--frame-lock`；`run()` 在 frame-lock 模式下使用原子 initial capture/load 和 `atomic_step`，real-time 模式保持原循环；summary/events 标注 `propagation_mode` 与 `command_lag_frames`。 |
| `Project2/SupervisedLearning/src/stage5_repeatability.py` | 增加 `--frame-lock`；frame-lock 模式使用 `atomic_sequence` 和 Lua 写出的 boundary JSONL；PASS 条件新增 `frame_overshoot == 0`。 |
| `tests/test_stage5_env.py` | 新增原子命令、CLI 默认关闭、默认快照仍 real-time、原子快照恢复、atomic result 解析测试。 |

## 5. 当前状态与仍待实机验证

已完成自动化：全量 `unittest discover -s tests` 221 tests OK（5 个原有 skipped）。

尚未完成实机验证，因此**尚不宣称具备正式进入 Stage 5.5 Decision Exploration 的条件**。需要按交互方式逐阶段验证：

1. 加载新生成的控制 Lua，确认旧默认命令仍可用。
2. 同一 snapshot 重复加载 ≥10 次，real-time 与 frame-lock 分别记录基线。
3. 每次执行相同 4 帧动作与短动作序列，比较 observation hash、speed/time/lap/cp/keys 与终态。
4. 验证 `frame_overshoot`、`command_lag_frames`、`actual_frames` 是否为 0/1/4 的预期值。
5. 用 Combined 模型 `checkpoints/bc_stage4_combined.pt` 和相同起始状态分别跑 real-time / frame-lock，建立两个独立基线；不得把机制差异解释为模型性能提升。
6. 验证 Standing、Flying、Segment 三种 Stage 5.2 环境在两种模式下均可运行。
7. 回归 Stage 3A/3B、Racing Mode 与 Passive Recorder 默认行为。

本文件是技术调查与实现说明，不是最终验收报告。
