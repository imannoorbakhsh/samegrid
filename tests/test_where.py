"""where(): one adjusted p-value per grid cell."""
from itertools import combinations

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.extra.numpy import arrays
from scipy.ndimage import gaussian_filter

from samegrid.core import compare, shuffled_labels, simulate_cells
from samegrid.where import where

slow = settings(deadline=None, max_examples=150)


@st.composite
def cases(draw):
    """Small maps, uneven groups in mixed order, no empty sample, sometimes strata."""
    n = draw(st.integers(3, 9))
    blocks = draw(arrays(np.int64, (n, 5, 6), elements=st.integers(0, 40))).astype(float)
    blocks[:, draw(st.integers(0, 4)), draw(st.integers(0, 5))] += 1
    is_b = np.array(draw(st.permutations([True] + [False] + draw(
        st.lists(st.booleans(), min_size=n - 2, max_size=n - 2)))))
    stratum = draw(st.none() | arrays(np.int64, n, elements=st.integers(0, 2)))
    return blocks, is_b, {"stratum": stratum, "n_perm": draw(st.integers(1, 80)),
                          "seed": draw(st.integers(0, 2**32 - 1))}


def by_hand(blocks, is_b, sigma, stratum, n_perm, seed):
    """The same method written in the plainest way: one map and one shuffle at a time."""
    maps = np.array([gaussian_filter(b, sigma, mode="constant") for b in blocks])
    maps = np.array([m / m.sum() for m in maps])
    stratum = np.zeros(len(is_b)) if stratum is None else stratum
    diffs = [maps[g].mean(axis=0) - maps[~g].mean(axis=0)
             for g in [is_b, *shuffled_labels(is_b, stratum, n_perm, seed)]]
    return diffs[0], np.array([np.abs(d).max() for d in diffs])


@slow
@given(cases())
def test_it_is_max_t_written_out_by_hand(case):
    """Also: the smallest adjusted p is the p of a global test on the largest difference."""
    blocks, is_b, kw = case
    r = where(blocks, is_b, 1.0, **kw)
    diff, largest = by_hand(blocks, is_b, 1.0, **kw)
    np.testing.assert_allclose(r["diff"], diff, rtol=0, atol=1e-13)
    assert r["p"].min() == (largest >= largest[0] - 1e-12).mean()
    p = (largest[:, None, None] >= np.abs(diff) - 1e-12).mean(axis=0)
    np.testing.assert_array_equal(r["p"], p)


@slow
@given(cases(), st.integers(1, 90))
def test_batch_size_changes_nothing(case, batch):
    blocks, is_b, kw = case
    one, two = where(blocks, is_b, 1.0, **kw), where(blocks, is_b, 1.0, batch=batch, **kw)
    np.testing.assert_array_equal(one["p"], two["p"])
    np.testing.assert_array_equal(one["diff"], two["diff"])


@slow
@given(cases())
def test_swapping_the_groups_flips_diff_and_keeps_p(case):
    blocks, is_b, kw = case
    one, two = where(blocks, is_b, 1.0, **kw), where(blocks, ~is_b, 1.0, **kw)
    np.testing.assert_allclose(one["diff"], -two["diff"], rtol=0, atol=1e-13)
    np.testing.assert_array_equal(one["p"], two["p"])


@slow
@given(cases(), st.integers(1, 1000))
def test_number_of_cells_of_a_patient_does_not_matter(case, factor):
    blocks, is_b, kw = case
    more = blocks.copy()
    more[0] *= factor
    one, two = where(blocks, is_b, 1.0, **kw), where(more, is_b, 1.0, **kw)
    np.testing.assert_allclose(one["diff"], two["diff"], rtol=0, atol=1e-13)
    np.testing.assert_array_equal(one["p"], two["p"])


