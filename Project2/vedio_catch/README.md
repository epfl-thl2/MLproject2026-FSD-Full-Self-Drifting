# Video Catch

## Overview
This is the video catch module for Project2. It is designed to process video streams captured from real displays through a camera and export them in the desired input format for further use. It is expected to be robust under typical usage scenarios, like varying lighting conditions and different display sizes.

## Setup

Use a dedicated Python 3.11 environment for this module. Run the setup from the repository root in a fresh terminal. Keep the main training environment separate. The commands below use the environment's own interpreter to install packages. Activation applies to the current terminal only.

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv-camera
.\.venv-camera\Scripts\python.exe -m pip install -r Project2/vedio_catch/requirements-yolo.txt
.\.venv-camera\Scripts\Activate.ps1
```

**macOS or Linux**

```bash
python3.11 -m venv .venv-camera
.venv-camera/bin/python -m pip install -r Project2/vedio_catch/requirements-yolo.txt
source .venv-camera/bin/activate
```

**Check the active environment**

```bash
python -c "import sys; print(sys.executable)"
python -m pip check
python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py"
python -c "import numpy as np; from Project2.vedio_catch.src.yolo_corners import YoloCanvasDetector; YoloCanvasDetector(device='cpu').detect(np.zeros((480,720,3),dtype=np.uint8)); print('YOLO inference OK')"
```

Check that the printed interpreter is inside `.venv-camera`. If activation is unavailable, use the explicit interpreter path above for every command. The last command loads the bundled pose weights and runs a blank image through the detector. No camera is required and no corners are expected. Run `deactivate` when finished.

The [pinned versions](requirements-yolo.txt) were tested together on Windows with CPython 3.11.7 and CPU inference. They include Ultralytics 8.4.236 (the checkpoint version), PyTorch 2.2.1, torchvision 0.17.1, OpenCV 4.11.0.86, NumPy 1.26.4, SciPy 1.11.4, Matplotlib 3.8.0 and Pillow 10.2.0. The macOS and Linux commands describe the setup. Native hardware and platform-specific wheels still need verification there. This environment targets inference and tests. Historical GPU timings depend on the hardware and CUDA build.

## Quick Start

```powershell
python -m Project2.vedio_catch.src.click_corners Project2/vedio_catch/inputs/m1/sample1
```

传入 sample 文件夹后，按文件名顺序逐张打开其中的照片。每张点完四角后按 `s`：保存标注与校正图，立即用该 sample 下的 `source.png` 比较当前照片，生成对比图和 `summary.json`，完成后再打开下一张。无需再运行第二条命令。

只扫描文件夹第一层的 JPG/JPEG、PNG、BMP、TIF/TIFF、WebP，自动排除源截图、`*_rectified` / `*.rectified`、`*_compare` / `*.compare` 图片及结果子目录。按 `q`、Esc 或关闭标注窗口会停止整个批次，已完成的结果保留；保存或比较失败时也会停止。再次运行会从第一张重新开始。仍可传入单张图片或视频路径。

源截图不叫 `source.png` 时，添加 `--source 路径/截图.png`。只想标注时添加 `--no-compare`。可通过 `--checkpoint` 和 `--device` 指定比较使用的模型和设备。

没有找到默认 `source.png` 时，会提示跳过比较，保留标注和校正图。指定的源截图缺失或比较失败时返回非零退出码，已保存的标注仍保留，无需重新点角。

需要批量重跑已有标注时，仍可使用：

```powershell
python -m Project2.vedio_catch.src.compare_v8 --source Project2/vedio_catch/inputs/m1/sample1/source.png Project2/vedio_catch/inputs/m1/sample1
```

截图入口为 mGBA 的「音频/视频 → 截图」（F12）。保持暂停，使用同一帧的原生 240×160 截图和拍屏照片。

## 自动找角与大疆实时画面（2026-12-13）

不用手点：`src/auto_corners.py` 用 SIFT 把拍到的画面和一批已录制的原生 240×160 帧（默认 `prediction_data/lap01/frames` 与 `manual_lap_*/frames`，约 80 张）做匹配，求单应矩阵后得到游戏画面四角；第二阶段把相机图“拉正”后再与最相近的 5 张参考帧合并匹配，精修四角。窗口模式、任意桌面背景都可用，不要求全屏。

```powershell
# 照片或文件夹：自动找角，并与旁边的手点/ECC 结果比较（输出在 data/auto/）
python -m Project2.vedio_catch.src.auto_corners Project2/vedio_catch/inputs/m1 --evaluate
# 找出大疆是几号摄像头（每个编号存一张快照到 data/live/）
python -m Project2.vedio_catch.src.live_camera --list
# 实时：自动校准后显示拉正的 240×160 画面；c 重新校准，s 保存，q 退出
python -m Project2.vedio_catch.src.live_camera --camera 1 --track 5
```

m1 的 15 张照片（参考库中不含被拍的那一帧）全部找到，四角相对 ECC 精修手点结果的误差中位数 0.34、90% 分位约 1.0、最大 2.6 个游戏像素；每次检测约 0.5–1 秒，所以实时模式只在开始时校准（取 5 帧中位数），`--track N` 每 N 秒在后台复核、相机被碰动超过 `--move-px` 时自动重新定位。

限制：参考库只含 Peach Circuit，换赛道需加入对应赛道的录制帧（`--library 路径`）；画面被大面积遮挡、反光或太小（相机像素/游戏像素 < 2）时可能失败。单次检测偶尔会偏十几个游戏像素而不报失败（合成测试中见过），所以标定一定取多帧中位数。

## YOLO 找角 + 统一实时接口（2026-12-13）

SIFT 准但慢（约 1 秒/次，只能开机标定一次），且绑定参考库的赛道。目标是放到 iPhone 上实时跑，所以加了第二个检测器：**YOLOv8n-pose**（1 个类 `game_viewport` + 4 个关键点 = 画布外沿四角，约 6 MB），每帧约 8–13 ms，再用与内容无关的**边框直线拟合**精修四角。两个检测器共用一个接口 `CanvasTracker`。

### 实时运行

```powershell
python -m Project2.vedio_catch.src.live_canvas --camera 0                  # YOLO（默认）
python -m Project2.vedio_catch.src.live_canvas --camera 0 --backend sift   # SIFT
```

窗口 "camera"：绿框 = 锁定的四角，红线 = 当前帧检测结果；"rectified -> V8"：拉正后的 240×160（×3），下方是冻结 V8 的动作和三个类别的概率（转向限幅之前的原始输出，`--no-v8` 关闭）。按键 `c` 重新标定、`f` 锁定/自由模式（自由 = 每帧用新四角，用来看抖动）、`s` 保存到 `data/live/`、`q` 退出。`--headless N` 无窗口跑 N 帧；`--video 文件` 用录好的摄像头视频代替摄像头。退出时打印 fps、状态计数、抖动和 V8 动作分布。旧的 `live_camera.py`（SIFT 专用）保持不变。

### 代码接口

```python
from Project2.vedio_catch.src.canvas_tracker import CanvasTracker, make_detector

