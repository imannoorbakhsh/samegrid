import gzip
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import real_cells  # noqa: E402


def test_there_are_35_different_splits():
    splits = real_cells.four_vs_four()
    assert len(splits) == 35
    halves = {frozenset([frozenset(s), frozenset(range(8)) - frozenset(s)]) for s in splits}
    assert len(halves) == 35


def test_only_singlets_are_read(tmp_path):
    f = tmp_path / "cells.tsv.gz"  # made-up cells
    rows = ["\t".join(real_cells.COLUMNS)]
    rows += [f"cell{i}\t{i}\t0\tp\tctrl\t1\tB cells\t{kind}"
             for i, kind in enumerate(["singlet", "doublet", "ambs", "singlet"])]
    f.write_bytes(gzip.compress(("\n".join(rows) + "\n").encode()))
    cells, total = real_cells.read_cells(f)
    assert total == 4 and cells["tsne1"].tolist() == ["0", "3"]
    f.write_bytes(gzip.compress(b"a\tb\n1\t2\t3\n"))
    with pytest.raises(ValueError, match="columns"):
        real_cells.read_cells(f)


def test_exactly_one_split_can_reach_the_lowest_p(monkeypatch):
    """The 1 in 35 from docs/real_cells.md is arithmetic, so noise must show it too."""
    monkeypatch.setattr(real_cells, "N_PERM", 1999)
    rng = np.random.default_rng(0)
    blocks = rng.poisson(0.5, size=(8, 12, 12)).astype(float)
    p = sorted(s["p_samegrid"] for s in real_cells.control_splits(blocks))
    assert len(p) == 35
    assert p[0] < 0.045 < p[1]
