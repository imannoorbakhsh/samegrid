"""Tables and figure from results/large_cohort/. The rules are in docs/large_cohort.md."""
import argparse
import csv
import json
from collections import defaultdict
from math import comb
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from samegrid.core import density
from samegrid.summarise import wilson

ALPHA = 0.05
NAIVE, OURS, EQUAL = "#c44e52", "#4c72b0", "#55a868"
INSIDE = {"A1": "pool", "A2": "ancestry", "A3": "cohort", "A4": "cohort and ancestry",
          "A5": "cohort"}


def exact(n):
    """The rate of p at or below 0.05 when groups are made at random."""
    splits = comb(2 * n, n) // 2
    return (splits // 20) / splits


def rate(alarms):
    low, high = wilson(sum(alarms), len(alarms))
    return sum(alarms) / len(alarms), low, high


def text(alarms):
    return "{:.1%} ({:.1%} to {:.1%})".format(*rate(alarms))


def read(path, keys, columns):
    """{keys: {column: list of alarms}}"""
    out = defaultdict(lambda: defaultdict(list))
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            for c in columns:
                out[tuple(row[k] for k in keys)][c].append(float(row[c]) <= ALPHA)
    return out


def save(folder, name, lines):
    (folder / name).write_text("\n".join(lines) + "\n")
    print("\n".join(lines), end="\n\n")


def table_a(folder, a):
    lines = ["| Analysis | Cases and controls | Shuffled inside | Cells per case and control "
             "| t | p | t, equal weights | p, equal weights |", "|---|---|---|---|---|---|---|---|"]
    for x in a["analyses"]:
        plain, equal = x["plain"], x["equal_weight"]
        lines.append(
            f"| {x['name']}{', main' if x['name'] == 'A1' else ''} | {x['cases']} and "
            f"{x['controls']} | {INSIDE[x['name']]} | {x['cells_per_case']:,.0f} and "
            f"{x['cells_per_control']:,.0f} | {plain['t']:.4f} | {plain['p']:.4f} "
            f"| {equal['t']:.4f} | {equal['p']:.4f} |")
    main = a["analyses"][0]
    crosses = (main["plain"]["p"] <= ALPHA) != (main["equal_weight"]["p"] <= ALPHA)
    lines += ["", "By the rule in the plan: "
              + ("the main analysis found a difference" if main["plain"]["p"] <= ALPHA
                 else "the main analysis FAILED to find a difference")
              + (", but it depends on equal weights and is unclear." if crosses
                 else ", with and without equal weights.")]
    both = [(x["plain"], x["equal_weight"]) for x in a["analyses"]]
    most = max(abs(p["t"] - e["t"]) for p, e in both)
    lines += ["", f"Equal weights changed t by at most {most:.4f} "
              f"and changed p in {sum(p['p'] != e['p'] for p, e in both)} of {len(both)} analyses. "
              f"The lowest p with {a['n_perm']} shuffles is {1 / (1 + a['n_perm']):.4f}."]
    save(folder, "test_a.md", lines)
    warned = [f"- {x['name']}: {w}" for x in a["analyses"] for w in x["check"].splitlines()
              if w.startswith("Warning")]
    save(folder, "warnings.md", warned or ["`check_design()` gave no warnings."])


def cells_table(folder):
    groups = defaultdict(list)
    with (folder / "cells_per_patient.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            groups[r["cohort"], r["group"]].append(int(r["cells"]))
            groups["all", r["group"]].append(int(r["cells"]))
    lines = ["| Processing cohort | Group | Patients | Cells | Per patient, median (range) |",
             "|---|---|---|---|---|"]
    lines += [f"| {c} | {g} | {len(v)} | {sum(v):,} | {median(v):,.0f} ({min(v):,} to {max(v):,}) |"
              for (c, g), v in sorted(groups.items())]
    save(folder, "cells.md", lines)


def table_b(folder, b):
    lines = ["| Controls from | Per group | Naive test | samegrid | Exact rate |",
             "|---|---|---|---|---|"]
    missed, fine = 0, []
    for (where, n), v in b.items():
        ours, naive = rate(v["p_samegrid"]), rate(v["p_naive"])
        missed += not ours[1] <= exact(int(n)) <= ours[2]
        fine += [f"{where} {n}"] if naive[1] <= 0.05 <= naive[2] else []
        lines.append(f"| {where} | {n} | {text(v['p_naive'])} | {text(v['p_samegrid'])} "
                     f"| {exact(int(n)):.1%} |")
    lines += ["", f"samegrid's interval misses the exact rate in {missed} of {len(b)} settings. "
              + (f"The naive rate fits 5% for: {', '.join(fine)}." if fine
                 else "The naive rate never fits 5%.")]
    save(folder, "test_b.md", lines)


def table_c(folder, c):
    lines = ["| Cases against controls | Difference found | With equal weights |", "|---|---|---|"]
    lines += [f"| {n} vs {n} | {text(v['p'])} | {text(v['p_equal_weight'])} |"
              for (n,), v in c.items()]
    good = rate(c["32",]["p"])[0] >= 0.8
    lines += ["", "By the rule in the plan, 32 against 32 is "
              + ("enough: the difference is found in at least 80% of the subsets." if good
                 else "NOT enough: the difference is found in less than 80% of the subsets.")]
    save(folder, "test_c.md", lines)


def table_time(folder):
    d = json.loads((folder / "time.json").read_text())
    runs = d["runs"]
    mid = {k: median(r[k] for r in runs) for k in runs[0]}

    def span(key):
        v = [r[key] for r in runs]
        return f"{median(v):.1f} ({min(v):.1f} to {max(v):.1f})"

    lines = ["| Step | Median (range) of 5 runs |", "|---|---|",
             f"| Open the file, read labels and map of {runs[0]['cells_in_file']:,} cells "
             f"| {span('open_seconds')} s |",
             f"| The same, and count {runs[0]['cells_tested']:,} cells on the grid "
             f"| {span('read_seconds')} s |",
             f"| One test, {runs[0]['patients']} patients, {d['n_perm']} shuffles "
             f"| {span('test_seconds')} s |",
             f"| Peak memory while reading | {span('peak_gb_reading')} GB |",
             f"| Peak memory, whole process | {span('peak_gb')} GB |", "",
             f"{d['machine']['cpu']}, {d['threads']} thread, a file of {d['file_gb']:.1f} GB. "
             + ", ".join(f"{k} {v}" for k, v in d["packages"].items()) + "."]
    save(folder, "time.md", lines)
    save(folder, "sentence.md", [
        f"{runs[0]['cells_in_file']:,} cells from {runs[0]['patients']} people: "
        f"{mid['read_seconds']:.0f} s to read and count, {mid['test_seconds']:.1f} s to test "
        f"({d['n_perm']} shuffles), {mid['peak_gb']:.1f} GB peak memory, on one laptop "
        f"({d['machine']['cpu'].replace('(R)', '').replace('(TM)', '')}, one thread)."])


def figure(a, b, c, out):
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.7), layout="constrained")
    maps = [density(np.array(a["maps_cohort_4"][g], dtype=float), a["sigma"])
            for g in ("controls", "cases")]
    diff, main = maps[1] - maps[0], a["analyses"][0]
    look = {"origin": "lower", "extent": a["bounds"], "aspect": "auto"}
    im = axes[0].imshow(maps[0], vmin=0, vmax=max(m.max() for m in maps), **look)
    axes[0].set_title(f"{main['controls']} controls")
    fig.colorbar(im, ax=axes[0], label="share of cells")
    top = np.abs(diff).max()
    im = axes[1].imshow(diff, cmap="RdBu_r", vmin=-top, vmax=top, **look)
    axes[1].set_title(f"{main['cases']} cases minus controls, p = {main['plain']['p']:.4f}")
    fig.colorbar(im, ax=axes[1], label="difference")
    for ax in axes[:2]:
        ax.set(xticks=[], yticks=[], xlabel="UMAP 1", ylabel="UMAP 2")

    def lines(ax, data, column, colour, label):
        n = [int(k[-1]) for k in data]
        r = np.array([rate(v[column]) for v in data.values()]) * 100
        ax.errorbar(range(len(n)), r[:, 0], yerr=[r[:, 0] - r[:, 1], r[:, 2] - r[:, 0]],
                    fmt="o-", color=colour, capsize=3, label=label)
        ax.set_xticks(range(len(n)), n)

    everyone = {k: v for k, v in b.items() if k[0] == "all cohorts"}
    lines(axes[2], everyone, "p_naive", NAIVE, "naive: shuffle cells")
    lines(axes[2], everyone, "p_samegrid", OURS, "samegrid: shuffle people")
    axes[2].set(title="Controls against controls", ylabel="false alarms (%)")
    lines(axes[3], c, "p", OURS, "samegrid")
    axes[3].set(title="Cases against controls", ylabel="difference found (%)")
    for ax in axes[2:]:
        ax.set(ylim=(-3, 103), xlabel="people per group")
        ax.grid(alpha=0.3)
        ax.legend(frameon=False, fontsize=8, loc="center right")
    fig.savefig(out, dpi=130)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", type=Path, default=Path("results/large_cohort"))
    ap.add_argument("--figure", type=Path, default=Path("figures/large_cohort.png"))
    args = ap.parse_args()
    a = json.loads((args.folder / "test_a.json").read_text())
    b = read(args.folder / "test_b.csv", ["controls", "per_group"], ["p_naive", "p_samegrid"])
    c = read(args.folder / "test_c.csv", ["per_group"], ["p", "p_equal_weight"])
    table_a(args.folder, a)
    cells_table(args.folder)
    table_b(args.folder, b)
    table_c(args.folder, c)
    if (args.folder / "time.json").exists():
        table_time(args.folder)
    figure(a, b, c, args.figure)


if __name__ == "__main__":
    main()
