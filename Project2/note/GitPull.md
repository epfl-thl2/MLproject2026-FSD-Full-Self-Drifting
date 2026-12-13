# 从 GitHub 下载并运行组内驾驶系统

依据 2026-12-13 的 `Progressing.md` 第 13.23 节和当日远程提交整理。仓库为 [epfl-thl2/MLproject2026-FSD-Full-Self-Drifting](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting)。

**2026-12-13 起音频拆成两个分支：**

- `main`：控制器、自动驾驶、V8/PD、状态头、完整语音实验基座；
- `audio-speech`：只保留英文 TTS 语音入口，去掉 tone 代码；
- `audio-tones`：3 Hz 左右声道 tone 为默认音频入口，默认间隔 0.33 秒。

复测自动驾驶用 `main` + `prediction`；真人英文语音用 `audio-speech` + `prediction`；左右声道音测试用 `audio-tones` + `prediction`。无需合并分支或重新训练。

## 1. 按任务选文件

| 要做的事 | 从 GitHub 下载 | 另行准备 |
|---|---|---|
| V8 离线自检、P2 调度单测 | `main` | Python 环境即可 |
| 真人驾驶，测试英文语音 | `audio-speech` + `prediction` 的 `src`、`examples` | 支持 Lua 的 mGBA、自己的美版游戏文件 |
| 真人驾驶，测试 3 Hz 左右声道音 | `audio-tones` + `prediction` 的 `src`、`examples` | Windows、支持 Lua 的 mGBA、耳机 |
| 重现 V8 + PD + 状态恢复自动驾驶 | `main` + `prediction` 的 `src`、`examples` | 同版本模拟器、游戏和团队统一起点 `mgba_start.state` |
| 仅做摄像头画面识别 | 另看 [vedio_catch](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/vedio_catch) | 本轮模拟器复测无需下载 |

音频两个分支的代码版本如下；提交号用 `git rev-parse --short HEAD` 记录。

| 目录 | 分支 | 需要保留的内容 |
|---|---|---|
| `fsd-audio-speech` | `audio-speech` | 根目录 `in_game_audio_demo.py`、`audio_output.py`、`Project2/SupervisedLearning/`、`Project2/ReinforceLearning/src/` |
| `fsd-audio-tones` | `audio-tones` | 同上；默认使用 3 Hz stereo tone，`--no-tone-mode` 可退回 TTS |
| `fsd-main` | `main` | 完整控制器、状态头、自动驾驶和两种音频模式 |
| `fsd-pd` | `prediction · bab1c9d` | `Project2/prediction/src/` 整个包，以及 `examples/road_race_controller.json`、`examples/road_follow_widths.json`。只复制 `road_follow.py` 会缺依赖 |

当前权重为 `fsd-main/Project2/SupervisedLearning/checkpoints/` 下的 **`bc_model_v8.pt` 和 `state_head_v2.pt`**。第一份负责驾驶，第二份判断何时进入恢复状态。使用命令行参数 `--state-head` 才会加载第二份。

本轮可跳过 `post-train`、`audio-output`、`audio-output-aggregation`、`human-training-tools` 和文档分支。`backup/route1-20261213` 在核对时与 `main` 指向同一提交。旧补丁 `audio_branch_local.patch` 无需应用。GitHub 上进展文件的实际路径为 [Project2/note/progressing.md](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/cdcbe93244ea3641faa2ffe538b8ee3488521d87/Project2/note/progressing.md)。

## 2. 第一次下载

在你想存放项目的父目录打开终端。以下 Git 命令在 PowerShell 和 macOS/Linux shell 都可用。已有个人开发分支的同学也可以用这套命令单独建复测目录，不影响原来的工作。

```sh
git clone --depth 1 --single-branch --branch main https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting.git fsd-main
git clone --depth 1 --single-branch --branch prediction --filter=blob:none --sparse https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting.git fsd-pd
git -C fsd-pd sparse-checkout set Project2/prediction/src Project2/prediction/examples
git -C fsd-main rev-parse --short HEAD
git -C fsd-pd rev-parse --short HEAD
```

如果只做音频分支，二选一：

```sh
git clone --depth 1 --single-branch --branch audio-speech https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting.git fsd-audio-speech
git clone --depth 1 --single-branch --branch audio-tones https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting.git fsd-audio-tones
```

`fsd-audio-speech` / `fsd-audio-tones` 仍然需要旁边的 `fsd-pd`。第二次克隆跳过大部分无关文件和演示视频。若 Git 不支持稀疏检出，可将 `prediction` 完整克隆到另一个空目录，仍保持下面的目录关系。若已经有 `fsd-main` 和 `fsd-pd`，直接看第 7 节。

```text
同一个父目录/
├── fsd-main/
│   ├── in_game_audio_demo.py
│   ├── audio_output.py
│   └── Project2/
│       ├── SupervisedLearning/
│       │   ├── checkpoints/bc_model_v8.pt
│       │   ├── checkpoints/state_head_v2.pt
│       │   └── v8_road_pd_drive.py
│       └── ReinforceLearning/src/
└── fsd-pd/
    └── Project2/prediction/
        ├── src/road_follow.py
        └── examples/
            ├── road_race_controller.json
            └── road_follow_widths.json
```

