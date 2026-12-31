# Uneven cell numbers: results

The [design](uneven_cells.md) was committed before these runs.

## In short

- If the patients of one group have far more cells than those of the other, the p-value of `compare()` can be wrong in both directions. In the calibration, with 200 against 2000 cells, the false alarm rate was 8.8% where 2.86% is right, and 0.5% where 4.99% is right.
- With only 2 times more cells in one group, the interval already missed the right rate in 4 of 6 settings.
- Dividing every patient's map by its number of cells gave the right rate in all 6 settings that were tested.

## Does it need one group with more cells?

In the calibration, every patient of one group had 200 cells and every patient of the other had 2000. Now the numbers were also spread in other ways. Nothing differs between the groups, so every alarm is false. 1000 runs per field, 95% intervals.

<!-- begin uneven/check.md -->
| Patients | Variation | Expected | 200 vs 200 | 200 vs 400 | 200 vs 1000 | 200 vs 2000 | half and half | random |
|---|---|---|---|---|---|---|---|---|
| 4 vs 4 | low | 2.86% | 3.4% (2.4% to 4.7%) | 4.6% (3.5% to 6.1%) | 6.8% (5.4% to 8.5%) | 8.4% (6.8% to 10.3%) | 1.7% (1.1% to 2.7%) | 3.0% (2.1% to 4.3%) |
| 4 vs 4 | high | 2.86% | 3.5% (2.5% to 4.8%) | 4.3% (3.2% to 5.7%) | 3.1% (2.2% to 4.4%) | 1.5% (0.9% to 2.5%) | 2.2% (1.5% to 3.3%) | 3.3% (2.4% to 4.6%) |
| 8 vs 8 | low | 4.99% | 5.4% (4.2% to 7.0%) | 5.4% (4.2% to 7.0%) | 7.5% (6.0% to 9.3%) | 5.2% (4.0% to 6.8%) | 4.5% (3.4% to 6.0%) | 5.3% (4.1% to 6.9%) |
| 8 vs 8 | high | 4.99% | 4.5% (3.4% to 6.0%) | 2.9% (2.0% to 4.1%) | 1.9% (1.2% to 2.9%) | 0.8% (0.4% to 1.6%) | 3.7% (2.7% to 5.1%) | 4.4% (3.3% to 5.9%) |
| 16 vs 16 | low | 5.00% | 4.8% (3.6% to 6.3%) | 6.0% (4.7% to 7.6%) | 6.4% (5.0% to 8.1%) | 4.7% (3.6% to 6.2%) | 4.4% (3.3% to 5.9%) | 5.0% (3.8% to 6.5%) |
| 16 vs 16 | high | 5.00% | 5.8% (4.5% to 7.4%) | 3.3% (2.4% to 4.6%) | 0.7% (0.3% to 1.4%) | 0.6% (0.3% to 1.3%) | 5.0% (3.8% to 6.5%) | 5.8% (4.5% to 7.4%) |

1. Intervals without the expected rate, of the 12 with 200 vs 200 or random numbers: 0.
2. 4 vs 4, low variation: 200 vs 2000 against 200 vs 200, Fisher p = 2.4e-06. 3. Same direction at every step: yes.
2. 8 vs 8, high variation: 200 vs 2000 against 200 vs 200, Fisher p = 1.7e-07. 3. Same direction at every step: yes.
2. 16 vs 16, high variation: 200 vs 2000 against 200 vs 200, Fisher p = 4.5e-12. 3. Same direction at every step: yes.

Settings, of 6, where the interval misses the expected rate: 200 vs 200 in 0, 200 vs 400 in 4, 200 vs 1000 in 5, 200 vs 2000 in 4, half and half in 1, random in 0.

By the rule in the design, the hypothesis is supported.
<!-- end -->

- **Tied to the group:** the error grows with the difference in the three settings named in the design. For 4 against 4 the rate goes up, for large and very different groups it goes down. With 8 against 8 and low variation it was too high with 200 against 1000 but not with 200 against 2000, so the pattern is not simple everywhere.
- **Random over all patients:** the rate is right in all 6 settings.
- **Half and half in both groups:** never too many alarms. With 4 against 4 and low variation there were slightly too few.

So uneven numbers alone did not cause false alarms here. They did when one group had more cells.

**Likely cause.** samegrid pools the cells of a group. When the cell number goes with the group, the real split is not like the shuffled ones, even if nothing changed. This is still a hypothesis. The check supports it but does not prove it, and it does not show which part comes from weight and which from noise.

