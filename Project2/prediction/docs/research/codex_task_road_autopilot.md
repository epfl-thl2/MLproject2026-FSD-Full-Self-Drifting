# 任务：用 RGB 路边检测 + 控制器，让 Peach Circuit 自己跑完一圈

你在仓库 `MLproject2026-FSD-Full-Self-Drifting` 中工作（下文路径都相对仓库根目录）。目标是做一个**不需要训练**的自动驾驶：每一步从模拟器取一帧彩色画面，用现有的路边检测算出车相对道路的位置，再由控制器决定按键，让游戏自己跑完 Peach Circuit。本任务**不处理实时延迟**：沿用现有的“锁步”桥接，模拟器在 Python 决策期间暂停。

## 背景

- 游戏：Mario Kart: Super Circuit（GBA 美版，`AGB-AMKE`），在 mGBA 中运行，赛道 Peach Circuit，50cc。
- Python 和 mGBA 通过 Lua 脚本加 TCP 通信。Python 发送按键掩码，模拟器前进固定帧数后返回状态。现有驾驶都是每 4 帧决策一次（约 15 次/秒）。
- 现有基线：冻结的行为克隆模型 v8（输入灰度图的 CNN）。它的最好成绩是完整跑完一圈用时 **30.86 秒**（模拟器时间，`Project2/prediction/prediction_data/validation_campaign03/v8_train01/lap_report.json`）。
- 关键事实：**必须用彩色画面**。按 `(77R+150G+29B)>>8` 转成灰度后，路面平均灰度约 168，草地约 166，两者几乎无法区分；彩色下则很好分开。

## 验收标准

1. **离线**：在已录制的整圈画面上，感知模块至少在 90% 的决策帧上给出可用的转向信号（不能是 None）；同时报告控制器的左右方向与录像中实际按键的一致程度（只报告，不设硬门槛）。
2. **实机**：用 `--auto-menu` 从开机自动进入比赛，**不需要人工按游戏键，完整跑完至少 1 圈**。报告：单圈用时（和 v8 的 30.86 秒对比）、在草地上的帧比例（遥测 `terrainType == 4`）、感知丢失的决策数，以及最长连续丢失次数。加分项：跑完 3 圈，或快于 v8。
3. 现有测试全部通过，新增功能有单元测试：
   `python -m unittest discover -s Project2/prediction/tests -p "test_*.py"`（当前 98 项全部通过）。

## 环境与约束

- Windows 11，PowerShell。Conda 环境 `fsd`（`D:\miniconda3\envs\fsd\python.exe`），在仓库根目录用相对路径运行，例如 `python Project2/prediction/xxx.py`。已安装 numpy 2.3.4、torch 2.11、Pillow、scipy 1.18.1；**没有 OpenCV**，不要为此引入新依赖。
- **不要修改**：
  - `Project2/SupervisedLearning/checkpoints/bc_model_v8.pt`（冻结的 v8）；
  - `Project2/prediction/docs/evaluation/PreMetrics.md`（只读，是同学的规范）；
  - `Project2/prediction/prediction_data/` 下已有的数据，只能写入新目录；
  - 现有脚本的默认行为：需要新功能时加新脚本或新的可选参数；
  - `Project2/prediction/src/curb_labels.py` 中的 `grass_mask`（标注工具和已有统计依赖它；检测器有自己的版本）。
- 工作区里有很多**未提交的修改**，属于正在进行的工作。不要回退、格式化无关文件，也不要提交。
- **mGBA 的图形界面需要人来操作**：在 mGBA 的“工具 → 脚本”中运行脚本打印出的 `dofile(...)`，然后恢复运行。不要尝试自动操作图形界面；实机步骤请在终端打印清楚，连接超时给足（现有脚本用 600 秒）。

## 已有组件（路径与用法）

### 启动游戏与现有自动驾驶

| 路径 | 作用与用法 |
|---|---|
| `Project2/prediction/tools/start_game.py` | 启动 mGBA 并加载 ROM：`python Project2/prediction/tools/start_game.py --scale 3`；`--check` 只检查环境 |
| `Project2/prediction/control/autodrive_lap.py` | **最适合作为新驾驶脚本的模板**。v8 驾驶一场新比赛并录制完整一圈：`python Project2/prediction/control/autodrive_lap.py --output Project2/prediction/prediction_data/<新目录> --race-id <id> --split train --auto-menu`。它会打印 `dofile(.../bootstrap.lua)`，人在 mGBA 中运行后，菜单自动选择 Mario GP / 50cc / Mario / Peach Circuit；等到 `course_id=4` 且 `scene_main=race_main` 才开始驾驶。主循环：`common.capture_observation(reader)`（灰度）→ v8 → `limiter.apply` → `reader.step_keys(mask, 4, start_frame=state['frame'])`。日志写入 `provenance/v8_decisions.jsonl`，结果写入 `provenance/autodrive_summary.json`（含 `complete_lap`） |
| `Project2/SupervisedLearning/src/driver.py` | 较早的 v8 驾驶循环（从存档开始），仅供参考 |
| `Project2/SupervisedLearning/src/steering.py` | `SteeringLimiter`：限制连续同向转向的时长（v8 用 0.3 秒），可选用 |
| `Project2/prediction/docs/evaluation/premetrics_evaluation.md`、`Project2/prediction/docs/operations/desktop_recovery.md`、`Project2/README.md` | mGBA 操作步骤、桌面环境问题记录、环境配置（中文界面下“工具 → 脚本”） |

