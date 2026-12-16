# 预测与视觉驾驶文档索引

[模块首页](../README.md) · [项目文档](../../../docs/README.md)

首次使用先读模块 README，再按任务查找下列文档。历史报告和故障记录保留当时状态；其中的 `prediction_data/` 链接指向不随 Git 分发的本地归档。所有操作命令默认从仓库根目录执行，文中另有说明的除外。

## 数据采集

- [Future-frame prediction: data collection](collection/collection.md)
- [手动跑一圈，再随机选择起点](collection/manual_lap.md)

## 训练与损失实验

- [图标排除与路缘位置约束](training/boundary_training.md)
- [按路面颜色加权未来画面预测](training/color_mask_training.md)
- [本轮提升实验结果（2026-12-06）](training/loss_experiments.md)
- [A-only 未来画面预测：第一次训练](training/training.md)

## 感知与驾驶控制

- [俯视变换与纯视觉速度、方向估计（2026-12-09）](control/bev_odometry.md)
- [画面 → 提前 Command：第一轮实验](control/command_forecast.md)
- [小地图预瞄驾驶实验](control/minimap_driving.md)
- [局部道路主控，小地图提前看弯](control/minimap_local.md)
- [RGB 路边检测与自动驾驶](control/road_autopilot.md)
- [道路时序跟踪与曲线 PID：调研及实验接入](control/road_control_research.md)
- [车体相对坐标与道路历史跟踪](control/road_tracking.md)
- [速度与转向协调实验](control/speed_control.md)

## 评估与验证

- [预测图质量评估：可复现训练、多种子与不依赖 v8 的指标（2026-12-09）](evaluation/image_quality.md)
- [Mario Kart 一秒画面预测模型评估与交付](evaluation/PreMetrics.md)
- [PreMetrics 第一轮评估与 v8 自动录制](evaluation/premetrics_evaluation.md)
- [独立比赛验证、转向选模型与残差对照](evaluation/validation_next.md)

## 运行与故障记录

- [桌面操作恢复记录（2026-12-06）](operations/desktop_recovery.md)

## 需求与研究协作

- [任务：用 RGB 路边检测 + 控制器，让 Peach Circuit 自己跑完一圈](research/codex_task_road_autopilot.md)
- [方向一：用当前画面和玩家按键预测一秒后的画面](research/PredictionModel.md)
- [预测模型与 v8 控制器：需要对齐的问题（2026-12-09）](research/v8_coordination.md)

## 阶段报告与演示

- [2026-12-09 工作记录：从画面预测到道路状态与控制](reports/2026-12-09.md)
