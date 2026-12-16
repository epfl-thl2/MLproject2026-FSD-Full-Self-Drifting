# 独立比赛验证、转向选模型与残差对照

2026-12-09：用户要求执行本计划，但桌面 helper 再次报路径不存在，标准恢复及备用入口均失败。独立开发版 `--script` 已测试能连接，但核心读取 API 报错，未用于正式采集。续跑清单为 `prediction_data/validation_campaign04/campaign.json`（六场均未开始）；24 组对照为 `prediction_data/validation_grid_plan02/experiment.json`（仅准备）。本次无新增有效数据、未训练。先恢复桌面连接，再按清单执行；详见 [最新诊断](../operations/desktop_recovery.md)。

2026-12-07 解锁后：`validation_campaign03/v8_train01` 的 v3 整圈实测通过（1,843 更新帧、62 起点）；`branches10` 和 `branches10_slow` 的 40 条分支及全部原始遥测通过延迟对照。已从先前失败存档重现 OAM 113→81 而实际比赛场景不变的误判条件，新规则继续正常采集。当前不再受桌面锁屏阻塞，下述六场正式采集和训练计划仍未执行。

2026-12-07：已通过单起点 0.5 秒延迟对照、原完整圈逐帧审计及 40 起点 A-only 采集（80 条含重复）。新比赛复跑暴露 OAM 比赛状态判定问题，已改用 `mksc_race_v3` 场景指针并通过离线回归；Windows 锁屏使修复后的实机复测未能加载。先解锁并用新目录复测整圈/分支，再扩展下述六场计划。失败归档不作为完整比赛；详见 [最新记录](../operations/desktop_recovery.md)。

2026-12-06 更新：桌面操作、自动菜单和首次 v8 整圈录制均已实测通过。已修正赛道/圈数读取、起跑线前不加速、重启连接时序及暂停加载超时；`--auto-menu` 可自动选择 Mario / 50cc / Peach Circuit。成功录制位于 `prediction_data/telemetry_fix04/v8_train01/`，单起点分支验证位于同级 `branch_smoke/`。详见 [修复与验收记录](../operations/desktop_recovery.md)。下文的路径错误及“整圈待验证”属于此前状态，六场数据计划和模型实验仍未执行。

这轮以 `PreMetrics.md` 为基准。模型输入保持“当前一张 160×240 灰度图 + 持续按键”，目标保持 60 帧后的画面。速度、位置、历史帧不加入输入。当前只有 race01 的有效训练数据；下面的新比赛计划和 24 次实验尚未执行，不代表已经提高了独立测试成绩。

本次验证：69 项全量测试通过，随后新增“MAE 变差但转向改善时按转向选模型”的测试，20 项相关测试再次通过。使用真实 race01 的 56 条非重复样本完成两轮 CUDA 残差训练及冻结 v8 评估，结果在 `prediction_data/residual_integration01/`。短训练后的 uint8 输出仍与复制当前帧一致，转向总一致率同为 50%；这只验证流程可运行，没有展示性能提升。24 次实验的准备清单在 `prediction_data/validation_grid_plan01/`，状态为 `prepared_only`；独立数据缺失时实际执行已验证会报错。当前桌面控制工具报路径不存在，自动操作菜单采新比赛仍受阻，可按下面步骤手动进入游戏，由 v8 驾驶。

## 已实现的修改

- `control/autodrive_lap.py --split` 支持 `train / val / test`。每次从游戏开机重新开始比赛，整场比赛及所有分支归入同一集合。
- `training/train_predictor.py --output-mode residual` 计算 `clamp(current + delta, 0, 1)`。最后一层初始化为零，因此训练开始时精确复制当前帧；参数量不变。默认仍为 `direct`，旧 checkpoint 仍可加载。残差 checkpoint 有独立版本标识，防止误用直接输出的解释方式。
- `--select-by val-turn-agreement` 使用冻结 v8 评估验证集。预测图先四舍五入为原生 uint8，再与真实未来帧使用相同预处理。v8 不参与损失和反向传播。
- 主分数为 `(应左转时一致率 + 应右转时一致率) / 2`，采用整个验证集的分母；同分优先漏转率更低，再优先固定赛道 ROI 的 MAE 更低。完全同分保留较早 epoch。每次还记录逐场结果、混淆矩阵及转向样本数，缺失类别记 null。
- 左右任一类没有样本时，训练开始前报错。左右任一类低于复制当前帧时，该 epoch 不可成为 `best.pt`。若整轮没有合格 checkpoint，只保留 `candidate.pt` 和 `last.pt`，状态为 `no_eligible_checkpoint`。这里“合格”只指选模条件，不代表通过最终验收。
- 训练入口拒绝包含 test 的集合，并在打开该集合的 NPZ 前检查。最终测试使用单独的 `evaluation/evaluate_predictor.py`；评估器核对训练/验证来源的比赛、存档、输入图及冻结 v8 哈希。

## 先采集六场新比赛

