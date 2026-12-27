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
