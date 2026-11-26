"""Tune PD and LQR gains on the PyBullet plant itself.

The linear model in design/cartpole_model.py gives the starting point and the
LQR structure; the final gains are re-tuned against the simulated plant because
the constraint-based rail has a small compliance that the ideal model does not
have.  Prints a ranked table and writes design/gains_py.json (the simulator's
gain file).
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "design"))

import sim  # noqa: E402
from cartpole_model import CartPoleParams, design_lqr  # noqa: E402
from plant import simulate as simulate_nl  # noqa: E402

U_CAP = 11.0
X_CAP = 0.40


def evaluate(ctrl, x0_deg=10.0, **kw):
    """Run one candidate controller and return its metrics."""
    old = sim.load_gains
    gains = json.loads((ROOT / "design" / "gains.json").read_text(encoding="utf-8"))
    gains = dict(gains)
    if isinstance(ctrl, dict):
        gains["pd"] = ctrl
    else:
        gains["lqr"] = {"K": list(map(float, ctrl))}
    sim.load_gains = lambda: gains
    try:
        res = sim.run("pd" if isinstance(ctrl, dict) else "lqr", x0_deg=x0_deg, **kw)
    finally:
        sim.load_gains = old
    th = np.rad2deg(res["X"][:, 2])
    t = res["t"]
    out = np.abs(th) > 0.2
    ts = float(t[np.where(out)[0][-1]]) if out.any() else 0.0
    return {
        "ts": ts,
        "peak": float(np.max(np.abs(th))),
        "umax": float(np.max(np.abs(res["u"]))),
        "xmax": float(np.max(np.abs(res["X"][:, 0]))),
        "fell": bool(np.max(np.abs(th)) > 60),
    }


def main():
    print("== PD grid on the PyBullet plant ==")
    rows = []
    for kp, kd, kx, kv in itertools.product((30, 45, 60, 80), (6, 9, 12, 15),
                                            (0.06, 0.10, 0.15), (0.25, 0.40, 0.60)):
        g = dict(kp_theta=float(kp), kd_theta=float(kd), k_x=float(kx),
                 k_v=float(kv), theta_max=0.12, force_limit=15.0)
        m = evaluate(g)
        if m["fell"] or m["umax"] > U_CAP or m["xmax"] > X_CAP:
            continue
        rows.append((m["ts"], m["umax"], dict(g), m))
    rows.sort(key=lambda r: (r[0], r[1]))
    for ts, u, g, m in rows[:5]:
        print(f"ks={g['kp_theta']:.0f} kd={g['kd_theta']:.0f} kx={g['k_x']:.2f} "
              f"kv={g['k_v']:.2f} -> ts={ts:.3f}s u={u:.1f}N x={m['xmax']:.2f}m")
    best_pd = rows[0][2]

    print("\n== LQR grid on the PyBullet plant ==")
    p = CartPoleParams()
    rows = []
    for qx, qt, r in itertools.product((5.0, 20.0, 50.0, 100.0),
                                       (150.0, 300.0, 600.0, 1200.0),
                                       (0.05, 0.1, 0.3, 0.8)):
        K = design_lqr(p, [qx, 0.5, qt, 1.0], r)
        m = evaluate(K)
        if m["fell"] or m["umax"] > U_CAP or m["xmax"] > X_CAP:
            continue
        rows.append((m["ts"], m["umax"], K, m, qx, qt, r))
    rows.sort(key=lambda x: (x[0], x[1]))
    for ts, u, K, m, qx, qt, r in rows[:5]:
        print(f"qx={qx:5.1f} qt={qt:6.1f} R={r:.2f} K={np.round(K, 2)} "
              f"-> ts={ts:.3f}s u={u:.1f}N x={m['xmax']:.2f}m")
    best = rows[0]

    out = {
        "params": {"M": 0.5, "m": 0.1, "l": 0.25, "J": 0.0020833},
        "force_limit": 15.0,
        "pd": best_pd,
        "lqr": {"K": [float(v) for v in best[2]],
                "Q": [best[4], 0.5, best[5], 1.0], "R": best[6]},
        "note": "tuned on the PyBullet plant, seeded by the linear model",
    }
    text = json.dumps(out, indent=2)
    (ROOT / "design" / "gains.json").write_text(text, encoding="utf-8")
    (ROOT / "design" / "gains_py.json").write_text(text, encoding="utf-8")
    print("\nwrote design/gains.json (tuned, used by the simulator) "
          "and design/gains_py.json")


if __name__ == "__main__":
    main()
