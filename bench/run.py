"""Measure compare() before and after the rewrite. One command, on a quiet machine:

    uv run python bench/run.py

Every number goes to bench.csv. tables.py makes the tables and the plot from that file.
"Old" is compare_reference(), "new" is compare(). The order of the runs goes round all
settings, so slow drift of the machine hits all of them. Linux only.

compare      the two cases in workload.py, a new process for every run
sweep        one setting grows, the others stay at the "cells" case
workers      many separate calls shared by 1, 2, 4 and 8 processes, one BLAS thread each
batch        shuffles per batch of the new version, on a small and on a big grid
threads      one call of the new version with threads=1, 2, 4 and 8, one BLAS thread each
blas         one process with 1, 2, 4 and 8 BLAS threads, and one per logical CPU, which is
             what OpenBLAS does when nobody sets a number
calibration  the whole calibration, where naive_p() takes most of the time
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

import tables
from pool import KINDS
from workload import CASES

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from machine import facts, git  # noqa: E402

FIELDS = ["part", "setting", "version", "samples", "ny", "nx", "sigma", "n_perm", "batch",
          "workers", "threads", "blas_threads", "run", "seconds", "peak_mb", "extra_mb",
          "call_seconds", "start_seconds", "calls", "t", "p"]
WORKERS = (1, 2, 4, 8)
SWEEP = {
    "grid": [{"shape": (s, s)} for s in (50, 100, 200, 300)],
    "samples": [{"n": n} for n in (4, 8, 16, 32, 64)],
    "shuffles": [{"n_perm": k} for k in (99, 999, 9999, 99999)],
    "sigma": [{"sigma": s} for s in (0.5, 1.0, 2.0, 4.0)],
}


def child(script, *args, blas=1):
    """Run a script of this folder in a new process and read its last line as JSON."""
    env = os.environ | {"OMP_NUM_THREADS": str(blas), "OPENBLAS_NUM_THREADS": str(blas)}
    out = subprocess.run([sys.executable, str(HERE / script), *map(str, args)], env=env,
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out.splitlines()[-1])


def measured(part, setting, name, case, blas=1):
    r = child("measure.py", name, json.dumps(case), blas=blas)
    return {"part": part, "setting": setting, "version": name, "samples": 2 * case["n"],
            "ny": case["shape"][0], "nx": case["shape"][1], "sigma": case["sigma"],
            "n_perm": case["n_perm"], "workers": 1, "blas_threads": blas,
            "batch": case.get("batch", 64),
            "threads": case.get("threads", 1)} | r


def compare_jobs(names):
    for setting, case in CASES.items():
        for name in names:
            yield lambda s=setting, n=name, c=case: measured("compare", s, n, c)


def sweep_jobs(names):
    for setting, changes in SWEEP.items():
        for change in changes:
            case = CASES["cells"] | change
            for name in names:
                yield lambda s=setting, n=name, c=case: measured("sweep", s, n, c)


def batch_jobs(names):
    for side in (100, 300):
        for batch in (4, 16, 64, 256) if "new" in names else ():
            case = CASES["cells"] | {"shape": (side, side), "batch": batch}
            yield lambda s=f"{side} x {side}", c=case: measured("batch", s, "new", c)


def worker_jobs(names):
    for kind in [*names, *(k for k in KINDS if k not in ("old", "new"))]:
        for w in WORKERS:
            yield lambda k=kind, w=w: {
                "part": "workers", "setting": "cells", "version": k, "workers": w,
                "blas_threads": 1} | child("pool.py", k, w)


def thread_jobs(names):
    for setting, case in CASES.items():
        for n in WORKERS if "new" in names else ():
            yield lambda s=setting, c=case | {"threads": n}: measured("threads", s, "new", c)


def blas_jobs(names):
    for name in names:
        for b in (*WORKERS, os.cpu_count()):
            yield lambda n=name, b=b: measured("blas", "cells", n, CASES["cells"], b)


def calibration(name, workers, scale):
    env = os.environ | {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    with tempfile.TemporaryDirectory() as tmp:
        start = time.perf_counter()
        subprocess.run([sys.executable, str(HERE / "calibration.py"), name, "--scale", str(scale),
                        "--workers", str(workers), "--out", tmp], check=True, env=env)
        seconds = time.perf_counter() - start
    return {"part": "calibration", "setting": f"scale {scale}", "version": name,
            "workers": workers, "blas_threads": 1, "seconds": seconds}


def calibration_jobs(names):
    for name in names:
        for w in WORKERS:
            yield lambda n=name, w=w: calibration(n, w, 0.1)


PARTS = {"compare": (compare_jobs, 5), "sweep": (sweep_jobs, 3), "batch": (batch_jobs, 3),
         "workers": (worker_jobs, 3), "threads": (thread_jobs, 5), "blas": (blas_jobs, 3),
         "calibration": (calibration_jobs, 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", nargs="+", choices=PARTS, default=list(PARTS))
    ap.add_argument("--versions", nargs="+", choices=["old", "new"], default=["old", "new"])
    ap.add_argument("--out", type=Path, default=Path("results/bench"))
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    machine = facts() | {
        "threads_per_worker": "1, except in part blas",
        "python": sys.version.split()[0],
        "packages": {p: version(p) for p in ("numpy", "scipy")},
        "git_commit": git("rev-parse", "HEAD"),
        "uncommitted_inputs": git("status", "--porcelain", "--", "src", "bench").splitlines(),
        "load_before": os.getloadavg()}
    (args.out / "machine.json").write_text(json.dumps(machine, indent=1) + "\n")
    with (args.out / "bench.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        writer.writeheader()
        for part in args.parts:
            jobs, runs = PARTS[part]
            for run in range(runs):
                for job in jobs(args.versions):
                    row = {"run": run} | job()
                    writer.writerow(row)
                    f.flush()
                    print(part, run, row["version"], row["setting"], row["workers"],
                          f"{row['seconds']:.3f} s", flush=True)
    tables.write(args.out)


if __name__ == "__main__":
    main()
