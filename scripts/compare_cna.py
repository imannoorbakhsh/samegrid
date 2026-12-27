"""Run samegrid and CNA on the same data. Design: docs/comparison.md, parts 1 and 3.

CNA has its own environment and is not in uv.lock:

    uv venv --no-project --python 3.12 ~/venvs/cna
    uv pip install --python ~/venvs/cna -r scripts/compare_cna.txt
    uv pip install --python ~/venvs/cna --no-deps -e .
    ~/venvs/cna/bin/python scripts/compare_cna.py simulated kang spike time
"""
import os

THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS")
os.environ.update(dict.fromkeys(THREADS, "1"))  # before NumPy and Numba are loaded

import argparse  # noqa: E402
import csv  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from importlib.metadata import version  # noqa: E402
from multiprocessing import get_context  # noqa: E402
from pathlib import Path  # noqa: E402

import anndata  # noqa: E402
import cna  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scanpy as sc  # noqa: E402
import spike_in  # noqa: E402
from fetch_cells import NAME  # noqa: E402
from machine import facts  # noqa: E402
from real_cells import BOUNDS, SHAPE, SIGMA, four_vs_four  # noqa: E402

from samegrid.blocks import points_to_blocks  # noqa: E402
from samegrid.calibrate import SCENARIOS  # noqa: E402
from samegrid.core import compare, simulate_cells  # noqa: E402

N_PERM, SEED, PUBLISHED_SEED = 999, 62, 7
DATA = Path("data/real_cells") / NAME


def run_cna(xy, sample, is_b, seed):
    """(p or None, error text, seconds for the graph, seconds for the test)."""
    names = [f"s{i}" for i in range(len(is_b))]
    data = anndata.AnnData(np.zeros((len(xy), 1), dtype=np.float32),
                           obs=pd.DataFrame({"id": [names[s] for s in sample]},
                                            index=[str(i) for i in range(len(xy))]))
    data.obsm["xy"] = xy
    y = pd.Series(np.asarray(is_b, dtype=float), index=names)
    start = middle = time.perf_counter()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sc.pp.neighbors(data, use_rep="xy")
            middle = time.perf_counter()
            p = float(cna.tl.association(data, y, "id", Nnull=N_PERM, seed=seed,
                                         allow_low_sample_size=True))
    except Exception as err:  # a tool that stops counts as "no result"
        return None, f"{type(err).__name__}: {err}"[:200], 0.0, 0.0
    end = time.perf_counter()
    if not np.isfinite(p):
        return None, "p is not a number", middle - start, end - middle
    return p, "", middle - start, end - middle


def published_datasets(seed=PUBLISHED_SEED, limit=None):
    """The made-up cells of the published table: (scenario, repeat, patients, effect, seed)."""
    out = []
    roots = np.random.SeedSequence(seed).spawn(len(SCENARIOS))
    for (name, kind, n, effect, reps), root in zip(SCENARIOS, roots, strict=True):
        if kind == "cells":
            out += [(name, i, n, effect, s) for i, s in enumerate(root.spawn(reps))][:limit]
    return out


def simulated(job):
    name, i, n, effect, seq = job
    rng = np.random.default_rng(seq)
    blocks = np.concatenate([simulate_cells(rng, n), simulate_cells(rng, n, effect=effect)])
    is_b = np.arange(2 * n) >= n
    _, published = (int(x) for x in rng.integers(2**31, size=2))  # as in calibrate.one()
    again = compare(blocks, is_b, SIGMA, n_perm=199, seed=published)["p"]
    ours = compare(blocks, is_b, SIGMA, n_perm=N_PERM, seed=i)["p"]
    xy, sample = spike_in.to_cells(blocks, np.random.default_rng([SEED, i, round(100 * effect)]))
    p, error, graph, test = run_cna(xy, sample, is_b, i)
    return name, i, again, ours, p, error, graph, test


