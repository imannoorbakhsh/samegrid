"""Write examples/example.csv: made-up points for the app, 8 against 8 samples."""
import csv
from pathlib import Path

import numpy as np


def rows(seed=7, samples=8, points=120):
    rng = np.random.default_rng(seed)
    centres = np.array([[2.0, 2.0], [7.0, 3.0], [4.0, 7.0]])
    for group, extra in (("control", 0.0), ("treated", 0.35)):
        for i in range(samples):
            mix = (1 - extra) * rng.dirichlet([10, 10, 10])
            mix[2] += extra
            kind = rng.choice(3, size=points, p=mix)
            for x, y in centres[kind] + rng.normal(0, 0.7, (points, 2)):
                yield f"{x:.3f}", f"{y:.3f}", f"{group}_{i + 1}", group


if __name__ == "__main__":
    path = Path(__file__).parents[1] / "examples" / "example.csv"
    with path.open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["x", "y", "sample", "group"])
        out.writerows(rows())
