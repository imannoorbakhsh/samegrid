# samegrid

Do two groups of patients differ on a single-cell map, or did you count one patient 500 times? samegrid shuffles whole patients, not cells.

<!-- begin comparison/real_cells.md -->
| Real cells | t | t after shuffling, median (95th percentile) | samegrid | Naive test |
|---|---|---|---|---|
| Control vs stimulated, 8 patients | 0.89 | 0.29 (0.68) | p = 0.0082 | p = 0.001 |
| Control only, 35 splits of 4 vs 4 patients | | | 1 of 35 alarm | 35 of 35 alarm |
<!-- end -->

Blood cells from 8 lupus patients ([Kang et al. 2018](https://doi.org/10.1038/nbt.4042), GEO GSE96583). An alarm is p at or below 0.05.

**Read p = 0.0082 with care.** Patients have 461 to 2738 cells per condition, and [uneven cell numbers](docs/uneven_cells_results.md) can make p wrong. Here both conditions have about the same total, and equal weight per patient did not change p. The conditions were loaded separately, so this can be a loading effect.

- **t** is half the summed absolute difference between two smoothed maps. Each map pools all cells of a group, not the average of its patients, and sums to 1. 0 means equal maps, 1 means no overlap.
- **The naive test** compares the same maps but shuffles single cells.

In the second row all cells are untreated, so a good test should rarely alarm. The naive test always does. The 1 alarm of samegrid is fixed by arithmetic and proves nothing.

![Real cells](figures/real_cells.png)

The [design](docs/real_cells.md) came first, except for the first naive p.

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

null = no change, so about 5% alarms are right. 15pct and 30pct = share of cells moved to one type. shift = a simulated ship lane moved by 2 or 4 grid cells.

![False alarms](figures/false_alarms.png)

## Not a new idea

samegrid applies the known rule "the patient is the sample" to 2D density maps. [CNA](https://doi.org/10.1038/s41587-021-01066-4) and [Milo](https://doi.org/10.1038/s41587-021-01033-z) do more. Use them to find which cells change, to adjust for batches or age, or with expression data. samegrid gives one answer for two groups on one 2D map.

<!-- begin comparison/short.md -->
| Same data for both | samegrid alarms | CNA alarms |
|---|---|---|
| Simulated, no change, 1000 runs | 4.2% | 4.0% |
| Simulated, 15% moved, 300 runs | 71.7% | 58.3% |
| Simulated, 30% moved, 300 runs | 100.0% | 99.7% |
| Kang control cells, 35 splits, 999 shuffles | 2 | 1 |
<!-- end -->

On this data the two were similar. This is no ranking: the simulation was made for samegrid, and CNA saw only 2D positions. Milo was not run. [Design](docs/comparison.md), [all results](docs/comparison_results.md).

## The mistake

Cells from one patient are alike. Treating them as independent gives false discoveries ([Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2)).

## Quick start

You need Linux or WSL and [uv](https://docs.astral.sh/uv/). CI tests Python 3.12 to 3.15 (Snakemake up to 3.13, AnnData up to 3.14).

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
uv run just demo
```

To make the simulation table (`--scale 0.02` for a quick check):

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

To rebuild and check the results:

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

Use `stratum_key` when patients are in both groups. Choose `bounds` and `sigma` first. `blocks` has shape (samples, y, x).

A local app for CSV files:

```bash
uv run --extra app streamlit run src/samegrid/app.py
```

![The app with made-up data](figures/app.png)

It was also used on [ship traffic](docs/ships.md).

## Performance

`compare()` now smooths samples, not shuffles. 9999 shuffles, one thread, NumPy 2.5.5, Intel Core Ultra 9 185H:

<!-- begin bench/short.md -->
| Made-up cells | Before | After | Speedup | Same p |
|---|---|---|---|---|
| 16 samples, 100 x 100 grid | 5.0 s | 0.25 s | 20x | yes |
| 56 samples, 190 x 110 grid | 9.0 s | 1.14 s | 8x | yes |

With other grids, sample numbers, shuffles and smoothing it was 5x to 25x.
<!-- end -->

Published p-values did not change. Set `OPENBLAS_NUM_THREADS=1`, because the default was slower. For more cores, add `threads=4`. [More](docs/performance.md).

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Set your project in `--account`. Slurm was only tested in a container, not on Roihu.

## Limits

- Only one single-cell dataset was tested. I am not a bioinformatician.
- All patients must share one map. The Kang map is its authors' t-SNE of raw counts, no batch correction mentioned. Batch effects are not handled, and correcting them can remove real differences between patients.
- Uneven cell numbers can break p. With 200 cells per patient in one group and 2000 in the other, false alarms reached 8.8% where 2.9% is right (4 against 4), and fell to 0.5% where 5.0% is right (8 against 8). Dividing each patient's map by its cell number before `compare()` [gave the right rate](docs/uneven_cells_results.md) in all 6 settings tested.
- With 3 against 3 patients, p cannot go below about 0.1. With 4 against 4, only large changes are found, such as 40% of cells moved.
- Samples must be independent. Real ship days are not, so p by day can be too low.
- It does not say why groups differ. It does not replace established packages.
- Not reviewed for clinical data. See [data handling](docs/data_handling.md).

## Use of AI

AI agents made the plan, code and text. Checks: random tests in CI, every split counted for a small case, old against new code, results rebuilt. A second AI review found errors, now fixed. No expert review.

## License

[MIT](LICENSE). To cite samegrid, use [CITATION.cff](CITATION.cff) or the DOI [10.5281/zenodo.25688329](https://doi.org/10.5281/zenodo.25688329).
