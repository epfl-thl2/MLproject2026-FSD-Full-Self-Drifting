# 项目文档索引

[返回项目首页](../README.md) · [预测与视觉驾驶文档](../Project2/prediction/docs/README.md)

本目录收纳跨模块说明和原 `Project2/note/` 的设计、审查、计划及日志。历史文档中的“当前”“下一步”指记录时的状态；项目入口以根 README 为准。

## 环境

- [SETUP：环境配置与验证记录](SETUP.md)
- [预测模块的当前安装与运行](../Project2/prediction/README.md)

## 架构与接口

- [Python / Lua 数据通信](architecture/Data_Commu.md)
- [按键和菜单控制函数](architecture/automatic_func.md)

## 强化学习

- [训练方案](reinforcement-learning/Training.md)
- [奖励设计](reinforcement-learning/Reward.md)
- [阶段 A 验收与审查](reinforcement-learning/PhaseA.md)
- [RL 算法审查](reinforcement-learning/RL_Algorithm_Review.md)
- [RL 代码入口](../Project2/ReinforceLearning/README.md)

## 早期计划

以下为设计历史，不作为当前目录清单或已完成功能声明：

- [项目计划](planning/Plan.md)
- [早期文件结构草案](planning/FileStuctu.md)

## 开发历史与汇报

- [开发过程日志](history/progressing.md)
- [阶段汇报](history/Presentation.md)
- [2026-12-09 预测与控制报告](../Project2/prediction/docs/reports/2026-12-09.md)

## 维护约定

新增跨模块文档放入对应主题文件夹，并在此索引登记。预测模块的具体操作、实验与指标文档放入其自身 `docs/`。保留历史结论的日期与验证条件；代码路径变化后同步修复相对链接。
