# Full Self Drifting｜项目报告写作与证据交接

核查日期为 2026-12-14。读者为负责撰写 EPFL CS-433 Project 2 英文报告、复核结果和整理公开仓库的同学与 Agent。本文保留实验细节，供写作时取舍。文件名按委托保留为 `ReportInstuct.md`。

## 0. 先读这一页

项目场景是 mGBA 运行的 *Mario Kart: Super Circuit (USA)*，主要赛道为 Peach Circuit。长期目标是给有视觉障碍的玩家提供及时、可理解的方向提示，同时保留玩家的按键控制权。我们用自动驾驶检验感知和控制能否支撑三圈驾驶，再把方向判断做成真人可使用的听觉提示。**自动驾驶成功、正确预测按键、真人听到后做出同向操作、用户实际获益是四个不同的命题。**

建议英文标题为 *Full Self Drifting: Visual Imitation, Road Feedback and Audio Cues for Mario Kart*。如论文侧重机器学习，可用 *When Should a Visual Driving Policy Take Over? Learning Recovery Cues in Mario Kart*。第二个标题要求正文正面解释恢复标签和对照局限。

### 建议围绕三个问题行文

1. **从单帧能学到多少驾驶行为？** 用整段录像划分、类别分布、始终按 A 的基线和 V8 的混淆矩阵回答。CUDA 复算在 1,622 个测试决策中精确匹配 1,162 个，基线匹配 961 个，提高 12.39 个百分点。明确这是对规范化人类按键的模仿。
2. **视觉行为克隆与道路几何如何互补？** 引出规则 PD、分数融合、学习的恢复状态头和带时间限制的控制切换。项目记录了一次三圈完成，加入时限后该局比未加时限的历史局用时短。独立道路 PD 在另一次本机试跑更快。现有实验证明各方案可运行，尚不足以确定哪种在重复扰动下最可靠。
3. **哪些提示能及时传达给玩家？** 高频判断需转成可感知的稀疏提示。比较词语和空间音调的工程行为，报告实际频率、记录到的播报结果与同向按键重叠。真人盲测仍有过转和卡墙，尚无充分的目标用户研究证明可访问性改善。

**可用于英文摘要的结论草稿**

> On two held-out driving recordings, the visual policy matched 71.64% of the normalized button labels, compared with 59.25% for an always-accelerate baseline. Both a road-following controller and a hybrid controller completed three laps in separate runs. The audio prototype delivered directional cues, but its effect on player performance remains unquantified.

“Held-out”限定在按录像划分的拟合过程。多个版本已查看相同测试录像，正文要披露选择偏差。如果缺少重复控制实验，摘要保留第一句与系统可行性，把性能因果结论留待后续验证。

## 1. 写作约束与材料优先级

### 1.1 课程要求

以 [课程说明](project2_description.pdf) 第 1–4、6 页为准。下列是提交检查，不代替课程原文。

- 截止为 **2026 年 12 月 17 日 16:00**，按 EPFL 当地时间安排，在课程系统提交。给报告和系统条目使用有信息量的标题，并在表单填写所有作者姓名和 EPFL 邮箱。核对合作实验室、研究问题与实际数据来源，这些信息需由团队确认。
- LaTeX 排版，PDF 正文最多 **4 页**。参考文献、致谢与附录可另页。附录可能不计分，核心贡献、基线、必要超参数、实验结果与限制必须在正文。
- 单列 **Ethical risks**，英文 200–400 词、一至两段，不计入四页。AI 工具使用情况须在附录明确披露，包括研究中如何使用 LLM。作者逐项核对。不要把实际参与代码、统计和草稿整理的 AI 使用缩写成单纯语法润色。
- 提交可执行且有文档的 Python 代码，链接固定到最终 commit，形如 `https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/<完整提交哈希>`。提供环境、数据获取、预处理、划分、训练、阈值选择、评估、预训练权重及重现说明。外部库、数据、模型与方法须准确引用。大文件说明可访问位置，核实访问权限。
- 评分看重清楚的基础对照、改进幅度、公平测量、方法动机、创新性、可复现性和写作。参考 [上一次课程反馈](Proj1Review.md)，避免按日期或模型编号堆实验，展示真实数据分布、至少一张有解释作用的诊断图、同一评估口径和不确定性。Project 1 的分数与技术结果不属于本项目。

### 1.2 证据如何排序

1. 先看用于该次实验的权重元数据、原始逐步记录和当时的代码。再核对汇总脚本及 JSON。遇到冲突，写明版本、分母和指标口径。单次程序打印的 best 不代表稳健最优。
2. [Progressing.md](../note/Progressing.md) 最末可读章节为 **13.23（2026-12-13）**。早期大量中文出现多轮转码乱码，某些段落还保存着待实现方案。不要直接全文转码、修复原文件或把旧提案当作最终代码。当前交接已据源码、权重和日志复核核心结果。后续新增章节优先检查原始产物。
3. [GitPull.md](../note/GitPull.md) 含新电脑安装、两目录依赖和演示方法。其分支说明在更新，文中旧固定提交仍有价值。仓库早期 README 用 RL 描述愿景，最终原型采用监督学习及控制规则。提交前应统一这两处表述。
4. 组员分支中的实验报告属于**团队记录**。只读到汇总时应标明来源。截图、聊天、汇报稿适合解释设计动机，不能替代逐局数据。文中“复算”指使用已保存的权重或日志重新计算，没有为本交接新增真人或自动驾驶试跑。

### 1.3 路径与代码版本

以下路径以本项目目录 `E:/exchange-epfl/Machine_Learning/Project2` 为根。下文用 S、R、P、A 缩短索引，论文正文中换成方法名。

| 记号 | 本地相对目录 | 查什么 |
|---|---|---|
| S | [SupervisedLearning](../SupervisedLearning/) | 录制、V8、前瞻模型、恢复头、驾驶器、实验日志、数据 |
| R | [ReinforceLearning](../ReinforceLearning/) | `src/config.py`、`observation.py`、模拟器协议与 RL 探索 |
| P | [external/prediction-road-pd/Project2/prediction](../external/prediction-road-pd/Project2/prediction/) | `src/road_edges.py`、`road_follow.py`、`examples/`、`docs/control/` |
| A | [external/audio-output-test](../external/audio-output-test/) | 根目录 `in_game_audio_demo.py`、`audio_output.py`，实机数据在 `logs/in_game_audio/` |
| Report | [本目录](./) | 课程说明、旧评语、本文。不要把上次项目 PDF 当本次结果 |

GitHub 仓库为 [epfl-thl2/MLproject2026-FSD-Full-Self-Drifting](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting)。下列为本次核对的已发布快照，提交时换成实际发布版本。

| 用途 | 分支与提交 | 注意 |
|---|---|---|
| 自动控制和完整音频入口 | [main · 7c66c59](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/7c66c5965678547d96d3202a920ccf6124ec1619) | 对比 `cdcbe93` 只增加了 GitPull 文档。仓库内 S、R 路径前有 `Project2/`，音频入口在仓库根 |
| 道路 PD | [prediction · bab1c9d](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b/Project2/prediction) | 主目录依赖其 Python 包与两份 JSON。无需下载全部视频 |
| 英文语音 | [audio-speech · 621d5b8](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/621d5b810a2bc2c2a5aac42dddea118af1545230) | A 当前工作树在本分支。要核查完整入口可用 `git -C external/audio-output-test show main:in_game_audio_demo.py` |
| 立体声音调 | [audio-tones · ab4bddc](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/ab4bddcf1678555be0e321384c2cabe85012ce3e) | 当前独立入口和旧日志创建时的入口须区分。以每次 summary 中设备和模式为准 |
| 纠偏微调 | [post-train · a8a6b9a](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/a8a6b9a1a1b2cffd83550d3870b7801361daf1c9/Project2/SupervisedLearning/stage4) | 查 `FINAL_REPORT.md` 和 `COMPARABILITY_AUDIT.md`，不要沿用更正前的比较 |

**本地工作树比 main 更完整。** 训练示教 NPZ、统一起点、大型日志、部分前瞻脚本和模型未随 main 一并发布。公开复现前需冻结一份提交并记录外部依赖。组内演示能运行和课程评审能复现训练是两项不同验收。

## 2. 数据从哪里来，模型实际能看见什么

