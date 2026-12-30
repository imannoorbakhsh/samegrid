"""Uneven cell numbers: a check of the likely cause and two workarounds.

Design: docs/uneven_cells.md

Writes every p-value to results/uneven/ and then the tables. Workaround
(a) became compare(equal_weight=True) in version 0.7.0. Here it is still done by hand.
"""
import argparse
import csv
import json
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import comb
from pathlib import Path

import calibration_sizes as cal
import numpy as np
from fetch_cells import NAME
from real_cells import BOUNDS, N_PERM, SHAPE, SIGMA, four_vs_four, read_cells
from real_cells import SEED as KANG_SEED
from scipy.stats import fisher_exact

from samegrid.blocks import points_to_blocks
from samegrid.core import compare
from samegrid.summarise import wilson

SIZES, SMALL, LARGE, RUNS, LEAST = (4, 8, 16), 200, 2000, 1000, 100
CHECK_SEED, DETECT_SEED, DOWN_SEED = 63, 64, 65
SPREADS = ("200 vs 200", "200 vs 400", "200 vs 1000", "200 vs 2000", "half and half", "random")
CHANGED = {"group with 2000": (0.0, 0.15), "group with 200": (0.15, 0.0), "500 each": (0.0, 0.15)}
METHODS = ("none", "equal totals", "downsampling")
OUT = Path("results/uneven")


def equal_totals(blocks):
    """Workaround (a): every patient gets the same weight."""
    return blocks / blocks.sum(axis=(1, 2), keepdims=True)


def downsample(blocks, rng):
    """Workaround (b): draw cells without replacement down to the smallest patient."""
    least = int(blocks.sum(axis=(1, 2)).min())
    if least < LEAST:
        raise ValueError(f"not applicable: a patient has only {least} cells")
    counts = blocks.astype(np.int64)
    return np.stack([rng.multivariate_hypergeometric(c.ravel(), least, method="marginals")
                     .reshape(c.shape) for c in counts]).astype(float)


def p_values(blocks, is_b, seed, rng, methods=METHODS, **kw):
    """p of compare() after each workaround, with the same shuffles for all."""
    made = {"none": lambda: blocks, "equal totals": lambda: equal_totals(blocks),
            "downsampling": lambda: downsample(blocks, rng)}
    return [compare(made[m](), is_b, SIGMA, seed=seed, **kw)["p"] for m in methods]


def cells_per_patient(spread, n, rng):
    if spread == "half and half":
        return np.tile([SMALL, LARGE], n)
    if spread == "random":
        return rng.permutation(np.tile([SMALL, LARGE], n))
    a, b = (int(x) for x in spread.split(" vs "))
    return np.repeat([a, b], n)


def check_one(job):
    n, variation, spread, seq = job
    rng = np.random.default_rng(seq)
    blocks = np.concatenate([cal.make_patients(rng, 1, int(c), *cal.VARIATION[variation])
                             for c in cells_per_patient(spread, n, rng)])
    seed = int(rng.integers(2**31))
    return n, variation, spread, *p_values(blocks, np.arange(2 * n) >= n, seed, rng, ("none",),
                                           n_perm=cal.N_PERM)


def null_one(job):
    """The made-up data of the published calibration, made in the same order."""
    n, variation, cells, seq, down = job
    rng = np.random.default_rng(seq)
    blocks = np.concatenate([cal.make_patients(rng, n, c, *cal.VARIATION[variation])
                             for c in cal.CELLS[cells]])
    seed = int(rng.integers(2**31))
    return n, variation, *p_values(blocks, np.arange(2 * n) >= n, seed,
                                   np.random.default_rng(down), n_perm=cal.N_PERM)


def detect_one(job):
    n, variation, changed, seq = job
    rng = np.random.default_rng(seq)
    cells = (500, 500) if changed == "500 each" else (SMALL, LARGE)
    blocks = np.concatenate([
        cal.make_patients(rng, n, c, *cal.VARIATION[variation], effect=e)
        for c, e in zip(cells, CHANGED[changed], strict=True)])
    seed = int(rng.integers(2**31))
    return n, variation, changed, *p_values(blocks, np.arange(2 * n) >= n, seed, rng,
                                            n_perm=cal.N_PERM)


def spread_seeds(settings, seed, runs):
    roots = np.random.SeedSequence(seed).spawn(len(settings))
    return [(*s, seq) for s, root in zip(settings, roots, strict=True) for seq in root.spawn(runs)]


