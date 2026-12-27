"""Ideas for the shuffle step that were tried and not used. Numba is not a dependency:

    uv run --with numba python bench/tried.py

plain is shuffled_t() as in the package. chunks does the same for a few map cells at a
time, so that all steps stay in the cache. numba replaces the matrix multiplication by
compiled loops that do everything in one pass. Compiling is not timed.
"""
import time
from pathlib import Path
from statistics import median

import numba
import numpy as np
from scipy.ndimage import gaussian_filter
from workload import CASES, make_call

from samegrid.core import shuffled_t

RUNS = 5


def weights(totals, labels):
    b = labels.astype(np.float64)
    a = 1 - b
    return b / (b @ totals)[:, None] - a / (a @ totals)[:, None]


def chunks(smooth, totals, labels, cells):
    w, t = weights(totals, labels), np.zeros(len(labels))
    for j in range(0, smooth.shape[1], cells):
        d = w @ smooth[:, j:j + cells]
        t += np.abs(d, out=d).sum(axis=1)
    return 0.5 * t


@numba.njit(fastmath=True)
def loops(smooth, w, cells):
    """Four samples per pass over the cells, so each value is loaded and stored less often.

    The rows are cut out one by one. Cutting out a block of rows first hides from Numba that
    each row is contiguous, and that was slower.
    """
    n = w.shape[1]
    t, buffer = np.zeros(len(w)), np.empty(cells)
    for start in range(0, smooth.shape[1], cells):
        stop = min(start + cells, smooth.shape[1])
        d = buffer[:stop - start]
        for i in range(len(w)):
            d[:] = 0
            k = 0
            while k + 4 <= n:
                w0, w1, w2, w3 = w[i, k], w[i, k + 1], w[i, k + 2], w[i, k + 3]
                s0, s1 = smooth[k, start:stop], smooth[k + 1, start:stop]
                s2, s3 = smooth[k + 2, start:stop], smooth[k + 3, start:stop]
                for j in range(len(d)):
                    d[j] += w0 * s0[j] + w1 * s1[j] + w2 * s2[j] + w3 * s3[j]
                k += 4
            while k < n:
                w0, s0 = w[i, k], smooth[k, start:stop]
                for j in range(len(d)):
                    d[j] += w0 * s0[j]
                k += 1
            total = 0.0
            for j in range(len(d)):
                total += abs(d[j])
            t[i] += total
    return 0.5 * t


IDEAS = {
    "plain, 64 shuffles at a time": (64, shuffled_t),
    "chunks of 1024 cells, 64 shuffles": (64, lambda s, n, part: chunks(s, n, part, 1024)),
    "chunks of 256 cells, 512 shuffles": (512, lambda s, n, part: chunks(s, n, part, 256)),
    "Numba, 512 cells": (64, lambda s, n, part: loops(s, weights(n, part), 512)),
    "Numba, 2048 cells": (64, lambda s, n, part: loops(s, weights(n, part), 2048)),
}


def main():
    lines = ["| Case | Idea | Seconds, median (range) | Against plain | Largest change in t |",
             "|---|---|---|---|---|"]
    for case, spec in CASES.items():
        (blocks, is_b, sigma), kw = make_call(**spec)
        labels = np.random.default_rng(7).permuted(np.tile(is_b, (kw["n_perm"], 1)), axis=1)
        smooth = gaussian_filter(blocks, (0, sigma, sigma), mode="constant")
        smooth = smooth.reshape(len(blocks), -1)
        totals = smooth.sum(axis=1)
        times, t = {name: [] for name in IDEAS}, {}
        for run in range(RUNS + 1):  # the first round compiles and is thrown away
            for name, (batch, idea) in IDEAS.items():
                start = time.perf_counter()
                t[name] = np.concatenate([idea(smooth, totals, labels[i:i + batch])
                                          for i in range(0, len(labels), batch)])
                if run:
                    times[name].append(time.perf_counter() - start)
        plain = next(iter(IDEAS))
        for name, v in times.items():
            lines.append(f"| {case} | {name} | {median(v):.2f} ({min(v):.2f} to {max(v):.2f}) "
                         f"| {median(times[plain]) / median(v):.2f}x "
                         f"| {np.abs(t[name] - t[plain]).max():.0e} |")
    lines += ["", f"Numba {numba.__version__}, one thread, {RUNS} runs."]
    Path("results/bench/tried.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
