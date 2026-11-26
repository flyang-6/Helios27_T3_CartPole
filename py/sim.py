"""PyBullet cart-pole: PD vs LQR, three experiments, CSV logging, optional video.

Plant
-----
Built from two free rigid bodies plus two constraints (this is the variant that
behaves correctly with this PyBullet build; a URDF multibody with a fixed base
keeps its prismatic joint locked):
    cart 0.5 kg, box 0.30 x 0.18 x 0.10
    pole 0.1 kg, rod 0.50 m long, CoM 0.25 m above the pivot
    prismatic constraint cart <-> world along X
    revolute  constraint cart <-> pole about Y  (0 rad = upright, + = lean to +X)

The state read back is [x, xdot, theta, thetadot], exactly the model in
design/cartpole_model.py, so the same PD/LQR gains apply unchanged.

Usage:
    python sim.py                  # every experiment, CSV only
    python sim.py --video          # also record demo mp4 files
    python sim.py --only pd_release
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pybullet as p

HERE = Path(__file__).parent
ROOT = HERE.parent
CSV_DIR = ROOT / "runs"

URDF = HERE / "cartpole.urdf"

DT = 0.0025          # physics step [s] (400 Hz)
CTRL_DECIM = 2       # controller at 200 Hz
SIM_TIME = 8.0
RAIL = 0.95


def _urdf_for_mass(mass: float) -> Path:
    """Write a URDF variant with a scaled pole mass (for the +-20 % runs)."""
    if abs(mass - 0.1) < 1e-9:
        return URDF
    k = mass / 0.1
    txt = URDF.read_text(encoding="utf-8")
    txt = txt.replace('<mass value="0.1"/>', f'<mass value="{mass:g}"/>')
    txt = txt.replace('ixx="0.00208333" ixy="0" ixz="0" iyy="0.00208333" iyz="0" izz="0.0000096"',
                      f'ixx="{0.00208333 * k:.8f}" ixy="0" ixz="0" '
                      f'iyy="{0.00208333 * k:.8f}" iyz="0" izz="{0.0000096 * k:.8f}"')
    out = HERE / f"cartpole_m{mass:g}.urdf"
    out.write_text(txt, encoding="utf-8")
    return out


def load_gains():
    return json.loads((ROOT / "design" / "gains.json").read_text(encoding="utf-8"))


class PD:
    def __init__(self, g):
        self.g = g

    def __call__(self, s):
        x, xd, th, thd = s
        g = self.g
        ref = max(-g["theta_max"], min(g["theta_max"],
                                       g["k_x"] * (0 - x) - g["k_v"] * xd))
        return g["kp_theta"] * (th - ref) + g["kd_theta"] * thd


class LQR:
    def __init__(self, K):
        self.K = np.asarray(K, dtype=float)

    def __call__(self, s):
        return float(-self.K @ np.asarray(s, dtype=float))


CONTROLLERS = {
    "pd": lambda g: PD(g["pd"]),
    "lqr": lambda g: LQR(g["lqr"]["K"]),
}


class World:
    """Cart on a prismatic constraint + pole on the URDF revolute joint."""

    def __init__(self, pole_mass=0.1, gui=False):
        self.cid = p.connect(p.GUI if gui else p.DIRECT)
        p.setGravity(0, 0, -9.81, physicsClientId=self.cid)
        p.setTimeStep(DT, physicsClientId=self.cid)
        urdf = _urdf_for_mass(pole_mass)
        self.robot = p.loadURDF(str(urdf), useFixedBase=False,
                                basePosition=[0, 0, 0.06],
                                physicsClientId=self.cid)
        # make the hinge passive: PyBullet otherwise holds every joint with a
        # default velocity motor at zero speed
        p.setJointMotorControl2(self.robot, 0, p.VELOCITY_CONTROL,
                                targetVelocity=0, force=0,
                                physicsClientId=self.cid)

        # static visuals only: floor + rail
        floor_vs = p.createVisualShape(p.GEOM_BOX, halfExtents=[3, 1, 0.01],
                                       rgbaColor=[0.55, 0.57, 0.6, 1],
                                       physicsClientId=self.cid)
        p.createMultiBody(baseMass=0, baseCollisionShapeIndex=-1,
                          baseVisualShapeIndex=floor_vs,
                          basePosition=[0, 0, -0.02], physicsClientId=self.cid)
        self.rail = p.createConstraint(
            self.robot, -1, -1, -1, p.JOINT_PRISMATIC, [1, 0, 0],
            [0, 0, 0.06], [0, 0, 0.06], physicsClientId=self.cid)

    def state(self):
        pos, orn = p.getBasePositionAndOrientation(self.robot, physicsClientId=self.cid)
        vel, _ = p.getBaseVelocity(self.robot, physicsClientId=self.cid)
        js = p.getJointState(self.robot, 0, physicsClientId=self.cid)
        return [float(pos[0]), float(vel[0]), float(js[0]), float(js[1])]

    def set_pole_angle(self, deg):
        p.resetJointState(self.robot, 0, np.deg2rad(deg), 0.0,
                          physicsClientId=self.cid)

    def apply_force(self, f):
        # push through the cart centre of mass, expressed in the body frame, so
        # the force never creates a spurious torque as the cart travels
        p.applyExternalForce(self.robot, -1, [f, 0, 0], [0, 0, 0],
                             p.LINK_FRAME, physicsClientId=self.cid)

    def disconnect(self):
        p.disconnect(physicsClientId=self.cid)


def render(world, width=640, height=360):
    view = p.computeViewMatrixFromYawPitchRoll(
        cameraTargetPosition=[0, 0, 0.32], distance=1.35, yaw=-90,
        pitch=-6, roll=0, upAxisIndex=2, physicsClientId=world.cid)
    proj = p.computeProjectionMatrixFOV(fov=45, aspect=width / height,
                                        nearVal=0.1, farVal=10)
    _, _, rgba, _, _ = p.getCameraImage(
        width, height, view, proj, physicsClientId=world.cid,
        renderer=p.ER_TINY_RENDERER)
    return np.reshape(rgba, (height, width, 4))[:, :, :3].astype(np.uint8)


def run(algo, x0_deg=0.0, pole_mass=0.1, impulse=None, sim_time=SIM_TIME,
        frame_every=None, gui=False):
    gains = load_gains()
    ctrl = CONTROLLERS[algo](gains)
    flim = gains["force_limit"]
    w = World(pole_mass=pole_mass, gui=gui)
    if x0_deg:
        w.set_pole_angle(x0_deg)

    n = int(round(sim_time / DT))
    t = np.zeros(n)
    X = np.zeros((n, 4))
    U = np.zeros(n)
    images = []

    for i in range(n):
        s = w.state()
        t[i] = i * DT
        X[i] = s
        u = 0.0 if (i % CTRL_DECIM) else float(ctrl(s))
        u = float(np.clip(u, -flim, flim))
        if impulse is not None:
            t0, dur, f = impulse
            if t0 <= t[i] < t0 + dur:
                u = float(np.clip(u + f, -flim, flim))
        if abs(s[0]) > RAIL and np.sign(u) == np.sign(s[0]):
            u = 0.0
        U[i] = u
        w.apply_force(u)
        p.stepSimulation(physicsClientId=w.cid)
        if frame_every and i % frame_every == 0:
            images.append(render(w))
        if abs(s[2]) > 1.2:
            t, X, U = t[:i + 1], X[:i + 1], U[:i + 1]
            break

    w.disconnect()
    return {"t": t, "X": X, "u": U, "images": images}


def save_csv(path: Path, res):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t", "x", "xd", "theta", "thetadot", "u"])
        for i in range(len(res["t"])):
            w.writerow([round(float(res["t"][i]), 4)] +
                       [round(float(v), 6) for v in res["X"][i]] +
                       [round(float(res["u"][i]), 4)])
    print(f"  -> {path.name} ({len(res['t'])} samples)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--video", action="store_true")
    args = ap.parse_args()
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    experiments = []
    for algo in ("pd", "lqr"):
        experiments.append((f"{algo}_release", dict(algo=algo, x0_deg=10.0)))
        experiments.append((f"{algo}_impulse", dict(algo=algo, x0_deg=0.0,
                                                    impulse=(1.0, 0.1, 8.0))))
        for sign, k in (("plus20", 1.2), ("minus20", 0.8)):
            experiments.append((f"{algo}_mass_{sign}",
                                dict(algo=algo, x0_deg=10.0, pole_mass=0.1 * k)))

    for name, kw in experiments:
        if args.only and name != args.only:
            continue
        print(f"[sim] {name}")
        save_csv(CSV_DIR / f"py_{name}.csv", run(**kw))

    if args.video:
        import imageio.v2 as imageio
        for name, kw in (("pd_release", dict(algo="pd", x0_deg=10.0)),
                         ("lqr_release", dict(algo="lqr", x0_deg=10.0)),
                         ("pd_impulse", dict(algo="pd", x0_deg=0.0,
                                             impulse=(1.0, 0.1, 8.0)))):
            res = run(frame_every=8, sim_time=4.0, **kw)
            if res["images"]:
                out = CSV_DIR / f"demo_{name}.mp4"
                imageio.mimsave(out, res["images"], fps=25, macro_block_size=1)
                print(f"  -> {out.name} ({len(res['images'])} frames)")


if __name__ == "__main__":
    sys.exit(main())









