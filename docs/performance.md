# Making compare() faster

`compare()` tests if two groups of patients differ on a single-cell map. It shuffles the patients between the groups thousands of times and measures the difference each time. This page shows where the time went, what was changed and what did not help.

## The problem

A call with 9999 shuffles took seconds, and a real analysis makes many calls. The flamegraph shows where that time went. The wider a box, the more time is spent in it, and each box is called by the box below it.

![Flamegraph before: Gaussian smoothing takes most of the width](flame/old.svg)

The Gaussian smoothing takes most of the time. It ran twice for every shuffle, once for each group.

## The idea

1. A group map is the sum of the maps of its samples.
2. Smoothing a sum of maps gives the same result as summing smoothed maps.
3. So each sample is smoothed once, before the shuffling starts, and its smoothed total is stored.
4. A shuffle only changes which samples are added up, so a batch of shuffles is one matrix multiplication.
5. Dividing by the smoothed totals scales each group map to sum to 1, as before.

The real, unshuffled difference is still made by adding up the counts first and smoothing them after, as before. The shuffles, the seed, the batches and the tolerance for ties are the same.

![Flamegraph after: matrix multiplication and adding up take most of the width](flame/new.svg)

Now most of the time goes to the matrix multiplication (`dgemm`), taking absolute values and adding them up. Smoothing is almost gone.

![Differential flamegraph with the widths of the new version](flame/diff.svg)

![Differential flamegraph with the widths of the old version](flame/diff_old.svg)

*Red boxes take a larger share of the time than before, blue boxes a smaller share. This shows the change in share of time, not seconds saved. The seconds are in the table below. Each picture only has boxes that exist in its own version, so most of the smoothing is only in the second one.*

## Results

Both versions ran in a new process each time, with one thread. "Cells" has 16 samples on a 100 x 100 grid with a smoothing of 2 grid cells. "Large" has 56 samples on a 190 x 110 grid, with a smoothing of 1 grid cell and 7 strata, like the ship data. The data is made up.

<!-- begin bench/compare.md -->
| Case | Version | Seconds, median (range) | Shuffles per second | Peak memory (MB) | Added by the call (MB) | Speedup | Same p |
|---|---|---|---|---|---|---|---|
| cells | old | 5.01 (4.88 to 5.05) | 1,995 | 90 | 30 |  |  |
| cells | new | 0.25 (0.25 to 0.27) | 39,493 | 67 | 6 | 20x | yes |
| large | old | 8.98 (8.93 to 9.11) | 1,113 | 120 | 52 |  |  |
| large | new | 1.14 (1.14 to 1.17) | 8,740 | 88 | 20 | 8x | yes |

Intel(R) Core(TM) Ultra 9 185H, Python 3.12.16, numpy 2.5.5, scipy 1.18.1.
<!-- end -->

Peak memory is for the whole Python process. The last memory column is what the call adds to it.

### Same answers

The published results were made again with the new code and compared number by number. The p-values of the naive test are counted too. The files in `results/` are still the ones made by the old code.

<!-- begin bench/published.md -->
| Published result | p-values | t values | Different |
|---|---|---|---|
| Simulations | 6400 | 0 | 0 |
| Real cells | 71 | 36 | 0 |
| Ships, three years | 18 | 18 | 0 |
| Ships, 2020 | 6 | 6 | 0 |
<!-- end -->

[Parity tests](../tests/test_parity.py) compare the old and the new version on random counts in CI. CI never checks times.

## Scaling

![Time against grid, samples and shuffles, and speedup against workers](../figures/scaling.png)

<!-- begin bench/sweep.md -->
| What grows | Value | Old (s) | New (s) | Speedup | Same p |
|---|---|---|---|---|---|
| grid | 50 x 50 | 1.41 | 0.062 | 23x | yes |
| grid | 100 x 100 | 4.93 | 0.263 | 19x | yes |
| grid | 200 x 200 | 19.54 | 1.193 | 16x | yes |
| grid | 300 x 300 | 49.31 | 4.031 | 12x | yes |
| samples | 8 | 4.80 | 0.204 | 24x | yes |
| samples | 16 | 5.07 | 0.272 | 19x | yes |
| samples | 32 | 5.05 | 0.404 | 12x | yes |
| samples | 64 | 5.83 | 0.634 | 9x | yes |
| samples | 128 | 6.30 | 1.146 | 5x | yes |
| shuffles | 99 | 0.07 | 0.010 | 7x | yes |
| shuffles | 999 | 0.51 | 0.035 | 15x | yes |
| shuffles | 9999 | 4.93 | 0.274 | 18x | yes |
| shuffles | 99999 | 52.28 | 2.473 | 21x | yes |
| sigma | 0.5 | 3.58 | 0.252 | 14x | yes |
| sigma | 1 | 4.07 | 0.253 | 16x | yes |
| sigma | 2 | 5.12 | 0.257 | 20x | yes |
| sigma | 4 | 6.80 | 0.269 | 25x | yes |
<!-- end -->

