# 画面 → 提前 Command：第一轮实验

一键演示：双击 `Project2/prediction/control/run_commands.cmd`。自动载入 Peach Circuit 单车计时赛倒计时，打开游戏和信息窗口。默认由规则控制器驾驶一圈，学习模型同时显示未来提示；不需要选择菜单或手动加载 Lua。`collection/run_record.cmd` 的人工录制流程保持原样。

当前模型是实验原型，提示仍有较多漏报、误报。计时赛规则控制器只验证了单圈；三圈试跑在第二圈失败。模型直接控制按键已完成一次单圈，但草地帧占比明显更高。默认入口因此使用规则驾驶和预告显示；单独的学习模型闭环结果见下文，不能把默认演示完成混同为学习模型驾驶成功。

## 输入、标签与时机

- 输入为当前、8 帧前、16 帧前的 RGB 道路特征：16 条扫描行各自的中心、半路宽、左右边界可见性，共 192 维。中点和宽度来自既有颜色检测；不是端到端 RGB 网络。
- 不输入圈数、检查点、速度 RAM、当前教师按键或未来画面。缺少历史、帧不连续或当前道路不可用时不显示有效预告。
- 将控制器请求的同向按键脉冲合并为转向操作段：中间直行间隔最多 12 帧，至少有两个同向脉冲，不能跨过相反方向脉冲。操作段包含纠偏，不能等同于物理赛道的弯道数量。标签的时刻是发出 Command 的决策边界，而非车身已经开始转动的时刻。
- 小型 MLP 同时预测从现在到未来 60 帧、间隔 4 帧的 16 个方向类别与转向强度。监督来自控制器示范，不代表最优操作。
- 提示要求至少两个连续预测时刻方向相同、分数达到 0.55。显示开始时刻、持续时间；延伸至预测窗口末尾的持续时间注明“以上”，不把截断窗口当作真实结束。
- 提前显示不等于提前执行。实验性 `--execute` 只把当前时刻预测送入既有四帧脉冲执行器；未来预测只用于预告。低分或历史不可用时仅加速，不隐含回退到教师驾驶。
- 时间单位为模拟器帧，60 帧约 1 秒；锁步采集时墙钟时间可能更长。模型分数未经校准，不能解释为正确率保证。

## 计时赛存档与可重复性

`examples/time_trial_start.json` 指向 `prediction_data/tt_start03/countdown_240.state`：帧 3375，Mario、Peach Circuit、Time Trial，起跑灯可见、计时零、车速零。该开局存档没有此赛道的历史幽灵记录，截图确认无电脑车/幽灵车。保存与恢复包含电池存档；后续结果不会改变已冻结的初始 state。

自动驾驶恢复后立即锁定模拟帧，再统一推进到保存帧后的第一个无按键帧 3376。`provenance/restore_boundary.json` 记录该边界。先前启动存在一帧漂移，`command_shadow01` 从 3377 开始并失效；修复后 `command_shadow03` 从 3376 开始，复现了基准单圈。

同一 state 的运行使用同一个 `split_group`，不会通过改文件夹名冒充独立验证数据。加载示范前校验归档完整性，训练入口拒绝训练/验证跨组重复、相同决策文件、标记为 test 的保留记录以及学习模型自身生成的轨迹。

重建计时赛存档：

```powershell
python Project2/prediction/collection/prepare_manual_start.py --mode time_trial --install
```

重建会使用当前游戏保存数据；若其中已有 Ghost，应另行核验幽灵显示。默认演示使用上述已经检查过的冻结存档。

## 已取得的结果

首轮参数扫描保存在 `prediction_data/tt_sweep01/results.json`。六组中三组完成单圈；第 2、4 组启动边界是 3377，其余为 3376，因此原始六组不是严格同起点比较。修复后在 `tt_sweep02` 单独重跑第 2、4 组，两组均失败。统一 3376 起步后的六组结果为两组完成、四组失败；旧数据完整保留。

