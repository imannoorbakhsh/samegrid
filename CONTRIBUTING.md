# Contributing

samegrid is AI-assisted. To report a problem, open an issue. For security problems, see [SECURITY.md](SECURITY.md). Open an issue before a larger change too. Never add patient data, raw ship data or keys to an issue or a commit.

## Set up

You need Linux or WSL and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-groups --all-extras
uv run pre-commit install
```

## Check your change

```bash
uv run just test
```

This runs `ruff check .` (lint), `mypy` (types) and `pytest` (tests). CI runs the same checks. For a bug, add a test that fails without your fix.

## Published results

The numbers in `results/` must not change without an explanation. If your change touches the statistics, rebuild them and compare:

```bash
uv run --group workflow snakemake --cores 4
```

If a number differs, say in the pull request which one, why, and why the new number is right. Never change a seed, a tolerance or a test only to make a check pass. New versions of NumPy or SciPy need the same comparison.
