import numpy as np
import pytest

from samegrid.blocks import lowest_p, points_to_blocks

BOUNDS = (0, 4, 0, 2)


def test_points_land_in_the_right_block_row_and_column():
    blocks, is_b, stratum = points_to_blocks(
        [0.5, 0.5, 3.5, 4.0], [0.5, 0.5, 0.5, 2.0], ["s1", "s1", "s1", "s2"],
        ["a", "a", "a", "b"], BOUNDS, shape=(2, 4))
    assert blocks.shape == (2, 2, 4) and is_b.tolist() == [False, True] and stratum is None
    assert blocks[0].tolist() == [[2, 0, 0, 1], [0, 0, 0, 0]]
    assert blocks[1].tolist() == [[0, 0, 0, 0], [0, 0, 0, 1]]  # upper edge counts as inside


def test_point_order_does_not_matter():
    rng = np.random.default_rng(0)
    n = 300
    x, y = rng.uniform(0, 4, n), rng.uniform(0, 2, n)
    sample = rng.integers(0, 6, n)
    group = np.where(sample < 3, "a", "b")
    order = rng.permutation(n)
    one = points_to_blocks(x, y, sample, group, BOUNDS)
    two = points_to_blocks(x[order], y[order], sample[order], group[order], BOUNDS)
    np.testing.assert_array_equal(one[0], two[0])
    assert one[1].tolist() == two[1].tolist() and one[0].sum() == n


def test_paired_samples_need_a_stratum_and_keep_it():
    ones, patients = [1, 1, 1, 1], ["p1", "p2", "p1", "p2"]
    args = (ones, ones, patients, ["ctrl", "ctrl", "x", "x"], BOUNDS)
    with pytest.raises(ValueError, match="in both groups"):
        points_to_blocks(*args)
    blocks, is_b, stratum = points_to_blocks(*args, stratum=patients, group_b="ctrl")
    assert len(blocks) == 4 and is_b.tolist() == [True, False, True, False]
    assert stratum.tolist() == ["p1", "p1", "p2", "p2"]


@pytest.mark.parametrize("change, match", [
    ({"x": [1, 9]}, "outside"),
    ({"x": [1, np.nan]}, "missing"),
    ({"x": [1]}, "same length"),
    ({"group": ["a", "a"]}, "two groups"),
    ({"group": ["a", None]}, "group is missing"),
    ({"sample": ["s", float("nan")]}, "sample is missing"),
    ({"group_b": "c"}, "not found"),
    ({"bounds": (4, 0, 0, 2)}, "bounds"),
    ({"x": [1, 1, 1], "y": [1, 1, 1], "sample": ["s", "s", "t"], "group": ["a", "a", "b"],
      "stratum": ["u", "v", "u"]}, "more than one stratum"),
])
def test_bad_input_gives_a_clear_error(change, match):
    args = {"x": [1, 1], "y": [1, 1], "sample": ["s", "t"], "group": ["a", "b"], "bounds": BOUNDS}
    with pytest.raises(ValueError, match=match):
        points_to_blocks(**(args | change))


@pytest.mark.parametrize("a, b, want", [(4, 4, 2 / 70), (3, 3, 2 / 20), (2, 3, 1 / 10), (1, 1, 1)])
def test_lowest_p_without_strata(a, b, want):
    assert lowest_p([False] * a + [True] * b) == pytest.approx(want)


def test_lowest_p_with_pairs_and_with_few_shuffles():
    is_b, pair = [False, True] * 8, np.repeat(np.arange(8), 2)
    assert lowest_p(is_b, pair) == pytest.approx(2 / 256)
    assert lowest_p(is_b, pair, n_perm=99) == pytest.approx(1 / 100)
