# `test_function.py` 函数说明

这个文件用于 **Windows 上的 Mario Kart: Super Circuit 按键原子测试**。Python 向 mGBA 窗口发送键盘输入；程序不读取游戏画面或游戏状态，因此每次按键是否产生预期效果需要人工观察。

所有发送按键的对外函数都接受 `seconds` 参数，表示本次按键持续的秒数，默认值统一为 `0.2`。例如 `turn_left(seconds=0.1)` 会按住加速键和左方向键约 0.1 秒。这使后续控制程序可以为每次动作指定不同的持续时间。`select_game()` 只负责启动游戏，没有这个参数。

## 1. 路径和键位

| 名称 | 定义和作用 |
| --- | --- |
| `PROJECT_DIR` | `test_function.py` 所在目录的上一级，即 `Project2`。 |
| `MGBA_PATH` | `Project2/Mario_install/mGBA.exe`，模拟器程序路径。 |
| `GAME_PATH` | `Project2/Mario Kart - Super Circuit (USA).gba`，游戏文件路径。 |
| `KEYS` | 将代码中使用的 GBA 按键名称映射为 Windows 虚拟键码。 |

`KEYS` 中的名称是 **GBA 按键名称**，不是电脑键盘上的字母。尤其要注意：

| GBA 按键名称 | 电脑实际按键 | 游戏中的主要用途 |
| --- | --- | --- |
| `a` | `X` | 确认、加速 |
| `b` | `Z` | 取消、刹车 |
| `l` | `A` | 使用道具 |
| `r` | `S` | 跳跃、漂移 |
| `start` | `Enter` | 暂停 |
| `select` | `Backspace` | 鸣笛 |
| `up`、`down`、`left`、`right` | 对应方向键 | 菜单移动或驾驶方向 |

## 2. Windows 输入结构类

这些类都以 `_` 开头，是供 `ctypes` 调用 Windows `SendInput` 的内部结构，通常不需要在测试脚本中直接创建。

| 类 | 定义和作用 |
| --- | --- |
| `_MouseInput(ctypes.Structure)` | 定义鼠标输入所需的字段，如移动量、标志位和时间。本程序不发送鼠标动作；保留它是为了让 `_InputUnion` 与 Windows 的 `INPUT` 结构布局一致。 |
| `_KeyboardInput(ctypes.Structure)` | 定义一次键盘事件。`wVk` 是虚拟键码，`wScan` 是扫描码，`dwFlags` 区分按下、松开及扩展键，`time` 和 `dwExtraInfo` 是附加信息。实际的按键由这个结构表示。 |
| `_HardwareInput(ctypes.Structure)` | 定义 Windows 硬件输入结构。本程序不发送硬件事件，它同样用于组成完整的输入联合体。 |
| `_InputUnion(ctypes.Union)` | 允许同一块内存存放鼠标、键盘或硬件输入。本程序使用其中的 `ki`，即键盘输入。 |
| `_Input(ctypes.Structure)` | 传给 `SendInput` 的完整事件，包含事件类型 `type` 和 `_InputUnion`。这里 `type=1` 代表键盘事件。 |

## 3. 内部辅助函数

| 函数定义 | 功能、参数和结果 |
| --- | --- |
| `_focus_mgba()` | 枚举可见窗口，找到标题中含 `mGBA` 的第一个窗口并切到前台。找不到窗口或无法切换时抛出 `RuntimeError`；没有返回值。 |
| `find_window(hwnd, _)` | `_focus_mgba()` 内部定义的回调函数。读取窗口标题；找到可见的 mGBA 窗口后记录其句柄，并停止枚举。它不供外部调用。 |
| `_send_key(key, release=False)` | 向当前前台窗口发送一个键盘事件。`key` 必须是 `KEYS` 中的名称；`release=False` 表示按下，`True` 表示松开。方向键会加上 Windows 扩展键标志。发送失败时抛出 Windows 错误；没有返回值。 |

