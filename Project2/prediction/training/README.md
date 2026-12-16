# 模型训练与对照实验

[返回模块首页](../README.md) · [相关说明](../docs/training/training.md)

本目录集中保存此类操作入口。以下 Python 命令从仓库根目录执行；先激活模块 README 中的 `fsd` 环境。

```powershell
python Project2/prediction/training/train_predictor.py --help
```

| 入口 | 用途 |
|---|---|
| [run_boundary_study.py](run_boundary_study.py) | 道路边界位置约束对照 |
| [run_color_mask_study.py](run_color_mask_study.py) | 颜色道路掩码对照 |
| [run_loss_ablation.py](run_loss_ablation.py) | 图像损失消融实验 |
| [run_seed_study.py](run_seed_study.py) | 多随机种子训练对照 |
| [run_validation_grid.py](run_validation_grid.py) | 注册或执行验证集选模实验 |
| [train_commands.py](train_commands.py) | 训练未来转向 Command 模型 |
| [train_predictor.py](train_predictor.py) | 训练动作条件未来画面预测器 |

输入数据、模型或其他参数以各入口的 `--help` 为准。`--help` 只显示用法；真实采集、训练、评估和标定需各自的本地资产。
