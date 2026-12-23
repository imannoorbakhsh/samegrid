"""Properties of compare() that must hold for any counts, checked with Hypothesis."""
import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.extra.numpy import arrays

from samegrid.core import compare

SIGMA = 1.0
slow = settings(deadline=None, max_examples=150)


@st.composite
def cases(draw):
    """Small count maps for 2 to 5 samples per group, in mixed order, no empty sample."""
    n_a, n_b = draw(st.integers(2, 5)), draw(st.integers(2, 5))
    n = n_a + n_b
    blocks = draw(arrays(np.int64, (n, 5, 6), elements=st.integers(0, 50))).astype(float)
    blocks[:, draw(st.integers(0, 4)), draw(st.integers(0, 5))] += 1
    is_b = np.array(draw(st.permutations([False] * n_a + [True] * n_b)))
    return blocks, is_b, draw(st.integers(0, 2**32 - 1)), draw(st.integers(1, 60))


@slow
@given(cases())
def test_swapping_the_groups_flips_the_map(case):
    blocks, is_b, seed, n_perm = case
    one = compare(blocks, is_b, SIGMA, n_perm=n_perm, seed=seed)
    two = compare(blocks, ~is_b, SIGMA, n_perm=n_perm, seed=seed)
    np.testing.assert_allclose(one["diff"], -two["diff"], rtol=0, atol=1e-12)
    assert abs(one["t"] - two["t"]) < 1e-12
    assert one["p"] == two["p"]


@slow
@given(cases(), st.integers(1, 10_000))
def test_scaling_all_counts_changes_nothing(case, factor):
    blocks, is_b, seed, n_perm = case
    one = compare(blocks, is_b, SIGMA, n_perm=n_perm, seed=seed)
    two = compare(blocks * factor, is_b, SIGMA, n_perm=n_perm, seed=seed)
    np.testing.assert_allclose(one["diff"], two["diff"], rtol=0, atol=1e-12)
    assert one["p"] == two["p"]


@slow
@given(cases())
def test_p_stays_in_its_range(case):
    blocks, is_b, seed, n_perm = case
    r = compare(blocks, is_b, SIGMA, n_perm=n_perm, seed=seed)
    assert 1 / (n_perm + 1) <= r["p"] <= 1
    assert 0 <= r["t"] <= 1 + 1e-12


@slow
@given(cases(), st.integers(1, 70))
def test_batch_size_does_not_matter(case, batch):
    blocks, is_b, seed, n_perm = case
    one = compare(blocks, is_b, SIGMA, n_perm=n_perm, seed=seed)
    two = compare(blocks, is_b, SIGMA, n_perm=n_perm, seed=seed, batch=batch)
    assert one["p"] == two["p"] and one["t"] == two["t"]
