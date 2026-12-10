# Full Self Drifting (FSD)

基于 **Mario Kart: Super Circuit（GBA）** 的驾驶辅助研究项目，长期目标是为视障玩家提供及时、易理解的语音驾驶提示。当前仓库包含强化学习、监督学习驾驶、动作条件画面预测，以及视觉道路感知和规则控制实验。语音提示与完整辅助系统仍属于后续工作。

## 从哪里开始

| 任务 | 入口 |
|---|---|
| 查看当前预测与驾驶实验、运行方法 | [prediction README](Project2/prediction/README.md) |
| 查看实跑视频和阶段结论 | [2026-12-09 实验报告](Project2/prediction/docs/reports/2026-12-09.md) |
| 录制比赛、采集动作分支 | [整圈录制](Project2/prediction/docs/collection/manual_lap.md) · [分支采集](Project2/prediction/docs/collection/collection.md) |
| 训练与评估未来画面模型 | [训练说明](Project2/prediction/docs/training/training.md) · [评估流程](Project2/prediction/docs/evaluation/premetrics_evaluation.md) |
| 使用监督学习驾驶管线 | [SupervisedLearning](Project2/SupervisedLearning/README.md) |
| 了解强化学习代码与设计 | [ReinforceLearning](Project2/ReinforceLearning/README.md) |
| 查找所有文档 | [项目文档索引](docs/README.md) · [预测模块文档索引](Project2/prediction/docs/README.md) |

## 仓库结构

```text
.
├── README.md
├── requirements.txt                # 早期 Stable-Retro 环境依赖
├── docs/
│   ├── SETUP.md                    # 环境安装与历史验证记录
│   ├── architecture/               # Python/Lua 通信、键盘控制接口
│   ├── reinforcement-learning/     # 训练、奖励、阶段验收与算法审查
│   ├── planning/                   # 早期计划与结构草案
│   └── history/                    # 开发日志与汇报
├── Project2/
│   ├── prediction/                 # 画面预测、视觉感知、驾驶控制
│   │   ├── control/               # 自动驾驶和 Windows 一键控制
│   │   ├── collection/            # 录制、采集、回放与归档检查
│   │   ├── training/              # 模型训练与对照实验
│   │   ├── evaluation/            # 指标、验证与控制诊断
│   │   ├── calibration/           # 转向标定、地图与人工标注
│   │   ├── tools/                 # 游戏启动、推理、检测与视频导出
│   │   ├── src/                    # Python/Lua 实现与查看器
│   │   ├── examples/               # 配置、标定结果与赛道先验
│   │   ├── tests/                  # 离线单元与回归测试
│   │   ├── docs/                   # 按任务分类的操作和实验文档
│   │   └── media/                  # 已提交的演示视频与结果摘要
│   ├── SupervisedLearning/         # 示范采集、行为克隆、DAgger
│   ├── ReinforceLearning/          # DQN/PPO 与模拟器环境
│   ├── Automatic_test/             # 早期按键与菜单操作测试
│   └── Reference/                  # 游戏集成参考配置
└── tests/smoke_test.py              # Stable-Retro 实机集成检查
```

预测模块的操作入口已按功能移入子目录，命令示例使用新路径；例如一键速度控制位于 `Project2/prediction/control/run_speed_control.cmd`。原 `Project2/note/` 已按主题迁入根目录 `docs/`；预测模块的需求和日报归入其 `docs/research/`、`docs/evaluation/` 与 `docs/reports/`。

## 环境与快速检查

以下命令均从**仓库根目录**执行。预测模块使用独立的 Conda `fsd` 环境；根目录 `requirements.txt` 对应早期 Stable-Retro 路线，请分别配置。

```powershell
conda env create -f Project2/prediction/environment.yml
conda activate fsd
python -m pip check
python Project2/prediction/tools/start_game.py --check
```

最后一步检查本地模拟器和 ROM，缺少资产时会报错。仅检查命令行接口可运行：

```powershell
python Project2/prediction/collection/collect_branches.py --help
```

模型训练和完整离线测试还需训练依赖。仓库中的依赖文件记录本机 Windows / NVIDIA CUDA 12.8 配置，其他平台需匹配各自 PyTorch 环境：

```powershell
python -m pip install -r Project2/prediction/requirements-training.txt
python -m unittest discover -s Project2/prediction/tests -p "test_*.py" -v
```

可选 Lua 测试使用 `lupa`，未安装时相应测试会跳过。离线测试通过不等于真实模拟器完赛或模型泛化通过。详细安装说明见 [SETUP](docs/SETUP.md)，自动驾驶的额外准备见 [prediction README](Project2/prediction/README.md#驾驶与录制入口)。

## 当前进展与验证范围

截至 2026-12-09 的实验记录：

- **画面预测**：已实现数据采集、训练、损失消融和评估；现有训练集拟合与多种子诊断不能证明独立比赛泛化。
- **视觉驾驶**：RGB + PD、道路历史跟踪、小地图预瞄、速度与转向协调均有独立入口。已有 Peach Circuit 完整三圈记录，具体条件和失败对照见[实验报告](Project2/prediction/docs/reports/2026-12-09.md)。
- **监督学习与 RL**：包含行为克隆、DAgger、DQN/PPO 的实现及实验记录，参见各模块 README 和[算法审查](docs/reinforcement-learning/RL_Algorithm_Review.md)。
- **未来 Command**：有预测与展示原型；规则控制器驾驶成功不代表学习模型已可靠，见 [Command 实验](Project2/prediction/docs/control/command_forecast.md)。

不同比赛模式、控制器和初始状态的成绩不能直接作公平排名。小地图实验使用已知赛道先验；语音引导和跨赛道的辅助效果尚待实现或验证。

## 本地资产与提交约定

ROM、模拟器、存档、原始采集数据、训练权重、日志和虚拟环境由 `.gitignore` 排除。克隆仓库不会获得这些资产；`examples/` 中的存档路径与哈希记录也不包含存档本身。演示用的选定视频、图片及摘要保存在 `Project2/prediction/media/`。

- 通用文档放在 `docs/`，模块操作文档放在相应模块的 `docs/`。
- 操作说明记录可执行步骤；实验报告注明日期、运行条件和验证边界。
- 新文档添加到对应索引，链接使用相对路径；命令默认从仓库根目录执行，另有工作目录时明确注明。
- 本地数据输出使用新目录，保留原始归档和失败记录。

## 参考项目

- [mGBA](https://mgba.io/)
- [Stable-Retro](https://github.com/Farama-Foundation/stable-retro)
- [Mario Kart: Super Circuit Gym Retro integration](https://github.com/LorenzoSimoncini2/MarioKartSuperCircuit-GbAdvance)
