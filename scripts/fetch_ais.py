"""Fetch single days from the monthly AIS zips of the Danish Maritime Authority.

Only the wanted members are read, with HTTP range requests.
Raw files hold ship identities. They stay in data/, which git ignores.
"""
import argparse
import shutil
import time
from pathlib import Path

from remotezip import RemoteZip

URL = "http://aisdata.ais.dk/{y}/aisdk-{y}-{m}.zip"
DAYS = ["2020-06-16", "2020-06-17", "2020-07-14", "2020-07-15"]


def fetch(day, root):
    out = root / day / f"{day}.csv"
    if out.exists():
        print(f"{day}: already here", flush=True)
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    y, m, d = day.split("-")
    with RemoteZip(URL.format(y=y, m=m)) as z:
        names = [i for i in z.infolist() if day in i.filename or f"{y}{m}{d}" in i.filename]
        if len(names) != 1:
            raise SystemExit(f"{day}: expected one file, found {[i.filename for i in names]}")
        info = names[0]
        print(f"{day}: {info.filename} {info.compress_size / 1e6:.0f} MB packed", flush=True)
        part = out.with_suffix(".part")
        with z.open(info) as src, part.open("wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        if part.stat().st_size != info.file_size:
            raise OSError(f"{day}: short file")
        part.rename(out)
    print(f"{day}: done", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("data/raw"))
    ap.add_argument("--tries", type=int, default=4)
    args = ap.parse_args()
    for day in DAYS:
        for attempt in range(1, args.tries + 1):
            try:
                fetch(day, args.out)
                break
            except Exception as err:  # network errors come in many types
                print(f"{day}: attempt {attempt} failed: {err}", flush=True)
                time.sleep(10)
        else:
            raise SystemExit(f"{day}: gave up")


if __name__ == "__main__":
    main()
