"""Download the lupus cohort of Perez et al. 2022 from CELLxGENE, 12.2 GB, CC BY 4.0.

See docs/large_cohort.md. A stopped download goes on where it stopped.
"""
import argparse
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://datasets.cellxgene.cziscience.com/c55dc602-d168-4d15-acc1-5de4f2f5d551.h5ad"
SIZE = 12_218_105_530
SHA256 = "3c0b74d54c03838a49817edce95314e6a4fa048ef35b74d1e697b8b2fd07cc03"
PATH = Path("data/large_cohort/perez2022.h5ad")
PIECE = 1 << 24


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while piece := f.read(PIECE):
            digest.update(piece)
    return digest.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=PATH)
    args = ap.parse_args()
    if not args.out.exists():
        part = args.out.with_name(args.out.name + ".part")
        part.parent.mkdir(parents=True, exist_ok=True)
        done = part.stat().st_size if part.exists() else 0
        if done < SIZE:
            with urlopen(Request(URL, headers={"Range": f"bytes={done}-"}), timeout=120) as r:
                if done and r.status != 206:
                    raise SystemExit("the server cannot go on with a stopped download")
                with part.open("ab") as f:
                    while piece := r.read(PIECE):
                        f.write(piece)
        if part.stat().st_size != SIZE or sha256(part) != SHA256:
            raise SystemExit(f"{part} is damaged or not complete. Delete it and try again")
        part.rename(args.out)
    print(f"{args.out}: {args.out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