- **Grid:** the gain shrinks on bigger grids. From 200 to 300 cells per side the new version slows down more than the number of cells explains. One batch is then about 46 MB, more than the 24 MB of shared cache, which is the likely cause. Fewer shuffles per batch help there, see the next table.
- **Samples:** the gain shrinks with more samples. The old version slows down much less, but the matrix multiplication grows with every sample.
- **Shuffles:** with few shuffles, smoothing the samples once is a larger part of the work, so the gain is smaller.
- **Smoothing:** a wider smoothing costs the old version more. The new version hardly notices.

The simulations use a 48 x 48 grid and 199 shuffles, so the rows with a small grid and few shuffles are closest to them.

<!-- begin bench/batch.md -->
| Grid | Shuffles per batch | Seconds, median (range) | Added by the call (MB) |
|---|---|---|---|
| 100 x 100 | 4 | 0.42 (0.42 to 0.43) | 2 |
| 100 x 100 | 16 | 0.28 (0.27 to 0.30) | 2 |
| 100 x 100 | 64 | 0.26 (0.26 to 0.27) | 6 |
| 100 x 100 | 256 | 0.31 (0.30 to 0.32) | 21 |
| 300 x 300 | 4 | 4.14 (4.07 to 4.25) | 14 |
| 300 x 300 | 16 | 2.91 (2.84 to 2.98) | 21 |
| 300 x 300 | 64 | 4.21 (4.13 to 4.38) | 54 |
| 300 x 300 | 256 | 3.96 (3.92 to 4.11) | 186 |
<!-- end -->

The default stays at 64 shuffles per batch. It is best on the small grid, and `batch` can be set in the call.

### More processes

Many separate calls were shared by 1, 2, 4 and 8 processes, with one BLAS thread each. BLAS is the library that does the matrix multiplication. Efficiency is the speedup divided by the number of workers. The old version got 16 calls and the others 80 or 160, because it is so slow. So compare speedups here, not seconds.

<!-- begin bench/workers.md -->
| Work | Workers | Seconds, median (range) | Speedup | Efficiency | One call (s) | First call starts after (s) |
|---|---|---|---|---|---|---|
| old compare() | 1 | 87.65 (84.83 to 89.28) | 1.00x | 100% | 5.461 | 0.007 |
| old compare() | 2 | 48.02 (47.53 to 49.38) | 1.83x | 91% | 6.002 | 0.010 |
| old compare() | 4 | 26.13 (25.61 to 28.49) | 3.35x | 84% | 6.390 | 0.013 |
| old compare() | 8 | 16.35 (16.30 to 16.41) | 5.36x | 67% | 8.046 | 0.021 |
| new compare() | 1 | 41.30 (41.16 to 42.31) | 1.00x | 100% | 0.257 | 0.009 |
| new compare() | 2 | 21.89 (21.73 to 28.38) | 1.89x | 94% | 0.266 | 0.015 |
| new compare() | 4 | 13.63 (12.70 to 13.89) | 3.03x | 76% | 0.284 | 0.017 |
| new compare() | 8 | 9.08 (8.89 to 10.10) | 4.55x | 57% | 0.417 | 0.025 |
| new compare(), batch=16 | 1 | 44.36 (43.53 to 44.43) | 1.00x | 100% | 0.273 | 0.009 |
| new compare(), batch=16 | 2 | 23.30 (22.24 to 26.41) | 1.90x | 95% | 0.281 | 0.015 |
| new compare(), batch=16 | 4 | 13.92 (12.72 to 14.42) | 3.19x | 80% | 0.289 | 0.016 |
| new compare(), batch=16 | 8 | 7.89 (7.74 to 8.26) | 5.62x | 70% | 0.372 | 0.020 |
| core speed only | 1 | 7.97 (7.85 to 8.21) | 1.00x | 100% | 0.099 | 0.008 |
| core speed only | 2 | 4.16 (3.97 to 4.29) | 1.91x | 96% | 0.099 | 0.013 |
| core speed only | 4 | 2.36 (1.99 to 2.72) | 3.37x | 84% | 0.106 | 0.016 |
| core speed only | 8 | 1.52 (1.45 to 1.59) | 5.25x | 66% | 0.136 | 0.021 |
| memory speed only | 1 | 13.78 (13.75 to 16.64) | 1.00x | 100% | 0.172 | 0.008 |
| memory speed only | 2 | 10.19 (9.57 to 10.57) | 1.35x | 68% | 0.243 | 0.013 |
| memory speed only | 4 | 5.98 (5.60 to 6.06) | 2.30x | 58% | 0.281 | 0.016 |
| memory speed only | 8 | 3.10 (3.07 to 3.54) | 4.45x | 56% | 0.298 | 0.024 |
<!-- end -->

