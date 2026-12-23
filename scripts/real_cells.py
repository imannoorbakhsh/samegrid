"""Two tests on real blood cells. Design and reading rule: docs/real_cells.md.

Patient codes are not written to the results. Patients are numbered 0 to 7.
"""
import argparse
import csv
import gzip
import hashlib
import json
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from fetch_cells import NAME

from samegrid.blocks import lowest_p, points_to_blocks
from samegrid.core import compare, density, naive_p

BOUNDS, SHAPE, SIGMA = (-45, 44, -38, 43), (48, 48), 2.0
N_PERM, N_PERM_NAIVE, SEED, ALPHA = 9999, 999, 7, 0.05
COLUMNS = ["tsne1", "tsne2", "ind", "stim", "cluster", "cell", "multiplets"]


def read_cells(path):
    """Columns as arrays, singlets only."""
    with gzip.open(path, "rt", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    if rows[0] != COLUMNS:
        raise ValueError(f"unexpected columns: {rows[0]}")
    table = np.array(rows[1:])[:, 1:]  # the first field is the droplet barcode, not needed
    cells = dict(zip(COLUMNS, table[table[:, 6] == "singlet"].T, strict=True))
    return cells, len(table)


def four_vs_four(n=8):
    """All ways to split n patients in two equal halves, each split once."""
    return [(0, *rest) for rest in combinations(range(1, n), n // 2 - 1)]


def control_splits(blocks):
    out = []
    for half in four_vs_four(len(blocks)):
        is_b = ~np.isin(np.arange(len(blocks)), half)
        r = compare(blocks, is_b, SIGMA, n_perm=N_PERM, seed=SEED)
        out.append({"group_a": list(half), "t": r["t"], "p_samegrid": r["p"],
                    "p_naive": naive_p(blocks, is_b, SIGMA, N_PERM_NAIVE, SEED)})
    return out


def figure(blocks, is_b, test1, splits, out):
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.7), layout="constrained")
    maps = [density(blocks[g].sum(axis=0), SIGMA) for g in (~is_b, is_b)]
    look = {"origin": "lower", "extent": BOUNDS, "aspect": "auto"}
    top = max(m.max() for m in maps)
    for ax, m, title in zip(axes, maps, ("Control", "Stimulated"), strict=False):
        im = ax.imshow(m, vmin=0, vmax=top, **look)
        ax.set_title(f"{title}, 8 patients")
    fig.colorbar(im, ax=axes[1], label="share of cells")
    lim = np.abs(test1["diff"]).max()
    im = axes[2].imshow(test1["diff"], cmap="RdBu_r", vmin=-lim, vmax=lim, **look)
    axes[2].set_title(f"Stimulated minus control, p = {test1['p']:.3f}")
    fig.colorbar(im, ax=axes[2], label="difference")
    for ax in axes[:3]:
        ax.set(xticks=[], yticks=[], xlabel="t-SNE 1")
    axes[0].set_ylabel("t-SNE 2")
    order = np.arange(len(splits)) + 1
    for key, label, colour in (("p_naive", "naive: shuffle cells", "#c44e52"),
                               ("p_samegrid", "samegrid: shuffle patients", "#4c72b0")):
        axes[3].plot(order, sorted(s[key] for s in splits), "o", ms=4, color=colour, label=label)
    axes[3].axhline(ALPHA, color="black", ls="--", lw=1, label="0.05")
    axes[3].set(xlabel="splits, sorted by p", ylabel="p", ylim=(-0.03, 1.03),
                title="Control only, 35 splits of 4 vs 4")
    axes[3].legend(frameon=False, fontsize=8)
    fig.savefig(out, dpi=130)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/real_cells") / NAME)
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--figure", type=Path, default=Path("figures/real_cells.png"))
    args = ap.parse_args()

    cells, total = read_cells(args.data)
    x, y = cells["tsne1"].astype(float), cells["tsne2"].astype(float)
    blocks, is_b, patient = points_to_blocks(
        x, y, cells["ind"], cells["stim"], BOUNDS, SHAPE, stratum=cells["ind"], group_b="stim")
    test1 = compare(blocks, is_b, SIGMA, stratum=patient, n_perm=N_PERM, seed=SEED)
    splits = control_splits(blocks[~is_b])
    n = len(splits)
    alarms = {k: sum(s[f"p_{k}"] <= ALPHA for s in splits) for k in ("naive", "samegrid")}
    low1, low2 = lowest_p(is_b, patient), lowest_p(np.arange(8) >= 4)

    info = {
        "source_sha256": hashlib.sha256(args.data.read_bytes()).hexdigest(),
        "cells_in_file": total, "cells_used": len(x), "bounds": BOUNDS, "grid": SHAPE,
        "sigma_cells": SIGMA, "n_perm": N_PERM, "n_perm_naive": N_PERM_NAIVE, "seed": SEED,
        "cells_per_patient_control": blocks[~is_b].sum(axis=(1, 2)).astype(int).tolist(),
        "cells_per_patient_stimulated": blocks[is_b].sum(axis=(1, 2)).astype(int).tolist(),
        "test1": {"t": test1["t"], "p": test1["p"], "lowest_p": low1},
        "test2": {"splits": n, "alarms": alarms, "lowest_p": low2, "each": splits}}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "real_cells.json").write_text(json.dumps(info, indent=1) + "\n")
    p = sorted(s["p_naive"] for s in splits)
    lines = ["| Real cells | Naive test | samegrid | Lowest possible p for samegrid |",
             "|---|---|---|---|",
             f"| Control vs stimulated, 8 patients | not run | p = {test1['p']:.4f} | {low1:.4f} |",
             f"| Control only, {n} splits of 4 vs 4 patients | {alarms['naive']} of {n} alarm "
             f"| {alarms['samegrid']} of {n} alarm | {low2:.4f} |"]
    (args.out / "real_cells.md").write_text("\n".join(lines) + "\n")
    figure(blocks, is_b, test1, splits, args.figure)
    print("\n".join(lines))
    print(f"t = {test1['t']:.4f}, largest naive p over the splits = {p[-1]:.4f}")


if __name__ == "__main__":
    main()
