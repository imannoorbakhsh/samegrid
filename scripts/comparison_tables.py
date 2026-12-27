"""Tables and figures from results/comparison/*.csv. The rules are in docs/comparison.md."""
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
from calibration_sizes import N_PERM, SIZES, VARIATION
from scipy.stats import binom, binomtest

from samegrid.blocks import lowest_p
from samegrid.summarise import wilson

OUT, FIGURES, ALPHA = Path("results/comparison"), Path("figures"), 0.05
OURS, OTHER = "#4c72b0", "#dd8452"


def read(name):
    with (OUT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def save(name, lines):
    (OUT / name).write_text("\n".join(lines) + "\n")
    print("\n".join(lines), end="\n\n")


def rate(k, n):
    lo, hi = wilson(k, n)
    return f"{k / n:.1%} ({lo:.1%} to {hi:.1%})"


def predicted(n):
    """Alarm rate if labels can be swapped freely and p comes from N_PERM random shuffles.

    The real split has an equal chance of every rank among the different splits, where a
    split and its mirror count as one. Random shuffles then move p around that rank.
    """
    splits = comb(2 * n, n) // 2
    most = round(ALPHA * (1 + N_PERM)) - 1  # so many shuffles may tie or be larger
    if splits > 10_000:
        return (most + 1) / (1 + N_PERM)
    rank = np.arange(1, splits + 1) / splits
    return float(binom.cdf(most, N_PERM, rank).mean())


def verdict(ours, other, change):
    """Which tool is better, by the rule in the design. ours and other are lists of alarms."""
    only_ours = sum(a and not b for a, b in zip(ours, other, strict=True))
    only_other = sum(b and not a for a, b in zip(ours, other, strict=True))
    n = only_ours + only_other
    p = binomtest(only_ours, n).pvalue if n else 1.0
    if p > ALPHA:
        return only_ours, only_other, p, "no clear difference"
    more = "samegrid" if only_ours > only_other else "CNA"
    less = "CNA" if more == "samegrid" else "samegrid"
    return only_ours, only_other, p, f"{more if change else less} better"


def tools_table():
    groups = defaultdict(list)
    for r in read("simulated.csv"):
        groups[r["scenario"]].append(r)
    names = {"cells_null": "Simulated, no change", "cells_15pct": "Simulated, 15% moved",
             "cells_30pct": "Simulated, 30% moved"}
    alarm = {}
    for key, rows in groups.items():
        alarm[key] = ([float(r["samegrid_p"]) <= ALPHA for r in rows],
                      [bool(r["cna_p"]) and float(r["cna_p"]) <= ALPHA for r in rows])
    too_many = [wilson(sum(a), len(a))[0] > ALPHA for a in alarm["cells_null"]]
    lines = ["| Data | Runs | samegrid alarms | CNA alarms | CNA no result | Only samegrid "
             "| Only CNA | Sign test p | Reading |", "|---|---|---|---|---|---|---|---|---|"]
    short = ["| Same data for both | samegrid alarms | CNA alarms |", "|---|---|---|"]
    for key, name in names.items():
        ours, other = alarm[key]
        short.append(f"| {name}, {len(ours)} runs | {np.mean(ours):.1%} | {np.mean(other):.1%} |")
        a, b, p, text = verdict(ours, other, key != "cells_null")
        if key != "cells_null" and ((too_many[0] and "samegrid" in text)
                                    or (too_many[1] and "CNA" in text)):
            text = "not called better, too many false alarms"
        missing = sum(not r["cna_p"] for r in groups[key])
        lines.append(f"| {name} | {len(ours)} | {rate(sum(ours), len(ours))} "
                     f"| {rate(sum(other), len(other))} | {missing} | {a} | {b} "
                     f"| {p:.2g} | {text} |")
    rows = read("kang.csv")
    ours = sum(float(r["samegrid_p"]) <= ALPHA for r in rows)
    other = sum(bool(r["cna_p"]) and float(r["cna_p"]) <= ALPHA for r in rows)
    lines.append(f"| Kang control cells, 4 against 4 | {len(rows)} | {ours} of {len(rows)} "
                 f"| {other} of {len(rows)} | {sum(not r['cna_p'] for r in rows)} | | | "
                 "| splits overlap, no test |")
    short.append(f"| Kang control cells, {len(rows)} splits, 999 shuffles | {ours} | {other} |")
    save("tools.md", lines)
    save("short.md", short)


def time_table():
    data = json.loads((OUT / "time.json").read_text())
    lines = ["| Data | Cells | samegrid (s) | CNA, graph ready (s) | CNA with graph (s) |",
             "|---|---|---|---|---|"]
    for name, case in data["cases"].items():
        s = case["seconds"]
        both = [a + b for a, b in zip(s["cna_graph"], s["cna_test"], strict=True)]
        lines.append(f"| {name} | {case['cells']:,} | {median(s['samegrid']):.3f} "
                     f"| {median(s['cna_test']):.2f} | {median(both):.2f} |")
    packages = ", ".join(f"{k} {v}" for k, v in data["packages"].items())
    save("time.md", [*lines, "", f"Median of {len(s['samegrid'])} runs, one thread, 999 shuffles. "
                     f"{data['machine']['cpu']}, {packages}."])


def calibration():
    groups = defaultdict(list)
    for r in read("null_p.csv"):
        groups[int(r["patients"]), r["variation"], r["cells"]].append(float(r["p"]))
    lines = ["| Patients | Variation | Cells per patient | Runs | Alarms (95% interval) "
             "| Expected if labels can be swapped | Reading |", "|---|---|---|---|---|---|---|"]
    low = ["| Patients | Lowest possible p, all splits | Lowest possible p, 999 shuffles |",
           "|---|---|---|"]
    for n in SIZES:
        for variation in VARIATION:
            for cells, text in (("equal", "500 each"), ("unequal", "200 against 2000")):
                p = groups[n, variation, cells]
                k = sum(x <= ALPHA for x in p)
                lo, hi = wilson(k, len(p))
                reading = ("too many" if lo > ALPHA else "cautious" if hi < ALPHA
                           else "fits 5%")
                lines.append(f"| {n} vs {n} | {variation} | {text} | {len(p)} "
                             f"| {rate(k, len(p))} | {predicted(n):.1%} | {reading} |")
        exact = lowest_p(np.arange(2 * n) >= n)
        low.append(f"| {n} vs {n} | {exact:.2g} | "
                   + ("about " if exact > 1 / (1 + N_PERM) else "")
                   + f"{max(exact, 1 / (1 + N_PERM)):.2g} |")
    save("calibration.md", lines)
    save("lowest_p.md", low)

    fig, axes = plt.subplots(1, 4, figsize=(13, 3.9), layout="constrained", sharey=True)
    looks = {("low", "equal"): ("#4c72b0", "-"), ("high", "equal"): ("#4c72b0", ":"),
             ("low", "unequal"): ("#c44e52", "-"), ("high", "unequal"): ("#c44e52", ":")}
    for ax, n in zip(axes, SIZES, strict=True):
        ax.plot([0, 1], [0, 1], color="black", lw=0.8, label="ideal")
        for (variation, cells), (colour, style) in looks.items():
            p = np.sort(groups[n, variation, cells])
            ax.step(p, np.arange(1, len(p) + 1) / len(p), where="post", color=colour, ls=style,
                    label=f"{cells} cells, {variation} variation")
        ax.axvline(ALPHA, color="grey", ls="--", lw=0.8)
        ax.set(title=f"{n} against {n} patients", xlabel="p", xlim=(0, 1), ylim=(0, 1))
    axes[0].set_ylabel("share of runs with a p this low or lower")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=5, frameon=False, fontsize=9)
    fig.suptitle("p-values of samegrid when nothing changed")
    fig.savefig(FIGURES / "null_p.png", dpi=130)