## Two workarounds before compare()

**(a) Equal totals:** divide each patient's map by its number of cells. **(b) Downsampling:** draw cells until every patient has as many as the smallest. Here that left about 200 cells per patient.

False alarms with 200 against 2000 cells, on the same made-up data as the published calibration:

<!-- begin uneven/null.md -->
| Patients | Variation | Expected | No workaround | (a) Equal totals | (b) Downsampling |
|---|---|---|---|---|---|
| 4 vs 4 | low | 2.86% | 8.8% (7.2% to 10.7%) | 3.5% (2.5% to 4.8%) | 3.3% (2.4% to 4.6%) |
| 4 vs 4 | high | 2.86% | 2.0% (1.3% to 3.1%) | 2.8% (1.9% to 4.0%) | 2.8% (1.9% to 4.0%) |
| 8 vs 8 | low | 4.99% | 5.0% (3.8% to 6.5%) | 4.9% (3.7% to 6.4%) | 5.2% (4.0% to 6.8%) |
| 8 vs 8 | high | 4.99% | 0.5% (0.2% to 1.2%) | 5.1% (3.9% to 6.6%) | 5.3% (4.1% to 6.9%) |
| 16 vs 16 | low | 5.00% | 4.5% (3.4% to 6.0%) | 5.3% (4.1% to 6.9%) | 5.9% (4.6% to 7.5%) |
| 16 vs 16 | high | 5.00% | 0.7% (0.3% to 1.4%) | 5.4% (4.2% to 7.0%) | 5.3% (4.1% to 6.9%) |

Intervals that contain the expected rate: none 3 of 6, equal totals 6 of 6, downsampling 6 of 6.
By the rule in the design, equal totals is recommended.
<!-- end -->

(a) gives patients the same weight but cannot remove the extra noise of patients with few cells. That noise did not lead to a rate outside the intervals here. It could with fewer than 200 cells, which was not tested.

How often a real change of 15% was found:

<!-- begin uneven/detection.md -->
| Patients | Variation | 15% change in | No workaround | (a) Equal totals | (b) Downsampling |
|---|---|---|---|---|---|
| 4 vs 4 | low | group with 2000 | 84.8% (82.4% to 86.9%) | 68.2% (65.2% to 71.0%) | 50.0% (46.9% to 53.1%) |
| 4 vs 4 | low | group with 200 | 77.1% (74.4% to 79.6%) | 67.0% (64.0% to 69.8%) | 53.1% (50.0% to 56.2%) |
| 4 vs 4 | low | 500 each | 71.7% (68.8% to 74.4%) | 71.7% (68.8% to 74.4%) | 71.7% (68.8% to 74.4%) |
| 4 vs 4 | high | group with 2000 | 5.8% (4.5% to 7.4%) | 7.0% (5.6% to 8.8%) | 6.6% (5.2% to 8.3%) |
| 4 vs 4 | high | group with 200 | 4.9% (3.7% to 6.4%) | 8.5% (6.9% to 10.4%) | 8.8% (7.2% to 10.7%) |
| 4 vs 4 | high | 500 each | 9.3% (7.7% to 11.3%) | 9.3% (7.7% to 11.3%) | 9.3% (7.7% to 11.3%) |
| 8 vs 8 | low | group with 2000 | 99.6% (99.0% to 99.8%) | 99.5% (98.8% to 99.8%) | 96.6% (95.3% to 97.6%) |
| 8 vs 8 | low | group with 200 | 98.3% (97.3% to 98.9%) | 99.5% (98.8% to 99.8%) | 97.4% (96.2% to 98.2%) |
| 8 vs 8 | low | 500 each | 99.8% (99.3% to 99.9%) | 99.8% (99.3% to 99.9%) | 99.8% (99.3% to 99.9%) |
| 8 vs 8 | high | group with 2000 | 8.0% (6.5% to 9.8%) | 21.8% (19.4% to 24.5%) | 21.1% (18.7% to 23.7%) |
| 8 vs 8 | high | group with 200 | 4.0% (3.0% to 5.4%) | 21.6% (19.2% to 24.3%) | 21.5% (19.1% to 24.2%) |
| 8 vs 8 | high | 500 each | 20.3% (17.9% to 22.9%) | 20.3% (17.9% to 22.9%) | 20.3% (17.9% to 22.9%) |
| 16 vs 16 | low | group with 2000 | 100.0% (99.6% to 100.0%) | 100.0% (99.6% to 100.0%) | 100.0% (99.6% to 100.0%) |
| 16 vs 16 | low | group with 200 | 100.0% (99.6% to 100.0%) | 100.0% (99.6% to 100.0%) | 100.0% (99.6% to 100.0%) |
| 16 vs 16 | low | 500 each | 100.0% (99.6% to 100.0%) | 100.0% (99.6% to 100.0%) | 100.0% (99.6% to 100.0%) |
| 16 vs 16 | high | group with 2000 | 15.6% (13.5% to 18.0%) | 43.5% (40.5% to 46.6%) | 42.2% (39.2% to 45.3%) |
| 16 vs 16 | high | group with 200 | 9.6% (7.9% to 11.6%) | 42.0% (39.0% to 45.1%) | 42.4% (39.4% to 45.5%) |
| 16 vs 16 | high | 500 each | 44.5% (41.4% to 47.6%) | 44.5% (41.4% to 47.6%) | 44.5% (41.4% to 47.6%) |
<!-- end -->

