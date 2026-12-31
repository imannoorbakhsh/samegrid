"""equal_weight in compare() and the report of check_design()."""
import numpy as np
import pytest

from samegrid.core import compare, simulate_cells
from samegrid.design import check_design, design_warnings


def cells(n, many=1, seed=0):
    """n samples per group, with `many` times more points in every sample of group B."""
    blocks = simulate_cells(np.random.default_rng(seed), 2 * n)
    blocks[n:] *= many
    return blocks, np.arange(2 * n) >= n


@pytest.fixture
def uneven():
    rng = np.random.default_rng(1)
    blocks = np.concatenate([simulate_cells(rng, 1, cells=c) for c in
                             (100, 150, 900, 300, 2000, 1500, 60, 700)])
    return blocks, np.arange(8) >= 4


@pytest.mark.parametrize("extra", [{}, {"threads": 3}, {"stratum": np.arange(8) % 4},
                                   {"stratum": np.arange(8) % 2, "threads": 2, "batch": 7}])
def test_equal_weight_is_dividing_by_hand(uneven, extra):
    blocks, is_b = uneven
    copy = blocks.copy()
    by_hand = blocks / blocks.sum(axis=(1, 2), keepdims=True)
    one = compare(blocks, is_b, 2.0, n_perm=299, seed=3, equal_weight=True, **extra)
    two = compare(by_hand, is_b, 2.0, n_perm=299, seed=3, **extra)
    assert (one["t"], one["p"]) == (two["t"], two["p"])
    np.testing.assert_array_equal(one["diff"], two["diff"])
    np.testing.assert_array_equal(blocks, copy)


def test_the_default_does_not_weight(uneven):
    blocks, is_b = uneven
    plain = compare(blocks, is_b, 2.0, n_perm=99)
    assert plain["t"] == compare(blocks, is_b, 2.0, n_perm=99, equal_weight=False)["t"]
    assert plain["t"] != compare(blocks, is_b, 2.0, n_perm=99, equal_weight=True)["t"]


def test_equal_weight_with_an_empty_sample_is_an_error(uneven):
    blocks, is_b = uneven
    blocks[[1, 6]] = 0
    compare(blocks, is_b, 2.0, n_perm=9)  # fine without it
    with pytest.raises(ValueError, match="2 samples are empty"):
        compare(blocks, is_b, 2.0, n_perm=9, equal_weight=True)
    assert "2 samples have no points" in check_design(blocks, is_b)


def test_report_has_the_numbers_and_no_warning_for_a_good_design():
    blocks = np.zeros((16, 3, 3))
    blocks[:, 1, 1] = [*range(100, 108), *range(101, 109)]
    text = check_design(blocks, np.arange(16) >= 8)
    assert "Group A: 8 samples, with 100 to 107 points per sample (median 103.5)." in text
    assert "Group B: 8 samples, with 101 to 108 points per sample (median 104.5)." in text
    assert "can reach: 0.00016" in text and text.endswith("No warnings.")


@pytest.mark.parametrize("many, warned", [(1, False), (1.9, False), (2, True), (0.5, True)])
def test_uneven_totals(many, warned):
    blocks, is_b = np.ones((16, 2, 2)), np.arange(16) >= 8
    blocks[8:] *= many
    text = "\n".join(design_warnings(blocks, is_b))
    assert ("equal_weight=True" in text) == warned
    if warned:
        assert f"Group {'B' if many > 1 else 'A'} has 2.0 times" in text
        assert "results/uneven/check.md" in text


def test_equal_weights_are_not_promised_for_groups_of_different_size():
    blocks, is_b = np.ones((24, 2, 2)), np.arange(24) >= 6
    blocks[is_b] *= 10
    assert "still gave far too many false alarms" in design_warnings(blocks, is_b)[0]
    assert "still gave" not in design_warnings(blocks[:12], is_b[:12])[0]


def test_uneven_numbers_inside_both_groups_do_not_warn():
    """Only a difference between the groups gave wrong rates in results/uneven/check.md."""
    blocks = np.ones((16, 2, 2)) * np.tile([1, 10], 8)[:, None, None]
    assert design_warnings(blocks, np.arange(16) >= 8) == []


@pytest.mark.parametrize("n, words", [(3, "can never reach 0.05"), (4, "smaller group has 4"),
                                      (7, "smaller group has 7"), (8, None)])
def test_too_few_samples(n, words):
    found = design_warnings(*cells(n))
    assert len(found) == (words is not None) and (words is None or words in found[0])


def test_strata_that_cannot_swap():
    blocks, is_b = cells(8)
    fine = np.arange(16) % 8
    assert design_warnings(blocks, is_b, fine) == []
    stuck = np.where(np.isin(fine, [0, 1]), np.arange(16) + 100, fine)
    text = check_design(blocks, is_b, stuck)
    assert "In 4 strata all samples are in one group, so their 4 labels cannot swap" in text
    assert "100, 101, 108, ..." in text and "Strata: 10." in text


def test_if_nothing_can_swap_p_is_one_and_the_report_says_so():
    blocks, is_b = cells(4)
    text = check_design(blocks, is_b, np.arange(8))
    assert "can reach: 1." in text and "can never reach 0.05" in text
    assert compare(blocks, is_b, 2.0, stratum=np.arange(8), n_perm=19)["p"] == 1


def test_one_empty_group_and_wrong_shapes():
    blocks, is_b = cells(4)
    assert "One group has no samples" in check_design(blocks, is_b & False)
    with pytest.raises(ValueError, match="samples, y, x"):
        check_design(blocks[0], is_b)
    for labels, stratum in ((is_b[:5], None), (is_b, [1, 2])):
        with pytest.raises(ValueError, match="one value per sample"):
            check_design(blocks, labels, stratum)
