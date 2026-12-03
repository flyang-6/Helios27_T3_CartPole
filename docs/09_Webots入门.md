# 09 Webots 入门（30 分钟，从双击图标开始）

> 目标：30 分钟后你能①打开软件 ②打开我们的场景 ③跑起来 ④看懂场景树 ⑤改一个参数看到变化 ⑥用命令行无界面跑。
> 前置：不用懂控制，先当"软件操作"学。**卡住就跳过，先完成第 2 步**。

---

## 0 Webots 是什么

一个**机器人仿真软件**：你在里面搭一个"世界"（地面、车、杆、传感器），写一个**控制器程序**读传感器、算力、驱动电机，
软件负责算物理（重力、碰撞、摩擦）并把画面画出来。

它的世界文件是 `.wbt`（文本，能用记事本打开），控制器是普通程序（我们是 Python）。
我们工程里的 `worlds/*.wbt` 和 `controllers/balance/balance.py` 就是这两部分。

---

## 1 第 0 步：启动（1 分钟）

三种方式，任选：

| 方式 | 操作 |
|---|---|
| 开始菜单 | 搜 `Webots` → 点 **Webots R2025a** |
| 快捷方式 | 双击 `D:\Webots\Webots.lnk` |
| 命令行（**最稳**） | 见下面"带世界启动" |

**带世界启动（推荐，能跳过欢迎窗口）**：

```powershell
$env:WEBOTS_HOME='D:\Webots'
& 'D:\Webots\msys64\mingw64\bin\webotsw.exe' 'D:\T3_Sim\worlds\play_cart_pole.wbt'
```

第一次启动（不带世界）会弹 **"Welcome to Webots R2025a"**：
这是选主题的一次性设置，**点最下面那条长按钮 "Start Webots with the selected theme."**，
不要点右上角的 X —— 那时它是唯一的窗口，点 X 等于关掉整个程序（看着就像"卡退"）。

> 如果**每次**都弹这个窗口，说明上一次是被 X 关掉的（主题设置没存下来），照上面点按钮即可。

### 关于"老是卡退"（两种情况，都不是崩溃）

| 现象 | 原因 | 解决 |
|---|---|---|
| 启动后在欢迎窗口点 X，程序直接没了 | 关闭唯一窗口 = 退出 Webots | 点最下面那条长按钮；或用上面的"带世界启动" |
| 打开 `exp_*.wbt` 按 ▶，几秒后程序自己关了 | 这些场景里有 Supervisor，跑到 8.2 s 会调用 `simulationQuit()`（为批处理设计的） | 已修：现在**只有批处理模式**才会自动退出，GUI 里不会；想练手用 `play_cart_pole.wbt`（没有 Supervisor） |

---

## 2 第 1 步：认识界面（5 分钟）

主窗口分五块，从上到下、从左到右：

```
┌─────────────────────────────────────────────────────────────┐
│ 菜单栏  File  Edit  View  Simulation  Build  Overlays  Tools │
│ 工具栏  [打开] │ [▶运行] [⏸暂停] [⏭单步] [⟲重置] │ [⏩加速]  │
├───────────────┬─────────────────────────────────────────────┤
│ Scene Tree    │                                             │
│ （场景树）     │            3D 视图（世界画面）              │
│  世界=一棵树   │      左键拖动=转视角  滚轮=缩放             │
│               │                                             │
├───────────────┤                                             │
│ Text Editor   │                                             │
│ （选中节点的   │                                             │
│   字段/源码）  │                                             │
├───────────────┴─────────────────────────────────────────────┤
│ Console（控制器打印、报错信息都在这里）                      │
└─────────────────────────────────────────────────────────────┘
```

**鼠标操作（在 3D 视图里）**：

| 操作 | 效果 |
|---|---|
| 左键拖动 | 旋转视角 |
| 滚轮 | 缩放 |
| 右键拖动 | 平移（有的版本是 Shift+左键） |
| 双击某个物体 | 视角聚焦到它 |

---

## 3 第 2 步：打开我们的场景并跑起来（5 分钟）

