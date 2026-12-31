"""Read a table of points and compare its two groups. Used by the app, no web code here."""
import csv
import io

import numpy as np

from samegrid.blocks import lowest_p, points_to_blocks
from samegrid.core import compare, density
from samegrid.design import check_design
from samegrid.where import where

NEEDED = ("x", "y", "sample", "group")
SIGMA, SHAPE, N_PERM, SEED, ALPHA = 2.0, (48, 48), 9999, 7, 0.05


def read_csv(data):
    """Read a CSV given as bytes. Returns {column name: list of values}.

    It must have the columns in NEEDED and may have a stratum. Files with semicolons and
    decimal commas also work. Anything else is a ValueError with a text for the user.
    """
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("The file is not a text file in UTF-8.") from None
    first = text.split("\n", 1)[0]
    semicolon = ";" in first and "," not in first
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=";" if semicolon else ",") if any(r)]
    if len(rows) < 2:
        raise ValueError("The file has no rows.")
    header = [h.strip().lower() for h in rows[0]]
    missing = [c for c in NEEDED if c not in header]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}. "
                         f"The file has: {', '.join(header)}.")
    for number, row in enumerate(rows[1:], 2):
        if len(row) != len(header):
            raise ValueError(f"Row {number} has {len(row)} values, "
                             f"but there are {len(header)} columns.")
    columns: dict[str, list] = {}
    for name in (*NEEDED, "stratum"):
        if name not in header:
            continue
        texts = [r[header.index(name)].strip() for r in rows[1:]]
        if name in ("x", "y"):
            try:
                columns[name] = [float(v.replace(",", ".") if semicolon else v) for v in texts]
            except ValueError as err:
                raise ValueError(f"Column {name} must hold numbers only: {err}.") from None
        else:
            columns[name] = [v or None for v in texts]
    return columns


def pooled_bounds(x, y):
    """Return (x_min, x_max, y_min, y_max) with a small margin, from the positions x and y.

    It uses all points together, so the groups play no part in the choice of the grid.
    """
    out = []
    for v in (np.asarray(x), np.asarray(y)):
        if not np.isfinite(v).all():
            raise ValueError("x and y must be numbers, without missing values")
        margin = 0.05 * (v.max() - v.min()) or 1.0
        out += [float(v.min() - margin), float(v.max() + margin)]
    return tuple(out)


def sentence(p, low):
    """Return the result in words, from p and the lowest p that these samples can reach."""
    if low > ALPHA:
        return "There are too few samples to tell if the two maps differ."
    if p <= ALPHA:
        return ("The two maps differ more than chance shuffling of the samples would explain, "
                "but this does not say why.")
    return "No clear difference was found, which does not prove that the maps are the same."


def warning(low, n_a, n_b):
    """Return a warning about too few samples, or None.

    low is the lowest possible p. n_a and n_b are the numbers of samples in the groups.
    """
    if low > ALPHA:
        return (f"Too few samples: {n_a} against {n_b}. Even the largest possible difference "
                f"cannot give a p below {low:.2f}.")
    if min(n_a, n_b) < 6:
        return f"Few samples: {n_a} against {n_b}. Only large differences can be found."
    return None


def analyse(columns, n_perm=N_PERM, equal_weight=False):
    """Compare the two groups of a table from read_csv(). Returns a dict for the page.

    The grid, smoothing and seed are fixed, so nobody can try settings until p is low.
    equal_weight is as in compare(), and also holds for the two maps. "marked" is true for
    the grid cells where the groups differ, from where().
    """
    x, y = columns["x"], columns["y"]
    bounds = pooled_bounds(x, y)
    blocks, is_b, stratum = points_to_blocks(
        x, y, columns["sample"], columns["group"], bounds, SHAPE, stratum=columns.get("stratum"))
    r = compare(blocks, is_b, SIGMA, stratum=stratum, n_perm=n_perm, seed=SEED,
                equal_weight=equal_weight)
    design = check_design(blocks, is_b, stratum)
    p_map = where(blocks, is_b, SIGMA, stratum=stratum, n_perm=n_perm, seed=SEED)["p"]
    if equal_weight:
        blocks = blocks / blocks.sum(axis=(1, 2), keepdims=True)
    low = lowest_p(is_b, stratum, n_perm)
    n_a, n_b = int((~is_b).sum()), int(is_b.sum())
    names = sorted({str(g) for g in columns["group"]})
    return {"groups": names, "samples": (n_a, n_b), "points": len(x), "bounds": bounds,
            "map_a": density(blocks[~is_b].sum(axis=0), SIGMA),
            "map_b": density(blocks[is_b].sum(axis=0), SIGMA),
            "diff": r["diff"], "t": r["t"], "p": r["p"], "lowest_p": low,
            "sentence": sentence(r["p"], low), "warning": warning(low, n_a, n_b),
            "design": design, "marked": p_map <= ALPHA}
