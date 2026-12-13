# 闭环预测模型实验

## 目标

在已有 V8 和 `future_action_k63.pt` 的基础上，验证一个**闭环预测模型**能否比开环延迟预测器更稳定地完成比赛。

这里的“闭环”不是指预测未来画面，而是：

1. 用 V8 在 mGBA 中实际驾驶，产生模型部署时会遇到的闭环状态；
2. 在这些状态上记录 V8 的动作；
3. 训练一个模型：输入当前单帧画面，输出约 1.055 秒后（k=63 帧）V8 会执行的动作；
4. 部署时把模型输出延迟到目标帧执行，形成闭环。

## 为什么要和开环预测器区分

之前的 `future_action_k63.pt` 用人类示教数据训练，训练状态来自人类驾驶分布。把它延迟后直接开车时，车辆很快进入模型没见过的状态，开环误差累积，撞墙。

闭环版的关键变化是：**训练状态来自 V8 实际驾驶轨迹**，标签也是同一轨迹上 V8 的未来动作。它更接近部署时模型会看到的状态分布。

这仍然不是完整的 DAgger；只是先用现有 V8 回放日志做闭环蒸馏。若仍失败，再考虑让模型自己跑、由 V8/人类在访问状态上重新标注。

## 输入与输出

- 输入：当前单帧灰度图，高 160、宽 240，`uint8 / 255`，形状 `[1, 1, 160, 240]`。
- 输出：三类动作 `A / A+Right / A+Left`（mask 1/17/33）。
- 时间：目标帧 = 输入帧 + 63（59.7275 FPS 下约 1.055 秒）。
- 训练标签：同一 V8 回放中，目标帧附近决策行上的 `predicted_mask`。
- 部署：在 t 推理，排队到 t+63 执行；V8 负责队列填充前的 warmup 和空队列 fallback。

## PD 闭环版本

预测器给“未来参考”，V8 给“当前反馈”，PD 用两者之差算当前动作。每个决策：

```text
s_future = P_future(left) - P_future(right)
s_v8     = P_v8(left) - P_v8(right)
error    = s_future - s_v8
command  = s_v8 + Kp * error + Kd * (error - previous_error)
```

`command > threshold` 执行 Left+A，`< -threshold` 执行 Right+A，否则 A。默认 `Kp=1.0, Kd=0.25, threshold=0.15`，动作分数先做 EMA 平滑。

这是**动作分数上的 PD**，不是车辆横向位置/航向角的物理 PD：当前遥测只有速度、圈数、检查点、逆行和地形，没有横向误差。物理 PD 需要额外的车道/参考线检测；当前先用这个可立即测试的版本。

入口：`SupervisedLearning/future_pd_drive.py`。它不需要重新训练；可以用人类训练的 `future_action_k63.pt`，也可以换成闭环蒸馏的 `closed_loop_k63.pt`。

## 数据来源

现有 `SupervisedLearning/log/drive_*` 是 V8 及历史版本的实际驾驶记录，每 15 个决策保存一张 BMP，`decisions.jsonl` 保存每个决策的动作和帧号。用这些日志构造：

- 输入图：BMP（转灰度、240×160）；
- 标签：`frame_i + 63` 附近最近的决策行动作；
- 同一盘日志只进入一个集合，避免相邻帧泄漏。

划分：

- 测试：最新一局完整 V8 `drive_20261204_122356`；
- 验证：`drive_20261129_215925`；
- 训练：其余可用日志。

数据量约 950 对，规模不大；结论必须附分母和失败案例。

## 训练

- 结构复用 `BehaviorCloningCNN`（三层卷积 + 512 全连接 + 3 类）。
- 从 `bc_model_v8.pt` 初始化，全部层微调；也可用 `--from-scratch` 对照。
- 加权交叉熵，权重由训练标签频数计算；可用 `--no-balanced` 对照。
- Adam，lr 1e-4，batch 64，weight decay 1e-4，最多 20 epochs；按验证 macro-F1 选模。
- 保存 `closed_loop/checkpoints/closed_loop_k63.pt`，checkpoint 标记 `task=future_action`、`training_source=closed_loop_v8_logs`。

