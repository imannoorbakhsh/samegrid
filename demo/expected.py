"""What the local app says about two files. check.mjs compares the browser with it."""
import json
import sys
from pathlib import Path

import numpy as np

from samegrid.table import analyse, read_csv

MARKER = "marker7391"


def shown(data):
    """The texts on the page for one CSV, as app.py writes them."""
    r = analyse(read_csv(data))
    return {"p": f"{r['p']:.4f}", "lowest": f"{r['lowest_p']:.4f}",
            "samples": f"{r['samples'][0]} and {r['samples'][1]}", "design": r["design"],
            "outlined": bool(r["marked"].any())}


def upload_file():
    """Made-up points for 7 against 9 samples, with a word that can be searched for."""
    rng = np.random.default_rng(99)
    lines = ["x,y,sample,group"]
    for i in range(16):
        centre = rng.normal(0, 0.4, 2) + (0.8 * (i >= 7), 0)
        for x, y in rng.normal(centre, 1, (int(rng.integers(300, 900)), 2)):
            lines.append(f"{x:.6f},{y:.6f},{MARKER}-{i},{'treated' if i >= 7 else 'control'}")
    return "\n".join(lines).encode()


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "upload.csv").write_bytes(upload_file())
    example = Path(__file__).parents[1] / "examples" / "example.csv"
    (out / "example.csv").write_bytes(example.read_bytes())
    (out / "expected.json").write_text(json.dumps(
        {"marker": MARKER, "example": shown(example.read_bytes()),
         "upload": shown(upload_file())}, indent=1) + "\n")