### 桥接接口（`Project2/prediction/src/race_telemetry.py` 中的 `RaceReader`）

`RaceReader` 继承 `Project2/SupervisedLearning/src/common.py` 中的 `FixedFrameReader`，后者又继承 `Project2/ReinforceLearning/src/observation.py` 中的 `ObservationReader`：

- `reader.read()`：返回遥测字典，含 `frame`、`speed`、`terrainType`（2 为路面，4 为草地）、`cp`（检查点进度）、`lap`、`place`、`time`、`isGoingBackwards`、`course_id`、`scene_main` 等。**没有**位置坐标和朝向角，对应字段为空。
- `reader.capture_rgb()`：返回原生 160×240×3 uint8 彩色帧。**感知必须用它**，不要用 `common.capture_observation`（那是灰度）。
- `reader.step_keys(mask, frames, start_frame)`：按住按键并前进指定帧数；`reader.release()` 松开所有键。
- `race_telemetry.is_peach(state)`、`race_telemetry.is_active_race(state)`：判断是否已进入 Peach Circuit 比赛。
- 按键掩码：A = 1，A+左 = 33，A+右 = 17（见 `common.KEY_BITS`、`common.mask_label`）；`common.DECISION_FRAMES = 4`。

### 路边检测（感知）

`Project2/prediction/src/road_edges.py`（开发版，纯规则）：

- `grass_mask(rgb)`：判定草地，条件为 G−R≥20、G−B≥40、G≥90。白线内侧的灰绿色阴影（如 (148,189,173)）算可行驶，不算草地。
- `road_region(rgb)`：返回 `(road, grass, valid)`。可行驶区域 = 游戏区域 − 草地 − 自己的车；去掉小于 40 像素的碎块；选取在 y 90–150、x 60–180 范围内像素最多的那块连通区域。
- `detect_edges(rgb, scanlines=(88, 104, 120))`：在每条扫描线上给出左右路边 `{y, side, x, status}`。x 采用像素中心坐标（像素 j 与 j+1 之间的边界记为 j+0.5）。路边外侧是图标、车身或画面边缘时，`status` 为 `not_visible`。
- `lane_errors(points)`：
  - `e_lat` =（车的 x − 路中心）/ 半个路宽，在两侧都可见的最近一行上计算；**正值表示车偏右，应向左打**。
  - `e_head`：第 120 行到第 88 行路中心连线的图像空间角度（弧度）；**正值表示前方道路往右偏，应向右打**。
  - 路面延伸到图标或小地图下面时，两者经常为 None。
- 常量：`KART_BOX = (105, 150, 102, 139)`（y0, y1, x0, x1，自己的车在屏幕上的固定位置），`KART_X = 120`。
- 速度：每帧约 0.6 毫秒，读取 PNG 另需约 0.6 毫秒。
- 命令行：`python Project2/prediction/tools/detect_road_edges.py --image <png...> --output <目录>`，输出 JSON 和放大 3 倍的标注图。
- **已知问题**：在人工标注调试集上，2 像素内找回率为 33%，3 像素内为 46%；远处 y=88 容易被道具、赛车干扰；`e_lat` 和 `e_head` 经常是 None。
- 画面中被排除的区域：`Project2/prediction/src/road_mask.py` 中的 `SETTINGS['excluded_yx']` = `[[0,75,0,240],[75,118,0,30],[125,160,0,45],[100,160,180,240]]`（天空与顶部 HUD、左侧头像、左下名次、右下小地图）；对应 `Project2/prediction/src/boundary_supervision.py` 中的 `gameplay_mask()`。

### 人工标注（用于检验感知）

- `Project2/prediction/prediction_data/curb_labels01/curb_labels.json`：race01 的 56 张“1 秒后真实画面”，扫描线 y = 88、104、120，共 141 个路边点。读取函数是 `Project2/prediction/src/curb_labels.py` 中的 `load_labels`。对应图像：`Project2/prediction/prediction_data/lap01/a_only_retry01/raw/<anchor>/mask_1_target.png`。
- **定义**：路边 = 草地开始的地方；路面、彩色路肩、白线都算可行驶。
- **已知标注问题**：评估时排除两类点：① y=120 且 99≤x≤142 的点（紧贴车身两侧，大多是误标）；② 落在上面排除区域内的点。另外，白线附近有约 3–6 像素的定义不一致。
- **数据划分**：调试集为 anchor `race01_a00001`–`race01_a00028`，测试集为 `race01_a00029`–`race01_a00056`。**测试集只在最后用一次。**
- 这些画面来自“持续按 A 一秒”的分支，车经常冲上草地（17/56 帧的地面类型为 4），和正常驾驶的分布不同。

