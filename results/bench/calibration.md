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
