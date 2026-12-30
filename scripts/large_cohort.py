"""Tests on 1.26 million blood cells from 261 people. Plan: docs/large_cohort.md

    uv run --extra anndata python scripts/large_cohort.py tests time

Patient codes are not written to the results. The gene counts are never read.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from pathlib import Path

import anndata
import h5py
import numpy as np
import pandas as pd
from fetch_large_cohort import PATH
from machine import facts

from samegrid.core import compare, naive_p
from samegrid.design import check_design
from samegrid.single_cell import from_anndata

SHAPE, SIGMA, SICK = (48, 48), 2.0, "systemic lupus erythematosus"
N_PERM, N_PERM_MANY, RUNS, SIZES = 9999, 999, 1000, (4, 8, 16, 32)
SEED_A, SEED_B, SEED_C = 70, 71, 72
COLUMNS = {"donor_id": "patient", "disease": "disease", "disease_state": "state",
           "Processing_Cohort": "cohort", "library_uuid": "library",
           "self_reported_ethnicity": "ancestry"}
STATES = {"managed": 0, "na": 0, "flare": 1, "treated": 2}  # the first one is kept
COHORTS = {"4.0": 0, "2.0": 1, "3.0": 2, "1.0": 3}
KIND = ["patient", "cohort", "state"]


def read(path):
    """The needed labels and the 2D map of all cells, without the gene counts."""
    with h5py.File(path, "r") as f:
        obs = {}
        for column, name in COLUMNS.items():
            codes, names = f["obs"][column]["codes"][:], f["obs"][column]["categories"].asstr()[:]
            obs[name] = pd.Categorical.from_codes(codes, names)
        xy = f["obsm"]["X_umap"][:, :2].astype(float)
    return pd.DataFrame(obs), xy


def pools(obs):
    """Pool of each patient in cohort 4: patients in one pool share the same libraries."""
    count = obs[obs["cohort"] == "4.0"].groupby(["patient", "library"], observed=True).size()
    used = count[count > 20].reset_index().groupby("patient", observed=True)["library"]
    return used.apply(lambda x: "+".join(sorted(x.astype(str))))


def one_sample_each(obs):
    """One row per patient, by the order in the plan, sorted by patient."""
    samples = (obs.groupby(KIND, observed=True)
               .agg(cells=("disease", "size"), disease=("disease", "first"),
                    ancestry=("ancestry", "first")).reset_index())
    samples["kind"] = np.arange(len(samples))  # the number that groupby gives each kind of cell
    samples["first"] = samples["state"].astype(str).map(STATES)
    samples["second"] = samples["cohort"].astype(str).map(COHORTS)
    kept = (samples.sort_values(["patient", "first", "second"]).drop_duplicates("patient")
            .drop(columns=["first", "second"]).reset_index(drop=True))
    pool = kept["patient"].map(pools(obs)).astype(object).where(kept["cohort"] == "4.0", "none")
    kept["pool"] = pd.factorize(pool)[0]
    kept.attrs["kinds"] = len(samples)
    return kept


def grid(obs, xy, samples):
    """Counts on the grid, one block per row of samples, and the bounds from all cells."""
    bounds = tuple(float(v) for i in (0, 1)
                   for v in (np.floor(xy[:, i].min()), np.ceil(xy[:, i].max())))
    number = np.full(samples.attrs["kinds"], -1)
    number[samples["kind"]] = np.arange(len(samples))
    number = number[obs.groupby(KIND, observed=True).ngroup()]  # the sample of every cell
    keep = number >= 0
    names = [f"{i:03d}" for i in range(len(samples))]  # so the blocks keep the order of the rows
    cells = anndata.AnnData(
        obs=pd.DataFrame({"sample": pd.Categorical.from_codes(number[keep], names),
                          "disease": obs["disease"][keep].to_numpy()},
                         index=np.arange(keep.sum()).astype(str)),
        obsm={"X_umap": xy[keep]})
    blocks, is_b, _ = from_anndata(cells, "sample", "disease", bounds=bounds, shape=SHAPE,
                                   group_b=SICK)
    if (blocks.sum(axis=(1, 2)) != samples["cells"]).any():
        raise SystemExit("the cells per sample do not add up")
    return blocks, is_b, bounds


def write(path, columns, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def test_a(blocks, is_b, samples):
    """Cases against controls. Returns the numbers and the texts of check_design()."""
    cohort, ancestry = (samples[c].astype(str).to_numpy() for c in ("cohort", "ancestry"))
    pool = samples["pool"].astype(str).to_numpy()
    both = np.char.add(np.char.add(cohort.astype(str), " "), ancestry.astype(str))
    fourth, wide = cohort == "4.0", cohort != "1.0"
    out = []
    for name, keep, stratum in (("A1", fourth, pool), ("A2", fourth, ancestry),
                                ("A3", wide, cohort), ("A4", wide, both),
                                ("A5", np.full(len(cohort), True), cohort)):
        b, g, s = blocks[keep], is_b[keep], stratum[keep]
        points = b.sum(axis=(1, 2))
        row = {"name": name, "cases": int(g.sum()), "controls": int((~g).sum()),
               "cells": int(points.sum()), "cells_per_case": float(points[g].mean()),
               "cells_per_control": float(points[~g].mean()), "check": check_design(b, g, s)}
        for key, equal in (("plain", False), ("equal_weight", True)):
            r = compare(b, g, SIGMA, stratum=s, n_perm=N_PERM, seed=SEED_A, equal_weight=equal)
            row[key] = {"t": r["t"], "p": r["p"]}
        out.append(row)
    return out


def split_controls(job):
    """Test B: one random split of controls. naive_p() against compare()."""
    where, n, seq = job
    rng = np.random.default_rng(seq)
    pick = rng.permutation(CONTROLS[where])[:2 * n]
    seeds = [int(x) for x in rng.integers(2**31, size=2)]
    is_b = np.arange(2 * n) >= n
    return (where, n, naive_p(BLOCKS[pick], is_b, SIGMA, N_PERM_MANY, seeds[0]),
            compare(BLOCKS[pick], is_b, SIGMA, n_perm=N_PERM_MANY, seed=seeds[1])["p"])


def subset(job):
    """Test C: random cases and controls of cohort 4, without and with equal weights."""
    _, n, seq = job
    rng = np.random.default_rng(seq)
    pick = np.concatenate([rng.permutation(g)[:n] for g in (CONTROLS["cohort 4"], CASES)])
    seed = int(rng.integers(2**31))
    return n, *(compare(BLOCKS[pick], np.arange(2 * n) >= n, SIGMA, n_perm=N_PERM_MANY, seed=seed,
                        equal_weight=w)["p"] for w in (False, True))


def share(blocks, controls, cases):
    global BLOCKS, CONTROLS, CASES
    BLOCKS, CONTROLS, CASES = blocks, controls, cases


def spread(settings, seed, runs):
    roots = np.random.SeedSequence(seed).spawn(len(settings))
    return [(*s, seq) for s, root in zip(settings, roots, strict=True) for seq in root.spawn(runs)]


def run_tests(path, out, workers, runs):
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
        raise SystemExit("set OPENBLAS_NUM_THREADS=1 first")
    out.mkdir(parents=True, exist_ok=True)
    obs, xy = read(path)
    samples = one_sample_each(obs)
    blocks, is_b, bounds = grid(obs, xy, samples)
    fourth = (samples["cohort"] == "4.0").to_numpy()
    controls = {"all cohorts": np.flatnonzero(~is_b), "cohort 4": np.flatnonzero(~is_b & fourth)}
    cases = np.flatnonzero(is_b & fourth)
    write(out / "cells_per_patient.csv", ["group", "cohort", "cells"],
          sorted(zip(np.where(is_b, "case", "control"), samples["cohort"].str[0], samples["cells"],
                     strict=True)))
    maps = {name: blocks[fourth & g].sum(axis=0).astype(int).tolist()
            for name, g in (("controls", ~is_b), ("cases", is_b))}
    (out / "test_a.json").write_text(json.dumps(
        {"cells_in_file": len(obs), "bounds": bounds, "grid": SHAPE, "sigma": SIGMA,
         "n_perm": N_PERM, "seed": SEED_A, "analyses": test_a(blocks, is_b, samples),
         "maps_cohort_4": maps}) + "\n")
    print("test A done", flush=True)
    b = spread([("all cohorts", n) for n in SIZES] + [("cohort 4", n) for n in SIZES[:3]],
               SEED_B, runs)
    c = spread([("cohort 4", n) for n in SIZES], SEED_C, runs)
    with ProcessPoolExecutor(workers, initializer=share,
                             initargs=(blocks, controls, cases)) as pool:
        write(out / "test_b.csv", ["controls", "per_group", "p_naive", "p_samegrid"],
              pool.map(split_controls, b, chunksize=4))
        print("test B done", flush=True)
        write(out / "test_c.csv", ["per_group", "p", "p_equal_weight"],
              pool.map(subset, c, chunksize=8))
        print("test C done", flush=True)


def memory_gb():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1]) / 1024**2
    raise RuntimeError("no VmHWM")


def measure(path):
    """Seconds and peak memory for reading and for one test, in this process."""
    start = time.perf_counter()
    obs, xy = read(path)
    middle = time.perf_counter()
    samples = one_sample_each(obs)
    blocks, is_b, _ = grid(obs, xy, samples)
    gridded, memory = time.perf_counter(), memory_gb()
    compare(blocks, is_b, SIGMA, stratum=samples["cohort"].astype(str).to_numpy(),
            n_perm=N_PERM, seed=SEED_A)
    return {"open_seconds": middle - start, "read_seconds": gridded - start,
            "test_seconds": time.perf_counter() - gridded, "peak_gb_reading": memory,
            "peak_gb": memory_gb(), "cells_in_file": len(obs), "patients": len(samples),
            "cells_tested": int(samples["cells"].sum())}


def run_time(path, out, runs=5):
    env = os.environ | {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    measured = []
    for _ in range(runs):
        text = subprocess.run([sys.executable, __file__, "measure", "--data", str(path)], env=env,
                              check=True, capture_output=True, text=True).stdout
        measured.append(json.loads(text.splitlines()[-1]))
        print(measured[-1], flush=True)
    packages = {p: version(p) for p in ("numpy", "scipy", "pandas", "anndata", "h5py")}
    (out / "time.json").write_text(json.dumps(
        {"runs": measured, "threads": 1, "n_perm": N_PERM, "file_gb": path.stat().st_size / 1e9,
         "machine": facts(), "packages": packages}, indent=1) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+", choices=["tests", "time", "measure"])
    ap.add_argument("--data", type=Path, default=PATH)
    ap.add_argument("--out", type=Path, default=Path("results/large_cohort"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--runs", type=int, default=RUNS)
    args = ap.parse_args()
    for part in args.parts:
        if part == "tests":
            run_tests(args.data, args.out, args.workers, args.runs)
        elif part == "time":
            run_time(args.data, args.out)
        else:
            print(json.dumps(measure(args.data)))


if __name__ == "__main__":
    main()
