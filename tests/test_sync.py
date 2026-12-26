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

# A year the last sync read but the new description no longer links (a
# reformatted link) is refused, not dropped.
assert sync.lost_years({"year_records": {"2000": {}, "2001": {}}},
                       {"year_records": {2001: {}}}) == ["2000"]
assert sync.lost_years({"year_records": {"2000": {}}}, {"year_records": {2000: {}}}) == []

# The record-link scraper reads both spellings of the subscript.
import fetch  # noqa: E402

desc = ('<a href="../records/10795661"><strong>GlobalHighPM<sub>2.5</sub> (2022)</strong></a> '
        '<a href="https://doi.org/10.5281/zenodo.21862241">GlobalHighPM₂.₅ (2016)</a>')
assert fetch.year_records({"metadata": {"description": desc}}) == {2022: "10795661",
                                                                     2016: "21862241"}
try:
    fetch.year_records({"metadata": {"description": "no links"}})
except SystemExit:
    pass
else:
    raise AssertionError("a description with no year links must stop the sync")

# An unchanged file under a new record version moves its provenance only.
import json  # noqa: E402
import tempfile  # noqa: E402

import ghap  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    ghap.STATE = Path(tmp)
    (Path(tmp) / "items").mkdir()
    st = {"id": "pm25-yearly-2022", "format": convert.FORMAT,
          "source": {"key": same["key"], "size": 1, "md5": "a", "record": "OLD", "doi": "d0",
                     "url": "u0"}}
    moved = dict(same, record="NEW", doi="d1", url="u1")
    states = {"pm25-yearly-2022": st}
    assert sync.refresh_sources({"files": [moved]}, states) == ["pm25-yearly-2022"]
    assert not (Path(tmp) / "items" / "pm25-yearly-2022.json").exists(), "detection wrote"
    sync.save_states(states, ["pm25-yearly-2022"])
    saved = json.loads((Path(tmp) / "items" / "pm25-yearly-2022.json").read_text())
    assert saved["source"]["record"] == "NEW" and saved["source"]["url"] == "u1", saved
print("OK: lost years refused, both link spellings read, provenance follows new versions")

# A lossless result counts only while both the source md5 and the COG
# checksum match the item state.
import verify_lossless  # noqa: E402

st = {"source": {"md5": "m"}, "data": {"checksum": "c"}}
assert verify_lossless.current({"source_md5": "m", "data_checksum": "c", "equal": True}, st)
assert not verify_lossless.current({"source_md5": "m", "data_checksum": "old", "equal": True}, st)
assert not verify_lossless.current({"source_md5": "m", "equal": True}, st)
assert not verify_lossless.current(None, st)
print("OK: lossless results are tied to the COG they checked")

# A failed pixel check removes the new item state, so the file stays due.
with tempfile.TemporaryDirectory() as tmp:
    ghap.STATE = Path(tmp)
    (Path(tmp) / "items").mkdir()
    path = Path(tmp) / "items" / "pm25-yearly-2022.json"
    path.write_text("{}")
    verify_lossless.compare = lambda st: ("pm25-yearly-2022", {"equal": False})
    try:
        sync.record_lossless({"id": "pm25-yearly-2022"})
    except SystemExit:
        pass
    else:
        raise AssertionError("a pixel difference must stop the sync")
    assert not path.exists(), "the unverified state must be removed"
print("OK: a failed pixel check leaves the file due")

# A new complete year makes the derived pictures due; unchanged inputs do not.
import make_change  # noqa: E402


def fake(coll, year, month, ck="c"):
    iid = ghap.item_id("Y1K" if month is None else "M1K", year, month)
    return iid, {"id": iid, "collection": coll, "year": year, "month": month,
                 "data": {"checksum": ck}}


with tempfile.TemporaryDirectory() as tmp:
    ghap.STATE = Path(tmp)
    (Path(tmp) / "derived").mkdir()
    states = dict(fake("pm25-monthly", 2022, m) for m in range(1, 13))
    states.update(fake("pm25-yearly", y, None) for y in (2000, 2022))
    for coll in ("pm25-monthly", "pm25-yearly"):
        inputs, note = make_change.select(coll, states)
        (Path(tmp) / "derived" / f"{coll}.json").write_text(json.dumps(
            {"inputs": [{"id": s["id"], "data_checksum": "c"} for s in inputs]}))
        assert not make_change.due(coll, states), coll
    states.update(fake("pm25-monthly", 2023, m) for m in range(1, 13))
    states.update([fake("pm25-yearly", 2023, None)])
    assert make_change.due("pm25-monthly", states)
    assert make_change.due("pm25-yearly", states)
    assert make_change.current("pm25-monthly", states), "the old picture is still current"
print("OK: a new complete year makes the derived pictures due")
