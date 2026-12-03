"""PD / LQR balance controller for the Webots cart-pole.

controllerArgs in the .wbt file:
    ["<algo: pd|lqr|off|const>", "<csv path>", "<impulse force N>",
     "<impulse start s>", "<impulse dur s>", "<const force N>"]

Conventions
-----------
    theta > 0  : pole leaning towards +x (after SIGN_THETA correction)
    u > 0      : force on the cart towards +x
The joint sensor follows the right-hand rule about +z, so a pole leaning to +x
reads a negative joint angle; SIGN_THETA fixes that once, here.

The CSV is written incrementally: the supervisor can quit the simulation at any
time and the data collected so far is still on disk.
"""

import csv
import math
import json
import sys

from controller import Robot

TIME_STEP = 5            # ms -> 200 Hz control loop
GAINS_PATH = "D:/T3_Sim/design/gains.json"

SIGN_THETA = 1.0         # hinge about +Y: positive angle = pole leaning to +x
SIGN_FORCE = 1.0         # positive command pushes the cart to +x


def load_gains():
    with open(GAINS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class PDController:
    def __init__(self, g):
        self.g = g

    def __call__(self, state):
        x, xd, th, thd = state
        g = self.g
        th_ref = max(-g["theta_max"], min(g["theta_max"],
                                          g["k_x"] * (0.0 - x) - g["k_v"] * xd))
        return g["kp_theta"] * (th - th_ref) + g["kd_theta"] * thd


class LQRController:
    def __init__(self, K):
        self.K = K

    def __call__(self, state):
        return -(self.K[0] * state[0] + self.K[1] * state[1]
                 + self.K[2] * state[2] + self.K[3] * state[3])


def main():
    args = sys.argv[1:]
    algo = args[0] if len(args) > 0 else "pd"
    csv_path = args[1] if len(args) > 1 else "D:/T3_Sim/runs/run.csv"
    f_imp = float(args[2]) if len(args) > 2 else 0.0
    t_imp = float(args[3]) if len(args) > 3 else 1.0
    dur_imp = float(args[4]) if len(args) > 4 else 0.1
    const_force = float(args[5]) if len(args) > 5 else 0.0

    gains = load_gains()
    if algo == "lqr":
        ctrl = LQRController(gains["lqr"]["K"])
    elif algo == "pd":
        ctrl = PDController(gains["pd"])
    else:
        ctrl = None            # "off" / "const": open-loop plant identification
    force_limit = gains["force_limit"]
    dt = TIME_STEP / 1000.0

    robot = Robot()
    motor = None if algo == "nomotor" else robot.getDevice("cart_motor")
    cart_ps = robot.getDevice("cart_ps")
    pole_ps = robot.getDevice("pole_ps")
    gyro = robot.getDevice("pole_gyro")

    # force mode: the motor is switched by setForce() each step (see Webots force_control example).
    # No force feedback: the motor's parent Solid is the static Robot, so the API would warn.
    if cart_ps: cart_ps.enable(TIME_STEP)
    if pole_ps:
        pole_ps.enable(TIME_STEP)
    if gyro:
        gyro.enable(TIME_STEP)

    t = 0.0
    x_prev = cart_ps.getValue() if cart_ps else 0.0
    f = open(csv_path, "w", newline="", encoding="utf-8")
    w = csv.writer(f)
    w.writerow(["t", "x", "xd", "theta", "thetadot", "u"])
    rows = 0

    while robot.step(TIME_STEP) != -1:
        t += dt
        x = SIGN_FORCE * (cart_ps.getValue() if cart_ps else 0.0)
        th = SIGN_THETA * (pole_ps.getValue() if pole_ps else 0.0)
        thd = SIGN_THETA * (gyro.getValues()[1] if gyro else 0.0)
        xd = 0.0 if rows == 0 else (x - x_prev) / dt
        x_prev = x

        u = 0.0 if ctrl is None else float(ctrl([x, xd, th, thd]))
        if algo == "const":
            u = const_force
        u = max(-force_limit, min(force_limit, u))
        if f_imp and t_imp <= t < t_imp + dur_imp:
            u = max(-force_limit, min(force_limit, u + f_imp))

        if motor: motor.setForce(SIGN_FORCE * u)
        w.writerow([round(t, 4), round(x, 6), round(xd, 6),
                    round(th, 6), round(thd, 6), round(u, 4)])
        rows += 1
        if rows % 20 == 0:
            f.flush()

        if abs(th) > 1.6:                      # 90 度以上 = 已经倒了，结束本次记录
            print(f"[balance] 摆角 {math.degrees(th):.0f} 度，判定失稳，结束本次运行")
            break

        # one status line per simulated second: makes the Console readable while
        # learning / demoing, negligible cost in batch runs
        if rows % 200 == 0:
            print(f"[balance] {algo} t={t:5.2f}s  theta={math.degrees(th):7.2f}deg  "
                  f"x={x:7.3f}m  u={u:6.2f}N", flush=True)

    f.flush()
    f.close()
    print(f"[balance] {algo}: {rows} samples -> {csv_path}")


if __name__ == "__main__":
    main()