`examples/road_time_trial_controller.json` 使用前瞻行 84、前瞻权重 2、差分权重 2、平滑系数 0.6。该配置的 `tt_sweep01/trial_01` 与修复后的 `command_shadow03` 均完成 1405 帧的一圈，即 **23.5235 秒**，草地 65 帧，**4.626%**；后者在录制圈内没有道路丢失。计时从第一次过线到下一次过线，不包含倒计时或起步到首次过线；不要与 GP 不同模式的时间直接比较。

| 模型 | 训练样本 | 开发验证样本 | 16 个预测时刻平均平衡准确率 |
|---|---:|---:|---:|
| `command_model01`，两场 GP 单圈 | 795 | 1159 | 50.07% |
| `command_model02`，再加入两组较好计时赛单圈 | 1464 | 1159 | 52.78% |

验证来自 `road_race_live03`，与训练比赛分组不同。模型选择使用该验证集，以上是开发验证结果，不是最终独立测试。`command_model02` 的当前、24 帧后、60 帧后平衡准确率分别约 59.73%、52.1%、45.99%；“已知当前示范操作并一直沿用”的参考均值为 52.25%，模型尚未表现出显著优势。

操作段预告验证见 `command_review02/report.json`：117 个符合评估条件的示范转向操作段中，36 个获得提前提示，匹配容差为 12 帧。这 36 段的最早匹配提示平均提前约 0.484 秒；193 个发出提前提示的帧中有 100 个没有匹配到示范起始位置。该提前量仅统计匹配成功的段，不代表全部弯道均能提前提示。

`command_execute01` 为模型直接执行失败记录；修复初始帧后的 `command_execute02` 已完成一圈：1744 帧、**29.1993 秒**，草地 527 帧、**30.218%**，436 次圈内决策中有 80 次道路不可用，最长连续 39 次。所有按键来自模型当前预测经脉冲执行器转换，没有回退到规则驾驶。这个 state 家族已经出现在训练示范里，因此只证明熟悉起点下的闭环能跑通，不能作为独立泛化测试。它比规则控制器慢约 5.68 秒，草地比例高约 25.59 个百分点，暂不作为默认驾驶器。

`tt_full01` 为规则控制器三圈失败记录。所有失败归档保留，不进入高质量示范训练。

额外核验：模型执行记录的 1744 次 `keysRead` 与请求按键序列在延后 2 帧对齐时全部一致；这是读回日志的对齐偏移，不代表测得车身响应延迟。未来比较提示提前量时，不能把请求帧、读回帧和车身转向时刻混成同一个时间点。

## 使用与复现

```powershell
# 规则驾驶，模型显示未来 Command；默认一圈
python Project2/prediction/control/launch_commands.py

# 单独试验学习模型接管，已完成一次单圈但驾驶质量较差
python Project2/prediction/control/launch_commands.py --execute

# 重新扫描六组参数，每次使用全新的输出目录
python Project2/prediction/evaluation/sweep_time_trial.py --output Project2/prediction/prediction_data/tt_sweep_new

# 查看开发验证集中的提示
python Project2/prediction/evaluation/evaluate_commands.py --model Project2/prediction/prediction_data/command_model02/model.pt --recording Project2/prediction/prediction_data/road_race_live03 --output Project2/prediction/prediction_data/command_review_new
```

离线查看现有 `prediction_data/command_review02/viewer.html`，可播放/拖动原始画面，对照模型提示与示范操作段。训练参数与源码快照在 `command_model02/arguments.json`、`train_source.py`、`forecast_source.py`；模型、来源哈希和完整指标在 `report.json`。这里新增的 Command 模型与原未来画面预测模型相互独立。

下一阶段应优先收集更多独立起点、不同入弯姿态与恢复轨迹，改进操作段标签和预告稳定性，再评估能否由模型接管。不能仅通过提高同一计时赛存档上的拟合程度，宣称获得泛化能力。