def test_p_agrees_with_full_enumeration():
    blocks = simulate_cells(np.random.default_rng(11), 8, cells=150)
    maps = gaussian_filter(blocks, (0, 2, 2), mode="constant")
    maps /= maps.sum(axis=(1, 2), keepdims=True)
    largest = []
    for c in combinations(range(8), 4):
        g = np.isin(np.arange(8), c)
        largest.append(np.abs(maps[g].mean(axis=0) - maps[~g].mean(axis=0)).max())
    r = where(blocks, np.arange(8) >= 4, 2.0, n_perm=9999, seed=1)
    exact = (np.array(largest)[:, None, None] >= np.abs(r["diff"]) - 1e-12).mean(axis=0)
    assert np.abs(r["p"] - exact).max() < 0.02


def test_a_moved_cell_type_is_marked_in_the_right_place():
    rng = np.random.default_rng(2)
    blocks = np.concatenate([simulate_cells(rng, 10), simulate_cells(rng, 10, effect=0.5)])
    r = where(blocks, np.arange(20) >= 10, 2.0)
    assert r["p"][14, 14] <= 0.05 and r["diff"][14, 14] > 0  # the type that grows
    assert r["p"][0, 47] == 1  # an empty corner


def test_strata_hold_the_labels():
    rng = np.random.default_rng(3)
    blocks, is_b = simulate_cells(rng, 8), np.arange(8) % 2 == 0
    assert (where(blocks, is_b, 2.0, stratum=np.arange(8), n_perm=49)["p"] == 1).all()
    pairs = where(blocks, is_b, 2.0, stratum=np.arange(8) // 2, n_perm=499)
    assert pairs["p"].min() > 0.05  # 4 pairs have 8 different splits, so p is at least 1/8


def test_shuffles_are_those_of_compare():
    """The two functions share the code that draws the labels."""
    is_b, stratum = np.arange(12) % 3 == 0, np.arange(12) // 4
    rows = shuffled_labels(is_b, stratum, 200, 5)
    for s in range(3):
        assert (rows[:, stratum == s].sum(axis=1) == is_b[stratum == s].sum()).all()
    assert len({tuple(r) for r in rows.tolist()}) > 20


@pytest.mark.parametrize("change, match", [
    ({"blocks": np.ones((4, 5))}, "samples, y, x"),
    ({"blocks": np.full((4, 5, 5), np.nan)}, "finite"),
    ({"blocks": -np.ones((4, 5, 5))}, "not negative"),
    ({"is_b": [True, False]}, "one value per sample"),
    ({"stratum": [1, 2]}, "one value per sample"),
    ({"is_b": [True] * 4}, "both groups"),
    ({"n_perm": 0}, "at least 1"),
    ({"blocks": np.ones((4, 5, 5)) * np.array([1, 0, 0, 1])[:, None, None]}, "2 are empty"),
])
def test_clear_errors(change, match):
    good = {"blocks": np.ones((4, 5, 5)), "is_b": [True, True, False, False], "sigma": 1.0}
    where(**good)
    with pytest.raises(ValueError, match=match):
        where(**good | change)


def test_input_is_not_changed_and_the_same_seed_gives_the_same_maps():
    blocks = simulate_cells(np.random.default_rng(4), 8)
    copy, is_b = blocks.copy(), np.arange(8) >= 4
    one, two = (where(blocks, is_b, 2.0, n_perm=99, seed=9) for _ in range(2))
    np.testing.assert_array_equal(blocks, copy)
    np.testing.assert_array_equal(one["p"], two["p"])


def test_diff_is_that_of_compare_with_equal_weights_away_from_the_edge():
    """compare() scales before smoothing, where() after it. They only differ at the edge."""
    rng = np.random.default_rng(5)
    blocks, is_b = np.zeros((8, 40, 40)), np.arange(8) >= 4
    blocks[:, 15:25, 15:25] = rng.integers(0, 20, (8, 10, 10))
    r = compare(blocks, is_b, 1.5, n_perm=9, equal_weight=True)
    np.testing.assert_allclose(where(blocks, is_b, 1.5, n_perm=9)["diff"], r["diff"], atol=1e-12)
