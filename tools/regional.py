#!/usr/bin/env python3
"""Measure where clean-air pixels are, for the first and last annual means.

Reads the first and last yearly pm25.tif (local, from GHAP_DATA) at full
resolution, the 4000 rows north of 50 N in strips, and writes
state/regional.json: per item, the share of land pixels there at or below
5 ug/m3, and the COG's checksum. A local COG whose sha256 differs from its
item state is not measured, and its entry is dropped. tools/docs.py prints
the figures only while the checksums match the item states.

Exit code 1 when an end year could not be measured.

    python tools/regional.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402
from convert import sha256_multihash  # noqa: E402

OUT = ghap.STATE / "regional.json"
NORTH = 50.0


def measure(st: dict) -> dict | None:
    cog = ghap.DATA / ghap.item_rel(st["product"], st["year"], st["month"]) / ghap.DATA_NAME
    if not cog.exists() or sha256_multihash(cog) != st["data"]["checksum"]:
        print(f"{st['id']}: {cog} is missing or not the COG its state describes; "
              "download or rebuild it", flush=True)
        return None
    rows = round((90 - NORTH) / 0.01)
    land = clean = 0
    with rasterio.open(cog) as src:
        for y in range(0, rows, 500):
            a = src.read(1, window=((y, min(y + 500, rows)), (0, src.width)))
            valid = a != ghap.NODATA
            land += int(valid.sum())
            clean += int((valid & (a <= 50)).sum())  # 5 ug/m3 in stored tenths
    return {"data_checksum": st["data"]["checksum"],
            "north_clean_percent": round(100 * clean / land, 1)}


def main() -> int:
    paths = sorted((ghap.STATE / "items").glob("pm25-yearly-*.json"))
    out, missing = {}, 0
    for p in (paths[0], paths[-1]):
        st = json.loads(p.read_text())
        res = measure(st)
        if res is None:
            missing += 1
            continue
        out[st["id"]] = res
        print(st["id"], res)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
