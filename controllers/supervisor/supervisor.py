"""Supervisor: ends batch runs, and (optionally) logs a DEF node's pose.

controllerArgs: ["<t_end>", "<DEF name, optional>", "<log period s, optional>"]

Behaviour depends on the simulation mode on purpose:

* head-less batch runs (`--batch --mode=fast`, mode == SIMULATION_MODE_FAST)
  stop at t_end via simulationQuit(), so a run always terminates and the CSV is
  closed -- this is what tools/run_experiments.py relies on;
* interactive GUI runs (realtime) keep running instead.  Calling
  simulationQuit() in the GUI *closes Webots itself*, which looks exactly like
  "the app crashed" -- that is what happened when these worlds were opened by
  hand in the GUI.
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

    writer = handle = None
    if node is not None:
        path = r"D:\T3_Sim\runs\pose_" + DEF_NAME + ".csv"
        handle = open(path, "w", newline="", encoding="utf-8")
        writer = csv.writer(handle)
        writer.writerow(["t", "x", "y", "z", "com_x", "com_y", "com_z",
                         "qx", "qy", "qz", "qw"])

    last_pose = -1.0
    last_msg = -10.0
    while robot.step(timestep) != -1:
        t = robot.getTime()
        if node is not None and t - last_pose >= PERIOD:
            writer.writerow([round(t, 4)] + [round(v, 6) for v in node.getPosition()] +
                            [round(v, 6) for v in node.getCenterOfMass()] +
                            [round(v, 6) for v in node.getOrientation()])
            handle.flush()
            last_pose = t
        if t >= T_END:
            if robot.simulation_mode == Supervisor.SIMULATION_MODE_FAST:
                print(f"[supervisor] t={t:.3f} s -> quit (batch mode)")
                robot.simulationQuit(0)
                break
            if t - last_msg >= 1.0:
                print(f"[supervisor] t={t:.3f} s  GUI 模式不自动退出，按工具栏 ⏸ 自己停")
                last_msg = t
    if handle:
        handle.close()


if __name__ == "__main__":
    main()
