# Mario Kart DQN Training Guide

本文档记录当前项目的两种训练模式：

1. 从零开始训练
2. 在现有 18 动作模型上继续训练

## 当前训练前提

### 初始 state

继续使用现有的 mGBA prestart state：

```text
ReinforceLearning/checkpoints/mgba_start.state
ReinforceLearning/checkpoints/mgba_start.json
```

不要使用 Reference 的 Gym Retro state，也不切换到 Time Trial。

### 动作空间

当前模型输出：

```text
6 个动作组合 × 3 个持续时间挡位
= 18 个 Q-value
```

动作组合：

```text
accelerate
turn_left
turn_right
reverse
drift_left
drift_right
```

持续时间：

```text
挡位：
1
2
3

accelerate/reverse = 0.5 + 挡位 × 0.15：
0.65 s
0.80 s
0.95 s

turn_left/turn_right = 0.3 + 挡位 × 0.10：
0.40 s
0.50 s
0.60 s

drift_left/drift_right 暂按普通转向公式：
0.40 s
0.50 s
0.60 s
```

### 每个 episode 的首动作

每次 `MarioKartEnvironment.reset()` 后，第一个动作固定为：

```text
accelerate / 挡位1 / 0.65 s
```

它对应动作索引 `0`。这个动作不参与 DQN 选择，执行后从第二步开始恢复正常的 epsilon-greedy 选择。日志中的 `forced_action=True` 表示该步被环境强制，`requested_action_index` 记录网络原本请求的索引，`action_index` 记录实际执行的动作，`duration_level` 记录实际挡位。

在 `lap` 尚未初始化、仍处于起跑线前时，只开放前 9 个动作：

```text
accelerate
turn_left
turn_right
```

每个动作组合仍有 3 个持续时间；`reverse` 和左右 drift 只有在进入 `lap=0` 后才开放。手动测试其他首动作时，可在 `environment_test.py` 同时加：

```text
--no-force-first-action --no-prestart-action-mask
```

动作索引顺序是“动作组合优先、持续时间次之”：

```text
0 accelerate / 挡位1 / 0.65
1 accelerate / 挡位2 / 0.80
2 accelerate / 挡位3 / 0.95
3 turn_left / 挡位1 / 0.40
4 turn_left / 挡位2 / 0.50
5 turn_left / 挡位3 / 0.60
...
```

本次从旧的 `0.2/0.4/0.5` 持续时间语义切换到挡位 `1/2/3` 后，旧 18 动作 checkpoint 虽然动作数量仍是 18，但 duration metadata 不兼容；`train.py` 和 `train_ppo.py` 会拒绝续训，评估也会拒绝加载。需要新建实验 checkpoint。

### 旧 checkpoint

旧模型已经移动到：

```text
ReinforceLearning/checkpoints/legacy_8action/
ReinforceLearning/checkpoints/legacy_24action_old_durations/
ReinforceLearning/checkpoints/legacy_24action_02_04_06/
ReinforceLearning/checkpoints/legacy_24action_before_removing_coast_brake/
```

8 动作模型和当前网络输出数量不兼容；旧 24 动作模型的持续时间或时间倍率与当前动作语义不一致，因此都不能用于续训。

### Epsilon 调度

当前按“首次训练”和“续训”区分：

```text
首次训练：epsilon 1.0 → 0.2
续训：    epsilon 0.6 → 0.2
```

`exploration_fraction=0.8` 表示在本次运行前80%的步数内线性衰减，之后保持0.2。

续训时会从0.6重新建立探索周期，按本次剩余训练步数衰减，不会继承上一轮已经降到0.2的epsilon。

可覆盖的参数：

```text
--epsilon-start 0.6
--epsilon-final 0.2
--exploration-fraction 0.8
```

当前 checkpoint 的续训示例：

```text
已有 steps_done = 1000
目标 timesteps = 2000
剩余步数 = 1000
epsilon horizon = floor(0.8 × 1000) = 800
epsilon 起点 = 0.6
epsilon 最低值 = 0.2
```