### 2.1 一次决策

- 原生游戏画面宽 240、高 160。S 的 `src/recorder.py` 先取得玩家刚看到的画面，再读驾驶键和状态，以相应 mask 请求连续 4 个游戏帧，记录前后遥测。矛盾按键样本可跳过。S 的 `src/dataset.py::load_run` 限制为驾驶位。有 `teacher_mask` 的纠正录像只保留教师标记的样本。迁移到不同采集脚本时需验证这个顺序。
- NPZ 中 `frames` 是灰度 uint8，`masks` 是按键位集合，`frame_numbers`、`frame_ends` 是模拟器帧号，`timestamps` 为录制墙钟相对时间。速度、圈号、检查点、逆行、地面与比赛状态可作诊断。重点区分 `speed` 和 `speed_after`，其中 `speeds` 是录制器保存的**动作后速度**。状态头以此生成监督标签。
- 游戏标称 59.7275 FPS。请求 4 帧约 67 ms，理想频率 14.93 Hz。录制、桥接、截图、推理和等待会产生额外跨度。训练 8 段的 6,591 个相邻决策间隔中，4,787 个差 6 帧，1,775 个差 7 帧，26 个差 8 帧，3 个差 9 帧。**样本下标差不能代替游戏帧差**。状态头的“前一帧”实际是上一决策观测。
- R 的 `src/observation.py::rgb_to_gray` 用 16 位中间量计算 `(77R+150G+29B) >> 8`。最终 V8 张量形状为 `[B,1,160,240]`，float32 除以 255。输入无时钟、小地图专用分支、动作历史或遥测向量。完整屏幕中的 HUD 和小地图像素仍可被模型利用。未做遮挡消融就不能声称网络依赖哪一块图像。
- 对于真人声音入口，RGB 和灰度来自同一次截图。自动融合脚本先 `capture_rgb()` 再 `reader.read()`，两个视觉分支共享同一张图，截图和遥测的严格同帧性仍须核查。不要把锁步分支的保证移到所有入口。

### 2.2 标签与可复现的数据探索

V8 的类别索引按 `class_masks` 排序。操作 `A` 意味着释放左右键并保留油门，车身可能因惯性继续旋转。

| 类别索引 | mask | 游戏按键 | 记号 | 分数符号 |
|---:|---:|---|---|---|
| 0 | 1 | A | 直行/加速 | 中性 |
| 1 | 17 | A + Right | 右 | 正 |
| 2 | 33 | A + Left | 左 | 负 |

V8 末轮设置了 `require_accelerate=True` 与 `drop_release=True`。实际代码以前一个选项优先，对不含 B、Down、L 保护位的掩码补上 A。原来的 Release 变为 A，样本得以保留。不要对测试集擅自删除 A+R 等罕见组合。模型三个输出无法表示这些动作。RL 编号和这里的 mask 不通用。

下表根据本地 S 的 `demonstrations/run_*.npz` 与 `log/train_20261129_215622.json` 核对。共 12 段常规示教、9,883 个样本。录像数量不能当作参与者人数。

| V8 最后阶段 | 录像 | 总数 | 原始松键数 | 规范化 A | 右 | 左 | 超出三类 |
|---|---|---:|---:|---:|---:|---:|---:|
| 训练 | run_01–08 | 6,599 | 170 | 3,934 | 953 | 1,712 | 0 |
| 验证 | run_09–10 | 1,662 | 28 | 1,024 | 223 | 415 | 0 |
| 测试 | run_11–12 | 1,622 | 18 | 961 | 227 | 431 | 3 |

训练集中 A 约占 59.6%，左转约为右转的 1.80 倍。建议画各集合的归一化堆叠条形图，另列原始计数。类别偏斜解释了为何总准确率需要与各类召回一起呈现。相邻图像高度相关，按整段录像划分减少相邻帧泄漏。同一赛道、相似起点和相同视觉风格的相关性仍然存在。不能把这些样本描述成独立赛道或跨玩家泛化实验。

### 2.3 一处值得写进论文的输入消融

旧音频入口将 `resize_nearest` 的参数误传成宽 160、高 240，张量被重采样为高 240、宽 160。自适应池化允许错误输入进入分类层，程序并未报错。正确流程在共享 RGB 后直接灰度化，并在入口检查形状。

[S/audio_eval/p0_size_regression.json](../SupervisedLearning/audio_eval/p0_size_regression.json) 对同一 V8 和 run_09/10 的 1,662 帧回放。671 帧改变了动作。只保留原始真人按键本来就在三类中的 1,634 帧，存档 JSON 的精确匹配从 882/1,634 = 53.98% 增至 1,170/1,634 = 71.60%，增加 **17.63 个百分点**（按原数计算）。早期另一轮回放记作 883，论文统一采用该 JSON 的分子。与后文 1,662 帧、重编码松键后的验证准确率 72.02% 不能混用。此结果可说明输入几何的重要性，不能直接推算真人完赛变化。

## 3. 监督学习主模型 V8

### 3.1 结构、参数量与学习目标

源码为 S 的 [model.py](../SupervisedLearning/src/model.py)、[trainer.py](../SupervisedLearning/src/trainer.py)。权重为 `checkpoints/bc_model_v8.pt`，SHA-256 为 `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d`。**三层卷积、两层全连接，共五个带权重的线性变换，1,646,755 个参数**。每个卷积后为 ReLU，无 padding。卷积通道数和全连接单元数分开讲。

| 层 | 设置 | 输出形状，不计 batch | 参数数 |
|---|---|---|---:|
| Conv1 | 1→32，8×8，stride 4 | 32×39×59 | 2,080 |
| Conv2 | 32→64，4×4，stride 2 | 64×18×28 | 32,832 |
| Conv3 | 64→64，3×3，stride 1 | 64×16×26 | 36,928 |
| AdaptiveAvgPool2d + Flatten | 6×8 | 3,072 | 0 |
| FC1 | 3,072→512，ReLU，Dropout 0.05 | 512 | 1,573,376 |
| FC2 | 512→3 | 3 logits | 1,539 |

令 $x_t$ 为当前灰度图，$z_t=f_\theta(x_t)$，$p_t=\operatorname{softmax}(z_t)$。行为克隆以人类示教的当前按键 $a_t$ 为标签。训练用加权交叉熵，输入为 logits。对一个 minibatch，PyTorch 默认加权均值为

$$
L_{BC}=-\frac{\sum_i w_{a_i}\log p_\theta(a_i\mid x_i)}{\sum_i w_{a_i}},
\qquad w_c=\frac{1/n_c}{\operatorname{mean}_{j}(1/n_j)}.
$$

$n_c$ 只由训练标签得到。类别权重使少数转向样本在损失中更有影响。它也会改变 softmax 分数的概率解释。未校准前最好称为模型分数。图像条件分布随画面而变，共享参数仍可能让一次训练影响其他相似画面。V8 为反应式策略，同一张图可能对应不同速度和角速度，这会产生观测歧义。

### 3.2 训练谱系

从本地各 `.pt` 的 `training`、`split` 与 `metrics.best` 读取。V8 表示版本号。它与 YOLOv8 无关。下面只列通往该权重的直接链路。

| 权重 | 初始化来源 | 常规训练以外的录像 | 配置轮数 / 选中轮数 | 初始学习率 |
|---|---|---|---|---:|
| `bc_model.pt` | 随机 | 无，含松键输出 | 30 / 29 | 0.001 |
| `bc_model_v4.pt` | 初版 | recovery_01–03 | 20 / 12 | 0.0001 |
| `bc_model_v5.pt` | V4 | recovery_01–05 | 10 / 9 | 0.0001 |
| `bc_model_v6.pt` | V5 | recovery_01–07 | 10 / 8 | 0.0001 |
| `bc_model_v8.pt` | V6 | 末轮只用普通训练段 | 5 / 5 | 0.0001 |

V4–V6 的 `correction_repeat=2`。类别表改变时 `load_weights_for_finetune` 按 mask 对齐分类层行。V8 阶段全网可训练，Adam、batch 64、weight decay 0.0001、seed 2026、CUDA、训练样本打乱，验证按宏平均召回选权重。临近版本如 V7 不构成直接父模型。末轮不再输入恢复录像，参数仍继承早期恢复数据。公开 main 只给末轮 V8 时，应附父权重或完整训练链与数据，否则只能复现推理。

