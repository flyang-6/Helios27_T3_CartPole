"""Select PD and LQR gains on the nonlinear plant, save gains.json, plot.

Run:  python run_design.py
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cartpole_model import CartPoleParams, design_lqr, step_metrics
from plant import simulate

OUT = Path(__file__).parent
PHYS = dict(M=0.5, m=0.1, l=0.25, J=0.0020833)   # J about CoM (uniform rod)
FORCE_LIMIT = 15.0


class PDController:
    """Cascade PD: angle loop (inner) + cart position loop (outer)."""

    def __init__(self, kp, kd, kx, kv, theta_max=0.12):
        self.kp, self.kd, self.kx, self.kv, self.theta_max = kp, kd, kx, kv, theta_max

    def __call__(self, state):
        x, xd, th, thd = state
        th_ref = float(np.clip(self.kx * (0.0 - x) - self.kv * xd,
                               -self.theta_max, self.theta_max))
        return self.kp * (th - th_ref) + self.kd * thd

    def as_dict(self):
        return dict(kp_theta=self.kp, kd_theta=self.kd, k_x=self.kx, k_v=self.kv,
                    theta_max=self.theta_max, force_limit=FORCE_LIMIT)


def evaluate(controller, gains, x0, impulse=None, T=8.0, **phys):
    s = simulate(controller, gains, x0, T=T, impulse=impulse, force_limit=FORCE_LIMIT, **phys)
    deg = np.rad2deg(s["X"][:, 2])
    m = step_metrics(s["t"], deg)
    m["max_cart"] = float(np.nanmax(np.abs(s["X"][:, 0])))
    m["max_force"] = float(np.nanmax(np.abs(s["u"])))
    m["fell"] = s["fell"]
    return m, s


def main():
    p = CartPoleParams()
    x0 = [0.0, 0.0, np.deg2rad(10.0), 0.0]

    print("== PD grid ==")
    pd_rows = []
    for kp in (25.0, 35.0, 45.0, 60.0):
        for kd in (3.0, 5.0, 7.0, 9.0):
            for kx in (0.08, 0.12, 0.16):
                for kv in (0.25, 0.40, 0.55):
                    c = PDController(kp, kd, kx, kv)
                    m, _ = evaluate("pd", c, x0, **PHYS)
                    if m["fell"] or not np.isfinite(m["t_settle"]):
                        continue
                    pd_rows.append(dict(kp=kp, kd=kd, kx=kx, kv=kv, **{f"m_{k}": v for k, v in m.items()}))
    pd_rows.sort(key=lambda r: (r["m_t_settle"], r["m_max_force"]))
    for r in pd_rows[:6]:
        print(f"kp={r['kp']:5.1f} kd={r['kd']:4.1f} kx={r['kx']:.2f} kv={r['kv']:.2f} "
              f"ts={r['m_t_settle']:.3f}s u={r['m_max_force']:5.1f}N x={r['m_max_cart']:.2f}m")

    print("\n== LQR grid ==")
    lqr_rows = []
    for qx in (5.0, 20.0, 50.0, 100.0):
        for qt in (300.0, 600.0, 1200.0):
            for r in (0.05, 0.1, 0.2, 0.5):
                K = design_lqr(p, [qx, 0.5, qt, 1.0], r)
                m, _ = evaluate("lqr", K, x0, **PHYS)
                if m["fell"] or not np.isfinite(m["t_settle"]):
                    continue
                lqr_rows.append(dict(qx=qx, qt=qt, r=r, K=K.tolist(),
                                     **{f"m_{k}": v for k, v in m.items()}))
    lqr_rows.sort(key=lambda r: (r["m_t_settle"], r["m_max_force"]))
    for r in lqr_rows[:6]:
        print(f"qx={r['qx']:5.1f} qt={r['qt']:5.1f} r={r['r']:.2f} K={np.round(r['K'],3)} "
              f"ts={r['m_t_settle']:.3f}s u={r['m_max_force']:5.1f}N x={r['m_max_cart']:.2f}m")

    # Fair comparison: both controllers must stay under the same force budget
    # (85 % of the 15 N actuator limit) so that the settling time difference is
    # not just "the LQR saturated harder".
    U_CAP = 11.0
    pd_rows = [r for r in pd_rows if r["m_max_force"] <= U_CAP and r["m_max_cart"] <= 0.35]
    lqr_rows = [r for r in lqr_rows if r["m_max_force"] <= U_CAP and r["m_max_cart"] <= 0.35]
    pd_rows.sort(key=lambda r: (r["m_t_settle"], r["m_max_force"]))
    lqr_rows.sort(key=lambda r: (r["m_t_settle"], r["m_max_force"]))

    print(f"\n== selected (force <= {U_CAP} N) ==")
    r = pd_rows[0]
    print(f"PD  kp={r['kp']:5.1f} kd={r['kd']:4.1f} kx={r['kx']:.2f} kv={r['kv']:.2f} "
          f"ts={r['m_t_settle']:.3f}s u={r['m_max_force']:5.1f}N x={r['m_max_cart']:.2f}m")
    r = lqr_rows[0]
    print(f"LQR qx={r['qx']:5.1f} qt={r['qt']:5.1f} r={r['r']:.2f} K={np.round(r['K'],3)} "
          f"ts={r['m_t_settle']:.3f}s u={r['m_max_force']:5.1f}N x={r['m_max_cart']:.2f}m")

    best_pd = pd_rows[0]
    best_lqr = lqr_rows[0]
    pd_c = PDController(best_pd["kp"], best_pd["kd"], best_pd["kx"], best_pd["kv"])
    K = np.array(best_lqr["K"])

    gains = {
        "params": asdict(p),
        "force_limit": FORCE_LIMIT,
        "pd": pd_c.as_dict(),
        "lqr": {"K": K.tolist(), "Q": [best_lqr["qx"], 0.5, best_lqr["qt"], 1.0],
                "R": best_lqr["r"]},
        "phys_webots": PHYS,
    }
    (OUT / "gains_model.json").write_text(json.dumps(gains, indent=2), encoding="utf-8")
    print("\nwrote gains_model.json (design-stage gains, before simulator tuning)")

    # ---------------- plots: three experiments, both controllers ----------
    experiments = [
        ("release_10deg", x0, None, "10 deg release"),
        ("impulse_0.1s_8N", [0, 0, 0, 0], (1.0, 0.1, 8.0), "0.1 s lateral impulse (8 N)"),
    ]
    fig, axes = plt.subplots(3, 2, figsize=(13, 9), sharex="col")
    for col, (name, x_init, imp, title) in enumerate(experiments):
        for ctrl, label, color in (("pd", "PD (cascade)", "tab:blue"), ("lqr", "LQR", "tab:orange")):
            g = pd_c if ctrl == "pd" else K
            m, s = evaluate(ctrl, g, x_init, impulse=imp, T=6.0, **PHYS)
            t, X, u = s["t"], s["X"], s["u"]
            axes[0, col].plot(t, np.rad2deg(X[:, 2]), color=color, label=f"{label}")
            axes[1, col].plot(t, X[:, 0], color=color)
            axes[2, col].plot(t, u, color=color)
            print(f"{name:18s} {ctrl}: ts={m['t_settle']:.2f}s peak={m['peak_deg']:.2f}deg "
                  f"u_max={m['max_force']:.1f}N x_max={m['max_cart']:.2f}m")
        axes[0, col].set_title(title)
        axes[0, col].set_ylabel("pole angle [deg]")
        axes[1, col].set_ylabel("cart position [m]")
        axes[2, col].set_ylabel("force [N]")
        axes[2, col].set_xlabel("time [s]")
        axes[0, col].legend()
        axes[0, col].grid(alpha=.3); axes[1, col].grid(alpha=.3); axes[2, col].grid(alpha=.3)
    fig.suptitle("Nonlinear cart-pole, PD vs LQR (design stage)")
    fig.tight_layout()
    fig.savefig(OUT / "design_compare.png", dpi=130)
    print("wrote design_compare.png")


if __name__ == "__main__":
    main()
