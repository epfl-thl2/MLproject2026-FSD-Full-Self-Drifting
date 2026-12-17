# Prediction · 画面预测与视觉驾驶实验

本模块研究“当前图像与动作 → 未来画面或转向提示”，并提供录制、分支采集、图像评估和视觉驾驶基线。画面预测模型、Command 模型和规则驾驶控制器是不同实验，结果分别验证。

**文档入口：[分类索引](docs/README.md) · [实跑报告与视频](docs/reports/2026-12-09.md) · [项目总览](../../README.md)。**

## 目录

```text
prediction/
├── README.md
├── control/               # 自动驾驶、控制实验与一键启动
├── collection/            # 人工录制、分支采集、回放和归档审计
├── training/              # 模型训练与损失/种子对照
├── evaluation/            # 指标、验证、回放诊断与参数比较
├── calibration/           # 转向响应、地图构建与路缘标注
├── tools/                 # 游戏启动、单次推理、检测与视频导出
├── environment.yml        # Conda fsd：Python 3.13.7 + 采集依赖
├── requirements-collection.txt
├── requirements-training.txt
├── src/                   # 数据协议、模型、感知、控制、Lua 和查看器
├── examples/              # 采集、控制、标定和起点配置
├── tests/                 # 离线测试
├── docs/
│   ├── collection/        # 手动整圈录制、分支采集
│   ├── training/          # 模型训练、掩码与损失对照
│   ├── control/           # RGB、道路跟踪、小地图与速度控制
│   ├── evaluation/        # 指标、图像质量和独立验证计划
│   ├── operations/        # 环境故障与恢复记录
│   ├── research/          # 原始需求、研究任务与 v8 协作
│   └── reports/           # 按日期保存的实验总结
├── media/                 # 已提交的演示与摘要
└── prediction_data/       # 本地采集与实验输出，不提交
```

## 按任务找入口

| 文件夹 | 常用操作 |
|---|---|
| [control](control/README.md) | 自动驾驶、道路跟踪、小地图、速度协调、Command 提示 |
| [collection](collection/README.md) | 人工录圈、起点准备、动作分支采集、回放与审计 |
| [training](training/README.md) | 图像/Command 训练、损失消融、多种子和验证集实验 |
| [evaluation](evaluation/README.md) | 图像指标、模型评估、控制诊断与实跑复核 |
| [calibration](calibration/README.md) | 转向响应标定、地图构建、路缘人工标注 |
| [tools](tools/README.md) | 打开游戏、预测单帧、v8 建议、检测与视频导出 |

2026-12-10 起，原根目录脚本已迁入这些文件夹；旧命令需要加对应目录。共享实现保存在 `src/`，配置仍在 `examples/`，本地数据仍在 `prediction_data/`。每个任务文件夹都有脚本清单和文档链接。

## 安装

下列命令从**仓库根目录**执行：

```powershell
conda env create -f Project2/prediction/environment.yml
conda activate fsd
python -m pip check
python Project2/prediction/tools/start_game.py --check
```

已有 `fsd` 时只需激活。普通 PowerShell 无法加载 Conda 时，可直接使用自己的环境解释器；本机示例为 `D:/miniconda3/envs/fsd/python.exe`。采集环境与根目录的 Stable-Retro 环境分开。

训练和完整测试使用额外依赖：

```powershell
python -m pip install -r Project2/prediction/requirements-training.txt
```

该文件固定本机 Windows / NVIDIA 的 PyTorch CUDA 12.8 构建。其他系统需选择兼容的 PyTorch 构建；采集本身不要求 CUDA。共用代码仍从 `SupervisedLearning/src/` 和 `ReinforceLearning/src/` 导入。

## 驾驶与录制入口

**首次克隆后的准备：**自行准备合法 ROM 和兼容模拟器。`tools/start_game.py` 的普通启动使用本地 mGBA；自动加载 Lua 的入口要求支持 `--script` 的开发版，当前固定路径、版本和哈希见 [RGB 自动驾驶说明](docs/control/road_autopilot.md)。`tools/start_game.py --check` 通过不代表一键驾驶依赖全部就绪。

倒计时启动还要求与模拟器/ROM 对应的 `.state`；它们不在 Git 中。准备好兼容版本后，可按需生成 GP 或 Time Trial 起点，命令会自动操作菜单并更新本机起点配置：

