# 局部道路主控，小地图提前看弯

一键入口：`Project2/prediction/control/run_minimap_local.cmd`。自动载入同一个 Mario / Peach Circuit / Time Trial 倒计时，默认一圈，带实时图像、按键与控制来源显示。原 `control/run_minimap.cmd` 仍保留小地图主控方案用于对照。

```powershell
& 'D:\miniconda3\envs\fsd\python.exe' Project2/prediction/control/launch_minimap.py --local-primary
& 'D:\miniconda3\envs\fsd\python.exe' Project2/prediction/control/launch_minimap.py --local-primary --laps 3 --max-seconds 1200
```

## 为什么调整

此前 `minimap_final05` 虽完成单圈，但草地占比 13.33%。小地图承担至少 85% 的转向，局部 RGB 纠偏最多 15%；在草地上的 86 次决策中，有 58 次局部权重为零。标记可见并不代表朝向和横向位置精确。因此本次将近处道路控制与远处地图预瞄分开，并重新匹配近远误差的增益。

## 控制分工

`src/minimap_local.py` 提供独立 `LocalMinimapFollower`，不改变原 `MinimapFollower` 的驾驶行为。

1. **hybrid_curve：relative 平滑道路主控。** 从 `map_rows` 的一个连续支持段取参考，历史不超过 8 帧，至少 3 个当前支持点，目标深度至少 28000 SU，不跨越断裂。与当前 RGB 中心在相同深度比较；误差 P75 超过当前半路宽的 0.5 时拒绝历史曲线。参考中心在当前可见范围内限制于中心 ±0.6 半路宽，预留边缘余量。
2. **hybrid_rgb：当前路边主控。** 平滑曲线不够长、过旧、与当前图冲突或处于草地恢复时，使用当前 RGB 观察，不把历史平滑等同于正确。
3. **hybrid_map：小地图限时接管。** 两种局部参考均不可用时，最多接管 240 个模拟器帧，目标速度降为 350 SU/帧。持续没有局部道路时释放全部按键；总计 480 帧仍未恢复则结束并保存失败记录。

小地图在正常行驶时用于提前判断前方转角、降低目标速度；它的朝向误差不会直接改变可靠局部道路的转向。动态决策仍只用 RGB 和图像运动；内存圈数、检查点、地形仅用于启停和评估。小地图静态赛道先验仍使用已有 RGB 标定，不是陌生赛道实验。

局部控制复用既有四帧 `RoadFollower`，最终增益为 `k_lat=1.0, k_look=1.2, k_d=0.5`，误差为：

```text
error = -1.0 × filtered_near_offset + 1.2 × filtered_target_offset
u = clip(error + 0.5 × (error - previous_error), -1, 1)
```

随后限制转向变化率，再转换成左右按键脉冲。这里的 D 按四帧决策步计算，沿用原控制器定义；没有积分项。近处偏移来自有观测支持的约 17000 SU 前方，不是假定已看见车轮下方的道路。

参考线是道路支持范围内的分段线性中心线；边界来自测量或单边路宽推断。它并非车辆动力学预测，也不能保证车辆占地轮廓一定不越界。

## 实跑对照

| 记录 | 结果 | 游戏内圈时 | 草地帧比例 |
|---|---|---:|---:|
| `minimap_final05`，原小地图主控 | 完成一圈 | 43.08 s | 13.33% |
| `minimap_local06`，局部主控但沿用原增益 | 未完成，CP8 后失去局部道路并退出 | — | 44.81%（仅已记录片段） |
| `minimap_local07`，调整近远误差权重 | 完成一圈，全部检查点通过 | 45.04 s | 0 / 2690 帧，0% |
| `minimap_local_race08`，最终控制器连续三圈 | 全部圈与检查点验证通过 | 45.04 / 44.77 / 42.73 s | 49 / 7916 帧，0.62% |

`local06` 的失败记录揭示了具体问题：在近处道路偏移约 0.6 半路宽时，远点摆动仍可令控制迅速反向打满；原增益 `k_lat=.15, k_look=2, k_d=2` 对近处纠偏太弱。第二轮加强近处项并降低远点和微分影响，地图预瞄及油门配置保持不变。

`local07` 的 672 次比赛内决策中，426 次采用平滑道路，246 次采用当前 RGB，没有小地图转向接管或丢失。圈时较原小地图版本增加约 1.96 秒。全部按键在结束时释放；独立校验 2826 个归档文件通过。

`local_race08` 使用同一最终控制配置连续完成三圈，合计 132.535 秒。每圈草地帧数为 0、24、25（各圈比例 0%、0.90%、0.98%）；1979 次比赛内决策中，1151 次平滑道路、823 次当前 RGB、5 次小地图限时接管，没有进入 `hybrid_lost`，结束后已释放按键。8226 个归档文件独立校验通过。第一圈与 `local07` 从同一确定性起点复现，不应当算两个独立样本。

已核对 `final05` 与 `local07` 的倒计时状态哈希、小地图资产、地图控制配置、道路跟踪配置、路宽配置和原控制配置一致；新增局部控制增益单独写入归档。较早的三圈 `minimap_race04` 则使用不同地图预瞄距离及较旧的朝向更新，不能作为严格单因素对照。

这是“控制分工 + 增益”的组合改动，不是单因素消融。单次同一起点的 0 草地不能视为泛化或安全保证；也没有在匹配速度下证明超过旧 RGB 规则基线。当前主要验证贴路质量，速度尚未优化。

[成功单圈回放](../../prediction_data/minimap_local_review07/viewer.html) · [成功单圈摘要](../../prediction_data/minimap_local_review07/report.json) · [第一轮失败回放](../../prediction_data/minimap_local_review06/viewer.html)

[新版完整三圈回放](../../prediction_data/minimap_local_race_review08/viewer.html) · [三圈验证摘要](../../prediction_data/minimap_local_race_review08/report.json)

## 验证与后续数据

6 项局部融合测试覆盖地图朝向错误时的局部独立性、近远目标冲突、历史与当前图不一致、缺少新观测、地图接管期限及恢复、输入只读。11 项原小地图测试和 40 项既有道路测试也通过。

新日志记录 `fusion.steering_source/reference_reason/reference_target/planned_rows`，使用独立 `minimap_local_v1` 控制 schema，保存局部实际增益和源码。回放显示实际主画面控制点与小地图预瞄点，避免将两者混淆。尚未把这些特征接入或重训旧 Command 模型。
