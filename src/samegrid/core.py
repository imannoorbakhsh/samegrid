from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.ndimage import gaussian_filter


def density(counts, sigma):
    """Smooth the last two axes and normalise each map to sum to 1."""
    s = (0,) * (counts.ndim - 2) + (sigma, sigma)
    d = gaussian_filter(counts.astype(np.float64), s, mode="constant")
    total = d.sum(axis=(-2, -1), keepdims=True)
    if np.any(total == 0):
        raise ValueError("empty group: no points inside the grid")
    return d / total


def shuffled_t(smooth, totals, labels):
    """t for each row of labels. smooth has shape (samples, cells), totals is its row sums."""
    b = labels.astype(np.float64)
    a = 1 - b
    total_b, total_a = b @ totals, a @ totals
    if not (total_b.all() and total_a.all()):
        raise ValueError("empty group: no points inside the grid")
    d = (b / total_b[:, None] - a / total_a[:, None]) @ smooth
    return 0.5 * np.abs(d, out=d).sum(axis=1)


def compare(blocks, is_b, sigma, stratum=None, n_perm=999, seed=0, batch=64,
            threads=1):
    """Permutation test on whole blocks (days, patients), not single points.

    batch and threads change the speed and not the result. Set OPENBLAS_NUM_THREADS=1 before
    you start Python, else NumPy also starts one thread per CPU, and that can be slower.
    """
    blocks = np.asarray(blocks, dtype=np.float64)
    if blocks.ndim != 3:
        raise ValueError("blocks must have shape (samples, y, x)")
    if not np.isfinite(blocks).all() or (blocks < 0).any():
        raise ValueError("counts must be finite and not negative")
    is_b = np.asarray(is_b, dtype=bool)
    stratum = np.zeros(len(is_b)) if stratum is None else np.asarray(stratum)
    if is_b.shape != (len(blocks),) or stratum.size != len(blocks):
        raise ValueError("is_b and stratum must have one value per sample")
    rng = np.random.default_rng(seed)

    # Draw every shuffle first, so batch size cannot change the result.
    labels = np.tile(is_b, (n_perm, 1))
    for s in np.unique(stratum):
        idx = np.flatnonzero(stratum == s)
        labels[:, idx] = rng.permuted(labels[:, idx], axis=1)

    b, a = (np.tensordot(group[None].astype(np.float64), blocks, axes=1) for group in (is_b, ~is_b))
    observed = (density(b, sigma) - density(a, sigma))[0]
    t_obs = 0.5 * np.abs(observed).sum()

    # Smoothing a sum of maps equals summing smoothed maps. So smooth each sample once.
    # Every shuffled difference is then a weighted sum of the same few smoothed maps.
    smooth = gaussian_filter(blocks, (0, sigma, sigma), mode="constant").reshape(len(blocks), -1)
    totals = smooth.sum(axis=1)
    parts = [labels[i:i + batch] for i in range(0, n_perm, batch)]
    if threads == 1:
        ts = [shuffled_t(smooth, totals, part) for part in parts]
    else:
        with ThreadPoolExecutor(threads) as pool:
            ts = list(pool.map(lambda part: shuffled_t(smooth, totals, part), parts))
    t_perm = np.concatenate(ts)
    # An overflow gives NaN or an empty map, and then p is wrong and often too low.
    if not np.isfinite(totals.sum()) or np.isnan(t_obs) or np.isnan(t_perm).any():
        raise ValueError("counts are too large or too small")
    p = (1 + (t_perm >= t_obs - 1e-12).sum()) / (1 + n_perm)
    return {"t": float(t_obs), "p": float(p), "diff": observed}


def naive_p(blocks, is_b, sigma, n_perm=199, seed=0):
    """The common mistake: shuffle single points as if independent."""
    is_b = np.asarray(is_b, dtype=bool)
    rng = np.random.default_rng(seed)
    a, b = blocks[~is_b].sum(axis=0), blocks[is_b].sum(axis=0)
    pooled = (a + b).astype(np.int64)
    fake_b = rng.multivariate_hypergeometric(
        pooled.ravel(), int(b.sum()), size=n_perm, method="marginals"
    ).reshape(n_perm, *pooled.shape)

    def t(x, y):
        return 0.5 * np.abs(density(x, sigma) - density(y, sigma)).sum(axis=(-2, -1))

    hits = (t(fake_b, pooled - fake_b) >= t(b, a) - 1e-12).sum()
    return float((1 + hits) / (1 + n_perm))


def simulate_traffic(rng, n_days=28, n_grid=48, shift=0.0, pings=60):
    """Daily ship counts per cell. Few ships, many positions each."""
    lanes = np.array([[10, 10, 38, 36], [8, 38, 40, 12],
                      [24, 4, 26, 44], [5, 24, 43, 25]], dtype=float)
    lanes[0, [0, 2]] += shift
    s = np.linspace(0, 1, pings)
    out = np.zeros((n_days, n_grid, n_grid))
    for day in out:
        mix = rng.dirichlet(np.full(4, 3.0))
        for lane in rng.choice(4, size=rng.poisson(12) + 1, p=mix):
            x0, y0, x1, y1 = lanes[lane]
            ox, oy = rng.normal(0, 1.2, 2)
            x = np.rint(x0 + (x1 - x0) * s + ox + rng.normal(0, 0.2, pings)).astype(int)
            y = np.rint(y0 + (y1 - y0) * s + oy + rng.normal(0, 0.2, pings)).astype(int)
            ok = (x >= 0) & (x < n_grid) & (y >= 0) & (y < n_grid)
            np.add.at(day, (x[ok], y[ok]), 1)
    return out


def simulate_cells(rng, n_patients=8, n_grid=48, effect=0.0, cells=500):
    """Cells per patient in a shared 2D embedding. Four cell types.

    effect moves that share of cells from the other types into type 0.
    """
    centres = np.array([[14, 14], [34, 16], [16, 34], [34, 34]], dtype=float)
    out = np.zeros((n_patients, n_grid, n_grid))
    for patient in out:
        mix = (1 - effect) * rng.dirichlet(np.full(4, 10.0))
        mix[0] += effect
        kind = rng.choice(4, size=cells, p=mix)
        centre = centres + rng.normal(0, 0.7, centres.shape)
        xy = np.rint(centre[kind] + rng.normal(0, 2.5, (cells, 2))).astype(int)
        xy = xy[((xy >= 0) & (xy < n_grid)).all(axis=1)]
        np.add.at(patient, (xy[:, 0], xy[:, 1]), 1)
    return out
