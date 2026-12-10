# 评估与诊断

[返回模块首页](../README.md) · [相关说明](../docs/evaluation/premetrics_evaluation.md)

本目录集中保存此类操作入口。以下 Python 命令从仓库根目录执行；先激活模块 README 中的 `fsd` 环境。

```powershell
python Project2/prediction/evaluation/evaluate_predictor.py --help
```

| 入口 | 用途 |
|---|---|
| [analyze_control_quality.py](analyze_control_quality.py) | 统计控制质量与快速反向等诊断 |
| [audit_steering_calibration.py](audit_steering_calibration.py) | 审计转向标定轨迹 |
| [evaluate_commands.py](evaluate_commands.py) | 评估未来 Command 预测 |
| [evaluate_image_quality.py](evaluate_image_quality.py) | 计算图像与路缘质量指标 |
| [evaluate_loss_ensembles.py](evaluate_loss_ensembles.py) | 比较预测模型融合结果 |
| [evaluate_minimap.py](evaluate_minimap.py) | 评估小地图定位 |
| [evaluate_minimap_heading.py](evaluate_minimap_heading.py) | 评估小地图朝向 |
| [evaluate_predictor.py](evaluate_predictor.py) | 未来图像与 v8 三图评估 |
| [evaluate_road_curve.py](evaluate_road_curve.py) | 评估道路曲线与时序平滑 |
| [evaluate_road_follow_labels.py](evaluate_road_follow_labels.py) | 比较路缘标注和道路估计 |
| [evaluate_road_tracker.py](evaluate_road_tracker.py) | 评估道路历史跟踪 |
| [probe_v8_regions.py](probe_v8_regions.py) | 检查 v8 对画面区域的依赖 |
| [replay_road_follow.py](replay_road_follow.py) | 离线回放并统计道路控制决策 |
| [review_minimap_run.py](review_minimap_run.py) | 生成实跑复核与回放 |
| [summarize_loss_ablation.py](summarize_loss_ablation.py) | 汇总损失消融结果 |
| [sweep_time_trial.py](sweep_time_trial.py) | 从固定起点运行控制参数比较 |
| [validate_bev.py](validate_bev.py) | 验证俯视变换和视觉运动估计 |

输入数据、模型或其他参数以各入口的 `--help` 为准。`--help` 只显示用法；真实采集、训练、评估和标定需各自的本地资产。
