"""A plain-language check of a design before the test. It never changes a result."""
import numpy as np

from samegrid.blocks import lowest_p

ALPHA = 0.05
# The limits below come from runs in this repository. results/uneven/check.md: with 2 times
# more cells per sample in one group, the false alarm rate was already wrong in 4 of 6
# settings, and 2 is the smallest difference that was tested.
UNEVEN = 2.0
# results/comparison/calibration.md: 8 per group is the smallest tested size where false
# alarms fit 5%. results/comparison/spike.md: 4 against 4 only found large changes.
ENOUGH = 8


def _number(value):
    return f"{value:,.0f}" if value == round(value) else f"{value:,.4g}"


def _strata_without_swaps(is_b, stratum):
    """The strata whose samples are all in one group. Shuffling cannot change them."""
    if stratum is None:
        return []
    stratum = np.asarray(stratum)
    return [s for s in np.unique(stratum) if len(set(is_b[stratum == s].tolist())) == 1]


def design_warnings(blocks, is_b, stratum=None):
    """Return a list of warnings, empty if there are none. The arguments are as in compare()."""
    blocks, is_b = np.asarray(blocks), np.asarray(is_b, dtype=bool)
    points = blocks.sum(axis=(1, 2))
    out = []
    empty = int((points == 0).sum())
    if empty:
        out.append(f"{empty} samples have no points. equal_weight=True stops with an error then.")

    groups = points[~is_b], points[is_b]
    if min(len(g) for g in groups) == 0:
        return [*out, "One group has no samples, so there is nothing to compare."]
    a, b = (g.mean() for g in groups)
    if min(a, b) > 0 and max(a, b) >= UNEVEN * min(a, b):
        out.append(f"Group {'B' if b > a else 'A'} has {max(a, b) / min(a, b):.1f} times as many "
                   "points per sample as the other group. The p-value can then be wrong in both "
                   "directions. Consider equal_weight=True, and decide before you see p. (Limit: "
                   "2 times, the smallest difference with wrong rates in results/uneven/check.md)")
        if len(groups[0]) != len(groups[1]):
            out[-1] += (" Equal weights were only right for groups of the same size. With 6 "
                        "against 18 samples and few points in the small group, they still gave "
                        "far too many false alarms (results/where/extra.md)")

    low, smallest = lowest_p(is_b, stratum), min(len(g) for g in groups)
    if low > ALPHA:
        out.append(f"Too few samples: p cannot go below {low:.2g}, so it can never reach {ALPHA}. "
                   "(By counting the possible splits, as in results/comparison/lowest_p.md)")
    elif smallest < ENOUGH:
        out.append(f"Few samples: the smaller group has {smallest}. With 4 against 4, only large "
                   "changes were found. (Limit: 8, the smallest tested size where false alarms fit "
                   "5% in results/comparison/calibration.md. See also results/comparison/spike.md)")

    fixed = _strata_without_swaps(is_b, stratum)
    if fixed:
        inside = int(np.isin(np.asarray(stratum), fixed).sum())
        names = ", ".join(str(s) for s in fixed[:3]) + (", ..." if len(fixed) > 3 else "")
        out.append(f"In {len(fixed)} strata all samples are in one group, so their {inside} labels "
                   f"cannot swap: {names}. These samples count in t but not in the shuffling. (By "
                   "counting. If no label can swap, p is always 1)")
    return out


def check_design(blocks, is_b, stratum=None):
    """Describe a design in plain language, before you run compare(). Returns a text.

    The arguments are those of compare(). The text gives the samples and the points per
    sample in each group, the lowest p that shuffling can reach, and warnings. It does not
    look at where the points are, and it never changes a result. Each warning names the
    results in the repository that its limit comes from.
    """
    blocks, is_b = np.asarray(blocks), np.asarray(is_b, dtype=bool)
    if blocks.ndim != 3:
        raise ValueError("blocks must have shape (samples, y, x)")
    if is_b.shape != (len(blocks),) or (stratum is not None and np.size(stratum) != len(blocks)):
        raise ValueError("is_b and stratum must have one value per sample")
    points = blocks.sum(axis=(1, 2))
    lines = []
    for name, group in (("A", points[~is_b]), ("B", points[is_b])):
        line = f"Group {name}: {len(group)} samples"
        if len(group):
            low, middle, high = np.min(group), np.median(group), np.max(group)
            line += (f", with {_number(low)} to {_number(high)} points per sample "
                     f"(median {_number(middle)})")
        lines.append(line + ".")
    if stratum is not None:
        lines.append(f"Strata: {len(np.unique(stratum))}. Labels only swap inside a stratum.")
    lines.append(f"Lowest p that this design can reach: {lowest_p(is_b, stratum):.2g}. With n_perm "
                 "shuffles it is also at least 1 / (1 + n_perm).")
    found = design_warnings(blocks, is_b, stratum)
    lines += [f"Warning: {w}" for w in found] or ["No warnings."]
    return "\n".join(lines)
