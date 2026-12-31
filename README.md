# samegrid

[![ci](https://github.com/imannoorbakhsh/samegrid/actions/workflows/ci.yml/badge.svg)](https://github.com/imannoorbakhsh/samegrid/actions/workflows/ci.yml)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25688329-blue)](https://doi.org/10.5281/zenodo.25688329)

**Do two groups of patients really differ on a single-cell map?** samegrid is a Python package that answers this by shuffling whole patients instead of single cells.

[Try it in your browser](https://imannoorbakhsh.github.io/samegrid/demo/) · [Documentation](https://imannoorbakhsh.github.io/samegrid/) · [All results](docs/results.md) · [Limits](docs/limits.md)

## The problem

Say you have blood cells from two groups of patients and want to know if the groups differ. You may have a million cells, but only a few patients.

Cells from one patient are alike. If you count every cell as a separate observation, you find differences that are not there ([Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2)).

I tried it on a public study. I split healthy people into two random groups 7,000 times, so there was nothing to find. A test that shuffles single cells reported a difference every time.

## How it works

![Four steps: count the cells of each patient, make one map per group, measure the difference, shuffle the patients and repeat](docs/method.svg)

samegrid makes one smooth map per group and measures how much the two maps differ. Then it shuffles the patients between the groups thousands of times. The p-value says how often chance alone gives a difference at least as large. A small p-value means the groups probably differ.

## Quick start

You need Linux or WSL, and [uv](https://docs.astral.sh/uv/). The demo uses simulated data and takes a few seconds.

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
uv run just demo
```

It counts how often each test reports a difference:

```text
                                  naive test    samegrid
nothing changed                     30 of 30     3 of 30
30% of cells moved to one type      30 of 30    30 of 30
```

The naive test shuffles single cells. It reports a difference even when nothing changed. For samegrid, about 1 in 20 is right in the first row, and the count varies with so few repeats.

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

print(check_design(blocks, is_b, stratum))                         # is the data suitable?
print(compare(blocks, is_b, sigma=2.0, stratum=stratum)["p"])      # do the groups differ?
```

- `"patient"` and `"condition"` are columns in your data.
- `bounds` is the area of the map and `sigma` is the smoothing. Choose both before you look at the result.
- `stratum_key` is for studies where the same patients are in both groups. Leave it out otherwise.

If you don't write code, there is a small app for CSV files. You can [try it in your browser](https://imannoorbakhsh.github.io/samegrid/demo/), and your file is not uploaded. Or run it on your own computer:

```bash
uv run --extra app streamlit run src/samegrid/app.py
```

## Where do they differ?

![Made-up example: outlines around the area that grows and the area that shrinks](figures/where_example.png)

`where(blocks, is_b, sigma=2.0, stratum=stratum)` marks the areas of the map where the groups differ. In this made-up example, one cell type grows and one shrinks, and both are outlined. Every spot is compared with the largest chance difference anywhere on the map, so looking at the whole map at once does not add false alarms. This is a known method (Westfall and Young, 1993). It often misses changes in small groups, and no outline does not mean no difference. [How often it is right](docs/where.md).

## Results

![Lupus study: map of the controls, cases minus controls, false alarms, and how often the difference is found](figures/large_cohort.png)

The figure shows a public lupus study with 261 people and about 1 million cells ([Perez et al. 2022](https://doi.org/10.1126/science.abf1970)). From left to right: the map of healthy people, patients minus healthy people, false alarms, and how often the difference is found.

| Question | Answer |
|---|---|
| Does it raise false alarms? | About 4 to 6% of the time in simulations with 8 or more patients per group and similar cell numbers. 5% is right. The naive test does it almost every time. |
| How many patients do I need? | In the lupus study, the difference was found in 19% of runs with 4 against 4 people, 55% with 8 against 8 and 96% with 16 against 16. |
| Is it fast? | The lupus study takes about 7 seconds and 1.2 GB of memory on one laptop thread. After profiling, the core test became 8 and 20 times faster in two benchmarks. |
| Is it new? | No. "The patient is the sample" is a known rule. [CNA](https://doi.org/10.1038/s41587-021-01066-4) and [Milo](https://doi.org/10.1038/s41587-021-01033-z) do more. samegrid gave similar results to CNA on the same simulated data. |

[All results](docs/results.md) has the tables, the first study with 8 patients and what each number does not show.

## Limits

- **Uneven cell numbers:** if one group has far more cells per patient, the p-value can be wrong. `check_design` warns you, and `compare(..., equal_weight=True)` fixed it in all 6 settings tested with groups of the same size. With 6 against 18 patients and few cells in the small group it did not.
- **Few patients:** with 3 against 3, p can never reach 0.05. With 4 against 4, only large changes are found.
- **Cause:** it says that groups differ, not why. In the lupus study, treatment could explain the difference as well as the disease.
- **Batch effects** are not handled, and all patients must be on the same map.
- **Not reviewed:** both real datasets are blood cells from lupus studies, no outside expert has reviewed the method, and it is not approved for clinical use.

[All limits](docs/limits.md) has the numbers.

## Development

AI-assisted development. The main tests were planned in writing before they were run. To rebuild the simulation and 8-patient results and check them against the published ones:

```bash
uv run --group workflow snakemake --cores 4
```

See also [Docker, Apptainer and Slurm](docs/quick_start.md#docker-apptainer-and-slurm), [how it was made faster](docs/performance.md) and [how to contribute](CONTRIBUTING.md).

## License

[MIT](LICENSE). To cite samegrid, use [CITATION.cff](CITATION.cff) or the DOI [10.5281/zenodo.25688329](https://doi.org/10.5281/zenodo.25688329).