tracker = CanvasTracker(make_detector("yolo"))   # 或 make_detector("sift"), monitor=False
obs = tracker.update(frame_bgr)                  # 每个相机帧调用一次
# obs.status: "calibrating" | "ok" | "lost" | "moved"；obs.reason 说明原因
# obs.corners [4,2] 锁定四角；obs.confidence；obs.frame_id；obs.timestamp
if obs.status == "ok":
    observation = obs.gray                       # uint8 [160,240]，可直接给 V8 / 道路提取
```

- **calibrating**：前 `calib_frames`（YOLO 默认 10）次成功检测（含边框精修）取逐角中位数后锁定；期间不输出图像。
- **ok**：每帧都用锁定的四角拉正，画面不抖。YOLO 后端每帧仍跑一次检测（不精修）做监控。
- **lost**：当前帧找不到画面（切菜单、被挡）→ `gray=None`，不把旧图或错图交给下游。
- **moved**：检测结果连续 `move_frames`（10）帧偏离锁定值超过 `move_px`（4 个游戏像素）→ 自动重新标定。
- 单独用检测器：`YoloCanvasDetector().detect(frame)` → `corners / confidence / refined`；`edge_refine.refine(gray, rough_corners)` → `(corners, ok)`。

### 结果

误差 = 四个角中最差的一个，单位为游戏像素（除以该画面的 相机像素/游戏像素）。

| 测试集 | SIFT | YOLO v2（纯合成） | YOLO v4 | **YOLO v4 + 边框精修（发布版）** |
|---|---|---|---|---|
| m1 15 张手工标注照片：找到 / 中位数 / P90 / 最大 | 15/15, 0.34 / ~1.0 / 2.6 | 15/15, 3.7 / 5.6 / 6.3 | 15/15, 3.0 / 3.9 / 5.3 | **15/15, 2.0 / 3.3 / 5.3** |
| 大疆实拍留出帧 57 张（录制最后 20%，大角度俯拍；以 SIFT 为真值） | — | 7.2 / 28.6 / 33.6 | 3.2 / 6.5 / 9.0 | **3.0 / 6.5 / 9.0** |
| 没有游戏的桌面图 | 正确报未找到 | 无检测 | 无检测 | 无检测 |
| 速度（RTX 5060 Ti） | ~1000 ms | 8 ms | 8 ms | 29 ms（精修为 Python 实现） |

实时（大疆 1920×1080，正对屏幕，2.6 相机像素/游戏像素）：`live_canvas` 约 26 fps（相机上限约 29），10 帧标定 spread 0.03 游戏像素，锁定后相对 SIFT 四角差 0.4–2.3 游戏像素，YOLO 帧间抖动 0.14 游戏像素。对后续“道路提取 + PD”来说：误差 < 1% 画面宽度，且锁定后是恒定偏置，不影响 D 项。

各版本：v1 = 6000 张合成（640，40 轮）；v2 = 再加 3000 张近景/强摩尔纹（960，30 轮）；v3 = 合成 + 226 张 SIFT 自动标注的大疆实拍帧 ×8（20 轮）；v4 = 再加 3000 张真 3D 相机姿态合成图（偏航/俯仰 ±60°，滚转 σ8°），从 v3 继续 20 轮。v3 在照片上已好（2.1），但对留出的大角度俯拍仍差（P90 20.8），v4 的 3D 姿态数据把它降到 6.5。注意：v3/v4 选最佳轮次时验证集里包含这 57 张留出帧，所以留出帧上的数字略偏乐观。

### 训练与复现（`training/`）

```powershell
python -m Project2.vedio_catch.training.gen_synth --train 6000 --val 500 --profile base       # 合成数据
python -m Project2.vedio_catch.training.record_labels --camera 0                               # 大疆实拍 + SIFT 自动标注
python -m Project2.vedio_catch.training.train_yolo synth|closeup|finetune|export              # 训练各阶段
python -m Project2.vedio_catch.training.evaluate [--weights ...] [--no-refine] [--verbose]    # 上表的评估
```

完整顺序见 `training/train_yolo.py` 的说明。数据、训练输出都在 `data/yolo/`（已被 .gitignore 忽略）。`record_labels` 只保存 SIFT 精修内点 ≥ 40 且拉正后顶部 HUD 条（LAP / 道具框 / TIME）与参考帧相关 ≥ 0.5 的帧；所有尝试记在 `data/yolo/real/log.csv`。采集时让游戏一直在跑、慢慢移动相机覆盖各种角度，关掉压在游戏上的悬浮窗，别让预览窗口出现在相机里。

**权重**：`weights/canvas_yolov8n_pose.pt`（v4，6.4 MB，SHA-256 `b4b6942a…9f361`）已随仓库提交。iPhone：`train_yolo export --name <run> --coreml` 导出 CoreML（需在 macOS/Linux 装 coremltools），边框精修是纯数学，可直接移植到 Swift。

### 限制

- 训练用的游戏帧几乎都来自 **Peach Circuit**（GP 与计时赛都有）；换赛道尚未验证，需要把其他赛道的帧加入合成数据并实拍测试。
- 画面底边附近对比度低时边框精修偏差可达约 2 游戏像素；近景强摩尔纹会产生假边缘（有 4 游戏像素的移动上限保护，超过则保留 YOLO 结果）。
- 浅色画面紧贴浅色窗口栏、悬浮窗压在画面边缘、预览窗口被相机拍到（画面里出现第二个“游戏”）都会干扰定位。
- 实拍训练数据只有一次采集（283 帧，游戏处于暂停画面）；更多姿态和游戏内容的实拍数据会进一步缩小合成与真实的差距。

## Inputs, Outputs, and Configuration

每张拍屏照片的结果放入同名子目录，例如：

```text
sample1/
  source.png
  front.jpg
  front/
    s1_front_corners.json
    s1_front_rectified.png
    s1_front_compare.png
    summary.json
