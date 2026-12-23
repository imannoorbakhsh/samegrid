"""Draw Figure 1 (alarm rates) and Figure 2 (simulated cells)."""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from samegrid.core import compare, density, simulate_cells
from samegrid.summarise import load, wilson

NAIVE, BLOCK = "#c44e52", "#4c72b0"
LABELS = {"ships_null": "ships", "cells_null": "cells"}


def false_alarms(shards, out):
    rows = load(shards)
    names = list(LABELS)
    fig, ax = plt.subplots(figsize=(7, 4.2), layout="constrained")
    for col, label, colour, dx in [(0, "naive: shuffle points", NAIVE, -0.2),
                                   (1, "samegrid: shuffle days or patients", BLOCK, 0.2)]:
        for i, name in enumerate(names):
            n = len(rows[name])
            k = sum(r[col] for r in rows[name])
            lo, hi = wilson(k, n)
            rate = k / n
            ax.bar(i + dx, 100 * rate, 0.38, color=colour, label=label if i == 0 else None)
            ax.errorbar(i + dx, 100 * rate, color="black", capsize=4,
                        yerr=[[100 * (rate - lo)], [100 * (hi - rate)]])
            ax.text(i + dx, 100 * hi + 2, f"{rate:.1%}", ha="center")
    ax.axhline(5, color="black", ls="--", lw=1, label="5% target")
    ax.set_xticks(range(len(names)), [f"{LABELS[n]}\n{len(rows[n])} repeats" for n in names])
    ax.set(ylabel="False alarms (%)", ylim=(0, 115), title="Alarms when nothing changed")
    fig.legend(loc="outside lower center", ncols=3, frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(out / "false_alarms.png", dpi=150)


def cells(out, seed=7, n=8, effect=0.3, sigma=2.0):
    rng = np.random.default_rng(seed)
    a, b = simulate_cells(rng, n), simulate_cells(rng, n, effect=effect)
    r = compare(np.concatenate([a, b]), np.arange(2 * n) >= n, sigma, seed=seed)
    maps = [density(g.sum(axis=0), sigma) for g in (a, b)]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6), layout="constrained")
    top = max(m.max() for m in maps)
    for ax, m, title in zip(axes, maps, ("Group A", "Group B"), strict=False):
        im = ax.imshow(m, origin="lower", cmap="viridis", vmin=0, vmax=top)
        ax.set_title(f"{title}, {n} simulated patients")
    fig.colorbar(im, ax=axes[:2], label="share of cells")
    lim = np.abs(r["diff"]).max()
    im = axes[2].imshow(r["diff"], origin="lower", cmap="RdBu_r", vmin=-lim, vmax=lim)
    axes[2].set_title(f"B minus A, p = {r['p']:.3f}")
    fig.colorbar(im, ax=axes[2], label="difference")
    for ax in axes:
        ax.set(xticks=[], yticks=[])
    fig.suptitle(f"Simulated cells, {effect:.0%} moved into one cell type")
    fig.savefig(out / "cells.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", default="results/shards")
    ap.add_argument("--out", type=Path, default=Path("figures"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    false_alarms(args.shards, args.out)
    cells(args.out)
