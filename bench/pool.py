"""Share many separate calls between processes, to see how far that scales.

Two extra kinds of work help to explain the result. "core" adds up numbers that fit in the
first cache of a core, so it only depends on the speed of the cores. "memory" adds up
numbers that are too big for any cache, so it depends on the shared memory.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
from measure import VERSIONS
from workload import CASES, make_call

KINDS = {"old": 16, "new": 160, "core": 80, "memory": 80}  # calls per run


def make_work(kind):
    if kind in VERSIONS:
        args, kw = make_call(**CASES["cells"])
        return lambda: VERSIONS[kind](*args, **kw)
    if kind == "core":
        small = np.ones(1000)
        return lambda: [small.sum() for _ in range(100_000)]
    big = np.ones(16_000_000)  # 128 MB
    return lambda: [big.sum() for _ in range(25)]


def timed(_):
    start = time.perf_counter()
    WORK()
    return start, time.perf_counter()


if __name__ == "__main__":
    kind, workers = sys.argv[1], int(sys.argv[2])
    WORK = make_work(kind)  # the workers inherit it, so no data is copied to them
    WORK()
    start = time.perf_counter()
    with ProcessPoolExecutor(workers, get_context("fork")) as pool:
        spans = list(pool.map(timed, range(KINDS[kind])))
    seconds = time.perf_counter() - start
    print(json.dumps({
        "seconds": seconds, "calls": len(spans),
        "call_seconds": float(np.median([b - a for a, b in spans])),
        "start_seconds": min(a for a, _ in spans) - start}))
