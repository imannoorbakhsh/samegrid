# Run with: uv run just <name>

export OMP_NUM_THREADS := "1"
export OPENBLAS_NUM_THREADS := "1"

all := "--all-groups --all-extras"

# List the commands
default:
    @just --list

# Compare the two tests on made-up data, under a minute
demo:
    uv run python -m samegrid.demo

# Lint, type check and test
test:
    uv run {{all}} ruff check .
    uv run {{all}} mypy
    uv run {{all}} pytest

# Build the Docker image and run the demo in it
container:
    docker build -t samegrid .
    docker run --rm samegrid python -m samegrid.demo

# Build the documentation into site/
docs:
    uv run --group docs mkdocs build --strict
