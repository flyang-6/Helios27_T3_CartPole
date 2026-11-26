"""Cart-pole model, PD/LQR gain design and linear closed-loop verification.

Physical convention
-------------------
* x      : cart position [m], positive to the right
* theta  : pole angle [rad], 0 = upright, positive = leaning to +x
* u      : horizontal force applied on the cart [N]
* The pole is modelled as a point mass m at distance l above the pivot
  (inertia about the pivot J = m*l^2, i.e. J_about_com = 0).

Linear model around the upright equilibrium
-------------------------------------------
(M+m) xdd + m*l*thetadd = u
m*l*xdd  + (J + m*l^2)*thetadd - m*g*l*theta = 0

Eliminating thetadd (J = m*l^2 gives the textbook cart-pole):
    xdd     = (u - m*g*theta) / M
    thetadd = (g*(M+m)/(M*l))*theta - u/(M*l)

The Webots rigid bodies are configured to reproduce exactly this model, see
docs/02_model.md.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
from scipy.linalg import solve_continuous_are

G = 9.81


@dataclass
class CartPoleParams:
    M: float = 0.50   # cart (chassis + wheels) mass [kg]
    m: float = 0.10   # pole mass [kg]
    l: float = 0.25   # pivot -> pole centre of mass [m]
    J: float = 0.0020833  # pole inertia about its CoM (uniform rod, L=0.5 m)
    g: float = G

    def linear_model(self) -> tuple[np.ndarray, np.ndarray]:
        M, m, l, J, g = self.M, self.m, self.l, self.J, self.g
        D0 = J * (M + m) + m * l * l * M
        A = np.array(
            [
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, -m * m * g * l * l / D0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
                [0.0, 0.0, m * g * l * (M + m) / D0, 0.0],
            ]
        )
        B = np.array([[0.0],
                      [1.0 / (M + m) + m * m * l * l / ((M + m) * D0)],
                      [0.0],
                      [-m * l / D0]])
        return A, B


# --------------------------------------------------------------------------
# controllers
# --------------------------------------------------------------------------
def design_lqr(p: CartPoleParams, q, r: float) -> np.ndarray:
    """Continuous-time LQR: minimise J = int(x'Qx + u'Ru) dt."""
    A, B = p.linear_model()
    P = solve_continuous_are(A, B, np.diag(q), np.array([[r]]))
    return np.linalg.solve(np.array([[r]]), B.T @ P).ravel()


def design_pd() -> dict:
    """Cascade PD (angle loop inside, cart-position loop outside).

    u = kp_theta*(theta - theta_ref) + kd_theta*thetadot
    theta_ref = clip(k_x*(x_ref - x) - k_v*xdot, +-theta_max)
    """
    return {
        "kp_theta": 42.0,
        "kd_theta": 5.5,
        "k_x": 0.11,
        "k_v": 0.38,
        "theta_max": 0.12,     # rad, max "lean" used to drive the cart back
        "force_limit": 15.0,
    }


def pd_force(gains: dict, state) -> float:
    x, xdot, theta, thetadot = state
    theta_ref = float(np.clip(gains["k_x"] * (0.0 - x) - gains["k_v"] * xdot,
                              -gains["theta_max"], gains["theta_max"]))
    u = gains["kp_theta"] * (theta - theta_ref) + gains["kd_theta"] * thetadot
    return float(np.clip(u, -gains["force_limit"], gains["force_limit"]))


def lqr_force(K, state) -> float:
    return float(-np.asarray(K) @ np.asarray(state, dtype=float))


# --------------------------------------------------------------------------
# simulation of the linear model
# --------------------------------------------------------------------------
def simulate(controller: str, p: CartPoleParams, gains, x0, T=8.0, dt=0.002,
             impulse=None, force_limit=15.0):
    """Euler-integrate the linear model in closed loop.

    impulse = (t_start, duration, force_N): external horizontal force on cart.
    """
    A, B = p.linear_model()
    Bv = B.ravel()
    n = int(T / dt)
    x = np.asarray(x0, dtype=float).copy()
    t = np.arange(n) * dt
    X = np.full((n, 4), np.nan)
    U = np.zeros(n)
    fell = False
    for i in range(n):
        if controller == "lqr":
            u = lqr_force(gains, x)
        else:
            u = pd_force(gains, x)
        u = float(np.clip(u, -force_limit, force_limit))
        if impulse is not None:
            t0, dur, f = impulse
            if t0 <= t[i] < t0 + dur:
                u += f
                u = float(np.clip(u, -force_limit, force_limit))
        X[i] = x
        U[i] = u
        x = x + dt * (A @ x + Bv * u)
        if abs(x[2]) > np.deg2rad(60):
            fell = True
            break
    return {"t": t, "X": X, "u": U, "fell": fell}


# --------------------------------------------------------------------------
# metrics
# --------------------------------------------------------------------------
def step_metrics(t, theta_deg, band_deg=0.2, target_deg=0.0) -> dict:
    """Settling time inside +-band_deg of target, overshoot w.r.t. start."""
    y = np.asarray(theta_deg, dtype=float)
    ok = ~np.isnan(y)
    if not ok.any():
        return {"settled": False}
    idx = np.where(ok)[0]
    dev = np.abs(y - target_deg)
    inside = dev <= band_deg
    outside = np.where(~inside & ok)[0]
    ts = float(t[outside[-1]]) if len(outside) else 0.0
    settled = bool(inside[idx[-1]])
    peak = float(np.max(np.abs(y[idx])))
    return {
        "settled": settled,
        "t_settle": ts if settled else float("nan"),
        "peak_deg": peak,
        "steady_deg": float(np.mean(y[idx[-max(5, len(idx)//20):]])),
        "overshoot_pct": float(100 * (peak - abs(target_deg)) / max(abs(target_deg), 1e-9))
                         if target_deg else float("nan"),
    }


def ieee_summary(p: CartPoleParams, controller: str, gains) -> dict:
    # 10 degree release
    s = simulate(controller, p, gains, [0, 0, np.deg2rad(10), 0], T=8.0)
    deg = np.rad2deg(s["X"][:, 2])
    m = step_metrics(s["t"], deg)
    m["max_cart_m"] = float(np.nanmax(np.abs(s["X"][:, 0])))
    m["max_force_N"] = float(np.nanmax(np.abs(s["u"])))
    return m


def main() -> None:
    p = CartPoleParams()
    A, B = p.linear_model()
    print("A =\n", np.array2string(A, precision=4))
    print("B^T =", np.array2string(B.ravel(), precision=4))

    print("\n== LQR candidates (10 deg release, band +-0.2 deg) ==")
    rows = []
    for qx in (5.0, 20.0):
        for qt in (60.0, 150.0, 300.0):
            for r in (0.5, 1.5):
                K = design_lqr(p, [qx, 0.5, qt, 1.0], r)
                m = ieee_summary(p, "lqr", K)
                rows.append((qx, qt, r, K, m))
                print(f"qx={qx:5.1f} qt={qt:5.1f} r={r:3.1f} t_set={m['t_settle']:.2f}s "
                      f"max|u|={m['max_force_N']:.1f}N max|x|={m['max_cart_m']:.2f}m "
                      f"steady={m['steady_deg']:+.3f}deg")

    g = design_pd()
    m = ieee_summary(p, "pd", g)
    print(f"\nPD {g} -> t_set={m['t_settle']:.2f}s max|u|={m['max_force_N']:.1f}N "
          f"max|x|={m['max_cart_m']:.2f}m steady={m['steady_deg']:+.3f}deg")


if __name__ == "__main__":
    main()
