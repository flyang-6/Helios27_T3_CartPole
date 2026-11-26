"""Nonlinear cart-pole plant + gain tuning.

The controller and analysis share this exact model so that the linear design
(LQR) and the nonlinear Webots plant can be compared without surprises.
"""

from __future__ import annotations

import numpy as np


def dynamics(state, u, M, m, l, J, g=9.81):
    """state = [x, xdot, theta, thetadot]; theta measured from upright."""
    x, xd, th, thd = state
    s, c = np.sin(th), np.cos(th)
    # (M+m) xdd + m l thdd c - m l thd^2 s = u
    # m l xdd c + (J + m l^2) thdd - m g l s = 0
    A = np.array([[M + m, m * l * c],
                  [m * l * c, J + m * l * l]])
    b = np.array([u + m * l * thd * thd * s,
                  m * g * l * s])
    xdd, thdd = np.linalg.solve(A, b)
    return np.array([xd, xdd, thd, thdd])


def rk4(state, u, dt, M, m, l, J, g=9.81):
    k1 = dynamics(state, u, M, m, l, J, g)
    k2 = dynamics(state + 0.5 * dt * k1, u, M, m, l, J, g)
    k3 = dynamics(state + 0.5 * dt * k2, u, M, m, l, J, g)
    k4 = dynamics(state + dt * k3, u, M, m, l, J, g)
    return state + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)


def simulate(controller, gains, x0, T=8.0, dt=0.005,
             M=0.5, m=0.1, l=0.25, J=0.0005, impulse=None, force_limit=15.0):
    """Closed-loop nonlinear simulation; returns arrays."""
    n = int(round(T / dt))
    state = np.asarray(x0, dtype=float).copy()
    t = np.arange(n) * dt
    X = np.full((n, 4), np.nan)
    U = np.zeros(n)
    fell = False
    for i in range(n):
        if controller == "lqr":
            u = float(-np.asarray(gains) @ state)
        else:
            u = float(gains(state))
        u = float(np.clip(u, -force_limit, force_limit))
        if impulse is not None:
            t0, dur, f = impulse
            if t0 <= t[i] < t0 + dur:
                u = float(np.clip(u + f, -force_limit, force_limit))
        X[i] = state
        U[i] = u
        state = rk4(state, u, dt, M, m, l, J)
        if abs(state[2]) > np.deg2rad(60):
            fell = True
            break
    return {"t": t, "X": X, "u": U, "fell": fell}
