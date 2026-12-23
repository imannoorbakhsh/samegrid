#!/bin/bash
#SBATCH --job-name=samegrid
#SBATCH --account=project_XXXXXXX
#SBATCH --partition=small
#SBATCH --time=00:15:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=4G
#SBATCH --array=0-9
set -euo pipefail
mkdir -p results/shards
# Tasks on one node can share TMPDIR, so each task gets its own folder.
work=$(mktemp -d "${TMPDIR:-/tmp}/samegrid.XXXXXX")
trap 'rm -rf "$work"' EXIT
apptainer exec --bind "$work" samegrid.sif \
  python -m samegrid.calibrate --workers "$SLURM_CPUS_PER_TASK" \
  --shard "$SLURM_ARRAY_TASK_ID" --n-shards 10 --out "$work"
cp "$work"/*.json results/shards/
