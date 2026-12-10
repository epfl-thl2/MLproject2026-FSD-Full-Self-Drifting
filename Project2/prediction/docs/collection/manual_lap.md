# 手动跑一圈，再随机选择起点

你手动驾驶一整圈，程序保存每一帧的原生彩色画面、输入事件和遥测，并定期保存完整模拟器状态。随后既可以重放原始操作，也可以随机选起点，分别采集 `A`、`A+Left`、`A+Right` 各 60 帧的结果。所有原始数据均保留，抽样和回放单独生成派生结果。

完整 `.state` 用于恢复当时的速度、车辆和对手状态，仅有视频或截图不够。手动驾驶时可以自由换键；训练所需的“同一动作保持 60 帧”标签由后续分支运行生成。

## 一键从倒计时存档开始（推荐）

双击 `Project2/prediction/collection/run_record.cmd`：自动打开有游戏画面的 mGBA，载入已保存的 Peach Circuit 倒计时状态并连接录制器。无需再选角色、选赛道或粘贴 Lua。当前存档为 Mario、50cc、Mushroom Cup 首场，起跑灯可见、车速为零、无按键。

将焦点放到新打开的游戏窗口，**X 加速，方向键转向**。倒计时载入后正常继续；你负责驾驶。第一次过起点线才开始逐帧采集，再次过线后完成一圈，检查数据并抽取起点。结束录制会保留游戏窗口。

等价命令（从仓库根目录运行）：

```powershell
python Project2/prediction/collection/record_lap.py --from-countdown
# 如需手动录完整场三圈：
python Project2/prediction/collection/record_lap.py --from-countdown --laps 3
```

每次创建新的 `prediction_data/manual_lap_<时间戳>/`，不会覆盖旧记录。三圈归档单独标记为 `complete_race`，不直接按单圈抽样。仅启动时恢复存档并清空旧按键；交接后的录制器被动观察输入，不执行自动驾驶。

默认存档配置为 `examples/manual_start.json`。启动前核对 state、ROM、mGBA 的 SHA-256；恢复后核对帧号、赛道、比赛场景、起跑前圈数、零车速和零按键。`control/restored.png` 与 `control/restore.json` 保存恢复证据。归档包含初始 state 和配置副本，`control_source.kind` 仍为 `manual`，另行注明从倒计时恢复。重复使用同一存档的记录共享 `split_group`；划分训练/测试数据时应遵守这个分组，不视为独立初始比赛。

当前存档已备好；如需重建，以下命令仅自动操作菜单、保存倒计时，不自动驾驶：

```powershell
python Project2/prediction/collection/prepare_manual_start.py --install
```

## 1. 手动加载录制器（保留原方式）

使用现有 Conda `fsd` 环境，无需增加依赖。从仓库根目录运行：

```powershell
conda activate fsd
python Project2/prediction/collection/record_lap.py --output Project2/prediction/prediction_data/lap01 --race-id race01
```

若 PowerShell 无法正确激活 Conda，可直接运行：

```powershell
& 'D:\miniconda3\Scripts\conda.exe' run --no-capture-output -n fsd python Project2/prediction/collection/record_lap.py --output Project2/prediction/prediction_data/lap01 --race-id race01
```

在 mGBA 选好 **Peach Circuit**，建议在倒计时或第一圈时，用模拟器「暂停」暂停一下。终端等待后，将其打印的整行 `dofile(...)` 粘贴到「工具 → 脚本」窗口底部输入框，点击「运行」。本例为：

```lua
dofile("D:/ml_proj/MLproject2026-FSD-Full-Self-Drifting/Project2/prediction/prediction_data/lap01/record_lap.lua")
```

看到 `mGBA connected` 后，恢复模拟器运行，把焦点切回游戏窗口，正常驾驶。脚本在启动时会停止旧保存/分支脚本；录制期间只观察输入，不接管方向、油门或刹车。

- **倒计时期间加载**：观察到正式进入第 1 圈后开始记录。
- **一圈中途加载**：先开到下一次过线，再记录完整的下一圈，因此实际可能要驾驶一圈多。
- `Recording one full lap now.` 表示正式开始；再次过线出现 `Lap complete.` 后自动结束并检查数据、随机选择起点。
- 项目圈数是零基编号：`0/1/2` 对应第 `1/2/3` 圈。
- 录制中不要重置、切换 ROM、加载存档或打开游戏内 Start 暂停菜单。模拟器暂停可以恢复，但长时间不运行会超时。

默认保存内容如下（`manual_lap_archive_v2`）：