## 3. 设置环境和跨电脑路径

以下按 Windows PowerShell 编写。从上面的父目录进入 **`fsd-main`**，后续所有 Python 命令都在这里执行。已有可用环境的同学可跳过创建环境和安装依赖。

```powershell
Set-Location .\fsd-main
conda create -n fsd-route1 python=3.11 -y
conda activate fsd-route1
python -m pip install numpy==1.26.4 Pillow==10.2.0 torch==2.2.1 scipy
```

本机离线检查使用 Python 3.11.7、PyTorch 2.2.1、NumPy 1.26.4 和 Pillow 10.2.0。CPU 可以完成检查。SciPy 可加速道路检测。根目录 `requirements.txt` 只列出了 NumPy 和 Stable-Retro，单独安装它会缺 PyTorch 和 Pillow。

**每次新开 PowerShell 都执行以下设置。** 两个入口的默认 PD 路径指向原开发电脑的 E 盘。通过 `PYTHONPATH` 指定 Python 包，再显式传入两个 JSON 路径，即可在其他电脑运行，无需改源码。请在专用终端中执行，变量仅在当前会话有效。

```powershell
$pd = (Resolve-Path ..\fsd-pd\Project2).Path
$env:PYTHONPATH = "$($PWD.Path);$pd"
$cfg = Join-Path $pd 'prediction\examples\road_race_controller.json'
$widths = Join-Path $pd 'prediction\examples\road_follow_widths.json'
$sl = 'Project2/SupervisedLearning'
$head = "$sl/checkpoints/state_head_v2.pt"
$pdArgs = @('--pd-config', $cfg, '--pd-widths', $widths, '--state-head', $head)
```

macOS/Linux 做离线检查时，从 `fsd-main` 执行 `export PYTHONPATH="$PWD:$PWD/../fsd-pd/Project2"`。下文的 PowerShell 参数数组仅适用于 PowerShell。当前立体声音调使用 Windows 的 `winsound`，自动驾驶的窗口控制也依赖 Windows。其他平台优先做离线验证。

## 4. 下载后先做离线检查

前两条只需要 `main`。若只下载了 `main`，跳过上一节的 PD 变量设置，直接在 `fsd-main` 下运行这两条。

```sh
python in_game_audio_demo.py --self-test
python -m Project2.SupervisedLearning.p2_checks
```

第一条应显示 `lua_read_only`、`gray_matches_observation`、`wrong_shape_rejected` 均为 `true`，动作表为 `[1, 17, 33]`。第二条应显示 `"passed": true`。这两条不会启动游戏或实际播音。

完整复测再运行下面两条，确认加载的是自己下载的 PD、配置和状态头。

```sh
python -c "import json, pathlib, in_game_audio_demo as a; from prediction.src import road_follow as r; p=pathlib.Path('../fsd-pd/Project2/prediction/examples'); f=r.RoadFollower(r.RoadFollowConfig(**json.loads((p/'road_race_controller.json').read_text())),json.loads((p/'road_follow_widths.json').read_text())['half_widths']); h,d=a.state_head_module.load_state_head('Project2/SupervisedLearning/checkpoints/state_head_v2.pt'); print('OK',r.__file__,f.config.k_d,d['v8_sha256'])"
python Project2/SupervisedLearning/v8_road_pd_drive.py --help
```

预期看到 `OK`、位于 `fsd-pd` 内的 `road_follow.py`、`6.0` 和状态头记录的 V8 哈希前缀 `ed4c8257`，随后显示自动驾驶参数。若要核对实际文件，PowerShell 执行 `Get-FileHash "$sl/checkpoints/bc_model_v8.pt", $head`，两份 SHA-256 前缀依次应为 `ED4C8257`、`07C80D85`。

不要把 `state_checks.py` 缺数据当成下载失败。它还需要未提交的 `demonstrations/recovery_07.npz` 和 `run_11.npz`。本轮推理不需要训练集。

## 5. 真人驾驶，任选一条音频命令

使用支持 Lua 脚本的 mGBA，打开自己合法取得的 *Mario Kart: Super Circuit (USA)*，进入 Peach Circuit。以下命令默认从当前画面开始，玩家自行按键。要从统一起点开始，先按第 6 节准备存档，再给命令追加 `--state $start`。

**分支对应：** 英文语音请在 `fsd-audio-speech` 运行；3 Hz tone 请在 `fsd-audio-tones` 运行；`main` 两种模式都保留。

**英文语音基线**　对应 `p2_c_state_all_60s` 的主要参数。播报 Left、Right、Accelerate，起播间隔至少 1 秒，玩家按键抑制关闭。

