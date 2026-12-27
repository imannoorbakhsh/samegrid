# samegrid

Do two groups of patients differ on a single-cell map, or did you count the same patient 500 times? samegrid tests this by shuffling whole patients, not cells.

<!-- begin real_cells.md -->
| Real cells | Naive test | samegrid | Lowest possible p for samegrid |
|---|---|---|---|
| Control vs stimulated, 8 patients | not run | p = 0.0082 | 0.0078 |
| Control only, 35 splits of 4 vs 4 patients | 35 of 35 alarm | 1 of 35 alarm | 0.0286 |
<!-- end -->

These are real blood cells from 8 lupus patients ([Kang et al. 2018](https://doi.org/10.1038/nbt.4042), GEO GSE96583). An alarm is p at or below 0.05. In the second row all cells are untreated, so a good test should rarely alarm. The naive test shuffles cells and alarms on every split. The 1 alarm in 35 from samegrid is fixed by arithmetic and is not evidence that it works. The simulations below test that.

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

null = nothing changed. 15pct and 30pct = share of cells moved to one cell type. The ships are simulated too, with one lane moved by 2 or 4 grid cells.

With no change, a good test alarms about 5% of the time. With a real change, more alarms are better. samegrid misses many small changes.

![False alarms](figures/false_alarms.png)

## The mistake

Cells from one patient are alike. A test that treats them as independent finds differences that are not there. [Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2) describe this problem in single-cell studies.

## Quick start

You need Linux or WSL and [uv](https://docs.astral.sh/uv/). CI tests Python 3.12 to 3.15, without Snakemake on 3.14 and 3.15 and without AnnData on 3.15.

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
uv run just demo
```

The demo uses made-up data. To make the full simulation table:

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

Add `--scale 0.02` to the first Python command for a quick check.

To rebuild the simulations and the real-cell result and compare them with the published numbers:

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

Use `stratum_key` when the same patients are in both groups. Choose `bounds` and `sigma` before you compare the groups. For other data, `blocks` is an array of counts with shape (samples, y, x).

Set `OPENBLAS_NUM_THREADS=1` first, or NumPy starts a thread for every CPU, which was slower here. To use more cores, add `threads=4`.

A small app for CSV files runs on your own computer and does not save the file.

```bash
uv run --extra app streamlit run src/samegrid/app.py
```

![The app with made-up data](figures/app.png)

The same test was used on [real ship traffic](docs/ships.md).

## Performance

`compare()` used to smooth two maps for every shuffle. Now it smooths each sample once, and a matrix multiplication gives the shuffled maps. One thread, 9999 shuffles:

<!-- begin bench/short.md -->
| Made-up cells | Before | After | Speedup | Same p |
|---|---|---|---|---|
| 16 samples, 100 x 100 grid | 5.0 s | 0.25 s | 20x | yes |
| 56 samples, 190 x 110 grid | 9.0 s | 1.14 s | 8x | yes |

With other grids, sample numbers, shuffles and smoothing it was 5x to 25x.
<!-- end -->

Every published p-value stayed the same. See the [flamegraphs, scaling and what did not help](docs/performance.md).

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Put your own project in the `--account` line first. Without that line, the current code gave the same simulation table on a single-node Slurm in a container. It has not been tried on the Roihu cluster.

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

[MIT](LICENSE). To cite samegrid, use [CITATION.cff](CITATION.cff) or the DOI [10.5281/zenodo.25688329](https://doi.org/10.5281/zenodo.25688329).