| 内容 | 保存频率与用途 |
|---|---|
| 原生彩色无损 PNG | 每个模拟器帧，含最后一帧；240×160，不缩放、不转灰度 |
| 按键读取事件 | 每次 `keysRead` 的帧号和有效 mask；同一帧多次读取也保留顺序 |
| 遥测及原始字节 | 每帧保存项目已定义的速度、圈数、检查点、地形、状态等字段 |
| 完整 `.state` | 默认每 30 帧一次，约 0.5 秒；额外保存结束状态，包含 mGBA 全部存档标志 |
| 来源与环境 | ROM SHA-1/SHA-256、运行时 ROM CRC32、所配置的模拟器版本/哈希、配置快照、Python/依赖版本、采集源码与内存字段定义 |
| 文件完整性 | 原始图片、存档、日志和元数据的 SHA-256 与字节数 |

`--interval 60` 只降低完整存档的频率，**仍保存每帧图片**。每分钟未压缩 RGB 数据约 0.4 GB，实际 PNG 通常更小，另加存档和日志；实际占用记录在 `integrity.json`。磁盘写入可能使游戏变慢，程序不会通过跳帧来降低负担，剩余空间低于 512 MiB 时会中止并保留部分记录。

正式过线前的等待阶段仅保存状态提示，不属于完整圈的逐帧区间。当前没有录音，也没有独立解码世界坐标、朝向或速度向量；周期性完整状态可用于以后恢复游戏再分析这些信息。采集的模拟器版本/哈希来自所配置的程序，不能自动证明运行中的窗口就是该文件；请使用项目启动器打开它。

加载脚本等待默认 300 秒；连接后连续 600 秒无信息才超时。等待过线和录制合计最多 36000 模拟器帧，约 10 分钟。完成后 Python 退出是正常现象。中断时已有文件会保留，但不完整圈不允许自动采样。

已有 `lap01` 不会被覆盖，请用 `lap02` 等新目录。同一场比赛录多个片段时保持相同 `--race-id`；新开一场比赛时换新 ID，用于按原始比赛隔离训练/验证/测试数据。

## 2. 查看录制和起点

```text
lap01/
  recording.json                 # 参数、按键编码、内存字段
  trace.jsonl                    # 已验证的连续帧、按键、遥测、图片路径与像素校验
  raw_stream.jsonl               # 未解码的原始消息，含验证失败时收到的消息
  frames/frame_*.png             # 每帧原生彩色画面，包含结束帧
  states/*.state                 # 周期性完整状态和 end.state
  provenance/                    # 来源、环境、配置与采集源码快照
  integrity.json                 # 原始文件 SHA-256 和大小
  viewer.html                    # 双击打开：播放、拖动与逐帧查看全部原始画面
  lap_report.json                # 完整圈、连续帧和检查点覆盖检查
  validation.json                # 如果做过离线复核，指向最新复核报告
  revalidations/*/report.json    # 复核结果、旧报告和验证源码；不改原始归档
  lap_preview.gif                # 整圈关键帧预览（最多 240 帧）
  anchors_all.json               # 全部候选起点
  selection_seed2026_n10_gap120/
    anchors.json                 # 自动选出的 10 个起点
    selected_anchors.png         # 起点画面、帧号、速度、检查点一览
```

**双击 `viewer.html`** 查看全部保存帧，可以播放、暂停、拖动和逐帧检查，同时看到速度、圈数、检查点和按键。它直接读取同目录 PNG，不需要网络；慢磁盘可能让预览速度低于 1×。GIF 仅作低帧率快速预览，`selected_anchors.png` 用于查看抽中的位置。速度仍是原始游戏单位；位置用赛道、圈数和检查点表示，未知世界坐标和速度向量保持 `null`。

只有完整过线、帧连续、有按键读取、存档/图像存在且检查点覆盖完整时，才允许采样。Peach Circuit 的 `cp` 是步进的原始进度值；本机 USA 版整圈实测依次经过 **0、4、8、12、16、20、24、28**，然后在下一圈回到 0。验证要求这些值按顺序出现，并独立检查圈数变化和检查点回绕。参考代码中的进度跨度 29 不代表必须观察到 29 个不同检查点。跳过必需进度值或只有错误顺序的记录仍会被拒绝。

默认随机抽 **10 个起点**，相邻选中起点至少隔 **120 帧，约 2 秒**，使用种子 `2026` 可复现。随机性不能保证所有弯道或路况都被选中，可根据起点图补采。

不重新驾驶也能换一组随机起点：

```powershell
python Project2/prediction/collection/sample_anchors.py --recording Project2/prediction/prediction_data/lap01 --num-anchors 10 --seed 2027
```

如果数量和间隔无法同时满足，原始录制仍保留，可减少 `--num-anchors` 或 `--min-gap-frames` 重试。每次选择保存为独立目录；SHA-256 校验会拒绝被改写或缺失的原始文件。整体搬迁目录后，图片、状态和选中起点的相对路径仍可用。原始生成脚本保留当时路径，重新回放时由命令生成适合新位置的脚本。

## 3. 采集各起点的未来画面

录制成功后终端会打印下一步命令。本例为：

