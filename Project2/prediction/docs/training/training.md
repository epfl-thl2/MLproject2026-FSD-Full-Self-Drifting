# A-only 未来画面预测：第一次训练

新增的验证集选模与残差输出见 [下一轮实验流程](../evaluation/validation_next.md)。本页以下成绩仍指原始单场训练拟合，不是新方案的测试成绩。

已按 `PredictionModel.md` 完成“单张当前灰度图 + 持续按键 → 60 帧后的灰度图”的最小训练流程。当前模型只覆盖 **A / mask=1**，保持 A 约 1.005 秒。这表示持续加速、不主动转向；车辆仍可能因原有漂移、碰撞或地形改变方向。

## 当前得到什么

- 原始录制：`prediction_data/lap01/`。原始 PNG、操作、遥测、存档及校验清单保留。
- 有效 A 数据：`prediction_data/lap01/a_only_retry01/`，56 个起点各采一次 A 分支和一次重复，共 112 条通过检查；训练只取其中 **56 条非重复样本**。
- 第一次 `a_only/` 在等待加载 Lua 时超时，没有有效样本，保留用于排错，不用于训练。
- 模型与结果：`prediction_data/lap01/a_fit01/`。
- 延迟复核：`prediction_data/lap01/a_only_slow01/`，Python 每次网络读取前等待 0.5 秒；112 条记录与正常采集的图像、帧号、有效按键和更新数完全一致。详见该目录的 `delay_comparison.json`。
- 汇总复核：`prediction_data/lap01/a_only_experiment_review.json`，记录原始归档完整性、延迟对比、独立 NumPy 误差复算和 checkpoint 校验值。

所有起点来自同一次比赛 `race01`，全部属于 train。相邻起点相隔约 30 帧，并不是 56 个独立场景。没有随机拆分相邻画面，也没有把重复采集或延迟复核算作新训练数据。

## 当前实测结果

250 epochs，batch=8，Adam，初始学习率 0.001、余弦衰减至 0.0001，seed=2026。网络约 82 万参数，使用 RTX 5060 Ti；本次训练约 60 秒。最佳 checkpoint 按**训练集 MAE**选择，在第 250 epoch。

下表均为 **训练集拟合成绩，不是验证集或测试集成绩**。MAE 使用 0–255 灰度尺度，越低越好；SSIM 越高越好。

| 指标 | 复制当前画面 | 预测模型 |
|---|---:|---:|
| 全屏 MAE | 16.5804 | 11.3736 |
| 游戏区域 MAE | 18.6700 | 11.8235 |
| 全屏 SSIM | 0.5333 | 0.6090 |
| 游戏区域 SSIM | 0.4441 | 0.5390 |

游戏区域为固定裁剪 `[y=32:140, x=0:240]`，它减少顶部 HUD 的影响，但不是道路/路缘/对手的语义分割。SSIM 使用 11×11 Gaussian、sigma=1.5、valid 区域、总体协方差、data_range=1。

视觉检查：预测画面保留了部分 HUD、背景和车辆形状，但赛道路面、对手和弯道边缘明显模糊，有时保留当前帧的计时数字。平均误差下降不足以证明预览可用。单图输入缺少运动历史、样本少、逐像素 L1 容易产生模糊，是后续需要分别验证的因素。

## 如何查看

在文件资源管理器中打开 `Project2/prediction/prediction_data/lap01/a_fit01/`：

| 文件 | 内容 |
|---|---|
| `train/comparison.png` | 固定均匀抽取 8 个起点：当前、真实未来、预测未来、绝对误差 |
| `train/worst_cases.png` | 误差最大的 8 个样本，避免只看好案例 |
| `metrics.json` | 汇总误差、是否做了泛化评估 |
| `train/per_sample.json` | 每个样本的模型与复制基线指标 |
| `train/predictions.npz` | 全部 56 张预测图，float32 `[N,160,240]`，范围 `[0,1]` |
| `history.jsonl` | 每个 epoch 的训练损失及定期评估 |
| `best.pt` / `last.pt` | 最佳训练拟合权重 / 最终权重；均包含动作位表和预处理说明 |
| `run.json` | 参数、版本、数据来源、逐个 NPZ 的 SHA-256、重复样本排除数 |
| `source/` | 实际训练时使用的模型与训练代码快照 |
| `environment-freeze.txt` | 本次 Conda 环境中的 pip 包版本 |

`a_only_retry01/figures/` 可查看每个起点的真实输入和真实未来图；NPZ 位于 `a_only_retry01/samples/train/`。

## 运行训练

从仓库根目录执行。已激活 `fsd` 时直接使用 `python`；若终端同时显示 `.venv`，先确认 `python -c "import sys; print(sys.executable)"` 指向 `D:\miniconda3\envs\fsd\python.exe`。也可始终使用该解释器的完整路径。

本机已经安装 PyTorch `2.11.0+cu128`，NumPy `2.3.4`、Pillow `12.0.0` 不变。在相同 Windows/NVIDIA 环境重新安装：

```powershell
conda activate fsd
python -m pip install -r Project2/prediction/requirements-collection.txt
python -m pip install -r Project2/prediction/requirements-training.txt
python -m pip check
```

