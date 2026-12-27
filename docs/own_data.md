# Your own data

{{ readme: Your own data }}

## Cells per patient

Count the cells of each patient before you test. If one group has clearly more cells per patient, the p-value can be wrong. See [uneven cell numbers](uneven_cells_results.md) for one line of code that helped in the tests.

## Columns of the CSV file

| Column | Meaning |
|---|---|
| x, y | Position of the point |
| sample | The patient or day the point came from |
| group | One of two groups |
| stratum | Optional. Labels are only swapped inside a stratum. Use the patient here if the same patients are in both groups |

A made-up file is in `examples/example.csv`.
