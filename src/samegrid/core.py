"""The tests and the simulators.

A block is the count map of one sample (a patient or a day). compare() shuffles whole
blocks. naive_p() shuffles single points and is only here to show why that goes wrong.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.ndimage import gaussian_filter


def density(counts, sigma):
    """Smooth count maps and scale each one to sum to 1.

    counts has shape (..., y, x) and sigma is the smoothing in grid cells. Returns an array
    of the same shape. A map without points is an error.
    """
    sigmas = (0,) * (counts.ndim - 2) + (sigma, sigma)  # never smooth across separate maps
    smooth = gaussian_filter(counts.astype(np.float64), sigmas, mode="constant")
    total = smooth.sum(axis=(-2, -1), keepdims=True)
    if np.any(total == 0):
        raise ValueError("empty group: no points inside the grid")
    return smooth / total


def shuffled_t(smooth, totals, labels):
    """Return t for each shuffle, without smoothing again.

    smooth holds the smoothed blocks as rows, shape (samples, grid cells). totals is the sum
    of each row. labels has shape (shuffles, samples) and is true where a sample is in group B.
    """
    b = labels.astype(np.float64)
    a = 1 - b
    total_b, total_a = b @ totals, a @ totals
    if not (total_b.all() and total_a.all()):
        raise ValueError("empty group: no points inside the grid")
    # Scaling both groups to sum to 1 inside the weights needs only one matrix product.
    d = (b / total_b[:, None] - a / total_a[:, None]) @ smooth
    return 0.5 * np.abs(d, out=d).sum(axis=1)


def check_input(blocks, is_b, stratum):
    """Return the arguments of compare() as arrays, or stop with a clear error."""
    blocks = np.asarray(blocks, dtype=np.float64)
    if blocks.ndim != 3:
        raise ValueError("blocks must have shape (samples, y, x)")
    if not np.isfinite(blocks).all() or (blocks < 0).any():
        raise ValueError("counts must be finite and not negative")
    is_b = np.asarray(is_b, dtype=bool)
    stratum = np.zeros(len(is_b)) if stratum is None else np.asarray(stratum)
    if is_b.shape != (len(blocks),) or stratum.size != len(blocks):
        raise ValueError("is_b and stratum must have one value per sample")
    return blocks, is_b, stratum


def shuffled_labels(is_b, stratum, n_perm, seed):
    """Return n_perm rows of labels, each with the labels swapped inside the strata.

    All shuffles are drawn at once, so the batch size cannot change a result.
    """
    rng = np.random.default_rng(seed)
    labels = np.tile(is_b, (n_perm, 1))
    for value in np.unique(stratum):
        members = np.flatnonzero(stratum == value)
        labels[:, members] = rng.permuted(labels[:, members], axis=1)
    return labels


def compare(blocks, is_b, sigma, stratum=None, n_perm=999, seed=0, batch=64,
            threads=1, equal_weight=False):
    """Test if two groups of samples have different maps, by shuffling whole samples.

    blocks: counts with shape (samples, y, x), one map per sample (a patient or a day).
    is_b: one true or false per sample, true for group B.
    sigma: width of the smoothing in grid cells. Choose it before you see a result.
    stratum: one value per sample. Labels are only swapped between samples with the same
        value. If patients are in both groups, use the patient. None means no strata.
    n_perm: number of shuffles. p cannot be lower than 1 / (1 + n_perm).
    seed: the same seed gives the same p.
    batch, threads: change the speed and memory use, not the result. Set
        OPENBLAS_NUM_THREADS=1 before you start Python, else NumPy also starts one thread
        per CPU, and that can be slower.

    equal_weight: if true, each sample's map is first divided by its own total, so every
        sample counts the same and not every point. Decide this before you see a result.

    Returns a dict. "t" is the difference between the group maps, from 0 (equal) to 1 (no
    overlap). "p" is the share of shuffles with a t at least as large, where the real labels
    count as one shuffle. "diff" is the map of group B minus the map of group A.
    """
    blocks, is_b, stratum = check_input(blocks, is_b, stratum)
    if equal_weight:
        points = blocks.sum(axis=(1, 2), keepdims=True)
        if not points.all():
            raise ValueError(f"equal_weight needs points in every sample, but "
                             f"{(points == 0).sum()} samples are empty")
        blocks = blocks / points
    labels = shuffled_labels(is_b, stratum, n_perm, seed)

    b, a = (np.tensordot(group[None].astype(np.float64), blocks, axes=1) for group in (is_b, ~is_b))
    observed = (density(b, sigma) - density(a, sigma))[0]
    t_obs = 0.5 * np.abs(observed).sum()

    # Smoothing a sum of maps equals summing smoothed maps. So smooth each sample once.
    # Every shuffled difference is then a weighted sum of the same few smoothed maps.
    smooth = gaussian_filter(blocks, (0, sigma, sigma), mode="constant").reshape(len(blocks), -1)
    totals = smooth.sum(axis=1)
    batches = [labels[i:i + batch] for i in range(0, n_perm, batch)]
    if threads == 1:
        t_batches = [shuffled_t(smooth, totals, rows) for rows in batches]
    else:
        with ThreadPoolExecutor(threads) as pool:
            t_batches = list(pool.map(lambda rows: shuffled_t(smooth, totals, rows), batches))
    t_perm = np.concatenate(t_batches)
    # An overflow gives NaN or an empty map, and then p is wrong and often too low.
    if not np.isfinite(totals.sum()) or np.isnan(t_obs) or np.isnan(t_perm).any():
        raise ValueError("counts are too large or too small")
    # The 1 counts the real labels, so p is never 0. The tolerance keeps ties in spite of rounding.
    p = (1 + (t_perm >= t_obs - 1e-12).sum()) / (1 + n_perm)
    return {"t": float(t_obs), "p": float(p), "diff": observed}


def naive_p(blocks, is_b, sigma, n_perm=199, seed=0):
    """Return p of the common mistake: shuffling single points as if they were independent.

    The arguments are those of compare(), and blocks must hold whole numbers. Do not use
    this for real conclusions. It is here to show how often it is wrong.
    """
    is_b = np.asarray(is_b, dtype=bool)
    rng = np.random.default_rng(seed)
    a, b = blocks[~is_b].sum(axis=0), blocks[is_b].sum(axis=0)
    pooled = (a + b).astype(np.int64)
    # Drawing group B from all points without replacement is the same as shuffling their labels.
    fake_b = rng.multivariate_hypergeometric(
        pooled.ravel(), int(b.sum()), size=n_perm, method="marginals"
    ).reshape(n_perm, *pooled.shape)

    def t(x, y):
        return 0.5 * np.abs(density(x, sigma) - density(y, sigma)).sum(axis=(-2, -1))

    hits = (t(fake_b, pooled - fake_b) >= t(b, a) - 1e-12).sum()
    return float((1 + hits) / (1 + n_perm))


def simulate_traffic(rng, n_days=28, n_grid=48, shift=0.0, pings=60):
    """Make counts of ship positions for some days, with shape (n_days, n_grid, n_grid).

    rng is a NumPy random generator. There are few ships and each sends many positions
    (pings), so positions are far from independent. shift moves the first of four lanes by
    that many grid cells.
    """
    lanes = np.array([[10, 10, 38, 36], [8, 38, 40, 12],
                      [24, 4, 26, 44], [5, 24, 43, 25]], dtype=float)
    lanes[0, [0, 2]] += shift
    along = np.linspace(0, 1, pings)  # from the start to the end of a lane
    out = np.zeros((n_days, n_grid, n_grid))
    for day in out:
        mix = rng.dirichlet(np.full(4, 3.0))
        for lane in rng.choice(4, size=rng.poisson(12) + 1, p=mix):
            x0, y0, x1, y1 = lanes[lane]
            # One offset for the whole ship. This is what makes its positions alike.
            dx, dy = rng.normal(0, 1.2, 2)
            x = np.rint(x0 + (x1 - x0) * along + dx + rng.normal(0, 0.2, pings)).astype(int)
            y = np.rint(y0 + (y1 - y0) * along + dy + rng.normal(0, 0.2, pings)).astype(int)
            inside = (x >= 0) & (x < n_grid) & (y >= 0) & (y < n_grid)
            np.add.at(day, (x[inside], y[inside]), 1)
    return out


def simulate_cells(rng, n_patients=8, n_grid=48, effect=0.0, cells=500):
    """Make cell counts on a shared 2D map, with shape (n_patients, n_grid, n_grid).

    rng is a NumPy random generator. Each patient has their own mix of four cell types and
    their own small shift of each type, so cells of one patient are alike. cells is the
    number per patient. effect moves that share of the cells into the first type.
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
