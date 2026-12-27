# Comparison and calibration: design

This file was committed before any of the runs below. The results are on another page, and this page is not changed after them. Corrections, if any, are added at the end with a date.

Known beforehand: the published results of samegrid 0.5.0, the papers cited here, the source code of CNA 0.2.6, and the number of Kang cells per cell type for all patients pooled. Not looked at: how samegrid or CNA behaves in any setting below, and where the cell types of single patients lie.

## Not a new idea

samegrid applies a known rule, "the patient is the sample", to 2D density maps. Shuffling whole patients is an old and standard way to do that. [Squair et al. 2021](https://doi.org/10.1038/s41467-021-25960-2) show what goes wrong when cells are treated as independent samples. Methods that compare single-cell maps between groups of samples exist and do more than samegrid:

- **CNA**, covarying neighborhood analysis ([Reshef et al. 2022](https://doi.org/10.1038/s41587-021-01066-4)), counts how much each sample contributes to small neighbourhoods in a graph of similar cells. It finds groups of neighbourhoods that change together between samples and tests if they go with a property of the samples. Its global p-value comes from shuffling that property between samples. It can adjust for batches and other variables, and it names the cells behind the result.
- **Milo** ([Dann et al. 2022](https://doi.org/10.1038/s41587-021-01033-z)) counts cells of each sample in overlapping neighbourhoods of such a graph and tests every neighbourhood with a negative binomial model. It controls the false discovery rate over the neighbourhoods. It needs replicates and can include batches and other variables.

**Use CNA or Milo when** you want to know which cells change, have batches or other variables to adjust for, have a measurement such as age and not two groups, or have the full expression data. The authors of CNA write that its power drops with fewer samples, and its code asks for confirmation below 10 samples. **samegrid is enough when** you have one fixed 2D map, two groups, and want one answer with few assumptions.

## The tools and one yes or no

The tools answer slightly different questions, so equal numbers are not expected.

| Tool | Question | "Alarm" |
|---|---|---|
| samegrid | Do the two group maps differ more than after shuffling the patients? Cells are pooled in a group, so a patient with more cells counts for more. | p at or below 0.05 |
| CNA | Does the group go with the main ways in which samples differ from each other? Every sample counts the same. | global p at or below 0.05 |
| Milo, only if CNA cannot be installed | Is any neighbourhood more common in one group? | any neighbourhood with a spatial FDR at or below 0.05 |

If a tool stops with an error or gives no number, the run counts as **no result**, never as "no alarm". Rates are given over all runs, and the number without a result is shown beside them.

CNA is tried first. If it does not work within 45 minutes, Milo is tried through pertpy, and the solver is named. If both fail, only the written comparison is published. The tool runs in its own environment. Its packages are not added to `uv.lock`.

**Settings of CNA:** version 0.2.6 with its defaults, 999 shuffles, `allow_low_sample_size=True` because 8 samples are fewer than its limit of 10. The graph comes from `scanpy.pp.neighbors` with its default of 15 neighbours, on the same 2D positions that samegrid gets. This is not how CNA is normally used. It is made for graphs from expression data with more dimensions, so it may do better there. Nobody should read this as a ranking of the tools in general.

**Settings of samegrid:** 48 x 48 grid, smoothing of 2 grid cells, 999 shuffles, as published apart from the number of shuffles.

## Fixed for all parts

- 999 shuffles in every run, for every tool.
- 8 worker processes with one BLAS thread each. Times are measured apart from that, in one process, one thread, on an otherwise idle machine.
- An alarm is p at or below 0.05. Intervals are 95% Wilson intervals.
- Seeds: 60 for the calibration, 61 for the spike-in, 62 for the comparison.
- No setting of any tool is changed after a result has been seen.

## Part 1: the same data for both tools

**Simulated cells.** The published datasets are made again with their published seeds: 1000 with no change, 300 with 15% and 300 with 30% of the cells moved to one type, 8 against 8 patients. samegrid gets the counts on the grid. The other tool needs single cells, so each count becomes one cell at a random place inside its grid cell. Both therefore see the same data at the precision of the grid.

**Kang control cells.** The 8 untreated patients of [the real cell design](real_cells.md), split 4 against 4 in all 35 ways. The other tool gets the t-SNE positions themselves.

**Reported:** false alarms, detections, runs without a result, and seconds per dataset, with and without building the graph.

**How it will be read.** Both tools run on the same datasets, so only datasets where they disagree tell them apart. For each scenario, one tool is called better if an exact two-sided sign test on these datasets gives p at or below 0.05. Otherwise the result is "no clear difference". More alarms are better with a real change and worse without one. A tool that detects more but has a false alarm interval fully above 5% is not called better. The 35 splits overlap, so they get no interval and no test. If samegrid is worse, the README says so.

## Part 2: false alarms of samegrid by size

Made-up cells with four types on a 48 x 48 grid, as in the published simulation, and no difference between the groups. 1000 runs for each of the 16 combinations:

- **Patients per group:** 3, 4, 8, 16.
- **Variation between patients:** each patient has their own mix of cell types (Dirichlet) and their own shift of each type. Low: concentration 40 and shifts of 0.35 grid cells. High: concentration 2.5 and shifts of 1.4. The published simulation lies between them, with 10 and 0.7.
- **Cells per patient:** equal, 500 each. Or very unequal: every patient of group A has 200 and every patient of group B has 2000.

The unequal case is meant to be hard. Shuffling is only guaranteed to work if the labels could be swapped freely when nothing changed. With cell numbers tied to the group that is not true, and samegrid weights patients by their cells.

**Reported:** the alarm rate with its interval, the lowest possible p for each size, exact and with 999 shuffles, and the rate that arithmetic predicts when all labels could be swapped. For small groups p comes in steps. With 3 against 3 the lowest is 0.1, so there can be almost no alarms. With 4 against 4 the lowest are 0.029 and 0.057, and random shuffles can move the second one below 0.05. All null p-values are plotted.

**How it will be read.** An interval that lies fully above 5% means too many false alarms, and the README will say so. An interval that lies fully below 5% means that the test is cautious there. With 16 combinations, one interval can miss by chance.

## Part 3: spike-in with real cells

Control cells of the 8 Kang patients, all 35 splits of 4 against 4. In one of the two groups, a share of each patient's cells, picked at random, moves to the position of a B cell. The B cell is drawn with replacement from the same patient, so differences between patients stay. A random offset of at most half a grid cell is added in each direction. Without it, copies of one cell would lie exactly on top of each other, and a graph of neighbours would treat them as a tight group of its own. B cells were chosen because they are a common type that is not the largest, by the pooled counts. No other type is tried.

- **Shares:** 0, 5, 10, 15, 20, 30, 40 and 50%.
- **Runs:** each group of each split is changed in turn, with 10 random draws, so 700 runs per share. With a share of 0 there is nothing to draw, so there are 35.
- The other tool gets the first draw of each only, 70 runs per share, because it is slower.

**Reported:** the share of runs with an alarm, plotted against the share of moved cells.

**How it will be read.** The splits reuse the same 8 patients and overlap, so there are no intervals. With 4 against 4, a run can only alarm if the changed split is the most extreme of all 35, or by luck the second. Low detection is therefore expected for small shares. The README gives the smallest tested share with at least 80% detection, or says that none reached it.

## Part 4: t beside its shuffled values

For control against stimulated cells, t is shown beside the median and the 95th percentile of the values of t after shuffling, from the published run with 9999 shuffles. The naive test is also run on this comparison, with its published settings. It was left out before, because the plan of the first test did not include it.

## Time check

A small trial with other seeds measures time only, before the runs start. If everything would not fit, combinations are removed here, before the runs. The number of shuffles and of runs per combination is not lowered.

**Result, 27 December 2026, before the runs:** CNA 0.2.6 installed and ran. It takes about 3 seconds for a simulated dataset and 5 seconds for the Kang cells, after a first call that takes one to three minutes. Everything fits, so nothing was removed. The trial printed only times and errors. After it, the random offset in part 3 was added to the design.
