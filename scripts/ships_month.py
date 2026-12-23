"""Real ships, 28 vs 28 days: 3-30 June against 1-28 July 2020, both Wednesday to Tuesday.

The new routes started on 1 July 2020. Whole days are shuffled, within weekdays.
Each raw file is deleted once it is gridded. The files kept in data/ hold hashed ship
IDs, and the hash key is deleted at the end. Pseudonymised data, not anonymised data.
"""
import argparse
import json
import secrets
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, timedelta
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import polars as pl
from fetch_ais import fetch
from ships import CELL, NX, NY, SIGMA, draw, few_ships, read_day, to_grid

from samegrid.core import compare

JUNE, JULY = date(2020, 6, 3), date(2020, 7, 1)
N_PERM, SEED = 9999, 7


def days(n):
    return [str(start + timedelta(i)) for start in (JUNE, JULY) for i in range(n)]


def prepare(day, raw, out, key, tries=4):
    if (out / f"{day}.npz").exists() and (out / f"{day}.parquet").exists():
        return day
    csv = raw / day / f"{day}.csv"
    keep = csv.exists()
    for attempt in range(tries):
        try:
            fetch(day, raw)
            break
        except Exception as err:  # network errors come in many types
            print(f"{day}: attempt {attempt + 1} failed: {err}", flush=True)
            if attempt == tries - 1:
                raise
    counts, pairs = to_grid(read_day(csv, key))
    pairs.write_parquet(out / f"{day}.parquet")
    np.savez_compressed(out / f"{day}.npz", counts=counts)
    if not keep:
        csv.unlink()
    return day


def halves(blocks, weekday):
    """Placebo: first against second half of one month, where no route changed."""
    n = len(blocks)
    late = np.arange(n) >= n // 2
    r = compare(blocks, late, SIGMA, stratum=weekday, n_perm=N_PERM, seed=SEED)
    return {"t": r["t"], "p": r["p"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-days", type=int, default=28, help="days per side, a multiple of 7")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--raw", type=Path, default=Path("data/raw"))
    ap.add_argument("--grids", type=Path, default=Path("data/grids"))
    args = ap.parse_args()
    if args.n_days % 7:
        ap.error("--n-days must be a multiple of 7, so weekdays match")
    args.grids.mkdir(parents=True, exist_ok=True)
    key_file = args.grids / "hash.key"
    if not key_file.exists():
        key_file.write_bytes(secrets.token_bytes(32))
    key = key_file.read_bytes()

    wanted = days(args.n_days)
    with ProcessPoolExecutor(args.workers, get_context("spawn")) as pool:
        # Take days from both sides in turn, so a short run still has matched weeks.
        order = [d for pair in zip(wanted[:args.n_days], wanted[args.n_days:], strict=True)
                 for d in pair]
        jobs = [pool.submit(prepare, d, args.raw, args.grids, key) for d in order]
        for i, job in enumerate(as_completed(jobs), 1):
            print(f"{i}/{len(jobs)} {job.result()}", flush=True)

    blocks = np.stack([np.load(args.grids / f"{d}.npz")["counts"] for d in wanted])
    is_july = np.arange(len(wanted)) >= args.n_days
    weekday = np.array([date.fromisoformat(d).weekday() for d in wanted])
    r = compare(blocks, is_july, SIGMA, stratum=weekday, n_perm=N_PERM, seed=SEED)
    placebo = {}
    if args.n_days % 14 == 0:
        placebo = {"june_halves": halves(blocks[~is_july], weekday[~is_july]),
                   "july_halves": halves(blocks[is_july], weekday[is_july])}

    hidden = [few_ships(pl.concat([pl.read_parquet(args.grids / f"{d}.parquet") for d in side]))
              for side in (wanted[:args.n_days], wanted[args.n_days:])]
    counts = [blocks[~is_july].sum(axis=0), blocks[is_july].sum(axis=0)]
    draw(counts, hidden, (f"{wanted[0]} to {wanted[args.n_days - 1]}",
                          f"{wanted[args.n_days]} to {wanted[-1]}"),
         f"Cargo ships and tankers, {args.n_days} days each side.",
         Path("figures/ships_month.png"))
    info = {"days_per_side": args.n_days, "first_days": [str(JUNE), str(JULY)],
            "stratum": "weekday", "cell_m": CELL, "grid": [NY, NX], "sigma_cells": SIGMA,
            "n_perm": N_PERM, "seed": SEED, "t": r["t"], "p": r["p"], "placebo": placebo,
            "positions_per_day": {d: int(b.sum()) for d, b in zip(wanted, blocks, strict=True)}}
    Path("results/ships_month.json").write_text(json.dumps(info, indent=1) + "\n")
    key_file.unlink()
    n = args.n_days
    lines = ["| Comparison | Days | Difference t | p |", "|---|---|---|---|",
             f"| June against July | {n} vs {n} | {r['t']:.3f} | {r['p']:.4f} |"]
    for name, x in placebo.items():
        half = n // 2
        label = f"{name.split('_')[0].title()}, first against second half"
        lines.append(f"| {label} | {half} vs {half} | {x['t']:.3f} | {x['p']:.4f} |")
    Path("results/ships_month.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
