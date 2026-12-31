"""How often is where() right? Plan: docs/where_plan.md

    uv run python scripts/where_runs.py

Every run is one row in results/where/. The lupus cohort is a separate part, because it needs
the 12.2 GB file: uv run --extra anndata python scripts/where_runs.py --cohort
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
from scipy.ndimage import gaussian_filter

from samegrid.core import compare, shuffled_labels
from samegrid.summarise import wilson
from samegrid.where import where

ALPHA, SIGMA, N_PERM, RUNS, RADIUS = 0.05, cal.SIGMA, 999, 1000, 6
SEED_NULL, SEED_MOVED, SEED_COHORT, SEED_AGAIN, SEED_UNEVEN = 80, 81, 82, 83, 84
SIZES = ((4, 4), (8, 8), (16, 16), (6, 18))
NULL = [*((n, (500, 500)) for n in SIZES), *((n, (200, 2000)) for n in SIZES)]
MOVED = [*((n, (500, 500)) for n in SIZES), ((8, 8), (200, 2000))]
SHARES = (0.4, 0.6)
OUT = Path("results/where")
_grid = np.indices((cal.GRID, cal.GRID)).reshape(2, -1).T
AREAS = [(np.linalg.norm(_grid - c, axis=1) <= RADIUS).reshape(cal.GRID, cal.GRID)
         for c in cal.CENTRES]


def make(rng, sizes, cells, variation, moved=0.0):
    a, b = (cal.make_patients(rng, n, c, *cal.VARIATION[variation], moved=m)
            for n, c, m in zip(sizes, cells, (0.0, moved), strict=True))
    return np.concatenate([a, b]), np.arange(sum(sizes)) >= sizes[0]


def alone(blocks, is_b, seed):
    """The lowest p of any grid cell when each one is tested alone. For comparison only."""
    maps = gaussian_filter(blocks, (0, SIGMA, SIGMA), mode="constant").reshape(len(blocks), -1)
    maps /= maps.sum(axis=1, keepdims=True)
    rows = np.vstack([is_b, shuffled_labels(is_b, np.zeros(len(is_b)), N_PERM, seed)])
    size = np.abs((rows / is_b.sum() - ~rows / (~is_b).sum()) @ maps)
    return ((size >= size[0] - 1e-12).sum(axis=0) / (1 + N_PERM)).min()


def null_run(job):
    sizes, cells, variation, seq = job
    rng = np.random.default_rng(seq)
    blocks, is_b = make(rng, sizes, cells, variation)
    seed = int(rng.integers(2**31))
    r = where(blocks, is_b, SIGMA, n_perm=N_PERM, seed=seed)
    return (*sizes, *cells, variation, r["p"].min(), alone(blocks, is_b, seed),
            compare(blocks, is_b, SIGMA, n_perm=N_PERM, seed=seed)["p"])


def moved_run(job):
    sizes, cells, variation, moved, seq = job
    rng = np.random.default_rng(seq)
    blocks, is_b = make(rng, sizes, cells, variation, moved)
    seed = int(rng.integers(2**31))
    r = where(blocks, is_b, SIGMA, n_perm=N_PERM, seed=seed)
    marked, up = r["p"] <= ALPHA, r["diff"] > 0
    grows, shrinks = (marked & up)[AREAS[0]].any(), (marked & ~up)[AREAS[1]].any()
    unchanged = marked[AREAS[2]].any() or marked[AREAS[3]].any()
    return (*sizes, *cells, variation, moved, int(grows), int(shrinks), int(unchanged),
            int(marked.any()), compare(blocks, is_b, SIGMA, n_perm=N_PERM, seed=seed)["p"])


def jobs(settings, seed, runs):
    roots = np.random.SeedSequence(seed).spawn(len(settings))
    return [(*s, seq) for s, root in zip(settings, roots, strict=True) for seq in root.spawn(runs)]


def write(name, columns, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def read(name, n_keys):
    out = defaultdict(list)
    with (OUT / name).open(newline="") as f:
        for row in list(csv.reader(f))[1:]:
            out[tuple(row[:n_keys])].append([float(x) for x in row[n_keys:]])
    return {k: np.array(v) for k, v in out.items()}


def interval(hits):
    low, high = wilson(int(np.sum(hits)), len(hits))
    return np.mean(hits), low, high


def text(hits):
    return "{:.1%} ({:.1%} to {:.1%})".format(*interval(hits))


def right_rate(a, b):
    """The exact rate of p at or below 0.05 when labels can be swapped freely."""
    splits = comb(a + b, a) // (2 if a == b else 1)
    return (splits // 20) / splits


def save(name, lines):
    (OUT / name).write_text("\n".join(lines) + "\n")
    print("\n".join(lines), end="\n\n")


def tables():
    lines = ["| Patients | Cells per patient | Variation | Any grid cell marked | Right rate "
             "| Reading | Each grid cell alone | compare() |", "|---|---|---|---|---|---|---|---|"]
    failed = 0
    for (a, b, ca, cb, v), x in read("null.csv", 5).items():
        rate, right = interval(x[:, 0] <= ALPHA), right_rate(int(a), int(b))
        reading = ("FAILED, too many" if rate[1] > ALPHA else "cautious" if rate[2] < right
                   else "ok")
        failed += reading.startswith("FAILED")
        cells = "500 each" if ca == cb else f"{ca} against {cb}"
        lines.append(f"| {a} vs {b} | {cells} | {v} | {text(x[:, 0] <= ALPHA)} | {right:.1%} "
                     f"| {reading} | {np.mean(x[:, 1] <= ALPHA):.0%} "
                     f"| {np.mean(x[:, 2] <= ALPHA):.1%} |")
    save("null.md", [*lines, "", f"{failed} of {len(lines) - 2} settings failed."])

    lines = ["| Patients | Cells per patient | Variation | Moved | Growing area found "
             "| Shrinking area found | Both | Unchanged area marked | compare() finds one |",
             "|---|---|---|---|---|---|---|---|---|"]
    bad, both_say, only_map, only_compare, total = 0, 0, 0, 0, 0
    for (a, b, ca, cb, v, moved), x in read("moved.csv", 6).items():
        up, down, wrong, anything, p = x.T
        bad += interval(wrong)[1] > ALPHA
        both_say += np.sum((anything > 0) & (p <= ALPHA))
        only_map += np.sum((anything > 0) & (p > ALPHA))
        only_compare += np.sum((anything == 0) & (p <= ALPHA))
        total += len(x)
        cells = "500 each" if ca == cb else f"{ca} against {cb}"
        flag = " FAILED" if interval(wrong)[1] > ALPHA else ""
        lines.append(f"| {a} vs {b} | {cells} | {v} | {float(moved):.0%} | {np.mean(up):.0%} "
                     f"| {np.mean(down):.0%} | {np.mean((up > 0) & (down > 0)):.0%} "
                     f"| {text(wrong)}{flag} | {np.mean(p <= ALPHA):.0%} |")
    save("moved.md", [
        *lines, "", f"An unchanged area is marked too often in {bad} of {len(lines) - 2} settings.",
        "", f"In {total:,.0f} runs, both methods found something in {both_say / total:.0%}, only "
        f"`where()` in {only_map / total:.1%} and only `compare()` in {only_compare / total:.1%}."])


def extra_run(job):
    """where(), compare() and compare() with equal weights on one dataset without a change."""
    sizes, cells, variation, seq = job
    rng = np.random.default_rng(seq)
    blocks, is_b = make(rng, sizes, cells, variation)
    seed = int(rng.integers(2**31))
    return (*sizes, *cells, variation, where(blocks, is_b, SIGMA, n_perm=N_PERM,
                                             seed=seed)["p"].min(),
            *(compare(blocks, is_b, SIGMA, n_perm=N_PERM, seed=seed, equal_weight=w)["p"]
              for w in (False, True)))


def extra(workers):
    """Not in the plan. Added after two settings with 6 against 18 patients failed."""
    again = jobs([((6, 18), (500, 500), "low")], SEED_AGAIN, 20 * RUNS)
    uneven = jobs([((6, 18), c, v) for c, v in product(((200, 2000), (2000, 200)), cal.VARIATION)],
                  SEED_UNEVEN, RUNS)
    with ProcessPoolExecutor(workers) as pool:
        write("extra.csv", ["group_a", "group_b", "cells_a", "cells_b", "variation", "lowest_p",
                            "p_compare", "p_compare_equal_weight"],
              pool.map(extra_run, again + uneven, chunksize=16))
    lines = ["| Patients | Cells per patient | Variation | Runs | where() | compare() "
             "| compare(), equal weights |", "|---|---|---|---|---|---|---|"]
    for (a, b, ca, cb, v), x in read("extra.csv", 5).items():
        cells = "500 each" if ca == cb else f"{ca} against {cb}"
        lines.append(f"| {a} vs {b} | {cells} | {v} | {len(x):,} | "
                     + " | ".join(text(x[:, i] <= ALPHA) for i in range(3)) + " |")
    save("extra.md", lines)


def example(out):
    """A made-up example for the documentation, with the outlines."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    blocks, is_b = make(np.random.default_rng(SEED_MOVED), (16, 16), (500, 500), "low", 0.4)
    r = where(blocks, is_b, SIGMA, n_perm=9999, seed=SEED_MOVED)
    fig, ax = plt.subplots(figsize=(5.2, 4.2), layout="constrained")
    top = np.abs(r["diff"]).max()
    im = ax.imshow(r["diff"].T, origin="lower", cmap="RdBu_r", vmin=-top, vmax=top)
    ax.contour((r["p"] <= ALPHA).T.astype(float), levels=[0.5], colors="black", linewidths=1.5)
    for c, name in zip(cal.CENTRES, ("grows", "shrinks", "unchanged", "unchanged"), strict=True):
        ax.annotate(name, c + [0, 6.5], ha="center", fontsize=9)
    ax.set(xticks=[], yticks=[], title="Made-up cells, 16 against 16 patients")
    fig.colorbar(im, ax=ax, label="difference in share")
    fig.savefig(out, dpi=130)


