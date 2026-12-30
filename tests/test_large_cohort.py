"""The script behind docs/large_cohort.md, on a small made-up file. The real one is 12 GB."""
import sys
from pathlib import Path

import numpy as np
import pytest

h5py = pytest.importorskip("h5py")
ad = pytest.importorskip("anndata")
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import large_cohort as lc  # noqa: E402

KINDS = [  # patient, disease, state, cohort, library, cells
    ("z1", "normal", "na", "1.0", "l1", 40), ("z1", "normal", "na", "4.0", "l7", 30),
    ("c1", lc.SICK, "treated", "3.0", "l5", 50), ("c1", lc.SICK, "flare", "3.0", "l5", 21),
    ("c2", lc.SICK, "flare", "3.0", "l5", 33), ("c2", lc.SICK, "managed", "2.0", "l3", 22),
    ("a1", lc.SICK, "managed", "4.0", "l7", 25), ("a2", "normal", "na", "4.0", "l8", 45),
    ("a2", "normal", "na", "2.0", "l3", 60)]


@pytest.fixture
def path(tmp_path):
    rng = np.random.default_rng(0)
    rows = [dict(zip(["donor_id", "disease", "disease_state", "Processing_Cohort",
                      "library_uuid"], k, strict=False)) for k in KINDS for _ in range(k[5])]
    order = rng.permutation(len(rows))
    obs = pd.DataFrame(rows).iloc[order].assign(self_reported_ethnicity="x").astype("category")
    obs.index = [f"cell{i}" for i in range(len(obs))]
    xy = rng.normal(0, 3, (len(obs), 2)).astype(np.float32)
    data = ad.AnnData(np.zeros((len(obs), 1)), obs=obs, obsm={"X_umap": xy})
    data.write_h5ad(tmp_path / "small.h5ad")
    return tmp_path / "small.h5ad"


def test_one_sample_per_patient_by_the_order_in_the_plan(path):
    obs, _ = lc.read(path)
    kept = lc.one_sample_each(obs)
    got = kept[["patient", "state", "cohort", "cells"]].astype(str).to_numpy().tolist()
    assert got == [["a1", "managed", "4.0", "25"], ["a2", "na", "4.0", "45"],
                   ["c1", "flare", "3.0", "21"], ["c2", "managed", "2.0", "22"],
                   ["z1", "na", "4.0", "30"]]
    pool = kept["pool"].tolist()
    assert pool[0] == pool[4] != pool[1]  # z1 and a1 share library l7, a2 has l8


def test_blocks_hold_the_cells_of_the_kept_samples(path):
    obs, xy = lc.read(path)
    kept = lc.one_sample_each(obs)
    blocks, is_b, bounds = lc.grid(obs, xy, kept)
    assert is_b.tolist() == [True, False, True, True, False]
    assert blocks.sum(axis=(1, 2)).tolist() == [25, 45, 21, 22, 30]
    assert bounds[0] <= xy[:, 0].min() and bounds[3] >= xy[:, 1].max()
    mine = ((obs["patient"] == "c1") & (obs["state"] == "flare")).to_numpy()
    want = np.histogram2d(xy[mine, 1], xy[mine, 0], bins=48,
                          range=[bounds[2:], bounds[:2]])[0]
    np.testing.assert_array_equal(blocks[2], want)


def test_the_gene_counts_are_not_needed(path):
    with h5py.File(path, "a") as f:
        del f["X"]
    obs, xy = lc.read(path)
    assert len(obs) == len(xy) == sum(k[5] for k in KINDS)
