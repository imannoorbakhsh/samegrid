# Real cells: design

This file was committed before either test was run. Before writing it, only the column names, the pooled range of the coordinates and the number of cells per patient, condition and doublet call had been looked at.

*Correction, 23 December 2026: the pooled number of cells per cell type and cluster and one example row had been looked at too. Nothing else in this file has changed.*

## Data

GEO series [GSE96583](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE96583), batch 2, from Kang et al. 2018, [doi:10.1038/nbt.4042](https://doi.org/10.1038/nbt.4042). Blood cells from 8 lupus patients, each measured as control and after 6 hours with interferon beta.

Only the small table `GSE96583_batch2.total.tsne.df.tsv.gz` is used. It has a 2D t-SNE position, patient, condition, cell type and doublet call for 29,065 cells. The t-SNE was made by the authors for all cells together, so all patients share one map.

NCBI places no restrictions on the use of GEO data but notes that submitters may hold rights. The file is downloaded by a script and is not in this repo.

## Settings

- **Cells kept:** only those called `singlet`. Doublets hold cells from two people and ambiguous droplets have no sure owner, so both are dropped. No filter on cell type.
- **Grid:** 48 by 48 cells, as in the simulation. Bounds are -45 to 44 and -38 to 43. These are the lowest and highest positions of all 29,065 cells pooled, rounded outwards to whole numbers. Condition was not used.
- **Smoothing:** sigma of 2 grid cells, as in the simulation.
- **Shuffles:** 9999 for `compare()`, 999 for `naive_p()`, seed 7 for both.
- **Alarm:** p at or below 0.05.

## Test 1: control against stimulated

There are 16 blocks, one for each patient and condition. The stratum is the patient, so labels only swap within a patient. There are 256 ways to swap, and a split and its mirror give the same t, so the lowest possible p is 2/256, about 0.008.

- **p at or below 0.05:** the maps differ. This is expected, because interferon beta is a strong stimulus.
- **p above 0.05:** the tool missed a change that should be easy to see. The README will say so.

The control and stimulated cells were loaded as two separate samples. A low p can therefore not tell the stimulus from a difference between the two loadings.

## Test 2: control cells only

The 8 patients are split 4 against 4 in all 35 possible ways. Nothing was done to one side and not the other, so a good test should rarely alarm. `naive_p()` and `compare()` run on every split.

The lowest possible p for `compare()` is 1/35, about 0.029, and the next one is 2/35, about 0.057. So about 1 in 35 splits falls below 0.05 **by design**. That number is arithmetic and not evidence that the method works.

The finding is how often `naive_p()` alarms:

- **Often:** shuffling cells gives false alarms on real patients too.
- **Close to 5%:** the mistake does not matter in this data. The README will say so.

The 35 splits reuse the same 8 patients, so they are not independent. No interval or test is given for the share of alarms.
