# Mario Kart 强化学习审查与改进交接

审查日期为 2026-11-28。任务范围是让 Mario 从指定起点自动驾驶，在 Peach Circuit 的 Race 模式下连续跑完三圈，触发游戏完赛状态，名次不限。本文以默认的 `fixedmgba` 后端和 `reference` 奖励模式为准。项目链接均相对于本文所在的 `note/` 目录。

## 1. 结论与现有证据

**保留 PPO 和 Double DQN。** 两种算法原则上都可以从画面学习离散驾驶动作。当前版本需要先修正训练样本、程序入口和跨圈计分，再判断合理超参数下的完赛能力。现有证据支持“人能跑完这条赛道”，对“当前受限动作能否跑完”和“策略是否能稳定完赛”仍需分别验证。

| 已核对的材料 | 观察结果 | 对后续工作的含义 |
| --- | --- | --- |
| [teacher.npz](../../Project2/ReinforceLearning/demonstrations/teacher.npz)、[teacher_clean.npz](../../Project2/ReinforceLearning/demonstrations/teacher_clean.npz)、[teacher_maxframe.npz](../../Project2/ReinforceLearning/demonstrations/teacher_maxframe.npz) | 三份人工示范都有有效圈数 `0 → 1 → 2 → 3`。起跑前还能读到 `lap=2005`。 | 可直接用于离线验证跨圈逻辑。录制时人工按键没有受当前策略相同的时长和动作掩码约束。 |
| [PPO 长训练日志](../../Project2/ReinforceLearning/log/ppo_train_20261127_183545.jsonl) | 实际记录 16,625 步。474 个已结束回合中，71 次到达 `cp=4`，403 次因持续反向截断，没有课程晋级。 | 随机采样偶尔能到第一道门。目录名中的 30,000 是目标步数。 |
| [该 PPO 模型的确定性评估](../../Project2/ReinforceLearning/log/ppo_evaluate_20261128_091152.jsonl) | 已记录的 52 步全部选择加速，全部为 `cp=0`。日志没有该回合的结束记录。 | 能确定这 52 步没有通过第一道门，无法给这次评估补记最终结果。 |
| [旧版 DQN 训练日志](../../Project2/ReinforceLearning/log/train_20261127_085017.jsonl) | 1,000 步训练中曾在第一圈到达 `cp=16`，动作含漂移。 | 这次实验使用旧动作配置。当前 DQN v2 需要独立的训练和评估记录。 |

审查使用了源代码、说明文档、教师数据和已有日志，复跑了两个 CPU 冒烟测试，并用不启动游戏的定向测试复现了下文的 PPO 历史错位和 DQN 入口报错。已有两种算法的训练和评估逐步日志均未记录策略进入 `lap=1`。本次没有启动模拟器重新训练。

## 2. 两种算法共用的环境问题

### 2.1 修正跨圈时的虚假进度跃升〔优先〕

当前 `race_progress()` 使用 `lap × 29 + cp`。教师轨迹显示，跨线后圈数先变，检查点会在几帧后才归零。在 `teacher_maxframe.npz` 中，第一次跨圈确实出现了以下序列。[进度计算](../../Project2/ReinforceLearning/src/observation.py) · [奖励与历史最高进度](../../Project2/ReinforceLearning/src/reward.py)

| 遥测 `(lap, cp)` | 现公式结果 | 游戏进展 |
| --- | ---: | --- |
| `(0, 28)` | 28 | 第一圈最后一道门 |
| `(1, 28)` | 57 | 刚跨线，仍保留旧圈的门号 |
| `(1, 0)` | 29 | 第二圈起点 |
| `(1, 4)` | 33 | 第二圈第一道门 |

采到 `(1, 28)` 时，课程会把未跑的路段算作已到达，奖励器还可能将历史最高进度锁到 57，使第二圈多个真正经过的门失去奖励。

**修改与验收。** 按已确认的圈数和顺序过门事件维护累计进度。覆盖圈数先变、检查点稍后归零以及采样直接跳过中间帧的情况。奖励、课程判定、训练和评估日志共用该进度。用三份教师轨迹离线回放，要求起跑前不计分，跨线只记一次，示例序列不虚增一圈，第二圈和第三圈的正常过门仍各得一次分。另用倒退再过同一门的样本验证不会重复得分。

### 2.2 区分课程成功与三圈完赛，校正奖励