1. 菜单 **File → Open World...**（快捷键 `Ctrl+O`）
2. 选 `D:\T3_Sim\worlds\play_cart_pole.wbt` → 打开
3. 按工具栏 **▶（绿色三角）** 运行
4. 看三个地方：

| 看哪里 | 你会看到 |
|---|---|
| 3D 视图 | 蓝色小车在灰色导轨上**往一边滑过去**，金色杆子基本不动 |
| Console | `[balance] pd t= 1.00s theta= ... x= ... u= ...` 每秒一行 |
| 工具栏 | ▶ 变成 ⏸（说明在跑） |

**多跑 10 秒**，你会看到小车滑到导轨尽头停住。

> **为什么杆子几乎不动？** 这就是 `docs/05` 记录的那个问题：这台机器的 Webots 里，
> 带铰链的刚体**不受重力矩**（松手不推时角度一点不变），但小车加速时它会被带着慢慢转。
> 不是你的操作错了。

**练习一下四个按钮**：

| 按钮 | 什么时候用 |
|---|---|
| ⏸ 暂停 | 想停下来看细节 |
| ⏭ 单步 | 一次走一个物理步（5 ms），看变量怎么变 |
| ⟲ 重置 | 回到初始状态（改完参数必须先重置再跑） |
| ⏩ 加速 | 让仿真跑得比实时快（看长时间行为） |

---

## 4 第 3 步：看懂场景树（5 分钟）

左边那棵树，就是我们这个世界的全部内容。展开顺序是这样的：

```
WorldInfo            ← 重力、物理步长
Viewpoint            ← 相机（决定你看到的视角）
Solid (ground)       ← 地面
Solid (rail)         ← 导轨
Robot (cart_pole)    ← 小车（它能跑控制器）
└─ children
   └─ SliderJoint            ← 滑动关节：让小车只能沿 X 走
      ├─ jointParameters     ← 轴向、行程限制
      ├─ device
      │  ├─ LinearMotor      ← 执行器：推力就靠它
      │  └─ PositionSensor   ← 传感器：读小车位置
      └─ endPoint Solid      ← 车体（有质量、有碰撞）
         ├─ Shape            ← 长什么样
         ├─ HingeJoint       ← 铰链（杆子绕它转）
         │  ├─ HingeJointParameters ← 轴向、初始角度 position
         │  └─ endPoint Solid       ← 杆子（质量、惯量）
         ├─ boundingObject   ← 碰撞形状
         └─ physics          ← 质量 mass
```

**看懂这张树，你就懂了这个题目的一半**：

| 节点 | 对应题目的哪一部分 |
|---|---|
| `SliderJoint` + `LinearMotor` | "只能推车"（执行器） |
| `HingeJoint`（没有 device） | "杆子没有电机"（欠驱动） |
| `PositionSensor` | 控制器怎么"看见"角度和位置 |
| `physics mass` | 建模参数（0.5 kg / 0.1 kg） |

**动手**：点 `Robot (cart_pole)`，左下角编辑区会出现它的字段：

```
controller "balance"                        ← 控制器名字
controllerArgs [ "pd" "D:/T3_Sim/runs/..." ] ← 传给控制器的参数
```

---

## 5 第 4 步：改一个参数，看到变化（5 分钟）

改**执行器推力上限**，这是最直观的：

1. 在场景树里展开到 `LinearMotor`，选中它
2. 左下角找到 `maxForce 20`，改成 `2`
3. 按 **⟲ 重置**，再按 **▶ 运行**
4. 观察：小车加速明显变慢、Console 里的 `u` 还是给到 15，但车动得慢

改回来：`maxForce` 改回 `20`（或者 **File → Revert World** 直接还原）。

> 只改文件不改内存是无效的：**改完必须重置**，因为运行中改的字段会被物理状态覆盖。

---

## 6 第 5 步：控制器是怎么接进来的（5 分钟）

`Robot` 的 `controller` 字段写着 `"balance"`，Webots 就会去世界的上一级目录找
`controllers/balance/balance.py` 并执行它（这就是"世界 + 控制器"的约定）。

打开看看：`D:\T3_Sim\controllers\balance\balance.py`

