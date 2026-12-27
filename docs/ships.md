# Real ships

New routes started in Kattegat on 1 July 2020. The table compares 3-30 June with 1-28 July in that year and two others. t is 0 for equal maps and 1 for maps that do not overlap. The p-values come from shuffling days within weekdays, or whole weeks. "Within" compares the first and second half of a month.

<!-- begin control_years.md -->
| Year | Days | Ships per day, median (range) | June vs July t | p, days | p, weeks | Within June t | Within July t |
|---|---|---|---|---|---|---|---|
| 2019 | 56 | 391 (332 to 445) | 0.026 | 0.2070 | 0.3672 | 0.033 | 0.034 |
| 2020 | 56 | 371 (315 to 430) | 0.124 | 0.0001 | 0.0289 | 0.041 | 0.046 |
| 2021 | 56 | 386 (337 to 468) | 0.033 | 0.0153 | 0.0593 | 0.047 | 0.038 |
<!-- end -->

The June to July difference is clearly larger in 2020 than in 2019 and 2021. This fits an effect of the new routes but does not prove it, because COVID also affected 2020.

![Difference per year](../figures/control_years.png)

The [design](control_years.md) was written before the 2019 and 2021 data was downloaded. See also the [2020 map](../figures/ships_month.png) and the [full table](../results/control_years_full.md). Source: AIS data from the Danish Maritime Authority. `uv run --all-groups snakemake --cores 4 ships` repeats this and downloads over 77 GB.
