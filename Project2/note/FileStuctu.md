# Mario Kart 强化学习部分：计划文件结构

这份文档只记录下一步准备采用的结构。**目前尚未创建下面列出的训练文件，也没有开始训练。**先确定文件职责，再逐个实现、在本机训练，最后测试模型。

```text
Project2/
├── Automatic_test/                 # 已有：mGBA 按键原子测试
│   ├── test_function.py            # 按键、菜单选择和赛车动作
│   └── test.py                     # 人工观察动作是否生效
├── Reference/                      # 已有：下载的 Mario Kart Gym Retro 参考集成
│   └── MarioKartSuperCircuit-GbAdvance/
│       ├── data.json               # 参考项目的内存变量地址
│       ├── scenario.json           # 参考项目的奖励和终止条件配置
│       ├── script_*.lua            # 参考项目的 Lua 逻辑
│       └── save_states/            # 参考项目的起点存档
├── ReinforceLearning/              # 计划新增：我们自己的训练程序
│   ├── src/                       # 环境、策略和训练等实现代码
│   │   ├── __init__.py             # Python 模块包
│   │   ├── config.py               # 赛道、动作持续帧数、训练参数等集中配置
│   │   ├── environment.py          # reset/step：复位比赛、执行动作、返回训练数据
│   │   ├── observation.py          # 读取并整理速度、圈数、位置等状态
│   │   ├── reward.py               # 计算每一步奖励及比赛结束条件
│   │   ├── agent.py                # 强化学习策略及其参数更新
│   │   ├── train.py                # 供 Notebook 调用的训练循环、日志和权重保存
│   │   ├── evaluate.py             # 加载权重，独立测试完赛和恢复能力
│   │   └── state_reader.lua        # 若采用 mGBA：只读取游戏状态并发送给 Python
│   ├── notebooks/                 # 使用 Jupyter Notebook 执行训练和测试
│   │   ├── 01_train.ipynb          # 设置参数、启动训练、查看训练指标
│   │   └── 02_evaluate.ipynb       # 加载已有权重、执行测试、展示结果
│   ├── checkpoints/               # 训练时生成的模型权重
│   └── log/                       # 训练和测试生成的日志、指标及本次参数记录
├── note/
│   ├── Data_Commu.md               # 已有：Python 控制、Lua 读状态的通信设想
│   └── FileStuctu.md               # 本文档
├── Mario_install/                  # 已有：本机 mGBA
└── Mario Kart - Super Circuit (USA).gba  # 已有：本机游戏文件
```

## 文件之间如何配合

`notebooks/01_train.ipynb` 是训练入口，负责设置参数、调用 `src/train.py` 并展示训练指标。`src/train.py` 调用 `src/environment.py` 反复进行比赛；环境执行动作后，`src/observation.py` 整理新状态，`src/reward.py` 给出奖励和是否结束，`src/agent.py` 根据这些结果更新策略。训练日志、指标及本次使用的参数记录统一保存在 `ReinforceLearning/log/`，模型权重保存在 `ReinforceLearning/checkpoints/`。

训练完成后，通过 `notebooks/02_evaluate.ipynb` 调用 `src/evaluate.py`，加载已有权重，在未参与更新的比赛中检查表现，无须重新训练。Notebook 负责配置、启动和展示结果，具体实现集中放在 `src/`，避免在多个单元格中重复维护训练逻辑。

参考项目的 `data.json`、`scenario.json`、Lua 脚本和存档用于研究状态、奖励与复位方式；先验证它们是否适用于我们当前的游戏版本，再决定借用哪些设计。原子测试代码已经验证了 Python 向 mGBA 发送按键，因此不另写一套相同的按键函数。

## 尚待确定的接口

- **训练后端：**可以继续使用 mGBA（Python 发按键、Lua 读状态），也可以评估参考项目使用的 Gym Retro 集成。两者的模拟器接口不同；确定并验证后再实现 `environment.py`，不要把两条路径混在一个训练循环里。
- **状态变量：**参考项目中的内存地址须在当前游戏版本上逐项核对；`state_reader.lua` 仅在选择 mGBA 路径时需要。
- **算法与奖励：**先确认环境能够可靠地复位、执行动作、读取新状态，再确定 `agent.py` 的具体算法和 `reward.py` 的奖励公式。

当前只完成了按键原子测试。下一步先实现并单独测试环境接口，再接训练程序；语音指导和图像输入属于后续阶段，不放进这个训练目录。
