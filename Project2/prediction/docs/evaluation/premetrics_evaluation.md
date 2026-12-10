# PreMetrics 第一轮评估与 v8 自动录制

验收依据是用户同学提供的 `../PreMetrics.md`。模型输入保持为单张原生灰度图和持续按键；速度只作为诊断信息。第一轮固定 A 持续 60 帧，用同一份冻结 v8 分别读取当前图、预测图、真实未来图。离线比较的是 v8 的原始分类，不施加驾驶时的转向时长限制器。

## 当前结果与限制

2026-12-06 的 race01 **训练集诊断**，56 个不同存档起点、56 个非重复 A 分支、1 场比赛。起点间隔 30 帧，窗口有重叠，不能当作 56 场独立实验。

| 指标 | 复制当前帧 | 预测未来帧 | 预测减去基线 |
|---|---:|---:|---:|
| 全屏 MAE，0–255 | 16.5804 | 11.3576 | -5.2228 |
| 全屏 SSIM | 0.5333 | 0.6088 | +0.0755 |
| 路面 ROI MAE | 23.8792 | 12.6606 | -11.2186 |
| 路面 ROI SSIM | 0.2760 | 0.4248 | +0.1488 |
| 总体动作一致率，n=56 | 50.00% | 62.50% | +12.50 个百分点 |
| 应左转时一致率，n=28 | 46.43% | 50.00% | +3.57 个百分点 |
| 应右转时一致率，n=16 | 43.75% | 62.50% | +18.75 个百分点 |
| 漏转次数，转向样本 n=44 | 15 | 16 | +1 |
| 转反方向次数，n=44 | 9 | 4 | -5 |

漏转定义为未来 v8 选择左／右转，而被评估图上的 v8 选择 A；左右转反另计。总体改善主要不能被解释为漏转减少。以上不是独立测试结果，不能证明泛化或玩家开得更好。

ROI 预先固定为 `y=[64,140), x=[32,176)`，覆盖中央近处路面并尽量避开 HUD／小地图，但不包含全部远处及右侧路缘。报告附红框示意图。它与旧训练报告的 `y=[32,140), x=[0,240)` 不同，不应混比。预测图先四舍五入为 uint8，再交给 v8 和图像指标，因此 MAE 与旧浮点训练指标略有差异。SSIM 使用 11×11 高斯窗、sigma=1.5、valid 区域、总体协方差，明确 `data_range=255`。

生成的报告目录含 `report.md`、`report.json`、`per_sample.json`、`cases.png`、`road_roi.png` 和 `predictions.npz`。报告保留集合原有的 `training_ready` / `live_emulator_verified` 标志，不因离线通过而改成已认证。误差较低但漏转、转向改善／退步、梯度较弱但转向正确的案例按固定规则选取；不存在的类别明确记录为空。梯度筛选只提供模糊候选，仍须看图。

## 重跑现有训练集诊断

从仓库根目录、Conda `fsd` 环境运行。每次使用新的输出目录。

```powershell
python Project2/prediction/evaluation/evaluate_predictor.py --data Project2/prediction/prediction_data/lap01/a_only_retry01 --checkpoint Project2/prediction/prediction_data/lap01/a_fit01/best.pt --split train --diagnostic --output Project2/prediction/prediction_data/lap01/premetrics_diagnostic_new
```

程序重新检查原始逐帧输入、连续帧号、60 帧目标、世代、比赛状态以及 PNG 与 NPZ 的一致性。诊断重复分支不计入样本。无效集合／样本会使评估报错，不会静默混入分母。报告同时给出源集合过滤记录；未提供的失败采集目录不会计入这些分母。

## 用 v8 驾驶并完整录制新比赛

这个入口已通过脚本生成、超时清理和合成回调测试，**真实自动驾驶整圈尚待验证**。输出明确标为 `frozen_v8`，不冒充人工驾驶记录。驾驶时保留原控制器的 0.3 秒连续转向限制。

先启动窗口模式的游戏，再运行自动录制：

```powershell
python Project2/prediction/tools/start_game.py --scale 3
python Project2/prediction/control/autodrive_lap.py --output Project2/prediction/prediction_data/v8_test01 --race-id v8_test01 --split test
```

1. 在 mGBA「工具 → 脚本」中运行终端打印的 **`bootstrap.lua`** 那一条 `dofile(...)`。不要只加载 `record_lap.lua`。脚本会重置游戏到开机状态，避免使用 race01 的存档。
2. 恢复运行，通过游戏菜单选择 **Single Player → Mario GP → 50cc → 角色 → Mushroom Cup / Peach Circuit**。不要读取旧存档。Python 最多等待脚本连接 600 秒。
3. 比赛开始后，看到 `v8 driving; do not press game keys.` 就不要再按驾驶键。v8 自动驾驶，录制器从观察到的起终点线开始，完整一圈后结束。
4. 只有终端显示 `complete_lap: true` 才可继续。若撞墙或超时，保留失败目录，换新目录重试；不要手动更改报告为通过。

自动入口为两条本地连接分配空闲端口，避免与已有 8766 服务冲突。驾驶器的 `keysRead` 回调先注入输入，录制器后观察输入；真实回调顺序与重放仍需现场复核。连接失败／中止时释放驾驶输入并保存不完整报告。

每帧 PNG、逐帧实际按键／遥测、每 30 帧完整 savestate、源码和环境信息与原录制一致。另保存 `provenance/v8_decisions.jsonl`、v8 检查点哈希和 `autodrive_summary.json`。用 `viewer.html` 查看，或者打开 `lap_preview.gif` 快览。独立验证集使用另一次重新启动的新比赛，例如目录／race-id `v8_val01` 和 `--split val`；同一场比赛的另一圈不能划到另一集合。

## 从新比赛采 A 分支，再评估

成功录制会生成 `anchors_test.json`，整场比赛的所有起点预先分配为 test。下面随机选择 20 个起点，各自恢复后持续 A 共 60 帧，并采重复分支用于确定性检查。若可用起点不足 20，减少数量。

```powershell
python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/prediction_data/v8_test01/anchors_test.json --num-anchors 20 --actions A --output Project2/prediction/prediction_data/v8_test01/a_pairs
```

在 mGBA 加载这一次打印的 `branch_probe.lua`，恢复运行，采集期间不要按键或读档。原存档保留不动。可用同一清单与 `--read-delay 0.5` 采另一份校验数据，再用 `--compare-runs` 检查延迟是否改变结果；延迟／重复运行不能重复计入训练或评估。

```powershell
python Project2/prediction/evaluation/evaluate_predictor.py --data Project2/prediction/prediction_data/v8_test01/a_pairs --checkpoint Project2/prediction/prediction_data/lap01/a_fit01/best.pt --split test --output Project2/prediction/prediction_data/v8_test01/evaluation
```

评估会用检查点旁的原始 `run.json`，校验训练来源文件哈希，并拒绝与拟合／选模型比赛重叠的 race-id、存档哈希或完全相同输入图。不要复制训练数据后改名字冒充测试集。第一次新比赛只能给出单场探索性结果；仍需更多比赛确认转向子集改善是否稳定。

接下来的顺序：补独立比赛与左右转样本 → 查漏转案例 → 在验证集上做同预算、只改一项的路面损失实验 → 冻结方案后测试。正式的动作条件贡献还需要 A／A+Left／A+Right 三分支和仅图像模型对照；当前 A-only 结果不能回答这个问题。
