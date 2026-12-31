# The method

![Four steps: count points per sample, make one map per group, measure the difference, shuffle whole samples and repeat](method.svg)

1. The points of each sample are counted on one fixed grid.
2. The samples of each group are added up, smoothed and scaled to sum to 1. This gives one map per group.
3. The difference t is half the sum of the absolute differences between the two maps. It is 0 for equal maps and 1 for maps that do not overlap.
4. The group labels of whole samples are shuffled and t is measured again, many times.

The p-value is (1 + shuffles with t at least as large) / (1 + shuffles). It can never be 0. It is an estimate from random shuffles, so it can land slightly beside the exact value.

## Where on the map

`where()` gives one p-value per grid cell, adjusted for looking at the whole map at once. See [where do the groups differ](where.md).

## Strata

With strata, labels are shuffled only inside each stratum. If every patient is in both groups, the patient is the stratum. For ship traffic it is the weekday.

## The lowest possible p

Few samples allow few different splits, and that limits p. With 4 against 4 samples there are 70 splits. A split and its mirror give the same t, so the lowest p is 2/70. The app shows this number next to p.

## Choices to make first

Choose the grid, its bounds and the smoothing before you compare the groups. Trying several and keeping the lowest p breaks the test.

## Does it work?

The [simulations](results.md#simulations) count how often it alarms when nothing changed and when something did.
