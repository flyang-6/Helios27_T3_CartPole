"""Supervisor used for plant checks: ends the run and logs a DEF node's pose.

controllerArgs: ["<t_end>", "<DEF name>", "<log period s>"]
Writes to runs/<DEF name>_pose.csv
"""

import csv
import sys

from controller import Supervisor

T_END = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
DEF_NAME = sys.argv[2] if len(sys.argv) > 2 else ""
PERIOD = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1


def main():
    robot = Supervisor()
    timestep = int(robot.getBasicTimeStep())
    node = robot.getFromDef(DEF_NAME) if DEF_NAME else None
    path = r"D:\T3_Sim\runs\pose_" + (DEF_NAME or "none") + ".csv"
    f = open(path, "w", newline="", encoding="utf-8")
    w = csv.writer(f)
    w.writerow(["t", "x", "y", "z", "com_x", "com_y", "com_z",
                "qx", "qy", "qz", "qw"])
    last = -1.0
    printed = False
    while robot.step(timestep) != -1:
        t = robot.getTime()

        if node is not None and t - last >= PERIOD:
            p = node.getPosition()
            c = node.getCenterOfMass()
            o = node.getOrientation()
            w.writerow([round(t, 4)] + [round(v, 6) for v in p] +
                       [round(v, 6) for v in c] + [round(v, 6) for v in o])
            f.flush()
            last = t
        if t >= T_END:
            print(f"[supervisor] t={t:.3f} s -> quit")
            robot.simulationQuit(0)
            break
    f.close()


if __name__ == "__main__":
    main()


