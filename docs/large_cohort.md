# Large cohort: plan

This file was committed before any test was run and before anyone looked at where the cells lie. The results are on [another page](large_cohort_results.md). Corrections, if any, are added at the end with a date.

Looked at beforehand: the labels of the cells (patient, disease, disease state, processing cohort, library, ancestry, sex, age) and the number of cells per patient. Not looked at: any position on the map, and any result of samegrid on this data. The paper was read, so it is known that the authors found fewer CD4 T cells and more monocytes in cases.

## Data

Blood cells from 162 lupus patients and 99 healthy controls, [Perez et al. 2022](https://doi.org/10.1126/science.abf1970), GEO GSE174188. The file comes from [CELLxGENE](https://cellxgene.cziscience.com/collections/436154da-bcf1-4130-9c8b-120ff9a888f2), 1,263,676 cells and 12.2 GB, under CC BY 4.0. The map is the authors' UMAP of all cells. The paper says that technical variation was removed with ComBat before the map was made.

Only the labels and the 2D map are read. The gene counts are never loaded. The file is not in this repo and CI does not download it. Patient codes are not written to the results.

## What the labels show

| Processing cohort | Cases | Controls | Notes |
|---|---|---|---|
| 1 | 0 | 47 | controls only |
| 2 | 120 | 22 | about half of the cases have Asian ancestry but only 1 control, and the controls are younger |
| 3 | 23 | 18 | mostly patients with a flare, some also after treatment |
| 4 | 52 | 44 | all women, Asian and European ancestry half and half in both groups, median age 44 and 48, six pools with 6 to 8 controls and 8 to 10 cases each |

Some patients were measured in more than one cohort, so the rows add up to more than 261 patients.

**One sample per patient.** A sample is one patient in one cohort and one disease state. For each patient, the first one in this order is kept: managed disease or healthy, then flare, then treated flare, and inside that cohort 4, 2, 3, 1. This gives 261 patients and 1,013,201 cells. No treated sample is left. Cohort 4 has 96 patients with 375,261 cells, cohort 2 has 94 cases and 22 controls, cohort 3 has 16 and 5, and cohort 1 has 28 controls.

**Cell numbers.** Cases have 3907 cells on average and controls 3841. In cohort 4 it is 4122 and 3657, a ratio of 1.13. The smallest patient has 456 cells.

## Settings for all tests

- **Grid:** 48 x 48. The bounds are the lowest and highest position of all 1,263,676 cells pooled, rounded outwards to whole numbers. The script finds them.
- **Smoothing:** 2 grid cells, as in all cell tests before.
- **Alarm or detection:** p at or below 0.05.
- **Seeds:** 70 for test A, 71 for test B, 72 for test C.
- Nothing is changed after a result has been seen.

## Test A: cases against controls

**Main analysis:** cohort 4 only, 52 cases against 44 controls, labels shuffled inside the six processing pools, 9999 shuffles, equal weights off. This cohort is the only one where cases and controls were processed together and are alike in sex, age and ancestry. Equal weights are off because `check_design()` has no warning about cell numbers below a ratio of 2.

Every analysis is run with and without `equal_weight`:

| Analysis | Patients | Shuffled inside |
|---|---|---|
| A1, main | cohort 4, 96 | pool |
| A2 | cohort 4, 96 | ancestry |
| A3 | cohorts 2, 3 and 4, 233 | cohort |
| A4 | cohorts 2, 3 and 4, 233 | cohort and ancestry |
| A5 | all, 261 | cohort. The 28 controls of cohort 1 cannot swap |

A2 to A5 are secondary. In A3 to A5, cohort 2 mixes disease with ancestry, age and the place where the controls came from.

**What would count as a failure:** p above 0.05 in A1. samegrid would then miss a difference that the authors report for this data. If p crosses 0.05 when equal weights are switched on, the result depends on that choice, and it is reported as unclear.

## Test B: controls only

The 99 controls, one sample each, all cohorts. 1000 random splits for each size: 4, 8, 16 and 32 patients per group. `naive_p()` and `compare()` both use 999 shuffles, and labels are shuffled freely.

**Read this first:** the groups are made at random, so samegrid's false alarm rate is correct by design. It says nothing new about samegrid. It only checks the code. The finding is how often the naive test is wrong on real people. Part of what the naive test finds can be the processing cohort and not the person. So the same is done with only the 44 controls of cohort 4, for 4, 8 and 16 per group.

**What would count as a failure:** a naive alarm rate with an interval that contains 5% would mean that the mistake does not matter in this data. A rate of `compare()` with an interval that misses the exact rate (1 in 35 for 4 against 4, about 5% for the others) in more than one of the seven settings would point to a bug.

The splits reuse the same people. The intervals describe the random choice of splits and not other people.

## Test C: how many patients are needed

Random subsets of cohort 4, with 4, 8, 16 and 32 cases and as many controls. 1000 subsets for each size, 999 shuffles, labels shuffled freely, with and without `equal_weight`. Reported is how often the difference is found.

**What would count as a failure:** less than 80% with 32 against 32. The subsets overlap a lot for the larger sizes, so the rates have no meaning for other cohorts.

## Time and memory

One process and one thread on one laptop, a new process for each of 5 runs, median reported. Reading means opening the file, taking the labels and the map of all cells, and counting the cells of the 261 samples on the grid. The test is one `compare()` with 261 patients and 9999 shuffles. Peak memory is for the whole process.

## What this cannot show

A low p in test A says that the maps differ. It does not say why. All cases have lupus, but most also take medicine that healthy people do not, and that can change blood cells. In A3 to A5, processing cohort, ancestry, age and the source of the controls can also explain a difference. ComBat may have removed real differences or left some technical ones. No claim is made about the biology of lupus.
