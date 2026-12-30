"""Rebuild the published results in build/ and compare them with results/.

    uv run --group workflow snakemake --cores 4          simulation and real cells
    uv run --all-groups snakemake --cores 4 ships        ship data, over 77 GB to download
    uv run --all-groups --all-extras snakemake --cores 8 large_cohort        12.2 GB to download
"""
# One maths thread per worker, as in the published runs. Snakemake sets these variables to
# the number of threads of the rule, so they must be set again inside each job.
shell.prefix("export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; ")

CORE = "src/samegrid/core.py"
CELLS = "data/real_cells/GSE96583_batch2.total.tsne.df.tsv.gz"


rule all:
    input:
        "build/checked.txt",


rule calibrate:
    input:
        CORE,
        "src/samegrid/calibrate.py",
    output:
        "build/shards/000-of-001.json",
    threads: 8
    shell:
        "python -m samegrid.calibrate --workers {threads} --out build/shards"


rule table:
    input:
        "src/samegrid/summarise.py",
        shards=rules.calibrate.output,
    output:
        "build/table.md",
    shell:
        "python -m samegrid.summarise build/shards > {output}"


rule figures:
    input:
        CORE,
        script="scripts/figures.py",
        shards=rules.calibrate.output,
    output:
        "build/false_alarms.png",
        "build/cells.png",
    shell:
        "python {input.script} --shards build/shards --out build"


rule fetch_cells:
    input:
        script="scripts/fetch_cells.py",
    output:
        CELLS,
    shell:
        "python {input.script} --out {output}"


rule real_cells:
    input:
        CORE,
        "src/samegrid/blocks.py",
        script="scripts/real_cells.py",
        cells=CELLS,
    output:
        "build/real_cells.json",
        "build/real_cells.md",
        figure="build/real_cells.png",
    shell:
        "python {input.script} --data {input.cells} --out build --figure {output.figure}"


rule check:
    input:
        rules.figures.output,
        script="scripts/check_rebuild.py",
        files=["build/table.md", "build/real_cells.md", "build/real_cells.json"],
    output:
        "build/checked.txt",
    shell:
        "python {input.script} {input.files} > {output} && cat {output}"


rule ship_grids:
    input:
        script="scripts/fetch_control.py",
    output:
        touch("build/ship_grids.done"),
    shell:
        "python {input.script} --years 2019 2020 2021"


rule control_years:
    input:
        CORE,
        rules.ship_grids.output,
        script="scripts/control_years.py",
    output:
        "build/control_years.json",
        "build/control_years.md",
        "build/control_years_full.md",
        figure="build/control_years.png",
    shell:
        "python {input.script} --out build --figure {output.figure}"


rule ships:
    input:
        script="scripts/check_rebuild.py",
        files=["build/control_years.md", "build/control_years_full.md", "build/control_years.json"],
    output:
        "build/checked_ships.txt",
    shell:
        "python {input.script} {input.files} > {output} && cat {output}"


rule fetch_large_cohort:
    output:
        "data/large_cohort/perez2022.h5ad",
    shell:
        "python scripts/fetch_large_cohort.py --out {output}"


rule large_cohort:
    # 12.2 GB to download. Not part of the default run.
    input:
        CORE,
        "src/samegrid/single_cell.py",
        script="scripts/large_cohort.py",
        check="scripts/check_rebuild.py",
        data=rules.fetch_large_cohort.output,
    output:
        "build/checked_large_cohort.txt",
    threads: 8
    shell:
        "python {input.script} tests --data {input.data} --workers {threads} "
        "--out build/large_cohort && "
        "python {input.check} build/large_cohort/test_a.json build/large_cohort/test_b.csv "
        "build/large_cohort/test_c.csv build/large_cohort/cells_per_patient.csv "
        "--published results/large_cohort > {output} && cat {output}"
