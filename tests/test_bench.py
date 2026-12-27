"""The helper that prepares profiles for the flamegraphs. Nothing here measures time."""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "bench"))
import tables  # noqa: E402
from clean_stacks import clean, shares  # noqa: E402

RAW = """\
<module> (loop.py:1);make_call (workload.py:26) 7
main (loop.py:1);compare_reference (b/reference.py:10);wrong (python3.12);0x12 (a.so);f (b.so) 3
main (loop.py:1);compare_reference (b/reference.py:10);density (samegrid/core.py:7);f (b.so) 2
"""


def test_only_compare_is_kept_and_unknown_frames_are_dropped():
    assert clean(RAW) == ("compare_reference (reference.py:10);density (core.py:7);f (b.so) 2\n"
                          "compare_reference (reference.py:10);f (b.so) 3\n")
    assert shares(clean(RAW)) == (["100.0%  f (b.so)"], 5)


def test_old_and_new_line_up_for_the_difference():
    new = RAW.replace("compare_reference (b/reference.py:10)", "compare (samegrid/core.py:29)")
    assert clean(RAW, align=True) == clean(new, align=True)
    assert "compare (core.py);density (core.py);f (b.so) 2" in clean(new, align=True)


def test_a_trial_run_does_not_replace_the_published_plot(tmp_path, monkeypatch):
    published = Path(__file__).parents[1] / "results" / "bench"
    for name in ("bench.csv", "machine.json"):
        shutil.copy(published / name, tmp_path)
    drawn = []
    monkeypatch.setattr(tables, "plot", lambda groups, out: drawn.append(out))
    tables.write(tmp_path)
    assert drawn == [tmp_path / "scaling.png"]
    # the tables in results/ are what the script makes from the published measurements
    for new in tmp_path.glob("*.md"):
        assert new.read_text() == (published / new.name).read_text()
