# 数据采集与回放

[返回模块首页](../README.md) · [相关说明](../docs/collection/manual_lap.md)

本目录集中保存此类操作入口。以下 Python 命令从仓库根目录执行；先激活模块 README 中的 `fsd` 环境。

```powershell
python Project2/prediction/collection/collect_branches.py --help
```

| 入口 | 用途 |
|---|---|
| [audit_collection.py](audit_collection.py) | 检查采集数据与原始证据 |
| [collect_branches.py](collect_branches.py) | 同一起点采集不同动作的未来画面 |
| [launch_manual.py](launch_manual.py) | 恢复倒计时并交接给人工录制 |
| [prepare_manual_start.py](prepare_manual_start.py) | 仅操作菜单，准备倒计时存档 |
| [record_lap.py](record_lap.py) | 录制人工驾驶的一圈或整场比赛 |
| [replay_lap.py](replay_lap.py) | 回放按键或验证归档完整性 |
| [revalidate_lap.py](revalidate_lap.py) | 以当前规则重新审查已有录制 |
| [run_record.cmd](run_record.cmd) | 双击启动人工录制 |
| [sample_anchors.py](sample_anchors.py) | 从录制中抽取采集起点 |

CMD 文件可在 Windows 双击运行，并通过同目录的 Python 入口启动。真实运行前需准备 ROM、兼容 mGBA；从倒计时恢复的操作还需要本地存档。详见模块首页。
