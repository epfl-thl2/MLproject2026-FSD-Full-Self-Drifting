# RGB 路边检测与自动驾驶

本入口直接使用原生 240×160 RGB 图检测道路，以规则控制器驾驶，不训练模型，也不调用 v8。v8 基线仍为 `validation_campaign03/v8_train01` 的 30.856808 秒。

## 一键运行

本机双击 `Project2/prediction/control/run_road.cmd`，或从仓库根目录运行：

```powershell
& 'D:\miniconda3\envs\fsd\python.exe' Project2/prediction/control/launch_road.py
```

程序自动建立新的带时间戳输出目录、启动独立模拟器、加载 Lua、从开机菜单选择 Mario GP / 50cc / Mario / Peach Circuit，然后驾驶和录制。**一键入口现在默认跑完整三圈比赛**，用 `control/launch_road.py --laps 1` 可恢复原来的一圈模式。无需手动粘贴 `dofile(...)`，无需按游戏键。默认显示 3 倍大小的游戏窗口，可直接观看自动菜单和驾驶；仅启动前的命令行能力检查隐藏运行。成功跑完三圈会松开按键并保留游戏结算画面；一圈模式结束或运行失败会关闭本次启动的模拟器。不会关闭用户另开的模拟器。默认等待连接 45 秒，连接后墙钟预算 600 秒；Ctrl+C 可提前停止。时间预算包含菜单和采集等待，成绩使用模拟器帧数换算。

菜单由 `src/peach_menu.lua` 中的固定短按序列完成。开机先等待 360 个视频帧（约 6 秒），之后每 240 帧（约 4 秒）发一次短按：Start → A → A → A → 上 → 左 → 连续几次 A 确认。对应单人、Mario GP、默认 50cc；角色页默认光标在中央 RANDOM，上移到 Luigi、左移到 Mario，再确认蘑菇杯第一条 Peach Circuit。生成的 RGB 菜单脚本额外留了两个 A 确认机会。每一步前保存 `control/menu_before_XX.png`。

这不是识图菜单导航，也没有修改游戏 RAM：按键通过 Lua 写入模拟器输入。每帧读取 USA ROM 的赛道编号、圈计数和比赛场景；只有 `course_id=4`、比赛场景 `0x0805167D`、圈计数 127…130 时才停止菜单脚本并交给驾驶器。角色选择依赖当前默认菜单布局，尚未做角色 RAM 校验；菜单初始选择或布局改变时需调整按键顺序，程序不会自行识别任意角色/赛道。

入口依赖已隔离解压到 `tmp/mgba-cli-apr01/` 的 **官方 Qt 9034 / 2026-04-01** 便携版，未替换 `Project2/Mario_install` 的稳定版。默认启动前校验程序 SHA-256：

`c5b1fdb81e5db3faa0b2da6262380caa4f779e1c14b2fd3e3896046ea4bee087`

一键入口默认还会打开“自动驾驶实时信息”窗口：按键灯显示本次 4 帧动作指令，下面单独列出模拟器动作后的实际按键回读。画面叠加控制采用的路边、双边或推断中心及前瞻目标；右侧显示横向偏移、前瞻偏移、中心线角度、综合误差及其变化、最终转向量 u、置信度、感知/恢复状态、连续丢失次数、圈数、检查点、地面和原始速度。图像与计算量对应动作前同一决策帧，回读另标动作后帧号。

信息窗口在录制结束后保留最后一次决策和结果，按键灯熄灭；数据超过 3 秒未更新也会熄灭并提示。关闭信息窗不影响驾驶。用 `control/launch_road.py --no-dashboard` 可关闭此功能，直接使用 `control/autodrive_road.py` 时用 `--dashboard` 开启。信息窗读取 `control/dashboard.json`，不连接模拟器、不发送按键，约 10 Hz 更新，沿用现有 Pillow 和 Python 自带 Tkinter。

