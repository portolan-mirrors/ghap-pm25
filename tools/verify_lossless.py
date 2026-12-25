#!/usr/bin/env python3
"""Compare every pixel of each item's pm25.tif with the NetCDF it came from.

Writes state/lossless.json: {item id: {"source_md5", "data_checksum", "equal"}}.
A result counts only while both digests match the item state; before
comparing, the local NetCDF's md5 and the COG's sha256 are checked against
the state, so stale local files are reported and nothing is recorded.
The docs print how many items were compared and how many were equal.

    python tools/verify_lossless.py            # every item whose NetCDF is in GHAP_SRC
    python tools/verify_lossless.py --workers 4
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from osgeo import gdal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402
from convert import md5_hex, sha256_multihash  # noqa: E402

gdal.UseExceptions()
OUT = ghap.STATE / "lossless.json"


def compare(st: dict) -> tuple[str, dict | None]:
    sub = "yearly" if st["product"] == "Y1K" else "monthly"
    nc = ghap.SRC / sub / st["source"]["key"]
    cog = ghap.DATA / ghap.item_rel(st["product"], st["year"], st["month"]) / ghap.DATA_NAME
    if not (nc.exists() and cog.exists()):
        return st["id"], None
    if md5_hex(nc) != st["source"]["md5"] or sha256_multihash(cog) != st["data"]["checksum"]:
        print(f"{st['id']}: local NetCDF or COG is not the one the state describes; skipped",
              flush=True)
        return st["id"], None
    a = gdal.Open(f'NETCDF:"{nc}":PM2.5')
    b = gdal.Open(str(cog))
    ab, bb = a.GetRasterBand(1), b.GetRasterBand(1)
    equal = True
    for y in range(0, ghap.HEIGHT, 1024):
        rows = min(1024, ghap.HEIGHT - y)
        if not np.array_equal(ab.ReadAsArray(0, y, ghap.WIDTH, rows),
                              bb.ReadAsArray(0, y, ghap.WIDTH, rows)):
            equal = False
            break
    return st["id"], {"source_md5": st["source"]["md5"],
                      "data_checksum": st["data"]["checksum"], "equal": equal}


def current(entry: dict | None, st: dict) -> bool:
    """True when a recorded result describes this state's NetCDF and COG."""
    return bool(entry) and entry["source_md5"] == st["source"]["md5"] \
        and entry.get("data_checksum") == st["data"]["checksum"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    states = [json.loads(p.read_text()) for p in sorted((ghap.STATE / "items").glob("*.json"))]
    todo = [s for s in states if not current(done.get(s["id"]), s)]
    with ProcessPoolExecutor(args.workers) as pool:
        for iid, res in pool.map(compare, todo):
            if res is not None:
                done[iid] = res
                print(f"{iid}: {'equal' if res['equal'] else 'DIFFERENT'}", flush=True)
    by_id = {s["id"]: s for s in states}
    # Keep only results that describe a current item's current files.
    done = {k: v for k, v in done.items() if k in by_id and current(v, by_id[k])}
    OUT.write_text(json.dumps(dict(sorted(done.items())), indent=1) + "\n")
    bad = [k for k, v in done.items() if not v["equal"]]
    print(f"{len(done)} of {len(states)} items compared, {len(bad)} different, "
          f"{len(states) - len(done)} with no current result")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
