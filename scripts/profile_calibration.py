"""Profile the calibration with cProfile and save a summary.

cProfile cannot look inside worker processes, so the same jobs run in this process.
"""
import argparse
import cProfile
import io
import pstats
from pathlib import Path

import numpy as np

from samegrid.calibrate import SCENARIOS, one


def jobs(seed, scale):
    """The same job list as samegrid.calibrate."""
    out = []
    roots = np.random.SeedSequence(seed).spawn(len(SCENARIOS))
    for (name, kind, n, effect, reps), root in zip(SCENARIOS, roots, strict=True):
        out += [(name, kind, n, effect, s) for s in root.spawn(max(1, round(reps * scale)))]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=0.05)
    ap.add_argument("--out", type=Path, default=Path("results/profile.txt"))
    args = ap.parse_args()
    todo = jobs(7, args.scale)
    one(todo[0])  # warm up, so imports are not counted
    profile = cProfile.Profile()
    profile.enable()
    for job in todo:
        one(job)
    profile.disable()
    text = io.StringIO()
    stats = pstats.Stats(profile, stream=text).strip_dirs()
    text.write(f"{len(todo)} calibration jobs, one process, --scale {args.scale}\n")
    text.write("\nBy time inside the function itself\n")
    stats.sort_stats("tottime").print_stats(12)
    text.write("By time including the functions it calls\n")
    stats.sort_stats("cumulative").print_stats(14)
    lines = [line.rstrip() for line in text.getvalue().splitlines()]
    args.out.write_text("\n".join(line for line in lines if line) + "\n")
    print(args.out.read_text())
