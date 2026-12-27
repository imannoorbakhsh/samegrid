"""t of control against stimulated cells, beside its shuffled values. docs/comparison.md, part 4.

compare() does not return the shuffled values, so the same shuffles are drawn again here.
The script stops if they do not give the published p.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from fetch_cells import NAME
from real_cells import BOUNDS, N_PERM, N_PERM_NAIVE, SEED, SHAPE, SIGMA, read_cells
from scipy.ndimage import gaussian_filter

from samegrid.blocks import points_to_blocks
from samegrid.core import naive_p, shuffled_t


def shuffled_values(blocks, is_b, sigma, stratum, n_perm, seed):
    """The values of t after each shuffle, as compare() makes them."""
    rng = np.random.default_rng(seed)
    labels = np.tile(is_b, (n_perm, 1))
    for s in np.unique(stratum):
        idx = np.flatnonzero(stratum == s)
        labels[:, idx] = rng.permuted(labels[:, idx], axis=1)
    smooth = gaussian_filter(blocks, (0, sigma, sigma), mode="constant").reshape(len(blocks), -1)
    return np.concatenate([shuffled_t(smooth, smooth.sum(axis=1), part)
                           for part in np.array_split(labels, max(1, n_perm // 64))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/real_cells") / NAME)
    ap.add_argument("--published", type=Path, default=Path("results/real_cells.json"))
    ap.add_argument("--out", type=Path, default=Path("results/comparison"))
    args = ap.parse_args()
    published = json.loads(args.published.read_text())
    t, p = (published["test1"][k] for k in ("t", "p"))

    cells, _ = read_cells(args.data)
    blocks, is_b, patient = points_to_blocks(
        cells["tsne1"].astype(float), cells["tsne2"].astype(float), cells["ind"], cells["stim"],
        BOUNDS, SHAPE, stratum=cells["ind"], group_b="stim")
    values = shuffled_values(blocks, is_b, SIGMA, patient, N_PERM, SEED)
    if (1 + (values >= t - 1e-12).sum()) / (1 + N_PERM) != p:
        raise SystemExit("the shuffles are not those of the published result")
    middle, high = np.percentile(values, [50, 95])
    naive = naive_p(blocks, is_b, SIGMA, N_PERM_NAIVE, SEED)
    alarms, n = published["test2"]["alarms"], published["test2"]["splits"]

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "shuffled_t.json").write_text(json.dumps(
        {"t": t, "p": p, "median": middle, "percentile_95": high, "p_naive": naive,
         "n_perm": N_PERM, "n_perm_naive": N_PERM_NAIVE, "seed": SEED}, indent=1) + "\n")
    lines = ["| Real cells | t | t after shuffling, median (95th percentile) | samegrid "
             "| Naive test |", "|---|---|---|---|---|",
             f"| Control vs stimulated, 8 patients | {t:.2f} | {middle:.2f} ({high:.2f}) "
             f"| p = {p:.4f} | p = {naive:.3f} |",
             f"| Control only, {n} splits of 4 vs 4 patients | | | {alarms['samegrid']} of {n} "
             f"alarm | {alarms['naive']} of {n} alarm |"]
    (args.out / "real_cells.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
