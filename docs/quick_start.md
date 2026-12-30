# Quick start

{{ readme: Quick start }}

CI covers Python 3.12 to 3.15 (Snakemake up to 3.13, AnnData up to 3.14).

## Docker, Apptainer and Slurm

```bash
docker build -t samegrid . && docker run --rm samegrid
apptainer build samegrid.sif Apptainer.def
sbatch hpc/run_roihu.sbatch
```

Set your account and partition in the Slurm script first. I have only tested it on a one-node Slurm in a container, not on a real cluster.
