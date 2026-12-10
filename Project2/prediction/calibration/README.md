# 标定与标注

[返回模块首页](../README.md) · [相关说明](../docs/control/speed_control.md)

本目录集中保存此类操作入口。以下 Python 命令从仓库根目录执行；先激活模块 README 中的 `fsd` 环境。

```powershell
python Project2/prediction/calibration/calibrate_steering.py --help
```

| 入口 | 用途 |
|---|---|
| [build_minimap.py](build_minimap.py) | 从录像构建已知赛道小地图先验 |
| [calibrate_steering.py](calibrate_steering.py) | 运行转向响应标定 |
| [fit_steering_response.py](fit_steering_response.py) | 拟合标定后的响应模型 |
| [label_curbs.py](label_curbs.py) | 打开人工路缘标注工具 |

输入数据、模型或其他参数以各入口的 `--help` 为准。`--help` 只显示用法；真实采集、训练、评估和标定需各自的本地资产。