## 4. 对外函数：基础操作与菜单

| 函数定义 | 功能、参数和结果 |
| --- | --- |
| `press_buttons(*buttons, seconds=0.2)` | 先让 mGBA 窗口获得焦点，再同时按住给定的 GBA 按键 `seconds` 秒，最后按相反顺序松开。`buttons` 使用 `KEYS` 中的名称，例如 `press_buttons("a", "left", seconds=0.2)`。即使按键过程出错，也会尝试松开已经按下的键。没有返回值。 |
| `select_game()` | 用 `MGBA_PATH` 启动模拟器并直接载入 `GAME_PATH`。返回 `subprocess.Popen` 进程对象；不等待游戏进入标题画面。每调用一次就会新开一个模拟器进程。 |
| `select_single_player(seconds=0.2)` | 在标题画面上按住 GBA `a` 指定秒数，确认**当前高亮的** Single Player。它不会读取或定位菜单选项；没有返回值。 |
| `menu_move(direction, steps=1, seconds=0.2)` | 按 `direction` 方向键 `steps` 次，每次按住 `seconds` 秒，按键之间稍作等待。`direction` 应为 `up`、`down`、`left` 或 `right`；不负责确认选项。 |
| `confirm(seconds=0.2)` | 按住 GBA `a` 指定秒数，确认当前菜单选项。 |
| `cancel(seconds=0.2)` | 按住 GBA `b` 指定秒数，返回前一层菜单。 |

## 5. 对外函数：赛车动作

| 函数定义 | 实际 GBA 按键 | 功能与使用条件 |
| --- | --- | --- |
| `accelerate(seconds=0.2)` | `a` | 持续加速 `seconds` 秒。 |
| `turn_left(seconds=0.2)` | `a + left` | 加速并向左转。 |
| `turn_right(seconds=0.2)` | `a + right` | 加速并向右转。 |
| `brake(seconds=0.2)` | `b` | 持续刹车。 |
| `reverse(seconds=0.2)` | `down + b` | 车辆停下后倒车。 |
| `jump(seconds=0.2)` | `r` | 按住跳跃键 `seconds` 秒。 |
| `drift_left(seconds=0.2)` | `a + r + left` | 加速并向左漂移。 |
| `drift_right(seconds=0.2)` | `a + r + right` | 加速并向右漂移。 |
| `spin_turn(direction="left", seconds=0.2)` | `a + b + direction` | 同时按加速、刹车和左/右方向，在原地转向。`direction` 使用 `left` 或 `right`。 |
| `use_item(seconds=0.2)` | `l` | 使用当前持有的道具；没有道具时通常看不到效果。 |
| `use_item_backward(seconds=0.2)` | `down + l` | 将适用的龟壳向后发射；必须先持有相应道具。 |
| `use_item_forward(seconds=0.2)` | `up + l` | 将香蕉向前扔；必须先持有香蕉。 |
| `horn(seconds=0.2)` | `select` | 比赛中鸣笛。 |
| `pause(seconds=0.2)` | `start` | 暂停或恢复比赛。 |

上述动作函数除 `select_game()` 外均没有返回值。它们只负责发送输入，**不会检查赛车的位置、道具种类或动作是否成功**。单个龟壳、香蕉的长按准备与松开发射可用 `press_buttons()` 的持续时间单独试验。

## 6. 如何运行原子测试

在 `Automatic_test` 目录执行：

```powershell
python test.py
```

`test.py` 会显示编号菜单。先选 `1` 打开游戏，等标题画面出现后再测试菜单操作；进入赛道后测试驾驶操作。每次测试按键时都可以输入持续时间，直接按回车就使用 `0.2` 秒。发送后观察 mGBA 画面，再点击终端选择下一项。选 `20` 可以自行指定 GBA 按键组合；输入 `q` 退出测试脚本。