预先固定的清单为 [validation_campaign.json](../../examples/validation_campaign.json)。新增 2 场 train、2 场 val、2 场 test，原 race01 继续作为 train。每场初步随机采 40 个起点；不足 40 时应在查看预测成绩前统一调整方案，或者另录一场。新开机并不保证轨迹多样性：还需检查是否重复、是否覆盖不同入弯位置和左右转场景。

在仓库根目录激活 `fsd` 后，先运行窗口模式游戏：

```powershell
python Project2/prediction/tools/start_game.py --scale 3
```

以下示范第一场；六场分别使用清单中的 race-id 和 split，每次使用新的目录，禁止复用旧比赛存档：

```powershell
$raceId = 'v8_train01'
$raceSplit = 'train'
$lapDir = "Project2/prediction/prediction_data/validation_campaign01/$raceId"
python Project2/prediction/control/autodrive_lap.py --output $lapDir --race-id $raceId --split $raceSplit --auto-menu
```

在 mGBA「工具 → 脚本」运行打印的 `dofile(...bootstrap.lua)`，恢复游戏。`--auto-menu` 自动选择 Single Player → Mario GP → 50cc → Mario → Mushroom Cup / Peach Circuit，之后 v8 驾驶；无需按游戏键。只有 `complete_lap: true` 才继续采分支。每次重新生成脚本并加载本轮路径；模拟器没有自动加载 Lua 的已实现命令行入口，代理可用已恢复的桌面工具完成这一步。

```powershell
python Project2/prediction/collection/collect_branches.py --anchors "$lapDir/anchors_$raceSplit.json" --num-anchors 40 --seed 2026 --actions A --output "$lapDir/a_pairs"
```

加载本次打印的 `branch_probe.lua`，恢复运行后等待结束。采完后检查原始逐帧按键、60 帧目标、比赛状态、重复分支及图像。用同一清单、数量、seed 加 `--read-delay 0.5` 采到 `a_pairs_slow`，再复核：

```powershell
python Project2/prediction/collection/collect_branches.py --anchors "$lapDir/anchors_$raceSplit.json" --num-anchors 40 --seed 2026 --actions A --read-delay 0.5 --output "$lapDir/a_pairs_slow"
python Project2/prediction/collection/collect_branches.py --compare-runs "$lapDir/a_pairs" "$lapDir/a_pairs_slow"
```

延迟副本不加入训练。保留所有失败记录，不手改报告状态。当前采集器不会自动把 `training_ready` 改为 true；`--diagnostic-unreviewed` 允许在结构检查和原始逐帧证据复核通过后进行 train/val 诊断实验，并把未完成的现场认证状态写入报告。它不跳过泄漏检查、不放行失败样本，也不产生正式验收结论。

## 数据齐全后运行对照

预先固定 2 种输出 × 4 个梯度系数（0、0.1、0.25、0.5）× 3 个种子（2026、2027、2028），共 24 次。路面像素权重固定 1，每次 250 epochs、batch 8、width 16、Adam 0.001、同一余弦学习率和每 10 epochs 验证。比较同一模式的系数时只改损失；比较同一系数的两种模式时只改输出形式。

```powershell
$base = 'Project2/prediction/prediction_data/validation_campaign01'
$trainVal = @(
  'Project2/prediction/prediction_data/lap01/a_only_retry01',
  "$base/v8_train01/a_pairs", "$base/v8_train02/a_pairs",
  "$base/v8_val01/a_pairs", "$base/v8_val02/a_pairs"
)
python Project2/prediction/training/run_validation_grid.py --data $trainVal --output Project2/prediction/prediction_data/validation_grid01 --diagnostic-unreviewed --execute
```

不加 `--execute` 只写实验计划，不加载图像、不训练。计划目录和实际运行目录必须不同；所有输出目录禁止覆盖。

执行前要求至少两场 train、两场 val，以及验证集整体包含左右转样本。实际每个方向有多少样本、每场表现如何仍需检查；达到最小数量不代表证据充分。对照完成后，按三个种子的平均转向分数选择方案，同分比较平均漏转率和平均赛道 MAE。必须所有种子都有合格 checkpoint 才能入选，不能挑一个幸运种子。缺失或失败的实验不会被静默略过。

查看 `experiment.json`、`summary.json` 和各模型的 `history.jsonl`、`metrics.json`、`val/comparison.png`。若产生 `locked_recipe.json`，其中固定了胜出方案的三个 checkpoint 及哈希；测试时评估这三个 checkpoint，逐场报告结果，不根据测试分数再次选 seed、epoch、损失或 ROI。若没有合格方案，停止在验证阶段分析原因，先不打开测试成绩。

```powershell
# 将 CHECKPOINT 与 OUTPUT 换成 locked_recipe.json 中的模型及一个新的输出目录。
python Project2/prediction/evaluation/evaluate_predictor.py --data "$base/v8_test01/a_pairs" "$base/v8_test02/a_pairs" --checkpoint CHECKPOINT --split test --output OUTPUT
```

这轮仍是 A-only，不能证明模型理解左右按键的效果。下一阶段才加入同一起点的 A / A+Left / A+Right 及仅图像模型对照。是否接实时预览仍以 `PreMetrics.md` 的独立比赛与动作分支结果为准。
