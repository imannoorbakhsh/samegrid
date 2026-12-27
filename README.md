# samegrid

[![ci](https://github.com/imannoorbakhsh/samegrid/actions/workflows/ci.yml/badge.svg)](https://github.com/imannoorbakhsh/samegrid/actions/workflows/ci.yml)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25688329-blue)](https://doi.org/10.5281/zenodo.25688329)

**Do two groups of patients really differ on a single-cell map, or did you count one patient 500 times?**

Eight patients can give 25,000 cells, but that is still eight patients. samegrid is a small Python tool that compares two groups by shuffling whole patients instead of single cells.

- **The problem is real.** Untreated blood cells from 8 patients were split into two groups in all 35 possible ways. A naive cell-level test reported a difference every time.
- **It holds up in simulations.** With 8 or more patients per group, no real difference and similar cell numbers per patient, samegrid raises a false alarm in 4 to 6% of runs. The cell-level test does so in almost 100%.
- **It is fast.** Flamegraphs showed the slow step. Fixing it made the core test 8 to 20 times faster on one thread in the two main test cases, and no published p-value changed.
- **It has limits.** Very uneven cell numbers can break it. [See when, and what to do](https://github.com/imannoorbakhsh/samegrid#limits).

![Real cells](figures/real_cells.png)

<!-- begin comparison/real_cells.md -->
| Real cells | t | t after shuffling, median (95th percentile) | samegrid | Naive test |
|---|---|---|---|---|
| Control vs stimulated, 8 patients | 0.89 | 0.29 (0.68) | p = 0.0082 | p = 0.001 |
| Control only, 35 splits of 4 vs 4 patients | | | 1 of 35 alarm | 35 of 35 alarm |
<!-- end -->

The cells are from 8 lupus patients ([Kang et al. 2018](https://doi.org/10.1038/nbt.4042), GEO GSE96583). An alarm means p is 0.05 or lower. **t** is the difference between the two group maps: 0 means identical, 1 means no overlap.

Two things to know when reading this table:

- **p = 0.0082 may not come from the treatment alone.** The two conditions were loaded separately. Patients also have [uneven cell numbers](docs/uneven_cells_results.md), although giving them equal weight did not change p.
- **1 alarm in 35 proves nothing.** With 8 patients, arithmetic fixes that number. The simulations are the real test.

[The plan for this test](docs/real_cells.md) was written down before it was run, except for the first naive p.

## Quick start

You need Linux or WSL, and [uv](https://docs.astral.sh/uv/). The demo takes a few seconds and uses made-up data.

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
uv run just demo
```

To make the simulation table yourself (add `--scale 0.02` to the first `uv run` command for a quick check):

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

To rebuild the simulation and real-cell results and check them against the published ones:

```bash
uv run --group workflow snakemake --cores 4
```

CI tests Python 3.12 to 3.15 (Snakemake up to 3.13, AnnData up to 3.14).

## Your own data

Install with `uv sync --extra anndata`, then:

```python
import anndata
from samegrid.core import compare
from samegrid.single_cell import from_anndata

adata = anndata.read_h5ad("cells.h5ad")
blocks, is_b, stratum = from_anndata(
    adata, "patient", "condition", bounds=(-10, 20, -10, 20), stratum_key="patient")
print(compare(blocks, is_b, sigma=2.0, stratum=stratum)["p"])
```

Choose `bounds` and `sigma` before you look at the result. Use `stratum_key` when the same patients are in both groups. `blocks` has shape (samples, y, x), so any counts on a grid will work.

If you don't write code, there is a small app for CSV files. It runs on your own computer:

```bash
uv run --extra app streamlit run src/samegrid/app.py
```

![The app with made-up data](figures/app.png)

## The mistake

Cells from one patient are alike. If a test treats them as independent, it finds differences that are not there ([Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2)). Ship tracking has the same problem, because one ship sends thousands of positions. There is [an example with real ship traffic](docs/ships.md).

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

- **null**: nothing changed, so about 5% alarms is right.
- **15pct, 30pct**: that share of cells moved to one cell type.
- **shift2, shift4**: a simulated ship lane moved by 2 or 4 grid cells.

![False alarms](figures/false_alarms.png)

## Not a new idea

"The patient is the sample" is a known rule. samegrid applies it to 2D density maps and gives one answer for two groups. [CNA](https://doi.org/10.1038/s41587-021-01066-4) and [Milo](https://doi.org/10.1038/s41587-021-01033-z) do more. Use them to find which cells change, to adjust for batches or age, or to work with expression data.

<!-- begin comparison/short.md -->
| Same data for both | samegrid alarms | CNA alarms |
|---|---|---|
| Simulated, no change, 1000 runs | 4.2% | 4.0% |
| Simulated, 15% moved, 300 runs | 71.7% | 58.3% |
| Simulated, 30% moved, 300 runs | 100.0% | 99.7% |
| Kang control cells, 35 splits, 999 shuffles | 2 | 1 |
<!-- end -->

The two tools gave similar results here, except that samegrid found the 15% change more often. This is not a ranking: the simulation was made for samegrid, and CNA only saw 2D positions. Milo was not run. [Plan](docs/comparison.md) and [all results](docs/comparison_results.md).

## Performance

The first version smoothed the maps again for every shuffle. Now each patient's map is smoothed once, and a matrix multiplication does the rest. This is 9999 shuffles on one thread (Intel Core Ultra 9 185H, NumPy 2.5.5):

<!-- begin bench/short.md -->
| Made-up cells | Before | After | Speedup | Same p |
|---|---|---|---|---|
| 16 samples, 100 x 100 grid | 5.0 s | 0.25 s | 20x | yes |
| 56 samples, 190 x 110 grid | 9.0 s | 1.14 s | 8x | yes |

With other grids, sample numbers, shuffles and smoothing it was 5x to 25x.
<!-- end -->

Set `OPENBLAS_NUM_THREADS=1`, because the default was slower. To use more cores, add `threads=4`. [Flamegraphs, scaling and what did not help](docs/performance.md).

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Set your own account and partition in the Slurm script first. It was tested on a one-node Slurm in a container, not on a real cluster.

## Limits

- **Uneven cell numbers can break p.** The test assumes patients could be swapped between groups when nothing differs. That fails when one group has far more cells per patient. With 200 against 2000 cells, false alarms were 8.8% where 2.9% is right (4 against 4 patients), and 0.5% where 5.0% is right (8 against 8). Dividing each patient's map by its cell number first [gave the right rate](docs/uneven_cells_results.md) in all 6 settings tested.
- **It needs enough patients.** With 3 against 3, p cannot go below about 0.1. With 4 against 4, it only finds large changes, such as 40% of cells moved.
- **One real dataset.** Only one single-cell dataset was tested, and I am not a bioinformatician.
- **One shared map.** All patients must be on the same map. The Kang map is its authors' t-SNE of raw counts, with no batch correction mentioned. Batch effects are not handled, and correcting them can remove real differences between patients.
- **Independent samples only.** Ship days are not fully independent, so their p-values can be too low.
- **It does not say why groups differ,** and it does not replace established packages.
- **Not reviewed for clinical data.** See [data handling](docs/data_handling.md).

## Use of AI

I set the goal, directed the work and decided what to publish. AI agents (Claude and Pi) drafted the plan and wrote most of the code and text. The checks are automated: random tests in CI, the new code against the old, every possible split counted for a small case, and the simulation and real-cell results rebuilt and compared with the published ones. No outside expert has reviewed it.

## License

[MIT](LICENSE). To cite samegrid, use [CITATION.cff](CITATION.cff) or the DOI [10.5281/zenodo.25688329](https://doi.org/10.5281/zenodo.25688329).
