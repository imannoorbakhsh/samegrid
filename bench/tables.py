"""Tables and plot from bench.csv. Run it alone to redo them without new measurements."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAMES = {"old": "old compare()", "new": "new compare()", "new16": "new compare(), batch=16",
         "core": "core speed only",
         "memory": "memory speed only"}
COLOURS = {"old": "#c44e52", "new": "#4c72b0", "new16": "#55a868", "core": "#888888",
           "memory": "#dd8452"}
SWEEP_KEY = {"grid": "ny", "samples": "samples", "shuffles": "n_perm", "sigma": "sigma"}


def load(path):
    """Rows grouped by (part, setting, version, x), where x is the value that changes."""
    groups = defaultdict(list)
    with path.open(newline="") as f:
        for r in csv.DictReader(f):
            x = {"compare": None, "sweep": SWEEP_KEY.get(r["setting"]), "workers": "workers",
                 "blas": "blas_threads", "threads": "threads", "batch": "batch",
                 "calibration": "workers"}[r["part"]]
            groups[r["part"], r["setting"], r["version"], float(r[x]) if x else 0].append(r)
    return groups


def values(rows, key="seconds"):
    return [float(r[key]) for r in rows]


def spread(v, digits=2):
    return f"{median(v):.{digits}f} ({min(v):.{digits}f} to {max(v):.{digits}f})"


def pick(groups, part, setting=None):
    """{version: {x: rows}} for one part."""
    out = defaultdict(dict)
    for (p, s, name, x), rows in sorted(groups.items()):
        if p == part and setting in (None, s):
            out[name][x] = rows
    return out


def same_p(*rows):
    return "yes" if len({(r["p"]) for group in rows for r in group}) == 1 else "NO"


def compare_table(groups):
    lines = ["| Case | Version | Seconds, median (range) | Shuffles per second | Peak memory (MB) "
             "| Added by the call (MB) | Speedup | Same p |", "|---|---|---|---|---|---|---|---|"]
    short = ["| Made-up cells | Before | After | Speedup | Same p |", "|---|---|---|---|---|"]
    for case in sorted({k[1] for k in groups if k[0] == "compare"}):
        data = pick(groups, "compare", case)
        rows = {name: data[name][0] for name in ("old", "new") if name in data}
        mid = {name: median(values(r)) for name, r in rows.items()}
        for name, r in rows.items():
            gain = f"{mid['old'] / mid['new']:.0f}x" if name == "new" and "old" in mid else ""
            same = same_p(*rows.values()) if gain else ""
            lines.append(
                f"| {case} | {name} | {spread(values(r))} | {int(r[0]['n_perm']) / mid[name]:,.0f} "
                f"| {median(values(r, 'peak_mb')):.0f} | {median(values(r, 'extra_mb')):.0f} "
                f"| {gain} | {same} |")
        if len(rows) == 2:
            r = rows["new"][0]
            short.append(f"| {r['samples']} samples, {r['ny']} x {r['nx']} grid "
                         f"| {mid['old']:.1f} s | {mid['new']:.2f} s "
                         f"| {mid['old'] / mid['new']:.0f}x | {same_p(*rows.values())} |")
    return lines, short


def sweep_range(groups):
    """The smallest and largest speedup over all settings of the sweep."""
    gains = []
    for setting in SWEEP_KEY:
        data = pick(groups, "sweep", setting)
        gains += [median(values(data["old"][x])) / median(values(data["new"][x]))
                  for x in data["old"]]
    return (f"With other grids, sample numbers, shuffles and smoothing it was {min(gains):.0f}x "
            f"to {max(gains):.0f}x.")


def calibration_gain(groups):
    data = pick(groups, "calibration")
    gain = median(values(data["old"][1])) / median(values(data["new"][1]))
    return f"With one worker, the new version makes the whole calibration {gain:.2f}x faster."


def sweep_table(groups):
    lines = ["| What grows | Value | Old (s) | New (s) | Speedup | Same p |",
             "|---|---|---|---|---|---|"]
    for setting in SWEEP_KEY:
        data = pick(groups, "sweep", setting)
        for x in data["old"]:
            old, new = data["old"][x], data["new"][x]
            a, b = median(values(old)), median(values(new))
            label = f"{x:.0f} x {x:.0f}" if setting == "grid" else f"{x:g}"
            if setting == "shuffles":
                label = f"{x:.0f}"
            lines.append(f"| {setting} | {label} | {a:.2f} | {b:.3f} | {a / b:.0f}x "
                         f"| {same_p(old, new)} |")
    return lines


def batch_table(groups):
    lines = ["| Grid | Shuffles per batch | Seconds, median (range) | Added by the call (MB) |",
             "|---|---|---|---|"]
    for grid in sorted({k[1] for k in groups if k[0] == "batch"}):
        for x, rows in pick(groups, "batch", grid)["new"].items():
            lines.append(f"| {grid} | {x:.0f} | {spread(values(rows))} "
                         f"| {median(values(rows, 'extra_mb')):.0f} |")
    return lines


def scaling_table(groups, part, header, setting=None):
    """Speedup against one worker or thread of the same version, and efficiency."""
    calls = part == "workers"
    lines = [f"| Work | {header} | Seconds, median (range) | Speedup | Efficiency |"
             + (" One call (s) | First call starts after (s) |" if calls else ""),
             "|---|---|---|---|---|" + ("---|---|" if calls else "")]
    data = pick(groups, part, setting)
    for name in [n for n in NAMES if n in data]:
        base = median(values(data[name][1]))
        for x, rows in data[name].items():
            gain = base / median(values(rows))
            line = (f"| {NAMES[name]} | {x:.0f} | {spread(values(rows))} | {gain:.2f}x "
                    f"| {gain / x:.0%} |")
            if calls:
                line += (f" {median(values(rows, 'call_seconds')):.3f} "
                         f"| {median(values(rows, 'start_seconds')):.3f} |")
            lines.append(line)
    return lines


def plot(groups, out):
    fig, axes = plt.subplots(2, 2, figsize=(10, 7.4), layout="constrained")
    for ax, setting, label in zip(axes.flat, ("grid", "samples", "shuffles"),
                                  ("grid cells per side", "samples", "shuffles"), strict=False):
        data = pick(groups, "sweep", setting)
        for name in ("old", "new"):
            xs = list(data[name])
            ax.plot(xs, [median(values(data[name][x])) for x in xs], "o-", color=COLOURS[name],
                    label=NAMES[name])
        ax.set(xscale="log", yscale="log", xlabel=label, ylabel="seconds per call",
               title=f"More {'grid cells' if setting == 'grid' else setting}")
        ax.set_xticks(xs, [f"{x:.0f}" for x in xs])
        ax.minorticks_off()
        if setting == "samples":
            ax.set_yticks([0.2, 0.5, 1, 2, 5], ["0.2", "0.5", "1", "2", "5"])
        ax.grid(alpha=0.3)
    axes[0, 0].legend(frameon=False)
    ax = axes[1, 1]
    ax.plot([1, 8], [1, 8], "--", color="black", lw=1, label="perfect")
    lines = [(name, data, "-", NAMES[name]) for name, data in pick(groups, "workers").items()]
    lines += [(name, data, ":", f"calibration, {name}")
              for name, data in pick(groups, "calibration").items()]
    for name, data, style, label in sorted(lines, key=lambda x: (x[2], list(NAMES).index(x[0]))):
        base = median(values(data[1]))
        ax.plot(list(data), [base / median(values(r)) for r in data.values()], "o" + style,
                color=COLOURS[name], label=label)
    ax.set(xlabel="worker processes", ylabel="speedup against 1 worker", title="More workers",
           xticks=[1, 2, 4, 8])
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    fig.savefig(out, dpi=130)


def write(folder):
    published = folder.resolve() == Path("results/bench").resolve()
    figure = Path("figures/scaling.png") if published else folder / "scaling.png"
    groups = load(folder / "bench.csv")
    parts = {k[0] for k in groups}
    both = {k[2] for k in groups} >= {"old", "new"}
    machine = json.loads((folder / "machine.json").read_text())
    packages = ", ".join(f"{k} {v}" for k, v in machine["packages"].items())
    foot = ["", f"{machine['cpu']}, Python {machine['python']}, {packages}."]

    def save(name, lines):
        (folder / f"{name}.md").write_text("\n".join(lines) + "\n")
        print("\n".join(lines), end="\n\n")

    if "compare" in parts:
        full, short = compare_table(groups)
        save("compare", full + foot)
        if both:
            save("short", short + (["", sweep_range(groups)] if "sweep" in parts else []))
    if "sweep" in parts and both:
        save("sweep", sweep_table(groups))
    if "batch" in parts:
        save("batch", batch_table(groups))
    for part, header in (("workers", "Workers"), ("blas", "BLAS threads"),
                         ("calibration", "Workers")):
        if part in parts:
            extra = ["", calibration_gain(groups)] if part == "calibration" and both else []
            save(part, scaling_table(groups, part, header) + extra)
    if "threads" in parts:
        save("threads_cells", scaling_table(groups, "threads", "Threads", "cells"))
        save("threads_large", scaling_table(groups, "threads", "Threads", "large"))
    if {"sweep", "workers", "calibration"} <= parts and both:
        plot(groups, figure)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", type=Path, default=Path("results/bench"))
    write(ap.parse_args().folder)