两个评估入口默认以 `cp=4` 为目标。达到目标会提前结束回合并获得课程奖励。默认 `reference` 奖励分支识别到真正完赛时直接返回 0，配置中的 `finish` 权重用于另一奖励分支。与此同时，长训练有 437 步在 `lap=0, cp=0` 获得超过 100 的单步奖励，首次获得有效进度就可能领到整道门的分值。[奖励分支](../../Project2/ReinforceLearning/src/reward.py) · [课程终止](../../Project2/ReinforceLearning/src/fixed_mgba_env.py) · [PPO 评估](../../Project2/ReinforceLearning/src/evaluate_ppo.py) · [DQN 评估](../../Project2/ReinforceLearning/src/evaluate.py)

**修改与验收。** 将第一次有效的起点读数设为进度基线。给后续有效过门和真实完赛明确赋奖，课程阶段奖励单独记录。为两种算法增加显式全程评估模式，关闭课程达标早停，分别记录最高有效圈数、最高有效进度、完赛状态、用时和结束原因。测试至少覆盖三种情况：课程模式通过第一道门时记录 `target_cp_reached`；全程模式通过同一道门后继续驾驶；有效比赛到达 `lap=3` 且出现完赛状态时只记录一次 `finish`。暂停或单独出现非比赛状态不能算完赛。

### 2.3 验证动作可达性与模拟器时序

当前有效动作有直行加速、前进左转、前进右转和两种倒车反打。转向持续 0.6 秒，之后强制直行加速 0.8 秒，期间无法继续压弯或反向微调。默认 mGBA 桥接通过独立请求发送动作、读取遥测和截图，模拟器在 Python 推理和参数更新期间仍可能推进。[动作配置](../../Project2/ReinforceLearning/src/config.py) · [环境单步执行](../../Project2/ReinforceLearning/src/fixed_mgba_env.py) · [桥接实现及 Lua 模板](../../Project2/ReinforceLearning/src/observation.py)

**修改与验收。** 先让人工驾驶走与 agent 相同的动作解码、时长和掩码，记录完整轨迹及最先卡住的弯。如果该弯无法稳定通过，优先缩短控制周期或开放连续转向，再重复同一实验。为每步记录动作实际生效和结束的帧号，使奖励遥测与返回画面对应同一决策边界。从同一存档回放相同动作序列，对比帧数和过门轨迹。若动作已可复现、策略仍难区分运动方向，再试有顺序的连续帧输入。当前逐像素取两帧最大值会丢失时间先后。

## 3. PPO 专项

### 3.1 修复 rollout 中上一动作错位〔优先〕

`PPOAgent.act()` 用决策前的历史计算旧动作概率，然后调用 `commit_action()`。外层训练随后调用 `store()`，此时读到的历史已经是本步动作。定向测试复现了“决策前动作 1，本步选择动作 4，缓冲区保存的上一动作却为 4”。更新时，概率比的分子、分母和价值网络训练由此使用了不一致的状态输入。[PPO 采样、存储与更新](../../Project2/ReinforceLearning/src/ppo_agent.py) · [训练循环](../../Project2/ReinforceLearning/src/train_ppo.py)

**修改与验收。** 决策前复制动作历史，把副本与当时的动作掩码、所选动作和旧对数概率一起存入缓冲区。下一状态估值继续使用执行动作后的历史。用包含“加速后左转”的小样本测试，在冻结网络且尚未做梯度更新时，用缓冲区重算旧概率，每个样本的新旧概率比应在浮点误差内等于 1；同时直接断言缓冲区中的历史等于采样前历史。裁剪目标和 GAE 主体可以保留。

### 3.2 降低长程驾驶中的强制随机探索

当前行为分布为模型概率与均匀分布各占 50%。五个动作全部合法时，即使模型确信该左转，执行左转的概率最高也只有 60%，两种倒车反打合计仍至少有 20% 概率。应在修复历史错位后做对照实验。[分布实现](../../Project2/ReinforceLearning/src/ppo_agent.py) · [探索比例](../../Project2/ReinforceLearning/src/config.py)

**修改与验收。** 逐阶段降低混合比例，保持同一批 rollout 的采样与更新使用一致的混合系数和合法动作掩码。固定评估条件，比较确定性策略通过第一道门、第一圈和三圈的比例。课程晋级应参考该评估结果。

### 3.3 保留行为克隆的动作头，核对示教标签

