"""Time one call of compare() in this process and print one line of JSON.

run.py starts this file once per run, so every run has its own memory and no warm caches
from the run before. Building the data and importing are not timed.
"""
import argparse
import json
import time
from pathlib import Path

from reference import compare_reference
from workload import make_call

from samegrid.core import compare

VERSIONS = {"old": compare_reference, "new": compare}


def memory_mb(key):
    """VmRSS is the memory now, VmHWM the highest since the last reset."""
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith(key + ":"):
            return int(line.split()[1]) / 1024
    raise KeyError(key)


def measure(version, case):
    call = VERSIONS[version]
    args, kw = make_call(**case)
    call(*args, **kw | {"n_perm": 1})  # load every library before the clock starts
    Path("/proc/self/clear_refs").write_text("5")  # reset VmHWM
    before = memory_mb("VmRSS")
    start = time.perf_counter()
    r = call(*args, **kw)
    seconds = time.perf_counter() - start
    peak = memory_mb("VmHWM")
    return {"seconds": seconds, "peak_mb": peak, "extra_mb": peak - before,
            "t": r["t"], "p": r["p"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("version", choices=VERSIONS)
    ap.add_argument("case", type=json.loads, help="JSON with the arguments of make_call()")
    args = ap.parse_args()
    print(json.dumps(measure(args.version, args.case)))
