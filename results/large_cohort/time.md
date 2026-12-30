| Step | Median (range) of 5 runs |
|---|---|
| Open the file, read labels and map of 1,263,676 cells | 0.4 (0.4 to 0.5) s |
| The same, and count 1,013,201 cells on the grid | 6.3 (6.2 to 6.4) s |
| One test, 261 patients, 9999 shuffles | 0.6 (0.6 to 0.6) s |
| Peak memory while reading | 1.2 (1.2 to 1.2) GB |
| Peak memory, whole process | 1.2 (1.2 to 1.2) GB |

Intel(R) Core(TM) Ultra 9 185H, 1 thread, a file of 12.2 GB. numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, anndata 0.13.5, h5py 3.16.0.
