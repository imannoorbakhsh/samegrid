import json
import runpy
from pathlib import Path

import pytest

HERE = Path(__file__).parent


def test_small_run_matches_saved_numbers():
    script = HERE.parent / "scripts" / "make_expected.py"
    got = runpy.run_path(str(script))["small_run"]()
    want = json.loads((HERE / "expected.json").read_text())
    assert got.keys() == want.keys()
    for name in want:
        for key in ("t", "p", "naive_p", "points"):
            assert got[name][key] == pytest.approx(want[name][key], abs=1e-9)
        for a, b in zip(got[name]["diff_every_8th"], want[name]["diff_every_8th"], strict=True):
            assert a == pytest.approx(b, abs=1e-9)
