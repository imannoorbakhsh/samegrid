# Comparison and calibration: results

The [design](comparison.md) was committed before these runs. It also says which other methods exist and when to use them.

## The bad news first

- **Cell numbers can break the test.** If the patients of one group have ten times more cells than those of the other, samegrid gives too many false alarms with 4 against 4 similar patients. With larger groups of very different patients it almost never alarms, so it would probably miss real changes too. Every patient of one group had 200 cells and every patient of the other 2000. [More runs and a workaround](uneven_cells_results.md).
- **Four patients per group are not enough.** In real cells, samegrid rarely found a change of 20% of the cells or less.
- **3 against 3 patients can never give an alarm.**

## False alarms by size

<!-- begin comparison/calibration.md -->
| Patients | Variation | Cells per patient | Runs | Alarms (95% interval) | Expected if labels can be swapped | Reading |
|---|---|---|---|---|---|---|
| 3 vs 3 | low | 500 each | 1000 | 0.0% (0.0% to 0.4%) | 0.0% | cautious |
| 3 vs 3 | low | 200 against 2000 | 1000 | 0.0% (0.0% to 0.4%) | 0.0% | cautious |
| 3 vs 3 | high | 500 each | 1000 | 0.0% (0.0% to 0.4%) | 0.0% | cautious |
| 3 vs 3 | high | 200 against 2000 | 1000 | 0.0% (0.0% to 0.4%) | 0.0% | cautious |
| 4 vs 4 | low | 500 each | 1000 | 3.2% (2.3% to 4.5%) | 3.3% | cautious |
| 4 vs 4 | low | 200 against 2000 | 1000 | 8.8% (7.2% to 10.7%) | 3.3% | too many |
| 4 vs 4 | high | 500 each | 1000 | 2.8% (1.9% to 4.0%) | 3.3% | cautious |
| 4 vs 4 | high | 200 against 2000 | 1000 | 2.0% (1.3% to 3.1%) | 3.3% | cautious |
| 8 vs 8 | low | 500 each | 1000 | 4.3% (3.2% to 5.7%) | 5.0% | fits 5% |
| 8 vs 8 | low | 200 against 2000 | 1000 | 5.0% (3.8% to 6.5%) | 5.0% | fits 5% |
| 8 vs 8 | high | 500 each | 1000 | 4.6% (3.5% to 6.1%) | 5.0% | fits 5% |
| 8 vs 8 | high | 200 against 2000 | 1000 | 0.5% (0.2% to 1.2%) | 5.0% | cautious |
| 16 vs 16 | low | 500 each | 1000 | 4.4% (3.3% to 5.9%) | 5.0% | fits 5% |
| 16 vs 16 | low | 200 against 2000 | 1000 | 4.5% (3.4% to 6.0%) | 5.0% | fits 5% |
| 16 vs 16 | high | 500 each | 1000 | 4.7% (3.6% to 6.2%) | 5.0% | fits 5% |
| 16 vs 16 | high | 200 against 2000 | 1000 | 0.7% (0.3% to 1.4%) | 5.0% | cautious |
<!-- end -->

"Low" and "high" say how much patients differ from each other. 1000 runs each, 999 shuffles per run. "Expected" follows from the number of possible splits and holds if group labels could be swapped freely. "Cautious" means that the interval lies fully below 5%.

- **Equal cell numbers:** the alarm rate is as expected for every size and both kinds of variation.
- **Cell numbers tied to the group:** the rate can be wrong in both directions. With 4 against 4 and low variation there are too many false alarms. The patients of the small group have noisier maps, and that noise looks like a difference. With high variation the test becomes very cautious for 8 and 16 patients. The few cells of one group then hardly count when groups are mixed, so the shuffled differences are large. Later runs [support that the cause is cell numbers tied to the group](uneven_cells_results.md), but not these details.

<!-- begin comparison/lowest_p.md -->
| Patients | Lowest possible p, all splits | Lowest possible p, 999 shuffles |
|---|---|---|
| 3 vs 3 | 0.1 | about 0.1 |
| 4 vs 4 | 0.029 | about 0.029 |
| 8 vs 8 | 0.00016 | 0.001 |
| 16 vs 16 | 3.3e-09 | 0.001 |
<!-- end -->

With 3 against 3 patients, p cannot get below 0.1, so samegrid can never alarm at 0.05. Random shuffles can land slightly beside the exact values.

![p-values when nothing changed](../figures/null_p.png)

A good test follows the black line. With few patients there are few possible splits, so p comes in steps. With 3 against 3 the steps are 0.1 apart. The red line for 3 against 3 also lies above the black one at the first step, so the excess with unequal cells is there too, but cannot reach 0.05.

## samegrid and CNA on the same data