### 3.3 证据表与混淆矩阵

[训练日志](../SupervisedLearning/log/train_20261129_215622.json) 给出 V8 最佳轮训练准确率 78.39%、验证准确率 72.02%、验证宏召回 74.11%。训练损失使用类别权重，评价代码对可识别类别计算未加权 CE。直接比较二者数值差需注明口径。

| 测试条件 | 全标签精确匹配 | 三类宏召回 | 解释 |
|---|---:|---:|---|
| Always A | 961/1,622 = 59.25% | 33.33% | 两个转向召回为 0 |
| V8 原始 argmax | 1,162/1,622 = 71.64% | 74.85% | 尚未应用转向时限或 PD |

同一权重、测试段按顺序拼接、batch 64 的 CUDA 复算。行是真人规范化标签，列是模型预测。最后一行合并三个无法输出的 mask 161、257、289。

| 真实标签 | A | 右 | 左 | 召回 |
|---|---:|---:|---:|---:|
| A | 634 | 145 | 182 | 65.97% |
| 右 | 48 | 173 | 6 | 76.21% |
| 左 | 72 | 4 | 355 | 82.37% |
| 表外 | 1 | 0 | 2 | 不计入三类宏召回 |

总准确率包含表外三条，三类宏召回对 961、227、431 个样本分别求召回再等权平均。模型主要把 327 个 A 误报为转向，左右直接互换共 10 个。它提示需要减少不必要转向，不能据此断定误报一定导致撞墙。CPU 同一复算得到 1,163 个匹配，差异集中于一个左转样本，A 与左转的 logits 接近并跨设备交换排名。建议保留原 CUDA 表和设备说明。训练日志里多个版本都有 test 结果，禁止宣称测试集全程只打开过一次。

## 4. 道路控制器和自动驾驶闭环

### 4.1 模块边界

```text
mGBA 当前 RGB ──┬─ 灰度 → V8 特征 h_t → 三类分数 → 当前动作和 s_t
               ├─ RGB 路边提取 → 中心线偏差 → PD → u_t、新鲜度、置信度
               └─ h_t 与上次 h 拼接 → 状态头 → 状态机（正常或恢复）
自动模式    正常时融合或降级，恢复时选 V8 → 连续转向时限 → 写键 → 新画面
真人模式    方向规则与可选按键抑制 → 声音调度 → 玩家自行按键 → 新画面
```

图中状态头复用上路的卷积特征。V8 的网络输入始终是单帧。系统级别有时间记忆，来自相邻特征、PD 滤波、状态机与按键时限。预测一秒后的模型属于另一条实验线，最终入口不依赖未来画面。

### 4.2 RGB 道路感知与 PD

查 P 的 `src/road_edges.py::control_observation`、`src/road_follow.py::RoadFollower`、`examples/road_follow_widths.json` 和 `examples/road_race_controller.json`。这是一个训练外的几何控制基线，其中半路宽先验来自已有录像统计。与基于动作概率差的早期 PD 设想分开。

- 通过 RGB 绿色差异和区域连通性提取草地与路面，排除 HUD、车身和小连通块等干扰。扫描行从 y=84 到 144，间隔 4 像素。双侧边界可见时取均值为中心、半差为半宽，置信值 1。单侧可见时结合对应行半宽先验推断中心，置信值 0.55。它们是设计分值，未做概率校准。
- 至少有一条 y≤104 的有效前方观测才视为 fresh。选择最接近 y=104 的行估计近处偏差，目标行优先靠近 y=88。以屏幕横坐标 120 为车中心，$e_{lat}=(120-c_{near})/w_{near}$，$o=(c_{target}-120)/w_{target}$。这里 $c$ 是道路中心，$w$ 是半宽。航向代理量由远近中心的图像斜率计算，不等同游戏真实航向。
- 各项先平滑，新观测权重 0.6。记平滑后的误差为 $e_t=-0.15e_{lat}+2o+0e_{head}$，默认三圈配置的连续转向量为

$$
u_t=\operatorname{clip}\left(e_t+k_d^{eff}(e_t-e_{t-1}),-1,1\right).
$$

- P 的基础类默认 $k_d=10$，本项目三圈 JSON 覆盖为 **6**。S 的融合入口对有效帧差 $\Delta f$ 使用 $k_d^{eff}=6\cdot4/\Delta f$。若帧号不增加或间隔大于 8，清理滤波与差分历史。切换前瞻行、道路重新出现等情况也要重设导数，防止测量位置改变造成的假突变。
- 出路恢复可基于可见边界，也可由地形遥测 `terrainType==4` 触发，转向强度为 0.85。原 PD 可在丢失新感知时短暂沿用旧值，三圈配置上限 40 次决策。纯 PD 输出通过滞回、累积脉冲和连续转向上限转换为按键。进入/退出死区为 0.08/0.03，反向阈值 0.12，脉冲阈值 1，最多 5 次连续同向脉冲。间歇的 A 可能仍属于一个持续转向需求。
- **范围限制**　颜色和车身位置规则针对 Peach Circuit，低对比、遮挡、不同路面、镜头偏移都可能破坏几何估计。当前 GP 路线没有使用完整的小地图定位、调速 PID 或 3D 世界坐标。

### 4.3 自动驾驶的决策顺序

以 S 的 [v8_road_pd_drive.py](../SupervisedLearning/v8_road_pd_drive.py) 实际 `mode=fusion` 和 `v8_state_recover_2575_cap` 日志为准。

1. 从同一张图取得 V8 的当前类别和方向差 $s_t=p_t(17)-p_t(33)$。PD 方向约定与之相同，正右负左。检查 `fresh` 和置信度 ≥0.50。输入 PD 的地形遥测在该局开启，故自动系统不能宣称仅使用视觉。
2. 若状态机已进入恢复，优先使用 V8 三类 argmax，记录 `state_recover_v8`。此时仍有转向限制。独立开关 `wrongway_v8` 和 `fusion_recovery` 在此局均关闭。关闭后者不影响 PD 内部的地形逻辑。
3. 否则有效道路观测下计算 $c_t=0.25s_t+0.75u_t$，大于 0.15 选右，小于 −0.15 选左，其他为 A。权重与阈值是经验参数，二者量纲、校准和决策意义不同。缺少可靠道路观测则回退 V8 argmax，记为 `v8_fallback`。它与主动检测到的恢复是两个分支。
4. S 的 `src/steering.py::SteeringLimiter` 对连续同向按键进行保护。0.3 秒换算为约 18 游戏帧，到达界限的下一次决策强制 A 并重置。按决策边界检查，不保证每次严格在第 18 帧中断。最后由 `step_keys` 请求 4 帧。统计时区分 `source`、`executed_mask` 和 `steer_override`。
5. `mode=pd` 用 PD 的脉冲按键，允许 `held`，感知失效可回退到 V8。后文 PD 基线记录的 836 次来源恰好全是 pd。它与纯分支的锁步驾驶仍有桥接、计时和限制器差异。`mode=v8` 直接用 argmax。不要误把只在 fusion 分支执行的权重套给其他模式。

## 5. 学习何时切换到恢复策略

### 5.1 为什么单独设计恢复状态头

离路、卡墙或者低速重新起步时，正常行驶所依赖的道路边界可能消失。我们测试一个小型二分类器，判断何时暂时把控制交给曾接触恢复示教的 V8。该设计假定 V8 在这类状态有补救价值，**标签只刻画低速关联，不能直接证明此时 V8 的动作优于 PD**。要验证这个假设，需要同一异常存档下的分支回放。

查 S 的 `state_train.py`、`src/state_head.py`、`src/state_machine.py`、`log/state_head_v2.json`，以及 `checkpoints/state_head_v2.pt`（SHA-256 `07c80d8564591e9af808bb996f11b666a092eb2aa29f00e11238be8be0fe05c1`）。V2 权重仍使用序列化格式名 `state_head_v1`，按文件哈希和 `label_definition` 判断版本。

