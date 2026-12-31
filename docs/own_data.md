# Usage

{{ readme: Usage }}

![The app with simulated data](../figures/app.png)

The browser version uses slightly other versions of NumPy, SciPy and matplotlib. For two test files it gave exactly the same p-values. Loading took 23 to 31 seconds on one laptop.

## Cells per patient

If one group has clearly more cells per patient, the p-value can be wrong. [In the tests](uneven_cells_results.md), giving every patient the same weight fixed that: `compare(..., equal_weight=True)`. In the app it is a checkbox. Decide before you look at the result.

## Check the design first

`check_design(blocks, is_b, stratum)` returns a short text. It does not look at where the points are and never changes a result. It warns in these cases:

| Warning | Limit | Where the limit comes from |
|---|---|---|
| Uneven cell numbers | one group has at least 2 times as many points per sample | [smallest difference with wrong rates](uneven_cells_results.md) |
| Too few samples | p cannot reach 0.05 | counting the possible splits |
| Few samples | fewer than 8 in a group | [smallest tested size where false alarms fit 5%](comparison_results.md) |
| Strata without swaps | all samples of a stratum are in one group | counting |
| Empty samples | any | `equal_weight=True` cannot use them |

The app shows the same text.

In the app, areas where the groups differ are outlined on the difference map. This is [where()](where.md).

## Checks when reading AnnData

`from_anndata()` stops if a position is NaN or infinite, or if a sample, group or stratum label is missing. If a sample is in both groups and `stratum_key` is not set, it gives a warning and treats the two halves as separate samples. They are not independent, so you nearly always want to set `stratum_key`.

## Columns of the CSV file

| Column | Meaning |
|---|---|
| x, y | Position of the point |
| sample | The patient or day the point came from |
| group | One of two groups |
| stratum | Optional. Labels are only swapped inside a stratum. Use the patient here if the same patients are in both groups |

A made-up file is in `examples/example.csv`.
