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
