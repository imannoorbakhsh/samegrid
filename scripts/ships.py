"""Map cargo and tanker traffic for two days before and after 1 July 2020.

Two days each side. Illustration only, so this script prints no p-value.
MMSI numbers are replaced with a keyed hash on read. The key is random, lives only in
memory and is never saved. This is pseudonymised data, not anonymised data.
"""
import argparse
import hashlib
import json
import secrets
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from pyproj import Transformer

from samegrid.core import density

BEFORE, AFTER = ["2020-06-16", "2020-06-17"], ["2020-07-14", "2020-07-15"]
# Fixed before looking at any data: Kattegat and the Danish straits, EPSG:25832, metres.
X0, Y0, CELL, NX, NY = 540_000, 6_030_000, 2_000, 110, 190
SIGMA = 1.0
MIN_SHIPS = 5


def read_day(path, key):
    """One position per ship per minute, moving cargo ships and tankers only."""
    cols = ["# Timestamp", "Type of mobile", "MMSI", "Latitude", "Longitude", "SOG", "Ship type"]
    raw = pl.scan_csv(path, infer_schema=False).select(cols).rename({"# Timestamp": "time"})
    raw = raw.filter(pl.col("Type of mobile").is_in(["Class A", "Class B"]))
    # Ship type is blank until the first static message, so look it up per ship.
    kinds = raw.filter(pl.col("Ship type").is_in(["Cargo", "Tanker"])).select("MMSI").unique()
    rows = (
        raw.join(kinds, on="MMSI", how="semi")
        .with_columns(pl.col("Latitude", "Longitude", "SOG").cast(pl.Float64, strict=False),
                      minute=pl.col("time").str.slice(0, 16))
        .filter(pl.col("SOG") >= 1, pl.col("Latitude").is_between(50, 62),
                pl.col("Longitude").is_between(0, 20))
        .group_by("MMSI", "minute")
        .agg(pl.col("Latitude", "Longitude").sort_by("time", "Latitude", "Longitude").first())
        .collect(engine="streaming")
    )
    names = {m: hashlib.blake2b(m.encode(), key=key, digest_size=8).hexdigest()
             for m in rows["MMSI"].unique()}
    return rows.select(ship=pl.col("MMSI").replace_strict(names), lat="Latitude", lon="Longitude")


def to_grid(rows):
    """Return positions per cell, and the set of (cell, ship) pairs."""
    x, y = Transformer.from_crs(4326, 25832, always_xy=True).transform(
        rows["lon"].to_numpy(), rows["lat"].to_numpy())
    ix, iy = np.floor((x - X0) / CELL).astype(int), np.floor((y - Y0) / CELL).astype(int)
    ok = (ix >= 0) & (ix < NX) & (iy >= 0) & (iy < NY)
    counts = np.zeros((NY, NX))
    np.add.at(counts, (iy[ok], ix[ok]), 1)
    pairs = pl.DataFrame({"cell": iy[ok] * NX + ix[ok], "ship": rows["ship"].to_numpy()[ok]})
    return counts, pairs.unique()


def few_ships(pairs):
    """True where fewer than MIN_SHIPS different ships were seen."""
    n = np.zeros(NY * NX)
    seen = pairs.unique().group_by("cell").len()
    n[seen["cell"].to_numpy()] = seen["len"].to_numpy()
    return n.reshape(NY, NX) < MIN_SHIPS


def draw(counts, hidden, titles, caption, out):
    """Two maps and their difference. Sparse cells are hidden before smoothing."""
    maps = [density(np.where(h, 0, c), SIGMA) for c, h in zip(counts, hidden, strict=True)]
    extent = [X0 / 1e3, (X0 + NX * CELL) / 1e3, Y0 / 1e3, (Y0 + NY * CELL) / 1e3]
    fig, axes = plt.subplots(1, 3, figsize=(11, 5.6), layout="constrained", sharey=True)
    top = max(np.quantile(m, 0.995) for m in maps)
    for ax, m, mask, title in zip(axes, maps, hidden, titles, strict=False):
        im = ax.imshow(np.ma.masked_where(mask, m), origin="lower", extent=extent, vmin=0,
                       vmax=top, cmap="viridis")
        ax.set_title(title, fontsize=10)
    fig.colorbar(im, ax=axes[:2], label="share of ship positions", shrink=0.8)
    diff = np.ma.masked_where(hidden[0] | hidden[1], maps[1] - maps[0])
    lim = np.quantile(np.abs(diff.compressed()), 0.99)
    im = axes[2].imshow(diff, origin="lower", extent=extent, cmap="RdBu_r", vmin=-lim, vmax=lim)
    axes[2].set_title("July minus June", fontsize=10)
    fig.colorbar(im, ax=axes[2], label="difference", shrink=0.8)
    for ax in axes:
        ax.set(facecolor="0.88", xlabel="km east, EPSG:25832")
    axes[0].set_ylabel("km north")
    fig.suptitle(f"{caption} Grey: fewer than {MIN_SHIPS} ships.", fontsize=10)
    fig.savefig(out, dpi=130)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=Path("data/raw"))
    ap.add_argument("--out", type=Path, default=Path("figures/ships.png"))
    ap.add_argument("--info", type=Path, default=Path("results/ships.json"))
    args = ap.parse_args()

    key = secrets.token_bytes(32)
    maps, hidden, info = [], [], {"cell_m": CELL, "min_ships": MIN_SHIPS, "days": {}}
    for days in (BEFORE, AFTER):
        counts, pairs = np.zeros((NY, NX)), []
        for day in days:
            path = args.raw / day / f"{day}.csv"
            c, p = to_grid(read_day(path, key))
            counts += c
            pairs.append(p)
            with path.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            info["days"][day] = {"positions_on_grid": int(c.sum()),
                                 "ships_on_grid": p["ship"].n_unique(), "sha256": digest}
            print(day, info["days"][day], flush=True)
        maps.append(counts)
        hidden.append(few_ships(pl.concat(pairs)))
    draw(maps, hidden, ("16-17 June 2020", "14-15 July 2020"),
         "Cargo ships and tankers. Two days each side. "
         "Illustration only, no significance claimed.", args.out)
    args.info.write_text(json.dumps(info, indent=1) + "\n")


if __name__ == "__main__":
    main()
