"""Run the full calibration, write the table, the figures and the manifest."""
import argparse
import contextlib
import hashlib
import io
import json
import shutil
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

from machine import facts, git

from samegrid import summarise

INPUTS = ["src/samegrid/core.py", "src/samegrid/calibrate.py", "src/samegrid/summarise.py",
          "scripts/figures.py", "uv.lock"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    commit = git("rev-parse", "HEAD")
    changed = git("status", "--porcelain", "--", *INPUTS).splitlines()
    shards = Path("results/shards")
    shutil.rmtree(shards, ignore_errors=True)
    start = time.perf_counter()
    subprocess.run([sys.executable, "-m", "samegrid.calibrate", "--seed", str(args.seed),
                    "--workers", str(args.workers), "--out", str(shards)], check=True)
    seconds = time.perf_counter() - start

    table = io.StringIO()
    with contextlib.redirect_stdout(table):
        summarise.main(shards)
    Path("results/table.md").write_text(table.getvalue())
    subprocess.run([sys.executable, "scripts/figures.py"], check=True)

    manifest = {
        "git_commit": commit,
        "uncommitted_inputs": changed,
        "seed": args.seed,
        "workers": args.workers,
        "calibration_seconds": round(seconds, 1),
        "python": sys.version.split()[0],
        "packages": {p: version(p) for p in ("samegrid", "numpy", "scipy", "matplotlib")},
        "machine": facts(),
        "sha256": {f: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in INPUTS},
    }
    Path("results/manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(table.getvalue())
