# samegrid

Do two groups of patients differ on a single-cell map, or did you count the same patient 500 times? samegrid shuffles whole patients, not cells.

<!-- begin comparison/real_cells.md -->
| Real cells | t | t after shuffling, median (95th percentile) | samegrid | Naive test |
|---|---|---|---|---|
| Control vs stimulated, 8 patients | 0.89 | 0.29 (0.68) | p = 0.0082 | p = 0.001 |
| Control only, 35 splits of 4 vs 4 patients | | | 1 of 35 alarm | 35 of 35 alarm |
<!-- end -->

These are blood cells from 8 lupus patients ([Kang et al. 2018](https://doi.org/10.1038/nbt.4042), GEO GSE96583). An alarm is p at or below 0.05.

- **t** is half the summed absolute difference between two smoothed maps. Each map pools all cells of a group, not the average of its patients, and is scaled to sum to 1. So t is 0 for equal maps and 1 without overlap.
- **The naive test** compares the same maps but shuffles single cells, whoever they came from.

In the second row all cells are untreated, so a good test should rarely alarm. The naive test always does. The 1 alarm of samegrid is fixed by arithmetic and proves nothing. The simulations test that.

![Real cells](figures/real_cells.png)

The two conditions were loaded separately, so the first row can also show a loading effect. The [design](docs/real_cells.md) came first, except for the naive p in the first row.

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

null = nothing changed, so about 5% alarms are right. 15pct and 30pct = share of cells moved to one cell type. shift = one simulated ship lane moved by 2 or 4 grid cells.

![False alarms](figures/false_alarms.png)

## Not a new idea

samegrid applies a known rule, "the patient is the sample", to 2D density maps. [CNA](https://doi.org/10.1038/s41587-021-01066-4) and [Milo](https://doi.org/10.1038/s41587-021-01033-z) do more. Use them to find which cells change, to adjust for batches or age, or with expression data. samegrid gives one answer for one fixed 2D map and two groups.

<!-- begin comparison/short.md -->
| Same data for both | samegrid alarms | CNA alarms |
|---|---|---|
| Simulated, no change, 1000 runs | 4.2% | 4.0% |
| Simulated, 15% moved, 300 runs | 71.7% | 58.3% |
| Simulated, 30% moved, 300 runs | 100.0% | 99.7% |
| Kang control cells, 35 splits, 999 shuffles | 2 | 1 |
<!-- end -->

This is no ranking. The tools answer slightly different questions, the simulations were made for samegrid, and CNA only got 2D positions. [Design](docs/comparison.md), [all results](docs/comparison_results.md).

## The mistake

Cells from one patient are alike. Treating them as independent gives false discoveries ([Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2)).

## Quick start

You need Linux or WSL and [uv](https://docs.astral.sh/uv/). CI tests Python 3.12 to 3.15, but not Snakemake on 3.14 and 3.15 or AnnData on 3.15.

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
uv run just demo
```

To make the simulation table (add `--scale 0.02` for a quick check):

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

To rebuild and check the published results:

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

Use `stratum_key` when patients are in both groups. Choose `bounds` and `sigma` before you compare. `blocks` holds counts with shape (samples, y, x).

An app for CSV files, on your own computer:

```bash
uv run --extra app streamlit run src/samegrid/app.py
```

![The app with made-up data](figures/app.png)

The same test was used on [real ship traffic](docs/ships.md).

## Performance

`compare()` now smooths each sample once, not every shuffle. 9999 shuffles, one thread, NumPy 2.5.5, Intel Core Ultra 9 185H:

<!-- begin bench/short.md -->
| Made-up cells | Before | After | Speedup | Same p |
|---|---|---|---|---|
| 16 samples, 100 x 100 grid | 5.0 s | 0.25 s | 20x | yes |
| 56 samples, 190 x 110 grid | 9.0 s | 1.14 s | 8x | yes |

With other grids, sample numbers, shuffles and smoothing it was 5x to 25x.
<!-- end -->

Published p-values did not change. Set `OPENBLAS_NUM_THREADS=1`, because NumPy's default of one thread per CPU was slower. For more cores, add `threads=4`. [More](docs/performance.md).

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Set your project in the `--account` line. Slurm was only tested in a container, not on Roihu.

## Limits

- Only one public single-cell dataset was tested. I am not a bioinformatician.
- All patients must share one map. The Kang map is a t-SNE by its authors, made from raw counts, with no batch correction mentioned.
- Batch effects are not handled. Correcting them first can remove real differences between patients.
- A patient with more cells counts for more. With ten times more cells per patient in one group, some settings gave too many false alarms and others almost none.
- It needs enough patients. With 3 against 3, p cannot go below about 0.1. With 4 against 4, only large changes are found, such as 40% of real cells moved.
- Samples must be independent. Real ship days are not, so their p-values by day can be too low.
- It says that two groups differ, not why. It does not replace established single-cell packages.
- It has not been reviewed for clinical data. See [data handling](docs/data_handling.md).

## Use of AI

AI agents made the plan, code and text. Checks: random tests in CI, a small case with every split counted, old against new code, and all published results rebuilt. A second AI review found errors, now fixed. This does not replace an expert review.

## License

[MIT](LICENSE). To cite samegrid, use [CITATION.cff](CITATION.cff) or the DOI [10.5281/zenodo.25688329](https://doi.org/10.5281/zenodo.25688329).