def null_jobs(runs):
    jobs = [j for j in cal.jobs(cal.SEED, cal.RUNS) if j[0] in SIZES and j[2] == "unequal"]
    jobs = [j for i, j in enumerate(jobs) if i % cal.RUNS < runs]
    down = np.random.SeedSequence(DOWN_SEED).spawn(len(jobs))
    return [(*j, d) for j, d in zip(jobs, down, strict=True)]


def kang(path):
    """Cells per patient, and both published tests again with each workaround."""
    cells, _ = read_cells(path)
    blocks, is_b, patient = points_to_blocks(
        cells["tsne1"].astype(float), cells["tsne2"].astype(float), cells["ind"], cells["stim"],
        BOUNDS, SHAPE, stratum=cells["ind"], group_b="stim")
    counts = blocks.sum(axis=(1, 2)).astype(int)
    rng = np.random.default_rng([DOWN_SEED, 1])
    test1 = p_values(blocks, is_b, KANG_SEED, rng, stratum=patient, n_perm=N_PERM)
    control = blocks[~is_b]
    splits, ratio = [], []
    for half in four_vs_four():
        g = ~np.isin(np.arange(8), half)
        splits.append(p_values(control, g, KANG_SEED, rng, n_perm=N_PERM))
        a, b = control[~g].sum(), control[g].sum()
        ratio.append(max(a, b) / min(a, b))
    published = json.loads(Path("results/real_cells.json").read_text())
    if test1[0] != published["test1"]["p"] or [s[0] for s in splits] != [
            e["p_samegrid"] for e in published["test2"]["each"]]:
        raise SystemExit("the published p-values did not come back")
    return {"control": counts[~is_b].tolist(), "stimulated": counts[is_b].tolist(),
            "p_control_vs_stimulated": dict(zip(METHODS, test1, strict=True)),
            "alarms_35_splits": {m: sum(s[i] <= 0.05 for s in splits)
                                 for i, m in enumerate(METHODS)},
            "kept_control_only": int(counts[~is_b].min()), "kept_both": int(counts.min()),
            "split_cell_ratio": [min(ratio), max(ratio)]}


