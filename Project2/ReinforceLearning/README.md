# ReinforceLearning · 强化学习实验

此目录保留 DQN、PPO、行为示范及模拟器环境实验。不同后端的时间推进和状态读取方式不同，运行前先确认所用环境与本地资产。

| 文件或目录 | 用途 |
|---|---|
| [src/config.py](src/config.py) | 实验与环境参数 |
| [src/enviroment.py](src/enviroment.py) | 原有模拟器环境（沿用历史文件名） |
| [src/fixed_mgba_env.py](src/fixed_mgba_env.py) | 固定帧 mGBA 环境 |
| [src/retro_env.py](src/retro_env.py) | Retro 环境 |
| [src/agent.py](src/agent.py) / [src/train.py](src/train.py) | DQN 策略与训练 |
| [src/ppo_agent.py](src/ppo_agent.py) / [src/train_ppo.py](src/train_ppo.py) | PPO 策略与训练 |
| [src/evaluate.py](src/evaluate.py) / [src/evaluate_ppo.py](src/evaluate_ppo.py) | 模型评估 |
| [src/observation.py](src/observation.py) / [src/reward.py](src/reward.py) | 状态与奖励 |
| [AtuomaticFunc/](AtuomaticFunc/) | 早期自动操作工具（沿用历史目录名） |

阅读顺序：[环境配置](../../docs/SETUP.md) → [训练记录](../../docs/reinforcement-learning/Training.md) → [奖励设计](../../docs/reinforcement-learning/Reward.md) → [算法审查](../../docs/reinforcement-learning/RL_Algorithm_Review.md)。历史实现和审查意见需结合各自日期理解，不能将代码存在视为训练效果已验证。

本地 ROM、存档、权重、示范和日志不在仓库中。根目录 `requirements.txt` 只记录早期 Stable-Retro 环境，并非所有 RL 实验的完整依赖锁定文件。

[返回项目首页](../../README.md) · [开发历史](../../docs/history/progressing.md)