def spike():
    ours, first, other = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in read("spike_samegrid.csv"):
        ours[float(r["share"])].append(float(r["p"]) <= ALPHA)
        if r["draw"] == "0":  # the runs that CNA got too
            first[float(r["share"])].append(float(r["p"]) <= ALPHA)
    for r in read("spike_cna.csv"):
        other[float(r["share"])].append(None if not r["cna_p"] else float(r["cna_p"]) <= ALPHA)
    lines = ["| Share of cells moved | samegrid, all runs | Runs | samegrid, same runs as CNA "
             "| CNA | Runs | CNA no result |", "|---|---|---|---|---|---|---|"]
    for share, a in ours.items():
        b = other[share]
        lines.append(f"| {share:.0%} | {np.mean(a):.0%} | {len(a)} | {np.mean(first[share]):.0%} "
                     f"| {sum(x is True for x in b) / len(b):.0%} | {len(b)} "
                     f"| {sum(x is None for x in b)} |")
    enough = [s for s, a in ours.items() if np.mean(a) >= 0.8]
    lines += ["", f"Smallest tested share that samegrid detected in at least 80% of the runs: "
              f"{min(enough):.0%}." if enough else
              "samegrid did not reach 80% detection for any tested share."]
    save("spike.md", lines)
    fig, ax = plt.subplots(figsize=(6.4, 4), layout="constrained")
    for data, name, colour in ((ours, "samegrid, 700 runs per share", OURS),
                               (other, "CNA, 70 of these runs", OTHER)):
        ax.plot([100 * s for s in data],
                [100 * sum(x is True for x in v) / len(v) for v in data.values()],
                "o-", color=colour, label=name)
    ax.axhline(100 / 35, color="grey", ls="--", lw=0.8, label="1 in 35, by arithmetic")
    ax.set(xlabel="share of cells moved to B cells, in one group (%)", ylabel="detected (%)",
           ylim=(0, 102), title="Real control cells, 4 against 4 patients, 35 overlapping splits")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.savefig(FIGURES / "spike_in.png", dpi=130)


if __name__ == "__main__":
    tools_table()
    time_table()
    calibration()
    spike()
