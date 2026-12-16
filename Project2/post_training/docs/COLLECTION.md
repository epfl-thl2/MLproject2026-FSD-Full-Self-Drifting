# 采集交互说明（Collection Interaction）

本文档说明 Stage 2 采集工具在 **Recovery** 与 **Racing** 两种模式下，操作员与采集程序的交互方式。所有按键均为"轻点一下"（不要长按），且**仅在 mGBA 为前台窗口时生效**。

## 1. 启动

```bash
cd Project2/post_training/SupervisedLearning

# Recovery 单案例示例
KMP_DUPLICATE_LIB_OK=TRUE python collect.py \
  --checkpoint ../../SupervisedLearning/checkpoints/bc_model_v8.pt \
  --state checkpoints/mgba_start.state \
  --mode recovery \
  --perturbation-mask 0x21 --perturbation-frames 6 \
  --output-dir /tmp/collect --force --no-wait --no-status-window
```

启动后：

1. 终端打印生成的 Lua 脚本路径（`tmp/state_reader.lua`）。
2. 在 mGBA 中 `Tools > Scripting` 加载该脚本。
3. 程序自动执行**启动自检**（暂停 → 恢复 → 载入起点存档），通过后显示 `SELF-CHECK PASSED`。

> macOS 下 torch 与其他库的 OpenMP 运行时会冲突，需加 `KMP_DUPLICATE_LIB_OK=TRUE`。

## 2. 按键表

### 控制键

| 键 | Recovery | Racing | 作用 |
|---|---|---|---|
| `C` | ✓ | — | 扰动暂停后确认接管（进入 TEACHER CONTROL） |
| `T` | 紧急接管 | 接管 | 立即切换到人工驾驶 |
| `E` | 交还 | 交还 | 结束人工示范，交还 CNN |
| `Q` | 停止 | 停止 | 请求结束 session |
| `Y` | 保存 | 保存 | 案例结束 / 停止时保存 |
| `N` | 重试 | 重试 | 丢弃并重试当前案例 |
| `D` | 丢弃 | 丢弃 | 丢弃并进入下一案例 |

### 驾驶键

| 键盘 | GBA |
|---|---|
| `X` | A（加速） |
| `Z` | B |
| `S` | R |
| `↑ ↓ ← →` | 方向键（转向） |
| `↓` + `Z` | 倒车 |

## 3. Recovery 模式流程

```
MODEL DRIVING
  → DISTURBANCE IN PROGRESS
  → 游戏内暂停菜单（Continue / Retry / Quit）
  → READY FOR TEACHER
  → 按 C
  → TEACHER CONTROL
  → 按 E
  → MODEL RESUMED
  → 案例完成自动保存
```

| 阶段 | 现象 | 操作 |
|---|---|---|
| MODEL DRIVING | CNN 自动驾驶 | 无需操作 |
| DISTURBANCE IN PROGRESS | 注入扰动（如 A+Left） | 无需操作 |
| 暂停菜单 | 游戏弹出 Continue/Retry/Quit；终端打印 `pause detected:` | 无需操作（自动识别，`Continue` 用 A 键自动选择） |
| READY FOR TEACHER | 等待接管确认 | **把 mGBA 点到前台，按 `C`** |
| TEACHER CONTROL | 终端打印 `resume detected:`；人工驾驶示范 | 用驾驶键示范，全程被记录 |
| MODEL RESUMED | 按 `E` 后 CNN 接管 | 无需操作 |
| 案例完成 | 自动保存并进入下一案例 | 无需操作 |

## 4. Racing 模式流程

### 4.1 自动教师（`--racing-auto-teacher`）

```
TEACHER CONTROL（从第一帧起由你驾驶）
  → 按 E 交还（可选）
  → 完赛 / 按 Q 结束
```

从第一帧就进入人工驾驶，无 `C`、无扰动。

### 4.2 手动接管（默认）

```
MODEL DRIVING
  → 按 T
  → TEACHER CONTROL
  → 按 E
  → MODEL RESUMED
```

## 5. 案例结束与停止

- **CASE COMPLETE**：自动保存（无需按键）。也可用 `Y`=立即保存、`N`=重试本案例、`D`=丢弃进下一案例。
- **STOP REQUESTED**（按 `Q` 后）：`Y`=保存并结束 session、`N`=丢弃并结束 session、`C`=取消停止。

## 6. 注意事项

1. **按键只在 mGBA 前台生效**：`C`/`T`/`E`/`Q`/`Y`/`N`/`D` 及驾驶键都经过前台窗口校验，按之前务必把 mGBA 点到前台；终端在前台时按键会被静默忽略。
2. **松开所有驾驶键仍处于 TEACHER CONTROL**，且仍被记录。
3. **暂停/恢复自动完成**：扰动结束后程序自动暂停游戏并识别暂停菜单，`Continue` 通过注入 A 键自动选择，无需手动选择 Retry/Quit。
4. **连接状态**：若 Lua 桥接断开，终端会打印 `BRIDGE RECONNECTING` / `BRIDGE RECONNECTED`（自动重连）或 `BRIDGE ERROR`（重连失败，需人工介入），不会让车辆无提示停住。
5. **不修改模型**：采集过程只注入输入与保存示范，不会改动 `bc_model_v8.pt` 或 V8 动作空间（A=1、A+Right=17、A+Left=33）。
