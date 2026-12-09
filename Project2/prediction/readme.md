# Action-conditioned Prediction

今日工作与演示视频：[2026-12-09：画面预测、道路状态估计与控制对照](README_2026-12-09.md)。

## Overview

本目录管理动作条件未来画面预测的**数据采集与模型训练**：当前灰度图＋持续按键，预测执行 60 帧后的画面。已完成首轮 A-only 数据采集和训练拟合实验；尚未验证新比赛上的泛化能力。

原始需求保留在 [PredictionModel.md](PredictionModel.md)；完整采集流程、格式、验证与限制见 [采集说明](docs/collection.md)。

训练命令、结果查看与当前限制见 [A-only 训练说明](docs/training.md)。训练使用 Conda `fsd` 中的 PyTorch CUDA；采集依赖版本保持不变。

## Installation

从仓库根目录运行。采集环境统一使用 Conda **`fsd`**，本机环境路径为 `D:\miniconda3\envs\fsd`。pip 25.2、NumPy 2.3.4、Pillow 12.0.0 与原 `.venv` 的版本一致；Python 使用经用户确认的 **3.13.7**，原 `.venv` 为 3.13.6（默认源及 conda-forge 均未提供该 Windows 版本）。mGBA 0.10.5 为独立程序。

在 **Miniconda Prompt**（或已经配置好 Conda 的终端）中激活：

```powershell
conda activate fsd
python -c "import sys; print(sys.executable)"
```

当前普通 PowerShell 不识别 `conda`，且脚本策略阻止加载激活脚本。可在 PowerShell 中通过以下形式直接运行，无需更改脚本策略：

```powershell
& 'D:\miniconda3\Scripts\conda.exe' run --no-capture-output -n fsd python Project2/prediction/start_game.py --check
```

将 `python` 后面的参数替换成所需采集命令即可。`--no-capture-output` 保证等待加载 Lua 时即时显示提示。

在其他机器上按 [environment.yml](environment.yml) 复建：

```powershell
conda env create -f Project2/prediction/environment.yml
conda activate fsd
```

该配置只对本环境使用 conda-forge，不更改全局源。Conda 管理 Python 和环境，NumPy/Pillow 通过环境内的 pip 安装，以保持原 `.venv` 的包版本与来源。原 `.venv` 保留；本说明的 `python` 均指激活 `fsd` 后的解释器。

共用的 `SupervisedLearning/src/common.py`、`ReinforceLearning/src/observation.py` 等留在原位置，由本模块导入复用。

## Quick Start

支持 **[手动跑一圈 → 完整记录 → 重放验证或随机采样](docs/manual_lap.md)**：`record_lap.py` 保存每帧原生彩色 PNG、输入和遥测，每 30 帧保存完整状态；整圈自动结束后选 10 个间隔至少 120 帧的起点。原始数据全部保留，附来源/配置/源码快照和 SHA-256 校验。双击生成的 `viewer.html` 可播放和逐帧查看。

```powershell
python Project2/prediction/record_lap.py --output Project2/prediction/prediction_data/lap01 --race-id race01
```

将终端打印的 `dofile(...)` 粘贴到 mGBA「工具 → 脚本」底部输入框，点击「运行」，恢复游戏并手动驾驶。跨线开始时机、查看录制及后续命令见上述说明。首圈真实记录 `lap01` 已取得并通过修正后的离线复核，真实模拟器回放仍待验证。

