import json
import sys

import pytest

from samegrid import calibrate, summarise


def run(monkeypatch, out, *extra):
    monkeypatch.setattr(sys, "argv", ["calibrate", "--scale", "0.02", "--out", str(out), *extra])
    calibrate.main()


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    root = tmp_path_factory.mktemp("runs")
    with pytest.MonkeyPatch.context() as mp:
        run(mp, root / "whole", "--workers", "2")
        for i in range(3):
            run(mp, root / "split", "--shard", str(i), "--n-shards", "3")
    return root


def test_three_shards_equal_one_run(runs, capsys):
    whole = [json.loads(f.read_text()) for f in (runs / "whole").glob("*.json")]
    parts = [json.loads(f.read_text()) for f in sorted((runs / "split").glob("*.json"))]
    assert len(whole) == 1 and len(parts) == 3
    merged = [None] * len(whole[0])
    for i, part in enumerate(parts):
        merged[i::3] = part
    assert merged == whole[0]

    summarise.main(runs / "whole")
    table = capsys.readouterr().out
    summarise.main(runs / "split")
    assert capsys.readouterr().out == table
    assert table.count("\n") == 2 + len(calibrate.SCENARIOS)


def test_missing_shard_is_an_error(runs, tmp_path):
    for f in sorted((runs / "split").glob("*.json"))[:2]:
        (tmp_path / f.name).write_text(f.read_text())
    with pytest.raises(SystemExit, match="shards"):
        summarise.main(tmp_path)


def test_mixed_runs_are_an_error(runs, tmp_path):
    for folder in ("whole", "split"):
        for f in (runs / folder).glob("*.json"):
            (tmp_path / f.name).write_text(f.read_text())
    with pytest.raises(SystemExit, match="shards"):
        summarise.main(tmp_path)


def test_wilson_matches_a_known_value():
    # Newcombe (1998), 81 of 263: 0.2553 to 0.3662
    lo, hi = summarise.wilson(81, 263)
    assert (round(lo, 4), round(hi, 4)) == (0.2553, 0.3662)
