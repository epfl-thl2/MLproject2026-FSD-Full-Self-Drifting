# 驾驶控制

[返回模块首页](../README.md) · [相关说明](../docs/control/road_autopilot.md)

本目录集中保存此类操作入口。以下 Python 命令从仓库根目录执行；先激活模块 README 中的 `fsd` 环境。

```powershell
python Project2/prediction/control/launch_road.py --help
```

| 入口 | 用途 |
|---|---|
| [autodrive_lap.py](autodrive_lap.py) | 使用 v8 驾驶并录制比赛 |
| [autodrive_road.py](autodrive_road.py) | RGB 道路控制、记录与仪表盘的底层入口 |
| [launch_commands.py](launch_commands.py) | 规则驾驶并显示未来 Command |
| [launch_curve_pid.py](launch_curve_pid.py) | 独立曲线 PID 实验 |
| [launch_minimap.py](launch_minimap.py) | 小地图、局部道路及速度协调控制 |
| [launch_road.py](launch_road.py) | RGB 自动驾驶与自动菜单 |
| [launch_tracker.py](launch_tracker.py) | 道路历史跟踪驾驶实验 |
| [run_commands.cmd](run_commands.cmd) | 双击启动 Command 提示 |
| [run_curve_pid.cmd](run_curve_pid.cmd) | 双击启动曲线 PID |
| [run_minimap.cmd](run_minimap.cmd) | 双击启动小地图驾驶 |
| [run_minimap_local.cmd](run_minimap_local.cmd) | 双击启动局部道路主控 |
| [run_road.cmd](run_road.cmd) | 双击启动 RGB 驾驶 |
| [run_speed_control.cmd](run_speed_control.cmd) | 双击启动速度与转向协调（三圈） |
| [run_tracker.cmd](run_tracker.cmd) | 双击启动道路跟踪 |

CMD 文件可在 Windows 双击运行，并通过同目录的 Python 入口启动。真实运行前需准备 ROM、兼容 mGBA；从倒计时恢复的操作还需要本地存档。详见模块首页。
