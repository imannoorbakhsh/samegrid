"""Merge shards into the README table."""
import json
import sys
from collections import defaultdict
from pathlib import Path


def wilson(k, n, z=1.96):
    """Return the 95% Wilson interval (low, high) for a rate of k out of n."""
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / d
    return max(0.0, mid - half), min(1.0, mid + half)


def load(folder="results/shards"):
    """Return {scenario: [(naive alarm, samegrid alarm), ...]} from a full set of shards."""
    files = sorted(Path(folder).glob("*.json"))
    n = len(files)
    if n == 0 or [f.stem for f in files] != [f"{i:03d}-of-{n:03d}" for i in range(n)]:
        raise SystemExit(f"{folder}: shards missing or from different runs: "
                         f"{[f.name for f in files]}")
    rows = defaultdict(list)
    for f in files:
        for name, naive, block in json.loads(f.read_text()):
            rows[name].append((naive <= 0.05, block <= 0.05))
    return rows


def main(folder="results/shards"):
    """Print the table of alarm rates from the shards in a folder."""
    rows = load(folder)
    print("| Scenario | Repeats | Naive test | samegrid (95% interval) |")
    print("|---|---|---|---|")
    for name in sorted(rows):
        n = len(rows[name])
        naive, block = (sum(c) for c in zip(*rows[name], strict=True))
        lo, hi = wilson(block, n)
        print(f"| {name} | {n} | {naive / n:.1%} | {block / n:.1%} ({lo:.1%} to {hi:.1%}) |")


if __name__ == "__main__":
    main(*sys.argv[1:])
