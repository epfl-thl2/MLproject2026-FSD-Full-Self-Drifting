# Stage 5.3 Human Passive Recording

被动录制：玩家在 mGBA 中正常玩 Mario Kart，采集工具只读观察，不驾驶、不 STEP、不暂停、不重载比赛、不注入按键。

## 启动

```bash
cd /Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning
../../.venv/bin/python passive_recorder.py \
  --collection-id human_passive_recording_integration \
  --output-dir stage5_3/integration_output \
  --port 0 \
  --capture-every 4
```

终端会打印：

```
PASSIVE RECORDER (read-only)
Load this script in mGBA: Tools > Scripting
Lua script: stage5_3/integration_output/<collection>/<session>/passive_state_reader.lua
Listener: 127.0.0.1:<port>  token=<token>
```

在 mGBA 中 **Tools → Scripting** 加载该 Lua 脚本，然后正常玩游戏。玩家无需按任何采集专用键（C/T/E/Y/N/D）。

Session 控制只在采集终端进行，不进入游戏按键：

- `START SESSION`：Lua 连接确认后自动进入；Dashboard 打印该状态。
- `END SESSION`：在终端输入 `end`（或 `stop` / `quit`），或按 Ctrl+C。Dashboard 打印 `END SESSION REQUESTED` 与 `END SESSION`，当前比赛按未完成归档，`session_summary.json` 自动写入，绝不重新写入已保存比赛。
- 退出只关闭 Python 侧 socket；mGBA 与游戏进程不受影响。

`--checkpoint-span <N>` 可显式指定 Reference checkpoint span（覆盖自动推断）。对历史 Session 做只读重算：

```bash
../../.venv/bin/python passive_recorder.py --analyze stage5_4/formal_output/<collection>/<session>
```

结果写到 `stage5_4/analysis/`，原始 JSONL / summary 保持不变。

macOS 上 `--port 0` 会为每个 Session 选择新端口，避免 mGBA 0.10.5
残留 listener 与下一 Session 冲突。

## 输出

```
stage5_3/integration_output/<collection_id>/<session_id>/
  passive_state_reader.lua        本次 Lua 脚本（只读）
  frames.jsonl                    全局逐帧记录
  session_summary.json            会话汇总
  screenshots/frame_<frame>.png   每 4 帧的 frame-bound 截图
  race_001/
    frames.jsonl                  该场比赛逐帧记录
    events.jsonl                  生命周期事件
    summary.json                  该场比赛汇总
```

逐帧记录格式（Lua 直接写）：

```json
{"schema":"stage5_3_frame_v1","frame":12345,"keys":513,"generation":0,"telemetry":{"lap":"...","cp":"...","time":"...","race_state":"...",...}}
```

- `keys` 是 `emu:getKeys()`，即模拟器中**实际生效**的 GBA 按键位掩码，不是 OS 键盘事件。
- `frame` 是 `emu:currentFrame()`，与 `keys`、telemetry 在同一帧回调中写入，避免 Python 网络/截图延迟导致标签错位。
- `screenshots/frame_<frame>.png` 在 Lua 帧回调内按帧号命名，文件名即 observation frame。
- `summary.json` 同时保存 `raw_key_counts` 与 `compatible_action_counts`（1=A、17=A+Right、33=A+Left），非法动作标 `unsupported_action_frames`，不强制转换。

## 数据隔离

- 输出在 `stage5_3/integration_output/`，不在 `demonstrations/` 下，不会被 `dataset.discover_runs()` 发现。
- manifest 标记 `data_source=human_passive_recording`、`split=integration_test`、`data_usage=human_raw_recording_not_training`；不会自动进入正式训练集。
- 本轮不生成监督 NPZ，不训练模型。

## 限制

- 当前 CNN 只支持 A/A+Left/A+Right；玩家使用 B、松键、刹车等会记录为原始按键但标记为不兼容。
- Snapshot 精确重复恢复（Stage 5.5 前置）仍未解决，本轮不做 Decision Exploration。
- 截图在帧回调内写文件，高频截图对模拟器性能有轻微影响；`--capture-every` 可调。
