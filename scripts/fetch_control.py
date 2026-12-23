"""Grid the 2019 and 2021 days for docs/control_years.md, one day at a time.

A day is downloaded in parallel byte ranges, checked, gridded and then deleted.
Run it again after a failure and it carries on: finished days and pieces are kept.
Raw files hold ship identities. They stay in data/, which git ignores.
"""
import argparse
import secrets
import struct
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import requests
from fetch_ais import URL
from remotezip import RemoteZip
from ships import read_day, to_grid

CONTROL_YEARS = (2019, 2021)
PIECE = 16 << 20
HEADER = (
    "# Timestamp,Type of mobile,MMSI,Latitude,Longitude,Navigational status,ROT,SOG,COG,Heading,"
    "IMO,Callsign,Name,Ship type,Cargo type,Width,Length,Type of position fixing device,Draught,"
    "Destination,ETA,Data source type,A,B,C,D")


def year_days(year):
    """3-30 June, then 1-28 July."""
    return [str(start + timedelta(i)) for start in (date(year, 6, 3), date(year, 7, 1))
            for i in range(28)]


def get_range(url, start, size, tries=6):
    """Bytes start to start + size - 1, or an error. Never a short answer."""
    for attempt in range(tries):
        try:
            r = requests.get(url, headers={"Range": f"bytes={start}-{start + size - 1}"},
                             timeout=60)
            if r.status_code == 206 and len(r.content) == size:
                return r.content
            problem = f"status {r.status_code}, {len(r.content)} of {size} bytes"
        except requests.RequestException as err:
            problem = str(err)
        time.sleep(2 ** attempt)
    raise OSError(f"{url} at {start}: {problem}")


def find_member(url, day):
    with RemoteZip(url) as z:
        hits = [i for i in z.infolist() if day in i.filename or day.replace("-", "") in i.filename]
    if len(hits) != 1:
        raise FileNotFoundError(f"{day}: expected one file, found {[i.filename for i in hits]}")
    return hits[0]


def download(day, folder, connections, get=get_range, find=find_member):
    """Fetch one deflated zip member in pieces, unpack it and check size and CRC."""
    url = URL.format(y=day[:4], m=day[5:7])
    info = find(url, day)
    head = get(url, info.header_offset, 30)
    if head[:4] != b"PK\x03\x04" or info.compress_type != 8:
        raise OSError(f"{day}: not a deflated zip member")
    first = info.header_offset + 30 + sum(struct.unpack("<HH", head[26:30]))
    folder.mkdir(parents=True, exist_ok=True)

    def piece(offset):
        path = folder / f"{offset:012d}.piece"
        size = min(PIECE, info.compress_size - offset)
        if not (path.exists() and path.stat().st_size == size):
            path.with_suffix(".tmp").write_bytes(get(url, first + offset, size))
            path.with_suffix(".tmp").replace(path)
        return path

    with ThreadPoolExecutor(connections) as pool:
        pieces = list(pool.map(piece, range(0, info.compress_size, PIECE)))
    csv, unpack, crc, size = folder / f"{day}.csv", zlib.decompressobj(-15), 0, 0
    try:
        with csv.open("wb") as out:
            for path in pieces:
                block = unpack.decompress(path.read_bytes())
                out.write(block)
                crc, size = zlib.crc32(block, crc), size + len(block)
        ok = unpack.eof and crc == info.CRC and size == info.file_size
    except zlib.error:
        ok = False
    if not ok:
        for path in pieces:  # one of them is bad, so fetch them all again
            path.unlink()
        raise OSError(f"{day}: unpacked file is damaged")
    return csv, pieces


def check_csv(path, day):
    """The columns and the date must be the expected ones."""
    with path.open(encoding="utf-8", errors="replace") as f:
        header, row = f.readline().strip(), f.readline()
    if header != HEADER:
        raise ValueError(f"{day}: columns differ from 2020: {header}")
    y, m, d = day.split("-")
    if not row.startswith(f"{d}/{m}/{y} "):
        raise ValueError(f"{day}: first row has another date")


def grid_day(day, raw, grids, key, connections):
    done = grids / f"{day}.npz"
    if done.exists():
        return "already done"
    start = time.perf_counter()
    csv, pieces = download(day, raw / day, connections)
    fetched = time.perf_counter()
    check_csv(csv, day)
    counts, pairs = to_grid(read_day(csv, key))
    pairs.write_parquet(grids / f"{day}.parquet")
    tmp = grids / f"{day}.tmp.npz"
    np.savez_compressed(tmp, counts=counts)
    tmp.replace(done)  # the finished name appears last, so a crash cannot leave half a day
    for path in [csv, *pieces]:
        path.unlink()
    csv.parent.rmdir()
    return f"{fetched - start:.0f} s download, {time.perf_counter() - fetched:.0f} s gridding"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--connections", type=int, default=12)
    ap.add_argument("--years", type=int, nargs="+", default=CONTROL_YEARS)
    ap.add_argument("--raw", type=Path, default=Path("data/raw_control"))
    ap.add_argument("--grids", type=Path, default=Path("data/grids"))
    args = ap.parse_args()
    args.grids.mkdir(parents=True, exist_ok=True)
    key_file = args.grids / "control.key"
    if not key_file.exists():
        key_file.write_bytes(secrets.token_bytes(32))
    key = key_file.read_bytes()
    wanted, failed = [d for y in args.years for d in year_days(y)], []
    for i, day in enumerate(wanted, 1):
        for attempt in range(3):
            try:
                print(f"{i}/{len(wanted)} {day}: "
                      f"{grid_day(day, args.raw, args.grids, key, args.connections)}", flush=True)
                break
            except (ValueError, FileNotFoundError):
                raise  # wrong columns or a day the source does not have: stop and look
            except Exception as err:  # network errors come in many types
                print(f"{day}: attempt {attempt + 1} failed: {err}", flush=True)
                time.sleep(20)
        else:
            failed.append(day)
    if failed:
        raise SystemExit(f"NOT DONE: {failed}. Run this again.")
    key_file.unlink()
    print("all days done")


if __name__ == "__main__":
    main()