- V1 曾按文件来源对整段录像标 0/1，容易学习录像来源。V2 按各决策后的 `speeds <= 250` 生成核心正例，普通录像要求 `timestamps >= 1.0`。在每段内部对核心正例向前后各扩 **4 个决策样本**，裁到段边界。开局前一秒只限制核心点，扩张仍可覆盖其邻域。阈值是原始游戏速度单位。窗口用到未来低速点生成标签，在线输入没有使用未来图像或未来速度。该模块的准确名称是低速相关恢复状态估计。
- 冻结 V8 的 `features`，提取池化后的 3,072 维向量。输入为 $[h_t,h_{t-1}]$，首步用当前特征复制上一项。训练时特征经 float16 缓存再转回 float32。分类头为 LayerNorm(6144) → Linear(6144,256) → ReLU → Dropout(0.2) → Linear(256,128) → ReLU → Dropout(0.2) → Linear(128,2)。**三个全连接层，两个隐藏层，含 LayerNorm 共 1,618,562 个可训练参数**。共享 V8 后合计 3,265,317 个不同参数。部署不再为状态头复制一套 CNN。
- 普通录像同 V8 划分，另把 recovery_01–05、06、07 依次给训练、验证和测试。训练 6,992，其中阳性 359、阴性 6,633。验证 1,726，其中阳性 91。测试 1,693，其中阳性 79。正例权重 $\min(50,N_-/N_+)=18.4763$。加权交叉熵、AdamW、学习率 0.001、weight decay 0.0001、batch 256、seed 2026。代码默认上限 120 轮、patience 25，保存权重记录最佳 epoch 55，选择依据为验证 AP。不要把 55 解释为程序总训练轮数。
- 验证分数从 0.05 到 0.95 按 0.01 扫描最大 F1，得到 **0.42**。线上使用更保守的时序进入阈值 **0.80**，这两个值服务于不同问题。AP 是 average precision，宏 F1、准确率和 AUROC 不能互换。

### 5.2 检测结果与跨阶段数据重叠

| 集合，单样本阈值 0.42 | AUROC | AP | Precision | Recall | F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---|
| V2 验证 | 0.7548 | 0.2532 | 0.2435 | 0.3077 | 0.2718 | 1548 / 87 / 63 / 28 |
| V2 原测试 | 0.7427 | 0.3625 | 0.3333 | 0.4304 | 0.3757 | 1546 / 68 / 45 / 34 |
| 仅 run_11、12，CPU 复算 | 0.7690 | 0.2968 | 0.2632 | 0.4651 | 0.3361 | 1523 / 56 / 23 / 20 |

**必须披露的限制**　状态头训练文件独立，但 V8 来自 V6。V6 已使用 recovery_06 和 recovery_07 做动作训练，因此恢复头验证与测试都存在上游表征接触同录像的情形。最后一行单独汇报普通测试段的敏感性分析，没有纳入恢复录像。它不能消除反复看测试结果的选择偏差，也无法替代独立的异常状态测试。run_11 检出 20/33，run_12 检出 0/10，显示段间异质性。V1 整段来源分类的 F1 与 V2 的逐样本 F1 任务定义不同，不能据此断言性能倒退。

若有时间，最高价值补测是固定未参与任何阶段训练的新恢复录像或重新划分后重训上游。其次可用常规段分别报告，避免仅给合并数字。论文不能把 34/79 的低速代理检出称为车辆成功回正 34 次。

### 5.3 时序状态机

初始 NORMAL。宽限期后，连续 3 次 $p_{recover}\ge 0.80$ 进入 RECOVER。至少保持 0.5 s，且低于 0.05 持续 0.5 s 才自然退出。持续时间达到 1.0 s 优先超时退出，冷却 0.5 s。计数针对决策，秒数来自单调墙钟。自动入口的 2 s 启动宽限从自身 `start` 算，包含等待 Enter 的时间。语音入口从桥接和可选存档加载完成后起算。暂停与启动等待可能使两者差异变大。

`state_exits` 同时包含自然退出和超时退出。97.00 秒那一局进入 7 次、退出计数 7，其中 **6 次 timeout、1 次 exit**，有 69 个恢复决策。不能写成“成功恢复 7 次”。恢复成功需要单独预注册条件，例如限时内返回有效路面并继续通过下一个正确检查点。

## 6. 自动驾驶实机证据和计时核查

### 6.1 三套时间与终止标准

- **程序秒数**　S 的 `src/driver.py` 和 `v8_road_pd_drive.py` 用 `time.monotonic()-start` 写入 `summary.seconds`，起点在等待 Enter 和读档之前。它可以包含操作等待，受设备、进程和模拟器速度影响。原笔记中的 97.00 s 应标为程序墙钟记录。
- **决策采样的跨线估计**　从每局 `decisions.jsonl` 找到首次 `lap==0` 和首次 `lap==3` 的 `frame_end`，差值除以 59.7275。去掉等待与部分起步段。跨线发生在两次决策之间，仍有采样误差。它与逐视频帧锁步统计接近但定义不完全相同。
- **游戏内计时与名次**　另有遥测 `time` 原值、`place` 零基名次。赛中最后一次采样和赛后成绩屏不一定相同。除非核对单位、起计点和结算截图，保留原值，勿直接宣称正式成绩。
- `src/driver.py::_finished` 接受合法的 lap=3，或合法圈数且 `race_state` 在配置的结束状态中。赛前 lap=2005 是哨兵值。此口径与早期 RL 训练的 `reason=finish`、PD 分支按顺序核验圈和检查点的 `complete_race` 有差异。不要将任一 `max_cp=28` 当作独立三圈证明。

### 6.2 本机有完整摘要的代表性记录

每行是一局，目录均在 S 的 `log/`，用同名 `summary.json` 和 `decisions.jsonl` 互查。表中“地形 4”按整份 decision 记录统计 `terrainType==4`，包含起步样本。它是决策采样计数，**不能称为逐帧草地率**。全部成功行的最后采样 lap 为 3。

| 本机目录 | 程序秒 | 跨线估计秒 | 地形 4 / 决策数 | 末次 place 原值 |
|---|---:|---:|---:|---:|
| drive_20261129_215730，V8 | 100.56 | 96.74 | 278/926 | 6 |
| drive_20261129_215925，V8 | 97.39 | 93.52 | 189/896 | 5 |
| drive_20261204_122356，V8 | 137.03 | 131.60 | 473/1096 | 7 |
| v8_road_pd_pd_terrain，道路 PD | 92.80 | **86.69** | 54/836 | 3 |
| v8_road_pd_fusion_2575，固定权重 | 103.02 | 98.11 | 146/944 | 7 |
| v8_state_recover_2575，加恢复头 | 100.86 | 96.40 | 134/927 | 6 |
| v8_state_recover_2575_t90，进入阈值 0.90 | 166.00 | 162.20 | 566/1548 | 7 |
| v8_state_recover_2575_cap，有限时切换 | **97.00** | **92.79** | 104/895 | 6 |

另有 `drive_20261203_115321` 的 V8 摘要显示未完成，最高 lap=1。`v8_road_pd_fusion_6040_recovery` 未完成，最高 lap=2。早期还存在只有逐步日志、缺少正常结束汇总的试跑。终止原因不明时标“未完整记录”，不要把手停、崩溃、实验超时和驾驶失败强行合并。不能用这张选例表推算成功率。

**如何解释这些结果**

- 13.23 中“当前最优”适合理解为团队选用的带恢复头配置。若目标是本机记录里最快的完赛，PD 那局更快。融合的研究价值在于结合学习与几何、探索失效后的策略切换。历史试跑没有证实融合必然优于 PD，也没有证实融合在遇到扰动时更可靠。
- 对 `_cap`，三圈跨线采样差为 26,289−20,747=5,542 帧，末次 `time=9536`。895 次决策中来源为融合 807、状态恢复 V8 69、PD 不可用回退 V8 19，求和为 895。其中 144 次触发转向限制，来源与最终动作不是同一个字段。末次 place=6 对应当时第 7 位。
- `_t90` 日志有 586 个恢复决策，`_cap` 只有 69 个。两局的状态访问、进入阈值与退出规则都可能不同。不能用此差异推导提高进入阈值反而更容易进入恢复，也不能把差异全部分配给 cap。
- P 的 [road_autopilot.md](../external/prediction-road-pd/Project2/prediction/docs/control/road_autopilot.md) 报告 `road_race_live03` 在 GP 50cc 三圈跨线 78.9251 s、69/4,714 草地帧、第一名。团队成员前两次尝试在第二圈丢失道路，随后改过参数。P 的 [speed_control.md](../external/prediction-road-pd/Project2/prediction/docs/control/speed_control.md) 报告 Time Trial 下速度协调方案三圈约 120.26 s、0/7,183 草地帧。二者有模式、起点、对手和控制约束差异。项目负责人确认已在本机复测 GP PD，不能把分支原成绩直接填作本机成绩。

