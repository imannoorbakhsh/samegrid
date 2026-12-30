"""Read blocks from an AnnData object, the usual format for single-cell data in Python."""
import warnings

import numpy as np

from samegrid.blocks import points_to_blocks


def from_anndata(adata, sample_key, group_key, basis="X_umap", *, bounds, shape=(48, 48),
                 stratum_key=None, group_b=None):
    """Return (blocks, is_b, stratum) for compare(), with one block per sample and group.

    sample_key, group_key and stratum_key are columns of adata.obs. basis is a key of
    adata.obsm, and its first two columns are used. All samples must share this embedding.
    bounds is (x_min, x_max, y_min, y_max). Choose it from all cells pooled, before you
    look at the groups. If the same samples are in both groups, set stratum_key to
    sample_key. Without it there is a warning, and the two halves of a sample are treated as
    separate samples. Missing labels and positions that are not finite are an error. adata is
    not changed.
    """
    for name, key in (("sample_key", sample_key), ("group_key", group_key),
                      ("stratum_key", stratum_key)):
        if key is not None and key not in adata.obs:
            raise KeyError(f"{name} {key!r} is not in adata.obs, which has {list(adata.obs)}")
    if basis not in adata.obsm:
        raise KeyError(f"basis {basis!r} is not in adata.obsm, which has {list(adata.obsm)}")
    xy = np.asarray(adata.obsm[basis])
    if xy.ndim != 2 or xy.shape[1] < 2:
        raise ValueError(f"basis {basis!r} needs at least two columns")
    bad = int((~np.isfinite(xy[:, :2].astype(float))).any(axis=1).sum())
    if bad:
        raise ValueError(f"basis {basis!r} has NaN or infinite values for {bad} cells. Leave "
                         "these cells out first")
    for name, key in (("sample_key", sample_key), ("group_key", group_key),
                      ("stratum_key", stratum_key)):
        missing = 0 if key is None else int(adata.obs[key].isna().sum())
        if missing:
            raise ValueError(f"{name} {key!r} is missing for {missing} cells. Leave these cells "
                             "out first")

    sample, group = adata.obs[sample_key], adata.obs[group_key]
    stratum = None if stratum_key is None else adata.obs[stratum_key]
    unpaired = 0
    if stratum is None:
        pairs = adata.obs[[sample_key, group_key]].astype(str).drop_duplicates()
        unpaired = int(pairs[sample_key].duplicated().sum())
    if unpaired:
        warnings.warn(f"{unpaired} samples are in both groups and stratum_key is not set. Their "
                      "two halves are not independent, but are treated as separate samples. "
                      f"Consider stratum_key={sample_key!r}", stacklevel=2)
        stratum = sample  # only to make one block per sample and group
    blocks, is_b, strata = points_to_blocks(xy[:, 0], xy[:, 1], sample, group, bounds, shape,
                                            stratum=stratum, group_b=group_b)
    return blocks, is_b, None if unpaired else strata
