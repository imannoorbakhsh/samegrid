import io
import sys
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
import pytest

pl = pytest.importorskip("polars")
pytest.importorskip("pyproj")
pytest.importorskip("remotezip")
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import control_years  # noqa: E402
import fetch_control  # noqa: E402


@pytest.mark.parametrize("year", [2019, 2020, 2021])
def test_groups_have_four_of_every_weekday_and_matching_weeks(year):
    for name, (a, b) in control_years.splits(year).items():
        kinds = [[date.fromisoformat(d).weekday() for d in side] for side in (a, b)]
        assert kinds[0] == kinds[1]
        each = 4 if name == "June vs July" else 2
        assert set(Counter(kinds[0]).values()) == {each} and len(Counter(kinds[0])) == 7
    a, b = control_years.splits(year)["June vs July"]
    assert (a[0], a[-1], b[0], b[-1]) == (
        f"{year}-06-03", f"{year}-06-30", f"{year}-07-01", f"{year}-07-28")


@pytest.mark.parametrize("t, want", [
    ({2019: 0.05, 2020: 0.12, 2021: 0.08}, "clearly larger"),
    ({2019: 0.10, 2020: 0.12, 2021: 0.11}, "similar"),
    ({2019: 0.10, 2020: 0.05, 2021: 0.11}, "similar"),
    ({2019: 0.05, 2020: 0.12, 2021: 0.10}, "mixed"),
])
def test_reading_rule(t, want):
    assert control_years.verdict(t) == want


def test_missing_day_stops_the_run(tmp_path):
    days = fetch_control.year_days(2019)
    for d in days[:-1]:
        np.savez(tmp_path / f"{d}.npz", counts=np.ones((2, 2)))
        pl.DataFrame({"cell": [0], "ship": ["a"]}).write_parquet(tmp_path / f"{d}.parquet")
    with pytest.raises(SystemExit, match=days[-1]):
        control_years.load_year(2019, tmp_path)


@pytest.fixture
def fake_zip(monkeypatch):
    """A made-up monthly zip held in memory, read with the same byte ranges."""
    monkeypatch.setattr(fetch_control, "PIECE", 1000)
    rng = np.random.default_rng(0)
    body = (fetch_control.HEADER + "\n03/06/2019 00:00:00,x\n").encode() + rng.bytes(9000)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("aisdk-2019-06-02.csv", b"other day")
        z.writestr("aisdk-2019-06-03.csv", body)
    data, calls = buf.getvalue(), []

    def get(url, start, size):
        calls.append(start)
        return data[start:start + size]

    def find(url, day):
        return zipfile.ZipFile(io.BytesIO(data)).getinfo(f"aisdk-{day}.csv")

    return body, get, find, calls


def test_pieces_join_into_the_right_file_and_a_rerun_resumes(tmp_path, fake_zip):
    body, get, find, calls = fake_zip
    csv, pieces = fetch_control.download("2019-06-03", tmp_path, 3, get, find)
    assert csv.read_bytes() == body
    assert len(pieces) > 5
    fetch_control.check_csv(csv, "2019-06-03")
    pieces[2].unlink()
    calls.clear()
    fetch_control.download("2019-06-03", tmp_path, 3, get, find)
    assert len(calls) == 2  # the zip header and the one lost piece
    assert csv.read_bytes() == body


def test_damaged_download_is_an_error(tmp_path, fake_zip):
    _, get, find, _ = fake_zip
    _, pieces = fetch_control.download("2019-06-03", tmp_path, 3, get, find)
    bad = bytearray(pieces[3].read_bytes())
    bad[10] ^= 255
    pieces[3].write_bytes(bad)
    with pytest.raises(OSError, match="damaged"):
        fetch_control.download("2019-06-03", tmp_path, 3, get, find)
    assert not list(tmp_path.glob("*.piece"))  # so the next try starts clean


@pytest.mark.parametrize("text, match", [
    ("time,ship\n03/06/2019 00:00:00,1\n", "columns"),
    (fetch_control.HEADER + "\n04/06/2019 00:00:00,1\n", "date"),
])
def test_wrong_columns_or_date_stop_the_run(tmp_path, text, match):
    f = tmp_path / "day.csv"
    f.write_text(text)
    with pytest.raises(ValueError, match=match):
        fetch_control.check_csv(f, "2019-06-03")


def test_finished_day_is_not_fetched_again(tmp_path):
    (tmp_path / "2019-06-03.npz").write_bytes(b"")
    assert fetch_control.grid_day("2019-06-03", tmp_path, tmp_path, b"", 1) == "already done"