## 7. 真人语音与立体声提示

### 7.1 实际运行逻辑

入口在 A 的 `in_game_audio_demo.py`，另查 `audio_output.py`、S 的 `p2_checks.py` 和 `p2_audio_stats.py`。该入口使用只读比赛控制桥，可按选项在启动时加载一次存档。驾驶过程中不代替玩家写键。游戏画面随玩家操作变化，下一次模型重新观察，形成真人闭环。**玩家在环**和**读取按键以抑制提示**是两个概念。`player_feedback=off` 的实验仍由真人驾驶，记录按键用于评价。

- 目标刷新 15 Hz，抓取 RGB 与状态，检查有效性。声音工作与视觉更新分开。不要把 1 Hz 的起播限制当作推理频率。当前分支应检查 `capture_rgb_same_frame` 的实际 Lua 协议。日志中零 mismatch 表示实现检查未触发，不是独立仪器对端到端零延迟的证明。
- `advisor=hybrid` 走 `hybrid_direction`。V8 前两名概率差小于 0.15 时记不确定。PD 以 `update(rgb,{})` 处理，不传地形标志。要求 fresh、有效模式、置信度 ≥0.50 并满足 `pd_streak>=2` 的帧间隔条件。$u>0.20$ 为右，$u<-0.20$ 为左，中间为直行，强转阈值为绝对值 ≥0.50。
- 两路明确反向时标冲突，常规情况下放弃本次提示。V8 确信直行时选择直行。PD 直行且 V8 明确转向时保留 V8 转向。V8 不确定时，强 PD 若与 V8 最高候选方向一致可补充提示，最高候选为直行时保留不确定。状态头激活后由 V8 当前最高类别覆盖上述结果。**这里没有使用自动入口的 0.25/0.75 数值融合。**
- `player_feedback=on` 时，方向信息缺失、已按建议方向等情况会抑制提示。实际 `p2_c_state_all_60s` 为 off。实验名中的 C 不足以证明启用了反馈。V8 单独播报分支也有自己的方向过滤逻辑，比较前要检查 `speech_mask`。
- P2 调度器检查无候选、同方向重复、播放器忙和冷却等情况，避免高频排队与重叠。英文缓存 WAV 使用 Left、Right、Accelerate。基线为 `speech-actions all`、最小起播间隔 1.0 s、同词允许重复等待 0.8 s、rate 300、Microsoft Zira Desktop。重复许可仍受最小间隔和播放器占用限制。记录到的完成状态指软件播放结果，无法保证玩家听清。
- 立体声短音每条 0.18 s，左声道 660 Hz、右声道 880 Hz。若启用加速，双耳 440 Hz。`p2_c_state_tones_60s` 使用 `turns`，直道静音，最小间隔和重复等待均为 0.33 s。约 3 Hz 是可用上限。该局实际约 1.79 条/秒。当前使用 Windows 音频接口，耳机左右与用户听觉差异都会影响结果。未见将用户提供语音进行音色克隆接入本次试验的证据。

### 7.2 真人日志可以回答什么

以下目录均在 A 的 `logs/in_game_audio/`。名字中的 60s 是名称，实际时长按首末决策墙钟差计算。取 `speech_events.jsonl` 中 spoken 且有 `speech_start_wall_time` 的左右提示，检查起播记录后 1 秒内是否至少一次采到同向按键。分母排除 Accelerate。

| 日志目录 | 实测秒数 | 决策 | 记录的播报 | 左 / 右 / 加速 | 同向事件 / 方向播报 |
|---|---:|---:|---:|---|---:|
| p2_c_state_all_60s | 126.58 | 1,622 | 121 | 51 / 25 / 45 | 68/76 |
| p2_c_state_blind_60s | 165.35 | 2,118 | 159 | 86 / 30 / 43 | 97/116 |
| p2_c_state_speech2_60s | 58.26 | 747 | 57 | 23 / 13 / 21 | 32/36 |
| p2_c_state_tones_60s | 102.61 | 1,315 | 184 | 150 / 34 / 0 | 160/184 |

- 第一行的 `p2_stats.json` 给出实际 12.814 Hz、121 次 completed、请求间隔中位 1.012 s、最小 1.004 s。记录有 265/1,622 个恢复决策。按调度原因拆分为 121 spoken、787 duplicate、371 busy、143 cooldown、200 no_candidate。其余行按同一脚本定义由原始事件复算。最后两行分别有 1、2 个起播事件离记录结尾不足 1 秒，应在更严格评估中标记截尾。
- 68/76 = 89.47% 是 **one-second directional overlap**。按播报前最后一次采样核对，已有 24 个方向提示与当时按键一致。排除这些后，余下 52 个里有 44 个在窗口内出现同向操作，约 84.62%。这一补充结果仍不能排除玩家本来就准备转向、连续提示共享窗口、看画面或按键采样误差。不要称 89.5% 为方向正确率、因果服从率、听懂率或完赛率。
- 音调与语音局的词表、频率、时长、左右比例、驾驶轨迹和可见条件不统一。音调局 150 次向左、34 次向右，重复同向提示和重叠窗口尤其值得检查。目录名 blind 不证明参与者具有视觉障碍，也不能据此确定遮挡流程。需要当事人说明与实验记录。13.23 提到盲测卡墙、过转，作为定性观察保留。
- 旧 `priority_60s` 的 3/102 在 S 的 `audio_eval/20261212_priority_60s/actual_policy_eval.json` 中查 `actual_run`。它按玩家按键事件和固定 1.7 s 假定短语时长估算提前播完，且使用旧预处理。它与这里的 68/76 衡量不同方向的时间关系，禁止计算“由 2.9% 提升到 89.5%”。
- 可写的结论是系统能持续记录视觉判断、播放与玩家输入，具备做配对评估的技术条件。尚未完成能识别辅助收益的平衡 A/B/C 实验。无法从现有音频日志单独得出三圈成绩。

## 8. 探索过的替代方法及能回答的问题

这些实验用于说明为什么保留单帧控制、显式道路反馈与独立音频调度。四页正文优先选能直接回答核心问题的一项，其余放附录或可复核的补充材料。

### 8.1 强化学习从零探索

R 的 `src/train_ppo.py`、`ppo_agent.py`、`train.py`、`agent.py`、`fixed_mgba_env.py`、`reward.py`、`curriculum.py` 和 `config.py` 保存了早期环境与训练。使用过课程检查点目标、全程模式、动作约束、奖励塑形以及逆行和停滞提前结束。检查点和圈数是重要进度依据，单圈进度尺度 29，三圈 87。存在起步、碰撞、草地、速度、时间等奖励项，具体启用情况随版本而变，不能写成全程只有终点奖励。

- PPO 通过当前与旧策略动作概率之比构造裁剪代理目标，配合价值函数、优势估计和熵项。实现参考 R 的 `ppo_agent.py`。当前配置中 $\gamma=0.99$、GAE $\lambda=0.95$、clip 0.2、rollout 128、熵系数 0.03。历史局可能覆盖默认值，引用某局时先读该 JSONL 的 start 行。
- Double DQN 用 online 网络在合法动作中选下一动作，target 网络估值。目标为 $r+\gamma(1-d)Q_{target}(s',\arg\max_a Q_{online}(s',a))$，用经验回放和 Smooth L1 损失更新。此处 $d$ 需与该版本写入 replay 的终止标志一致。早期多动作集合、后期五动作集合、BC 三种按键组合都不同。
- 例证为 `R/log/ppo_train_20261128_173605.jsonl`。文件记录 5,407 个 step、196 个已结束回合和 42 次 update。结束原因分别为逆行 112、无进展 76、达到阶段目标 4、撞墙过多 4。最后 500 条 step 有 469 条加速，排除强制动作和赛前步后仍有 426/453。能支持“该运行末段明显偏好直行”。启动参数 20,000 是预算。文件没有证明已跑满。另一个旧 DQN 日志 `R/log/train_20261126_205432.jsonl` 仍有漂移和倒车动作，不能用这份日志声称 DQN 也同样塌缩。
- 合理解释包括有效进度反馈间隔大，难从长行动序列分配信用，真实时间采样慢，探索易离开可恢复区域。行为克隆对每个决策提供监督，降低初始探索成本。未单独消融奖励稀疏度、网络大小与训练预算，因果解释须用假设语气。代码里转向后首次加速 0.2 秒的宏动作规则属于 RL 路线，不能写进 V8 的 4 帧控制协议。

