from itertools import combinations

import numpy as np
import pytest

from samegrid.core import compare, density, naive_p, simulate_cells, simulate_traffic


@pytest.fixture
def blocks():
    rng = np.random.default_rng(1)
    return np.concatenate([simulate_cells(rng, 6), simulate_cells(rng, 6, effect=0.2)])


IS_B = np.arange(12) >= 6


def test_identical_groups_give_zero():
    half = simulate_cells(np.random.default_rng(2), 4)
    r = compare(np.concatenate([half, half]), np.arange(8) >= 4, 2.0, n_perm=99)
    assert r["t"] == 0
    assert r["p"] == 1


def test_swapping_groups_flips_only_the_sign(blocks):
    r, s = (compare(blocks, g, 2.0, n_perm=9) for g in (IS_B, ~IS_B))
    assert r["t"] > 0
    assert r["t"] == pytest.approx(s["t"], abs=1e-12)
    np.testing.assert_allclose(r["diff"], -s["diff"], atol=1e-12)


def test_batch_size_does_not_change_p():
    rng = np.random.default_rng(3)
    null = simulate_cells(rng, 12)  # no effect, so p is not stuck at its minimum
    p = [compare(null, IS_B, 2.0, n_perm=199, seed=5, batch=b)["p"] for b in (1, 17, 64)]
    assert p[0] == p[1] == p[2]
    assert 1 / 200 < p[0] < 1


def test_scaling_all_counts_changes_nothing(blocks):
    r, s = (compare(k * blocks, IS_B, 2.0, n_perm=199) for k in (1, 7))
    assert r["p"] == s["p"]
    assert r["t"] == pytest.approx(s["t"], abs=1e-12)
    np.testing.assert_allclose(r["diff"], s["diff"], atol=1e-12)


def test_empty_group_raises(blocks):
    blocks[IS_B] = 0
    with pytest.raises(ValueError, match="empty group"):
        compare(blocks, IS_B, 2.0, n_perm=9)


@pytest.mark.parametrize("bad", [np.nan, np.inf, -1.0])
def test_bad_counts_raise(blocks, bad):
    blocks[0, 0, 0] = bad
    with pytest.raises(ValueError, match="finite"):
        compare(blocks, IS_B, 2.0, n_perm=9)


def test_p_agrees_with_full_enumeration():
    """With 4 vs 4 there are only 70 splits, so the exact p can be counted."""
    blocks = simulate_cells(np.random.default_rng(11), 8, cells=100)
    is_b = np.arange(8) >= 4

    def t(b_rows):
        b = np.isin(np.arange(8), b_rows)
        d = density(blocks[b].sum(axis=0), 2.0) - density(blocks[~b].sum(axis=0), 2.0)
        return 0.5 * np.abs(d).sum()

    ts = np.array([t(c) for c in combinations(range(8), 4)])
    exact = np.mean(ts >= t([4, 5, 6, 7]) - 1e-12)
    n = 9999
    got = compare(blocks, is_b, 2.0, n_perm=n, seed=1)["p"]
    assert 0.05 < exact < 1
    assert abs(got - exact) < 4 * np.sqrt(exact * (1 - exact) / n) + 1 / n


def test_shuffles_stay_inside_strata(blocks):
    """One block per stratum leaves nothing to shuffle, so every shuffle ties."""
    assert compare(blocks, IS_B, 2.0, stratum=np.arange(12), n_perm=99)["p"] == 1
    assert compare(blocks, IS_B, 2.0, n_perm=99)["p"] < 1


def test_naive_test_is_fine_when_points_really_are_independent():
    """The naive test fails because of grouping, not because it is coded badly."""
    rng = np.random.default_rng(4)
    prob = density(simulate_cells(rng, 1)[0], 2.0).ravel()
    alarms = 0
    for seed in range(200):
        blocks = rng.multinomial(2000, prob, size=2).reshape(2, 48, 48)
        alarms += naive_p(blocks, [False, True], 2.0, 199, seed) <= 0.05
    assert alarms <= 22  # binomial(200, 0.05): more than 22 has probability under 0.001


def test_simulators_return_counts_per_block():
    rng = np.random.default_rng(6)
    cells, ships = simulate_cells(rng, 3, cells=500), simulate_traffic(rng, 3)
    assert cells.shape == ships.shape == (3, 48, 48)
    assert (cells.sum(axis=(1, 2)) <= 500).all() and (cells.sum(axis=(1, 2)) > 450).all()
    assert (ships.sum(axis=(1, 2)) > 0).all()