| 代码 | 在干嘛 |
|---|---|
| `robot.getDevice("cart_motor")` | 拿到执行器 |
| `motor.setForce(u)` | 每个控制周期给一次推力 |
| `cart_ps.getValue()` | 读小车位置 |
| `pole_ps.getValue()` | 读摆角 |
| `print(...)` | 就是你 Console 里看到的那行（每秒一行） |

**改一下试试**：把 `worlds/play_cart_pole.wbt` 里 `controllerArgs` 的第一个参数 `"pd"` 改成 `"lqr"`，
保存 → 重置 → 运行，Console 会变成 `[balance] lqr ...`。

---

## 7 第 6 步：命令行跑（不弹窗，做实验用这个）

图形界面适合"看"，做数据要"快"，所以正式实验用命令行：

```powershell
$env:WEBOTS_HOME='D:\Webots'      # 老终端里没有这个变量，手动给一下
cd D:\T3_Sim
& 'D:\Webots\msys64\mingw64\bin\webots.exe' --batch --mode=fast --no-rendering --stdout --stderr worlds\exp_pd_release.wbt
```

四个参数的意思：

| 参数 | 作用 |
|---|---|
| `--batch` | 批处理模式，跑完就退出（不等人点关闭） |
| `--mode=fast` | 尽可能快，不按现实时间 |
| `--no-rendering` | 不画画面（快 10 倍以上） |
| `--stdout --stderr` | 把控制器的打印显示到终端 |

跑完看结果：`D:\T3_Sim\runs\pd_release.csv`（每 5 ms 一行：t, x, ẋ, θ, θ̇, u）。

> 我们的 `worlds/exp_*.wbt` 里都有一个 **Supervisor** 机器人，它到 8.2 秒就调用 `simulationQuit` 把仿真停掉，
> 这样批处理不会永远跑下去。`play_cart_pole.wbt` 没有 Supervisor，所以会一直跑。

---

## 8 第 7 步（进阶）：自己搭一个最小世界

想确认"物理引擎本身是好的"，搭一个自由落体的方块（30 秒）：

1. **File → New World**（选一个空模板）
2. 场景树右键 → **Add New → Solid**
3. 给这个 Solid 加 `physics`（右键 Solid → Add New → Physics），`mass` 改成 1
4. 给它加 `children → Shape → Box`（size 0.1 0.1 0.1）
5. 把 Solid 的 `translation` 设成 `0 0 1`（离地 1 米）
6. 运行：方**块会掉下来**（这就是正常的物理）

这份"方块会掉、杆子不转"的对比，就是 `docs/05` 里那个环境问题的直接证据。

---

## 9 常见问题

| 现象 | 原因 | 解决 |
|---|---|---|
| 双击图标没反应 | 首次启动慢 / 环境变量 | 等 10 秒；`docs/08` 第 2 条 |
| 打开世界卡住 | 场景里的 `EXTERNPROTO` 要联网下载 | 等一次（会缓存）；或打开我们自己的 `.wbt`（不依赖网络） |
| 运行了但 Console 没输出 | 没加 `--stdout`（命令行）/ 控制器没启动 | 先看 Console 有没有 `Starting controller` |
| 关窗口后进程还在 | `webots-bin.exe` 没退 | 任务管理器结束它 |
| 改了参数没变化 | 没按重置 | **改完必须 ⟲ 重置** |
| 中文路径报错 | 部分库不支持 | 工程都在 `D:\`，别挪到桌面 |

---

## 10 30 分钟练习清单（打勾）

- [ ] 能打开 `play_cart_pole.wbt` 并 ▶ 运行
- [ ] 能说出 3D 视图里鼠标三个操作分别是什么
- [ ] 能在场景树里找到 `LinearMotor` 和 `HingeJoint`
- [ ] 能把 `maxForce` 改成 2，看到小车变慢，再改回来
- [ ] 能把 `controllerArgs` 的 `"pd"` 改成 `"lqr"`，Console 显示 `lqr`
- [ ] 能在命令行跑一次 `exp_pd_release.wbt`，并找到生成的 CSV

> 全打勾 = 你已经会"用"Webots 了；至于"用它做出一套能交的仿真"，那是 `docs/07` 里第 5–6 关的事。
