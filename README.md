# samegrid

Are two density maps really different, or did you count the same patient 500 times?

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

All of this data is simulated. In the two `null` rows nothing changed, so a good test should alarm about 5% of the time. The other rows have a real change, so more alarms are better there. The naive test alarms almost every time in every row.

![False alarms](figures/false_alarms.png)

## The mistake

One ship can send thousands of positions and one patient can give thousands of cells. Points from the same source are alike, so a test that treats them as independent finds differences that are not there.

| | Ships | Cells |
|---|---|---|
| Many points | GPS positions | Cells |
| Few real samples | Days | Patients |

samegrid shuffles whole days or whole patients. [Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2) describe the same problem in single-cell studies.

![Simulated cells](figures/cells.png)

## Quick start

You need Linux or WSL and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/imannoorbakhsh/samegrid
cd samegrid
uv sync
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python -m samegrid.calibrate --workers 4
uv run python -m samegrid.summarise
```

Add `--scale 0.02` to the first Python command for a quick check. `uv run python scripts/reproduce.py` makes the table, both figures and `results/manifest.json`.

## Your own data

```python
from samegrid.core import compare

result = compare(blocks, is_b, sigma=2.0)
print(result["p"])
```

`blocks` holds counts with shape (samples, y, x). `is_b` marks the samples in the second group. Choose the grid and `sigma` before you look at the data. Use `stratum` to shuffle only within groups such as weekdays.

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

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Put your own project in the `--account` line first. On a single-node Slurm in a container, without that line, the script gave the table above. It has not been run on Roihu.

## Real ships

New routes started in Kattegat on 1 July 2020. Days were shuffled within weekdays, then whole weeks were shuffled. Brackets show the lowest p each split can reach.

![Ship traffic](figures/ships_month.png)

<!-- begin ships_blocks.md -->
| Comparison (2020) | t | p, days (lowest) | p, weeks (lowest) |
|---|---|---|---|
| June vs July: 3-30 June vs 1-28 July | 0.124 | 0.0001 (0.0001) | 0.0289 (0.0286) |
| Within June: 3-16 June vs 17-30 June | 0.041 | 0.0369 (0.0001) | 0.3385 (0.3333) |
| Within July: 1-14 July vs 15-28 July | 0.046 | 0.0152 (0.0001) | 0.3385 (0.3333) |
<!-- end -->

Both within-month splits fall below 0.05 with no route change, so the day-level p-values are too optimistic.

The June to July difference is larger than the differences within June and within July. This does not prove that the new routes caused it.

A [two-day map](figures/ships.png) is an illustration only, with no p-value.

Source: AIS data from the Danish Maritime Authority. Ship numbers were replaced with a keyed hash, so the data is pseudonymised, not anonymised. Map cells with fewer than 5 ships are hidden. No raw data is in this repo. `uv run --all-groups python scripts/ships_month.py` downloads 56 large files and draws the map. `scripts/ships_blocks.py` then makes the table.

## Limits

- The cells are simulated. I am not a bioinformatician.
- All patients must share one embedding. Batch effects between patients are not handled.
- Points are pooled within a group, so a patient with more cells counts for more.
- Samples must be independent. The 5% rate holds in the simulations, not for the real ship days above.
- It says that two groups differ. It does not say why.
- It needs enough samples. With 3 against 3, p cannot go below about 0.1.
- It does not replace established single-cell packages.

## Use of AI

The plan and the code were made with AI.
