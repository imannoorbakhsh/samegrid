"""compare() must give the same answers as the slow version it replaced."""
import sys
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.extra.numpy import arrays
from scipy.ndimage import gaussian_filter

from samegrid import calibrate
from samegrid.core import compare, density, shuffled_t, simulate_cells, simulate_traffic

sys.path.insert(0, str(Path(__file__).parents[1] / "bench"))
from reference import compare_reference  # noqa: E402
from workload import make_call  # noqa: E402


def outcome(call, *args, **kw):
    """The result, or the type and text of the error."""
    try:
        return call(*args, **kw)
    except ValueError as err:
        return str(err)


def assert_same(*args, **kw):
    new, old = outcome(compare, *args, **kw), outcome(compare_reference, *args, **kw)
    if isinstance(old, str) or isinstance(new, str):
        assert new == old
        return new
    assert new["t"] == old["t"]  # both measure the real groups in the same way
    assert new["p"] == old["p"]
    np.testing.assert_array_equal(new["diff"], old["diff"])
    return new


@st.composite
def cases(draw):
    """Uneven groups, empty map cells, empty samples, and up to 3 strata of any size."""
    n = draw(st.integers(2, 9))
    ny, nx = draw(st.integers(1, 9)), draw(st.integers(1, 9))
    top = draw(st.sampled_from([1, 3, 50, 10**6]))
    blocks = draw(arrays(np.int64, (n, ny, nx), elements=st.integers(0, top), fill=st.just(0)))
    is_b = draw(arrays(bool, n))
    stratum = draw(st.none() | arrays(np.int64, n, elements=st.integers(0, 2)))
    return ((blocks, is_b, draw(st.sampled_from([0, 0.3, 1.0, 2.0, 7.5]))),
            {"stratum": stratum, "n_perm": draw(st.integers(1, 80)),
             "seed": draw(st.integers(0, 2**32 - 1)), "batch": draw(st.integers(1, 90))})


@settings(deadline=None, max_examples=400)
@given(cases())
def test_random_small_cases(case):
    args, kw = case
    assert_same(*args, **kw)


@pytest.mark.parametrize("sigma", [0.5, 1.0, 2.0, 4.0])
@pytest.mark.parametrize("n_a, strata", [(8, 1), (3, 1), (8, 4), (5, 2)])
def test_made_up_cells(sigma, n_a, strata):
    blocks = simulate_cells(np.random.default_rng(5), 16)
    r = assert_same(blocks, np.arange(16) >= n_a, sigma, stratum=np.arange(16) % strata,
                    n_perm=499, seed=3)
    assert 0 < r["t"] < 1


@pytest.mark.parametrize("sigma", [0, 0.5, 2.0, 6.0])
def test_t_of_every_shuffle(sigma):
    """compare() only returns p, so check the shuffled t values against the direct way."""
    rng = np.random.default_rng(10)
    blocks = np.concatenate([simulate_cells(rng, 5), simulate_traffic(rng, 6)])
    labels = rng.random((200, 11)) < rng.uniform(0.2, 0.8, (200, 1))
    labels[:, 0], labels[:, 1] = True, False
    smooth = gaussian_filter(blocks, (0, sigma, sigma), mode="constant").reshape(11, -1)
    direct = [0.5 * np.abs(density(blocks[g].sum(axis=0), sigma)
                           - density(blocks[~g].sum(axis=0), sigma)).sum() for g in labels]
    got = shuffled_t(smooth, smooth.sum(axis=1), labels)
    np.testing.assert_allclose(got, direct, rtol=0, atol=1e-12)


def test_made_up_ships():
    blocks = simulate_traffic(np.random.default_rng(6), 56)
    assert_same(blocks, np.arange(56) >= 28, 1.0, stratum=np.arange(56) % 7, n_perm=499)


def test_benchmark_data_on_a_wide_grid():
    args, kw = make_call(n=8, shape=(40, 70), sigma=2.0, strata=2, n_perm=499)
    assert_same(*args, **kw)


def test_very_uneven_samples():
    """One sample with a million times more points must not cost accuracy in the others."""
    blocks = simulate_cells(np.random.default_rng(8), 10)
    blocks[0] *= 1e6
    assert_same(blocks, np.arange(10) >= 5, 2.0, n_perm=499)


