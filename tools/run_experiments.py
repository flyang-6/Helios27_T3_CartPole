"""Run one (or all) Webots cart-pole experiments head-less and collect CSVs.

Usage:
    python run_experiments.py                     # every world in worlds/
    python run_experiments.py exp_pd_release      # selected worlds
    python run_experiments.py --repeat 3 exp_pd_release

Webots is started with --batch --mode=fast --no-rendering, so the simulation
runs as fast as the CPU allows and opens no window: the physics is identical to
an interactive run, only the rendering is skipped. WEBOTS_HOME is injected
because this shell was started before Webots was installed.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\T3_Sim")
WEBOTS_HOME = Path(r"D:\Webots")
WEBOTS = WEBOTS_HOME / "msys64" / "mingw64" / "bin" / "webots.exe"
RUNS = ROOT / "runs"
LOG = RUNS / "logs"


def webots_env() -> dict:
    env = os.environ.copy()
    env["WEBOTS_HOME"] = str(WEBOTS_HOME)
    env["PATH"] = (str(WEBOTS_HOME / "msys64" / "mingw64" / "bin") + os.pathsep
                   + str(WEBOTS_HOME / "msys64" / "usr" / "bin") + os.pathsep
                   + env.get("PATH", ""))
    return env


def run_world(world: Path, timeout=120) -> tuple[bool, float, str]:
    LOG.mkdir(parents=True, exist_ok=True)
    cmd = [str(WEBOTS), "--batch", "--mode=fast", "--no-rendering", str(world)]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           cwd=str(ROOT), env=webots_env())
    except subprocess.TimeoutExpired as e:
        dt = time.time() - t0
        out = (e.stdout or "") + (e.stderr or "")
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        (LOG / (world.stem + ".log")).write_text(out + "\nTIMEOUT\n",
                                                 encoding="utf-8", errors="replace")
        return False, dt, "timeout"
    dt = time.time() - t0
    log = LOG / (world.stem + ".log")
    log.write_text((p.stdout or "") + "\n--- stderr ---\n" + (p.stderr or ""),
                   encoding="utf-8", errors="replace")
    return p.returncode == 0, dt, (p.stdout or "") + (p.stderr or "")


def main():
    argv = sys.argv[1:]
    repeat = 1
    if argv and argv[0] == "--repeat":
        repeat = int(argv[1])
        argv = argv[2:]
    worlds = sorted((ROOT / "worlds").glob("*.wbt"))
    if argv:
        worlds = [w for w in worlds if w.stem in argv]
    if not worlds:
        print("no world files found; run tools/make_worlds.py first")
        return 1
    for _ in range(repeat):
        for w in worlds:
            ok, dt, out = run_world(w)
            tail = [ln for ln in out.splitlines() if ln.strip()][-3:]
            print(f"{w.stem:26s} ok={ok} {dt:5.1f}s  " + " | ".join(tail))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
