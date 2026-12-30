# samegrid

[![ci](https://github.com/imannoorbakhsh/samegrid/actions/workflows/ci.yml/badge.svg)](https://github.com/imannoorbakhsh/samegrid/actions/workflows/ci.yml)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25688329-blue)](https://doi.org/10.5281/zenodo.25688329)

samegrid tests whether two groups of patients differ on a 2D single-cell map. It shuffles whole patients instead of single cells, because cells from the same patient are not independent.

I tested it on simulated data and on blood cells from two studies, with 8 and 261 people. When the untreated cells of the 8 patients were split into two groups in all 35 possible ways, a naive cell-level test found a difference every time. samegrid found one once.

Check the [limits](https://github.com/imannoorbakhsh/samegrid#limits) before using it, especially if one group has far more cells per patient than the other.

![Real cells](figures/real_cells.png)

## Quick start

You need Linux or WSL, and [uv](https://docs.astral.sh/uv/). The demo runs on simulated data in a few seconds.

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
uv run just demo
```

To rebuild the simulation and real-cell results and compare them with the published ones:

```bash
uv run --group workflow snakemake --cores 4
```

To run only the simulations (add `--scale 0.02` to the first `uv run` command for a quick check):

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

CI covers Python 3.12 to 3.15 (Snakemake up to 3.13, AnnData up to 3.14).

## Usage

Install AnnData support with `uv sync --extra anndata`, then:

```python
import anndata
from samegrid.core import compare
from samegrid.design import check_design
from samegrid.single_cell import from_anndata

adata = anndata.read_h5ad("cells.h5ad")
blocks, is_b, stratum = from_anndata(
    adata, "patient", "condition", bounds=(-10, 20, -10, 20), stratum_key="patient")
print(check_design(blocks, is_b, stratum))
print(compare(blocks, is_b, sigma=2.0, stratum=stratum)["p"])
```

`check_design` lists the samples and cells per group, the lowest p you can reach, and warnings. Choose `bounds` and `sigma` before looking at the result. Use `stratum_key` when the same patients are in both groups. `blocks` has shape (samples, y, x), so other kinds of counts on a grid work too.

There is also a small local app for CSV files:

```bash
uv run --extra app streamlit run src/samegrid/app.py
```

![The app with simulated data](figures/app.png)

## Background

A single-cell study can have thousands of cells but only a few patients. Treating every cell as a separate observation leads to false discoveries ([Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2)). Ship tracking has the same problem, since one ship sends thousands of positions, so I included [an example with real ship traffic](docs/ships.md).

samegrid makes a smoothed density map for each group and measures the difference, *t*. A value of 0 means the maps are identical and 1 means they don't overlap. It then shuffles the patients between groups many times to see how often a difference that large appears by chance.

## Real cells

<!-- begin comparison/real_cells.md -->
| Real cells | t | t after shuffling, median (95th percentile) | samegrid | Naive test |
|---|---|---|---|---|
| Control vs stimulated, 8 patients | 0.89 | 0.29 (0.68) | p = 0.0082 | p = 0.001 |
| Control only, 35 splits of 4 vs 4 patients | | | 1 of 35 alarm | 35 of 35 alarm |
<!-- end -->

The data come from 8 lupus patients ([Kang et al. 2018](https://doi.org/10.1038/nbt.4042), GEO GSE96583). An alarm means p is 0.05 or lower.

The control and stimulated cells were loaded separately, so p = 0.0082 may not come from the treatment alone. Cell numbers also [vary between patients](docs/uneven_cells_results.md), but giving patients equal weight did not change p. With 8 patients, 1 alarm in 35 is fixed by arithmetic, so the simulations below are the better check. I fixed the [plan](docs/real_cells.md) before running the tests, except for the first naive p-value.

## A larger cohort

I also ran it on blood cells from 162 lupus patients and 99 healthy controls ([Perez et al. 2022](https://doi.org/10.1126/science.abf1970)), after writing down a [plan](docs/large_cohort.md). When healthy people were compared with healthy people in 7000 random splits, the naive test found a difference every time. In the part of the data where patients and controls were processed together, samegrid found a difference between them (52 against 44 people, p = 0.0001, the lowest possible with 9999 shuffles). Random subsets showed it 96% of the time with 16 against 16 people, but only 19% of the time with 4 against 4. Treatment could explain the difference as well as the disease, so the [results](docs/large_cohort_results.md) say nothing about lupus itself.

![Large cohort](figures/large_cohort.png)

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

![False alarms](figures/false_alarms.png)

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

The results were close, except that samegrid found the 15% change more often. The simulation was made for samegrid and CNA only saw 2D positions, so this is not a ranking. I did not run Milo. See the [plan](docs/comparison.md) and [all results](docs/comparison_results.md).

## Performance

The first version smoothed the maps again for every shuffle. Profiling showed that this was the slow part, so each patient's map is now smoothed once and the shuffles are done with a matrix multiplication. These times are for 9999 shuffles on one thread (Intel Core Ultra 9 185H, NumPy 2.5.5):

<!-- begin bench/short.md -->
| Made-up cells | Before | After | Speedup | Same p |
|---|---|---|---|---|
| 16 samples, 100 x 100 grid | 5.0 s | 0.25 s | 20x | yes |
| 56 samples, 190 x 110 grid | 9.0 s | 1.14 s | 8x | yes |

With other grids, sample numbers, shuffles and smoothing it was 5x to 25x.
<!-- end -->

Set `OPENBLAS_NUM_THREADS=1`, because the default was slower. Add `threads=4` to use more cores. The [performance notes](docs/performance.md) have the flamegraphs and what did not help.

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Set your account and partition in the Slurm script first. I have only tested it on a one-node Slurm in a container, not on a real cluster.

## Limits

- Very uneven cell numbers between groups can make p wrong. With 200 against 2000 cells per patient, false alarms were 8.8% where 2.9% is right (4 against 4 patients), and 0.5% where 5.0% is right (8 against 8). `compare(..., equal_weight=True)` gives every patient the same weight, which [fixed this](docs/uneven_cells_results.md) in all 6 settings tested. `check_design` warns when one group has twice as many cells per patient or more.
- Small groups can only show large changes. With 3 against 3 patients, p cannot go below about 0.1. With 4 against 4, about 40% of cells had to move before samegrid found the change in at least 80% of runs.
- I have tested it on two real single-cell datasets, both of blood cells from lupus studies, and no outside expert has reviewed the method.
- All patients must be on the same map. The Kang map is the authors' t-SNE of raw counts, with no batch correction mentioned. samegrid does not handle batch effects, and correcting them can remove real differences between patients.
- Samples must be independent. Ship days are not fully independent, so their p-values can be too low.
- It does not say why two groups differ.
- It has not been reviewed for clinical data. See [data handling](docs/data_handling.md).

## Development

AI-assisted development. CI runs property-based tests and checks the fast version against the original one. See [CONTRIBUTING.md](CONTRIBUTING.md) to report a problem or suggest a change.

## License

[MIT](LICENSE). To cite samegrid, use [CITATION.cff](CITATION.cff) or the DOI [10.5281/zenodo.25688329](https://doi.org/10.5281/zenodo.25688329).