@pytest.mark.parametrize("seed", range(5))
def test_uneven_samples_with_fractions(seed):
    """Dividing all counts by 7 must not break ties, also when one sample is very large.

    The old version fails this: it found group A as total minus B, which loses digits.
    """
    blocks = np.random.default_rng(seed).integers(0, 9, (6, 8, 8)).astype(float)
    blocks[0] *= 1e9
    one, two = (compare(b, np.arange(6) < 3, 1.0) for b in (blocks, blocks / 7))
    assert one["p"] == two["p"]
    assert abs(one["t"] - two["t"]) <= 1e-12


@pytest.mark.filterwarnings("ignore::RuntimeWarning")  # NumPy warns about the overflow
@pytest.mark.parametrize("factor", [1e-320, 2e307])
def test_counts_outside_the_number_range_are_an_error(factor):
    """They used to give NaN and then the lowest possible p, a false discovery."""
    blocks = np.random.default_rng(0).integers(0, 9, (6, 8, 8)) * factor
    with pytest.raises(ValueError, match="too large or too small"):
        compare(blocks, np.arange(6) >= 3, 1.0)


def test_a_group_total_outside_the_number_range_is_an_error():
    """Every sample fits, but their sum does not. That gave no NaN and the lowest possible p."""
    blocks = np.ones((8, 2, 2))  # all maps are equal, so the right answer is p = 1
    blocks[4:] *= 1.25e307
    with pytest.raises(ValueError, match="too large or too small"):
        compare(blocks, np.arange(8) >= 4, 0)


@pytest.mark.parametrize("is_b, stratum", [
    (np.arange(8) >= 4, [0, 0, 0, 0]),  # the other four samples were never shuffled
    (np.arange(8)[None] >= 4, None),  # only the first sample was "shuffled"
])
def test_labels_must_fit_the_samples(is_b, stratum):
    blocks = np.random.default_rng(0).integers(0, 9, (8, 5, 5))
    with pytest.raises(ValueError, match="one value per sample"):
        compare(blocks, is_b, 1.0, stratum=stratum)


def test_ties_are_counted_the_same():
    """With 3 against 3 there are 20 splits, so most shuffles tie with another one."""
    blocks = simulate_cells(np.random.default_rng(9), 6)
    r = assert_same(blocks, np.arange(6) >= 3, 2.0, n_perm=999)
    assert r["p"] < 1


def test_a_shuffled_group_without_points_is_the_same_error():
    blocks = np.zeros((4, 5, 5))
    blocks[[0, 2], 2, 2] = 3  # the real groups have points, some shuffled groups do not
    assert "empty group" in assert_same(blocks, [False, False, True, True], 1.0, n_perm=99)


def test_no_shuffles_is_the_same_error():
    blocks = simulate_cells(np.random.default_rng(9), 6)
    assert "concatenate" in assert_same(blocks, np.arange(6) >= 3, 2.0, n_perm=0)


def test_blocks_must_be_a_stack_of_maps():
    with pytest.raises(ValueError):
        compare_reference(np.ones((4, 5)), np.arange(4) >= 2, 1.0)
    with pytest.raises(ValueError, match="samples, y, x"):
        compare(np.ones((4, 5)), np.arange(4) >= 2, 1.0)


@pytest.mark.parametrize("threads", [2, 5])
def test_threads_do_not_change_the_result(threads):
    blocks = simulate_cells(np.random.default_rng(9), 12)
    r = assert_same(blocks, np.arange(12) >= 6, 2.0, n_perm=999)
    s = compare(blocks, np.arange(12) >= 6, 2.0, n_perm=999, threads=threads)
    assert (r["t"], r["p"]) == (s["t"], s["p"])
    blocks[1:] = 0
    with pytest.raises(ValueError, match="empty group"):
        compare(blocks, np.arange(12) >= 6, 2.0, threads=threads)


def test_input_is_not_changed():
    blocks = simulate_cells(np.random.default_rng(9), 6)
    copy = blocks.copy()
    compare(blocks, np.arange(6) >= 3, 2.0, n_perm=9)
    np.testing.assert_array_equal(blocks, copy)


@pytest.mark.parametrize("scenario", calibrate.SCENARIOS, ids=lambda s: s[0])
def test_first_repeats_of_the_simulation_table(scenario, monkeypatch):
    name, kind, n, effect, _ = scenario
    roots = np.random.SeedSequence(7).spawn(len(calibrate.SCENARIOS))
    seeds = roots[calibrate.SCENARIOS.index(scenario)].spawn(3)
    new = [calibrate.one((name, kind, n, effect, s)) for s in seeds]
    monkeypatch.setattr(calibrate, "compare", compare_reference)
    assert new == [calibrate.one((name, kind, n, effect, s)) for s in seeds]