对应命令：

```powershell
python train.py --resume E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\dqn_latest.pt --timesteps 2000 --learning-starts 200 --buffer-size 3000 --batch-size 16 --checkpoint-interval 500 --log-interval 1 --target-update 100 --device cuda
```

首次训练不传 `--resume`，epsilon 会从1.0开始；续训默认从0.6开始。

### 加权 epsilon 探索

epsilon 触发随机动作时，不再对全部动作做完全均匀采样，而使用：

```text
accelerate       50%
turn_left        10%
turn_right       10%
drift_left       10%
drift_right      10%
reverse          10%
```

每个动作组内部的三个持续时间平分该组概率。起跑线前 mask 只保留加速和普通转向后，程序会自动对可用动作重新归一化，因此不会在 prestart 阶段随机执行 reverse 或 drift。

加权探索只影响训练时 epsilon 随机选动作；`evaluate.py` 的 greedy 评估不使用 epsilon，也不使用这组概率。

---

# 模式 1：从零开始训练

## 用途

当以下情况出现时使用：

- 第一次训练当前 18 动作模型；
- 动作空间或网络结构发生变化；
- 想重新开始一个完全独立的实验；
- 当前没有可匹配的 18 动作 checkpoint。

## 操作步骤

1. 打开 mGBA，确保游戏处于可运行的比赛状态。
2. 执行训练命令：

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\src

python train.py --timesteps 1000 --learning-starts 200 --buffer-size 3000 --batch-size 16 --checkpoint-interval 500 --log-interval 1 --target-update 100 --device cuda
```

3. 终端出现：

```text
Listening on 127.0.0.1:8765
```

4. 在 mGBA 中加载：

```text
E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\src\state_reader.lua
```

5. 保持 mGBA 运行，等待训练结束或按 Ctrl+C 中断。

## 这条命令的含义

| 参数 | 含义 |
| --- | --- |
| `--timesteps 1000` | 第一轮训练到累计 1000 个环境决策 |
| `--learning-starts 200` | 收集 200 条 transition 后开始更新网络 |
| `--buffer-size 3000` | ReplayBuffer 容量 |
| `--batch-size 16` | 每次训练的 mini-batch |
| `--checkpoint-interval 500` | 每 500 步保存 checkpoint |
| `--log-interval 1` | 每步写入日志，适合诊断动作分布 |
| `--target-update 100` | 每 100 个环境步同步目标网络 |
| `--device cuda` | 使用 GPU |

训练按累计里程碑推进：

```text
1000 -> 2000 -> 3000 -> 4000 -> ...
```

每一轮完成后查看 reward、动作分布和 `max_cp`，再决定是否继续下一轮。

## 输出文件

```text
ReinforceLearning/checkpoints/dqn_latest.pt
ReinforceLearning/checkpoints/dqn_best.pt
ReinforceLearning/log/train_YYYYMMDD_HHMMSS.jsonl
```

`dqn_latest.pt` 用于继续训练，`dqn_best.pt` 用于评估最佳 episode。

如果训练时使用了自定义 `--save-dir`，评估和续训必须使用该目录下的 checkpoint。例如本次加权探索训练使用：

```text
ReinforceLearning/checkpoints/weighted_exploration/dqn_latest.pt
```

而不是旧的：

```text
ReinforceLearning/checkpoints/dqn_latest.pt
```

两个文件的修改时间和哈希不同；用错路径会评估到上一轮旧模型。

---

# 模式 2：在现有模型上继续训练

## 用途

当以下条件都满足时使用：

- 已经有一个当前 18 动作空间的 `dqn_latest.pt`；
- 网络结构和动作空间没有改变；
- 想保留已有网络、优化器和训练步数。

不能对 `legacy_8action/` 中的旧模型使用此模式。

## 操作步骤

1. 打开 mGBA，确保游戏可运行。
2. 执行续训命令：

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\src

python train.py --resume E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\dqn_latest.pt --timesteps 2000 --learning-starts 200 --buffer-size 3000 --batch-size 16 --checkpoint-interval 500 --log-interval 1 --target-update 100 --device cuda
```

