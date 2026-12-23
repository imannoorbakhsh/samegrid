"""Download the small cell table of GEO GSE96583, batch 2. See docs/real_cells.md."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen

NAME = "GSE96583_batch2.total.tsne.df.tsv.gz"
URL = f"https://ftp.ncbi.nlm.nih.gov/geo/series/GSE96nnn/GSE96583/suppl/{NAME}"
SHA256 = "1d57e72e92ca8695250e88cc0f1c3fa8c0be1175d974f8b427c58f1274dc6c09"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("data/real_cells") / NAME)
    args = ap.parse_args()
    if args.out.exists():
        data = args.out.read_bytes()
    else:
        with urlopen(URL, timeout=120) as r:
            data = r.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise SystemExit("the file is damaged or has changed since docs/real_cells.md")
    if not args.out.exists():
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(data)
    print(f"{args.out}: {len(data)} bytes, checksum ok")


if __name__ == "__main__":
    main()
