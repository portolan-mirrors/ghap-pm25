#!/usr/bin/env python3
"""tools/sync.py decides what is due from names and md5s alone.

Offline: builds a fake manifest and fake states, and checks the plan.
Run: python3 tests/test_sync.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import convert  # noqa: E402
import sync  # noqa: E402


def entry(product, year, month, md5):
    key = f"GHAP_PM2.5_{product}_{year}{'' if month is None else f'{month:02d}'}_V2.nc"
    return {"product": product, "year": year, "month": month, "key": key, "md5": md5,
            "size": 1, "record": "1", "doi": "x", "url": "u"}


def state(e):
    import ghap
    return {"id": ghap.item_id(e["product"], e["year"], e["month"]), "format": convert.FORMAT,
            "source": {"key": e["key"], "md5": e["md5"]}}


same = entry("Y1K", 2022, None, "a")
changed_old = entry("M1K", 2022, 1, "b")
changed_new = entry("M1K", 2022, 1, "c")
new = entry("Y1K", 2023, None, "d")
gone = entry("M1K", 2001, 5, "e")
states = {s["id"]: s for s in map(state, [same, changed_old, gone])}
due, dropped = sync.plan({"files": [same, changed_new, new]}, states)
keys = sorted(e["key"] for e in due)
assert keys == sorted([changed_new["key"], new["key"]]), keys
assert dropped == ["pm25-monthly-2001-05"], dropped

stale = dict(states["pm25-yearly-2022"], format=convert.FORMAT - 1)
due, _ = sync.plan({"files": [same]}, {"pm25-yearly-2022": stale})
assert [e["key"] for e in due] == [same["key"]]
print("OK: sync plans new, changed and stale-format files, and drops vanished ones")
