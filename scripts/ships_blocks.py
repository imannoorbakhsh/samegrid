"""Real ships: the same three comparisons with days, then whole weeks, as blocks.

Reads the daily grids that ships_month.py leaves in data/grids. A week runs from
Wednesday to Tuesday. Both groups in a split have the same size, so a split and its
mirror image give the same t. The lowest exact p is therefore 2 / (number of splits).
compare() estimates p from random shuffles, so it cannot go below 1 / (1 + N_PERM) and
can land slightly to either side of the exact value.
"""
import argparse
import json
from datetime import date
from math import comb
from pathlib import Path

import numpy as np
from ships import SIGMA
from ships_month import N_PERM, SEED, days

from samegrid.core import compare

ALL = days(28)
SPLITS = {
    "June vs July": (ALL[:28], ALL[28:]),
    "Within June": (ALL[:14], ALL[14:28]),
    "Within July": (ALL[28:42], ALL[42:]),
}


def lowest_p(n_splits):
    return max(2 / n_splits, 1 / (1 + N_PERM))


def span(group):
    a, b = date.fromisoformat(group[0]), date.fromisoformat(group[-1])
    return f"{a.day}-{b.day} {a:%B}"


def run_split(a, b, grids):
    """Run compare() on days (shuffled within weekdays) and on whole weeks."""
    blocks = np.stack([grids[d] for d in a + b])
    is_b = np.arange(len(blocks)) >= len(a)
    weekday = [date.fromisoformat(d).weekday() for d in a + b]
    day = compare(blocks, is_b, SIGMA, stratum=weekday, n_perm=N_PERM, seed=SEED)
    weeks = blocks.reshape(-1, 7, *blocks.shape[1:]).sum(axis=1)
    week = compare(weeks, is_b[::7], SIGMA, n_perm=N_PERM, seed=SEED)
    k = len(a) // 7  # weeks per group, and also days per weekday per group
    return {"group_a": a, "group_b": b, "t": day["t"], "t_weeks": week["t"],
            "p_days": day["p"], "lowest_p_days": lowest_p(comb(2 * k, k) ** 7),
            "p_weeks": week["p"], "lowest_p_weeks": lowest_p(comb(2 * k, k))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grids", type=Path, default=Path("data/grids"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    args = ap.parse_args()
    grids = {d: np.load(args.grids / f"{d}.npz")["counts"] for d in ALL}
    results = {name: run_split(a, b, grids) for name, (a, b) in SPLITS.items()}
    lines = ["| Comparison (2020) | t | p, days (lowest) | p, weeks (lowest) |",
             "|---|---|---|---|"]
    for name, r in results.items():
        lines.append(f"| {name}: {span(r['group_a'])} vs {span(r['group_b'])} | {r['t']:.3f} "
                     f"| {r['p_days']:.4f} ({r['lowest_p_days']:.4f}) "
                     f"| {r['p_weeks']:.4f} ({r['lowest_p_weeks']:.4f}) |")
    info = {"n_perm": N_PERM, "seed": SEED, "sigma_cells": SIGMA, "splits": results}
    (args.out / "ships_blocks.json").write_text(json.dumps(info, indent=1) + "\n")
    (args.out / "ships_blocks.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
