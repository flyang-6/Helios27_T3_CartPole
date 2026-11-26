# 任务三 A：一阶倒立摆小车 —— 建模、控制与对比实验

Helios 27 赛季电控组招新考核 · 任务三（选题 A：仿真）

本工程是可复现的仿真项目：小车在水平导轨上运动，车顶用**无驱动铰链**挂一根均匀细杆（0.5 m / 0.1 kg），
用**车体水平推力**把倒立摆稳住。实现了 **PD 串级** 与 **LQR** 两种控制器，并完成题目要求的三组实验：
**10° 初始角阶跃**、**0.1 s 横向脉冲扰动**、**摆杆质量 ±20% 参数摄动**，附曲线图、指标表与 3 段演示视频。

![10° 释放](fig/release.png)

## 1 结论（先看这里）

| 指标（10° 释放） | PD（串级） | LQR |
|---|---|---|
| 调节时间（±0.2° 包络） | 0.83 s | **0.75 s** |
| 稳态角误差 | 0.0024° | **−0.0001°** |
| 小车最大行程 | 78.8 mm | **78.3 mm** |
| 峰值推力 / RMS | 10.5 N / 0.50 N | **9.9 N / 0.41 N** |
| 摆杆质量 ±20% 后调节时间 | 0.82 / 0.84 s | 0.75 / 0.76 s |
| 增益整体缩放稳定域 | k ∈ [0.22, ≥100] | k ∈ [0.19, ≥100] |

- **两种算法都能稳定倒立**：LQR 在同等推力下更快、更平顺、稳态误差更小；PD 实现更简单、参数物理含义更直观。
- **对摆杆质量 ±20% 都不敏感**：调节时间变化 < 3%，角度最大偏差仅 0.085°（PD）/ 0.063°（LQR）。
- **脉冲扰动**会让驱动器短暂饱和（15 N 上限），LQR 恢复角度更快，PD 的小车回中更快（见 `fig/impulse.png`）。

## 2 目录结构

```
D:\T3_Sim
├── README.md                 本文件
├── py/
│   ├── cartpole.urdf         刚体模型（质量、惯量、铰链位置，与文档一致）
│   ├── sim.py                仿真主程序：200 Hz 控制、400 Hz 物理、CSV、录像
│   └── tune.py               在仿真对象上整定 PD / LQR 增益
├── design/
│   ├── cartpole_model.py     线性化模型 + LQR/PD 设计 + 指标
│   ├── plant.py              非线性模型（RK4），用于设计阶段验证
│   ├── run_design.py         设计阶段的增益扫描与对比图
│   ├── gains.json            最终增益（仿真整定后，仿真与文档共用）
│   └── gains_model.json      纯模型设计的增益（对照用）
├── analysis/analyze.py       指标表、三组实验曲线、模型 vs 仿真、鲁棒性图
├── runs/                     CSV 原始数据（8 组）+ 演示视频 mp4
├── fig/                      release / impulse / mass±20% / mass_overlay / validate / margins
├── docs/                     需求对照、建模、控制设计、实验结果、Webots 记录、答辩准备
└── worlds/ controllers/      Webots 版本的场景与控制器（见 docs/05）
```

## 3 运行方法

环境：Windows + Python 3.12（`numpy scipy matplotlib pybullet imageio imageio-ffmpeg`）。
所有路径都在 D 盘，避免用户名里的中文影响部分库。

```powershell
# 1) 设计阶段：线性/非线性模型增益扫描（出 design/gains_model.json 与对比图）
python design\run_design.py

# 2) 在仿真对象上整定增益（约 3 分钟，出 design/gains_py.json）
python py\tune.py

# 3) 跑 8 组实验，输出 runs\py_*.csv（约 20 秒）
python py\sim.py

# 4) 出指标表与图
python analysis\analyze.py

# 5) 额外生成 3 段演示视频（可选，约 1 分钟）
python py\sim.py --video
```

`runs\metrics.csv` 是全部指标，`runs\margins.csv` 是增益缩放稳定域，`runs\logs\` 是 Webots 尝试的日志。

## 4 实验设计

| 实验 | 做法 | 目的 |
|---|---|---|
| 10° 阶跃 | 摆杆初始偏 10°，松手，记录 8 s | 收敛速度、超调、小车行程 |
| 0.1 s 脉冲扰动 | 摆杆竖直起稳，t = 1 s 时对小车施加 8 N、0.1 s 的横向力（冲量 0.8 N·s） | 抗扰与饱和恢复 |
| 参数摄动 | 摆杆质量改为 0.08 / 0.12 kg（±20 %），重复阶跃实验 | 模型误差下的鲁棒性 |

每组实验 PD、LQR 各跑一次；控制频率 200 Hz，物理步长 2.5 ms。

## 5 与考核要求的对应

| 题目要求 | 实现 | 位置 |
|---|---|---|
| 建模（一阶倒立摆小车） | 小车 + 单杆倒立摆，URDF 参数与文档一一对应 | `py/cartpole.urdf`、`docs/02_建模.md` |
| 控制（≥2 种算法对比） | PD 串级（角度内环 + 位置外环）与 LQR（Q/R 加权） | `py/sim.py`、`docs/03_控制器设计与整定.md` |
| 阶跃响应曲线 | 10° 释放，8 s | `fig/release.png` |
| 脉冲扰动响应曲线 | 8 N / 0.1 s 横向力 | `fig/impulse.png` |
| 参数摄动曲线 | 摆杆质量 ±20% | `fig/mass_plus20.png`、`fig/mass_minus20.png`、`fig/mass_overlay.png` |
| 鲁棒性分析（加分） | 质量摄动 + 增益缩放稳定域 | `fig/margins.png`、`docs/04_实验结果与分析.md` |
| 提交：Git 仓库 | 本目录结构即仓库内容，拆分建议见 `docs/01` | — |
| 提交：开发文档 | `docs/` 5 篇 | `docs/` |
| 提交：演示视频 | PD/LQR 阶跃 + PD 脉冲，3 段 mp4 | `runs/demo_*.mp4` |

## 6 说明：为什么数据来自 PyBullet 而不是 Webots

Webots R2025a 已安装并搭好对应场景（`worlds/`、`controllers/`），但这台机器上它的**铰链动力学不工作**：
自由落体正常（与 ½gt² 逐点吻合），小车导轨也正常，但带铰链的摆杆在 10° 初始角下完全不转、也不受重力矩；
换关节类型、改初始角、加电机、换坐标约定、用官方 inverted_pendulum 示例结构都无效。

为了让三组实验数据可复现、可交叉验证，数据采集改用 **PyBullet**（同一套质量/惯量/铰链位置、同一 URDF），
Webots 场景作为等价实现保留，换一台机器可直接打开对照。完整记录见 `docs/05_Webots_尝试记录.md`。

## 7 还没做的

- 真机验证（任务三 A 是纯仿真题）；
- 传感器噪声与采样延迟建模（当前为理想传感器，见 `docs/04` 第 7 节）；
- 把 `analysis/analyze.py` 的指标口径接到任务二云台的数据上（两边列名一致，可以直接复用）。
