"""Write tests/expected.json. Run only when a change in results is intended."""
import json
from pathlib import Path

import numpy as np

from samegrid.core import compare, naive_p, simulate_cells, simulate_traffic


def small_run():
    out = {}
    for name, sim, kw in [("ships", simulate_traffic, {"shift": 2.0}),
                          ("cells", simulate_cells, {"effect": 0.05})]:
        rng = np.random.default_rng(42)
        blocks = np.concatenate([sim(rng, 5), sim(rng, 5, **kw)])
        is_b = np.arange(10) >= 5
        r = compare(blocks, is_b, 2.0, n_perm=99, seed=1)
        out[name] = {"t": r["t"], "p": r["p"], "naive_p": naive_p(blocks, is_b, 2.0, 99, 1),
                     "points": float(blocks.sum()), "diff_every_8th": r["diff"][::8, ::8].tolist()}
    return out


if __name__ == "__main__":
    path = Path(__file__).parents[1] / "tests" / "expected.json"
    path.write_text(json.dumps(small_run(), indent=1) + "\n")
