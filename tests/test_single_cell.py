import warnings

import numpy as np
import pytest

ad = pytest.importorskip("anndata")
import pandas as pd  # noqa: E402

from samegrid.core import compare  # noqa: E402
from samegrid.single_cell import from_anndata  # noqa: E402

BOUNDS = (-10, 10, -10, 10)


@pytest.fixture
def adata():
    """Made-up cells: 6 patients, each in both conditions, 40 cells per block."""
    rng = np.random.default_rng(0)
    obs = pd.DataFrame({
        "patient": pd.Categorical(np.repeat([f"p{i}" for i in range(6)], 80)),
        "condition": pd.Categorical(np.tile(np.repeat(["ctrl", "stim"], 40), 6)),
    }, index=[f"cell{i}" for i in range(480)])
    obs["sample"] = obs["patient"].astype(str) + obs["condition"].astype(str)
    xy = np.clip(rng.normal(0, 1, (480, 3)), -9, 9)
    xy[obs["condition"] == "stim", 0] += 4
    return ad.AnnData(np.zeros((480, 2)), obs=obs, obsm={"X_umap": xy})


def test_paired_patients(adata, tmp_path):
    adata.write_h5ad(tmp_path / "a.h5ad")  # also check a real file on disk
    blocks, is_b, stratum = from_anndata(ad.read_h5ad(tmp_path / "a.h5ad"), "patient", "condition",
                                         bounds=BOUNDS, stratum_key="patient")
    assert blocks.shape == (12, 48, 48) and (blocks.sum(axis=(1, 2)) == 40).all()
    assert is_b.tolist() == [False, True] * 6
    assert stratum.tolist() == [f"p{i}" for i in range(6) for _ in range(2)]
    r = compare(blocks, is_b, 2.0, stratum=stratum, n_perm=199)
    assert r["p"] < 0.1  # the lowest possible is 2/64
    assert r["diff"][:, 30:].sum() > 0 > r["diff"][:, :24].sum()  # stim is to the right


def test_separate_samples_need_no_stratum(adata):
    blocks, is_b, stratum = from_anndata(adata, "sample", "condition", bounds=BOUNDS,
                                         group_b="ctrl")
    assert len(blocks) == 12 and is_b.sum() == 6 and stratum is None


def test_sample_in_both_groups_without_stratum_warns(adata):
    """It was an error up to 0.6.3. Now the halves are separate samples, with a warning."""
    with pytest.warns(UserWarning, match="6 samples are in both groups and stratum_key"):
        blocks, is_b, stratum = from_anndata(adata, "patient", "condition", bounds=BOUNDS)
    assert len(blocks) == 12 and is_b.sum() == 6 and stratum is None
    apart = from_anndata(adata, "sample", "condition", bounds=BOUNDS)
    np.testing.assert_array_equal(blocks, apart[0])


def test_no_warning_when_the_pairs_are_known_or_absent(adata):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        from_anndata(adata, "patient", "condition", bounds=BOUNDS, stratum_key="patient")
        from_anndata(adata, "sample", "condition", bounds=BOUNDS)


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_positions_that_are_not_finite_stop(adata, bad):
    adata.obsm["X_umap"][[3, 9], [0, 1]] = bad
    with pytest.raises(ValueError, match="'X_umap' has NaN or infinite values for 2 cells"):
        from_anndata(adata, "sample", "condition", bounds=BOUNDS)


def test_a_bad_third_column_is_not_used(adata):
    adata.obsm["X_umap"][3, 2] = np.nan
    from_anndata(adata, "sample", "condition", bounds=BOUNDS)


@pytest.mark.parametrize("name, column", [("sample_key", "sample"), ("group_key", "condition"),
                                          ("stratum_key", "patient")])
def test_missing_labels_stop_and_name_the_column(adata, name, column):
    adata.obs[column] = adata.obs[column].astype(object)
    adata.obs.loc[["cell0", "cell7"], column] = [np.nan, None]
    with pytest.raises(ValueError, match=f"{name} '{column}' is missing for 2 cells"):
        from_anndata(adata, "sample", "condition", bounds=BOUNDS, stratum_key="patient")


@pytest.mark.parametrize("change, match", [
    ({"sample_key": "donor"}, "sample_key 'donor'"),
    ({"group_key": "arm"}, "group_key 'arm'"),
    ({"stratum_key": "site"}, "stratum_key 'site'"),
    ({"basis": "X_tsne"}, "basis 'X_tsne'"),
])
def test_missing_keys_name_what_is_there(adata, change, match):
    args = {"sample_key": "sample", "group_key": "condition", "bounds": BOUNDS} | change
    with pytest.raises(KeyError, match=match):
        from_anndata(adata, **args)


def test_missing_label_and_flat_basis(adata):
    adata.obsm["X_one"] = np.zeros((480, 1))
    with pytest.raises(ValueError, match="two columns"):
        from_anndata(adata, "sample", "condition", "X_one", bounds=BOUNDS)
    adata.obs.loc["cell0", "condition"] = np.nan
    with pytest.raises(ValueError, match="group_key 'condition' is missing for 1 "):
        from_anndata(adata, "sample", "condition", bounds=BOUNDS)


def test_bounds_must_be_given(adata):
    with pytest.raises(TypeError, match="bounds"):
        from_anndata(adata, "sample", "condition")
