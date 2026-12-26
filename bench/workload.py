"""Made-up cells for the benchmarks. Fixed seeds, no real data."""
import numpy as np

CASES = {  # name: samples per group, grid, sigma, strata, shuffles
    "cells": {"n": 8, "shape": (100, 100), "sigma": 2.0, "strata": 1, "n_perm": 9999},
    "large": {"n": 28, "shape": (190, 110), "sigma": 1.0, "strata": 7, "n_perm": 9999},
}


def make_blocks(n, shape, seed=7, points=3000):
    """Counts for 2 * n samples. Four cell types, spread over the whole grid."""
    rng = np.random.default_rng(seed)
    size = np.array(shape, dtype=float)
    centres = np.array([[0.3, 0.3], [0.7, 0.35], [0.35, 0.7], [0.7, 0.7]]) * size
    out = np.zeros((2 * n, *shape))
    for sample in out:
        kind = rng.choice(4, size=points, p=rng.dirichlet(np.full(4, 10.0)))
        centre = centres + rng.normal(0, 0.015, centres.shape) * size
        yx = np.rint(centre[kind] + rng.normal(0, 0.08, (points, 2)) * size).astype(int)
        yx = yx[((yx >= 0) & (yx < shape)).all(axis=1)]
        np.add.at(sample, (yx[:, 0], yx[:, 1]), 1)
    return out


def make_call(n, shape, sigma, strata, n_perm, **extra):
    """The arguments of compare(): (args, keywords). extra goes to compare() unchanged."""
    is_b = np.arange(2 * n) >= n
    stratum = np.arange(2 * n) % strata
    return ((make_blocks(n, tuple(shape)), is_b, sigma),
            {"stratum": stratum, "n_perm": n_perm, "seed": 7} | extra)
