# SupervisedLearning · 监督学习驾驶

从人工示范学习图像到按键的映射，包含行为克隆训练、驾驶验证和 DAgger 纠正采集。预测模块会复用这里的模拟器通信及模型接口。

| 入口 | 用途 |
|---|---|
| [record.py](record.py) | 录制图像与按键示范 |
| [train.py](train.py) | 训练或继续训练行为克隆模型 |
| [drive.py](drive.py) | 加载已有模型驾驶 |
| [dagger.py](dagger.py) | 采集纠正并迭代训练 |
| [verify.py](verify.py) | 数据或模型验证入口 |
| [save_state.py](save_state.py) | 保存模拟器状态 |
| [src/](src/) | 通信、数据、模型、转向和训练实现 |

从仓库根目录查看参数：

```powershell
python Project2/SupervisedLearning/train.py --help
python Project2/SupervisedLearning/drive.py --help
```

需要 NumPy、Pillow 和 PyTorch；模拟器桥接还需本地 mGBA 与 ROM。可参考[环境说明](../../docs/SETUP.md)及[预测模块环境](../prediction/README.md#安装)。`demonstrations/` 和 `checkpoints/` 为本地示范与权重目录，不随 Git 分发；克隆后需自行采集或准备模型。

[返回项目首页](../../README.md) · [v8 与预测模块的协作记录](../prediction/docs/research/v8_coordination.md)