### 已录制的整圈（用于离线回放）

| 目录 | 内容 |
|---|---|
| `Project2/prediction/prediction_data/lap01/` | **人工驾驶**录制，1662 帧（`frames/frame_<帧号>.png`），约 27.8 秒；`lap_report.json` 中 `complete_lap` 为 false（按遥测判断的圈边界不完整），但画面覆盖了一整圈 |
| `Project2/prediction/prediction_data/validation_campaign03/v8_train01/` | v8 完整一圈，1844 帧，30.86 秒 |
| `Project2/prediction/prediction_data/telemetry_fix04/v8_train01/` | v8 完整一圈，2908 帧，48.7 秒 |

每个目录都有 `raw_stream.jsonl`：其中 `type == "frame"` 的每一行对应一帧，含 `frame`（帧号）、`keys`（该帧实际按下的按键掩码）、`raw`（原始遥测字节，需解码）、`image_path`。另有 `recording.json`、`lap_report.json`。解析方式请参考 `Project2/prediction/src/lap_recorder.py`、`Project2/prediction/src/recording_archive.py`，遥测解码见 `race_telemetry.py`。

### 小地图（可作为后续的转弯预判，本任务非必需）

小地图位于 y 100–160、x 180–240，**固定朝上**，不随车头旋转；白色赛道轮廓每帧形状相同；红色圆点是各赛车；有一个白色圆点很可能是玩家，**尚未核实**。

## 建议的实现步骤

1. **面向控制的感知**：扩展 `src/road_edges.py`，只新增函数，保留现有函数的签名和行为，因为评估代码依赖它们。
   - 在更密的扫描线上取路边（例如 y = 84 到 144，每隔 4 像素一条）。
   - 只看到一侧路边时，给出车到这侧路边的距离；再用两侧都可见的帧统计出“每行的典型半路宽”，以此估计路中心。
   - 给出一个转向目标，例如前瞻行（y≈96–104）的路中心相对 `KART_X` 的偏移，加上路中心线的斜率。
   - 时间上做平滑；感知丢失时，最多沿用上一次有效值 N 次决策；输出置信度。
   - 只用调试集标注和录像覆盖率来检验。
2. **控制器**：新建 `Project2/prediction/src/road_follow.py`。
   - PD 控制（可加入路中心线斜率作为前馈），得到连续转向量 u∈[−1, 1]。
   - 按键只有直行、左、右三种，所以要把 u 转成离散按键：跨决策累加 u，超过阈值才按左或右，并加滞回，避免来回抖动。
   - 始终按住 A。
   - 冲出路面时（`terrainType == 4`，或感知判断车在路外）朝最近的路边打回。
   - 感知丢失时，短时间沿用上一次转向，之后改为直行。
   - 所有参数放进一个带默认值的 dataclass，所有中间量都写入日志。
3. **离线回放**：新建 `Project2/prediction/evaluation/replay_road_follow.py`。在已录制整圈的彩色帧上，每 4 帧运行一次感知和控制器，输出：
   - 每次决策的 JSONL（e_lat、e_head、可见性、u、按键）；
   - 感知覆盖率；
   - 与录像实际按键的左右方向一致率；
   - 一部分帧的叠加图或 GIF。

   注意：这是开环检验，控制器的决定不会改变后续画面，只能验证感知和符号方向，不能验证闭环稳定性。
4. **实机运行**：新建 `Project2/prediction/control/autodrive_road.py`，参照 `control/autodrive_lap.py` 的结构：生成 bootstrap、`--auto-menu`、录制整圈，把 v8 换成“感知 + 控制器”，每次决策写日志。结果汇总包括 `complete_lap`、单圈用时、草地帧比例、感知丢失次数和最长连续丢失。终端要打印清楚人需要做的操作。到达 `--max-seconds` 或出错时，必须调用 `reader.release()` 松开按键。也可以给 `control/autodrive_lap.py` 加一个 `--policy road` 选项，但**默认仍必须是 v8**。
5. **测试**：新建 `Project2/prediction/tests/test_road_follow.py`。
   - 用合成彩色画面检验路边和偏移：绿色草地中间一条灰色路面带，两侧有白线。
   - 检验控制器的符号约定（车偏右则向左打、前方路往右偏则向右打）、离散化与滞回、冲出路面后的恢复逻辑。
6. **文档**：新建 `Project2/prediction/docs/control/road_autopilot.md`，写明运行方法、参数、离线和实机结果、失败案例（附帧号）；并在 `Project2/prediction/readme.md` 的进展索引中加一行。

## 完成后请报告

- 新增和修改的文件清单；测试结果（总数、是否全部通过）；
- 离线统计：感知覆盖率、方向一致率、典型失败帧；
- 实机：输出目录、是否跑完一圈、单圈用时和 v8 30.86 秒的对比、草地帧比例、感知丢失统计；
- 哪些部分没能验证（例如实机运行需要人在 mGBA 中加载脚本），以及下一步建议。