```

`s1` 从照片路径中最近的 `sample1` 目录自动提取。也可以使用 `--sample 1` 指定；两者都没有时省略编号前缀。视频按帧建立 `<视频名>_f000120/` 目录。

两个命令的 `--out-dir` 均指定这些图片子目录的父目录。比较命令递归读取新格式 `*_corners.json` 和旧格式 `*.corners.json`，同一照片同时存在两种标注时优先使用新格式。旧标注会在比较时导出到新目录，旧文件保留。每个 `summary.json` 只包含所在目录的比较结果。

## Architecture and Core Components

```text
src/
  rectify.py         四角 -> uint8[160,240]（透视校正、角点约定）
  click_corners.py   手点四角；compare_v8.py 与源截图比较 V8 输出；align.py ECC 精修
  auto_corners.py    SIFT 匹配参考帧找四角（准，~1 s，绑定赛道）
  yolo_corners.py    YOLOv8n-pose 找四角（快，~10 ms）+ 调用 edge_refine
  edge_refine.py     边框直线拟合精修四角（与画面内容无关）
  canvas_tracker.py  统一接口：标定 -> 锁定 -> 每帧监控（ok / lost / moved）-> 拉正
  live_canvas.py     实时入口（--backend yolo|sift）；live_camera.py 旧版 SIFT 实时入口
training/            合成数据、SIFT 自动标注实拍、训练、评估
weights/             发布的 YOLO 权重
tests/               python -m unittest discover -s Project2/vedio_catch/tests -p "test_*.py"
```

## Verification

## Limitations and Troubleshooting

## Development and Further Documentation