```powershell
# GP 起点，供手动录制使用
python Project2/prediction/collection/prepare_manual_start.py --install
# Time Trial 起点，供小地图等实验使用
python Project2/prediction/collection/prepare_manual_start.py --mode time_trial --install
```

下列 CMD 文件在 Windows 双击运行。它们优先使用本机 `D:/miniconda3/envs/fsd/python.exe`，不存在时使用 PATH 中的 `python`；其他机器可在激活环境后直接运行相应 Python 入口。

| 入口 | 用途与说明 |
|---|---|
| `collection/run_record.cmd` | 人工驾驶录圈，[录制与回放](docs/collection/manual_lap.md) |
| `control/run_road.cmd` | RGB 规则控制，默认 GP 三圈，[自动驾驶](docs/control/road_autopilot.md) |
| `control/run_commands.cmd` | 规则驾驶 + 学习模型的未来转向提示；需要本地模型，[Command](docs/control/command_forecast.md) |
| `control/run_tracker.cmd` | 道路历史跟踪实验，[跟踪说明](docs/control/road_tracking.md) |
| `control/run_curve_pid.cmd` | 曲线 PID 独立实验，尚未完成单圈，[方法与失败记录](docs/control/road_control_research.md) |
| `control/run_minimap.cmd` | 已知赛道小地图预瞄，[小地图驾驶](docs/control/minimap_driving.md) |
| `control/run_minimap_local.cmd` | 局部道路主控 + 小地图看弯，[分工实验](docs/control/minimap_local.md) |
| `control/run_speed_control.cmd` | 速度与转向协调，默认 Time Trial 三圈，[控制说明](docs/control/speed_control.md) |

例如，依赖齐全后运行速度控制：

```powershell
python Project2/prediction/control/launch_minimap.py --speed-control --laps 3 --max-seconds 1500
```

每次运行保存到新的 `prediction_data/` 子目录。具体输出、启停条件和本地查看器路径见对应操作文档。

## 采集、训练与评估

1. **录制真实比赛**：[manual_lap](docs/collection/manual_lap.md) 保存 RGB、输入、遥测和周期存档；用 `collection/replay_lap.py` / `collection/revalidate_lap.py` 检查归档或复核。
2. **选择起点和采集动作分支**：[collection](docs/collection/collection.md) 说明 `collection/sample_anchors.py`、`collection/collect_branches.py` 的协议、重复性与拒收规则。
3. **训练未来画面模型**：[training](docs/training/training.md) 使用 `training/train_predictor.py`，用 `tools/predict_frame.py` 生成单张预测；原始目标保存在 [PredictionModel](docs/research/PredictionModel.md)。
4. **评估**：[PreMetrics](docs/evaluation/PreMetrics.md) 定义交付问题，[v8 三图评估](docs/evaluation/premetrics_evaluation.md)与[图像质量](docs/evaluation/image_quality.md)提供不同视角。
5. **独立验证**：[validation_next](docs/evaluation/validation_next.md) 记录按比赛划分、选模和后续实验。准备配置不等于已采集数据或已完成训练。

只准备采集配置、查看 CLI 的命令：

```powershell
python Project2/prediction/collection/collect_branches.py --anchors Project2/prediction/examples/prediction_anchors.json --num-anchors 10 --prepare-only
python Project2/prediction/training/train_predictor.py --help
python Project2/prediction/evaluation/evaluate_predictor.py --help
```

## 测试与验证边界

```powershell
python -m pip install lupa==2.8  # Enable the Lua protocol tests
python -m unittest discover -s Project2/prediction/tests -p "test_*.py" -v
```

测试包括数据与归档协议、模型损失/选模、道路感知、跟踪、控制与启动器。可选 `lupa` 用于 Lua 行为测试；缺少它时相应测试跳过。完整测试需要训练依赖，不能用缺少依赖的失败结果判断功能回归。

截至 2026-12-09，已有已知 Peach Circuit 起点上的三圈驾驶记录；未来图像预测的独立比赛泛化、多动作收益及完整辅助体验仍待验证。实验成绩与限制集中在[日报](docs/reports/2026-12-09.md)，操作文档中的旧日期保留为当时记录。

`prediction_data/`、模型权重、ROM 和模拟器均不随仓库分发。文档中的本地归档链接只在持有对应数据的机器上可用；可在云端查看的选定视频与摘要放在 [media/2026-12-09](media/2026-12-09)。
