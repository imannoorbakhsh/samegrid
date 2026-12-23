import runpy
from datetime import date
from pathlib import Path

import pytest

pl = pytest.importorskip("polars")
pytest.importorskip("pyproj")
pytest.importorskip("remotezip")
SHIPS = runpy.run_path(str(Path(__file__).parents[1] / "scripts" / "ships.py"))

HEAD = "# Timestamp,Type of mobile,MMSI,Latitude,Longitude,SOG,Ship type"
ROWS = [  # made-up ships
    "16/06/2020 00:00:01,Class A,111,56.0,11.0,10.0,Undefined",  # typed later, kept
    "16/06/2020 00:00:30,Class A,111,56.1,11.0,10.0,Cargo",      # same minute, dropped
    "16/06/2020 00:01:05,Class A,111,56.2,11.0,10.0,Cargo",      # next minute, kept
    "16/06/2020 00:02:05,Class A,111,56.2,11.0,0.3,Cargo",       # too slow
    "16/06/2020 00:00:01,Class A,222,56.0,11.0,10.0,Fishing",    # wrong type
    "16/06/2020 00:00:01,Class A,333,91.0,181.0,10.0,Tanker",    # no valid position
    "16/06/2020 00:00:01,Base Station,444,56.0,11.0,,Undefined",
]


def test_read_day_filters_and_hides_ids(tmp_path):
    f = tmp_path / "day.csv"
    f.write_text("\n".join([HEAD, *ROWS]) + "\n")
    rows = SHIPS["read_day"](f, b"k" * 32)
    assert sorted(rows["lat"]) == [56.0, 56.2]
    assert rows["ship"].n_unique() == 1
    assert "111" != rows["ship"][0] and "MMSI" not in rows.columns
    assert SHIPS["read_day"](f, b"j" * 32)["ship"][0] != rows["ship"][0]


def test_reports_in_the_same_second_give_the_same_row_in_any_order(tmp_path):
    ties = [f"16/06/2020 00:00:01,Class A,111,{56 + i / 100},11.0,10.0,Cargo" for i in range(9)]
    first = []
    for name, rows in (("a", ties), ("b", ties[::-1])):
        (tmp_path / name).write_text("\n".join([HEAD, *rows]) + "\n")
        first.append(SHIPS["read_day"](tmp_path / name, b"k" * 32)["lat"].to_list())
    assert first[0] == first[1]


def test_cells_with_under_five_ships_are_hidden():
    pairs = pl.DataFrame({"cell": [0] * 4 + [1] * 5 + [2] * 9,
                          "ship": list("abcd") + list("abcde") + ["a"] * 9})
    hidden = SHIPS["few_ships"](pairs).ravel()
    assert hidden[:3].tolist() == [True, False, True]


def test_month_design_matches_weekdays(monkeypatch):
    scripts = Path(__file__).parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    days = runpy.run_path(str(scripts / "ships_month.py"))["days"](28)
    kinds = [date.fromisoformat(d).weekday() for d in days]
    assert kinds[:28] == kinds[28:]
    assert (days[0], days[27], days[28], days[55]) == (
        "2020-06-03", "2020-06-30", "2020-07-01", "2020-07-28")


def test_block_splits_use_matched_whole_weeks(monkeypatch):
    scripts = Path(__file__).parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    mod = runpy.run_path(str(scripts / "ships_blocks.py"))
    ends = {name: (a[0], a[-1], b[0], b[-1]) for name, (a, b) in mod["SPLITS"].items()}
    assert ends == {
        "June vs July": ("2020-06-03", "2020-06-30", "2020-07-01", "2020-07-28"),
        "Within June": ("2020-06-03", "2020-06-16", "2020-06-17", "2020-06-30"),
        "Within July": ("2020-07-01", "2020-07-14", "2020-07-15", "2020-07-28"),
    }
    for a, b in mod["SPLITS"].values():
        assert len(a) == len(b) and not set(a) & set(b)
        for week in range(0, len(a), 7):
            for side in (a, b):
                kinds = [date.fromisoformat(d).weekday() for d in side[week:week + 7]]
                assert kinds == [2, 3, 4, 5, 6, 0, 1]
    assert mod["lowest_p"](6) == pytest.approx(1 / 3)  # 2 vs 2 weeks
    assert mod["lowest_p"](70) == pytest.approx(1 / 35)  # 4 vs 4 weeks
    assert mod["lowest_p"](70**7) == 1 / 10000  # limited by the number of shuffles