The last columns show why it stops:

- **It is not the start of the processes.** The first call starts within a few hundredths of a second.
- **The cores themselves slow down.** "Core speed only" adds up numbers that fit in the first cache of a core, so the processes do not compete for memory. It still loses efficiency at 8 workers, because each call takes longer. This fits a laptop chip with fast and slow cores that lowers its clock under load.
- **The new version also runs out of cache.** One batch takes about 5 MB (64 shuffles x 10,000 cells x 8 bytes). A core here has 2 MB of its own cache and all cores share 24 MB, as `lscpu` reports. With 16 shuffles per batch the same work scales about as well as the core test at 8 workers. That is why the shared cache or memory is the likely cause of the extra loss. It was not measured directly.

### Threads inside one call

`compare(..., threads=4)` shares the batches between threads. BLAS has one thread here. First "cells", then "large":

<!-- begin bench/threads_cells.md -->
| Work | Threads | Seconds, median (range) | Speedup | Efficiency |
|---|---|---|---|---|
| new compare() | 1 | 0.27 (0.25 to 0.27) | 1.00x | 100% |
| new compare() | 2 | 0.15 (0.15 to 0.16) | 1.75x | 88% |
| new compare() | 4 | 0.11 (0.10 to 0.11) | 2.53x | 63% |
| new compare() | 8 | 0.11 (0.11 to 0.11) | 2.47x | 31% |
<!-- end -->

<!-- begin bench/threads_large.md -->
| Work | Threads | Seconds, median (range) | Speedup | Efficiency |
|---|---|---|---|---|
| new compare() | 1 | 1.16 (1.16 to 1.21) | 1.00x | 100% |
| new compare() | 2 | 0.64 (0.64 to 0.67) | 1.80x | 90% |
| new compare() | 4 | 0.39 (0.38 to 0.40) | 2.97x | 74% |
| new compare() | 8 | 0.27 (0.27 to 0.27) | 4.27x | 53% |
<!-- end -->

The large case gains more, probably because each batch has more work in it. On the small case 8 threads are no better than 4. Threads help more here than BLAS threads do in the next table, because all steps are shared and not only the matrix multiplication. The default is one thread, so that several processes do not fight over the cores.

### BLAS threads

One process, with the number of threads that BLAS uses set to different values:

<!-- begin bench/blas.md -->
| Work | BLAS threads | Seconds, median (range) | Speedup | Efficiency |
|---|---|---|---|---|
| old compare() | 1 | 4.92 (4.91 to 5.04) | 1.00x | 100% |
| old compare() | 2 | 5.23 (4.89 to 5.27) | 0.94x | 47% |
| old compare() | 4 | 5.11 (5.05 to 5.13) | 0.96x | 24% |
| old compare() | 8 | 6.02 (5.90 to 6.55) | 0.82x | 10% |
| old compare() | 22 | 10.75 (7.06 to 11.28) | 0.46x | 2% |
| new compare() | 1 | 0.25 (0.25 to 0.28) | 1.00x | 100% |
| new compare() | 2 | 0.18 (0.18 to 0.23) | 1.39x | 69% |
| new compare() | 4 | 0.16 (0.15 to 0.19) | 1.59x | 40% |
| new compare() | 8 | 0.18 (0.18 to 0.19) | 1.39x | 17% |
| new compare() | 22 | 0.96 (0.92 to 1.05) | 0.26x | 1% |
<!-- end -->

