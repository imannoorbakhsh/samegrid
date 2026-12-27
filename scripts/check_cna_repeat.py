"""Compare a second CNA run, made in a new environment, with the published one.

    ~/venvs/cna/bin/python scripts/compare_cna.py simulated kang spike --out cna_repeat
    uv run python scripts/check_cna_repeat.py cna_repeat
"""
import csv
import sys
from pathlib import Path

PUBLISHED = Path("results/comparison")
FILES = {"simulated.csv": "Simulated cells", "kang.csv": "Kang control cells",
         "spike_cna.csv": "Spike-in"}


def read(path):
    """{what was run: p of CNA as written in the file}. Empty means no result."""
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    keys = [k for k in rows[0] if k in ("scenario", "repeat", "share", "split", "changed_half")]
    return {tuple(r[k] for k in keys): r["cna_p"] for r in rows}


def main(folder):
    lines = ["| Data | Runs | Same p-value | Largest difference | Alarms, published "
             "| Alarms, repeated |", "|---|---|---|---|---|---|"]
    for name, label in FILES.items():
        old, new = read(PUBLISHED / name), read(Path(folder) / name)
        if old.keys() != new.keys():
            raise SystemExit(f"{name}: not the same runs")
        same = sum(old[k] == new[k] for k in old)
        largest = max(abs(float(old[k]) - float(new[k])) for k in old if old[k] and new[k])
        alarms = [sum(bool(p) and float(p) <= 0.05 for p in x.values()) for x in (old, new)]
        lines.append(f"| {label} | {len(old)} | {same} | {largest:.4g} | {alarms[0]} "
                     f"| {alarms[1]} |")
    (PUBLISHED / "cna_repeat.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