### 8.2 未来画面生成

原设想从当前画面与给定动作预测约一秒后的画面，再把预测图交给 V8。要区分固定动作的反事实问题 $p(x_{t+k}\mid x_t,a_{t:t+k-1})$ 和仅由当前画面预测示教录像中真实未来的任务。前者需要知道或控制整个窗口按键，后者混合了随后未知的玩家动作。不能拿自然录像的相关性证明一个假设动作的因果后果。

S 内 `predict_collect.py`、`predict_extract.py`、`predict_train.py`、`predict_train_frames.py` 与 `src/predict_dataset.py` 有多套配对和训练实现。下表来自本机 S 的 `log/`。复制当前帧作为基线，MAE 使用 0–255 灰度标度，越小越好。

| 日志文件名 | 任务 | 测试对 | 模型 MAE | 复制 MAE |
|---|---|---:|---:|---:|
| predict_train_20261210_114421.json | 近似 60 帧配对 | 44 | 24.00 | 18.14 |
| predict_train_20261210_115839.json | 近似 60 帧，加边缘项 | 44 | 18.15 | 18.14 |
| predict_train_frames_20261211_164401.json | 图像输入，64±2 帧 | 401 | 16.24 | 20.73 |
| predict_train_frames_20261212_095242.json | 图像输入，8±2 帧 | 406 | 11.88 | 13.10 |

后两次记录为 `conditional=false`，残差预测器，L1 加 0.2 倍梯度损失，Adam、8 轮、batch 16、学习率 0.0002、weight decay 0.00001、base 24、stride 4、seed 2026。不同预测距离和样本集不宜直接排模型高低。L1 对单像素倾向条件中位数，L2 倾向条件均值。图像运动和多种可能轨迹会造成边界、纹理与其他车位置不确定。平均像素误差下降仍可能丢失控制所需局部信息。组员展示的单张位置约束改善样例适合作为可视化线索，不能推出整体准确率。

补测若要判断预测图是否有用，应在同一批未参与调参的片段上比较复制、预测和真实未来帧的道路边缘误差、缺失率、V8 动作一致性和转向召回。对真实未来 V8 的一致性只反映该教师的一致性。最终语音收益仍需闭环评估。

### 8.3 直接预测未来动作

**任务**　给当前单张图，预测人类在未来 k 个模拟器帧后记录的按键。减少了重建背景和 HUD 的开销，但预测结果依赖示教驾驶习惯。它回答示教驾驶者之后可能做什么，不保证现在立即执行这个动作是最优选择。

**配对**　看 S 的 `future_build.py`、`src/future_action.py` 和 `future_action/data/{manifest,k_scan}.json`。在同一录像连续片段中要求帧号精确相差 k，未来 mask 属于 1/17/33。训练集扫描 54–66。三类齐全后优先选有效配对最多者，并列取更接近 60 者，再取较小 k。60 只有 4 对，56 有 3,532 对，63 有 **4,245** 对，故用 $63/59.7275=1.05479$ 秒。这个选择优化样本覆盖，未证明预测性能在 k=63 全局最好。

**训练**　训练/验证/测试分别 4,245、1,096、1,056 对，按原 8/2/2 段划分。训练目标 A、右、左分别 2,504、627、1,114 对。首轮从 V8 初始化，Adam、batch 64、10 轮、每轮 67 次更新、学习率 0.0001、weight decay 0.0001、seed 2026，按验证宏 F1 选模。普通续训与困难续训均为 5 轮、335 更新、学习率 0.00002。困难版每批 16 个困难样本、48 个普通样本，事件重复上限 3。查 `future_action/log/future_train_*.json` 的训练和初始化哈希。

**测试**　同一批未来标签。来源为 [summary.json](../SupervisedLearning/future_action/eval/summary.json)、[per_run.csv](../SupervisedLearning/future_action/eval/per_run.csv)、`events.csv`。

| 预测来源 | Accuracy | Macro F1 | 未来直行被报转向 | 左事件命中 | 右事件命中 |
|---|---:|---:|---:|---:|---:|
| 多数类 A | 0.5833 | 0.2456 | 0% | 0/63 | 0/40 |
| 当前 V8 直接用作未来动作 | 0.4034 | 0.3418 | 52.76% | 12/63 | 7/40 |
| 首轮前瞻 | 0.5436 | **0.4948** | 39.12% | 18/63 | 19/40 |
| 普通续训 | 0.5038 | 0.4849 | 54.71% | 22/63 | 21/40 |
| 困难续训 | 0.4280 | 0.4279 | 74.19% | 30/63 | 26/40 |

未来直行误报率为真实未来 A 中预测左或右的比例，分母 616。宏 F1 为三类各自 F1 的算术平均。事件定义为 A 切换到连续相同转向的按键段。从目标落在该段且当前为 A 的有效配对中选择目标最靠近转向起点者，每个可覆盖事件评分一次。原始 87 左、70 右，分别有 24、30 个无候选。命中是方向分类正确，不等于声音提前播完。困难训练相对首轮多命中 19 个可评分事件，同时多误报 216 个未来 A。多数类准确率高于首轮，但完全没有转向召回。这是很适合放进正文的取舍图。

### 8.4 延迟执行与教师未来动作

- 历史延迟执行 k=63 的实机记录见 `S/log/future_delayed_k63/`。试跑中报告撞墙，缺少有效逐决策文件和最终 summary，70 张抽样截图中 42 张文件名为 predictor，28 张为回退 V8。截图按间隔抽样，不能推算所有决策的占比。不要归因于单一模型。预测未来人类动作、提前播报、延迟自动写键三者有不同闭环动力学。
- `S/closed_loop/data/manifest.json` 另有从 V8 自驾日志生成的教师数据，目标是 $t+63$ 附近的 V8 `predicted_mask`，容差 7 个游戏帧，训练/验证/测试为 784/59/72。S 的 `closed_loop/log/` 中 V8 初始化、scratch、unbalanced 的测试宏 F1 分别约 0.4687、0.4397、0.3810。这是很小的教师行为离线集，不能和上表 1,056 对真人数据混用。目录名 closed_loop 也不代表本次得到闭环完赛结果。

### 8.5 同学的 Stage 4 Combined 后训练

单独讲清三种“后训练”。Combined 微调整个驾驶器。第 5 节冻结驾驶器并训练额外状态头。第 8.3 节继续训练预测未来的分类器。**当前 97.00 s 配置使用原 V8 + state_head_v2，未调用 Combined。**

按 post-train 分支 `stage4/FINAL_REPORT.md`，从 V8 出发，原始示教 592 对、受控恢复 1,225 对、策略纠正 903 对，共 34 个 episode、2,720 对，按父比赛组划分 1,947/458/315。LR 0.0002、6 轮、batch 64、correction repeat 2、CPU、seed 2026，Combined 最佳 epoch 3。对应 `bc_stage4_combined.pt`，哈希前缀 `20fd665a`。

- 同一组 20 个受控正常起点，分支报告两者均 20/20 完赛，用时中位数 V8 235.5 s、Combined 158.1 s，19/20 起点 Combined 较快，均为第八。应注明这是另一套测试工具与起点，不与第 6 节秒数合并。
- 严格采用双方可评分的同一扰动，调参子集 1/3 对 3/3，sealed 子集 0/3 对 3/3。扩展的 12 个候选案例分别 7/11、10/10 可评分恢复，分母不同。禁止引用原始“50% 直接到 100%”宣传式比较。
- 早期本机交接曾记录替代存档下两者均恢复，分别 360 和 161 帧。若原实验归档无法定位，请仅写为复测观察。严谨比较可在扰动结束时保存同一游戏状态，再分支加载给两个模型，统一恢复终点与超时。不要把替代存档描述成精确复现。

