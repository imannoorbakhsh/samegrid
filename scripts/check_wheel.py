"""Check an installed samegrid with a small compare(). Run with python -I, outside uv."""
from importlib.metadata import version
from pathlib import Path

import numpy as np

import samegrid
from samegrid.core import compare, simulate_cells

if __name__ == "__main__":
    where = Path(samegrid.__file__).resolve()
    if "site-packages" not in where.parts:
        raise SystemExit(f"this is not the installed package: {where}")
    rng = np.random.default_rng(1)
    a, b = simulate_cells(rng, 8), simulate_cells(rng, 8, effect=0.5)
    is_b = np.arange(16) >= 8
    changed = compare(np.concatenate([a, b]), is_b, 2.0, n_perm=199)["p"]
    same = compare(np.concatenate([a, a]), is_b, 2.0, n_perm=199)["p"]
    print(f"samegrid {version('samegrid')}, half of the cells moved: p = {changed}, "
          f"equal groups: p = {same}")
    if changed > 0.05 or same != 1:
        raise SystemExit("unexpected p-values")
