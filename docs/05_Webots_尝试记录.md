# 05 Webots 尝试记录（为什么数据来自 PyBullet）

## 1 做了什么

1. 安装 Webots R2025a：`D:\Webots`（官方 setup，Inno 静默安装，`D:\Webots\msys64\mingw64\bin\webots.exe`）。
2. 用 `tools/make_worlds.py` 从同一模板生成 8 个实验场景 `worlds/exp_*.wbt`
   （SliderJoint 导轨 + 被动 HingeJoint 摆杆 + 力控 LinearMotor + PositionSensor + Gyro + Supervisor 定时退出）。
3. 用 `controllers/balance/balance.py`（200 Hz，与 PyBullet 版本同一套 PD/LQR 增益）跑 `--batch --mode=fast --no-rendering`。
4. 全部实验能跑完、控制器能读写、CSV 能落盘（见 `runs/logs/`），**但摆杆不动**。

## 2 观察到的现象（可复现）

| 检查 | 结果 |
|---|---|
| 自由落体（无关节的盒子） | ✅ 正常，t = 0.315 s 下落 0.495 m，与 ½gt² 逐点吻合 |
| 小车（SliderJoint + LinearMotor） | ✅ 正常，5 N 推力下加速度 ≈ 9.8 m/s²（M ≈ 0.51 kg） |
| 摆杆（HingeJoint，初始 10°、**不加推力**） | ❌ 整段 8 s 角度保持 **10.0000°**，角速度恒 0（不受重力矩） |
| 摆杆世界位姿（Supervisor 读取） | ❌ 四元数全程单位阵，质心高度不变（说明真的没转，不是传感器问题） |
| 换 BallJoint / 去掉电机 / 加角度限位 / 改 `physicsDisableTime` | ❌ 全部无效 |
| 换坐标约定（`coordinateSystem "NUE"` / 默认 ENU） | ❌ 无效（重力方向确实随之改变，自由落体方向会变，但关节仍不转） |
| 用官方示例 `projects/samples/howto/inverted_pendulum` 的结构 | ❌ 同样不转（把它的 `position` 改成 0.3 rad，摆杆仍是竖直） |

**结论：** 这台机器上的 Webots R2025a，带铰链的刚体**不受重力矩**——自由体受重力、关节体不受（但关节本身能转：小车加速时摆杆会被惯性带着动，所以不是"焊死"）。
属于环境/版本问题，不是场景写法问题（否则官方示例不会同样表现）。

## 3 已保留的等价实现

`worlds/` 与 `controllers/` 是可以直接打开的等价场景，参数与 PyBullet 的 URDF 逐项一致：

| 文件 | 作用 |
|---|---|
| `worlds/exp_{pd,lqr}_{release,impulse,mass_±20}.wbt` | 8 个实验场景（初值/质量/脉冲写在 `controllerArgs` 里） |
| `worlds/ident_freefall.wbt`、`ident_force.wbt` | 对象辨识：自由落体、恒力阶跃 |
| `controllers/balance/balance.py` | 200 Hz 控制器（读 `design/gains.json`，PD/LQR 切换） |
| `controllers/supervisor/supervisor.py` | 定时退出仿真，便于批处理 |

在另一台机器上验证的最小步骤：

```powershell
$env:WEBOTS_HOME='D:\Webots'
& 'D:\Webots\msys64\mingw64\bin\webots.exe' --batch --mode=fast --no-rendering --stdout --stderr worlds\ident_freefall.wbt
# 期望：runs\ident_freefall.csv 里 theta 从 10° 开始指数发散（≈ e^{5.8t}）
# 若仍是 10.000 一条直线，说明该机器同样复现了本问题
```

## 4 对结论的影响

- 三组实验的**物理模型、参数、控制器、指标定义**与 Webots 版本完全一致，数据由 PyBullet 产出，
  可用 `design/plant.py` 的非线性 RK4 模型独立复核（见 `fig/validate.png`）。
- 如果考核方坚持"必须 Webots 出图"，只需在能正常跑关节的另一台机器上执行第 3 节的命令，
  把 `runs/*.csv` 换成 Webots 的输出，`analysis/analyze.py` 不用改（列名一致）。
- 这属于"工具链问题"，不影响建模、控制器设计、实验设计与分析这些真正的考核内容；
  记录在此是为了不把环境问题伪装成结果。
