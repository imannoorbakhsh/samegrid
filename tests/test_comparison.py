"""The scripts behind docs/comparison.md. CNA itself is not needed here."""
import sys
from pathlib import Path

import numpy as np
import pytest

from samegrid.core import compare, simulate_cells

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import calibration_sizes  # noqa: E402
import spike_in  # noqa: E402
import uneven_cells  # noqa: E402
import where_runs  # noqa: E402
from comparison_tables import predicted  # noqa: E402
from shuffled_t import shuffled_values  # noqa: E402


def test_made_up_patients_match_the_published_simulation():
    """With the published settings, the new simulator must be the old one."""
    old = simulate_cells(np.random.default_rng(3), 4)
    new = calibration_sizes.make_patients(np.random.default_rng(3), 4, 500, 10.0, 0.7)
    np.testing.assert_array_equal(old, new)


def test_calibration_has_every_combination_and_no_seed_twice():
    jobs = calibration_sizes.jobs(1, 3)
    assert len(jobs) == 16 * 3 and len({j[:3] for j in jobs}) == 16
    assert len({tuple(j[3].generate_state(4)) for j in jobs}) == len(jobs)


def test_spike_moves_the_right_cells():
    rng = np.random.default_rng(0)
    patient = np.repeat(np.arange(8), 200)
    kind = np.where(rng.random(1600) < 0.2, "B cells", "other")
    xy = np.where((kind == "B cells")[:, None], 20.0, -20.0) + rng.normal(0, 0.1, (1600, 2))
    out = spike_in.spike(xy, patient, kind, [1, 5], 0.3, rng)
    moved = (out != xy).any(axis=1)
    assert np.bincount(patient[moved], minlength=8).tolist() == [0, 60, 0, 0, 0, 60, 0, 0]
    assert (np.abs(out[moved] - 20) < 1.5).all()


def test_spike_jobs_cover_all_splits():
    jobs = spike_in.jobs(draws=2)
    for share in spike_in.SHARES:
        mine = [j[:4] for j in jobs if j[0] == share]
        assert len(mine) == len(set(mine)) == (35 if share == 0 else 140)


def test_single_cells_give_the_same_counts():
    blocks = simulate_cells(np.random.default_rng(1), 3)
    xy, sample = spike_in.to_cells(blocks, np.random.default_rng(2))
    again = np.zeros_like(blocks)
    np.add.at(again, (sample, *np.rint(xy).astype(int).T), 1)
    np.testing.assert_array_equal(again, blocks)


def test_expected_alarm_rates_follow_from_the_number_of_splits():
    assert predicted(3) < 1e-6  # the lowest p is 0.1
    assert 1 / 35 < predicted(4) < 2 / 35  # the second split passes only by luck
    assert predicted(16) == pytest.approx(0.05)


def test_shuffled_values_are_those_of_compare():
    blocks = simulate_cells(np.random.default_rng(4), 8)
    is_b, stratum = np.arange(8) % 2 == 0, np.arange(8) // 2
    values = shuffled_values(blocks, is_b, 2.0, stratum, 199, 5)
    r = compare(blocks, is_b, 2.0, stratum=stratum, n_perm=199, seed=5)
    assert (1 + (values >= r["t"] - 1e-12).sum()) / 200 == r["p"]


def test_workarounds_do_what_the_design_says():
    rng = np.random.default_rng(6)
    blocks = np.concatenate([calibration_sizes.make_patients(rng, 2, c, 10.0, 0.7)
                             for c in (150, 900)])
    even = uneven_cells.equal_totals(blocks)
    np.testing.assert_allclose(even.sum(axis=(1, 2)), 1)
    np.testing.assert_allclose(even * blocks.sum(axis=(1, 2), keepdims=True), blocks)
    fewer = uneven_cells.downsample(blocks, rng)
    assert (fewer.sum(axis=(1, 2)) == blocks.sum(axis=(1, 2)).min()).all()
    assert (fewer <= blocks).all() and (fewer == np.rint(fewer)).all()
    blocks[0] = 0
    blocks[0, 5, 5] = 99
    with pytest.raises(ValueError, match="not applicable"):
        uneven_cells.downsample(blocks, rng)


def test_cell_numbers_of_the_uneven_runs():
    rng = np.random.default_rng(7)
    assert uneven_cells.cells_per_patient("200 vs 1000", 2, rng).tolist() == [200, 200, 1000, 1000]
    half = uneven_cells.cells_per_patient("half and half", 4, rng)
    assert half[:4].sum() == half[4:].sum() == 4400
    assert uneven_cells.cells_per_patient("random", 4, rng).sum() == 8800


def test_expected_rates_in_the_design():
    assert uneven_cells.expected(4) == 1 / 35
    assert uneven_cells.expected(8) == 321 / 6435
    assert uneven_cells.expected(16) == pytest.approx(0.05, abs=1e-7)


def test_moving_cells_between_two_types_leaves_the_others():
    """The unchanged areas in docs/where_plan.md must really be unchanged."""
    plain, moved = (calibration_sizes.make_patients(np.random.default_rng(8), 30, 4000, 40.0, 0.35,
                                                    moved=m) for m in (0.0, 0.6))
    one, two = ([b[:, a].sum() / b.sum() for a in where_runs.AREAS] for b in (plain, moved))
    assert two[0] > one[0] + 0.1 and two[1] < one[1] - 0.1
    assert abs(two[2] - one[2]) < 0.01 and abs(two[3] - one[3]) < 0.01
    assert not (np.sum(where_runs.AREAS, axis=0) > 1).any()  # the areas do not overlap


def test_testing_each_grid_cell_alone_is_the_same_method_without_the_adjustment():
    rng = np.random.default_rng(9)
    blocks, is_b = where_runs.make(rng, (4, 6), (300, 300), "high")
    adjusted = where_runs.where(blocks, is_b, 2.0, n_perm=999, seed=3)["p"].min()
    assert where_runs.alone(blocks, is_b, 3) <= adjusted


def test_right_rates_of_the_where_runs():
    assert where_runs.right_rate(4, 4) == 1 / 35
    assert where_runs.right_rate(6, 18) == pytest.approx(0.05, abs=1e-5)