```powershell
python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/prediction_data/lap01/selection_seed2026_n10_gap120/anchors.json --num-anchors 10 --output Project2/prediction/prediction_data/lap01/branches
```

在独立 mGBA 会话加载 ROM，再运行新生成的 **`branch_probe.lua`**，恢复模拟器运行，等待自动采集。这个阶段不要手动按游戏键，也不要再加载 `record_lap.lua`。

10 个起点最多得到 30 个不同动作样本及 10 个重复验证样本；有效数量以 `branches/report.json` 为准。对照图在 `branches/figures/`。分支器将源存档归一到下一个帧边界，因此分支起点帧号比源存档多 1；所有动作共享该起点。

同一原始比赛的所有起点和分支保持相同 `parent_race_id`。单圈适合流程验证，不能独自同时充当独立训练集和测试集；后续应录多场比赛。当前未训练预测模型。

## 4. 重放原始驾驶并验证一致性

观看保存的画面使用 `viewer.html`；让模拟器真正按原操作重新运行则使用：

```powershell
python Project2/prediction/collection/replay_lap.py --recording Project2/prediction/prediction_data/lap01
```

在独立 mGBA 会话打开同一 ROM，加载终端打印的新 `replay_lap.lua`，恢复运行并松开游戏按键。程序从第一个完整存档恢复，按原先每次按键读取的顺序注入操作，一直运行到结束帧。

要从中途存档只重放一段，可加 `--anchor-id race01_a00005 --frames 120`。这表示从指定已保存起点运行 120 次更新，具体 ID 可在 `anchors_all.json` 查询。

回放输出在独立的 `replay_<时间戳>/` 目录：

- `frames/`：实际重放画面。
- `frame_comparisons.json`：逐帧比对明细。
- `replay_report.json`：全部帧、原始遥测字节、输入读取和 RGB 像素一致时，才会有 **`replay_verified: true`**。报告首个不一致位置及原因。

原始记录始终保持不变，其 `replay_verified` 初值不自动改写；验收结果以单独的回放报告为准。加载状态沿用现有分支器的标志 29，不强制覆盖电池存档数据；原始完整状态以标志 31 保存。如果运行依赖未恢复的数据，比对会失败，而不是默认为可复现。

搬移或长期保存后，可只检查文件完整性：

```powershell
python Project2/prediction/collection/replay_lap.py --recording Project2/prediction/prediction_data/lap01 --verify-only
```

这只检查文件是否缺失或变化，不等同于模拟器重放通过。哈希清单用于发现意外损坏，并非签名认证。

## 验证范围

整圈录制测试覆盖被动输入、倒计时/半圈加载、圈数与检查点异步变化、失败/中断、缺帧/缺输入、慢接收、随机采样与现有分支清单兼容性。另有 6 项归档/重放测试覆盖完整重放、同帧多次输入、像素/遥测/按键差异、异常终止、数据搬迁和文件损坏。

完整测试集现为 43 项。本次 19 项录圈、回放和复核相关测试通过，新增覆盖真实步长 4、缺少/乱序进度值、保留原始归档的复核，以及文件损坏和原始日志不一致时拒绝通过。

已取得真实整圈 `prediction_data/lap01`：第 57060 到 58721 帧，共 1661 次更新，1662 张完整画面，56 个候选起点；1737 个归档文件校验通过。其原始报告因旧版“至少 20 个不同 cp”规则误拒绝，修正后离线复核通过，并生成 10 个起点清单。**真实模拟器整圈回放尚未验证**，`replay_verified` 仍为 `false`。实现使用 [mGBA 官方脚本 API](https://mgba.io/docs/scripting.html)；CRC32 的字节表示与存档标志参考 [mGBA 0.10.5 实现](https://github.com/mgba-emu/mgba/blob/0.10.5/src/core/scripting.c)。

## 已录数据遇到旧版检查点误判

若日志已有 `Lap complete.`，但唯一拒绝原因是 `insufficient_checkpoint_coverage`，且 `checkpoints` 为 `[0,4,8,12,16,20,24,28]`，可以在修正后的代码中重新验证，不必重新驾驶：

```powershell
python Project2/prediction/collection/revalidate_lap.py --recording Project2/prediction/prediction_data/lap01
```

这会先验证原始文件哈希，然后逐帧重新读取 `raw_stream.jsonl`，检查图片、存档、输入、进度顺序，并核对已有 `trace.jsonl` 和起点索引。完成后保存独立复核报告和验证源码快照。原始 `lap_report.json`、`recording.json`、`integrity.json` 及原始数据均保留原样，因此旧报告仍可能显示 `false`。

后续抽样和回放命令会读取 `validation.json` 指向的复核报告，同时检查它与原始归档的绑定。查看器也会更新为最新验证状态。默认同时生成起点清单；如果已经抽样过，重复复核可加 `--no-sample`，避免同名输出目录冲突。`lap01` 已由本次修复完成复核和抽样，无需再次执行。