3. 看到 `Listening` 后再次加载 `state_reader.lua`。

## `--timesteps` 的语义

续训时 `--timesteps` 表示累计总步数，不是本次新增步数。

例如：

```text
checkpoint 中 steps_done = 1000
新命令 --timesteps 2000
实际继续训练约 1000 步
```

如果 checkpoint 已经在 2000 步，而命令仍写 `--timesteps 2000`，程序不会继续训练。

下一轮只需把目标改成 3000：

```powershell
python train.py --resume E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\dqn_latest.pt --timesteps 3000
```

之后依次使用 `--timesteps 4000`、`5000`、`6000` 等累计目标。

## 续训会恢复什么

会恢复：

- online network
- target network
- optimizer
- `steps_done`
- best episode reward

不会恢复：

- ReplayBuffer

ReplayBuffer 不保存，因为原生 240×160 双份状态占用很大。续训后会先用新 transition 重新填充 buffer。

### 有符号 speed 修复后的续训

本次把 `speed` 从 `|u2` 修正为 `|i2`，只改变遥测解释和 reward 计算，没有改变网络结构或 18 个动作。因此当前 `dqn_latest.pt` 仍可加载续训。

但旧模型训练期间倒车速度曾被误读成很大的无符号数，所以旧 checkpoint 的历史回报不能和新 reward 完全直接比较。继续训练时 ReplayBuffer 会重新填充；评估和比较应以修复后的新日志为准。

---

# 训练后的临时文件

训练结束默认清理：

```text
ReinforceLearning/tmp/mgba_frame*.png
```

日志、checkpoint 和其他文件不会被删除。

如果需要保留中间截图：

```powershell
--keep-temp-images
```

例如：

```powershell
python train.py --timesteps 1000 --keep-temp-images --device cuda
```

---

# 训练后评估

使用最新模型：

```powershell
python evaluate.py --checkpoint E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\dqn_latest.pt --episodes 1 --max-steps 300 --device cuda
```

当前持续时间已改为 1/2/3 挡位。旧的 `dqn_latest.pt` 保存的是 `[0.2, 0.4, 0.5]` metadata，因此会报 duration mismatch；它不能用于当前环境的评估，必须使用当前档位重新训练出的 DQN checkpoint。

再次加载 `state_reader.lua`。

评估会输出：

- `action`
- `duration`
- `action_index`
- `reward`
- 实际 `loop_hz`
- `speed`
- `lap / cp / place`
- 每局动作分布统计

评估不会更新网络，也不会使用 epsilon 随机探索。

---

# PPO 版本

PPO 使用独立的 actor-critic、rollout 和 checkpoint 目录，不会覆盖现有 DQN：

```text
ReinforceLearning/src/ppo_agent.py
ReinforceLearning/src/train_ppo.py
ReinforceLearning/src/evaluate_ppo.py
ReinforceLearning/checkpoints/ppo_reference_v1/
```

PPO 默认参数：

```text
rollout_steps = 128
epochs = 4
minibatch = 32
gamma = 0.99
gae_lambda = 0.95
clip_ratio = 0.2
learning_rate = 0.0001
entropy_coef = 0.03
reward_scale = 0.1
```

`reward_scale` 只用于 PPO 的 value/advantage 计算；日志和 episode return 仍显示原始 reward。

PPO actor 的初始动作 bias 使用与 DQN 加权探索相同的先验分布：

```text
accelerate 50%
turn groups 20%
drift groups 20%
reverse 10%
```

这只是初始化和策略探索的先验，后续仍由 PPO 的 actor loss 和 entropy loss 更新，不是 epsilon-greedy。

第一轮：

```powershell
python train_ppo.py --timesteps 1000 --save-dir E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_reference_v1 --device cuda
```

下一轮：

```powershell
python train_ppo.py --resume E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_reference_v1\ppo_latest.pt --timesteps 2000 --save-dir E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_reference_v1 --device cuda
```

