"""Compare every p-value and t rebuilt by the new code with the published ones.

    uv run --all-groups snakemake --cores 8
    uv run --all-groups python scripts/control_years.py --out build --figure build/control_years.png
    uv run --all-groups python scripts/ships_blocks.py --out build
    uv run python bench/check_published.py

The single p-values of the simulations and the ship grids are not in git, so this needs a
folder where version 0.4.0 or older has made them.
"""
import json
from pathlib import Path

FILES = {"Simulations": "shards/000-of-001.json", "Real cells": "real_cells.json",
         "Ships, three years": "control_years.json", "Ships, 2020": "ships_blocks.json"}


def numbers(node, path=()):
    """Every p-value and t in a result file, with its place in the file."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from numbers(v, (*path, k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from numbers(v, (*path, i))
    elif isinstance(node, float):
        name = next(k for k in reversed(path) if isinstance(k, str)) if any(
            isinstance(k, str) for k in path) else ("p", "p_naive")[path[-1] == 1]
        if name in ("t", "t_weeks") or (name == "p" or name.startswith("p_")):
            yield path, name, node


if __name__ == "__main__":
    lines = ["| Published result | p-values | t values | Different |", "|---|---|---|---|"]
    for label, name in FILES.items():
        old, new = (list(numbers(json.loads((Path(d) / name).read_text())))
                    for d in ("results", "build"))
        if [x[:2] for x in old] != [x[:2] for x in new]:
            raise SystemExit(f"{name}: not the same layout")
        different = sum(a != b for a, b in zip(old, new, strict=True))
        n_t = sum(x[1].startswith("t") for x in old)
        lines.append(f"| {label} | {len(old) - n_t} | {n_t} | {different} |")
    Path("results/bench/published.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
