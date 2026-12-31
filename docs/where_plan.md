# Where do the groups differ: plan

This file was committed before the runs below. The results are on [another page](where.md). Corrections, if any, are added at the end with a date.

Known beforehand: the method was tried in a small prototype, and its unit tests pass. The difference map of the lupus cohort has been published here already. Not looked at: how often `where()` is right in any setting below.

## Method

`compare()` says if two maps differ. `where()` says in which grid cells. It is the single-step max-T method of Westfall and Young (*Resampling-Based Multiple Testing*, Wiley, 1993). [Nichols and Holmes](https://doi.org/10.1002/hbm.1058) use the same idea for brain maps. It is not new.

1. Smooth each patient's map and scale it to sum to 1. So every patient counts the same.
2. The difference is the mean map of group B minus the mean map of group A.
3. Shuffle the patients as `compare()` does. Keep only the largest difference of each shuffle, anywhere on the map.
4. The p-value of a grid cell is the share of shuffles whose largest value is at least as large as the difference in that grid cell. The real labels count as one shuffle.

A map has 2304 grid cells. Testing each one alone at 0.05 would mark some on almost every map. Here every grid cell has to beat the largest chance difference of the whole map.

## Settings for all runs

Made-up cells of four types on a 48 x 48 grid, as in the [calibration](comparison.md). Smoothing of 2 grid cells, 999 shuffles, 1000 runs per setting, 95% Wilson intervals. Low and high variation between patients, as in the calibration. A grid cell is **marked** if its p is at or below 0.05. Seeds: 80 for part 1, 81 for part 2, 82 for part 3. `compare()` runs on the same data with its default settings, to see how often the two disagree.

## Part 1: nothing changed

| Patients | Cells per patient |
|---|---|
| 4 vs 4, 8 vs 8, 16 vs 16 | 500 each |
| 6 vs 18 | 500 each |
| 4 vs 4, 8 vs 8, 16 vs 16 | 200 in group A, 2000 in group B |
| 6 vs 18 | 200 in the group of 6, 2000 in the group of 18 |

**Reported:** the share of runs with any marked grid cell. That is a false alarm.

**How it will be read.** The right rate is 1 in 35 (2.9%) for 4 against 4 and about 5% for the others. An interval fully above 5% means too many false alarms, and that setting is reported as failed. An interval fully below the right rate means that the method is cautious there.

**Expected.** With equal group sizes, giving patients equal weight should be enough even for 200 against 2000 cells. The last row is the hardest: few patients with few cells have the noisiest maps, and then shuffling is not fair. It may fail.

## Part 2: cells move from one type to another

In group B, a share of the cells of type 2 become type 1. Types 3 and 4 keep their share exactly. The four types sit around four centres, about 20 grid cells apart. The area of a type is every grid cell within 6 grid cells of its centre.

- **Share of type 2 that moves:** 40% and 60%, which is about 10% and 15% of all cells.
- **Patients:** 4 vs 4, 8 vs 8, 16 vs 16 and 6 vs 18 (group B is the 18), 500 cells each. The same for 200 cells in group A and 2000 in group B with 8 vs 8.

**Reported:** how often the growing area (type 1) and the shrinking area (type 2) have a marked grid cell with the right sign, how often both have one, and how often an unchanged area (type 3 or 4) has any marked grid cell.

**How it will be read.** Marking an unchanged area is a false alarm. An interval fully above 5% means that the outlines cannot be trusted in that setting. For the changed areas there is no pass mark. Low numbers are published as they are.

## Part 3: the lupus cohort, exploratory

The main comparison of the [large cohort](large_cohort.md): 52 cases and 44 controls of processing cohort 4, labels shuffled inside the six pools, 9999 shuffles, the same grid and smoothing.

This part is **exploratory**. The difference map was already seen, so the outlines cannot count as a prediction. Reported are the number of marked grid cells, the share of the map with cells that they cover, and a figure. No claim is made about the biology of lupus.