def on_kang(xy, patient, is_b, seed):
    """Both tools on real positions. Returns p of samegrid and the output of run_cna()."""
    group = np.where(is_b[patient], "b", "a")
    blocks, label, _ = points_to_blocks(xy[:, 0], xy[:, 1], patient, group, BOUNDS, SHAPE)
    return (compare(blocks, label, SIGMA, n_perm=N_PERM, seed=seed)["p"],
            *run_cna(xy, patient, is_b, seed))


def kang(split):
    xy, patient, _ = spike_in.CELLS
    is_b = ~np.isin(np.arange(8), four_vs_four()[split])
    return split, *on_kang(xy, patient, is_b, split)


def spiked(job):
    xy, changed = spike_in.make_data(spike_in.CELLS, job)
    is_b = np.isin(np.arange(8), changed)
    return *job[:3], *run_cna(xy, spike_in.CELLS[1], is_b, job[1])


def first_draws(seed=spike_in.SEED, draws=spike_in.DRAWS):
    return [j for j in spike_in.jobs(seed, draws) if j[3] == 0]


CNA_COLUMNS = ["cna_p", "cna_error", "graph_seconds", "test_seconds"]
PARTS = {
    "simulated": (simulated, published_datasets, ["scenario", "repeat", "samegrid_p_199",
                                                  "samegrid_p", *CNA_COLUMNS]),
    "kang": (kang, lambda: list(range(35)), ["split", "samegrid_p", *CNA_COLUMNS]),
    "spike": (spiked, first_draws, ["share", "split", "changed_half", *CNA_COLUMNS]),
}


def measure_time(out, runs=10):
    """Seconds per dataset, one process, one thread. The first run of each is thrown away."""
    spike_in.start(DATA)
    xy, patient, _ = spike_in.CELLS
    rng = np.random.default_rng([SEED, 1])
    blocks = np.concatenate([simulate_cells(rng, 8), simulate_cells(rng, 8)])
    made_up, sample = spike_in.to_cells(blocks, rng)
    cases = {"simulated, 16 patients": (made_up, sample, np.arange(16) >= 8),
             "Kang control, 8 patients": (xy, patient, np.arange(8) >= 4)}
    result = {}
    for name, (points, who, is_b) in cases.items():
        span = (-0.5, 47.5, -0.5, 47.5) if len(is_b) == 16 else BOUNDS
        seconds = {"samegrid": [], "cna_graph": [], "cna_test": []}
        for i in range(runs + 1):
            start = time.perf_counter()
            b, label, _ = points_to_blocks(points[:, 0], points[:, 1], who, is_b[who], span, SHAPE)
            compare(b, label, SIGMA, n_perm=N_PERM, seed=i)
            mine = time.perf_counter() - start
            _, error, graph, test = run_cna(points, who, is_b, i)
            if error:
                raise SystemExit(error)
            if i:
                for key, value in zip(seconds, (mine, graph, test), strict=True):
                    seconds[key].append(value)
        result[name] = {"cells": len(points), "seconds": seconds}
    packages = {p: version(p) for p in ("cna", "scanpy", "anndata", "numpy", "scipy", "pandas")}
    (out / "time.json").write_text(json.dumps(
        {"cases": result, "machine": facts(), "packages": packages}, indent=1) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+", choices=[*PARTS, "time"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", type=Path, default=Path("results/comparison"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for part in args.parts:
        if part == "time":
            measure_time(args.out)
            continue
        work, jobs, columns = PARTS[part]
        # New processes and not forked ones, because Numba does not like to be forked.
        with ProcessPoolExecutor(args.workers, get_context("spawn"), spike_in.start,
                                 (DATA,)) as pool:
            rows = list(pool.map(work, jobs(), chunksize=2))
        name = "spike_cna" if part == "spike" else part
        with (args.out / f"{name}.csv").open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(columns)
            writer.writerows(rows)
        print(part, "done", flush=True)


if __name__ == "__main__":
    main()
