#!/usr/bin/env python3
"""Measure where clean-air pixels are, for the first and last annual means.

Reads the first and last yearly pm25.tif (local, from GHAP_DATA) on a 0.1
degree nearest-neighbour subsample and writes state/regional.json: per item,
the share of land pixels north of 50 N at or below 5 ug/m3, and the COG's
checksum. tools/docs.py prints the figures only while the checksums match
the item states.

    python tools/regional.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402

OUT = ghap.STATE / "regional.json"
NORTH = 50.0


def measure(st: dict) -> dict:
    cog = ghap.DATA / ghap.item_rel(st["product"], st["year"], st["month"]) / ghap.DATA_NAME
    with rasterio.open(cog) as src:
        a = src.read(1, out_shape=(1800, 3600), resampling=Resampling.nearest)
    lat = 90 - (np.arange(1800) + 0.5) * 0.1
    north = np.broadcast_to((lat > NORTH)[:, None], a.shape)
    land = (a != ghap.NODATA) & north
    clean = land & (a <= 50)  # 5 ug/m3 in stored tenths
    return {"data_checksum": st["data"]["checksum"],
            "north_clean_percent": round(100 * clean.sum() / land.sum(), 1)}


def main() -> int:
    paths = sorted((ghap.STATE / "items").glob("pm25-yearly-*.json"))
    out = {}
    for p in (paths[0], paths[-1]):
        st = json.loads(p.read_text())
        out[st["id"]] = measure(st)
        print(st["id"], out[st["id"]])
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