def cohort(figure):
    """Part 3: the main comparison of the large cohort. Exploratory."""
    import large_cohort as lc
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    obs, xy = lc.read(lc.PATH)
    samples = lc.one_sample_each(obs)
    blocks, is_b, bounds = lc.grid(obs, xy, samples)
    keep = (samples["cohort"] == "4.0").to_numpy()
    r = where(blocks[keep], is_b[keep], SIGMA, stratum=samples["pool"].astype(str)[keep].to_numpy(),
              n_perm=9999, seed=SEED_COHORT)
    marked, up = r["p"] <= ALPHA, r["diff"] > 0
    used = blocks[keep].sum(axis=0) > 0
    info = {"cases": int(is_b[keep].sum()), "controls": int((~is_b[keep]).sum()), "n_perm": 9999,
            "seed": SEED_COHORT, "grid_cells": int(marked.size), "with_cells": int(used.sum()),
            "marked": int(marked.sum()), "marked_with_cells": int((marked & used).sum()),
            "higher": int((marked & up).sum()), "lower": int((marked & ~up).sum()),
            "lowest_p": float(r["p"].min()), "bounds": bounds}
    (OUT / "cohort.json").write_text(json.dumps(info, indent=1) + "\n")
    save("cohort.md", [
        "| Lupus cohort, 52 cases against 44 controls | Grid cells |", "|---|---|",
        f"| On the map | {marked.size:,} |", f"| With at least one cell | {used.sum():,} |",
        f"| Marked, higher share in cases | {info['higher']} |",
        f"| Marked, lower share in cases | {info['lower']} |", "",
        f"The marked grid cells cover {info['marked_with_cells'] / used.sum():.0%} of the grid "
        f"cells that hold cells. The lowest adjusted p is {info['lowest_p']:.4f}, with 9999 "
        "shuffles."])
    fig, ax = plt.subplots(figsize=(5.6, 4.4), layout="constrained")
    top = np.abs(r["diff"]).max()
    look = {"origin": "lower", "extent": bounds}
    im = ax.imshow(r["diff"], cmap="RdBu_r", vmin=-top, vmax=top, aspect="auto", **look)
    ax.contour(marked.astype(float), levels=[0.5], colors="black", linewidths=1.3, **look)
    ax.set(xticks=[], yticks=[], xlabel="UMAP 1", ylabel="UMAP 2",
           title="Lupus patients minus healthy people, exploratory")
    fig.colorbar(im, ax=ax, label="difference in share of cells")
    fig.savefig(figure, dpi=130)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--runs", type=int, default=RUNS)
    ap.add_argument("--cohort", action="store_true")
    ap.add_argument("--extra", action="store_true")
    ap.add_argument("--tables-only", action="store_true")
    args = ap.parse_args()
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
        raise SystemExit("set OPENBLAS_NUM_THREADS=1 first")
    OUT.mkdir(parents=True, exist_ok=True)
    if args.cohort:
        return cohort(Path("figures/where_cohort.png"))
    if args.extra:
        return extra(args.workers)
    if not args.tables_only:
        null = [(n, c, v) for (n, c), v in product(NULL, cal.VARIATION)]
        moved = [(n, c, v, m) for (n, c), v, m in product(MOVED, cal.VARIATION, SHARES)]
        keys = ["group_a", "group_b", "cells_a", "cells_b", "variation"]
        with ProcessPoolExecutor(args.workers) as pool:
            write("null.csv", [*keys, "lowest_p", "lowest_p_alone", "p_compare"],
                  pool.map(null_run, jobs(null, SEED_NULL, args.runs), chunksize=8))
            write("moved.csv", [*keys, "moved", "grows_found", "shrinks_found", "unchanged_marked",
                                "any_marked", "p_compare"],
                  pool.map(moved_run, jobs(moved, SEED_MOVED, args.runs), chunksize=8))
    tables()
    example(Path("figures/where_example.png"))


if __name__ == "__main__":
    main()