其他机器按 [PyTorch 官方安装说明](https://pytorch.org/get-started/locally/) 选择兼容版本；此依赖文件固定了本机使用的 CUDA 12.8 build。

重新训练时使用**新的输出目录**，例如 `a_fit02`，不会覆盖已有结果：

```powershell
python Project2/prediction/training/train_predictor.py --data Project2/prediction/prediction_data/lap01/a_only_retry01 --output Project2/prediction/prediction_data/lap01/a_fit02 --fit-only --epochs 250 --device cuda
```

训练无需打开游戏。`--device cpu` 也能运行，但更慢。`--fit-only` 明确表示诊断性训练拟合，允许使用结构检查通过、尚未完成正式验收的采集数据；它不会把 `training_ready` 改成 true，也不会创建虚假的验证集。普通训练模式要求采集已验收且包含独立验证比赛。

若需要重新采集 A 数据（输出目录必须不存在）：

```powershell
python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/prediction_data/lap01/anchors_all.json --num-anchors 56 --actions A --output Project2/prediction/prediction_data/lap01/a_only_new
```

在独立 mGBA 会话中打开 ROM，把终端打印的 `dofile(...)` 放入「工具 → 脚本」底部输入栏，点运行。模拟器需要继续运行，期间不要手动按键、读档或重置。

## 单张图片推理

输入必须是原生 240×160 PNG，程序使用与采集相同的灰度公式。输出为预测的灰度 PNG，已有文件不会覆盖：

```powershell
python Project2/prediction/tools/predict_frame.py --checkpoint Project2/prediction/prediction_data/lap01/a_fit01/best.pt --image Project2/prediction/prediction_data/lap01/a_only_retry01/raw/race01_a00001/mask_1_start.png --mask A --output Project2/prediction/prediction_data/lap01/a_fit01/example_prediction.png
```

当前 checkpoint 对 `A+Left`、`A+Right` 等未训练动作会明确拒绝预测。模型只接收当前图像和按键；速度、位置、圈数、帧号、比赛 ID 不进入网络。

## 下一步

1. 再录制独立比赛，覆盖不同速度、偏航、车群、草地和碰撞状态。至少需要独立的 train / val / test 比赛；三场只是能划分集合，不代表数据量足够。
2. 对每场比赛采集 A 分支。比赛划分先于分支生成；同一源存档及重叠片段必须留在同一集合。
3. 在留出比赛上与复制当前帧比较，报告全屏和游戏区域指标，并查看最差案例；当前单圈拟合权重可作为后续实验的初始化候选，但其迁移收益尚未验证。
4. 加入 `A+Left` / `A+Right` 后，再做动作条件和仅图像模型的对照。A 恒定的数据无法证明网络真正使用了动作编码。
5. 已接通冻结 v8 的离线三图评估，见 [评估说明](../evaluation/premetrics_evaluation.md)。当前已测训练集动作一致率；独立比赛验收和实时端到端延迟仍待完成。

## 损失函数对照实验

保留相同单帧＋动作输入、网络、数据和训练预算，训练器支持：

- `--road-weight 4`：固定路面 ROI 内像素的 L1 权重为其他像素的 4 倍；按总权重归一化。
- `--gradient-weight 0.25`：添加固定路面 ROI 内的梯度幅值差损失，约束路面细节。默认 0。
- 默认 `--road-weight 1 --gradient-weight 0` 的损失值和梯度与原始全图 L1 相同。

ROI 使用与 v8 评估相同的 `y=[64,140), x=[32,176)`，不重新根据实验得分挑选区域。v8 权重、输出和梯度均不用于训练损失。方法依据：[Mathieu 等，视频预测梯度差损失](https://arxiv.org/abs/1511.05440)，此处为该思想在固定路面区域上的简化实现。

一次运行预先声明的四组、三个种子实验（默认各 250 轮）：

```powershell
python Project2/prediction/training/run_loss_ablation.py --output Project2/prediction/prediction_data/loss_study_new
python Project2/prediction/evaluation/summarize_loss_ablation.py Project2/prediction/prediction_data/loss_study_new
```

四组为原 L1、路面 4 倍、梯度系数 0.25、两者组合。每次训练均从随机初始化开始，选择全图训练 MAE 最低的检查点，随后单独用冻结 v8 评分。模型选择规则没有使用 v8 的得分。比较表保留全部试验和同种子基线的配对差值，不能只报最好种子。失败会停止实验并保留原因与日志。

这套 runner 目前明确绑定已审计的 race01、56 个非重复训练分支，属于 **fit-only 可行性实验**。它不会产生独立验证／测试比赛；三个种子也不能替代三场比赛。候选方案必须再在新比赛上验证，才能认定达到 `PreMetrics.md` 的交付要求。

2026-12-09 新增 `--road-region color`：通过真实未来 RGB 的颜色候选掩码加权训练损失，保留完整图像输入／输出和旧默认设置。三组对照及限制见 [颜色道路掩码训练](color_mask_training.md)。

同日新增可选 `--loss-area gameplay --boundary-weight 0.1`，对图标排除与局部边缘位置约束分别做对照。该位置指标是灰度梯度分布代理，不是人工道路分割准确率；两套 v8 评估协议与实验说明见 [边界位置训练](boundary_training.md)。
