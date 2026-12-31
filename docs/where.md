# Where do the groups differ?

`compare()` says if two groups differ. `where()` says in which part of the map.

```python
from samegrid.where import where

r = where(blocks, is_b, sigma=2.0, stratum=stratum)
r["diff"]          # group B minus group A, every patient with the same weight
r["p"] <= 0.05     # the marked grid cells
```

![Made-up example with outlines around the growing and the shrinking area](../figures/where_example.png)

*Made-up cells. In one group, 40% of one cell type became another type. The outlines are the grid cells with p at or below 0.05.*

## How it works

It is the single-step max-T method of Westfall and Young (*Resampling-Based Multiple Testing*, Wiley, 1993). [Nichols and Holmes](https://doi.org/10.1002/hbm.1058) use the same idea for brain maps. It is not new. The steps are in the [plan](where_plan.md), which was committed before the runs on this page.

A map has 2304 grid cells. If each one is tested alone at 0.05, at least one is marked in 96 to 100% of the maps where nothing changed (see the table). So `where()` compares every grid cell with the largest chance difference anywhere on the map.

## When nothing changed

1000 runs per setting. Any marked grid cell is a false alarm.

<!-- begin where/null.md -->
| Patients | Cells per patient | Variation | Any grid cell marked | Right rate | Reading | Each grid cell alone | compare() |
|---|---|---|---|---|---|---|---|
| 4 vs 4 | 500 each | low | 2.9% (2.0% to 4.1%) | 2.9% | ok | 100% | 3.6% |
| 4 vs 4 | 500 each | high | 3.4% (2.4% to 4.7%) | 2.9% | ok | 96% | 3.1% |
| 8 vs 8 | 500 each | low | 5.7% (4.4% to 7.3%) | 5.0% | ok | 100% | 4.3% |
| 8 vs 8 | 500 each | high | 5.0% (3.8% to 6.5%) | 5.0% | ok | 98% | 4.8% |
| 16 vs 16 | 500 each | low | 4.7% (3.6% to 6.2%) | 5.0% | ok | 100% | 5.4% |
| 16 vs 16 | 500 each | high | 5.1% (3.9% to 6.6%) | 5.0% | ok | 98% | 5.2% |
| 6 vs 18 | 500 each | low | 7.1% (5.7% to 8.9%) | 5.0% | FAILED, too many | 100% | 6.3% |
| 6 vs 18 | 500 each | high | 5.8% (4.5% to 7.4%) | 5.0% | ok | 98% | 5.2% |
| 4 vs 4 | 200 against 2000 | low | 3.5% (2.5% to 4.8%) | 2.9% | ok | 100% | 9.1% |
| 4 vs 4 | 200 against 2000 | high | 3.3% (2.4% to 4.6%) | 2.9% | ok | 100% | 2.0% |
| 8 vs 8 | 200 against 2000 | low | 4.8% (3.6% to 6.3%) | 5.0% | ok | 100% | 5.0% |
| 8 vs 8 | 200 against 2000 | high | 4.4% (3.3% to 5.9%) | 5.0% | ok | 100% | 0.4% |
| 16 vs 16 | 200 against 2000 | low | 4.7% (3.6% to 6.2%) | 5.0% | ok | 100% | 4.4% |
| 16 vs 16 | 200 against 2000 | high | 5.5% (4.2% to 7.1%) | 5.0% | ok | 100% | 0.5% |
| 6 vs 18 | 200 against 2000 | low | 20.7% (18.3% to 23.3%) | 5.0% | FAILED, too many | 100% | 30.3% |
| 6 vs 18 | 200 against 2000 | high | 5.4% (4.2% to 7.0%) | 5.0% | ok | 99% | 2.5% |

2 of 16 settings failed.
<!-- end -->

"Each grid cell alone" is what happens without the adjustment. "FAILED" means that the interval lies fully above 5%.

**6 against 18 patients with 200 against 2000 cells failed.** The small group also has few cells per patient, so its map is the noisiest, and shuffled groups do not look like it. Equal weights do not repair that.

**6 against 18 with 500 cells each also failed by the rule in the plan**, although the labels could be swapped freely there and theory says that the rate must be right. So it was run again with a new seed and 20 times as many runs. This check was not in the plan:

<!-- begin where/extra.md -->
| Patients | Cells per patient | Variation | Runs | where() | compare() | compare(), equal weights |
|---|---|---|---|---|---|---|
| 6 vs 18 | 500 each | low | 20,000 | 4.9% (4.6% to 5.2%) | 4.9% (4.6% to 5.2%) | 4.9% (4.6% to 5.2%) |
| 6 vs 18 | 200 against 2000 | low | 1,000 | 16.8% (14.6% to 19.2%) | 28.4% (25.7% to 31.3%) | 27.0% (24.3% to 29.8%) |
| 6 vs 18 | 200 against 2000 | high | 1,000 | 4.4% (3.3% to 5.9%) | 1.6% (1.0% to 2.6%) | 4.8% (3.6% to 6.3%) |
| 6 vs 18 | 2000 against 200 | low | 1,000 | 0.4% (0.2% to 1.0%) | 0.0% (0.0% to 0.4%) | 0.1% (0.0% to 0.6%) |
| 6 vs 18 | 2000 against 200 | high | 1,000 | 2.7% (1.9% to 3.9%) | 0.1% (0.0% to 0.6%) | 3.6% (2.6% to 4.9%) |
<!-- end -->

- With 20,000 runs the rate is right. The first result was bad luck, which is not surprising in one of 16 settings. It stays in the table.
- The setting with few cells in the small group fails again, and **`compare()` fails there too, also with `equal_weight=True`**. The tests that [recommended equal weights](uneven_cells_results.md) only had groups of the same size.
- If the small group has more cells per patient than the large one, all three are cautious or close to right.

## When cells move from one type to another

Two types change and two keep their share. An area counts as found if it has a marked grid cell with the right sign.

<!-- begin where/moved.md -->
| Patients | Cells per patient | Variation | Moved | Growing area found | Shrinking area found | Both | Unchanged area marked | compare() finds one |
|---|---|---|---|---|---|---|---|---|
| 4 vs 4 | 500 each | low | 40% | 52% | 45% | 25% | 0.4% (0.2% to 1.0%) | 81% |
| 4 vs 4 | 500 each | low | 60% | 87% | 77% | 67% | 0.0% (0.0% to 0.4%) | 99% |
| 4 vs 4 | 500 each | high | 40% | 4% | 3% | 0% | 1.7% (1.1% to 2.7%) | 9% |
| 4 vs 4 | 500 each | high | 60% | 10% | 4% | 0% | 1.2% (0.7% to 2.1%) | 19% |
| 8 vs 8 | 500 each | low | 40% | 95% | 94% | 89% | 0.1% (0.0% to 0.6%) | 100% |
| 8 vs 8 | 500 each | low | 60% | 100% | 100% | 100% | 0.0% (0.0% to 0.4%) | 100% |
| 8 vs 8 | 500 each | high | 40% | 16% | 9% | 2% | 1.8% (1.1% to 2.8%) | 28% |
| 8 vs 8 | 500 each | high | 60% | 35% | 22% | 6% | 2.1% (1.4% to 3.2%) | 61% |
| 16 vs 16 | 500 each | low | 40% | 100% | 100% | 100% | 0.5% (0.2% to 1.2%) | 100% |
| 16 vs 16 | 500 each | low | 60% | 100% | 100% | 100% | 0.0% (0.0% to 0.4%) | 100% |
| 16 vs 16 | 500 each | high | 40% | 32% | 23% | 8% | 2.6% (1.8% to 3.8%) | 54% |
| 16 vs 16 | 500 each | high | 60% | 69% | 60% | 42% | 2.3% (1.5% to 3.4%) | 95% |
| 6 vs 18 | 500 each | low | 40% | 98% | 99% | 98% | 0.8% (0.4% to 1.6%) | 100% |
| 6 vs 18 | 500 each | low | 60% | 100% | 100% | 100% | 0.0% (0.0% to 0.4%) | 100% |
| 6 vs 18 | 500 each | high | 40% | 13% | 12% | 2% | 3.2% (2.3% to 4.5%) | 36% |
| 6 vs 18 | 500 each | high | 60% | 33% | 27% | 11% | 1.9% (1.2% to 2.9%) | 69% |
| 8 vs 8 | 200 against 2000 | low | 40% | 91% | 90% | 82% | 0.5% (0.2% to 1.2%) | 100% |
| 8 vs 8 | 200 against 2000 | low | 60% | 100% | 100% | 100% | 0.0% (0.0% to 0.4%) | 100% |
| 8 vs 8 | 200 against 2000 | high | 40% | 15% | 7% | 2% | 2.4% (1.6% to 3.5%) | 10% |
| 8 vs 8 | 200 against 2000 | high | 60% | 37% | 20% | 8% | 1.9% (1.2% to 2.9%) | 31% |

An unchanged area is marked too often in 0 of 20 settings.

In 20,000 runs, both methods found something in 63%, only `where()` in 4.2% and only `compare()` in 6.3%.
<!-- end -->

- **Unchanged areas are rarely marked**, in 0 to 3% of the runs. No setting failed.
- **Changed areas are often missed** when patients differ a lot from each other, or with 4 against 4. Then `compare()` finds a difference more often than `where()` can place it.

## The lupus cohort, exploratory

The main comparison of the [large cohort](large_cohort_results.md). The difference map had already been seen, so this is exploratory and not a prediction.

![Outlines on the difference map of the lupus cohort](../figures/where_cohort.png)

<!-- begin where/cohort.md -->
| Lupus cohort, 52 cases against 44 controls | Grid cells |
|---|---|
| On the map | 2,304 |
| With at least one cell | 839 |
| Marked, higher share in cases | 42 |
| Marked, lower share in cases | 45 |

The marked grid cells cover 10% of the grid cells that hold cells. The lowest adjusted p is 0.0001, with 9999 shuffles.
<!-- end -->

Two areas are outlined. Treatment can explain them as well as the disease. No claim is made about the biology of lupus.

## Limits

- **The maps show shares.** If one area holds more cells, the others hold a lower share, even if their number of cells did not change. A shrinking area can be the shadow of a growing one.
- **The outlines depend on the smoothing.** More smoothing gives rounder and often larger areas. Choose `sigma` before you look.
- **No outline does not mean no difference.** See the numbers above.
- **It can disagree with `compare()`**, because they measure different things. `compare()` adds up small differences over the whole map and `where()` looks for one large one. In the 20,000 runs above, about one in ten had a result in only one of them.
- **It says where on this map, not why**, and not which cells or genes are behind it. An outline is not a cell type.
- **Groups of very different size with few cells in the small one** give far too many false alarms.

## Run it again

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python scripts/where_runs.py
uv run python scripts/where_runs.py --extra
uv run --extra anndata python scripts/where_runs.py --cohort   # needs the 12.2 GB file
uv run python scripts/update_readme.py
```

Every single p-value is in [results/where](../results/where/).
