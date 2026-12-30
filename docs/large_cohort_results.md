# Large cohort: results

Blood cells from 162 lupus patients and 99 healthy controls ([Perez et al. 2022](https://doi.org/10.1126/science.abf1970)). The [plan](large_cohort.md) was committed before any test. It also says why processing cohort 4 is the main comparison.

![Maps, false alarms and detection](../figures/large_cohort.png)

*From left to right: the map of the controls in cohort 4, cases minus controls in cohort 4, false alarms when controls are compared with controls from all cohorts, and how often random subsets of cohort 4 show the difference. The bars are 95% intervals for the random choice of people.*

## Cells per person

One sample per person, 1,013,201 of the 1,263,676 cells in the file:

<!-- begin large_cohort/cells.md -->
| Processing cohort | Group | Patients | Cells | Per patient, median (range) |
|---|---|---|---|---|
| 1 | control | 28 | 109,362 | 3,828 (3,232 to 5,131) |
| 2 | case | 94 | 372,742 | 3,840 (1,998 to 7,672) |
| 2 | control | 22 | 88,762 | 4,306 (1,440 to 6,986) |
| 3 | case | 16 | 45,824 | 2,781 (761 to 4,839) |
| 3 | control | 5 | 21,250 | 3,887 (2,749 to 7,651) |
| 4 | case | 52 | 214,353 | 4,118 (2,116 to 7,402) |
| 4 | control | 44 | 160,908 | 3,522 (456 to 9,955) |
| all | case | 162 | 632,919 | 3,887 (761 to 7,672) |
| all | control | 99 | 380,282 | 3,794 (456 to 9,955) |
<!-- end -->

One person can have over 20 times as many cells as another, but cases and controls have about the same number on average. The uneven numbers do not go with the group, so this data does not test the setting where [uneven cell numbers](uneven_cells_results.md) broke the p-value.

## Test A: cases against controls

<!-- begin large_cohort/test_a.md -->
| Analysis | Cases and controls | Shuffled inside | Cells per case and control | t | p | t, equal weights | p, equal weights |
|---|---|---|---|---|---|---|---|
| A1, main | 52 and 44 | pool | 4,122 and 3,657 | 0.1735 | 0.0001 | 0.1731 | 0.0001 |
| A2 | 52 and 44 | ancestry | 4,122 and 3,657 | 0.1735 | 0.0001 | 0.1731 | 0.0001 |
| A3 | 162 and 71 | cohort | 3,907 and 3,816 | 0.2402 | 0.0001 | 0.2402 | 0.0001 |
| A4 | 162 and 71 | cohort and ancestry | 3,907 and 3,816 | 0.2402 | 0.0001 | 0.2402 | 0.0001 |
| A5 | 162 and 99 | cohort | 3,907 and 3,841 | 0.2228 | 0.0001 | 0.2234 | 0.0001 |

By the rule in the plan: the main analysis found a difference, with and without equal weights.

Equal weights changed t by at most 0.0006 and changed p in 0 of 5 analyses. The lowest p with 9999 shuffles is 0.0001.
<!-- end -->

The p-value is the lowest that 9999 shuffles can give, in every analysis. So p says that the maps differ, but not which analysis shows it more clearly.

`check_design()` said about the five designs:

<!-- begin large_cohort/warnings.md -->
- A4: Warning: In 1 strata all samples are in one group, so their 3 labels cannot swap: 3.0 African American. These samples count in t but not in the shuffling. (By counting. If no label can swap, p is always 1)
- A5: Warning: In 1 strata all samples are in one group, so their 28 labels cannot swap: 1.0. These samples count in t but not in the shuffling. (By counting. If no label can swap, p is always 1)
<!-- end -->

**What else can explain it.** In A1 and A2, cases and controls were processed in the same pools and are alike in sex, age and ancestry. Treatment is not alike: most patients take medicine that healthy people do not. A3 to A5 also mix disease with processing cohort, ancestry, age and the place the controls came from. The larger t there can come from any of these. ComBat was run before the map was made and may have changed differences in both directions. The test does not say which cells differ or why, and no claim is made about the biology of lupus.

## Test B: controls against controls

<!-- begin large_cohort/test_b.md -->
| Controls from | Per group | Naive test | samegrid | Exact rate |
|---|---|---|---|---|
| all cohorts | 4 | 100.0% (99.6% to 100.0%) | 4.1% (3.0% to 5.5%) | 2.9% |
| all cohorts | 8 | 100.0% (99.6% to 100.0%) | 5.5% (4.2% to 7.1%) | 5.0% |
| all cohorts | 16 | 100.0% (99.6% to 100.0%) | 4.5% (3.4% to 6.0%) | 5.0% |
| all cohorts | 32 | 100.0% (99.6% to 100.0%) | 5.3% (4.1% to 6.9%) | 5.0% |
| cohort 4 | 4 | 100.0% (99.6% to 100.0%) | 3.3% (2.4% to 4.6%) | 2.9% |
| cohort 4 | 8 | 100.0% (99.6% to 100.0%) | 3.9% (2.9% to 5.3%) | 5.0% |
| cohort 4 | 16 | 100.0% (99.6% to 100.0%) | 5.1% (3.9% to 6.6%) | 5.0% |

samegrid's interval misses the exact rate in 1 of 7 settings. The naive rate never fits 5%.
<!-- end -->

- **The naive test was wrong every time**, in all 7000 splits. Healthy people differ from each other, and with thousands of cells per person a test that shuffles cells always sees that. More people per group did not help. It is the same within one processing cohort, so batches are not the only reason.
- **samegrid's rate is correct by design here**, because the groups were made at random. This only checks the code. With 4 against 4 people from all cohorts the interval lies just above the exact rate. The plan allowed one such miss in seven. Part of it is expected: with 999 random shuffles instead of all 35 splits, the rate is about 3.3% and not 2.9%.

## Test C: how many people are needed

<!-- begin large_cohort/test_c.md -->
| Cases against controls | Difference found | With equal weights |
|---|---|---|
| 4 vs 4 | 18.8% (16.5% to 21.3%) | 22.7% (20.2% to 25.4%) |
| 8 vs 8 | 54.7% (51.6% to 57.8%) | 64.8% (61.8% to 67.7%) |
| 16 vs 16 | 95.6% (94.1% to 96.7%) | 98.2% (97.2% to 98.9%) |
| 32 vs 32 | 100.0% (99.6% to 100.0%) | 100.0% (99.6% to 100.0%) |

By the rule in the plan, 32 against 32 is enough: the difference is found in at least 80% of the subsets.
<!-- end -->

With 4 against 4, most subsets missed a difference that is clear in the full cohort. Equal weights found it more often with 4, 8 and 16 per group. That was not the main analysis, and it is no reason to choose the setting after seeing p. The larger subsets overlap a lot: 32 of 44 controls are in each. The numbers hold for this difference and this cohort only.

## Time and memory

<!-- begin large_cohort/time.md -->
| Step | Median (range) of 5 runs |
|---|---|
| Open the file, read labels and map of 1,263,676 cells | 0.4 (0.4 to 0.5) s |
| The same, and count 1,013,201 cells on the grid | 6.3 (6.2 to 6.4) s |
| One test, 261 patients, 9999 shuffles | 0.6 (0.6 to 0.6) s |
| Peak memory while reading | 1.2 (1.2 to 1.2) GB |
| Peak memory, whole process | 1.2 (1.2 to 1.2) GB |

Intel(R) Core(TM) Ultra 9 185H, 1 thread, a file of 12.2 GB. numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, anndata 0.13.5, h5py 3.16.0.
<!-- end -->

The file had been read before, so parts of it may have come from the memory of the operating system. A first read from disk can be slower. The gene counts, which are most of the 12.2 GB, are never read. Downloading took about 20 minutes and is not included.

## Run it again

```bash
uv run --all-groups --all-extras snakemake --cores 8 large_cohort
```

This downloads 12.2 GB, runs all tests and compares every p-value with the published ones. For the time and the tables:

```bash
uv run --extra anndata python scripts/large_cohort.py time
uv run python scripts/large_cohort_tables.py
uv run python scripts/update_readme.py
```

Every single p-value is in [results/large_cohort](../results/large_cohort/).
