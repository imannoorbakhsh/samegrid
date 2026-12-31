# Limits

- Very uneven cell numbers between groups can make p wrong. With 200 against 2000 cells per patient, false alarms were 8.8% where 2.9% is right (4 against 4 patients), and 0.5% where 5.0% is right (8 against 8). `compare(..., equal_weight=True)` gives every patient the same weight, which [fixed this](uneven_cells_results.md) in all 6 settings tested. Those had groups of the same size. With 6 against 18 patients and few cells in the small group, it [did not help](where.md#when-nothing-changed): 27% false alarms where 5% is right. `check_design` warns when one group has twice as many cells per patient or more.
- Small groups can only show large changes. With 3 against 3 patients, p cannot go below about 0.1. With 4 against 4, about 40% of cells had to move before samegrid found the change in at least 80% of runs.
- I have tested it on two real single-cell datasets, both of blood cells from lupus studies, and no outside expert has reviewed the method.
- All patients must be on the same map. The Kang map is the authors' t-SNE of raw counts, with no batch correction mentioned. samegrid does not handle batch effects, and correcting them can remove real differences between patients.
- Samples must be independent. Ship days are not fully independent, so their p-values can be too low.
- It does not say why two groups differ.
- It has not been reviewed for clinical data. See [data handling](data_handling.md).