## 离线验收

- 留出 V8 驾驶日志上的三分类 macro-F1、左/右召回、直行误报。
- 与人类训练的 `future_action_k63.pt` 在同一批留出 pairs 上对比。
- 离线指标只作为筛选；最终看闭环驾驶。

## 本次训练结果

数据：915 对；训练 784 / 验证 59 / 测试 72。标签为 A 349、Right+A 205、Left+A 361。测试集是未参与训练的 `drive_20261204_122356`。

主模型 `closed_loop_k63.pt`：

- 从 V8 初始化，20 epochs，best epoch 10；
- 验证 macro-F1 0.4766；
- 测试 macro-F1 0.4687，左召回 0.577，右召回 0.5625，直行误报率 0.667；
- SHA256 `cf2b95da…64119c2`。

从零训练对照 `closed_loop_k63_scratch.pt`：

- 验证 macro-F1 0.4774；
- 测试 macro-F1 0.4397，左 0.5，右 0.3125，直行误报 0.5；
- SHA256 `f3eaf8f1…392f132`。

未加权对照 `closed_loop_k63_unbalanced.pt`：

- 验证 macro-F1 0.4088；
- 测试 macro-F1 0.3810，左 0.308，右 0.25，直行误报 0.4；
- 不推荐。

离线结果只用于筛选：主模型左右召回较均衡但直行误报高；scratch 直行误报低但右转召回差。首轮实机先用主模型，若频繁直道误转，再试 scratch。

## 闭环验收

用 `future_delayed_drive.py`：

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_delayed_drive.py `
  --source predictor `
  --predictor .\closed_loop\checkpoints\closed_loop_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --delay-frames 63 `
  --max-seconds 600 `
  --max-decisions 4000 `
  --log-dir .\log\closed_loop_k63
```

若主模型在直道误转明显，再换：

```powershell
  --predictor .\closed_loop\checkpoints\closed_loop_k63_scratch.pt `
  --log-dir .\log\closed_loop_scratch
```

判读：

- 完成比赛 / 接近 V8：闭环蒸馏有效，保留；
- 仍撞墙：说明只换训练分布不够，下一步需要真正的 DAgger（模型跑、教师标注访问状态）或放弃预测器控制；
- 与 delayed V8 对比：若 delayed V8 正常而闭环预测器仍差，问题在模型；若 delayed V8 也差，问题在延迟本身。

## PD 实机测试

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_pd_drive.py `
  --predictor .\future_action\checkpoints\future_action_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --kp 1.0 --kd 0.25 --threshold 0.15 --ema 0.5 `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\future_pd_k63
```

如果换成闭环蒸馏权重：

```powershell
  --predictor .\closed_loop\checkpoints\closed_loop_k63.pt `
  --log-dir .\log\closed_loop_pd_k63
```

判读：看 `summary.json` 的 `finished/max_lap/max_cp`，以及 `decisions.jsonl` 中 `error`、`command`、`future_mask`、`v8_mask` 是否在卡住前已经异常。若直道频繁误转，先增大 `threshold` 或减小 `kp`；若反应太慢，增大 `kp`；若左右抖动，增大 `ema`（更平滑）或减小 `kd`。

## 风险与边界

- 训练数据来自历史 checkpoint 的 V8 回放，且每 15 个决策才有一个画面，样本少。
- V8 教师不是人类，标签是“V8 未来会做什么”，不是“玩家应该做什么”。
- 这不是完整闭环 DAgger；只验证“用闭环状态蒸馏一个延迟预测器”是否有帮助。
- 若失败，不把它写成 V8 的替代；最多作为负结果。更深一步是把预测器自己开出的状态保存下来，由 V8/人类重新标注，再训练一轮。
