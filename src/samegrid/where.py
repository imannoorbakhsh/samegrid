"""Where on the map do two groups differ? One p-value per grid cell.

This is the single-step max-T method of Westfall and Young (Resampling-Based Multiple
Testing, Wiley 1993). It is not new. Every shuffle is judged by its largest difference
anywhere on the map, so looking at many grid cells at once does not add false alarms.
"""
import numpy as np
from scipy.ndimage import gaussian_filter

from samegrid.core import check_input, shuffled_labels


def where(blocks, is_b, sigma, stratum=None, n_perm=999, seed=0, batch=64):
    """Test every grid cell for a difference between two groups of samples.

    The arguments are those of compare(). Every sample is smoothed and scaled to sum to 1,
    so all patients count the same, however many cells they have.

    Returns a dict with two maps. "diff" is the mean map of group B minus the mean map of
    group A. "p" is the p-value of each grid cell, adjusted for the whole map. If nothing
    differs and the labels could be swapped freely, the chance that any grid cell at all gets
    p <= 0.05 is about 5% or less.

    The maps show shares: more cells in one area means a lower share somewhere else. A grid
    cell with a high p can still differ. The result can disagree with compare(), which adds
    up all differences and is not led by the largest one.
    """
    blocks, is_b, stratum = check_input(blocks, is_b, stratum)
    if is_b.all() or not is_b.any():
        raise ValueError("both groups need at least one sample")
    if n_perm < 1:
        raise ValueError("n_perm must be at least 1")
    smooth = gaussian_filter(blocks, (0, sigma, sigma), mode="constant").reshape(len(blocks), -1)
    totals = smooth.sum(axis=1, keepdims=True)
    if not totals.all():
        raise ValueError(f"every sample needs points, but {(totals == 0).sum()} are empty")
    if not np.isfinite(totals).all():
        raise ValueError("counts are too large or too small")
    shares = smooth / totals

    def difference(labels):
        """Mean of group B minus mean of group A, one row for each row of labels."""
        b = labels.astype(np.float64)
        a = 1 - b
        return (b / b.sum(axis=1, keepdims=True) - a / a.sum(axis=1, keepdims=True)) @ shares

    labels = shuffled_labels(is_b, stratum, n_perm, seed)
    observed = difference(is_b[None])[0]
    largest = np.sort(np.concatenate([np.abs(difference(labels[i:i + batch])).max(axis=1)
                                      for i in range(0, n_perm, batch)]))
    # Count the shuffles whose largest value is at least as large as each grid cell's value.
    # The tolerance and the 1 are the same as in compare().
    as_large = n_perm - np.searchsorted(largest, np.abs(observed) - 1e-12, side="left")
    shape = blocks.shape[1:]
    return {"diff": observed.reshape(shape), "p": ((1 + as_large) / (1 + n_perm)).reshape(shape)}