def write(name, columns, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def expected(n):
    """The exact rate of p at or below 0.05 when all labels could be swapped."""
    splits = comb(2 * n, n) // 2
    return (splits // 20) / splits


def rate(p):
    k = sum(x <= 0.05 for x in p)
    lo, hi = wilson(k, len(p))
    return k / len(p), lo, hi


def text(p):
    r, lo, hi = rate(p)
    return f"{r:.1%} ({lo:.1%} to {hi:.1%})"


def read(name, n_keys):
    """{keys: one list of p-values per column}"""
    groups = defaultdict(list)
    with (OUT / name).open(newline="") as f:
        for row in list(csv.reader(f))[1:]:
            groups[(int(row[0]), *row[1:n_keys])].append([float(x) for x in row[n_keys:]])
    return {k: list(zip(*v, strict=True)) for k, v in groups.items()}


def save(name, lines):
    (OUT / name).write_text("\n".join(lines) + "\n")
    print("\n".join(lines), end="\n\n")


def tables():
    check = {k: v[0] for k, v in read("check.csv", 3).items()}
    lines = ["| Patients | Variation | Expected | " + " | ".join(SPREADS) + " |",
             "|" + "---|" * (3 + len(SPREADS))]
    for n, v in product(SIZES, cal.VARIATION):
        lines.append(f"| {n} vs {n} | {v} | {expected(n):.2%} | "
                     + " | ".join(text(check[n, v, s]) for s in SPREADS) + " |")
    missed = [(n, v, s) for (n, v, s), p in check.items() if s in (SPREADS[0], "random")
              and not rate(p)[1] <= expected(n) <= rate(p)[2]]
    lines += ["", f"1. Intervals without the expected rate, of the 12 with 200 vs 200 or random "
                  f"numbers: {len(missed)}."]
    outside = {s: sum(not rate(check[n, v, s])[1] <= expected(n) <= rate(check[n, v, s])[2]
                      for n, v in product(SIZES, cal.VARIATION)) for s in SPREADS}
    differs, steps = [], []
    for n, v in ((4, "low"), (8, "high"), (16, "high")):
        k = [sum(x <= 0.05 for x in check[n, v, s]) for s in SPREADS[:4]]
        runs = len(check[n, v, SPREADS[0]])
        p = fisher_exact([[k[0], runs - k[0]], [k[3], runs - k[3]]]).pvalue
        differs.append(p <= 0.05)
        steps.append(k in (sorted(k), sorted(k, reverse=True)))
        lines.append(f"2. {n} vs {n}, {v} variation: 200 vs 2000 against 200 vs 200, Fisher "
                     f"p = {p:.2g}. 3. Same direction at every step: "
                     f"{'yes' if steps[-1] else 'no'}.")
    lines += ["", "Settings, of 6, where the interval misses the expected rate: "
              + ", ".join(f"{k} in {v}" for k, v in outside.items()) + "."]
    supported = len(missed) <= 1 and all(differs) and all(steps)
    lines += ["", f"By the rule in the design, the hypothesis is "
                  f"{'supported' if supported else 'not supported'}."]
    save("check.md", lines)

    null, found = read("null.csv", 2), read("detection.csv", 3)
    lines = ["| Patients | Variation | Expected | No workaround | (a) Equal totals "
             "| (b) Downsampling |", "|---|---|---|---|---|---|"]
    passed = dict.fromkeys(METHODS, 0)
    for (n, v), columns in null.items():
        for m, p in zip(METHODS, columns, strict=True):
            passed[m] += rate(p)[1] <= expected(n) <= rate(p)[2]
        lines.append(f"| {n} vs {n} | {v} | {expected(n):.2%} | "
                     + " | ".join(text(p) for p in columns) + " |")
    lines += ["", "Intervals that contain the expected rate: "
              + ", ".join(f"{m} {passed[m]} of {len(null)}" for m in METHODS) + "."]
    good = [m for m in METHODS[1:] if passed[m] == len(null)]
    total = {m: sum(sum(x <= 0.05 for x in c[i]) for c in found.values())
             for i, m in enumerate(METHODS)}
    if good:
        lines.append(f"By the rule in the design, {max(good, key=total.get)} is recommended.")
    else:
        lines.append("By the rule in the design, neither workaround is recommended.")
    save("null.md", lines)

    lines = ["| Patients | Variation | 15% change in | No workaround | (a) Equal totals "
             "| (b) Downsampling |", "|---|---|---|---|---|---|"]
    for (n, v, changed), columns in found.items():
        lines.append(f"| {n} vs {n} | {v} | {changed} | "
                     + " | ".join(text(p) for p in columns) + " |")
    save("detection.md", lines)

    k = json.loads((OUT / "kang.json").read_text())
    a, b = k["control"], k["stimulated"]
    lines = ["| Patient | Control | Stimulated | Stimulated / control |", "|---|---|---|---|"]
    lines += [f"| {i} | {x} | {y} | {y / x:.2f} |" for i, (x, y) in enumerate(zip(a, b,
                                                                                  strict=True))]
    lines += [f"| All | {sum(a)} | {sum(b)} | {sum(b) / sum(a):.2f} |",
              f"| Largest / smallest | {max(a) / min(a):.1f} | {max(b) / min(b):.1f} | |"]
    save("kang_cells.md", lines)
    p, alarms = k["p_control_vs_stimulated"], k["alarms_35_splits"]
    lines = ["| Kang data | No workaround (published) | (a) Equal totals | (b) Downsampling "
             "| Cells left per patient in (b) |", "|---|---|---|---|---|",
             "| Control vs stimulated | " + " | ".join(f"p = {p[m]:.4f}" for m in METHODS)
             + f" | {k['kept_both']} |",
             "| Control only, 35 splits | " + " | ".join(f"{alarms[m]} alarm" for m in METHODS)
             + f" | {k['kept_control_only']} |", "",
             "In the 35 splits, one group has {:.2f} to {:.2f} times as many cells as the "
             "other.".format(*k["split_cell_ratio"])]
    save("kang_p.md", lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--runs", type=int, default=RUNS)
    ap.add_argument("--tables-only", action="store_true")
    args = ap.parse_args()
    if not args.tables_only:
        if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
            raise SystemExit("set OPENBLAS_NUM_THREADS=1 first")
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "kang.json").write_text(json.dumps(kang(Path("data/real_cells") / NAME),
                                                  indent=1) + "\n")
        check = spread_seeds(list(product(SIZES, cal.VARIATION, SPREADS)), CHECK_SEED, args.runs)
        detect = spread_seeds(list(product(SIZES, cal.VARIATION, CHANGED)), DETECT_SEED, args.runs)
        with ProcessPoolExecutor(args.workers) as pool:
            for name, work, jobs, keys in (
                    ("null.csv", null_one, null_jobs(args.runs), ["patients", "variation"]),
                    ("check.csv", check_one, check, ["patients", "variation", "cells"]),
                    ("detection.csv", detect_one, detect, ["patients", "variation", "changed"])):
                methods = ["p"] if name == "check.csv" else [f"p, {m}" for m in METHODS]
                write(name, keys + methods, pool.map(work, jobs, chunksize=8))
    tables()


if __name__ == "__main__":
    main()
