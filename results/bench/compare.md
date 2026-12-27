| Case | Version | Seconds, median (range) | Shuffles per second | Peak memory (MB) | Added by the call (MB) | Speedup | Same p |
|---|---|---|---|---|---|---|---|
| cells | old | 5.01 (4.88 to 5.05) | 1,995 | 90 | 30 |  |  |
| cells | new | 0.25 (0.25 to 0.27) | 39,493 | 67 | 6 | 20x | yes |
| large | old | 8.98 (8.93 to 9.11) | 1,113 | 120 | 52 |  |  |
| large | new | 1.14 (1.14 to 1.17) | 8,740 | 88 | 20 | 8x | yes |

Intel(R) Core(TM) Ultra 9 185H, Python 3.12.16, numpy 2.5.5, scipy 1.18.1.
