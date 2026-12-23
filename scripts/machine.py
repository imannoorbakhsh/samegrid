"""Facts about the machine and the repo, for the result files."""
import os
import platform
import subprocess
from pathlib import Path


def cpu():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def git(*args):
    run = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return run.stdout.strip()


def facts():
    return {"cpu": cpu(), "logical_cpus": os.cpu_count(), "system": platform.platform(),
            "threads_per_worker": os.environ.get("OMP_NUM_THREADS", "not set")}
