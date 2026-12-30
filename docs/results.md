# All results

## Real cells

![Real cells](../figures/real_cells.png)

<!-- begin comparison/real_cells.md -->
| Real cells | t | t after shuffling, median (95th percentile) | samegrid | Naive test |
|---|---|---|---|---|
| Control vs stimulated, 8 patients | 0.89 | 0.29 (0.68) | p = 0.0082 | p = 0.001 |
| Control only, 35 splits of 4 vs 4 patients | | | 1 of 35 alarm | 35 of 35 alarm |
<!-- end -->

The data come from 8 lupus patients ([Kang et al. 2018](https://doi.org/10.1038/nbt.4042), GEO GSE96583). An alarm means p is 0.05 or lower.

The control and stimulated cells were loaded separately, so p = 0.0082 may not come from the treatment alone. Cell numbers also [vary between patients](uneven_cells_results.md), but giving patients equal weight did not change p. With 8 patients, 1 alarm in 35 is fixed by arithmetic, so the simulations below are the better check. I fixed the [plan](real_cells.md) before running the tests, except for the first naive p-value.

## A larger cohort

I also ran it on blood cells from 162 lupus patients and 99 healthy controls ([Perez et al. 2022](https://doi.org/10.1126/science.abf1970)), after writing down a [plan](large_cohort.md). When healthy people were compared with healthy people in 7000 random splits, the naive test found a difference every time. In the part of the data where patients and controls were processed together, samegrid found a difference between them (52 against 44 people, p = 0.0001, the lowest possible with 9999 shuffles). Random subsets showed it 96% of the time with 16 against 16 people, but only 19% of the time with 4 against 4. Treatment could explain the difference as well as the disease, so the [results](large_cohort_results.md) say nothing about lupus itself.

![Large cohort](../figures/large_cohort.png)

<!-- begin large_cohort/sentence.md -->
1,263,676 cells from 261 people: 6 s to read and count, 0.6 s to test (9999 shuffles), 1.2 GB peak memory, on one laptop (Intel Core Ultra 9 185H, one thread).
<!-- end -->

## Simulations

<!-- begin table.md -->
| Scenario | Repeats | Naive test | samegrid (95% interval) |
|---|---|---|---|
| cells_15pct | 300 | 100.0% | 69.0% (63.6% to 74.0%) |
| cells_30pct | 300 | 100.0% | 99.7% (98.1% to 99.9%) |
| cells_null | 1000 | 99.8% | 4.1% (3.0% to 5.5%) |
| ships_null | 1000 | 99.8% | 4.6% (3.5% to 6.1%) |
| ships_shift2 | 300 | 100.0% | 48.0% (42.4% to 53.6%) |
| ships_shift4 | 300 | 100.0% | 99.7% (98.1% to 99.9%) |
<!-- end -->

Nothing changes in the `null` rows, so about 5% alarms is right. In `15pct` and `30pct`, that share of cells moves to one cell type. In `shift2` and `shift4`, a simulated ship lane moves by 2 or 4 grid cells.

![False alarms](../figures/false_alarms.png)

To run only the simulations (add `--scale 0.02` to the first `uv run` command for a quick check):

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

## Related work

Using the patient as the sample is a known rule, and samegrid applies it to 2D density maps. [CNA](https://doi.org/10.1038/s41587-021-01066-4) and [Milo](https://doi.org/10.1038/s41587-021-01033-z) do more. Use them to find which cells change, adjust for batches or age, or work with expression data.

<!-- begin comparison/short.md -->
| Same data for both | samegrid alarms | CNA alarms |
|---|---|---|
| Simulated, no change, 1000 runs | 4.2% | 4.0% |
| Simulated, 15% moved, 300 runs | 71.7% | 58.3% |
| Simulated, 30% moved, 300 runs | 100.0% | 99.7% |
| Kang control cells, 35 splits, 999 shuffles | 2 | 1 |
<!-- end -->

The results were close, except that samegrid found the 15% change more often. The simulation was made for samegrid and CNA only saw 2D positions, so this is not a ranking. I did not run Milo. See the [plan](comparison.md) and [all results](comparison_results.md).

## Performance

The first version smoothed the maps again for every shuffle. Profiling showed that this was the slow part, so each patient's map is now smoothed once and the shuffles are done with a matrix multiplication. These times are for 9999 shuffles on one thread (Intel Core Ultra 9 185H, NumPy 2.5.5):

<!-- begin bench/short.md -->
| Made-up cells | Before | After | Speedup | Same p |
|---|---|---|---|---|
| 16 samples, 100 x 100 grid | 5.0 s | 0.25 s | 20x | yes |
| 56 samples, 190 x 110 grid | 9.0 s | 1.14 s | 8x | yes |

With other grids, sample numbers, shuffles and smoothing it was 5x to 25x.
<!-- end -->

Set `OPENBLAS_NUM_THREADS=1`, because the default was slower. Add `threads=4` to use more cores. The [performance notes](performance.md) have the flamegraphs and what did not help.