Only the matrix multiplication uses these threads. Taking absolute values and adding up stay on one core, so a few threads help a little. The last value is one thread per logical CPU, which OpenBLAS uses when nothing is set. That is slower than one thread, for both versions. So set `OPENBLAS_NUM_THREADS=1`, and use `threads=` for more cores. Do not combine several processes with several BLAS threads.

### The calibration

The calibration makes the simulation table. For each made-up dataset it runs the naive test and `compare()`, both with 199 shuffles.

<!-- begin bench/calibration.md -->
| Work | Workers | Seconds, median (range) | Speedup | Efficiency |
|---|---|---|---|---|
| old compare() | 1 | 47.88 (47.81 to 48.12) | 1.00x | 100% |
| old compare() | 2 | 26.36 (24.72 to 26.57) | 1.82x | 91% |
| old compare() | 4 | 14.14 (13.24 to 14.41) | 3.39x | 85% |
| old compare() | 8 | 8.15 (7.96 to 8.20) | 5.88x | 73% |
| new compare() | 1 | 41.04 (41.03 to 41.47) | 1.00x | 100% |
| new compare() | 2 | 21.22 (21.03 to 22.24) | 1.93x | 97% |
| new compare() | 4 | 11.59 (11.43 to 12.24) | 3.54x | 89% |
| new compare() | 8 | 6.83 (6.81 to 6.92) | 6.01x | 75% |

With one worker, the new version makes the whole calibration 1.17x faster.
<!-- end -->

The gain is small, because the [naive test takes most of the time](../results/profile.txt) and was not changed. A faster draw in the naive test would use the random numbers in another order and change published p-values. The [earlier speed test](../results/speedup.md) used the old version and a fifth of the simulations. This one uses a tenth.

## What did not help

<!-- begin bench/tried.md -->
| Case | Idea | Seconds, median (range) | Against plain | Largest change in t |
|---|---|---|---|---|
| cells | plain, 64 shuffles at a time | 0.24 (0.24 to 0.24) | 1.00x | 0e+00 |
| cells | chunks of 1024 cells, 64 shuffles | 0.22 (0.22 to 0.23) | 1.06x | 4e-17 |
| cells | chunks of 256 cells, 512 shuffles | 0.21 (0.21 to 0.22) | 1.11x | 7e-17 |
| cells | Numba, 512 cells | 0.29 (0.29 to 0.29) | 0.82x | 4e-17 |
| cells | Numba, 2048 cells | 0.31 (0.31 to 0.31) | 0.76x | 4e-17 |
| large | plain, 64 shuffles at a time | 1.11 (1.10 to 1.12) | 1.00x | 0e+00 |
| large | chunks of 1024 cells, 64 shuffles | 1.06 (1.06 to 1.07) | 1.05x | 4e-17 |
| large | chunks of 256 cells, 512 shuffles | 0.99 (0.98 to 0.99) | 1.13x | 8e-17 |
| large | Numba, 512 cells | 2.09 (2.08 to 2.10) | 0.53x | 7e-17 |
| large | Numba, 2048 cells | 2.18 (2.17 to 2.19) | 0.51x | 4e-17 |

Numba 0.68.1, one thread, 5 runs.
<!-- end -->

- **Numba** was slower than the matrix multiplication in OpenBLAS, which is already tuned for this processor. It was not added.
- **Small chunks of the map** gained too little to be worth the extra code.
- **Reusing one block of memory** for all batches changed almost nothing. It was a quick test without a script, so there is no table.

Threads were kept, because they made one call at least 1.5 times faster and give exactly the same result.

## Limits

- One laptop, under WSL2. The processor has fast and slow cores, and WSL2 decides which one a process gets.
- WSL2 gives no hardware counters. Nothing here measures cache misses directly.
- Python and libc have no usable debug symbols here, so their frames are left out of the flamegraphs. The time of the functions they call is kept.
- `perf` could not follow the calls either. Its [own list](../results/bench/old.perf.txt) of the slowest functions agrees with py-spy on the top one.
- The old version loses digits when counts are fractions, or above about 10^15, and samples differ a lot in size. Its p can then be wrong. The new version does not have this problem. Published counts are whole numbers and far smaller.

## Run it again

```bash
uv run python bench/run.py
FLAMEGRAPH=~/FlameGraph uv run bash bench/flame.sh
uv run --with numba python bench/tried.py
uv run python scripts/update_readme.py
```

All runs are in [bench.csv](../results/bench/bench.csv), and the machine is described in [machine.json](../results/bench/machine.json).
