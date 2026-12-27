# Uneven cell numbers: design

This file was committed before the runs below. The results are on [another page](uneven_cells_results.md). Corrections, if any, are added at the end with a date.

Known beforehand: the [calibration of version 0.6.0](comparison_results.md) and the cells per patient in the Kang data, which are in the published result file.

## What the calibration did

Every patient of group A had exactly 200 cells and every patient of group B exactly 2000. A few cells that fell outside the grid were left out. There was no spread within a group, and no run had uneven numbers inside both groups. So the calibration cannot say if uneven numbers are a problem when they do not go with the group.

## Hypothesis

The likely cause is that the cell number goes with the group label. samegrid pools the cells of a group. The map of the group with few cells is then noisier, and a shuffled group that mixes both kinds of patients is ruled by the patients with many cells. The real split is therefore not like the shuffled ones, even when nothing changed. This is a hypothesis.

## The rates to expect

An alarm is p at or below 0.05. When all labels could be swapped freely, the real split has the same chance of every rank among the different splits. A split and its mirror give the same t and count as one.

| Patients | Different splits | Exact rate of p at or below 0.05 | With 999 random shuffles |
|---|---|---|---|
| 4 vs 4 | 35 | 1 in 35, 2.86% | 3.3% |
| 8 vs 8 | 6,435 | 321 in 6,435, 4.99% | 5.0% |
| 16 vs 16 | 300,540,195 | 5.00% | 5.0% |

Everything below is judged against the exact rate and not against 5%. The last column is only for information. Random shuffles can move the second split of 4 against 4 below 0.05.

## Settings

As in the calibration: made-up cells of four types, 48 x 48 grid, smoothing of 2 grid cells, 999 shuffles, 1000 runs per combination, 95% Wilson intervals. Groups of 4, 8 and 16 patients, with low and high variation between patients. New seeds: 63 for the check, 64 for detection, 65 for downsampling.

## Check of the hypothesis

Nothing differs between the groups. Cells per patient:

- **Tied to the group:** 200 in group A, and 200, 400, 1000 or 2000 in group B.
- **Half and half:** in both groups, half of the patients have 200 and half have 2000.
- **Random:** half of all patients have 200 and half have 2000, given out at random over both groups. Here the labels can be swapped freely, so the rate must be right.

**How it will be read.** The hypothesis is supported if all of this holds, and otherwise it is not:

1. With 200 against 200 and with random numbers, the intervals contain the expected rate. Of these 12 intervals, one may miss by chance.
2. In the two kinds of settings that failed before (4 against 4 with low variation, 8 and 16 with high variation), the rate with 200 against 2000 differs from the rate with 200 against 200, by a two-sided Fisher test with p at or below 0.05.
3. In those three settings, the rate moves in the same direction at every step from 200 to 2000, or stays the same.

The half and half case is reported without a prediction.

## Two workarounds, applied before compare()

- **(a) Equal totals.** Every patient's map is divided by its number of cells. This gives every patient the same weight. It cannot remove the extra noise of a map made from few cells, so false alarms may remain. That would be a limit of the workaround and not an error.
- **(b) Downsampling.** Cells are drawn without replacement until every patient has as many as the patient with the fewest. This makes weight and noise equal, but throws cells away. If any patient has fewer than 100 cells, the result for that dataset is "not applicable". No patient is ever dropped.

**False alarms.** The same 6 combinations with 200 against 2000 cells as in the calibration, with the same made-up data. Without a workaround this must give the published p-values again.

**Detection.** 15% of the cells of one group move to one cell type. The changed group is the one with 2000 cells or the one with 200, in separate runs. For comparison, the same change with 500 cells for every patient.

**How it will be read.** A workaround is recommended only if all 6 false alarm intervals contain the exact rate of their group size. If both pass, the one with more detections over all settings is recommended. If neither passes, that is reported, and no third one is tried. Either way it stays documentation. No option is added to the code.

## Kang cells

Cells per patient and condition are reported with the ratio of the largest to the smallest. Both workarounds are also applied to the published tests, control against stimulated and the 35 control splits, with their published settings of 9999 shuffles and seed 7. This is for information only. The published results stay as they are.