- With high variation, both workarounds find far more than `compare()` alone, and about as much as with 500 cells for every patient. That is still only about one in five with 8 against 8.
- With 4 against 4 and low variation, `compare()` alone seems to find more. Part of that is its high false alarm rate, so it is not a fair gain.
- (b) finds less than (a) with 4 against 4 and low variation, because it throws cells away.

## Recommendation

If one group has clearly more cells per patient, use equal totals. Decide this before you see a p-value, and say so in your report. Since version 0.7.0 it is an option:

```python
compare(blocks, is_b, sigma=2.0, equal_weight=True)
```

It gives the same result as dividing by hand with `blocks / blocks.sum(axis=(1, 2), keepdims=True)`, which was used for the runs on this page. `check_design()` suggests it when one group has at least 2 times as many cells per patient, the smallest difference that gave wrong rates above.

This changes the question a little: every patient then counts the same, and not every cell. Only 200 against 2000 cells was tested, on made-up data. The option is off by default.

*Added on 31 December 2026:* these runs only had groups of the same size. With 6 against 18 patients, and 200 cells in the small group against 2000 in the large one, equal weights still gave [27% false alarms](where.md#when-nothing-changed) when patients were alike. No workaround was tested for that.

## The Kang cells

Cells per patient after leaving out doublets, with patients numbered as in the result files:

<!-- begin uneven/kang_cells.md -->
| Patient | Control | Stimulated | Stimulated / control |
|---|---|---|---|
| 0 | 858 | 1166 | 1.36 |
| 1 | 2738 | 2352 | 0.86 |
| 2 | 1723 | 1635 | 0.95 |
| 3 | 461 | 647 | 1.40 |
| 4 | 517 | 525 | 1.02 |
| 5 | 1879 | 1464 | 0.78 |
| 6 | 2108 | 2026 | 0.96 |
| 7 | 2031 | 2549 | 1.26 |
| All | 12315 | 12364 | 1.00 |
| Largest / smallest | 5.9 | 4.9 | |
<!-- end -->

The numbers are clearly uneven between patients, up to about 6 times. **So the same warning belongs to the real-cell p-value.** Two things differ from the settings that failed. Both conditions have almost the same number of cells in total, and every patient is in both conditions, with 0.78 to 1.40 times as many stimulated as control cells. The calibration had 10 times more in one group and different patients in the two groups. Paired data like this was not calibrated.

Both workarounds on the published tests, for information only:

<!-- begin uneven/kang_p.md -->
| Kang data | No workaround (published) | (a) Equal totals | (b) Downsampling | Cells left per patient in (b) |
|---|---|---|---|---|
| Control vs stimulated | p = 0.0082 | p = 0.0082 | p = 0.0082 | 461 |
| Control only, 35 splits | 1 alarm | 1 alarm | 1 alarm | 461 |

In the 35 splits, one group has 1.00 to 2.46 times as many cells as the other.
<!-- end -->

No patient had fewer than 100 cells, so downsampling could be used for all of them. The results did not change. For control against stimulated, p was already about as low as it can get, so this could not show much.

## Run it again

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv run python scripts/fetch_cells.py
uv run python scripts/uneven_cells.py
uv run python scripts/update_readme.py
```

Every single p-value is in [results/uneven](../results/uneven/).
