# 运行与查看工具

[返回模块首页](../README.md) · [相关说明](../README.md)

本目录集中保存此类操作入口。以下 Python 命令从仓库根目录执行；先激活模块 README 中的 `fsd` 环境。

```powershell
python Project2/prediction/tools/start_game.py --help
```

| 入口 | 用途 |
|---|---|
| [detect_road_edges.py](detect_road_edges.py) | 检测图像中的 RGB 道路边界 |
| [export_control_video.py](export_control_video.py) | 将实跑归档导出为演示视频 |
| [predict_frame.py](predict_frame.py) | 给定图像和动作，预测未来单帧 |
| [start_game.py](start_game.py) | 检查模拟器/ROM 或打开游戏 |
| [v8_suggest.py](v8_suggest.py) | 对图像计算 v8 动作建议 |

输入数据、模型或其他参数以各入口的 `--help` 为准。`--help` 只显示用法；真实采集、训练、评估和标定需各自的本地资产。
