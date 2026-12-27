"""Turn points into the blocks that compare() needs: one count map per sample."""
from math import comb

import numpy as np


def _is_missing(value):
    try:
        return value is None or bool(value != value)
    except TypeError:  # pandas.NA cannot be compared
        return True


def _labels(values, name, n):
    values = np.asarray(values, dtype=object)  # else NumPy turns a missing value into "nan"
    if values.shape != (n,):
        raise ValueError(f"{name} must have one value per point")
    missing = sum(_is_missing(v) for v in values)
    if missing:
        raise ValueError(f"{name} is missing for {missing} points")
    return values.astype(str)


def points_to_blocks(x, y, sample, group, bounds, shape=(48, 48), stratum=None, group_b=None):
    """Count points on a grid. Returns (blocks, is_b, stratum) for compare().

    There is one block per sample and group. x, y, sample, group and stratum have one value
    per point. bounds is (x_min, x_max, y_min, y_max). Choose it before you look at the
    groups. shape is (rows, columns) of the grid. group_b names the second group. The default
    is the one that sorts last. A sample in both groups needs a stratum, normally the sample
    itself, so that its labels are only swapped within the sample.
    """
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.ndim != 1 or x.shape != y.shape or len(x) == 0:
        raise ValueError("x and y must be two lists of the same length, with at least one point")
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise ValueError("x and y must be numbers, without missing values")
    x0, x1, y0, y1 = bounds
    if not (x0 < x1 and y0 < y1):
        raise ValueError("bounds must be (x_min, x_max, y_min, y_max)")
    outside = int(((x < x0) | (x > x1) | (y < y0) | (y > y1)).sum())
    if outside:
        raise ValueError(f"{outside} points are outside the bounds")

    sample, group = _labels(sample, "sample", len(x)), _labels(group, "group", len(x))
    names = sorted(set(group))
    if len(names) != 2:
        raise ValueError(f"need exactly two groups, found {len(names)}: {names[:5]}")
    group_b = names[1] if group_b is None else str(group_b)
    if group_b not in names:
        raise ValueError(f"group {group_b!r} not found, the groups are {names}")

    keys, index = np.unique(np.stack([sample, group], axis=1), axis=0, return_inverse=True)
    index = index.ravel()
    both = sorted({s for s in keys[:, 0] if (keys[:, 0] == s).sum() == 2})
    if both and stratum is None:
        raise ValueError(f"{len(both)} samples are in both groups, for example {both[0]!r}. "
                         "Give a stratum, normally the sample itself")
    strata = None
    if stratum is not None:
        stratum = _labels(stratum, "stratum", len(x))
        pairs = np.unique(np.stack([index.astype(str), stratum], axis=1), axis=0)
        if len(pairs) != len(keys):
            raise ValueError("a sample has more than one stratum")
        strata = np.empty(len(keys), dtype=stratum.dtype)
        strata[index] = stratum

    rows, columns = shape
    ix = np.minimum(((x - x0) / (x1 - x0) * columns).astype(int), columns - 1)
    iy = np.minimum(((y - y0) / (y1 - y0) * rows).astype(int), rows - 1)
    blocks = np.zeros((len(keys), rows, columns))
    np.add.at(blocks, (index, iy, ix), 1)
    return blocks, keys[:, 1] == group_b, strata


def lowest_p(is_b, stratum=None, n_perm=None):
    """Return the lowest p that shuffling can reach with these samples.

    is_b and stratum are those of compare(), one value per sample. With n_perm, the limit
    from the number of shuffles counts too.

    If every stratum has equal halves, a split and its mirror give the same t, so two
    splits tie. compare() draws random shuffles, so its p can land slightly beside this.
    """
    is_b = np.asarray(is_b, dtype=bool)
    stratum = np.zeros(len(is_b)) if stratum is None else np.asarray(stratum)
    splits, mirrored = 1, True
    for s in np.unique(stratum):
        part = is_b[stratum == s]
        splits *= comb(len(part), int(part.sum()))
        mirrored &= 2 * int(part.sum()) == len(part)
    p = min(1.0, (2 if mirrored else 1) / splits)
    return p if n_perm is None else max(p, 1 / (1 + n_perm))
