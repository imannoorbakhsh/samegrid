"""False-alarm and detection rates. Same numbers for any shard or worker count."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from samegrid.core import compare, naive_p, simulate_cells, simulate_traffic

SCENARIOS = [  # name, simulator, blocks per group, effect, repeats
    ("ships_null", "ships", 28, 0.0, 1000),
    ("ships_shift2", "ships", 28, 2.0, 300),
    ("ships_shift4", "ships", 28, 4.0, 300),
    ("cells_null", "cells", 8, 0.0, 1000),
    ("cells_15pct", "cells", 8, 0.15, 300),
    ("cells_30pct", "cells", 8, 0.30, 300),
]


def one(job):
    """Make one dataset and test it. Returns (scenario, p of naive_p(), p of compare()).

    job is (scenario, "ships" or "cells", blocks per group, effect, random seed).
    """
    name, kind, n, effect, seq = job
    rng = np.random.default_rng(seq)
    if kind == "ships":
        a, b = simulate_traffic(rng, n), simulate_traffic(rng, n, shift=effect)
    else:
        a, b = simulate_cells(rng, n), simulate_cells(rng, n, effect=effect)
    blocks, is_b = np.concatenate([a, b]), np.arange(2 * n) >= n
    s1, s2 = (int(x) for x in rng.integers(2**31, size=2))
    return (name, naive_p(blocks, is_b, 2.0, 199, s1),
            compare(blocks, is_b, 2.0, n_perm=199, seed=s2)["p"])


def main():
    """Run one shard of the simulations and write its p-values as JSON."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--scale", type=float, default=1.0, help="0.02 for a smoke test")
    ap.add_argument("--out", type=Path, default=Path("results/shards"))
    args = ap.parse_args()

    jobs = []
    roots = np.random.SeedSequence(args.seed).spawn(len(SCENARIOS))
    for (name, kind, n, effect, reps), root in zip(SCENARIOS, roots, strict=True):
        count = max(1, round(reps * args.scale))
        jobs += [(name, kind, n, effect, s) for s in root.spawn(count)]
    mine = jobs[args.shard::args.n_shards]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(one, mine, chunksize=4))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{args.shard:03d}-of-{args.n_shards:03d}.json").write_text(json.dumps(rows))


if __name__ == "__main__":
    main()