## 9. 从这份交接压缩为四页论文

建议报告英文撰写。下面的页数分配是编辑建议，课程只规定总上限。先将第 3、5、6、7 节各选一条可以复核的主要发现，再决定是否容纳第 8 节。

| 正文位置 | 要回答的问题 | 推荐的图表或数字 |
|---|---|---|
| 第 1 页，摘要、动机、任务与数据 | 玩家为什么需要稀疏可执行提示？如何把示教转成训练数据？ | 一张分叉系统图，标出哪些路径有权写键。列出录像划分、动作频率和主数据分布 |
| 第 2 页，方法 | 单帧 BC、道路反馈、弱监督切换如何分工？ | V8 与状态头结构小表、损失、转向融合、阈值与时序。说明遥测用在哪里 |
| 第 3 页，评估与诊断 | 对比简单基线有多少提升？恢复头在哪些地方失效？ | 规范化混淆矩阵，标注每行 n。搭配状态头指标或前瞻误报与命中的取舍图 |
| 第 4 页，闭环与人机结果、局限、结论 | 在游戏里能否完成三圈？方向提示与按键能否对齐？ | 精简的实机表、带时间轴的恢复案例或提示案例。交代重复次数、设备、限制和下一步 |

不要用“我们先做了 PPO，然后做了某版本，再换了下一版”的项目日记充满正文。例子可写成“单帧模仿在直行段误报转向 → 加入独立道路信息 → 异常状态下感知会失效 → 学习触发有限时切换 → 将高频动作变成低带宽提示”。每个箭头旁明确证据。缺少配对实验证明改进时，用“设计目标”和“观察到的运行”分别描述。

### 9.1 图表建议

1. **行为克隆误差图**。对第 3.3 节按真实行归一化，格中保留样本数。横轴 Predicted action，纵轴 Demonstrated action，固定 A、Right、Left 顺序。表外三例单独注明。图注点出转向误报和方向翻转数量差异。
2. **恢复事件图**。从 `v8_state_recover_2575_cap/decisions.jsonl` 取首次进入前后各约 2 秒。横轴统一为相对墙钟或相对模拟器帧时间，纵轴绘 `recover_prob`，标出 0.80、0.05 阈值与 `state_active` 阴影。下方带状图放 `source`、`executed_mask`、`steer_override` 与速度。超时退出单独标。不能仅截取最漂亮的成功段而省掉超时统计。
3. **前瞻选择**。若正文强调预警，横轴为未来直行误报率，纵轴为合并左右事件命中数除以 103。点的标签使用方法名，图注同时标记总事件 157、可评分 103。不要给测试集散点画成可外推的优化曲线。
4. **音频时间轴**。用同一日志中的决策、语音请求、软件起播和真实 player mask，画一个提示前已按对的案例和一个提示后出现同向按键的案例。注明例子只说明指标含义。正文最多选最有信息量的两三张图表，剩余放补充材料。

### 9.2 优先补测与统计设计

以下为**建议**，未完成的实验必须使用将来时或留作 limitations。

- **第一优先，固定起点的自动对照。** 在同一 mGBA 版本、设备、ROM、游戏模式、角色、速度、起点哈希、截断预算与控制周期下，对同一组起点比较 V8、PD、25/75、25/75 加状态机。按条件保留同一时限器和地形信号，另做关闭地形的对照以判断额外遥测贡献。至少保存每次源版本、命令、权重哈希、开始和结束帧、未完赛的原因。展示每个起点配对结果，先报完成 n/N，再报共同完赛子集用时差。不要只比较两组各自最快一局。
- **第二优先，恢复是否有效。** 预先固定异常存档、恢复判据和观察时间。分别记录进入恢复的时延、误触发、限时内回到路面并继续推进的比例、触发超时和失败数。按原始轨迹或存档分组，避免同一轨迹的相邻帧跨集合。若没有独立样本，直接展示每例，不进行显著性宣称。
- **第三优先，真人交叉试验。** 同一玩家在共同条件下跑 A 无提示、B 固定建议源并关闭按键反馈、C 同一建议源开启反馈。用 ABC、BCA、CAB 轮换控制练习效应。比较语音和音调时另固定词表、提示来源、按键反馈、可见度与起点，仅切换输出编码。如同时测试频率必须另列因素。记录可见条件、参与人数、游戏进度、失败、主观负担、误导率和响应时间。独立标注入弯地标，避免用已受提示影响的玩家操作定义道路真值。
- 对真人先取得知情同意，允许随时中止。不要以“blind”文件名推断个人身份。整局、独立起点、原始比赛、参与者是分析单位的候选。相邻帧和相距 0.33 s 的音频事件强相关，不能当成数千个独立受试样本。样本足够时在相应组级做配对区间估计，样本不足时报告逐局数值、范围和分母。未做交叉验证时写清整段留出策略。
- 如果无法补测，保留现有同数据的离线强对照与案例分析，缩小结论。不要为填表虚构 A/B/C、均值、误差棒、真人群体或论文引用。

### 9.3 伦理、AI 与引用

建议选课程伦理情形 1，聚焦错误或过晚方向提示对希望借助声音游玩的玩家的影响。第一段说明受影响群体，迟到或相互冲突的提示可能造成过度依赖、挫败和额外注意负担。立体声还涉及单侧听力差异、设备方向和游戏声音遮蔽。结合游戏范围讨论严重程度与可能性，现有实测不足以估计目标人群发生率。不要将结果外推到现实道路驾驶。

第二段说明如何评估与应对。可引用已知的重复抑制数、按键已同向比例、未覆盖弯道、屏幕遮挡尝试的定性失败。说明当前实现保留人工控制、静音与结束、间隔限制和冲突抑制，也说明剩余风险。后续可验证可选单声道、个性化频率和误导率。截图、键盘事件和路径可能泄露个人信息，发布前脱敏。文档中不要声称已完成用户研究、伦理审批、匿名化或授权，除非有记录。

AI 附录由作者按真实使用情况补齐工具名与职责，包含方案讨论、代码生成或审查、调试、结果抽取、统计核算、写作支持与人工复核。逐条确认哪些实际发生过。文献从行为克隆、模仿学习的分布偏移与 DAgger、PPO、Double DQN、PD 控制、听觉提示与辅助交互中选择正文真正使用的方法。核对原文、作者、年份、DOI 或正式链接。引用 PyTorch、NumPy、scikit-learn、mGBA 和游戏来源等实际依赖。区分引用 DAgger 的思想与完成标准迭代 DAgger 实验。未经核实不要填入合作实验室、组员贡献比例、同意书、硬件型号和受试者人数。

## 10. 给写作 Agent 的复核入口

### 10.1 先查路径和模型

在本地项目根目录执行。Python 3.11、torch 2.2.1、NumPy 1.26.4、Pillow 10.2.0 为已有离线环境参考。训练状态头及下面的额外指标需要 scikit-learn。使用可信项目权重。以下代码块可作为独立 Python 单元执行。第一段在本次核查时分别用 CPU 和 CUDA 对过。

```python
import numpy as np,torch,sys
sys.path.insert(0,'SupervisedLearning')
from src import model, dataset,common
dirs='SupervisedLearning/'
data=[dataset.load_run(dirs+'demonstrations/run_'+rid+'.npz') for rid in ['11','12']]
x=np.concatenate([r.frames for r in data])
m=np.concatenate([r.masks for r in data])
m=np.where(m&(2|128|512),m,m|1)
torch.set_num_threads(3)
ps=[]
for dev in (['cpu','cuda'] if torch.cuda.is_available() else ['cpu']):
 v,k,d=model.load_checkpoint(dirs+'checkpoints/bc_model_v8.pt',dev)
 with torch.inference_mode():
  p=torch.cat([v(b) for b in torch.tensor(x,dtype=torch.float32,device=dev).div(255)[:,None].split(64)]).cpu().numpy()
 ps.append(p);pred=np.array(k)[p.argmax(1)]
 print(dev,(m==pred).sum(),[(int(t),[(pred[m==t]==k1).sum() for k1 in k]) for t in np.unique(m)],'margin',np.min(np.diff(np.sort(p)[:,1:],axis=1)))
if len(ps) == 2:
    sel=ps[0].argmax(1)!=ps[1].argmax(1)
    print('diff',sel.sum(),ps[0][sel][:3],ps[1][sel][:3])
```