第一次验证从 [单起点操作流程](docs/collection.md#第一次操作只验证一个真实起点) 开始：使用 [smoke_anchor.json](examples/smoke_anchor.json)，保存一个真实比赛起点，再采三个动作和一次重复动作。该流程只验证采集，不代表模型已训练或数据已通过真实验收。

游戏实际位于仓库根目录的 `emulator/Mario Kart - Super Circuit (USA).gba`，SHA-1 与项目要求一致。旁边的 win32 installer 是安装包；启动器使用已安装的 `Project2/Mario_install/mGBA.exe`。

```powershell
# 检查路径和 ROM；不打开窗口
python Project2/prediction/start_game.py --check

# 以 4 倍窗口打开游戏（游戏区约 960×640）；关闭失焦/最小化时暂停
python Project2/prediction/start_game.py

# 较小窗口（游戏区约 720×480）
python Project2/prediction/start_game.py --scale 3

# 生成 10 起点采集配置；不运行模拟器、不制造样本
python Project2/prediction/collect_branches.py --anchors Project2/prediction/examples/prediction_anchors.json --num-anchors 10 --prepare-only
```

起点存档准备好后，按 [采集说明](docs/collection.md) 去掉 `--prepare-only`，在独立 mGBA 会话中加载程序打印的 Lua 脚本。

启动器默认强制窗口模式并保持画面比例，覆盖模拟器记住的全屏设置。`--scale` 支持 1–8；显示缩放不会改变采集图片的原生 240×160 尺寸。已经打开的全屏窗口可按 **Alt+Enter** 切回窗口模式。

激活 `fsd` 后，也可从本目录运行 `python collect_branches.py --help`，或从仓库根运行 `python -m Project2.prediction.collect_branches --help`。

## Inputs, Outputs, and Configuration

- 起点来源与比赛划分：[examples/prediction_anchors.json](examples/prediction_anchors.json)。
- 命令参数：`--num-anchors`、`--horizon`、`--actions`、`--seed`、`--output`、`--read-delay`。
- 默认输出：本目录的 `prediction_data/<时间戳>/`，已被 Git 忽略。
- 图片：完整 HUD 在内的 `uint8[160,240]`。NPZ 保存有效按键、执行帧数、起终帧号、比赛/起点/分支 ID、世代和 split。
- `start_game.py` 优先查找 `Project2/emulator`，再查找根目录 `emulator`；可用 `--rom`、`--emulator` 显式指定。

## Architecture and Core Components

```text
prediction/
  readme.md
  PredictionModel.md
  collect_branches.py          # 采集入口
  train_predictor.py           # 训练入口，支持明确的 fit-only 实验
  predict_frame.py             # 单张图片 + 支持的按键 → 未来灰度 PNG
  record_lap.py                # 手动整圈录制与自动选择起点
  sample_anchors.py            # 从已录一圈重新随机选择起点
  replay_lap.py                # 重放原操作、逐帧比较或只检查文件完整性
  revalidate_lap.py            # 使用修正后的规则复核既有记录，保留原始归档
  start_game.py                # 路径查找、ROM 校验和游戏启动
  requirements-collection.txt
  requirements-training.txt   # 本机 PyTorch CUDA 训练依赖
  environment.yml             # Conda fsd 环境，固定 Python 和采集依赖版本
  src/
    branch_probe.py            # Lua 生成、遥测解码、逐帧验证
    branch_probe.lua           # 帧边界存档和动作分支采集
    future_dataset.py          # 分组、存储、拒收、报告和对照图
  examples/prediction_anchors.json
  tests/test_branch_probe.py
  docs/collection.md
  prediction_data/             # 本地数据和准备配置，不提交 Git
```

## Verification

完整测试集现为 **43 项**；本次 **19 项**录圈、归档/回放及复核相关测试通过。真实整圈 `lap01` 保存了 1662 张画面、56 个候选状态，全部原始文件哈希通过；修正检查点步长规则后，复核通过并选出 10 个起点。真实模拟器整圈回放仍待验证，详见 [整圈录制说明](docs/manual_lap.md#验证范围)。

```powershell
python -m unittest discover -s Project2/prediction/tests -p "test_*.py" -v
```

21 项采集测试覆盖模拟的 10 起点/40 分支、按比赛划分、完整数据格式、重复性、延迟、拒收和连接诊断。Lua 测试使用可选 `lupa`，详见采集说明。

另有 3 项保存会话回归测试，验证成功保存后的正常断开、分片/背压下的结束确认，以及意外断开仍保留错误提示。

2026-12-02 已在 `fsd` 中验证 Python/包版本、`pip check`、合计 24 项离线测试、ROM 检查和单起点配置生成。可选 Lua 测试复用本地 `tmp/branch_probe_test_deps`；它不是采集运行依赖。

已完成 `prediction_data/smoke_retry01` 与 `smoke_retry01_slow` 的单起点三动作实验；随后完成 `lap01` 的 56 起点 A-only 正常采集、重复与慢读取对照，并训练首个预测器。详见 [训练说明](docs/training.md)。独立比赛上的泛化、多动作条件效果和完整交付验收仍未完成。

## Limitations and Troubleshooting

- `--prepare-only` 仅生成配置；真实样本目前位于 `smoke_retry01` 与 `smoke_retry01_slow`。`smoke_normal` 是先前未成功启动新 Lua 脚本的失败记录，已保留。
- 采集时加载新生成的 `branch_probe.lua`，也可在 mGBA 脚本窗口执行终端打印的 `dofile(...)`。连接等待默认 300 秒；看到 `mGBA connected` 后恢复模拟器运行。
- 真实起点应来自 Peach Circuit，驶过起跑线后保存，不能使用暂停菜单或完赛状态。
- ROM、安装包、模拟器程序和采集输出都不提交 Git。
- 原监督学习录制、训练、驾驶入口仍在 `SupervisedLearning`；它们没有被迁移到预测模块。

## Development and Further Documentation

- [完整采集说明](docs/collection.md)
- [游戏环境配置](../../docs/SETUP.md#11-windows-standalone-mgba--lua-collection-setup)
- [起点清单模板](examples/prediction_anchors.json)
