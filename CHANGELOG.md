# Changelog

Taken from the git history. Versions 0.1.0 to 0.3.0 are from 23 December 2026.

## 0.10.0

31 December 2026

No results changed.

- The app also runs in the browser, at [/demo/](https://imannoorbakhsh.github.io/samegrid/demo/). It is the same `app.py`. The file you open is not uploaded.
- `demo/check.mjs` tests this in Chrome and Firefox: the example, uploads, the same p-values as the local app, and the bytes that leave the computer.

## 0.9.0

31 December 2026

The results of `compare()` are the same as before.

- `where()` gives one p-value per grid cell, adjusted for the whole map (max-T, Westfall and Young). The plan was committed before the runs.
- It gave the right false alarm rate in 14 of 16 settings. It fails with 6 against 18 patients when the small group has few cells. The other miss was bad luck: the rate was right in 20,000 new runs.
- **New limit of `compare()`:** in that same setting, `equal_weight=True` still gives 27% false alarms. `check_design()` now says so when the groups have different sizes.
- The app outlines the areas that differ.
- An exploratory run on the lupus cohort.

## 0.8.1

30 December 2026

Shorter README, detail moved to the docs. No results changed.

## 0.8.0

30 December 2026

No change to the package or to earlier results.

- Tests on 1,263,676 blood cells from 162 lupus patients and 99 healthy controls (Perez et al. 2022). The plan was committed before any test.
- A naive test was wrong in all 7000 random splits of healthy people.
- Time and memory for this cohort on one laptop.
- A Snakemake target, `large_cohort`, that downloads 12.2 GB and repeats the tests. It is not part of the default run or of CI.

## 0.7.0

30 December 2026

Results with the default settings are the same as before.

- `compare()` has a new argument `equal_weight`. It gives every sample the same weight, for groups with very uneven cell numbers. It is off by default.
- `check_design()` describes a design before the test and warns about uneven cell numbers, too few samples and strata where labels cannot swap.
- `from_anndata()` stops with a clearer error on NaN or infinite positions and on missing labels.
- **Changed:** if a sample is in both groups and `stratum_key` is not set, `from_anndata()` now gives a warning. Before, it stopped with an error.
- The app shows the check of the design and has a checkbox for equal weights.

## 0.6.3

27 December 2026

Rewrote the README and simplified the docs. No code or results changed.

## 0.6.2

27 December 2026

No change to any result or to how the functions behave.

- README rewritten to be easier to read.
- Docstrings, comments and some internal names in the code are clearer.
- README, documentation, package and citation file describe samegrid in the same way.

## 0.6.1

27 December 2026

No change to `compare()` or to the published results.

- README and docs give the real numbers for uneven cells per patient, also next to the p-value of the real cells.
- New runs support the likely cause: the cell number goes with the group. Numbers spread at random over both groups gave no wrong rates.
- Two workarounds before `compare()` were tested. Giving every patient the same total gave the right false alarm rate in all 6 settings, and so did downsampling. This is documentation only.
- README says that samegrid and CNA were similar on this data, that CNA saw only 2D positions and that Milo was not run.
- All CNA runs were repeated once in a new environment. Every p-value is the same.

## 0.6.0

27 December 2026

No change to `compare()` or to the published results.

- Comparison with CNA on the same simulated cells and the same Kang control cells. The design was committed before the runs.
- Calibration with 3, 4, 8 and 16 patients per group. When one group has ten times more cells per patient, the false alarm rate can be too high or far too low.
- Real cells with a known share moved into one cell type. With 4 against 4 patients, only large changes are found.
- README says that samegrid is not a new idea, names CNA and Milo, defines t and the naive test, and shows t beside its shuffled values.
- README says how the code was checked and names more limits.

## 0.5.0

27 December 2026

- `compare()` smooths each sample once and not every shuffle. Published p-values and t values are unchanged. Times are in `docs/performance.md`.
- `compare()` has a new argument `threads`. The default is 1 and the result does not depend on it.
- `compare()` stops if `blocks` is not a stack of maps, if `is_b` or `stratum` does not have one value per sample, or if counts are too large or too small to add up.
- p is now right for counts that are fractions when samples differ a lot in size. Before, rounding could break ties. Published counts are whole numbers and were not affected.
- Parity tests against the old version, which is kept in `bench/reference.py`.
- Benchmarks and flamegraphs in `bench/`.
- Python 3.13, 3.14 and 3.15 are allowed and tested, next to 3.12. No locked version changed.
- The source package holds only the package itself. Before, a local build could also pick up private working files.
- CI builds the package, installs the wheel in a clean environment and reports test coverage. Actions are pinned to commits and have read-only rights.
- Monthly Dependabot updates and a separate monthly check for known security problems. One pillow finding is ignored, because samegrid does not use the affected part. Findings in development and Snakemake tools are reported but stay open, because Snakemake does not allow the fixed versions yet. See `SECURITY.md`.
- `SECURITY.md` and `CONTRIBUTING.md`.
- README shortened. The ship part is now in `docs/ships.md`.

## 0.4.0, never tagged

- Hypothesis tests for `compare()`. They found no bug.
- `just` commands for the demo, tests, container and documentation.
- A demo on made-up data, also run inside the Docker image in CI.
- mypy in CI and a pre-commit hook for ruff.
- Documentation site with a page on data handling. It is built in CI.
- README explains the ship table and the speed table. A correction is added to the real cell design.

## 0.3.0

- Test on real blood cells from GEO GSE96583. The design was committed before the test was run.
- `from_anndata()` reads AnnData objects.
- Snakemake workflow that rebuilds the results and compares them with the published ones.
- Streamlit app for CSV files.
- Profile of the calibration. No code was changed because of it.
- README rewritten around the real cells, and a citation file.

## 0.2.0

- Ship traffic in June and July compared for 2019, 2020 and 2021. The design was committed before the 2019 and 2021 data was downloaded.
- Downloader that fetches one day at a time and carries on after a failure.

## 0.1.2

- Package version set to match the tag.

## 0.1.1

- Real ships compared with days and with whole weeks as blocks.
- MIT license.
- README says that p-values by day are too optimistic for real ships.

## 0.1.0

- `compare()`, which shuffles whole samples, and `naive_p()`, which shuffles points.
- Simulated ships and cells, with a calibration that gives the same numbers for any number of workers or shards.
- Fixed before the first tag: NaN in the input gave a false discovery, missing or old shards gave a wrong table, and Slurm tasks on one node shared a temp folder.
- Figures, speed test, Docker, Apptainer and a Slurm script.
- Real ship traffic for 28 days in June and 28 days in July 2020, with checks inside each month.
