# Future-frame prediction: data collection

本文说明数据采集和验证；预测模型与训练另见 [训练说明](../training/training.md)。采集本身不需要 PyTorch。

如需从手动驾驶中批量获得起点，使用新增的 [整圈录制与随机采样流程](manual_lap.md)，无需逐个手动保存存档。它生成的 `anchors.json` 可直接用于下文的分支采集命令。

目标样本：`(image_t, effective_mask) -> image_target`，默认保持同一动作 **60 次模拟器帧更新**，约 `60 / 59.7275 = 1.0046` 秒。两张图均为完整 HUD 在内的 `uint8[160,240]` 灰度图。

## 当前验证状态

- 2026-12-02 已安装官方 mGBA 0.10.5 并验证主窗口、Lua 5.4 和本机 TCP 发送；ROM 位于根目录 `emulator/` 并通过 SHA-1 校验。首个真实起点 `prediction_data/anchors/smoke01.state` 及 JSON 已保存（79,726 字节；遥测 frame=3759、lap=0、cp=8、speed=802 游戏内部单位）。配置详情见 [SETUP 第 11 节](../../../../docs/SETUP.md#11-windows-standalone-mgba--lua-collection-setup)。
- 已执行 Python 验证和 Lua 模拟接口测试。测试中的图片、内存、存档均为合成夹具，不是 Mario Kart 实验结果。
- 2026-12-02 首轮真实单起点采集已完成：`prediction_data/smoke_retry01` 和 `smoke_retry01_slow` 均接受 4 个分支（3 个动作 + 1 次重复），拒收 0。正常/延迟 0.5 秒接收的比较结果完全一致，`delay_check_passed=true`。四个分支均从 frame=3759 到 3819，60 次更新，每次一次按键读取；读取帧号等于对应更新帧号。已查看对照图，动作结果不同。这是单起点证据，尚未完成十起点覆盖验收。
- 已验证生成脚本、Lua 状态机、60 帧计数、多次输入读取、网络背压、恢复同一边界、重复动作、完整 NPZ 字段、拒收逻辑和按比赛划分。
- 已检查安装版 mGBA 的单起点三动作实验，以及 `lap01` 的 56 起点 A-only normal/slow 对照；仍未覆盖多场比赛和各种输入读取情形。报告中的 `live_emulator_verified` 和 `training_ready` 是保守的人工审核门槛，程序不会自动设为 `true`。诊断训练使用显式 `--fit-only`，不改写采集验收标记。
- 不提供虚构的 10 起点真实数据集或游戏对照图。实际采集后自动生成它们。

## 复用与设计

仓库现有 `common.py` 提供 `FPS`、`KEY_BITS`、动作合法性和路径；`observation.py` 提供内存字段解码和灰度转换。`recorder.py` 提供 NPZ 保存惯例。新采集器复用这些实现，不改变已有录制、训练、驾驶行为。

现有 `FixedFrameReader.step_keys()` 使用长保持请求，并等待 `frame >= target`；截图与帧号读取分离，不能作为精确监督标签。因此新任务采用独立 Lua 桥，通过已有的本地 TCP 方式传回记录。旧桥协议不变，采集时不调用 `SteeringLimiter`。

Lua 使用项目已使用的 `currentFrame`、`read8`、`getKeys/setKeys`、`screenshot`、`saveStateFile/loadStateFile` 和 `frame/keysRead/reset` 回调。接口同时可在 [mGBA 官方脚本文档](https://mgba.io/docs/scripting.html) 核对；官方页面的生成版本标为 0.10.2，不能据此声称本机安装版已经验证。

每个起点的流程：

1. 恢复清单中的源存档；允许源存档位于一帧中间。
2. 对期间的按键读取施加空按键，推进到下一帧结束，在该回调内保存 `anchor.png`、遥测及 **`boundary.state`**。这个规范化边界才是 `t`。
3. 每个分支都恢复同一份 `boundary.state`，核验帧号，在同一回调内截取 `image_t`，不额外推进一个游戏帧。
4. 后续每次 `keysRead` 设置并记录动作；每次 `frame` 回调只增加一次更新计数。多个按键读取不算多个更新。没有读取记录的更新保守拒收。
5. 第 H 次帧结束立即保存终点图、遥测，要求 `frame_target = frame_t + H`。
6. 每次 LOAD 显式增加 generation；外部 reset 中止采集。网络发送等待只发生在分支之间，不选择截图时刻。

使用独立 mGBA 会话，不与玩家正在进行的比赛共用。采集时不要手动按键、加载其他存档或重置。

## 依赖

运行依赖使用现有的 NumPy、Pillow；不需要 PyTorch、模型权重或新增训练框架。mGBA 必须支持项目的 Lua socket 接口。

下面命令都在仓库根目录运行，先执行 `conda activate fsd`。本机环境位于 `D:\miniconda3\envs\fsd`，pip 25.2、NumPy 2.3.4、Pillow 12.0.0 与原 `.venv` 版本一致。Python 经用户确认从 3.13.6 调整为 Conda 可用的 3.13.7。激活方法和复建配置见 [安装说明](../../readme.md#installation)。原 `.venv` 仍保留，但下文统一使用 `fsd`。

```powershell
python -c "import numpy, PIL; print(numpy.__version__, PIL.__version__)"
python Project2/prediction/collection/collect_branches.py --help
```

如果缺少现有截图依赖，可安装：

```powershell
python -m pip install -r Project2/prediction/requirements-collection.txt
```

## 第一次操作：只验证一个真实起点

这一步检查采集链路，尚不用于训练或模型效果评估。已提供独立清单 [smoke_anchor.json](../../examples/smoke_anchor.json)，无需先准备十个存档。不要直接对十起点模板使用 `--num-anchors 1`：程序会先检查整个清单，且抽取的未必是第一个起点。

以下 PowerShell 命令均在仓库根目录执行，先运行 `conda activate fsd`。

1. 在游戏中进入 **Peach Circuit**，等倒计时结束，驶过起跑线，最好选择有一定速度的直道或入弯位置。当前本机键位：键盘 **X = GBA A（加速/确认）**，**Z = GBA B**，方向键转向，Enter = Start。动作参数 `A` 指 GBA 按键，不是键盘字母 A。用模拟器菜单的暂停功能定住画面，勿打开游戏内暂停菜单。
2. 在终端运行存档命令：

   ```powershell
   python Project2/SupervisedLearning/save_state.py --output Project2/prediction/prediction_data/anchors/smoke01.state
   ```

   保持终端运行，在 mGBA 的 **工具 → 脚本（Tools → Scripting）** 打开终端打印的 `Lua script:` 文件，然后恢复模拟器运行。看到终端 `Saved state:` 才表示保存成功。如果等待超时，重新运行命令并重新加载脚本。

   保存命令只运行一次，成功后会退出并关闭连接，这是预期行为；状态保存在 `.state` 和同名 `.json` 中。新脚本会显示 `session completed; disconnected normally.`。旧脚本在正常保存后也可能显示红色 `MKSC reader: disconnected`，应结合 Python 输出及这两个文件判断，不能仅凭该提示认定保存失败。新版正常完成使用显式关闭握手，意外断开仍报错。
3. 保留这个起点文件。另开一个只用于采集的 mGBA 实例：

   ```powershell
   python Project2/prediction/tools/start_game.py
   ```

   新实例打开同一 ROM 即可，不必再手动进入比赛；采集脚本会恢复刚保存的起点。在新实例中先打开脚本窗口，再运行：

   ```powershell
   python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/examples/smoke_anchor.json --num-anchors 1 --horizon 60 --actions A A+Left A+Right --output Project2/prediction/prediction_data/smoke_normal
   ```

   默认有 300 秒在新实例加载终端打印的 `branch_probe.lua`。也可把终端打印的整行 `dofile("...")` 粘贴到 mGBA 脚本窗口底部输入框，点击“运行”（这是 Lua 命令，在 mGBA 中执行）。看到 Lua 中的 `Branch probe ready` 和 Python 中的 `mGBA connected` 后，恢复模拟器运行；若“模拟 → 暂停”已勾选，取消勾选即可。这与步骤 2 的 `state_reader.lua` 是两个不同脚本，旧存档脚本无法连接到采集端口 8767。采集期间不要操作游戏按键、读档或重置。若超时或重试，改用新的输出目录名，避免覆盖已有证据。
4. 程序自动从同一起点分别执行 `A`、`A+Left`、`A+Right` 各 60 帧，并重复一次 `A`。检查 `smoke_normal/report.json`，期望 `accepted=4`、`accepted_unique=3`、`rejected=0`、`structural_checks_passed=true`。打开 `smoke_normal/figures/smoke01.png`，检查当前图和三个未来画面确实来自正常比赛，并在合适场景中出现动作差异。
5. 再做一次慢接收对照。先让采集实例回到运行状态，执行下面第一条命令，并在该实例中加载**本轮新生成**的 Lua。采集完成后再执行第二条比较命令：

   ```powershell
   python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/examples/smoke_anchor.json --num-anchors 1 --horizon 60 --actions A A+Left A+Right --read-delay 0.5 --output Project2/prediction/prediction_data/smoke_slow
   python Project2/prediction/collection/collect_branches.py --compare-runs Project2/prediction/prediction_data/smoke_normal Project2/prediction/prediction_data/smoke_slow
   ```

   期望 `compared_samples=4`、`delay_check_passed=true`，即 Python 接收变慢没有改变采样帧或图片。随后还需审核 `raw/smoke01/*_raw.json` 的真实回调时序。单起点测试中 `pilot_scope_met=false` 是正常的；`live_emulator_verified` 和 `training_ready` 不会被自动设为 true。通过后再扩展到下面的十起点实验。

## 先保存 10 个真实起点

在 Peach Circuit 驶过起跑线后，选择不同位置，使用现有保存入口：

```powershell
python Project2/SupervisedLearning/save_state.py --output Project2/prediction/prediction_data/anchors/a01.state
```

按终端提示在 mGBA 的 `Tools > Scripting` 加载生成的脚本；暂停时需要恢复运行，SAVE 才能被处理。重复该命令，将输出名依次改为 `a02.state` 至 `a10.state`，每次手动选择新的位置。源保存工具的附属遥测和存档不保证原子配对，新流程会重新生成规范化边界和遥测。

建议覆盖直道、入弯、弯心、出弯、草地边缘、偏航和车群。不要把同一个存档复制成 10 个文件；相同内容会被拒绝。不要使用暂停菜单、倒计时或完赛存档。

编辑 [examples/prediction_anchors.json](../../examples/prediction_anchors.json)：

- `state_path` 相对于该 JSON 所在目录解析，也接受绝对路径。
- `parent_race_id` 必须对应真实原始比赛。一个比赛中的所有起点使用同一 ID。
- `anchor_id` 全局唯一；ID 只允许英文字母、数字、下划线和连字符。
- `segment` 是人工标注的场景，不会自动根据坐标推断。
- 模板的赛段、比赛与 split 仅为示例，必须按实际来源修改。
- 同一比赛不能跨 split。可以全量明确指定 `train/val/test`，或者全部省略 split，由 `--seed` 对比赛分组。不足三个原始比赛时全部放入 train，仅用于采集验证。
- 比赛划分在选取 `--num-anchors` 和生成动作分支之前完成。后续批次应复用同一完整清单和 split；不要为相邻窗口重新随机划分。

## 无模拟器时准备脚本

```powershell
python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/examples/prediction_anchors.json --num-anchors 10 --horizon 60 --actions A A+Left A+Right --seed 2026 --output Project2/prediction/prediction_data/prepared --prepare-only
```

`--prepare-only` 允许源存档暂时不存在，只生成清单和 Lua，不会生成训练样本。输出目录必须不存在，避免覆盖已有数据。真实采集需重新运行下面命令，不能把 prepared 目录当成已采集数据。

## 首轮采集：10 ×（3 个动作 + 1 次重复）

```powershell
python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/examples/prediction_anchors.json --num-anchors 10 --horizon 60 --actions A A+Left A+Right --seed 2026 --output Project2/prediction/prediction_data/pilot_normal
```

程序监听默认端口 8767。打开独立 mGBA 实例并加载对应游戏 ROM，然后在默认 300 秒连接等待窗口内通过 `Tools > Scripting` 加载终端打印的 `branch_probe.lua`（或在其 Lua 输入框执行打印的 `dofile(...)`），恢复运行。每个起点会采三个动作，并重复 `--actions` 中的第一个动作。

动作名使用 GBA 名称；默认 `A=1`、`A+Left=33`、`A+Right=17`。支持其他合法驾驶组合或数值 mask，拒绝未知位、菜单键和左右/上下冲突。`--horizon` 可设 1–360 帧；初始验收使用 60。

参数还有 `--port`、`--connect-timeout`（加载脚本并连接的等待时间，默认 300 秒、最多 600 秒）、`--timeout`（连接后等待数据，默认/最多 60 秒）和 `--read-delay`。这些等待时间不改变按模拟器帧计数的预测时长。每次使用新输出目录。初期保持 10 起点的小批次；工具在 Python 中保留该批次的逐帧诊断，尚未针对无限规模内存优化。

连接排查：`report.json` 的 `connection_established=false`、`failure_stage=wait_connection` 表示没有收到 TCP 连接；`connection_established=true`、`failure_stage=wait_first_record` 表示连上但首条记录未到，应检查是否暂停及 Lua 错误。旧版本只有 `failure=timed out`，无法仅据报告区分这两种情况。四个 `missing_branch` 代表缺失采集记录，并不代表已经得到四个错误预测。

## 延迟读取实验

在全新输出目录中复用同一清单、seed、动作、horizon，再次加载新生成的 Lua：

```powershell
python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/examples/prediction_anchors.json --num-anchors 10 --horizon 60 --actions A A+Left A+Right --seed 2026 --read-delay 0.5 --output Project2/prediction/prediction_data/pilot_slow
python Project2/prediction/collection/collect_branches.py --compare-runs Project2/prediction/prediction_data/pilot_normal Project2/prediction/prediction_data/pilot_slow
```

这里的 sleep 仅故意延迟接收网络数据，**不定义预测时长**。比较两次源存档哈希、比赛归属、配置、样本集合、起终图、帧号、有效动作和执行次数；结果写入慢读取目录的 `delay_comparison.json`。只有记录一致且实际设置了不同读取延迟，`delay_check_passed` 才为 true。

## 输出格式

```text
pilot_normal/
  manifest.json                  # 数据版本、FPS、H、位表、split、源存档 SHA256
  branch_probe.lua               # 此次采集的专用桥
  raw/a01/
    boundary.state               # 所有分支共用的帧边界存档
    anchor.png, anchor_record.json
    mask_1_start.png, mask_1_target.png
    mask_1_raw.json, mask_1.json  # 原始与解码后逐帧记录；包含验证结论
    ... mask_33 / mask_17 / mask_1_repeat ...
  samples/train/a01/mask_1.npz   # 只有通过验证的数据
  samples/val/...
  samples/test/...
  figures/a01.png                # Current | Future:A | Future:A+Left | Future:A+Right
  index.json                     # 有效样本路径与 split、is_repeat
  rejections.jsonl               # 不合格/缺失分支和原因
  report.json                    # 样本统计、分支差异、分组验证、覆盖率
```

单个 NPZ 包含：

| 字段 | 类型/含义 |
|---|---|
| `image_t`, `image_target` | `uint8[160,240]`，完整灰度图 |
| `effective_mask`, `requested_mask` | 实际观测到的恒定按键与请求按键；必须相等 |
| `frame_t`, `frame_target`, `held_updates` | 帧边界与有完整按键证据的更新数 |
| `parent_race_id`, `anchor_id`, `branch_id` | 比赛、共同起点、动作分支身份 |
| `generation` | 此分支恢复后的世代号，分支内必须不变 |
| `segment`, `split`, `is_repeat` | 场景、数据归属、是否审计重复样本 |
| `horizon`, `fps`, `dataset_version` | 时间定义和数据版本 |

字符串用普通 NumPy Unicode 数组保存，可使用 `np.load(path, allow_pickle=False)`。10 个起点全部成功时有 40 个 NPZ，其中 30 个基础动作样本、10 个重复审计样本；后续训练通常排除 `is_repeat=True`。

灰度公式复用项目的 `(77*R + 150*G + 29*B) >> 8`。原生尺寸不正确时拒收，避免缩放掩盖问题。状态 JSON 中保留内存原始字节和解码值；`speed` 保留游戏内部单位，世界坐标、速度向量和朝向角仍为未知，不作为额外模型输入。

## 验收与拒收

- 逐分支：起终差 H、连续 H 次更新、每次更新至少一次按键读取、所有读取均为目标动作、帧区间/世代/赛道/游戏一致、图片完整、没有中途完赛。
- 逐起点：所有初始图和遥测与保存边界一致；至少一次重复动作的终点图与遥测完全一致。失败则拒收该起点全部样本。
- 单独某个动作的目标图丢失等局部问题只拒收该分支；重复分支或共同起点失败会拒收整个起点。
- 会话中断/重置/协议错误保留已有原始证据，但该次会话样本不进入有效目录。
- 所有拒收原因保存在 JSONL。有效 NPZ 只在全部相关检查完成后写入。
- 图上标注动作、mask、帧号；拒收分支显示 REJECTED。检查非重复动作在适合场景中是否有明显不同。
- 报告给出全图和固定 gameplay crop（行 32:140，列 0:240）的分支间 MAE。非零差异只是诊断线索，不能证明物理正确性或模型质量；该 crop 也不是精确赛道分割。
- `pilot_scope_met` 检查本次是否为 10 起点、默认三动作和 60 帧且结构检查通过。它不证明这些起点具有足够的位置多样性；需要人工看图确认。

真实验收还需要检查 `raw/*/*_raw.json` 中每个 `keysRead` 的帧标记与下一次 `frame` 的关系。当前保留两种计数边界表示（读取帧号等于更新结束号或其前一号），但要求事件处于同一个收集区间，不能只看数字就宣布回调顺序已验证。外部 LOAD 不一定触发 reset，采集期间禁止其他脚本/用户读档；仅凭 generation 无法检测所有外部操作。

## 离线测试

```powershell
python -m unittest discover -s Project2/prediction/tests -p "test_*.py" -v
python -m py_compile Project2/prediction/collection/collect_branches.py Project2/prediction/src/branch_probe.py Project2/prediction/src/future_dataset.py
```

Lua 状态机测试使用可选的 `lupa`，生产采集不依赖它。未安装时测试会明确 skip Lua 用例；要复现全部测试可安装到已忽略的临时目录：

```powershell
python -m pip install --target tmp/branch_probe_test_deps lupa
python -m unittest discover -s Project2/prediction/tests -p "test_*.py" -v
```

本轮已运行包含 Lua 用例的 21 项采集测试，全部通过，包括模拟的 10 起点 / 40 分支流程、慢接收对照、网络分片接收、中断拒收及连接/接收超时区分。加上下面 3 项保存会话测试，共 24 项。该数值是自动化测试结果，**不是实际游戏采集成功率**。

保存会话修复另增加 3 项回归测试，已通过：保存成功后正常结束、关闭确认在背压/分片情况下完整发送、意外断开仍然报错。新版关闭握手已在合成 Lua 对端中验证，尚未在真实 mGBA 中重跑；已有真实起点保持原样。

## 文件与剩余工作

- `collection/collect_branches.py`：命令行入口。
- `src/future_dataset.py`：起点清单、比赛划分、采集编排、NPZ、拒收、图和报告。
- `src/branch_probe.py`：Lua 生成、原始遥测解码、逐帧验证、接收与图像读取。
- `src/branch_probe.lua`：规范化边界存档、恢复、动作保持、精确端点和逐帧证据。
- `examples/prediction_anchors.json`：10 起点清单模板。
- `tests/test_branch_probe.py`：Python 与 Lua 模拟测试。
- 根 `.gitignore` 新增 `prediction_data/`，已有 NPZ、存档、ROM 忽略规则继续生效。输出到自定义目录时同样不要提交生成数据。

当前已从 `lap01` 的 56 个真实起点完成 A-only 采集、重复分支检查与 normal/slow 对照，并完成第一次训练拟合，见 [训练说明](../training/training.md)。这些起点来自同一原始比赛，尚无独立验证集。剩余工作：采集多个原始比赛、扩展动作与场景覆盖，进一步审核回调时序，在留出比赛上评估预测效果。
