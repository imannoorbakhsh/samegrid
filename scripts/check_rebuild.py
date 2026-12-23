"""Compare rebuilt files with the published ones in results/. Any difference is an error."""
import argparse
from pathlib import Path


def differences(files, published):
    """Names whose text differs from the published file or has no published file."""
    return [f.name for f in files
            if not (published / f.name).exists()
            or f.read_text(encoding="utf-8") != (published / f.name).read_text(encoding="utf-8")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", type=Path, nargs="+")
    ap.add_argument("--published", type=Path, default=Path("results"))
    args = ap.parse_args()
    if bad := differences(args.files, args.published):
        raise SystemExit(f"different from {args.published}/: {', '.join(bad)}")
    for f in args.files:
        print(f"{f.name}: identical to {args.published / f.name}")