官方包：[mGBA 9034 win64](https://s3.amazonaws.com/mgba/build/mGBA-build-2026-04-01-win64-9034-701a4f79623548f594567117ef82aa4944f2a62b.7z)，包 SHA-256：`e4726130cd3955fa55190a902e302331dc0ee08fe0aded8993d215fe2e37fcee`。清理 tmp 后需恢复该便携版，或指定另一个经过验证的 `--emulator PATH`；脚本不自动下载程序。

稳定版 0.10.5 不支持所需的 `--script` 启动选项。2026-12-07 构建虽然支持自动加载，但本机 `currentFrame()` / `getGameCode()` 报错，不能用于此流程。9034 的自动加载、连续帧号、ROM 标识和按键读取已实测通过。运行归档记录实际启动程序的路径、哈希、PID 和源码。

可显式指定参数：

```powershell
python Project2/prediction/control/launch_road.py --output Project2/prediction/prediction_data/road_new01 --config controller.json --max-seconds 600
```

输出目录必须不存在。`control/launch_road.py` 默认加载随代码保存的 `examples/road_follow_widths.json`，缺失会报错；也可用 `--widths PATH` 指定。三圈模式自动加载已通过整场实测的 `examples/road_race_controller.json`（k_d=6、max_hold_decisions=40、recovery_u=.85），其余参数沿用 `RoadFollowConfig`。`--laps 1` 使用原来的一圈参数；显式 `--config` 可替换默认配置。原来的手动加载入口保留：

```powershell
python Project2/prediction/control/autodrive_road.py --output Project2/prediction/prediction_data/road_manual01 --race-id rgb_manual01 --auto-menu --widths Project2/prediction/examples/road_follow_widths.json
```

`--prepare-only` 只生成文件，不保留 TCP 监听，不能加载它生成的脚本后期待连接。实际运行应使用新目录重新启动。其他采集入口生成的 Lua 也可以用支持 `--script` 的模拟器加载，但必须先启动对应 Python 监听；本次没有改写已有分支采集工作流。

三圈模式只在初次起跑线跨越（lap 从 -1 到 0）开始记录，连续跨过 lap=1、2、3；每一圈必须依次观察到 CP 0/4/8/12/16/20/24/28。最终 `lap_report.json` / `provenance/autodrive_summary.json` 用 `complete_race` 标记整场是否完整，`lap_reports` 保存逐圈耗时、边界、检查点和草地比例。为避免被旧的一圈采样流程误用，三圈归档的 `complete_lap` 为 false，格式为 `peach_race_archive_v1`。旧录制/采样入口和 `control/autodrive_road.py` 默认仍是一圈；后者加 `--laps 3` 可运行整场。

三圈总时长是三段跨线帧数之和，不包含起跑信号到第一次越线的距离；保留终点的原始游戏计时 `finish_time_raw` 和零基名次转换后的 `finish_place` 供核对。不能把三圈总时间直接与 v8 的一圈 30.86 秒比较。

## 感知与控制

只在 `road_edges.py` 末尾新增 `control_observation()`，原检测接口和 `curb_labels.grass_mask` 保持不变。扫描 y=84…144，间隔 4 像素，排除 HUD 和车辆遮挡。两侧可见时计算中心；单侧可见时使用半路宽先验推断中心，并标记较低置信度，绝不把推断边界记成可见边界。先验由人工录像 `lap01` 中每 16 帧的双边可见宽度统计，附来源哈希，不使用方向按键拟合；近处双边样本不足，最终用 y=84…96 的宽度斜率外推 y≥100。

实机发现旧检测结果有时把车身遮挡框的端点当成路边。新控制接口排除这类端点，且必须有 y≤104 的前方道路证据才记为新鲜感知；只剩车身附近非绿色碎片时返回丢失。原始检测点仍保留在日志中便于检查。

`e_lat` 为车辆在路中心右侧的归一化偏移；`target_offset` 和 `e_head` 正值表示前方道路向右。先平滑，再计算：

`u = clip(-k_lat*e_lat + k_look*target_offset + k_head*e_head + k_d*Δerror, -1, 1)`。

跨决策累加 |u|，超过阈值才发出转向；加滞回和连续转向上限。始终按 A，只输出 1（A）、17（A+Right）、33（A+Left）。草地遥测或可见路边表明离路时朝道路恢复；无新鲜感知时，一圈基础配置最多沿用 4 次决策，整场配置最多 40 次（约 2.68 秒），之后直行，不无限延用旧方向。沿用均明确记为 held，不算新鲜识别。实机累计连续丢失 120 次决策后结束并保留失败记录。

整场试跑还修复了一个控制问题：可见路边变化导致前瞻行从远处切换到近处时，不再直接把两种几何位置的误差做差，而是重新初始化滤波与差分基准。`derivative_reset_for_target` 记录这类切换，防止产生虚假的速度/反向修正信号。

`RoadFollowConfig` 最终默认值：lookahead_row=88、k_lat=.15、k_look=2、k_head=0、k_d=10、smoothing=.6、deadband_enter=.08、deadband_exit=.03、reversal_threshold=.12、pulse_threshold=1、recovery_u=.7、max_steer_decisions=5。较远前瞻配合较强差分阻尼在本次实机中减少了过度修正；图像中心线角度不是实际航向，因此最终关闭单独的 k_head 项，但仍记录它。JSON 可只写需要覆盖的参数。每次决策固定 4 帧。

原 `FixedFrameReader` 在 Python 计算时不会真正停住模拟器，因此新增独立的 `road_bridge.py` 生成锁步桥接：比赛开始后 LOCK，在帧回调内等待 READ/SHOT/STEP；STEP 只前进 4 个视频帧。每次截图后核对帧号和代次不变，动作后核对恰好 +4。RELEASE、断连和关闭会退出等待、清除输入。原桥接模板未修改。

## 离线结果

下表是此前单圈配置的输出：`prediction_data/road_follow_offline03/`；初版和中间调参保留在 offline01 / offline02。源码和参数已归档；这不是后续三圈预设与前瞻行差分重置的离线重测。统计每 4 帧的决策，不把沿用旧感知算作新鲜识别。

| 录像 | 决策数 | 新鲜感知覆盖 | 含短暂沿用覆盖 | 全部方向一致率 | 实际转弯时一致率 |
|---|---:|---:|---:|---:|---:|
| lap01（人工，圈边界不完整） | 416 | 100% | 100% | 43.03% | 61.26% |
| validation_campaign03/v8_train01 | 461 | 96.96% | 98.70% | 35.57% | 44.71% |
| telemetry_fix04/v8_train01 | 727 | 90.78% | 94.91% | 36.73% | 41.94% |

三段录像均通过 ≥90% 新鲜感知覆盖要求。方向一致率只报告，不作为控制正确率；开环回放不能证明闭环能跑完。录像中的草地比例不是新控制器的实测成绩。

典型失败：campaign03 的帧 **5286–5322** 连续 10 次决策无合格前方路边，树木和 HUD 遮挡且车辆已在草地上；只沿用前 4 次，之后直行。这可能让实机恢复失败。该录像总计丢失 14 次。telemetry_fix04 总计丢失 67 次，最长 24 次，包括 4360、4364、4372、4376、4380 等帧；去除车身假边界后覆盖率下降，统计更保守。每段目录有 JSONL、叠加 PNG 和 GIF；青色为原始检测边界，橙色标记单边推断中心，控制实际是否采用以 JSONL 为准。

人工标注核验仅统计真实可见边界：调试集 39 个合格点、检测 34 点，2px/3px 召回 33.33%/46.15%，已检测 MAE 6.03px；最终测试集 **只运行一次**，63 点、检测 58 点，2px/3px 召回 53.97%/61.90%，已检测 MAE 3.89px。HUD/车辆区域排除，规则和检测器哈希保存在 `road_follow_labels_dev01` / `road_follow_labels_test01`。覆盖率高并不意味着边界足够准确。

## 实机记录与验证

**完整比赛已验证：`prediction_data/road_race_live03` 自动跑完三圈并第一名冲线。** 这是三次整场尝试中的首次成功，不代表已经验证稳定成功率。配置与源码均在归档中；默认三圈配置已逐项核对与此运行一致。

| 圈数 | 起止帧 | 跨线耗时 | 草地帧比例 | 圈内感知丢失 |
|---|---|---:|---:|---:|
| 第 1 圈 | 3489 → 5074 | 26.5372 秒 | 0% | 0 |
| 第 2 圈 | 5074 → 6707 | 27.3408 秒 | 3.86% | 0 |
| 第 3 圈 | 6707 → 8203 | 25.0471 秒 | 0.40% | 0 |
| 合计 | 4714 帧 | **78.9251 秒** | **69 / 4714，1.46%** | **0 / 1178 次决策** |

三圈逐圈按顺序通过全部检查点，`complete_race=true`、`reasons=[]`，终点 place=0（第一名）。共 4715 张原生 PNG（含终点）、158 个周期存档，4907 个归档文件完整性核验全部通过。终点原始游戏计时为 8220；终点 PNG 显示约 1 分 22 秒，区别在于游戏计时还包含起跑到第一次越线的路程，而上述时间从第一次越线开始计算。成功后游戏进程与信息窗口保持打开，按键已释放。

失败记录保留：`road_race_live01` 完成第一圈 27.44 秒，第二圈 CP=8 附近丢失道路；`road_race_live02` 完成第一圈 28.01 秒，第二圈 CP=16 附近丢失。第三次结合前瞻行切换差分重置、降低差分增益和有界恢复参数通过。没有重跑人工边界最终测试集来调参。

**`prediction_data/road_follow_live06` 已完成全自动一圈**：fresh boot → 自动加载 Lua → 自动菜单 → RGB 驾驶 → 完整录制，未人工按游戏键。按圈边界和必经检查点验证，complete_lap=true、reasons=[]，检查点 0/4/8/12/16/20/24/28 依次通过。

| 指标 | live06 |
|---|---:|
| 圈边界帧 | 3489 → 5183 |
| 录制视频帧 | 1694（另含终点画面，共 1695 PNG） |
| 模拟器单圈时间 | **28.362145 秒** |
| 与既有 v8 30.856808 秒之差 | **−2.494663 秒（约 −8.08%）** |
| 草地帧 | 109 / 1694，**6.43%** |
| 圈内决策 | 424 |
| 新鲜感知 | 420 / 424，99.06% |
| 感知丢失 | 4 次：3670、3674、3682、3686 |
| 最长连续丢失 | 2 次决策 |
| 完整存档 | 57 个 |

这是使用调试试跑调整参数后的一次单圈成功，不能视为稳定成功率验证。后续打开游戏窗口的试跑 `road_follow_live_20261209_144939_801949` 在 CP=16 附近离路，连续丢失道路 120 次后自动结束，未跑完。比较对象是既有 v8 记录；本次使用 0.11 开发版，v8 基线使用原有模拟器，不能当作同版本严格对照。保存的游戏输入尚未在模拟器中完整重放复核，`replay_verified` / `training_ready` 仍为 false。

失败尝试均保留：live01 等待人工加载超时；live02/03 证明自动菜单与锁步可运行，但控制过度修正，live03 在 cp=8 附近离路后陷入错误恢复；live04 单独调整宽度与弱增益仍在 cp=0 失控；live05 加远前瞻后阻尼仍不足，连续失去道路。live06 增大差分阻尼后通过。live02/03 结束汇总时暴露的空 end_frame 异常已修复并新增回归测试，原始失败数据未改写。

成功或失败均保留 raw_stream.jsonl、原生 RGB PNG、周期存档、lap_report.json、provenance/road_decisions.jsonl 及 autodrive_summary.json。汇总包括 complete_lap、模拟器单圈秒数、相对 v8 的时间差、terrainType==4 的逐帧比例、感知丢失决策数及最长连续丢失。

测试覆盖合成 RGB 感知、单侧边界、车身伪边界过滤、符号方向、滞回/脉冲、出路恢复、丢失上限、锁步超帧/复位、Lua READ/SHOT 不推进及 RELEASE 解锁、断连清理、不完整圈的空边界、启动路径带空格和不支持 --script 时拒绝启动。完整测试命令：

```powershell
python -m unittest discover -s Project2/prediction/tests -p "test_*.py"
```

整场模式与前瞻差分修复后 **118 项全部通过**（原有 98 项 + 新增 20 项），覆盖三圈边界/逐圈检查点、前瞻行切换、按键方向、过期/结束时熄灯及动作前图像与动作后回读的帧对应关系。live06 的 1785 个归档文件、race_live03 的 **4907 个归档文件**分别通过 SHA-256 完整性核验。默认三圈配置与成功的 `road_race_live03` 逐项核对一致，一圈入口保留基础参数；各阶段源码均在相应归档中。

## 文件清单

- 新增 `control/run_road.cmd`、`control/launch_road.py`、`src/mgba_launch.py`：一键启动、命令行加载与所属进程清理。
- 新增 `src/road_dashboard.py`、`tests/test_road_dashboard.py`：独立实时信息窗、识别叠加图与显示数据核验。
- 新增 `examples/road_race_controller.json`、`tests/test_full_race.py`：三圈预设，以及三次跨线/中间圈缺检查点/未完赛拒绝通过的验证。`lap_recorder.py/.lua` 增加可选三圈记录，原一圈模式默认不变。
- 新增 `control/autodrive_road.py`、`src/road_follow.py`、`src/road_bridge.py`：实机录制、控制器和四帧锁步。
- 新增 `evaluation/replay_road_follow.py`、`evaluation/evaluate_road_follow_labels.py`：离线回放和人工边界核验。
- 新增 `examples/road_follow_widths.json`、`tests/test_road_follow.py`、`tests/test_mgba_launch.py`、本文档。
- 修改 `src/road_edges.py`：只增加控制接口；修改 `src/lap_recorder.py`：接受 `rgb_road` 来源；修改 `readme.md`：增加入口索引。
- 所有试跑、调参和统计只写入新的 `prediction_data/road_follow_*` 目录。冻结 v8 权重、`PreMetrics.md`、原有采集数据及原检测/训练默认行为保持原样。
