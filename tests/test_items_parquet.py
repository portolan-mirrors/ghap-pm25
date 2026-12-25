#!/usr/bin/env python3
"""Every collection that has items declares and ships a stac-geoparquet index.

A collection with items must carry an `items` asset (role collection-mirror,
media type application/vnd.apache.parquet) whose items.parquet has the
stac-geoparquet columns (stac_version, assets, bbox, geometry) and exactly one
row per item JSON. A single-file collection carries its data at collection
level with no items (PORTO-CORE-017, rashid PTL-COL-001) and is exempt.

The parquet file is generated (tools/build_catalog.py), not tracked: run the
build first. Run: python3 tests/test_items_parquet.py
"""
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "catalog"
REQUIRED = {"stac_version", "assets", "bbox", "geometry", "id"}

errors = []
checked = 0
for coll in sorted(BASE.glob("*/collection.json")):
    cdir = coll.parent
    items = [p for p in cdir.rglob("*.json") if p.parent.name == p.stem
             and json.loads(p.read_text()).get("type") == "Feature"]
    if not items:
        continue  # single-file collection: exempt
    doc = json.loads(coll.read_text())
    asset = (doc.get("assets") or {}).get("items")
    if not asset or "collection-mirror" not in asset.get("roles", []) \
            or asset.get("type") != "application/vnd.apache.parquet":
        errors.append(f"{cdir.name}: no items asset with role collection-mirror")
        continue
    path = cdir / asset["href"]
    if not path.exists():
        errors.append(f"{cdir.name}: {asset['href']} is missing (run tools/build_catalog.py)")
        continue
    table = pq.read_table(path)
    missing = REQUIRED - set(table.column_names)
    if missing:
        errors.append(f"{cdir.name}: items.parquet lacks {sorted(missing)}")
    ids = set(table.column("id").to_pylist())
    want = {p.stem for p in items}
    if ids != want:
        errors.append(f"{cdir.name}: items.parquet has {len(ids)} ids, the tree {len(want)}")
    checked += 1

for e in errors:
    print(f"error  {e}")
if errors:
    sys.exit(1)
if not checked:
    sys.exit("no collection with items found")
print(f"OK: {checked} collection(s) carry a complete items.parquet")
