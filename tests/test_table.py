from pathlib import Path

import numpy as np
import pytest

from samegrid.table import analyse, read_csv

EXAMPLE = Path(__file__).parents[1] / "examples" / "example.csv"


def made_up(n_a, n_b, shift=0.0, seed=0, points=30):
    rng = np.random.default_rng(seed)
    lines = ["x,y,sample,group"]
    for i in range(n_a + n_b):
        for x, y in rng.normal(0, 1, (points, 2)) + [shift * (i >= n_a), 0]:
            lines.append(f"{x:.4f},{y:.4f},s{i},{'b' if i >= n_a else 'a'}")
    return "\n".join(lines).encode()


def test_example_shows_a_difference():
    r = analyse(read_csv(EXAMPLE.read_bytes()), n_perm=999)
    assert r["groups"] == ["control", "treated"] and r["samples"] == (8, 8)
    assert r["p"] <= 0.05 and "differ more than chance" in r["sentence"] and r["warning"] is None
    np.testing.assert_allclose(r["map_b"] - r["map_a"], r["diff"], atol=1e-12)


def test_equal_weight_reaches_the_test_and_the_maps():
    data = made_up(6, 6, points=30).decode().splitlines()
    extra = [line for line in data[1:] if line.endswith(",b")] * 9  # 10 times more points in b
    columns = read_csv("\n".join([*data, *extra]).encode())
    plain, equal = (analyse(columns, n_perm=99, equal_weight=w) for w in (False, True))
    assert plain["t"] == pytest.approx(equal["t"])  # equal numbers inside each group
    assert "equal_weight=True" in plain["design"] and "Group A: 6 samples" in plain["design"]
    np.testing.assert_allclose(equal["map_b"] - equal["map_a"], equal["diff"], atol=1e-12)


def test_marked_grid_cells_are_those_of_where():
    r = analyse(read_csv(EXAMPLE.read_bytes()), n_perm=999)
    assert r["marked"].any() and not r["marked"].all()
    assert np.abs(r["diff"])[r["marked"]].min() > np.median(np.abs(r["diff"]))
    assert not analyse(read_csv(made_up(3, 3, shift=5)), n_perm=999)["marked"].any()


def test_too_few_samples_never_claims_a_difference():
    r = analyse(read_csv(made_up(3, 3, shift=5)), n_perm=999)  # a huge change
    assert r["lowest_p"] == pytest.approx(0.1)
    assert "too few samples" in r["sentence"] and "3 against 3" in r["warning"]


def test_few_samples_give_a_softer_warning():
    r = analyse(read_csv(made_up(4, 4, shift=5)), n_perm=999)
    assert r["warning"].startswith("Few samples") and "differ more" in r["sentence"]


def test_no_difference_is_not_called_the_same():
    r = analyse(read_csv(made_up(8, 8)), n_perm=999)
    assert r["p"] > 0.05 and "does not prove" in r["sentence"]


def test_finnish_excel_file_gives_the_same_columns():
    plain = made_up(4, 4)
    finnish = plain.replace(b",", b";").replace(b".", b",").replace(b"\n", b"\r\n")
    finnish = b"\xef\xbb\xbf" + finnish  # the mark Excel puts first
    assert read_csv(finnish) == read_csv(plain)


def test_paired_file_needs_the_stratum_column():
    rows = ["x,y,sample,group,stratum"]
    rows += [f"{i},{j},p{i},{g},p{i}" for i in range(6) for j in (0, 1) for g in "ab"]
    r = analyse(read_csv("\n".join(rows).encode()), n_perm=99)
    assert r["samples"] == (6, 6) and r["lowest_p"] == pytest.approx(2 / 64)
    without = "\n".join(line.rsplit(",", 1)[0] for line in rows).encode()
    with pytest.raises(ValueError, match="both groups"):
        analyse(read_csv(without))


@pytest.mark.parametrize("data, match", [
    (b"", "no rows"),
    (b"x,y,group\n1,2,a\n", "Missing columns: sample"),
    (b"x,y,sample,group\n1,two,s,a\n", "Column y must hold numbers"),
    (b"x,y,sample,group\n1,2,s\n", "Row 2 has 3 values"),
    (b"\xff\xfe\x00", "UTF-8"),
])
def test_bad_files_get_a_plain_message(data, match):
    with pytest.raises(ValueError, match=match):
        read_csv(data)


def test_blank_labels_and_nan_are_errors():
    with pytest.raises(ValueError, match="sample is missing for 1 "):
        analyse(read_csv(b"x,y,sample,group\n1,2,,a\n2,3,t,b\n"))
    with pytest.raises(ValueError, match="without missing"):
        analyse(read_csv(b"x,y,sample,group\nnan,2,s,a\n2,3,t,b\n"))
