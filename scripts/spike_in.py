"""Move a known share of real control cells into one cell type. Design: docs/comparison.md, part 3.

compare_cna.py uses the same draws for CNA.
"""
import argparse
import csv
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from fetch_cells import NAME
from real_cells import BOUNDS, SHAPE, SIGMA, four_vs_four, read_cells

from samegrid.blocks import points_to_blocks
from samegrid.core import compare

SHARES = (0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50)
DRAWS, N_PERM, SEED, TARGET = 10, 999, 61, "B cells"


def control_cells(path):
    """Positions, patient number and cell type of the untreated cells."""
    cells, _ = read_cells(path)
    keep = cells["stim"] == "ctrl"
    xy = np.stack([cells["tsne1"], cells["tsne2"]], axis=1)[keep].astype(float)
    _, patient = np.unique(cells["ind"][keep], return_inverse=True)
    return xy, patient, cells["cell"][keep]


def spike(xy, patient, kind, changed, share, rng):
    """Move a share of the cells of each changed patient onto B cells of the same patient.

    The offset of at most half a grid cell keeps copies of one cell from lying on one point.
    """
    out = xy.copy()
    x0, x1, y0, y1 = BOUNDS
    half = np.array([(x1 - x0) / SHAPE[1], (y1 - y0) / SHAPE[0]]) / 2
    for p in changed:
        mine = np.flatnonzero(patient == p)
        source = np.flatnonzero((patient == p) & (kind == TARGET))
        moved = rng.choice(mine, size=round(share * len(mine)), replace=False)
        out[moved] = (xy[rng.choice(source, size=len(moved))]
                      + rng.uniform(-half, half, (len(moved), 2)))
    return np.clip(out, (x0, y0), (x1, y1))


def to_cells(blocks, rng):
    """Positions and sample of single cells. Each count gets a random place in its grid cell."""
    sample, y, x = np.nonzero(blocks)
    count = blocks[sample, y, x].astype(int)
    xy = np.repeat(np.stack([y, x], axis=1), count, axis=0)
    return xy + rng.uniform(-0.5, 0.5, xy.shape), np.repeat(sample, count)


def jobs(seed=SEED, draws=DRAWS):
    """(share, split, changed half, draw, seed). With a share of 0 there is only one run."""
    out = []
    roots = np.random.SeedSequence(seed).spawn(len(SHARES))
    for share, root in zip(SHARES, roots, strict=True):
        keys = [(s, half, d) for s in range(35) for half in (0, 1) for d in range(draws)]
        if share == 0:
            keys = [(s, 1, 0) for s in range(35)]
        out += [(share, *k, seq) for k, seq in zip(keys, root.spawn(len(keys)), strict=True)]
    return out


def make_data(cells, job):
    """Positions after the change, and which patients form the changed group."""
    share, split, half, _, seq = job
    xy, patient, kind = cells
    first = set(four_vs_four()[split])
    changed = sorted(first if half == 0 else set(range(8)) - first)
    return spike(xy, patient, kind, changed, share, np.random.default_rng(seq)), changed


def one(job):
    xy, changed = make_data(CELLS, job)
    patient = CELLS[1]
    group = np.where(np.isin(patient, changed), "b", "a")
    blocks, is_b, _ = points_to_blocks(xy[:, 0], xy[:, 1], patient, group, BOUNDS, SHAPE)
    r = compare(blocks, is_b, SIGMA, n_perm=N_PERM, seed=int(job[4].generate_state(1)[0]))
    return *job[:4], r["t"], r["p"]


def start(path):
    global CELLS
    CELLS = control_cells(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/real_cells") / NAME)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--draws", type=int, default=DRAWS)
    ap.add_argument("--out", type=Path, default=Path("results/comparison"))
    args = ap.parse_args()
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
        raise SystemExit("set OPENBLAS_NUM_THREADS=1 first")
    with ProcessPoolExecutor(args.workers, initializer=start, initargs=(args.data,)) as pool:
        rows = list(pool.map(one, jobs(args.seed, args.draws), chunksize=8))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "spike_samegrid.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["share", "split", "changed_half", "draw", "t", "p"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
