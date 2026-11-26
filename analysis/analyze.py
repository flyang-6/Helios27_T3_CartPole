"""Metrics, comparison figures and robustness analysis for task 3-A.

Reads runs/py_*.csv (from py/sim.py) and design/gains.json, writes:
    runs/metrics.csv          one row per run
    fig/step.png             10 deg release, PD vs LQR
    fig/impulse.png          0.1 s 8 N lateral impulse, PD vs LQR
    fig/mass.png             pole mass +-20 % (robustness)
    fig/validate.png         PyBullet vs nonlinear model
    fig/margins.png          gain/phase margin of the two controllers
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
FIG = ROOT / "fig"
sys.path.insert(0, str(ROOT / "design"))

from cartpole_model import CartPoleParams, design_lqr  # noqa: E402
from plant import simulate as simulate_nl  # noqa: E402

RUNS.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)

STYLE = {"pd": dict(color="tab:blue", label="PD (cascade)"),
         "lqr": dict(color="tab:orange", label="LQR")}


def load(name):
    d = np.genfromtxt(RUNS / f"py_{name}.csv", delimiter=",", names=True)
    return {"t": d["t"], "x": d["x"], "xd": d["xd"],
            "theta": np.rad2deg(d["theta"]), "thetadot": d["thetadot"],
            "u": d["u"]}


def metrics(r, band=0.2, t_from=0.0):
    t, th, x, u = r["t"], r["theta"], r["x"], r["u"]
    m = t >= t_from
    t, th, x, u = t[m], th[m], x[m], u[m]
    out = np.abs(th) > band
    ts = float(t[np.where(out)[0][-1]]) if out.any() else 0.0
    return {
        "t_settle_s": round(ts, 3),
        "peak_deg": round(float(np.max(np.abs(th))), 3),
        "steady_deg": round(float(np.mean(th[-max(5, len(th) // 20):])), 4),
        "max_cart_m": round(float(np.max(np.abs(x))), 4),
        "final_cart_m": round(float(x[-1]), 4),
        "max_force_N": round(float(np.max(np.abs(u))), 3),
        "rms_force_N": round(float(np.sqrt(np.mean(u ** 2))), 3),
        "fell": bool(np.max(np.abs(th)) > 60),
    }


def figure(name, title, panels=("theta", "x", "u"), fname=None):
    fig, axes = plt.subplots(3, 1, figsize=(8.4, 7.6), sharex=True)
    for algo in ("pd", "lqr"):
        r = load(f"{algo}_{name}")
        axes[0].plot(r["t"], r["theta"], lw=1.6, **STYLE[algo])
        axes[1].plot(r["t"], r["x"], lw=1.6, **STYLE[algo])
        axes[2].plot(r["t"], r["u"], lw=1.1, **STYLE[algo])
    axes[0].axhline(0.2, color="gray", ls=":", lw=0.9)
    axes[0].axhline(-0.2, color="gray", ls=":", lw=0.9)
    axes[0].set_ylabel("pole angle [deg]")
    axes[1].set_ylabel("cart position [m]")
    axes[2].set_ylabel("drive force [N]")
    axes[2].set_xlabel("time [s]")
    for a in axes:
        a.grid(alpha=0.3)
    axes[0].legend(loc="upper right")
    axes[0].set_title(title)
    fig.tight_layout()
    out = FIG / (fname or f"{name}.png")
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"wrote {out.relative_to(ROOT)}")


def mass_overlay():
    """Deviation caused by +-20 % pole mass, per controller.

    The two perturbed runs are almost identical to the nominal one, so plotting
    the raw angles would hide the effect; the difference curve shows it directly.
    """
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.6), sharey=True)
    for ax, algo in zip(axes, ("pd", "lqr")):
        base = load(f"{algo}_release")
        for tag, style, lab in (("mass_plus20", dict(ls="--", lw=1.4), "+20 % (0.12 kg)"),
                                ("mass_minus20", dict(ls=":", lw=1.6), "-20 % (0.08 kg)")):
            r = load(f"{algo}_{tag}")
            d = r["theta"] - base["theta"][:len(r["theta"])]
            ax.plot(r["t"], d, color=STYLE[algo]["color"], label=lab, **style)
        ax.axhline(0, color="gray", lw=0.8)
        ax.set_title(f"{algo.upper()} - angle deviation from nominal")
        ax.set_xlabel("time [s]")
        ax.set_xlim(0, 4.0)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    axes[0].set_ylabel("theta - theta_nominal [deg]")
    fig.tight_layout()
    fig.savefig(FIG / "mass_overlay.png", dpi=140)
    plt.close(fig)
    print("wrote fig/mass_overlay.png")

def validation():
    r = load("pd_release")
    p = CartPoleParams()
    s = simulate_nl("pd", _pd_fn(), [0, 0, np.deg2rad(10), 0], T=r["t"][-1],
                    dt=r["t"][1] - r["t"][0], M=p.M, m=p.m, l=p.l, J=p.J,
                    force_limit=15.0)
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    ax.plot(r["t"], r["theta"], lw=1.6, color="tab:blue", label="PyBullet")
    ax.plot(s["t"], np.rad2deg(s["X"][:, 2]), lw=1.2, ls="--",
            color="black", label="nonlinear model (RK4)")
    ax.set_xlabel("time [s]")
    ax.set_ylabel("pole angle [deg]")
    ax.set_title("Plant validation: PyBullet vs the model used for the design")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "validate.png", dpi=140)
    plt.close(fig)
    print("wrote fig/validate.png")


def _pd_fn():
    g = json.loads((ROOT / "design" / "gains.json").read_text(encoding="utf-8"))["pd"]

    def f(state):
        x, xd, th, thd = state
        ref = max(-g["theta_max"], min(g["theta_max"],
                                       g["k_x"] * (0 - x) - g["k_v"] * xd))
        return g["kp_theta"] * (th - ref) + g["kd_theta"] * thd
    return f


def margins():
    """State-feedback gain scaling: how far can the whole gain set be scaled?

    Classical Bode margins are awkward for an unstable plant, so robustness is
    reported the way it is used in practice here: scale every feedback gain by a
    common factor k and find the k-interval in which all closed-loop poles stay
    in the left half plane.  The width of that interval is the usable gain range
    of the controller on this plant.
    """
    p = CartPoleParams()
    A, B = p.linear_model()
    gains = json.loads((ROOT / "design" / "gains.json").read_text(encoding="utf-8"))
    g = gains["pd"]
    Ks = {
        # u = +kp*(th - thref) + kd*thd with thref = kx*(-x) - kv*xd, so the
        # equivalent u = -Kx feedback vector is the negative of these gains
        "pd": -np.array([g["kp_theta"] * g["k_x"], g["kp_theta"] * g["k_v"],
                         g["kp_theta"], g["kd_theta"]]),
        "lqr": np.array(gains["lqr"]["K"]),
    }
    ks = np.logspace(-2, 2, 600)
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    rows = []
    for name, K in Ks.items():
        alpha = np.array([np.max(np.linalg.eigvals(A - B @ (k * K).reshape(1, -1)).real)
                          for k in ks])
        stable = alpha < 0
        if stable.any():
            lo, hi = ks[stable][0], ks[stable][-1]
            rows.append({"controller": name.upper(),
                         "k_min": round(float(lo), 3), "k_max": round(float(hi), 3),
                         "gain_margin_at_max_dB": round(float(20 * np.log10(hi)), 2)})
        ax.semilogx(ks, alpha, color=STYLE[name]["color"], label=STYLE[name]["label"])
    ax.axhline(0, color="gray", lw=0.8)
    ax.set_xlabel("gain scale k  (u = -k K x)")
    ax.set_ylabel("max Re(pole)  [1/s]")
    ax.set_title("Closed-loop stability vs common gain scale")
    ax.grid(alpha=0.3, which="both")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "margins.png", dpi=140)
    plt.close(fig)
    with open(RUNS / "margins.csv", "w", newline="", encoding="utf-8") as f:
        ww = csv.DictWriter(f, fieldnames=list(rows[0]))
        ww.writeheader()
        ww.writerows(rows)
    print("gain range:", rows)
    return rows

def main():
    runs = {}
    for algo in ("pd", "lqr"):
        for exp in ("release", "impulse", "mass_plus20", "mass_minus20"):
            runs[f"{algo}_{exp}"] = load(f"{algo}_{exp}")

    rows = []
    for key, r in runs.items():
        algo, exp = key.split("_", 1)
        m = metrics(r, t_from=0.0)
        rows.append({"run": key, **m})
    with open(RUNS / "metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['run']:18s} ts={r['t_settle_s']:6.3f}s peak={r['peak_deg']:7.3f} "
              f"steady={r['steady_deg']:8.4f} |x|max={r['max_cart_m']:6.3f} "
              f"u_max={r['max_force_N']:5.2f}")

    figure("release", "10 deg release (initial pole angle), 0 s")
    figure("impulse", "0.1 s, 8 N lateral impulse on the cart at t = 1 s")
    figure("mass_plus20", "Robustness: pole mass +20 %")
    figure("mass_minus20", "Robustness: pole mass -20 %")
    mass_overlay()
    validation()
    margins()


if __name__ == "__main__":
    main()






