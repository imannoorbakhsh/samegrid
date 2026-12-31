"""False alarms of samegrid for small and large groups. Design: docs/comparison.md, part 2.

Writes every null p-value to results/comparison/null_p.csv. comparison_tables.py makes the
table and the figure from it.
"""
import argparse
import csv
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from samegrid.core import compare

SIZES = (3, 4, 8, 16)  # patients per group
VARIATION = {"low": (40.0, 0.35), "high": (2.5, 1.4)}  # Dirichlet concentration, shift
CELLS = {"equal": (500, 500), "unequal": (200, 2000)}  # per patient in group A and B
RUNS, N_PERM, SEED, SIGMA, GRID = 1000, 999, 60, 2.0, 48
CENTRES = np.array([[14, 14], [34, 16], [16, 34], [34, 34]], dtype=float)


def make_patients(rng, n, cells, concentration, shift, effect=0.0, moved=0.0):
    """Like simulate_cells(), but the two kinds of variation can be set.

    moved is the share of the second type that becomes the first. The others keep their share.
    """
    out = np.zeros((n, GRID, GRID))
    for patient in out:
        mix = (1 - effect) * rng.dirichlet(np.full(4, concentration))
        mix[0] += effect
        mix[:2] += moved * mix[1] * np.array([1, -1])
        kind = rng.choice(4, size=cells, p=mix)
        centre = CENTRES + rng.normal(0, shift, CENTRES.shape)
        xy = np.rint(centre[kind] + rng.normal(0, 2.5, (cells, 2))).astype(int)
        xy = xy[((xy >= 0) & (xy < GRID)).all(axis=1)]
        np.add.at(patient, (xy[:, 0], xy[:, 1]), 1)
    return out


def one(job):
    n, variation, cells, seq = job
    rng = np.random.default_rng(seq)
    groups = [make_patients(rng, n, c, *VARIATION[variation]) for c in CELLS[cells]]
    r = compare(np.concatenate(groups), np.arange(2 * n) >= n, SIGMA, n_perm=N_PERM,
                seed=int(rng.integers(2**31)))
    return n, variation, cells, r["p"]


def jobs(seed, runs):
    settings = list(product(SIZES, VARIATION, CELLS))
    roots = np.random.SeedSequence(seed).spawn(len(settings))
    return [(*s, seq) for s, root in zip(settings, roots, strict=True) for seq in root.spawn(runs)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--runs", type=int, default=RUNS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", type=Path, default=Path("results/comparison"))
    args = ap.parse_args()
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
        raise SystemExit("set OPENBLAS_NUM_THREADS=1 first")
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(one, jobs(args.seed, args.runs), chunksize=8))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "null_p.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["patients", "variation", "cells", "p"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
