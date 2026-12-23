"""June against July in 2019, 2020 and 2021. Design and reading rule: docs/control_years.md."""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from fetch_control import year_days
from ships import SIGMA
from ships_blocks import run_split, span
from ships_month import N_PERM, SEED

YEARS = (2019, 2020, 2021)
CHANGED = 2020


def splits(year):
    d = year_days(year)
    return {"June vs July": (d[:28], d[28:]), "Within June": (d[:14], d[14:28]),
            "Within July": (d[28:42], d[42:])}


def verdict(t):
    """The rule from docs/control_years.md, fixed before the data was seen."""
    others = [v for y, v in t.items() if y != CHANGED]
    if t[CHANGED] >= 1.5 * max(others):
        return "clearly larger"
    if t[CHANGED] <= 1.2 * min(others):
        return "similar"
    return "mixed"


def load_year(year, folder):
    days = year_days(year)
    missing = [d for d in days if not ((folder / f"{d}.npz").exists()
                                       and (folder / f"{d}.parquet").exists())]
    if missing:
        raise SystemExit(f"missing days, not filled in: {missing}")
    grids = {d: np.load(folder / f"{d}.npz")["counts"] for d in days}
    ships = {d: pl.read_parquet(folder / f"{d}.parquet")["ship"].n_unique() for d in days}
    return grids, ships


def figure(results, out):
    fig, ax = plt.subplots(figsize=(6.5, 3.8), layout="constrained")
    looks = {"June vs July": ("o", "#c44e52", 0), "Within June": ("s", "#4c72b0", -0.12),
             "Within July": ("^", "#55a868", 0.12)}
    for name, (marker, colour, dx) in looks.items():
        ax.scatter([i + dx for i in range(len(YEARS))],
                   [results[str(y)]["splits"][name]["t"] for y in YEARS],
                   marker=marker, color=colour, s=70, label=name, zorder=3)
    labels = [f"{y}\nroutes changed 1 July" if y == CHANGED else str(y) for y in YEARS]
    ax.set_xticks(range(len(YEARS)), labels)
    ax.set(ylabel="difference t", xlim=(-0.5, len(YEARS) - 0.5), ylim=(0, None),
           title="Cargo ships and tankers, difference between periods")
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.legend(loc="outside lower center", ncols=3, frameon=False)
    fig.savefig(out, dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grids", type=Path, default=Path("data/grids"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--figure", type=Path, default=Path("figures/control_years.png"))
    args = ap.parse_args()

    results = {}
    for year in YEARS:
        grids, ships = load_year(year, args.grids)
        positions = {d: int(g.sum()) for d, g in grids.items()}
        half = np.median(list(positions.values())) / 2
        results[str(year)] = {
            "days_used": len(grids), "ships_per_day": ships, "positions_per_day": positions,
            "low_days": [d for d, n in positions.items() if n < half],
            "splits": {k: run_split(a, b, grids) for k, (a, b) in splits(year).items()}}
    t = {y: results[str(y)]["splits"]["June vs July"]["t"] for y in YEARS}
    info = {"sigma_cells": SIGMA, "n_perm": N_PERM, "seed": SEED, "verdict_2020": verdict(t),
            "years": results}
    (args.out / "control_years.json").write_text(json.dumps(info, indent=1) + "\n")

    short = ["| Year | Days | Ships per day, median (range) | June vs July t | p, days | p, weeks "
             "| Within June t | Within July t |", "|---|---|---|---|---|---|---|---|"]
    full = ["| Year | Comparison | t | p, days (lowest) | p, weeks (lowest) |",
            "|---|---|---|---|---|"]
    for y in YEARS:
        r = results[str(y)]
        n, s = list(r["ships_per_day"].values()), r["splits"]
        main_split = s["June vs July"]
        short.append(f"| {y} | {r['days_used']} | {np.median(n):.0f} ({min(n)} to {max(n)}) "
                     f"| {main_split['t']:.3f} | {main_split['p_days']:.4f} "
                     f"| {main_split['p_weeks']:.4f} | {s['Within June']['t']:.3f} "
                     f"| {s['Within July']['t']:.3f} |")
        for name, x in s.items():
            full.append(f"| {y} | {name}: {span(x['group_a'])} vs {span(x['group_b'])} "
                        f"| {x['t']:.3f} | {x['p_days']:.4f} ({x['lowest_p_days']:.4f}) "
                        f"| {x['p_weeks']:.4f} ({x['lowest_p_weeks']:.4f}) |")
    (args.out / "control_years.md").write_text("\n".join(short) + "\n")
    (args.out / "control_years_full.md").write_text("\n".join(full) + "\n")
    figure(results, args.figure)
    print("\n".join([*short, "", *full, "", f"2020 against 2019 and 2021: {verdict(t)}"]))
    print("days under half the median:", {y: results[str(y)]["low_days"] for y in YEARS})


if __name__ == "__main__":
    main()