评估：

```powershell
python evaluate_ppo.py --checkpoint E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_reference_v1\ppo_latest.pt --episodes 1 --max-steps 300 --device cuda
```

PPO 是 on-policy，因此每个 rollout 更新后会丢弃旧 rollout；它与 DQN 的 ReplayBuffer 和 epsilon-greedy 机制不同。不要同时让 DQN 和 PPO 连接同一个 mGBA 实例。

当前新训练的 PPO checkpoint 是 `ppo_reference_v1/ppo_latest.pt`。`checkpoints/ppo/ppo_latest.pt` 是旧的 0.2/0.4/0.5 持续时间模型，不能用来评估当前环境。

如果 PPO 第一步 `accelerate` 后仍出现负速度，说明 prestart state 没有被真正恢复。环境现在会拒绝 `abs(speed)>=100` 或 `time>500` 的 prestart 状态，并重试加载。

---

# Teacher Demonstration 与 Behavior Cloning

`demonstration.py` 可以录制人工驾驶作为 teacher，再把 PPO actor 预训练成 student baseline。

## 录制

```powershell
python demonstration.py record --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz
```

按键映射：

```text
X                         accelerate
X + Left/Right            turn_left/turn_right
X + S + Left/Right        drift_left/drift_right
Down + Z                  reverse
Q                         stop recording
```

脚本不会向游戏发送动作；它只读取你当前按住的键盘键和 mGBA 画面。录制时保持 mGBA 窗口获得焦点。默认采样率为 `10 Hz`，当前动作会根据连续按住时间映射到最接近的持续时间挡位。

录制 observation 使用与 `MarioKartEnvironment.step()` 完全相同的 `max_frames(previous, current)` 处理。旧版 `teacher.npz` 若是在修复前生成的，保存的是原始单帧，不应继续用于 BC；请重新录制。

## Behavior Cloning

```powershell
python demonstration.py train --data E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --epochs 20 --device cuda
```

这会训练 PPO 的 CNN actor，并把结果保存成 PPO 可以加载的初始化 checkpoint。当前 actor 是双头结构：

```text
6 类动作组合头
3 类持续时间头
```

BC loss 是两个 class-weighted 交叉熵之和，不再把“动作组合 + 持续时间”当成一个 flat 18 类标签；默认会对 accelerate/level1 等过量类别做逆频率加权。需要复现未加权版本时使用 `--no-balanced`。

注意：旧的 flat-18 `bc_initial.pt` 不包含 `combination_actor` 和 `duration_actor`，不能直接加载到新的双头 actor。必须用同一个 `teacher.npz` 重新运行上面的 `demonstration.py train` 命令。

## 用 BC baseline 初始化 PPO

```powershell
python train_ppo.py --bc-init E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --timesteps 1000 --learning-rate 0.00005 --entropy-coef 0.01 --clip-ratio 0.1 --save-dir E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc_rl --device cuda
```

这里使用 `--bc-init`，只加载 BC 的 actor 网络，不加载旧 PPO 的 optimizer；因此这是一个从 teacher baseline 开始的轻微 PPO 微调，而不是旧的 DQN/PPO 续训。PPO 会重新训练 value head 和 optimizer。

小探索参数：

```text
learning_rate = 0.00005
entropy_coef  = 0.01
clip_ratio    = 0.1
```

录制数据和 BC checkpoint 默认不进入临时截图清理流程。

## DAgger 纠错采集

先使用现有 `teacher_clean.npz`、`teacher_turns.npz`、`teacher_recovery.npz` 训练一个初始 student：

```powershell
python demonstration.py train --data E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher_clean.npz E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher_turns.npz E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher_recovery.npz --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_dagger_init.pt --epochs 30 --device cuda
```

然后运行 DAgger：

```powershell
python dagger.py --checkpoint E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_dagger_init.pt --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\dagger_corrections_01.npz --seconds 300 --device cuda
```