这段用于验证设备边界差异。无 CUDA 时自动只跑 CPU。保护位为 B、Down、L。同时有两种设备时检查最后打印的分类分歧。不同硬件或数值后端不保证恰好相差一帧。

### 10.2 独立复算状态头的两个分母

以下为 CPU 直接前向的复核版。训练脚本有 float16 特征缓存，概率排序最后几位可能与直接计算略有差异，原始指标以保存的 JSON 为准。取 `run_11/12` 子集作为敏感性分析，再加入 `recovery_07` 核对原测试。

```python
from pathlib import Path
import sys,json,torch,numpy as np
from sklearn.metrics import confusion_matrix, average_precision_score,roc_auc_score
sys.path.insert(0,'SupervisedLearning')
from src import model,state_head
torch.set_num_threads(3)
v,masks,meta=model.load_checkpoint('SupervisedLearning/checkpoints/bc_model_v8.pt','cpu')
head,_=state_head.load_state_head('SupervisedLearning/checkpoints/state_head_v2.pt')
print(masks)
ps=[];ys=[]
for rid in ['run_11','run_12','recovery_07']:
 d=np.load('SupervisedLearning/demonstrations/'+rid+'.npz'); X=torch.from_numpy(d['frames']).float().div(255)[:,None]
 with torch.inference_mode():
  f=torch.cat([v.features(x) for x in X.split(64)])
  p=np.array(masks)[v.classifier(f).argmax(1).numpy()]
  r=head(torch.cat([f,torch.cat([f[:1],f[:-1]])],dim=1)).softmax(1)[:,1].numpy()
 y=(d['speeds']<=250)
 if rid.startswith('run'):y &= d['timestamps']>=1
 y=(np.convolve(y.astype(int),np.ones(9),mode='same')>0)
 a=d['masks'];a=np.where((a&(2|128|512))==0,a|1,a)
 print(rid,len(p),(p==a).sum(),confusion_matrix(a,p,labels=[1,17,33]).tolist(),y.sum(),confusion_matrix(y,r>=.42).tolist())
 ys.extend(y);ps.extend(r)
 if rid!='run_11':
  print('pooled',roc_auc_score(ys,ps),average_precision_score(ys,ps),confusion_matrix(ys,np.array(ps)>=.42).tolist(),confusion_matrix(ys,np.array(ps)>=.80).tolist())
```

### 10.3 从原始日志重算第 6、7 节

这段代码对应本机存在完整记录的目录。公开仓库缺原始日志时，应先补充脱敏数据、独立统计表或将结论标为仅本机可核查。不要用空数据填零。

```python
from pathlib import Path
import json
from collections import Counter

S = Path("SupervisedLearning")
A = Path("external/audio-output-test/logs/in_game_audio")

def read_rows(path):
    with path.open(encoding="utf-8-sig") as f:
        return [json.loads(s) for s in f if s.strip()]

for name in ["drive_20261129_215730", "drive_20261129_215925",
             "drive_20261204_122356", "v8_road_pd_pd_terrain",
             "v8_road_pd_fusion_2575", "v8_state_recover_2575",
             "v8_state_recover_2575_t90", "v8_state_recover_2575_cap"]:
    folder = S / "log" / name
    rows = read_rows(folder / "decisions.jsonl")
    d = [r for r in rows if r.get("type") == "decision"]
    assert all(x["frame_end"] <= y["frame_end"] for x,y in zip(d,d[1:]))
    a = next(r for r in d if r["lap"] == 0)
    b = next(r for r in d if r["lap"] == 3)
    elapsed = (b["frame_end"] - a["frame_end"]) / 59.7275
    count = sum(r.get("terrainType") == 4 for r in d)
    print(name, round(elapsed,2), count, len(d), b["place"],
          Counter(r.get("state_transition") for r in d))

for tag in ["all","blind","speech2","tones"]:
    folder = A / ("p2_c_state_" + tag + "_60s")
    d = [r for r in read_rows(folder/"events.jsonl") if r.get("type")=="decision"]
    sp = [r for r in read_rows(folder/"speech_events.jsonl") if r.get("spoken")]
    total = hits = already = new = censored = 0
    for r in sp:
        key = {"Left":32, "Right":16}.get(r.get("text"))
        t = r.get("speech_start_wall_time")
        if key is None or t is None:
            continue
        before = [x for x in d if x["wall_time"] < t]
        after = [x for x in d if t <= x["wall_time"] <= t+1]
        assert before
        hit = any((int(x["player_mask"]) & 48) == key for x in after)
        held = (int(before[-1]["player_mask"]) & 48) == key
        total += 1
        hits += int(hit)
        already += int(held)
        new += int(hit and not held)
        censored += int(t+1 > d[-1]["wall_time"])
    print(tag, len(sp), hits, total, already, new, total-already, censored)
```

音频输出依次为记录标记、播报数、重叠数、可评分方向数、已同向数、排除已同向后的重叠数、排除后的分母、窗口被日志结尾截断数。原始口径保留截断窗口，另报截断计数。若改动口径须完整重算各条件。

### 10.4 训练与复现的最少说明

- 基础录制与训练入口为 S 的 `record.py`、`train.py` 和 `drive.py`。末轮 V8 复现时从 S 目录运行，显式只选 `run_*.npz` 常规 12 段、恢复 V6 参数、启用 `--require-accelerate --drop-release`、5 轮、batch 64、LR 0.0001、weight decay 0.0001、seed 2026。通过日志检查 train/val/test 名单。不要默认将所有当前目录数据混入历史训练。输出使用新目录。发布未含 V6 时，先解决父权重的访问。
- 恢复头训练使用 S 的 `state_train.py`。固定普通 12 段和恢复 7 段，在新输出路径保存 `--output` 和 `--metrics`，避免覆盖现有权重。按名字排序取末段的逻辑使新增文件可能改动划分，建议发布不可变 manifest 及每段哈希。`state_checks.py` 还依赖 `recovery_07.npz`、`run_11.npz`。
- 推理按 [GitPull.md](../note/GitPull.md) 准备两个目录、`PYTHONPATH`、PD JSON 和状态头。控制入口为 `v8_road_pd_drive.py --mode fusion`，语音入口为仓库根 `in_game_audio_demo.py --advisor hybrid`。两者的参数名和融合策略不同。固定起点 `mgba_start.state` 的 SHA-256 为 `a1d532bb88a45db71981f751734fa6823b575262fb7ce2a2ab34b25f279ec5db`，不可直接替换为另一分支的 `mgba_start.ss0`。历史单局若缺存档哈希，不能推定所有局都来自完全相同状态。
- 论文复现包最低应包含匿名化清单、必要数据获取办法、基线与各模型预测、指标脚本、环境锁定文件、权重哈希、运行命令和生成正文图表的脚本。不要包含 ROM、个人账号路径或可识别测试者的信息。若不能公开原始音视频，先核对权限，提供可分享的派生特征、匿名事件、统计和重新采集流程，明确哪些结果仍需受限材料。

## 11. 提交前最后核对

- [ ] 每个表题说明目标、数据划分、运行数、计时方式和统计单位。图中所有缩写在首次出现时定义。
- [ ] 自动成绩和真人提示指标分开。没有把 97.00 当作官方游戏成绩，没有把组员的 78.93 秒第一名归给混合系统。
- [ ] 区分 V8 三类动作、V2 二分类状态头、Stage 4 Combined、预测未来人类动作和预测未来 V8 动作。无证据时不宣称使用多帧 V8、实时摄像头输入、语音克隆或 RL 后训练。
- [ ] 说明普通测试录像只有两段、历史版本反复查看相同测试结果、上游接触恢复验证和测试录像、低速弱标签及实际部署阈值。
- [ ] 如采用实时音频数字，注明真实时长、真人可见条件、按键重叠和设备延迟限制。未测听力或可访问性获益时明确写出。
- [ ] 全文包括失败证据和正结果。每一处“改善”都能指向相同分母和可比较的基线。对非配对观察只作描述。
- [ ] 正文四页以内，核对 Ethical risks 的篇幅、AI 附录、参考文献、作者信息、最终提交哈希和可复现入口。用全新目录实际验证交付包，再提交。