`--bc-init` 加载教师模型后会进入 `not args.resume` 分支，随后 `apply_action_prior()` 清零动作头权重，覆盖教师学到的动作偏好。示教录制器还可能输出旧动作名和时长档位，例如 `reverse`、`drift_left`，与当前五动作表不一致。[PPO 初始化](../../Project2/ReinforceLearning/src/train_ppo.py) · [动作先验](../../Project2/ReinforceLearning/src/ppo_agent.py) · [示教录制与编码](../../Project2/ReinforceLearning/src/demonstration.py)

**修改与验收。** 仅从零训练时重置动作先验。加载兼容 BC 模型后，在首次优化前用同一批画面、历史和掩码比较动作 logits，确认移交前后相同。按按键语义映射旧示教标签，统计可用和无法映射的样本；对有歧义的标签重新采集。保留已有教师轨迹用于跨圈验证，即使其中的某些动作标签无法用于模仿训练。

## 4. DQN 专项

### 4.1 修复正式训练、续训和评估入口〔优先〕

`DQNAgent` 使用 `online` 和 `target`，正式入口却读取 `agent.network.action_history_size`。使用替身模拟器调用 `train.main()` 后，在第一次交互前复现了 `AttributeError: 'DQNAgent' object has no attribute 'network'`。已有 CPU 测试直接调用 agent，因此仍能通过。[DQN 实现](../../Project2/ReinforceLearning/src/agent.py) · [训练与续训入口](../../Project2/ReinforceLearning/src/train.py) · [评估入口](../../Project2/ReinforceLearning/src/evaluate.py)

**修改与验收。** 在上述训练、续训检查和评估三处统一读取 `agent.online.action_history_size`，或由 agent 公开同一个只读属性。使用替身环境从正式入口完成短训练、保存、续训和贪心评估。保留当前 Double DQN 核心更新：在线网络在下一状态的合法动作中选择动作，目标网络计算该动作的价值。

### 4.2 区分截断与终止，处理不同课程阶段的回放

当前回放用 `terminated or truncated` 构造 `done`。真正的任务终止与外部限时截断都把未来价值置零。课程晋级后，旧阶段“到门即终止并加奖”的样本与新阶段“到同一门后继续驾驶”的样本还会混合，当前网络没有课程目标输入。[回放写入及课程逻辑](../../Project2/ReinforceLearning/src/train.py) · [Double DQN 价值目标](../../Project2/ReinforceLearning/src/agent.py)

**修改与验收。** 分开存储回合边界和是否允许 bootstrap。真实完赛或明确的任务失败令未来价值为零；外部限时截断且末状态有效时，从该末状态估值。外部重置造成不连续的样本应单独处理，避免从下一局起点取值。课程切换时，简单方案是分阶段管理回放；若需要复用旧数据，则显式输入课程目标，并按目标重算奖励与终止标记。用同一状态构造终止和限时截断两个样本，验证对应目标分别为即时奖励和“即时奖励 + 折扣后的下一状态价值”。

## 5. 建议实施顺序

1. **先做离线修复。** 以教师真实跨圈序列、PPO 冻结网络的概率比、DQN 正式入口的短流程作为三个独立回归测试。
2. **建立全程基准。** 对齐模拟器决策边界，校正奖励，完成同一受限动作下的人工三圈实验，并打通全程评估。人工驾驶在此处用于判断哪些动作序列能实际开过赛道。
3. **分别训练和验收。** 可先集中做 PPO，利用已有教师数据和训练日志；用修通的 DQN v2 做独立对照。先看确定性策略是否能稳定完成第一圈，再看三圈完赛率。报告评估局数、成功局数、起点条件和用时；单一起点的可复现成绩与起点变化后的稳定性分别报告。
4. **最后比较超参数。** 保持环境、奖励和评估协议一致，再分别比较 PPO 的探索比例和学习率、DQN 的探索调度和回放设置。每次保留对应 checkpoint 与评估日志，避免用随机训练中的单次最远进度代替完赛率。

审查按原任务跳过 `__MACOSX/`、`Prework/`、`Mario_install/` 以及扩展名为 `.gba`、`.sav`、`.zip` 的文件。算法依据可参阅 [PPO 原论文](https://arxiv.org/abs/1707.06347)、[Double DQN 原论文](https://arxiv.org/abs/1509.06461) 和 [Gymnasium 的时间截断说明](https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/)。
