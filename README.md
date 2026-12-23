# samegrid

Are two density maps really different, or did you count the same patient 500 times?

<!-- begin real_cells.md -->
| Real cells | Naive test | samegrid | Lowest possible p for samegrid |
|---|---|---|---|
| Control vs stimulated, 8 patients | not run | p = 0.0082 | 0.0078 |
| Control only, 35 splits of 4 vs 4 patients | 35 of 35 alarm | 1 of 35 alarm | 0.0286 |
<!-- end -->

These are real blood cells from 8 lupus patients ([Kang et al. 2018](https://doi.org/10.1038/nbt.4042), GEO GSE96583). An alarm is p at or below 0.05. In the second row all cells are untreated, so a good test should rarely alarm. The naive test shuffles cells and alarms on every split. samegrid shuffles patients. Its 1 alarm in 35 is fixed by arithmetic and is not evidence that it works. The simulations below test that.

![Real cells](figures/real_cells.png)

The two conditions were loaded separately, so the first row cannot tell the stimulus from a loading effect. The design was [written down](docs/real_cells.md) before the tests were run.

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

null = nothing changed. 15pct and 30pct = share of cells moved to one cell type. shift2 and shift4 = one lane moved by 2 or 4 grid cells.

With no change, a good test should alarm about 5% of the time. With a real change, more alarms are better. samegrid misses many of the small changes.

![False alarms](figures/false_alarms.png)

## The mistake

Cells from one patient are alike, and so are positions from one ship. A test that treats them as independent finds differences that are not there. samegrid shuffles whole patients or whole days. [Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2) describe the same problem in single-cell studies.

## Quick start

You need Linux or WSL and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
uv run just demo
```

The demo uses made-up data and takes under a minute. To make the full simulation table:

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

Add `--scale 0.02` to the first Python command for a quick check.

To rebuild the simulations and the real-cell result and check them against the published numbers:

```bash
uv run --group workflow snakemake --cores 4
```

## Your own data

With an AnnData file (`uv sync --extra anndata`):

```python
import anndata
from samegrid.core import compare
from samegrid.single_cell import from_anndata

adata = anndata.read_h5ad("cells.h5ad")
blocks, is_b, stratum = from_anndata(
    adata, "patient", "condition", bounds=(-10, 20, -10, 20), stratum_key="patient")
print(compare(blocks, is_b, sigma=2.0, stratum=stratum)["p"])
```

Replace the file and column names with your own. Use `stratum_key` when the same patients are in both groups. Choose `bounds` and `sigma` before you compare the groups. For other data, `blocks` is an array of counts with shape (samples, y, x).

There is also a small app for CSV files. It runs on your own computer and does not save the file.

```bash
uv run --extra app streamlit run src/samegrid/app.py
```

![The app with made-up data](figures/app.png)

## Real ships

New routes started in Kattegat on 1 July 2020. The table compares 3-30 June with 1-28 July in that year and two years without such a change. t is 0 for equal maps and 1 for maps that do not overlap. The p-values come from shuffling days within weekdays, or whole weeks. "Within" compares the first and second half of a month.

<!-- begin control_years.md -->
| Year | Days | Ships per day, median (range) | June vs July t | p, days | p, weeks | Within June t | Within July t |
|---|---|---|---|---|---|---|---|
| 2019 | 56 | 391 (332 to 445) | 0.026 | 0.2070 | 0.3672 | 0.033 | 0.034 |
| 2020 | 56 | 371 (315 to 430) | 0.124 | 0.0001 | 0.0289 | 0.041 | 0.046 |
| 2021 | 56 | 386 (337 to 468) | 0.033 | 0.0153 | 0.0593 | 0.047 | 0.038 |
<!-- end -->

The June to July difference is clearly larger in 2020 than in 2019 and 2021. This fits an effect of the new routes but does not prove it, because COVID also affected 2020.

![Difference per year](figures/control_years.png)

The [design](docs/control_years.md) was written before the 2019 and 2021 data was downloaded. See also the [2020 map](figures/ships_month.png) and the [full table](results/control_years_full.md). Source: AIS data from the Danish Maritime Authority. `uv run --all-groups snakemake --cores 4 ships` repeats this and downloads over 77 GB.

## Speed

<!-- begin speedup.md -->
| Workers | Median time (s) | Speedup |
|---|---|---|
| 1 | 95.5 | 1.00x |
| 2 | 50.3 | 1.90x |
| 4 | 27.3 | 3.49x |
| 8 | 15.2 | 6.30x |

Intel(R) Core(TM) Ultra 9 185H, 3 runs each at `--scale 0.2`.
<!-- end -->

This is the time for a fifth of the simulations. The naive test takes [most of it](results/profile.txt).

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Put your own project in the `--account` line first. Without that line, version 0.4.0 gave the same simulation table on a single-node Slurm in a container. It has not been tried on the Roihu cluster.

## Limits

- Only one public single-cell dataset was tested. I am not a bioinformatician.
- All patients must share one embedding. Batch effects between patients are not handled.
- Points are pooled within a group, so a patient with more cells counts for more.
- Samples must be independent. Real ship days are not, so their p-values by day can be too low.
- It says that two groups differ. It does not say why.
- It needs enough samples. With 3 against 3, p cannot go below about 0.1.
- It does not replace established single-cell packages.
- It has not been reviewed for clinical data. See [data handling](docs/data_handling.md).

## Use of AI

The plan and the code were made with AI.

## License

[MIT](LICENSE). To cite samegrid, use [CITATION.cff](CITATION.cff).
