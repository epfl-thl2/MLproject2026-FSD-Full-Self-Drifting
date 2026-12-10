# 桌面操作恢复记录（2026-12-06）

## 2026-12-09 正式采集尝试：工具再次受阻

用户要求继续六场采集和后续训练。`@oai/sky.list_windows()` 再次报 `failed to start helper: 系统找不到指定的路径。 (os error 3)`；轻量重试、重置 node 内核后重建连接、备用 CUA 入口均失败。尚未加载正式采集脚本。

作为替代方案，核对 [0.10.5 官方源码](https://github.com/mgba-emu/mgba/blob/0.10.5/src/platform/qt/ConfigController.cpp) 与 [开发版源码](https://github.com/mgba-emu/mgba/blob/master/src/platform/qt/ConfigController.cpp)，开发版支持 `--script`。从 [官方下载页](https://mgba.io/downloads.html) 所链接地址下载独立便携包到忽略的 `tmp/mgba-cli-probe`，未替换项目原 mGBA、ROM 或模型。构建为 `9214-c0cc8c24d12c43e1a5b36ff1aee52de10ba0dcc0`，压缩包 SHA-256 为 `e3b8be8258871f1b625a2229e581f5f6cce32789a4d8f5b881b599f13e943076`。

- `cli_compat01`：诊断程序使用了错误 ROM 路径，无连接；失败输出保留。
- `cli_compat02`：改用项目已校验 ROM 后，命令行加载 Lua 并连接 TCP 成功；但 `currentFrame()` 调用失败，0 有效样本。独立最小脚本验证 `currentFrame()`、`getGameCode()` 在加载存档前后均报 `Error calling function (invoking failed)`；`read8` 和加载旧存档可执行。不能据此认定开发版可用于采集，更未放宽帧号或 ROM 校验。诊断启动的模拟器进程均已结束。
- 原 0.10.5 与历史有效数据保持不变。CUDA 可用，GPU 为 RTX 5060 Ti；ROM SHA-1 匹配项目要求。
- `validation_campaign04/campaign.json` 已固定六场独立比赛及整场 split、40 起点/场、A-only、H=60、seed=2026 和延迟复核命令。所有比赛为 `not_started`。
- `validation_grid_plan02/experiment.json` 已准备原定 24 组训练/验证对照，仅 `prepared_only`，没有加载数据或训练。test 数据不参与选模。

当前 0 条新增有效样本、0 次新训练。阻塞证据及开发版二进制哈希保存在 `validation_campaign04/preflight.json` 和 `cli-api-diagnostic.txt`。下一步先重启 Codex 后重试桌面连接；恢复后从这份计划继续，勿把开发版失败尝试当成已完成采集。

## 2026-12-07 解锁后的实机验收

桌面已恢复，以下流程均由代理加载脚本、自动菜单和冻结 v8 完成，没有人工驾驶。

- `validation_campaign03/v8_train01`：新开机、`mksc_race_v3`，294 次决策，`failure=null`、`complete_lap=true`。完整一圈 1,843 个更新帧（约 30.86 秒），1,844 张 PNG、62 个起点；依序通过全部 8 个检查点。注意这是完整一圈，不是三圈比赛全部结束。
- `validation_campaign03/quality_audit.json`：新圈 1,935 个归档文件哈希通过；帧号连续，无缺失按键或按键冲突，圈内 264 次控制步进均为 4 帧。与旧完整圈没有完全相同的 RGB 帧；这不等于已证明足够的场景多样性。
- `branches10` 与 `branches10_slow`：从新圈同样随机取 10 个起点，seed=2026，每个起点执行 A / A+Left / A+Right / 重复 A，H=60。各接受 40 条（30 条动作样本及 10 条重复），0 拒绝。0.5 秒延迟对照的全部 40 条图像、帧号和按键完全一致；逐帧原始遥测也一致（仅忽略 generation），每段确有 60 次连续更新且所有实际按键匹配。
- `diagnostic_scene_regression`：独立恢复先前失败圈最后一个存档（帧 9345），四个恒定动作分支均在 9364 帧观察到旧 OAM 字节 113→81；至目标 9406 帧均保持实际 `scene_main=0x0805167D`、lap_counter=128。旧规则会拒绝后 43 帧，新规则四条均通过。这重现了旧失败边界附近的误判条件，但不是对原 v8 按键的精确重放。诊断报告明确 `training_eligible=false`，不把原不完整圈改成完整圈。

本次未修改驾驶模型，未运行训练或六场正式数据计划；采集器的 `training_ready` / `live_emulator_verified` 标志未擅自改动。实机录圈、切换脚本及 10 起点分支延迟验证已通过，mGBA 已暂停。下面锁屏段落属于此前中断历史，已不再阻塞。

## 2026-12-07 复核与新增修复

- `telemetry_fix04/branch_smoke_slow` 加入 0.5 秒读取延迟，与 `branch_smoke` 的 4 条样本完全一致。`quality_audit.json` 还逐条比较了原始遥测、60 个连续更新和实际按键（仅忽略恢复代次 generation）；均通过。
- 原完整圈的 2,908 张图连续，0 重复帧号、0 缺失输入、0 按键冲突；3,034 个归档文件哈希通过。圈内 415 次控制步进均为 4 帧。实际按键帧数：A 1,445、A+Right 483、A+Left 980。开始录制之前曾有一次 921 帧的控制调用跨度，未把它算入完整圈控制时序。
- `telemetry_fix04/a40`：同圈随机 40 个起点，seed=2026，A-only，H=60；80 条通过（40 条独立样本 + 40 条重复对照），0 拒绝。此批尚未做全批延迟重采，不能外推单起点延迟结论。所有样本仍属于 train；不构成独立验证集。
- 新开机复跑 `validation_campaign01/v8_train01` 录到 5,329 帧后自行报 `left_active_race`，不完整。v8 曾在 CP12/16 反复折返，后来确实到达 CP20；停止不是代理手动造成。窗口仍显示比赛。该次错误消息没有失败帧快照，因此不能事后断言具体是哪一个 OAM 字节变化。原始数据及失败结论均保留，未补造终点或混入训练。
- 发现旧 `race_state=0x0700000D` 是 OAM 图形内存，不能作为比赛场景身份。USA ROM 对应反编译代码 `scene.h`、`ld_script.ld`、`asm/text08030774.s` 确认：`gSceneState.sceneMainFunc` 位于 `0x03002E20`，`race_main` Thumb 地址为 `0x0805167D`。离线检查上述两圈共 276 个存档，场景指针全部符合；结果见 `scene_state_audit.json`。
- 新生成记录升级为 `mksc_race_v3`，增加 `scene_main`，比赛判定使用场景指针与圈计数，并保留赛道/顺序检查点等约束。旧 v1/v2 仍按原规则解释，不修改历史结论。新 Lua 错误记录附带失败帧快照；自动驾驶摘要会传播录制失败原因，避免 `complete_lap=false` 却显示 `failure=null`。
- 全套 77 项测试通过；随后新增两项 Lua 回归（OAM 变化不误停、真实场景退出仍拒绝并保存错误快照），13 项录圈相关测试全部通过。编译检查与 `git diff --check` 通过。

**当前阻塞：Windows 已锁屏。** `activate_window` 失败，截图为锁屏背景，存在 LogonUI。`validation_campaign02/v8_train01` 只生成了新脚本，尚未加载或实测；等待连接的进程已取消，状态见 `attempt_status.json`。解锁后须换新目录重新启动 Python，再由代理加载本次新脚本，验证 v3 整圈及分支。无需用户操作游戏菜单或驾驶。六场正式采集、训练和评估尚未执行；`training_ready` 未改为 true。

可复现的数据检查入口为 `collection/audit_collection.py`；结果见 `prediction_data/telemetry_fix04/quality_audit.json`。`isGoingBackwards`、地形等字段目前仅报告原始值，不把“非零”直接解释为逆行事件。

## 修复后的实测结果

后续已完成修复并实测通过，下面的“本次自动驾驶未通过”保留为最初诊断历史，不是当前状态。

- `prediction_data/telemetry_fix04/v8_train01/lap_report.json`：`complete_lap=true`，2,907 个更新帧、2,908 张原生 PNG、97 个存档起点，约 48.67 秒模拟器时间；依序通过 0/4/8/12/16/20/24/28，圈数从 0 跳到 1 并回到检查点 0。
- `provenance/autodrive_summary.json`：446 次 v8 决策，`failure=null`。加载脚本后由 `--auto-menu` 自动选好 Mario / 50cc / Mushroom Cup，比赛中没有人工驾驶。
- `prediction_data/telemetry_fix04/branch_smoke/report.json`：一个起点，A、A+Left、A+Right 和重复 A，60 帧；`accepted=4`、`accepted_unique=3`、`rejected=0`、`structural_checks_passed=true`。已实际验证切换加载新的采集脚本。
- 全量预测模块测试 75 项通过。未运行训练、评估或六场数据计划；`training_ready` 和 `live_emulator_verified` 仍保持 false，完整数据审核及延迟对照不在本次烟雾验证结论内。

### 根因与实现

1. 旧 `track=0x02004B66` 是不稳定的图像缓冲区线索：在赛杯菜单预览循环中可观察到 35、11、23、73 来回变化。新增真实赛道字段 `course_id=0x03003621`，当前和旧 Peach Circuit 存档均为 4。赛道身份验证使用此字段，不再把 73 直接改写为 35。
2. 圈数是玩家结构的单字节 `0x03003C5F`：起跑线前 127、第一圈 128、第二圈 129；以减 128 的方式归一化。旧四字节 `002c7f00` 被 BCD 解码成 2005，混入了相邻状态。v8 允许在归一化圈数 -1 时起步，录制仍须观察 -1→0 的实际过线，不能把未过线或半圈算成完整圈。
3. `emu:reset()` 后同一控制台调用立即创建连接时，实测出现 Lua socket 断连。启动脚本改为在重启后的首个 frame 回调创建驾驶与录制连接；驾驶回调先注册，录制只观察实际按键。
4. 暂停时 TCP 可连接，但 frame 回调未运行。首次 READ 使用连接等待期限，收到首帧后恢复普通读取超时。
5. 自动菜单按游戏帧计时、每次短按 12 帧、步骤间隔 240 帧，并保存 `control/menu_before_*.png`。120 帧间隔实测会吞掉转场期间的输入而选错，失败轮次单独保留。菜单最多执行固定 10 个步骤，比赛后不再发送菜单按键。

新记录与分支清单声明 `mksc_race_v2`，保留旧 track/lap 原始字节并新增 course_id/lap_counter。旧归档按其原始格式解码，不改写历史文件。重放脚本按来源快照的字段生成，避免给旧记录增加不一致的字段。修复范围在 prediction 模块，未改动强化学习的全局内存映射。

地址核对资料：[USA ROM 反编译工程](https://github.com/jellees/mksc)（ROM SHA-1 与本机一致）、[原作者的赛道与玩家结构逆向分析](https://gamefaqs.gamespot.com/gba/371318-mario-kart-super-circuit/faqs/67255)、[mGBA 0.10.5 存档内存布局](https://github.com/mgba-emu/mgba/blob/0.10.5/include/mgba/internal/gba/serialize.h)。另已离线读取原始存档并对照本次真实过线日志验证圈计数。参考源码仅下载到忽略的 `tmp/` 中，未修改 ROM 或向游戏 RAM 写入数值。

### 下一次录制

在仓库根目录使用项目 `fsd` Python，换一个不存在的输出目录：

```powershell
D:\miniconda3\envs\fsd\python.exe Project2/prediction/control/autodrive_lap.py --output Project2/prediction/prediction_data/NEXT_RACE --race-id NEXT_RACE --split train --auto-menu
```

加载本轮打印的 `bootstrap.lua` 并恢复模拟器后，无需手动选择菜单或驾驶。首次加载 Lua 仍由桌面代理完成；并未声称 mGBA 支持 `--script` 参数。

## 最初恢复与诊断历史

本次无需用户点击，已实际完成：启动 mGBA 0.10.5、加载新生成的 `bootstrap.lua`、连接录制端和冻结 v8、从开机菜单选择 Single Player → Mario GP → 50cc → Mario → Mushroom Cup → Peach Circuit。

## 可复用的桌面操作方法

- 使用 computer-use 插件的 `node_repl` 与 `@oai/sky` 标准入口。初始化后 `list_apps`、`list_windows` 和截图均成功，本次未重现“找不到指定的路径”；此前错误的具体根因尚未确定。
- 在受隔离的命令环境启动 mGBA 时，进程存在，但桌面工具的 `list_windows` 看不到窗口。通过已授权的可交互桌面启动后，窗口可见且可操作。原隔离实例已关闭。
- 使用项目的 `tools/start_game.py --scale 3`，它会核对本地 ROM SHA-1。不要把安装程序当作 mGBA 可执行文件。
- 工具 → 脚本：先激活脚本窗口并重新观察，再对 prompt 输入框调用 `set_value`，检查值确实出现，然后点击“运行”。本次 `type_text` 未写入文本，而 `set_value` 有效。
- 普通游戏键事件没有推进菜单。通过脚本输入框执行以下一次性短按键成功；仅在已确认的菜单界面使用，比赛中交给 v8：

```lua
MKSC_reader.stepKeys=1
MKSC_reader.stepFramesRemaining=12
MKSC_reader.releaseStepKeys=false
```

`1` 为 A，`64` 为上，`32` 为左。每次确认后检查画面。角色选择默认停在 RANDOM；本次用上、左选择 Mario，然后按 A，再确认一次。赛杯选择也需要第二次确认。不要在 v8 开始驾驶后发送这些菜单指令。

这是一条已验证的代理操作流程，还不是独立的一键启动器。本机 mGBA `--help` 没有列出自动加载 Lua 的命令行参数。

## 本次自动驾驶未通过

诊断输出保存在 `prediction_data/desktop_recovery02/v8_train01/`。第一轮连接超时的记录另保存在 `prediction_data/desktop_recovery01/v8_train01/`，均未覆盖旧数据。

画面明确显示 Peach Circuit、Mario、50cc、LAP 1/3，车辆停在发车位置。Lua 现场读取：`track=73`、`race_state=113`、`cp=0`。原始流中的圈数解码为 `lap=2005`，与画面不符。v8 的启动条件要求 `track=35` 且 `lap=0..2`，所以没有开始驾驶。

旧 `lap01` 的图像同样呈现 Peach Circuit，但使用 `track=35`。参考 `script_race.lua` 同时列出 35 和 73，未说明其赛道身份。不能仅凭这条映射把 73 当成 35 的别名，也不能忽略圈数解码异常；下一步需要核对新开机正赛和旧存档的内存字段来源及稳定性。

本次主动停止两个 Lua 连接，因此最终摘要中的 WinError 10053、录制报告中的断连是结束诊断造成的，不是最初的启动原因。结果为 `decisions=0`、`complete_lap=false`、0 帧、0 起点。未采分支、未训练，也未放宽任何验收条件。mGBA 留在暂停的比赛现场。

`control/autodrive_lap.py` 现每 10 秒打印实际等待状态，并保存 `provenance/startup_diagnostic.json`（含原始字节），最终摘要保留最后一次等待状态。此修改仅增加诊断，未修正上述遥测问题。