<!-- begin comparison/tools.md -->
| Data | Runs | samegrid alarms | CNA alarms | CNA no result | Only samegrid | Only CNA | Sign test p | Reading |
|---|---|---|---|---|---|---|---|---|
| Simulated, no change | 1000 | 4.2% (3.1% to 5.6%) | 4.0% (3.0% to 5.4%) | 0 | 20 | 18 | 0.87 | no clear difference |
| Simulated, 15% moved | 300 | 71.7% (66.3% to 76.5%) | 58.3% (52.7% to 63.8%) | 0 | 43 | 3 | 4.6e-10 | samegrid better |
| Simulated, 30% moved | 300 | 100.0% (98.7% to 100.0%) | 99.7% (98.1% to 99.9%) | 0 | 1 | 0 | 1 | no clear difference |
| Kang control cells, 4 against 4 | 35 | 2 of 35 | 1 of 35 | 0 | | | | splits overlap, no test |
<!-- end -->

Both used 999 shuffles. The sign test looks only at the datasets where the tools disagree.

- **False alarms:** both stay near 5%, and there is no clear difference.
- **Detection:** samegrid found the 15% change more often. With 30%, both found almost all.
- **Do not read this as "samegrid is better than CNA".** The simulated data was made for samegrid, by the author of samegrid: a 2D map, where whole cell types grow or shrink. CNA saw only 2D positions, and it is made for expression data with more dimensions. Milo was not run, because CNA worked. It also answers more, as the [design](comparison.md) explains.
- **Kang control cells:** a perfect ranking gives 1 alarm in 35 for samegrid by arithmetic, and the published run with 9999 shuffles has exactly 1. With 999 shuffles there are 2, because the p-value of the second split is 0.057 in theory and landed just below 0.05. This is the noise of random shuffles, not a finding.

### Time

<!-- begin comparison/time.md -->
| Data | Cells | samegrid (s) | CNA, graph ready (s) | CNA with graph (s) |
|---|---|---|---|---|
| simulated, 16 patients | 8,000 | 0.018 | 2.73 | 2.95 |
| Kang control, 8 patients | 12,315 | 0.025 | 4.23 | 4.60 |

Median of 10 runs, one thread, 999 shuffles. Intel(R) Core(TM) Ultra 9 185H, cna 0.2.6, scanpy 1.12.6, anndata 0.13.5, numpy 2.5.5, scipy 1.18.1, pandas 3.1.2.
<!-- end -->

"Graph ready" leaves out building the graph of similar cells, which many analyses already have. CNA also works out which cells are behind the result. samegrid does not, so the times are for different amounts of work.

### Repeated once

All CNA runs were done a second time, in a new environment made from [the pinned package list](../scripts/compare_cna.txt), on the same computer. The p-values are compared as written in the files, with all their decimals.

<!-- begin comparison/cna_repeat.md -->
| Data | Runs | Same p-value | Largest difference | Alarms, published | Alarms, repeated |
|---|---|---|---|---|---|
| Simulated cells | 1600 | 1600 | 0 | 514 | 514 |
| Kang control cells | 35 | 35 | 0 | 1 | 1 |
| Spike-in | 525 | 525 | 0 | 201 | 201 |
<!-- end -->

This environment is outside `uv.lock`. Neither the tests in CI nor the security audit cover it.

## Known change in real cells

<!-- begin comparison/spike.md -->
| Share of cells moved | samegrid, all runs | Runs | samegrid, same runs as CNA | CNA | Runs | CNA no result |
|---|---|---|---|---|---|---|
| 0% | 3% | 35 | 3% | 3% | 35 | 0 |
| 5% | 6% | 700 | 4% | 3% | 70 | 0 |
| 10% | 9% | 700 | 9% | 9% | 70 | 0 |
| 15% | 10% | 700 | 10% | 11% | 70 | 0 |
| 20% | 15% | 700 | 14% | 19% | 70 | 0 |
| 30% | 73% | 700 | 74% | 47% | 70 | 0 |
| 40% | 99% | 700 | 99% | 97% | 70 | 0 |
| 50% | 100% | 700 | 100% | 100% | 70 | 0 |

Smallest tested share that samegrid detected in at least 80% of the runs: 40%.
<!-- end -->

![Detection against the share of moved cells](../figures/spike_in.png)

A share of the cells of each patient in one group was moved to the B cells of the same patient. The 35 splits reuse the same 8 patients and overlap, so these numbers have no intervals and are not independent.

With 4 against 4 patients, a run can only alarm if the changed split is the most extreme of all 35, or by luck the second. Differences between patients therefore hide small changes. Between 20% and 40% the detection rises steeply. CNA shows a similar pattern on the runs that both tools got. Only B cells were tried, and another cell type could give other numbers.

## Run it again

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python scripts/fetch_cells.py
uv run python scripts/calibration_sizes.py
uv run python scripts/spike_in.py
uv run python scripts/shuffled_t.py
```

CNA needs its own environment, outside `uv.lock`. The commands are at the top of `scripts/compare_cna.py`, and the exact packages are in `scripts/compare_cna.txt`. Then:

```bash
uv run python scripts/comparison_tables.py
uv run python scripts/update_readme.py
```

Every single p-value is in [results/comparison](../results/comparison/).
