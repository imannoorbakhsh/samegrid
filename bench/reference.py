"""compare() as it was in version 0.4.0. Used only by the tests and the benchmarks.

It smooths two maps for every shuffle, which is slow but easy to check.
"""
import numpy as np

from samegrid.core import density


def compare_reference(blocks, is_b, sigma, stratum=None, n_perm=999, seed=0, batch=64):
    """Permutation test on whole blocks (days, patients), not single points."""
    blocks = np.asarray(blocks, dtype=np.float64)
    if not np.isfinite(blocks).all() or (blocks < 0).any():
        raise ValueError("counts must be finite and not negative")
    is_b = np.asarray(is_b, dtype=bool)
    stratum = np.zeros(len(is_b)) if stratum is None else np.asarray(stratum)
    rng = np.random.default_rng(seed)
    total = blocks.sum(axis=0)

    def diff(labels):
        b = np.tensordot(labels.astype(np.float64), blocks, axes=1)
        return density(b, sigma) - density(total - b, sigma)

    # Draw every shuffle first, so batch size cannot change the result.
    labels = np.tile(is_b, (n_perm, 1))
    for s in np.unique(stratum):
        idx = np.flatnonzero(stratum == s)
        labels[:, idx] = rng.permuted(labels[:, idx], axis=1)

    observed = diff(is_b[None])[0]
    t_obs = 0.5 * np.abs(observed).sum()
    t_perm = np.concatenate([
        0.5 * np.abs(diff(labels[i:i + batch])).sum(axis=(1, 2))
        for i in range(0, n_perm, batch)
    ])
    p = (1 + (t_perm >= t_obs - 1e-12).sum()) / (1 + n_perm)
    return {"t": float(t_obs), "p": float(p), "diff": observed}
