"""Time the calibration at 1, 2, 4 and 8 workers. Median of 3 runs each."""
import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from machine import facts

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=0.2)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--workers", type=int, nargs="+", default=[1, 2, 4, 8])
    ap.add_argument("--out", type=Path, default=Path("results"))
    args = ap.parse_args()

    times = {w: [] for w in args.workers}
    for _ in range(args.runs):  # go round the worker counts, so slow drift hits all of them
        for w in args.workers:
            with tempfile.TemporaryDirectory() as tmp:
                start = time.perf_counter()
                subprocess.run([sys.executable, "-m", "samegrid.calibrate", "--scale",
                                str(args.scale), "--workers", str(w), "--out", tmp], check=True)
                times[w].append(time.perf_counter() - start)
            print(w, f"{times[w][-1]:.1f} s", flush=True)

    machine = facts()
    base = statistics.median(times[args.workers[0]])
    lines = ["| Workers | Median time (s) | Speedup |", "|---|---|---|"]
    for w in args.workers:
        med = statistics.median(times[w])
        lines.append(f"| {w} | {med:.1f} | {base / med:.2f}x |")
    lines += ["", f"{machine['cpu']}, {args.runs} runs each at `--scale {args.scale}`."]
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "speedup.md").write_text("\n".join(lines) + "\n")
    (args.out / "speedup.json").write_text(json.dumps(
        {"scale": args.scale, "seconds": times, "machine": machine}, indent=1) + "\n")
    print("\n".join(lines))