```powershell
python in_game_audio_demo.py @pdArgs --advisor hybrid --scheduler p2 --player-feedback off --speech-actions all --speech-min-interval 1.0 --speech-repeat-seconds 0.8 --inference-hz 15 --rate 300
```

**约 3 Hz 立体声试验**　戴好立体声耳机，先确认左右声道。左转为左声道 660 Hz，右转为右声道 880 Hz，每次 0.18 秒。`turns` 模式直道静音。0.33 秒是最小间隔，实际频率取决于候选指令。

```powershell
python in_game_audio_demo.py @pdArgs --advisor hybrid --scheduler p2 --player-feedback off --tone-mode --speech-actions turns --speech-min-interval 0.33 --speech-repeat-seconds 0.33 --inference-hz 15
```

1. 每次只开一个入口。看到终端打印 `Lua script` 后，在 mGBA 的 Tools → Scripting 中加载**本次新生成**的 `read_only_audio_bridge.lua`。保持游戏运行。
2. 看到 `mGBA bridge connected` 后开始驾驶。第一次先看画面确认左右正确。要结束时回终端输入 `end` 并回车，等待日志写完。
3. 保存终端显示的 `logs/in_game_audio/<时间戳>/` 中的 `summary.json`、`events.jsonl`、`speech_events.jsonl`。大型历史日志没有随 GitHub 下载。

只下载了 `main` 时，可用 `python in_game_audio_demo.py --advisor v8 --no-shadow-pd --scheduler p2 --speech-actions all` 试通基础语音。默认会后台加载 PD，因此这里必须指定 `--no-shadow-pd`。这次结果单独标为 V8 单路。

## 6. 自动驾驶复测需要统一起点

`main` 未包含 mGBA、游戏 ROM 或团队的 `mgba_start.state`。做同起点复测时，从项目负责人处取得这份存档，放到两个仓库旁边的 `local-data/mgba_start.state`。旧 `post-train` 分支的 `mgba_start.ss0` 与本次存档大小和哈希不同，不要混用。

```powershell
$start = (Resolve-Path ..\local-data\mgba_start.state).Path
Get-FileHash $start -Algorithm SHA256
```

团队起点的 SHA-256 为 `A1D532BB88A45DB71981F751734FA6823B575262FB7CE2A2AB34B25F279EC5DB`。若只想本机试运行，也可以在自己的起点执行 `python Project2/SupervisedLearning/save_state.py --output ../local-data/my_start.state`，按提示加载 Lua，之后将 `$start` 指向新文件并标注为不同起点。

**下面的入口会自动控制按键。** 先退出语音脚本并卸载旧 Lua，单独运行。

```powershell
python Project2/SupervisedLearning/v8_road_pd_drive.py @pdArgs --state $start --mode fusion --w-v8 0.25 --w-pd 0.75 --threshold 0.15 --max-steer-seconds 0.3 --recover-max-seconds 1.0 --recover-cooldown 0.5
```

加载终端指定的 `state_reader.lua`，按提示回终端按 Enter，再让 mGBA 保持焦点，按 Q 可停止。结果在 `Project2/SupervisedLearning/log/v8_road_pd_fusion_<时间戳>/`。记录 `finished`、`max_lap`、`seconds` 和 `state_active_decisions`。项目已有一局三圈 97.00 秒的记录，这是历史参考成绩。

## 7. 已下载的同学如何更新

从两个仓库的**共同父目录**执行。先检查分支和工作区，有未提交修改时先保留自己的工作。若当前是个人开发分支，建议按第 2 节另建复测目录。

```sh
git -C fsd-main status -sb
git -C fsd-pd status -sb
```

确认分别位于 `main` 和 `prediction`、工作区干净且需要跟进最新版本，再执行以下命令。复现固定版本时不要先 pull。

```sh
git -C fsd-main pull --ff-only origin main
git -C fsd-pd pull --ff-only origin prediction
git -C fsd-main rev-parse HEAD
git -C fsd-pd rev-parse HEAD
```

音频分支对应更新：

```sh
git -C fsd-audio-speech pull --ff-only origin audio-speech
git -C fsd-audio-tones pull --ff-only origin audio-tones
```

若分支已经更新且要恢复本文的固定版本，建议在独立复测目录使用以下命令。它会进入 detached HEAD，适合复测。以后需更新时先分别 `git switch main` 和 `git switch prediction`。

```sh
git -C fsd-main fetch --depth 1 origin cdcbe93244ea3641faa2ffe538b8ee3488521d87
git -C fsd-main switch --detach cdcbe93244ea3641faa2ffe538b8ee3488521d87
git -C fsd-pd fetch --depth 1 origin bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b
git -C fsd-pd switch --detach bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b
```

**回传结果**　请附两个提交号、操作系统、mGBA 版本、起点哈希或“当前画面”、实际命令和本次结果目录。遇到 `No module named prediction` 时核对 `PYTHONPATH` 是否指向 `fsd-pd/Project2`。报错里若仍有原电脑的 E 盘路径，重新执行第 3 节并确认命令带上了 `@pdArgs`。