DAgger 中由 student 驾驶；当 student 开始偏离赛道或撞墙时，你直接按正常 mGBA 按键纠正。脚本会在下一个决策使用 teacher 动作，并记录：

```text
当前 student 画面 + teacher 纠正动作 + teacher_mask=True
```

按 `Q` 停止并保存。

DAgger 使用后台键盘监控。teacher 在 student 动作执行期间按下的纠正键会保留到下一个决策，不会因为轮询时刻不对而丢失。起跑前被 action mask 禁用的 reverse/drift 不会接管，这是预期行为。

为避免反复抢占窗口，`automatic.press_buttons()` 不再每次动作都调用 `SetForegroundWindow`。环境只在 reset 时聚焦 mGBA 一次；DAgger 录制期间可以正常操作鼠标或终端，但 teacher 按键前要让 mGBA 窗口重新获得焦点。

把 DAgger 数据与原始示教数据合并重新训练：

```powershell
python demonstration.py train --data E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher_clean.npz E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher_turns.npz E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher_recovery.npz E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\dagger_corrections_01.npz --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_dagger_v1.pt --epochs 30 --device cuda
```

`demonstration.py` 会自动只使用 DAgger 文件中 `teacher_mask=True` 的纠正样本。

验证 DAgger 后的 student：

```powershell
python evaluate_ppo.py --checkpoint E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_dagger_v1.pt --episodes 1 --max-steps 500 --device cuda
```

---

# 固定帧训练（方案 A）

方案 A 默认通过 mGBA Lua 的 `keysRead` 回调设置按键；`STEP` 立即确认开始，Python 轮询真实模拟器帧号，达到目标帧后发送 `RELEASE`。该流程不依赖 `SendInput`、`time.sleep` 或阻塞式 `runFrame()`。固定帧环境会在每个代码决策中等待指定帧数完成，再读取画面和遥测。`stable-retro` adapter 保留为可选后端，但 Windows 缺少预编译 wheel，需要单独构建。

相关文件：

```text
ReinforceLearning/src/fixed_mgba_env.py
ReinforceLearning/src/retro_env.py
ReinforceLearning/src/retro_test.py
Reference/MarioKartSuperCircuit-GbAdvance/
```

参考集成目录现在包含：

```text
data.json
scenario.json
script_race.lua
metadata.json
rom.sha
rom.gba
peach_circuit_M.state
mario_circuit_M.state
```

验证固定帧环境：

```powershell
python retro_test.py --steps 3 --action 0
```

`retro_test.py` 只验证可选的 Stable-Retro 后端；mGBA fixed-frame 后端使用 `train_ppo.py --backend fixedmgba`。

mGBA fixed-frame 验证：

```powershell
python fixed_mgba_test.py --steps 5 --action 0
```

该测试需要重新加载包含 `STEP` 命令的最新 `state_reader.lua`。加载后必须关闭 Scripting 窗口并回到赛道，让游戏计时器继续变化；否则 mGBA 不会产生后续 `frame` 回调。

2026-11-27 已验证：5 步动作、64 步 PPO 更新和 10 步 PPO 评估均通过 fixed-frame 后端。

用固定帧 mGBA backend 训练 PPO：

```powershell
python train_ppo.py --backend fixedmgba --timesteps 1000 --save-dir E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_fixedmgba --device cuda
```

`fixedmgba` 仍需要 mGBA，但 Lua 脚本必须使用包含 `STEP` 命令的新版本 `state_reader.lua`；Python 不再发送键盘输入。

评估 Retro PPO：

```powershell
python evaluate_ppo.py --backend fixedmgba --checkpoint E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_fixedmgba\ppo_latest.pt --episodes 1 --max-steps 500 --device cuda
```

BC 初始化仍然使用 `demonstration.py` 生成的 checkpoint，然后加：

```text
--backend fixedmgba --bc-init .../bc_initial_v3.pt
```

目前旧 mGBA backend 仍保留，用 `--backend mgba` 可做对照，但方案 A 的默认训练/评估入口是 `fixedmgba`。
